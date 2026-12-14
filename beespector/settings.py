from __future__ import annotations
import json, os
from pathlib import Path
from . import ORGANISATION, APP_ID
from .persistence import json_transaction, write_json
from .colour_schemes import COLOUR_SCHEME_ORDER, DEFAULT_COLOUR_SCHEME, legacy_colour_scheme, migrate_colour_shortcut


def config_path() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home()/"AppData"/"Roaming"))
        return root / ORGANISATION / APP_ID / "beespector.json"
    root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))
    return root / ORGANISATION / APP_ID / "beespector.json"


SHORTCUT_SEPARATOR = "__separator__"
DEFAULT_GLOBAL_SHORTCUTS = ("open_compared", "compare_now", "differences", "comparison_summary", SHORTCUT_SEPARATOR, "byte_library")

def defaults() -> dict:
    return {
        "bytes_per_row": 16,
        "show_ascii": True,
        "show_offset": True,
        "show_column_identifiers": True,
        "offset_mode": "hex",
        "font_family": "",
        "font_size": 11,
        "font_weight": 400,
        "font_italic": False,
        "application_theme": "dark",
        "retro_theme": False,
        "colour_scheme": DEFAULT_COLOUR_SCHEME,
        "status_bar_visible": True,
        "global_toolbar_visible": True,
        "shortcuts_bar_visible": True,
        "action_toolbars_visible": True,
        "search_bars_visible": True,
        "global_toolbar_shortcuts": list(DEFAULT_GLOBAL_SHORTCUTS),
        "compare_layout": "side_by_side",
        "compare_swapped": False,
        "library_layout": "floating",
        "library_last_sidebar": "right",
        "library_visible": False,
        "library_sidebar_width": 320,
        "drop_behavior": "active",
        "compare_index_limit": 10000,
        "window_geometry": "",
    }


