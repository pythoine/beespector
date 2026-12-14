# Read-only source security model

The inspected source engine opens regular files with `os.O_RDONLY` (plus `O_NONBLOCK` and `O_CLOEXEC` where available and an optional `O_NOATIME` attempt). `ByteSource` exposes positional reads, stat/change checks and hashing only; it has no write API. QA rejects write-mode flags and write primitives in that engine. Non-regular paths are rejected before opening and the descriptor is validated again after open. Original opening-path and resolved-target identities must both match.

## Export Selection

Beespector can export selected bytes to a **different user-chosen file**. This is intentionally outside `ByteSource`. Both Selection and Metadata JSON exports refuse source paths and symlink/hard-link aliases of any currently inspected file in any Beespector window. They share unique temporary sibling files and atomic replacement with configuration and bookmark persistence. The target is checked again before replacement, and selection export rechecks cancellation immediately before commit. Protection covers files inspected within the same Beespector process, not files known only to other processes. QA verifies the source SHA-256 remains unchanged after export.

## Bookmarks

Persistent bookmarks are stored in a separate `bookmarks.json` database. The inspected pathname is not stored. The bookmark association key is a bounded SHA-256 fingerprint based on size plus first/last 64 KiB, not a full-file hash or proof of identity. Bookmark mutations are locked read-modify-write transactions. Configuration persists changed keys, with the last changed geometry winning. Bookmark labels are user-entered text and may themselves contain information the user chooses to record.

Beespector does not claim to prevent another process from changing a file while it is open. External changes are detected periodically; comparison results are invalidated on detection and checked again before comparison commands. This is not a filesystem snapshot or a guarantee against concurrent writers.

## exp5 comparison
Two-way Compare opens the second source through the same read-only `ByteSource` contract. The compare engine performs positional reads only, does not persist the compared pathname, and has no merge/write/export-result path. Difference results are in-memory offsets/ranges.
