"""Read-only exact-offset comparison helpers for Beespector.

The GUI exposes a specialised two-way scanner because two-way byte comparison
can use C-backed block operations instead of a Python loop for every byte.  A
generic multi-source scanner is retained for future experiments.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, Sequence

from .byte_source import ByteSource, SourceChangedError, SOURCE_CHANGED_MESSAGE

DEFAULT_INDEX_LIMIT = 10_000
_FAST_CHUNK = 1024 * 1024
_NAV_CHUNK = 4 * 1024 * 1024
_NONZERO_RUNS = re.compile(b"[^\\x00]+")
_ONE_RUNS = re.compile(b"\\x01+")
_DIFF_TRANSLATION = bytes([0] + [1] * 255)


@dataclass(frozen=True, slots=True)
class DifferenceRange:
    start: int
    end: int  # exclusive
    state: str  # changed / only_primary / only_compared

    @property
    def length(self) -> int:
        return max(0, self.end - self.start)


@dataclass(frozen=True, slots=True)
class CompareResult:
    source_sizes: tuple[int, ...]
    ranges: tuple[DifferenceRange, ...]
    identical_bytes: int
    different_bytes: int
    compared_span: int
    range_count: int
    truncated: bool
    index_limit: int
    first_difference: int | None
    last_difference: int | None

    @property
    def identical(self) -> bool:
        return self.different_bytes == 0 and len(set(self.source_sizes)) <= 1

    @property
    def primary_size(self) -> int:
        return self.source_sizes[0]

    @property
    def compared_size(self) -> int:
        return self.source_sizes[1] if len(self.source_sizes) > 1 else 0


def _normalise_limit(value: int | None) -> int | None:
    """Return None for unlimited, otherwise a non-negative retained-range cap."""
    if value is None:
        return None
    value = int(value)
    return None if value <= 0 else value


def _xor_bytes(a: bytes, b: bytes) -> bytes:
    """Return a bytewise XOR using C-backed bigint conversion."""
    if len(a) != len(b):
        raise ValueError("XOR inputs must have equal length")
    if not a:
        return b""
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(len(a), "little")


def difference_mask(primary: ByteSource, compared: ByteSource, start: int, length: int) -> bytes:
    """Return 0/1 bytes for exact differences in a bounded visible/navigation range.

    This is independent of the pre-index limit, so on-screen highlighting and
    on-demand navigation remain exact even after the retained range index fills.
    """
    primary.verify_unchanged(); compared.verify_unchanged()
    start = max(0, int(start)); length = max(0, int(length))
    span = max(primary.size, compared.size)
    if length == 0 or start >= span:
        return b""
    length = min(length, span - start)
    end = start + length
    result = bytearray(length)

    common_end = min(end, primary.size, compared.size)
    if common_end > start:
        common_len = common_end - start
        a = primary.read(start, common_len); b = compared.read(start, common_len)
        if len(a) != common_len or len(b) != common_len:
            raise SourceChangedError(SOURCE_CHANGED_MESSAGE, source=primary if len(a) != common_len else compared)
        if common_len and a[:common_len] != b[:common_len]:
            result[:common_len] = _xor_bytes(a[:common_len], b[:common_len]).translate(_DIFF_TRANSLATION)

    tail_start = max(start, min(primary.size, compared.size))
    tail_end = min(end, max(primary.size, compared.size))
    if tail_end > tail_start:
        lo = tail_start - start; hi = tail_end - start
        result[lo:hi] = b"\x01" * (hi - lo)
    primary.verify_unchanged(); compared.verify_unchanged()
    return bytes(result)


class VisibleDifferenceProvider:
    """Small shared cache for exact differences in the currently painted region."""
    def __init__(self, primary: ByteSource, compared: ByteSource):
        self.primary = primary; self.compared = compared
        self._key: tuple[int, int] | None = None
        self._mask = b""

    def mask(self, start: int, length: int) -> bytes:
        key = (max(0, int(start)), max(0, int(length)))
        try:
            if key != self._key:
                self._mask = difference_mask(self.primary, self.compared, *key)
                self._key = key
            else:
                self.primary.verify_unchanged(); self.compared.verify_unchanged()
            return self._mask
        except SourceChangedError:
            self.clear()
            raise

    def clear(self) -> None:
        self._key = None; self._mask = b""


def compare_two(
    primary: ByteSource,
    compared: ByteSource,
    *,
    chunk_size: int = _FAST_CHUNK,
    max_ranges: int | None = DEFAULT_INDEX_LIMIT,
    cancelled: Callable[[], bool] | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> CompareResult | None:
    """Fast exact-offset two-way comparison with bounded optional range indexing.

    `max_ranges` limits only retained/pre-indexed range objects. A value of 0
    (or None) means unlimited. Counts are calculated from compact 0/1 masks with
    C-backed byte operations, so a pathological file with millions of tiny
    ranges does not force one Python callback per range after the index fills.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    limit = _normalise_limit(max_ranges)
    if cancelled and cancelled(): return None
    primary.verify_unchanged(); compared.verify_unchanged()
    sizes = (primary.size, compared.size); common = min(sizes); span = max(sizes)
    ranges: list[DifferenceRange] = []
    range_count = 0; identical = 0; different = 0
    first_difference: int | None = None; last_difference: int | None = None
    previous_diff = False
    index_open_start: int | None = None

    def index_close(end: int) -> None:
        nonlocal index_open_start
        if index_open_start is None:
            return
        start = index_open_start; index_open_start = None
        if end > start and (limit is None or len(ranges) < limit):
            ranges.append(DifferenceRange(start, end, "changed"))

    def index_changed_mask(mask: bytes, base: int) -> None:
        """Retain only the configured first ranges; never controls true counts."""
        nonlocal index_open_start
        if not mask:
            return
        scan_from = 0
        if index_open_start is not None:
            if mask[0] == 0:
                index_close(base)
            else:
                first_zero = mask.find(b"\x00")
                if first_zero < 0:
                    return
                index_close(base + first_zero)
                scan_from = first_zero + 1
        if limit is not None and len(ranges) >= limit:
            return
        for match in _ONE_RUNS.finditer(mask, scan_from):
            if limit is not None and len(ranges) >= limit:
                break
            start = base + match.start(); end = base + match.end()
            if match.end() == len(mask):
                index_open_start = start
                break
            ranges.append(DifferenceRange(start, end, "changed"))

    pos = 0
    while pos < common:
        if cancelled and cancelled():
            return None
        take = min(chunk_size, common - pos)
        a = primary.read(pos, take); b = compared.read(pos, take)
        if len(a) != take or len(b) != take:
            raise SourceChangedError(SOURCE_CHANGED_MESSAGE, source=primary if len(a) != take else compared)

        if a == b:
            identical += take
            if index_open_start is not None:
                index_close(pos)
            previous_diff = False
        else:
            mask = _xor_bytes(a, b).translate(_DIFF_TRANSLATION)
            same = mask.count(0); chunk_different = len(mask) - same
            identical += same; different += chunk_different
            starts = mask.count(b"\x00\x01") + (1 if mask[0] and not previous_diff else 0)
            range_count += starts
            if first_difference is None and chunk_different:
                first_difference = pos + mask.find(b"\x01")
            if chunk_different:
                last_difference = pos + len(mask.rstrip(b"\x00")) - 1
            index_changed_mask(mask, pos)
            previous_diff = bool(mask[-1])
        pos += take
        if progress:
            progress(pos, span)

    index_close(common)

    if span > common:
        if cancelled and cancelled():
            return None
        # Missing bytes are a distinct semantic state, so the tail is its own
        # range even when the last common byte was changed.
        tail_state = "only_primary" if primary.size > compared.size else "only_compared"
        tail_length = span - common; different += tail_length; range_count += 1
        if first_difference is None:
            first_difference = common
        last_difference = span - 1
        if limit is None or len(ranges) < limit:
            ranges.append(DifferenceRange(common, span, tail_state))
        if progress:
            progress(span, span)
    elif progress:
        progress(span, span)

    if cancelled and cancelled(): return None
    primary.verify_unchanged(); compared.verify_unchanged()
    if cancelled and cancelled(): return None
    return CompareResult(
        sizes, tuple(ranges), identical, different, span, range_count,
        limit is not None and range_count > len(ranges),
        0 if limit is None else limit,
        first_difference, last_difference,
    )