def load_settings() -> dict:
    base = defaults()
    try:
        raw = json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}

    # Explicitly copy only recognised settings.  This intentionally drops
    # privacy-sensitive exp1 recent_files and exp2's native Qt window_state /
    # toolbar docking state.  exp3 controls its bars only through View menus.
    data = {key: raw.get(key, value) for key, value in base.items()}

    # 0.0.8: keep prior Search Bar visibility when migrating the old key.
    if "search_bars_visible" not in raw:
        data["search_bars_visible"] = raw.get("find_bars_visible", True)

    # exp14 restores the application QMenuBar and makes the raised Global
    # Toolbar and its shortcut strip independently visible.  Old placement
    # settings remain ignored; all toolbar positions are fixed.

    try:
        data["bytes_per_row"] = max(1, min(64, int(data.get("bytes_per_row", 16))))
    except Exception:
        data["bytes_per_row"] = 16
    data["show_ascii"] = bool(data.get("show_ascii", True))
    data["show_offset"] = bool(data.get("show_offset", True))
    data["show_column_identifiers"] = bool(data.get("show_column_identifiers", True))
    if data.get("offset_mode") not in ("hex","decimal","both"): data["offset_mode"]="hex"
    try:
        data["font_size"] = max(8, min(28, int(data.get("font_size", 11))))
    except Exception:
        data["font_size"] = 11
    try:
        data["font_weight"] = int(data.get("font_weight", 400))
    except Exception:
        data["font_weight"] = 400
    data["font_italic"] = bool(data.get("font_italic", False))
    data["font_family"] = str(data.get("font_family", "") or "")[:256]
    if data.get("application_theme") not in ("dark", "light"):
        data["application_theme"] = "dark"
    data["retro_theme"] = data.get("retro_theme") is True
    if "colour_scheme" not in raw:
        data["colour_scheme"] = legacy_colour_scheme(raw.get("text_colour_mode"), raw.get("canvas_scheme"))
    elif data["colour_scheme"] not in COLOUR_SCHEME_ORDER:
        data["colour_scheme"] = DEFAULT_COLOUR_SCHEME
    data["status_bar_visible"] = bool(data.get("status_bar_visible", True))
    data["global_toolbar_visible"] = bool(data.get("global_toolbar_visible", True))
    data["shortcuts_bar_visible"] = bool(data.get("shortcuts_bar_visible", True))
    data["action_toolbars_visible"] = bool(data.get("action_toolbars_visible", True))
    data["search_bars_visible"] = bool(data.get("search_bars_visible", True))
    raw_shortcuts=data.get("global_toolbar_shortcuts",list(DEFAULT_GLOBAL_SHORTCUTS))
    if not isinstance(raw_shortcuts,list): raw_shortcuts=list(DEFAULT_GLOBAL_SHORTCUTS)
    seen=set(); clean_shortcuts=[]
    for value in raw_shortcuts:
        value=str(value)[:128]
        if value == "find_bars": value = "search_bars"
        if value in ("side_by_side", "stacked"): value = "switch_layout"
        value = migrate_colour_shortcut(value, raw.get("canvas_scheme", "light" if data["colour_scheme"].endswith("_light") else "dark"))
        if value and value not in seen:
            clean_shortcuts.append(value); seen.add(value)
        if len(clean_shortcuts)>=128: break
    data["global_toolbar_shortcuts"]=clean_shortcuts
    if data.get("compare_layout") not in ("side_by_side", "stacked"):
        data["compare_layout"] = "side_by_side"
    data["compare_swapped"] = bool(data.get("compare_swapped", False))
    if data.get("library_layout") not in ("floating", "left", "right"):
        data["library_layout"] = "floating"
    # A floating placement remembers which sidebar preceded it. Legacy
    # floating configurations start towards the left on the next cycle.
    if data["library_layout"] in ("left", "right"):
        data["library_last_sidebar"] = data["library_layout"]
    elif data.get("library_last_sidebar") not in ("left", "right"):
        data["library_last_sidebar"] = "right"
    # exp11 separates remembered Library placement from visibility. Older
    # sidebar configurations remain visible on first migration; old floating
    # Library state was not persisted and therefore remains closed.
    if "library_visible" not in raw:
        data["library_visible"] = raw.get("library_layout") in ("left", "right")
    else:
        data["library_visible"] = bool(data.get("library_visible", False))
    try:
        data["library_sidebar_width"] = max(240, min(420, int(data.get("library_sidebar_width", 320))))
    except Exception:
        data["library_sidebar_width"] = 320
    # exp7 removes Compare as a persistent drop default.  Old exp6 compare
    # preferences migrate safely to ordinary active-window opening; Ctrl+Drop
    # is now the invariant gesture for loading a Compared file.
    if data.get("drop_behavior") not in ("active", "new"):
        data["drop_behavior"] = "active"
    try:
        compare_limit = int(data.get("compare_index_limit", 10000))
        data["compare_index_limit"] = 10000 if compare_limit < 0 else min(2_000_000_000, compare_limit)
    except Exception:
        data["compare_index_limit"] = 10000
    value = data.get("window_geometry", "")
    data["window_geometry"] = value if isinstance(value, str) and len(value) < 500_000 else ""
    return data


def save_settings(data: dict, *, baseline: dict | None = None) -> None:
    allowed = defaults()
    p = config_path()
    with json_transaction(p):
        changed = {key: data[key] for key, default in allowed.items()
                   if key in data and (baseline is None or data[key] != baseline.get(key, default))}
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                if not isinstance(raw, dict): raise ValueError("Invalid configuration file")
            except (OSError, ValueError):
                if not changed: return
                raise
            shortcuts = raw.get("global_toolbar_shortcuts", [])
            migration = "find_bars_visible" in raw or (isinstance(shortcuts, list) and any(x in shortcuts for x in ("find_bars", "side_by_side", "stacked", "canvas_dark", "canvas_light", "canvas_toggle", "text_off", "text_classes", "text_strings")))
            migration = migration or "canvas_scheme" in raw or "text_colour_mode" in raw or "colour_scheme" not in raw
            if not changed and not migration: return
        clean = load_settings()
        clean.update(changed)
        write_json(p, clean)
