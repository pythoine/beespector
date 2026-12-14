"""Atomic derived writes and locked JSON transactions (never truncate a target)."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
import threading
from .byte_source import live_sources

_LOCK = threading.RLock()


def protect_target(path):
    for source in live_sources():
        source.assert_distinct_target(path)


@contextmanager
def atomic_output(path, *, validate=lambda: None, cancelled=None):
    path = Path(path).expanduser().absolute()
    protect_target(path)
    validate()
    fd, temp = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.beespector.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        validate()
        protect_target(path)
        if cancelled and cancelled():
            raise InterruptedError('Export cancelled')
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


@contextmanager
def json_transaction(path):
    """Serialize cooperating writers across windows/processes, including first creation."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        if os.name == 'nt':
            import msvcrt
            fd = os.open(path.parent / '.beespector.lock', os.O_CREAT | os.O_RDWR | getattr(os, 'O_BINARY', 0), 0o600)
        else:
            import fcntl
            fd = os.open(path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try:
            if os.name == 'nt':
                msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


def write_json(path, data):
    with atomic_output(path) as stream:
        stream.write((json.dumps(data, indent=2, sort_keys=True)+'\n').encode('utf-8'))
