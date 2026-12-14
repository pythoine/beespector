"""Ordered HexView colour schemes, independent of the application theme.

The six legacy combinations retain their original Beespector palettes. The
additional monochrome foreground/background pairs come from Nuxpad 2.3.4.
"""
from __future__ import annotations
from dataclasses import dataclass

DARK = {
    "base": "#17191C", "header": "#24272B", "border": "#535960",
    "header_text": "#F4F6F8", "offset": "#AEB9C6", "normal": "#E7EBEF",
    "letter": "#E7EBEF", "number": "#F2C879", "punctuation": "#8ED6FF",
    "space": "#AEB9C6", "control": "#88939E", "nul": "#E78484",
    "non_ascii": "#C4A7E7", "string": "#A9DC76", "placeholder": "#9AA4AE",
    "selection": "#356A9F", "selected_text": "#FFFFFF", "difference": "#7A3A20", "missing": "#C58A72",
}
LIGHT = {
    "base": "#FFFFFF", "header": "#ECEFF3", "border": "#AEB5BD",
    "header_text": "#1B2026", "offset": "#4D6478", "normal": "#20252B",
    "letter": "#20252B", "number": "#9A6700", "punctuation": "#006B8F",
    "space": "#687580", "control": "#6A7580", "nul": "#A32222",
    "non_ascii": "#7047A5", "string": "#2E6B2E", "placeholder": "#687580",
    "selection": "#B7D7F5", "selected_text": "#101418", "difference": "#FFD2BF", "missing": "#98513A",
}


@dataclass(frozen=True)
class ColourScheme:
    label: str
    mode: str
    palette: dict[str, str]
    icon: str


def _mix(a: str, b: str, amount: float) -> str:
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-amount)+int(b[i:i+2],16)*amount):02X}" for i in (1,3,5))


def _mono(label, foreground, background, selection, difference):
    # Keep ordinary text exactly as specified by the donor. Functional markers
    # have their own backgrounds and remain legible with that foreground.
    palette = {key: foreground for key in DARK}
    palette.update(base=background, header=_mix(background,foreground,0.06),
                   border=_mix(background,foreground,0.40), selection=selection,
                   difference=difference)
    return ColourScheme(label, "mono", palette, "text_off")


COLOUR_SCHEMES = {
    "character_classes_dark": ColourScheme("Character Classes — Dark", "character_classes", DARK, "text_classes"),
    "character_classes_light": ColourScheme("Character Classes — Light", "character_classes", LIGHT, "text_classes"),
    "detected_strings_dark": ColourScheme("Detected Strings — Dark", "detected_strings", DARK, "text_strings"),
    "detected_strings_light": ColourScheme("Detected Strings — Light", "detected_strings", LIGHT, "text_strings"),
    "beespector_mono_dark": ColourScheme("Beespector Mono Dark", "mono", DARK, "canvas_dark"),
    "beespector_mono_light": ColourScheme("Beespector Mono Light", "mono", LIGHT, "canvas_light"),
    'white_on_black': _mono('White on Black', '#FFFFFF', '#000000', '#245C91', '#793B20'),
    'black_on_white': _mono('Black on White', '#000000', '#FFFFFF', '#B7D7F5', '#FFD2BF'),
    'green_on_black': _mono('Green on Black', '#00FF00', '#000000', '#16455F', '#602820'),
    'amber_on_black': _mono('Amber on Black', '#FFBF00', '#000000', '#23476D', '#612C24'),
    'white_on_blue': _mono('White on Blue', '#FFFFFF', '#000080', '#345F8C', '#7A3A20'),
    'blue_on_cyan': _mono('Blue on Cyan', '#000080', '#80FFFF', '#B7D7F5', '#FFD2BF'),
    'green_on_dark_green': _mono('Green on Dark Green', '#00FF00', '#003300', '#16455F', '#602820'),
    'salmon_on_red_brown': _mono('Salmon on Red Brown', '#E9967A', '#5A2A24', '#202D45', '#351719'),
}
COLOUR_SCHEME_ORDER = tuple(COLOUR_SCHEMES)
DEFAULT_COLOUR_SCHEME = "detected_strings_dark"


def legacy_colour_scheme(mode, canvas):
    side = "light" if canvas == "light" else "dark"
    if mode == "off":
        return "beespector_mono_" + side
    if mode == "character_classes":
        return "character_classes_" + side
    return "detected_strings_" + side


def next_colour_scheme(current, direction):
    key = current if current in COLOUR_SCHEME_ORDER else DEFAULT_COLOUR_SCHEME
    return COLOUR_SCHEME_ORDER[(COLOUR_SCHEME_ORDER.index(key) + direction) % len(COLOUR_SCHEME_ORDER)]


def migrate_colour_shortcut(action_id, canvas):
    if action_id in ("canvas_dark", "canvas_light", "canvas_toggle"):
        return "next_colour_scheme"
    if action_id in ("text_off", "text_classes", "text_strings"):
        mode = {"text_off":"off", "text_classes":"character_classes", "text_strings":"detected_strings"}[action_id]
        return "colour_" + legacy_colour_scheme(mode, canvas)
    return action_id
