"""Keyboard shortcut token matching from MaqaronyPad 1.2.10.

Ported from maqarony_pad/widgets/keyboard_shortcuts.py (same project author).
"""
from __future__ import annotations

import re


_SHORTCUT_TOKEN_RE = re.compile(r"[a-z0-9]+|[^\w\s+]", re.IGNORECASE)
_SHORTCUT_TOKEN_ALIASES = {
    "control": "ctrl",
    "ctrl": "ctrl",
    "ctl": "ctrl",
}


def _shortcut_tokens(value: str) -> tuple[str, ...]:
    """Return comparable shortcut tokens without imposing modifier order."""
    return tuple(
        _SHORTCUT_TOKEN_ALIASES.get(token, token)
        for token in _SHORTCUT_TOKEN_RE.findall(value.casefold())
    )


def _shortcut_query_matches(query: str, shortcut_tokens: tuple[str, ...]) -> bool:
    """Match aliases, optional plus signs and reordered shortcut modifiers."""
    query_tokens = _shortcut_tokens(query)
    return bool(query_tokens) and all(
        token in shortcut_tokens for token in query_tokens
    )
