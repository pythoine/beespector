# File Signature Knowledge Reference

Beespector's built-in signature knowledge was expanded using the Wikipedia article **List of file signatures** as a broad reference:

- URL: https://en.wikipedia.org/wiki/List_of_file_signatures
- Article revision reviewed: oldid `1369687425`
- Review date: 2026-08-23

The Wikipedia table is a dynamic reference rather than a formal file-format specification. Beespector therefore treats it as input to a **curated** knowledge base, not as an instruction to label every matching byte sequence automatically.

## Detection policy

- Strong, sufficiently specific signatures may participate in automatic identification.
- Fixed-offset signatures are probed only at their known offsets using bounded positional reads.
- EOF-relative markers are read only from the required bounded tail region.
- Shared container signatures may use extension information only as a tie-breaker/corroborating hint.
- Weak, very short, variable-position or highly ambiguous signatures can remain visible in Byte Library with **Library/reference only** status and are not used as authoritative automatic identification.
- Unknown files remain valid and inspectable.
- File signature recognition is a hint, not a security guarantee or full format validation.

This approach preserves Beespector's core read-only and bounded-memory principles while providing substantially broader file knowledge.
