# Read-only source security model

The inspected source engine opens regular files with `os.O_RDONLY` (plus `O_CLOEXEC` where available and an optional `O_NOATIME` attempt). `ByteSource` exposes positional reads, stat/change checks and hashing only; it has no write API. QA rejects write-mode flags and write primitives in that engine.

## Export Selection

exp4 can export selected bytes to a **different user-chosen file**. This is intentionally outside `ByteSource`. The export helper refuses the inspected source path as its destination, writes through a temporary sibling file, and atomically replaces the selected destination only after the complete range has been read. QA verifies the source SHA-256 remains unchanged after export.

## Bookmarks

Persistent bookmarks are stored in a separate `bookmarks.json` database. The inspected pathname is not stored. File identity is a content-derived fingerprint based on size plus first/last 64 KiB. Bookmark labels are user-entered text and may themselves contain information the user chooses to record.

Beespector does not claim to prevent another process from changing a file while it is open. External-change detection remains advisory.

## exp5 comparison
Two-way Compare opens the second source through the same read-only `ByteSource` contract. The compare engine performs positional reads only, does not persist the compared pathname, and has no merge/write/export-result path. Difference results are in-memory offsets/ranges.
