"""Privacy-preserving bookmark storage for Beespector.

No inspected pathname is stored.  Files are identified by a content-derived
fingerprint (size + first/last blocks).  Bookmark data lives in a separate
bookmarks.json database beside, not inside, the ordinary preferences file.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib, json, os
from pathlib import Path
from .byte_source import ByteSource
from .settings import config_path
from .persistence import json_transaction, write_json

BLOCK = 64 * 1024
MAX_LABEL = 200
MAX_BOOKMARKS_PER_FILE = 1000


def bookmarks_path() -> Path:
    return config_path().with_name("bookmarks.json")


def source_fingerprint(source: ByteSource) -> str:
    source.verify_unchanged()
    digest = hashlib.sha256()
    digest.update(b"Beespector bookmark fingerprint v1\0")
    digest.update(str(source.size).encode("ascii")); digest.update(b"\0")
    first = source.read(0, min(BLOCK, source.size)); digest.update(first)
    if source.size > BLOCK:
        last_start = max(0, source.size - BLOCK); digest.update(source.read(last_start, source.size-last_start))
    source.verify_unchanged()
    return digest.hexdigest()


@dataclass(frozen=True)
class Bookmark:
    offset: int
    label: str = ""


class BookmarkStore:
    def __init__(self, path: Path | None = None):
        self.path = path or bookmarks_path()
    def _load(self) -> dict:
        try: raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError: return {}
        if not isinstance(raw, dict): raise ValueError("Invalid bookmark database")
        return raw
    @staticmethod
    def _rows(data, fingerprint, size):
        node = data.get(fingerprint, {})
        try:
            if not isinstance(node, dict) or int(node.get("size", -1)) != int(size): return []
        except (ValueError, TypeError): return []
        rows = node.get("bookmarks", []); out=[]
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict):
                    try:
                        off=int(row.get("offset")); label=str(row.get("label", ""))[:MAX_LABEL]
                        if 0 <= off < size: out.append(Bookmark(off,label))
                    except (ValueError, TypeError): pass
        return sorted(out, key=lambda b: b.offset)
    def list(self, fingerprint: str, size: int) -> list[Bookmark]:
        return self._rows(self._load(), fingerprint, size)
    def add(self, fingerprint: str, size: int, offset: int, label: str=""):
        if not 0 <= offset < size: raise ValueError("Bookmark outside source")
        with json_transaction(self.path):
            data=self._load(); rows=self._rows(data,fingerprint,size)
            rows=[b for b in rows if b.offset != offset]; rows.append(Bookmark(offset,str(label or "")[:MAX_LABEL])); rows=sorted(rows,key=lambda b:b.offset)[:MAX_BOOKMARKS_PER_FILE]
            data[fingerprint]={"size":int(size),"bookmarks":[{"offset":b.offset,"label":b.label} for b in rows]}; write_json(self.path,data)
    def remove(self, fingerprint: str, size: int, offset: int):
        with json_transaction(self.path):
            data=self._load(); rows=[b for b in self._rows(data,fingerprint,size) if b.offset != offset]
            if rows: data[fingerprint]={"size":int(size),"bookmarks":[{"offset":b.offset,"label":b.label} for b in rows]}
            else: data.pop(fingerprint,None)
            write_json(self.path,data)
    def clear(self, fingerprint: str):
        with json_transaction(self.path):
            data=self._load(); data.pop(fingerprint,None); write_json(self.path,data)
