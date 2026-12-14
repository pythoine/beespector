from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPalette
from PyQt6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                             QFontDialog, QSizePolicy, QStyle, QStyleFactory, QStyledItemDelegate,
                             QStyleOption, QStyleOptionComboBox, QStyleOptionViewItem, QWidget)

PROGRAM_ROOT = Path(__file__).resolve().parent
THEME_ROOT = PROGRAM_ROOT / "assets" / "themes"


def retro_theme_resources() -> dict:
    """Return the pruned Chicago95/Raleigh resources bundled with Beespector."""
    chicago_root = THEME_ROOT / "chicago95"
    raleigh_root = THEME_ROOT / "raleigh-dark"
    light_stylesheet = chicago_root / "chicago95.qss"
    dark_stylesheet = raleigh_root / "raleigh-dark.qss"
    raleigh_attribution = raleigh_root / "ATTRIBUTION.md"
    if not all(path.is_file() for path in (light_stylesheet, dark_stylesheet, raleigh_attribution)):
        return {}
    return {
        "root": chicago_root,
        "raleigh_root": raleigh_root,
        "stylesheets": {"light": light_stylesheet, "dark": dark_stylesheet},
    }


def restore_original_window_appearance(window) -> None:
    """Restore the host Qt base on one Beespector window only."""
    application = QApplication.instance()
    if application is None:
        return

    # Read the host-owned palette and font afresh; a first-use snapshot
    # becomes stale after desktop changes.
    original_palette = application.palette()
    original_font = application.font()
    window.setStyleSheet("")

    # QApplication stays host-native. Reuse its owned QStyle rather than
    # replacing the application style or styling native file/font choosers.
    host_style = application.style()
    if host_style is not None:
        window.setStyle(host_style)

    window.setPalette(QPalette(original_palette))
    window.setFont(QFont(original_font))


