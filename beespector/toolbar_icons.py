from __future__ import annotations
from pathlib import Path
from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon, QPalette
from PyQt6.QtWidgets import QApplication, QWidget

ROOT = Path(__file__).resolve().parent / "assets" / "toolbar"

def theme_name(widget: QWidget | None = None) -> str:
    if widget is not None:
        owner = widget
        while owner is not None:
            selected = owner.property("beespectorShellTheme")
            if selected in ("dark", "light"):
                return selected
            owner = owner.parentWidget()
    palette = widget.palette() if widget is not None else QApplication.palette()
    return "dark" if palette.color(QPalette.ColorRole.Window).lightness() < 128 else "light"

def icon(name: str, size: int = 32, widget: QWidget | None = None) -> QIcon:
    theme = theme_name(widget)
    chosen = ROOT / theme
    if not (chosen / f"{name}-32.png").is_file() and not (chosen / f"{name}-24.png").is_file():
        chosen = ROOT / ("light" if theme == "dark" else "dark")
    out = QIcon()
    for px in (24, 32):
        path = chosen / f"{name}-{px}.png"
        if path.is_file(): out.addFile(str(path), QSize(px, px))
    # A requested size outside the packaged pair still gets Qt's normal
    # high-quality QIcon scaling rather than a second icon family.
    return out