def _state_for(values: Sequence[int | None]) -> str:
    if len(values) != 2:
        return "changed"
    a, b = values
    if a is None:
        return "only_compared"
    if b is None:
        return "only_primary"
    return "changed"


def compare_exact_sources(
    sources: Sequence[ByteSource], *, chunk_size: int = _FAST_CHUNK,
    max_ranges: int | None = DEFAULT_INDEX_LIMIT,
    cancelled: Callable[[], bool] | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> CompareResult | None:
    """Generic 2+ source exact-offset scanner retained for future experiments.

    Two-source callers are automatically routed through the specialised fast
    scanner used by the current GUI.
    """
    if len(sources) < 2:
        raise ValueError("at least two byte sources are required")
    if len(sources) == 2:
        return compare_two(sources[0], sources[1], chunk_size=chunk_size,
                           max_ranges=max_ranges, cancelled=cancelled, progress=progress)
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    limit = _normalise_limit(max_ranges)
    if cancelled and cancelled(): return None
    for source in sources: source.verify_unchanged()
    sizes = tuple(s.size for s in sources); span = max(sizes, default=0)
    ranges: list[DifferenceRange] = []
    range_count = 0; different = 0; identical = 0
    first_difference: int | None = None; last_difference: int | None = None
    open_start: int | None = None; open_state: str | None = None

    def close_range(end: int) -> None:
        nonlocal open_start, open_state, range_count, first_difference, last_difference
        if open_start is None:
            return
        start = open_start; state = open_state or "changed"
        open_start = None; open_state = None
        if end <= start:
            return
        range_count += 1
        if first_difference is None:
            first_difference = start
        last_difference = end - 1
        if limit is None or len(ranges) < limit:
            ranges.append(DifferenceRange(start, end, state))

    pos = 0
    while pos < span:
        if cancelled and cancelled():
            return None
        take = min(chunk_size, span - pos)
        chunks = [s.read(pos, min(take, max(0, s.size - pos))) if pos < s.size else b"" for s in sources]
        for i in range(take):
            absolute = pos + i
            vals = [chunk[i] if i < len(chunk) else None for chunk in chunks]
            same = all(v == vals[0] for v in vals[1:])
            if same:
                identical += 1; close_range(absolute); continue
            different += 1; state = _state_for(vals)
            if open_start is None:
                open_start = absolute; open_state = state
            elif open_state != state:
                close_range(absolute); open_start = absolute; open_state = state
        pos += take
        if progress:
            progress(pos, span)
    close_range(span)
    if cancelled and cancelled(): return None
    for source in sources: source.verify_unchanged()
    if cancelled and cancelled(): return None
    return CompareResult(
        sizes, tuple(ranges), identical, different, span, range_count,
        limit is not None and range_count > len(ranges),
        0 if limit is None else limit,
        first_difference, last_difference,
    )


def _scan_next_start(primary: ByteSource, compared: ByteSource, start: int, stop: int) -> int | None:
    pos = max(0, int(start)); stop = max(pos, int(stop))
    prev_diff = bool(difference_mask(primary, compared, pos - 1, 1)[0]) if pos > 0 else False
    while pos < stop:
        take = min(_NAV_CHUNK, stop - pos)
        mask = difference_mask(primary, compared, pos, take)
        if not mask:
            break
        for match in _ONE_RUNS.finditer(mask):
            if match.start() == 0 and prev_diff:
                continue
            return pos + match.start()
        prev_diff = bool(mask[-1]); pos += len(mask)
    return None


def find_next_difference_start(primary: ByteSource, compared: ByteSource, current: int, *, wrap: bool = True) -> int | None:
    """Find the next exact difference-range start, independent of the index cap.

    The unequal-length tail is a distinct semantic range (``only_primary`` or
    ``only_compared``), even when the final common byte is also different.  Keep
    navigation aligned with the exact range count by scanning byte changes only
    inside the common span and treating the tail boundary separately.
    """
    primary.verify_unchanged(); compared.verify_unchanged()
    span = max(primary.size, compared.size)
    common = min(primary.size, compared.size)
    if span <= 0:
        return None
    current = max(-1, min(int(current), span - 1))

    # Search changed ranges in the common byte span first.
    if current < common - 1:
        found = _scan_next_start(primary, compared, current + 1, common)
        if found is not None:
            return found

    # A size mismatch always creates its own final range at `common`, even if
    # a changed common-byte range ends immediately before it.
    if span > common and current < common:
        return common

    if not wrap:
        return None

    found = _scan_next_start(primary, compared, 0, common)
    if found is not None:
        return found
    return common if span > common else None


def _scan_previous_start(primary: ByteSource, compared: ByteSource, lower: int, end: int) -> int | None:
    lower = max(0, int(lower)); end = max(lower, int(end))
    span = max(primary.size, compared.size); end = min(end, span)
    while end > lower:
        pos = max(lower, end - _NAV_CHUNK)
        mask = difference_mask(primary, compared, pos, end - pos)
        if not mask:
            break
        match = _ONE_RUNS.search(mask[::-1])
        if match:
            run_start = len(mask) - match.end()
            absolute = pos + run_start
            if run_start > 0 or pos == 0:
                return absolute
            # The trailing candidate begins at this chunk's first byte.  If the
            # preceding byte also differs, continue backwards until its true
            # range start is found.
            before = difference_mask(primary, compared, pos - 1, 1) if pos > lower else b""
            if not before or before[0] == 0:
                return absolute
        end = pos
    return None

def find_previous_difference_start(primary: ByteSource, compared: ByteSource, current: int, *, wrap: bool = True) -> int | None:
    """Find the previous exact difference-range start, independent of the cap."""
    primary.verify_unchanged(); compared.verify_unchanged()
    span = max(primary.size, compared.size)
    common = min(primary.size, compared.size)
    if span <= 0:
        return None
    current = max(0, min(int(current), span - 1))

    # If the cursor is inside the unequal-length tail, that tail's semantic
    # range start is the immediate previous destination.
    if span > common and current > common:
        return common

    common_end = min(current, common)
    found = _scan_previous_start(primary, compared, 0, common_end)
    if found is not None:
        return found

    if not wrap:
        return None

    # On wrap, the unequal-length tail is always the last range.
    if span > common:
        return common
    return _scan_previous_start(primary, compared, 0, common)