def apply_retro_theme(window, theme: str, resources: dict) -> None:
    """Apply Chicago95 Light or Raleigh-derived Retro Dark to one window."""
    if not resources:
        return

    selected = theme if theme in ("dark", "light") else "dark"
    restore_original_window_appearance(window)

    # QWidget.setStyle() does not take ownership of the QStyle.  A style kept
    # only on the top-level window can therefore die while QMainWindow-owned
    # children (notably a native QMenuBar) are still processing teardown
    # events.  Keep one Fusion style owned by QApplication for the entire app
    # lifetime, then apply that same stable object to Retro windows.
    application = QApplication.instance()
    fusion_style = getattr(application, "_beespector_retro_style", None) if application is not None else None
    if fusion_style is None:
        fusion_style = QStyleFactory.create("Fusion")
        if fusion_style is not None and application is not None:
            fusion_style.setParent(application)
            application._beespector_retro_style = fusion_style
    if fusion_style is not None:
        window.setStyle(fusion_style)

    palette = QPalette()
    if selected == "dark":
        palette.setColor(QPalette.ColorRole.Window, QColor("#232424"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#434444"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#232424"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#49667f"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#12110d"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.Link, QColor("#7777ff"))
        palette.setColor(QPalette.ColorRole.LinkVisited, QColor("#7777ff"))
        disabled = QColor("#999999")
    else:
        palette.setColor(QPalette.ColorRole.Window, QColor("#c0c0c0"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#000000"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#c0c0c0"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#000000"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#c0c0c0"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#000000"))
        palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#000080"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffe1"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#000000"))
        palette.setColor(QPalette.ColorRole.Link, QColor("#0000ff"))
        palette.setColor(QPalette.ColorRole.LinkVisited, QColor("#0000ff"))
        disabled = QColor("#808080")

    for role in (
        QPalette.ColorRole.Text,
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)
    palette.setColor(QPalette.ColorRole.PlaceholderText, disabled)
    window.setPalette(palette)

    stylesheet_path = resources["stylesheets"].get(selected)
    if not stylesheet_path:
        return
    try:
        stylesheet = Path(stylesheet_path).read_text(encoding="utf-8")
    except OSError:
        return

    stylesheet = stylesheet.replace("__CHICAGO95_ROOT__", Path(resources["root"]).as_posix())
    stylesheet = stylesheet.replace("__RALEIGH_ROOT__", Path(resources["raleigh_root"]).as_posix())
    window.setStyleSheet(stylesheet)

    retro_font = QFont("MS Sans Serif", 11)
    retro_font.setStyleHint(QFont.StyleHint.SansSerif)
    window.setFont(retro_font)


def apply_linspectacles_theme(window, theme: str) -> None:
    """Apply the LinSpectacles Dark/Light shell to one window only."""
    restore_original_window_appearance(window)
    selected = theme if theme in ("dark", "light") else "dark"
    stylesheet_path = THEME_ROOT / f"linspectacles-{selected}.qss"
    try:
        stylesheet = stylesheet_path.read_text(encoding="utf-8")
    except OSError:
        return
    window.setStyleSheet(stylesheet)
    palette = QPalette(window.palette())
    dark = selected == "dark"
    roles = {
        QPalette.ColorRole.Window: "#1e1e1e" if dark else "#d4d4d4",
        QPalette.ColorRole.WindowText: "#dcdcdc" if dark else "#202020",
        QPalette.ColorRole.Base: "#252526" if dark else "#ffffff",
        QPalette.ColorRole.AlternateBase: "#2d2d2d" if dark else "#e6e6e6",
        QPalette.ColorRole.Text: "#dcdcdc" if dark else "#202020",
        QPalette.ColorRole.Button: "#333333" if dark else "#e6e6e6",
        QPalette.ColorRole.ButtonText: "#ffffff" if dark else "#202020",
        QPalette.ColorRole.Highlight: "#007acc" if dark else "#0b64a0",
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.Link: "#9cdcfe" if dark else "#0b64a0",
        QPalette.ColorRole.LinkVisited: "#9cdcfe" if dark else "#0b64a0",
        QPalette.ColorRole.ToolTipBase: "#252526" if dark else "#ffffe1",
        QPalette.ColorRole.ToolTipText: "#ffffff" if dark else "#202020",
    }
    for role, colour in roles.items():
        palette.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#808080"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#808080"))
    window.setPalette(palette)


# The explicit pane-border colours in the 0.1.8 modern stylesheets.
# Retro uses its original native bevel/base painting.
def modern_divider_colour(window):
    if window.settings["retro_theme"] and window.retro_resources:
        return None
    return "#333333" if window.settings["application_theme"] == "dark" else "#b8b8b8"


def _theme_standard_button_icons(dialog):
    """Recolour only Qt-provided standard dialog button icons, not app artwork.

    Some platform styles obtain these icons from the system icon theme even
    when the surrounding widget has an explicit contrasting palette. Keep the
    original shape and alpha, using the effective button foreground instead.
    """
    for box in dialog.findChildren(QDialogButtonBox):
        for button in box.buttons():
            if box.standardButton(button) == QDialogButtonBox.StandardButton.NoButton:
                continue
            button.ensurePolished()
            current = button.icon()
            if current.isNull():
                continue  # Respect styles that use text-only standard buttons.
            cached = getattr(button, "_bee_standard_icon", None)
            if cached is None or current.cacheKey() != cached[1]:
                source = QIcon(current)
            else:
                source = cached[0]
            palette = button.palette()
            role = QPalette.ColorRole.ButtonText
            dpr = button.devicePixelRatioF()
            size = button.iconSize()
            themed = QIcon()
            for mode, group in ((QIcon.Mode.Normal, QPalette.ColorGroup.Active),
                                (QIcon.Mode.Active, QPalette.ColorGroup.Active),
                                (QIcon.Mode.Disabled, QPalette.ColorGroup.Disabled),
                                (QIcon.Mode.Selected, QPalette.ColorGroup.Active)):
                pixmap = source.pixmap(size, dpr, mode, QIcon.State.Off)
                if pixmap.isNull():
                    continue
                painter = QPainter(pixmap)
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                painter.fillRect(pixmap.rect(), palette.color(group, role))
                painter.end()
                themed.addPixmap(pixmap, mode, QIcon.State.Off)
            if not themed.isNull():
                button.setIcon(themed)
                button._bee_standard_icon = (source, themed.cacheKey())


def apply_dialog_appearance(dialog, window):
    """Apply the owning shell to any app dialogue, retaining native choosers."""
    if isinstance(dialog, (QFileDialog, QFontDialog)):
        return
    app = QApplication.instance()
    if app is None:
        return
    retro = window.settings["retro_theme"] and window.retro_resources
    base = getattr(app, "_beespector_retro_style", None) if retro else app.style()
    dialog.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation, True)
    if base is not None:
        dialog.setStyle(base)
    palette = QPalette(window.palette())
    palette.setColor(QPalette.ColorRole.PlaceholderText,
                     palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
    dialog.setPalette(palette)
    dialog.setFont(window.font())
    dialog.ensurePolished()
    if dialog.objectName() == "keyboardShortcutsDialog":
        table = getattr(dialog, "table", None)
        if table is not None:
            dark = window.settings["application_theme"] == "dark"
            alt_colour = ("#333333" if dark else "#c0c0c0") if retro else (
                "#252526" if dark else "#f0f0f0")
            table_palette = QPalette(palette)
            table_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(alt_colour))
            table.setPalette(table_palette)
    _theme_standard_button_icons(dialog)


class _DialogThemeFilter(QObject):
    def __init__(self, parent):
        super().__init__(parent)
        self.active = True

    def eventFilter(self, obj, event):
        if not self.active:
            return False
        # Global appearance events may reach QApplication or top-level widgets.
        # Reuse the existing guarded, deferred refresh.
        if event.type() in (QEvent.Type.ApplicationPaletteChange, QEvent.Type.ApplicationFontChange):
            app = QApplication.instance()
            if obj is app:
                for widget in app.topLevelWidgets():
                    if widget.objectName() == "BeespectorWindow":
                        widget._queue_host_appearance_refresh()
            elif isinstance(obj, QWidget) and obj.objectName() == "BeespectorWindow":
                obj._queue_host_appearance_refresh()
        if event.type() == QEvent.Type.Show and isinstance(obj, QDialog):
            if not isinstance(obj, (QFileDialog, QFontDialog)):
                owner = obj.parentWidget()
                while owner is not None:
                    if owner.objectName() == "BeespectorWindow":
                        if not getattr(owner, "_closing", False):
                            apply_dialog_appearance(obj, owner)
                        break
                    owner = owner.parentWidget()
        return False


def install_dialog_theme_filter():
    """One application-owned observer, active only while windows are in use."""
    app = QApplication.instance()
    if app is not None and getattr(app, "_bee_dialog_theme_filter", None) is None:
        observer = _DialogThemeFilter(app)
        app.installEventFilter(observer)
        app._bee_dialog_theme_filter = observer
        app.aboutToQuit.connect(uninstall_dialog_theme_filter)


def uninstall_dialog_theme_filter():
    """Retire the Python callback before QApplication/SIP wrapper teardown.

    Idempotent: last-window close, aboutToQuit and the launcher finally block
    can all reach this path. Keep the observer parented until Qt processes its
    deferred deletion; never delete a QObject from inside its event callback.
    """
    app = QApplication.instance()
    if app is None:
        return
    observer = getattr(app, "_bee_dialog_theme_filter", None)
    if observer is None:
        return
    observer.active = False
    app.removeEventFilter(observer)
    app.aboutToQuit.disconnect(uninstall_dialog_theme_filter)
    del app._bee_dialog_theme_filter
    observer.deleteLater()


# Popup painting adapted from Portapad 1.1.6 (RetroZoomPopupDelegate/ZoomSelector).
# Keep the existing Beespector colours, including the dialog-specific Light base.
_POPUP_PALETTES = {
    (False, "dark"): ("#252526", "#dcdcdc", "#094771", "#333333"),
    (False, "light"): ("#f4f4f4", "#202020", "#0b64a0", "#b2b2b2"),
    (True, "dark"): ("#434444", "#ffffff", "#49667f", None),
    (True, "light"): ("#ffffff", "#000000", "#000080", None),
}


def _shell_owner(widget):
    # A floating Library or shortcut dialog is its own window, but its
    # parent chain still leads to the Beespector shell. No cached QObject refs.
    owner = widget.parentWidget()
    while owner is not None:
        if owner.objectName() == "BeespectorWindow":
            return owner
        owner = owner.parentWidget()
    return None


def _popup_theme(widget):
    owner = _shell_owner(widget)
    if owner is None:
        return False, "dark"
    return bool(owner.settings["retro_theme"] and owner.retro_resources), owner.settings["application_theme"]


def _popup_colours(retro, theme, shortcuts=False):
    colours = _POPUP_PALETTES[(retro, theme)]
    if not retro and theme == "light" and shortcuts:
        return "#ffffff", colours[1], colours[2], "#aaaaaa"
    return colours


class _ComboPopupDelegate(QStyledItemDelegate):
    """One full-row Retro selection; modern entries keep Qt's styled painter."""
    def paint(self, painter, option, index):
        combo = self.parent()
        retro, theme = _popup_theme(combo)
        option = QStyleOptionViewItem(option)
        option.state &= ~QStyle.StateFlag.State_HasFocus
        if not retro:
            super().paint(painter, option, index)
            return
        surface, foreground, highlight, _ = _popup_colours(retro, theme)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        enabled = bool(option.state & QStyle.StateFlag.State_Enabled)
        painter.save()
        try:
            painter.fillRect(option.rect, QColor(highlight if selected else surface))
            painter.setPen(QColor("#ffffff" if selected else foreground) if enabled
                           else option.palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
            painter.setFont(option.font)
            rect = option.rect.adjusted(4, 0, -4, 0)
            text = option.fontMetrics.elidedText(str(index.data(Qt.ItemDataRole.DisplayRole) or ""),
                                                  Qt.TextElideMode.ElideRight, max(0, rect.width()))
            painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        finally:
            painter.restore()


class ThemedComboBox(QComboBox):
    """Text-only selector with a theme-owned popup and original Retro bevel."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.view().setItemDelegate(_ComboPopupDelegate(self))

    def showPopup(self):
        retro, theme = _popup_theme(self)
        surface, foreground, highlight, border = _popup_colours(
            retro, theme, self.objectName() == "keyboardShortcutsMenu")
        view = self.view()
        if not isinstance(view.itemDelegate(), _ComboPopupDelegate):
            view.setItemDelegate(_ComboPopupDelegate(self))
        popup = view.window()
        viewport = view.viewport()
        owner = _shell_owner(self)
        disabled = (owner if owner is not None else self).palette().color(
            QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text)
        widgets = [view, viewport]
        # Never theme the containing application window by accident.
        if popup is not self.window() and popup.windowType() == Qt.WindowType.Popup:
            widgets.insert(0, popup)
        for widget in widgets:
            widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            palette = QPalette(widget.palette())
            for role, colour in ((QPalette.ColorRole.Window, surface), (QPalette.ColorRole.Base, surface),
                                 (QPalette.ColorRole.Text, foreground), (QPalette.ColorRole.WindowText, foreground),
                                 (QPalette.ColorRole.Highlight, highlight), (QPalette.ColorRole.HighlightedText, "#ffffff")):
                palette.setColor(role, QColor(colour))
            for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText):
                palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)
            widget.setPalette(palette)
            widget.setAutoFillBackground(True)
        # Rebuild on every opening, including Retro -> Modern transitions.
        # Only style this popup's item view, not other lists or the shell.
        border_rule = f"1px solid {border}" if border else "0px"
        radius = 0 if retro else 4
        view.setStyleSheet(
            f"QAbstractItemView {{ background-color: {surface}; color: {foreground}; "
            f"border: {border_rule}; selection-background-color: {highlight}; "
            "selection-color: #ffffff; show-decoration-selected: 1; outline: 0; } "
            "QAbstractItemView::item { border: 0px; } "
            f"QAbstractItemView::item:selected {{ background-color: {highlight}; color: #ffffff; "
            f"border: 0px; border-radius: {radius}px; }} "
            f"QAbstractItemView::item:disabled {{ color: {disabled.name()}; }}"
        )
        # QWidget's broad Retro rule would otherwise paint the popup frame or
        # viewport in the window colour. Keep the independent surfaces opaque.
        viewport.setStyleSheet(f"background-color: {surface};")
        if popup in widgets:
            popup.setProperty("beeComboPopup", True)
            popup.setStyleSheet(f'QWidget[beeComboPopup="true"] {{ background-color: {surface}; }}')
        super().showPopup()
        self.update()

    def hidePopup(self):
        super().hidePopup()
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        retro, theme = _popup_theme(self)
        if not retro:
            return
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        rect = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                           QStyle.SubControl.SC_ComboBoxArrow, self)
        if rect.width() < 5 or rect.height() < 5:
            return
        pressed = self.view().isVisible() or bool(option.state & QStyle.StateFlag.State_On)
        # Original Chicago95 stepper has a face-coloured outer top/left,
        # white inner highlight, black outer and grey inner bottom/right.
        # Raleigh intentionally uses the same geometry with its own palette.
        face, light, shadow, dark = (("#232424", "#434444", "#111111", "#000000")
                                     if theme == "dark" else
                                     ("#c0c0c0", "#ffffff", "#808080", "#000000"))
        edges = ((shadow, shadow), (face, face)) if pressed else ((face, dark), (light, shadow))
        painter = QPainter(self)
        try:
            for inset, (top_left, bottom_right) in enumerate(edges):
                edge = rect.adjusted(inset, inset, -inset, -inset)
                painter.setPen(QColor(top_left))
                painter.drawLine(edge.bottomLeft(), edge.topLeft())
                painter.drawLine(edge.topLeft(), edge.topRight())
                painter.setPen(QColor(bottom_right))
                painter.drawLine(edge.topRight(), edge.bottomRight())
                painter.drawLine(edge.bottomRight(), edge.bottomLeft())
        finally:
            painter.end()


class ShortcutSeparator(QWidget):
    """Use the style's original separator width, with a centred 24px line."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def sizeHint(self):
        width = self.style().pixelMetric(QStyle.PixelMetric.PM_ToolBarSeparatorExtent, None, self.parentWidget())
        return QSize(max(2, width), 32)

    def minimumSizeHint(self):
        return self.sizeHint()

    def paintEvent(self, event):
        owner = _shell_owner(self)
        colour = modern_divider_colour(owner) if owner is not None else None
        line = self.rect()
        line.setHeight(min(24, self.height()))
        line.moveCenter(self.rect().center())
        painter = QPainter(self)
        try:
            if colour is not None:
                painter.setPen(QColor(colour))
                painter.drawLine(line.center().x(), line.top(), line.center().x(), line.bottom())
            else:
                option = QStyleOption()
                option.initFrom(self)
                option.rect = line
                option.state |= QStyle.StateFlag.State_Horizontal
                self.style().drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorToolBarSeparator,
                                           option, painter, self)
        finally:
            painter.end()
