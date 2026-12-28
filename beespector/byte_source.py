"""Read-only random-access byte source for Beespector.

The source descriptor is opened O_RDONLY. There is intentionally no write API.
ByteSource is also the authority for source identity so background analysis and
exports cannot silently switch to a replacement pathname or overwrite the open
source through a hard-link/symlink alias.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import errno
import hashlib
import os
import stat as statmod
import threading
import weakref
from typing import Callable, Iterator

_LIVE_SOURCES = weakref.WeakSet()
_LIVE_LOCK = threading.RLock()

def live_sources():
    with _LIVE_LOCK:
        return tuple(s for s in _LIVE_SOURCES if not s.closed)

SOURCE_CHANGED_MESSAGE = "File changed on disk — Reload required."


class SourceChangedError(RuntimeError):
    """Raised when the open snapshot is no longer safe to consume."""
    def __init__(self, message=SOURCE_CHANGED_MESSAGE, *, source=None):
        super().__init__(message)
        self.source = source


@dataclass(frozen=True)
class SourceStat:
    device: int
    inode: int
    size: int
    mtime_ns: int
    mode: int
    ctime_ns: int

    @classmethod
    def from_stat(cls, st: os.stat_result) -> "SourceStat":
        return cls(st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_mode, st.st_ctime_ns)

    def identity_tuple(self) -> tuple[int, int, int, int, int]:
        return (self.device, self.inode, self.size, self.mtime_ns, self.ctime_ns)


class ByteSource:
    """A regular file opened read-only for positional inspection."""
    def __init__(self, path: str | os.PathLike[str]):
        self.original_path = Path(path).expanduser().absolute()
        self.path = self.original_path.resolve()
        self._fd: int | None = None
        self._stat: SourceStat | None = None
        self.used_noatime = False
        self._seek_lock = threading.RLock()
        self._invalid = False
        self._open()
        with _LIVE_LOCK:
            _LIVE_SOURCES.add(self)

    def _open(self) -> None:
        if not statmod.S_ISREG(os.stat(self.original_path).st_mode):
            raise ValueError("Beespector opens regular files only; devices, pipes and sockets are refused.")
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        if hasattr(os, "O_CLOEXEC"):
            flags |= os.O_CLOEXEC
        noatime = getattr(os, "O_NOATIME", 0)
        fd = None
        if noatime:
            try:
                fd = os.open(self.path, flags | noatime)
                self.used_noatime = True
            except OSError as exc:
                fallbacks = {errno.EPERM, errno.EACCES, errno.EINVAL}
                for name in ("EOPNOTSUPP", "ENOTSUP"):
                    value = getattr(errno, name, None)
                    if value is not None:
                        fallbacks.add(value)
                if exc.errno not in fallbacks:
                    raise
        if fd is None:
            fd = os.open(self.path, flags)
        try:
            st = os.fstat(fd)
            if not statmod.S_ISREG(st.st_mode):
                raise ValueError("Beespector opens regular files only; devices, pipes and sockets are refused.")
            self._stat = SourceStat.from_stat(st)
            if not self._matches_snapshot(os.stat(self.original_path)):
                raise SourceChangedError(SOURCE_CHANGED_MESSAGE)
        except BaseException:
            os.close(fd)
            raise
        self._fd = fd

    @property
    def snapshot(self) -> SourceStat:
        if self._stat is None:
            raise ValueError("ByteSource has no source snapshot")
        return self._stat

    @property
    def size(self) -> int:
        return 0 if self._stat is None else self._stat.size

    @property
    def mode(self) -> int:
        return 0 if self._stat is None else self._stat.mode

    @property
    def closed(self) -> bool:
        return self._fd is None

    def fileno(self) -> int:
        if self._fd is None:
            raise ValueError("ByteSource is closed")
        return self._fd

    def read(self, offset: int, length: int) -> bytes:
        if offset < 0 or length < 0:
            raise ValueError("offset and length must be non-negative")
        with self._seek_lock:
            self.verify_unchanged()
            if length == 0 or offset >= self.size:
                return b""
            length = min(length, self.size - offset)
            parts = []
            remaining = length
            try:
                while remaining:
                    if hasattr(os, "pread"):
                        data = os.pread(self.fileno(), remaining, offset)
                    else:
                        os.lseek(self.fileno(), offset, os.SEEK_SET)
                        data = os.read(self.fileno(), remaining)
                    if not data:
                        self._invalidate()
                    parts.append(data)
                    offset += len(data)
                    remaining -= len(data)
            except OSError as exc:
                self._invalidate(exc)
            self.verify_unchanged()
            return parts[0] if len(parts) == 1 else b"".join(parts)

    def _invalidate(self, cause=None):
        # Once a snapshot has failed, only reopening can establish a new one.
        self.mark_invalid()
        raise SourceChangedError(SOURCE_CHANGED_MESSAGE, source=self) from cause

    def mark_invalid(self):
        with self._seek_lock:
            self._invalid = True

    def iter_chunks(self, chunk_size: int = 1024 * 1024, *, start: int = 0) -> Iterator[tuple[int, bytes]]:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        pos = max(0, min(start, self.size))
        while pos < self.size:
            data = self.read(pos, min(chunk_size, self.size - pos))
            if not data:
                break
            yield pos, data
            pos += len(data)

    def sha256(self, chunk_size: int = 4 * 1024 * 1024, cancelled: Callable[[], bool] | None = None) -> str | None:
        if chunk_size <= 0: raise ValueError("chunk_size must be positive")
        if cancelled and cancelled(): return None
        self.verify_unchanged()
        digest = hashlib.sha256()
        for _, data in self.iter_chunks(chunk_size):
            if cancelled and cancelled():
                return None
            digest.update(data)
        if cancelled and cancelled(): return None
        self.verify_unchanged()
        if cancelled and cancelled(): return None
        return digest.hexdigest()

    def _matches_snapshot(self, st: os.stat_result) -> bool:
        snap = self.snapshot
        return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) == snap.identity_tuple()

    def verify_unchanged(self) -> bool:
        """Require both the open file object and its pathname to match the snapshot.

        This catches ordinary in-place modification as well as a pathname being
        replaced while Beespector still has the original inode open.
        """
        with self._seek_lock:
            if self._invalid or self.closed:
                self._invalidate()
            try:
                fd_stat = os.fstat(self.fileno())
                path_stat = os.stat(self.path, follow_symlinks=True)
                original_stat = (None if self.original_path == self.path else
                                 os.stat(self.original_path, follow_symlinks=True))
            except OSError as exc:
                self._invalidate(exc)
            if (not self._matches_snapshot(fd_stat) or not statmod.S_ISREG(fd_stat.st_mode)
                    or not self._matches_snapshot(path_stat) or not statmod.S_ISREG(path_stat.st_mode)
                    or (original_stat is not None and
                        (not self._matches_snapshot(original_stat) or not statmod.S_ISREG(original_stat.st_mode)))):
                self._invalidate()
            return True

    def changed_on_disk(self) -> bool:
        try:
            self.verify_unchanged()
            return False
        except (SourceChangedError, OSError):
            return True

    def verified_clone(self) -> "ByteSource":
        """Open a new read-only descriptor only if it is the same source snapshot."""
        self.verify_unchanged()
        try:
            clone = ByteSource(self.original_path)
        except (OSError, ValueError, SourceChangedError) as exc:
            self._invalidate(exc)
        try:
            if clone.snapshot.identity_tuple() != self.snapshot.identity_tuple():
                self._invalidate()
            clone.verify_unchanged()
            self.verify_unchanged()
            return clone
        except SourceChangedError as exc:
            clone.close()
            self._invalidate(exc)
        except BaseException:
            clone.close()
            raise

    def same_source(self, other: "ByteSource") -> bool:
        return (self.snapshot.device, self.snapshot.inode) == (other.snapshot.device, other.snapshot.inode)

    def same_file(self, target: str | os.PathLike[str]) -> bool:
        """Return True when an existing target names the same inode as this source.

        For a non-existent target, reject the canonical source pathname itself.
        """
        target_path = Path(target).expanduser()
        try:
            st = os.stat(target_path, follow_symlinks=True)
        except FileNotFoundError:
            try:
                return target_path.absolute() == self.original_path or target_path.resolve(strict=False) == self.path.resolve(strict=False)
            except OSError:
                return False
        except OSError:
            return False
        return (st.st_dev, st.st_ino) == (self.snapshot.device, self.snapshot.inode)

    def assert_distinct_target(self, target: str | os.PathLike[str]) -> Path:
        target_path = Path(target).expanduser()
        if self.same_file(target_path):
            raise ValueError("The export target cannot be the inspected source file or another link to it.")
        return target_path

    def close(self) -> None:
        with self._seek_lock:
            if self._fd is not None:
                os.close(self._fd)
                self._fd = None

    def __enter__(self) -> "ByteSource":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
