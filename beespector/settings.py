from __future__ import annotations
import json, os
from pathlib import Path
from . import ORGANISATION, APP_ID


def config_path() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home()/"AppData"/"Roaming"))
        return root / ORGANISATION / APP_ID / "beespector.json"
    root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))
    return root / ORGANISATION / APP_ID / "beespector.json"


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
        "canvas_scheme": "dark",
        "text_colour_mode": "detected_strings",
        "status_bar_visible": True,
        "global_toolbar_visible": True,
        "shortcuts_bar_visible": True,
        "action_toolbars_visible": True,
        "find_bars_visible": True,
        "global_toolbar_shortcuts": [],
        "compare_layout": "side_by_side",
        "compare_swapped": False,
        "library_layout": "floating",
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
    if data.get("canvas_scheme") not in ("dark", "light"):
        data["canvas_scheme"] = "dark"
    if data.get("text_colour_mode") not in ("off", "character_classes", "detected_strings"):
        data["text_colour_mode"] = "detected_strings"
    data["status_bar_visible"] = bool(data.get("status_bar_visible", True))
    data["global_toolbar_visible"] = bool(data.get("global_toolbar_visible", True))
    data["shortcuts_bar_visible"] = bool(data.get("shortcuts_bar_visible", True))
    data["action_toolbars_visible"] = bool(data.get("action_toolbars_visible", True))
    data["find_bars_visible"] = bool(data.get("find_bars_visible", True))
    raw_shortcuts=data.get("global_toolbar_shortcuts",[])
    if not isinstance(raw_shortcuts,list): raw_shortcuts=[]
    seen=set(); clean_shortcuts=[]
    for value in raw_shortcuts:
        value=str(value)[:128]
        if value and value not in seen:
            clean_shortcuts.append(value); seen.add(value)
        if len(clean_shortcuts)>=128: break
    data["global_toolbar_shortcuts"]=clean_shortcuts
    if data.get("compare_layout") not in ("side_by_side", "stacked"):
        data["compare_layout"] = "side_by_side"
    data["compare_swapped"] = bool(data.get("compare_swapped", False))
    if data.get("library_layout") not in ("floating", "left", "right"):
        data["library_layout"] = "floating"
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


def save_settings(data: dict) -> None:
    allowed = defaults()
    clean = {key: data.get(key, default) for key, default in allowed.items()}
    p = config_path(); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    os.replace(tmp, p)
