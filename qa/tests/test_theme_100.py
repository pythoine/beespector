"""1.0.0 shell convergence: source guards and optional Qt integration tests."""
import ast
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
THEMES = ROOT / 'assets/themes'
APPEARANCE = (ROOT / 'appearance.py').read_text()
APP = (ROOT / 'app.py').read_text()


class Theme100(unittest.TestCase):
    def test_host_base_is_live_and_refresh_is_deferred(self):
        tree = ast.parse(APPEARANCE)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                  and n.name == 'restore_original_window_appearance')
        body = ast.get_source_segment(APPEARANCE, fn)
        for term in ('application.palette()', 'application.font()', 'window.setStyle(host_style)'):
            self.assertIn(term, body)
        self.assertNotIn('application.property(', body)
        self.assertNotIn('application.setProperty(', body)
        self.assertIn('QEvent.Type.ApplicationPaletteChange', APPEARANCE)
        self.assertIn('QEvent.Type.ApplicationFontChange', APPEARANCE)
        self.assertIn('QEvent.Type.FontChange', APP)
        self.assertIn('widget._queue_host_appearance_refresh()', APPEARANCE)
        self.assertIn('self._shell_theme_timer.start(0)', APP)
        self.assertIn('self._shell_theme_timer.stop()', APP)

    def test_popup_disabled_and_shortcuts_palette_guards(self):
        self.assertIn('palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)', APPEARANCE)
        self.assertIn('QAbstractItemView::item:disabled', APPEARANCE)
        self.assertIn('table_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(alt_colour))', APPEARANCE)
        self.assertIn('dialog.objectName() == "keyboardShortcutsDialog"', APPEARANCE)
        self.assertEqual(APPEARANCE.count('palette.setColor(QPalette.ColorRole.PlaceholderText,'), 3)

    def test_raleigh_separation_and_exact_shared_asset_inventory(self):
        light = THEMES / 'chicago95/chicago95.qss'
        dark = THEMES / 'raleigh-dark/raleigh-dark.qss'
        self.assertTrue(light.is_file() and dark.is_file())
        self.assertFalse((THEMES / 'chicago95/chicago95-dark.qss').exists())
        shared = set(re.findall(r'__CHICAGO95_ROOT__/([^"\n]+\.png)', dark.read_text()))
        expected = {f'original/gtk-3.0/assets/{name}.png' for name in (
            'checkbox-checked', 'checkbox-unchecked', 'checkbox-checked-insensitive',
            'checkbox-unchecked-insensitive', 'radio-selected', 'radio-unselected',
            'radio-selected-insensitive', 'radio-unselected-insensitive',
            'arrow-right', 'arrow-right-selected')}
        self.assertEqual(shared, expected)
        for path in shared:
            self.assertTrue((THEMES / 'chicago95' / path).is_file())
        self.assertIn('not Raleigh upstream artwork', (THEMES / 'raleigh-dark/ATTRIBUTION.md').read_text())
        self.assertIn('not Raleigh upstream assets', (THEMES / 'chicago95/ATTRIBUTION.md').read_text())


os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtCore import QEvent, QCoreApplication
    from PyQt6.QtGui import QColor, QFont, QPalette
    from PyQt6.QtWidgets import QApplication
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, 'PyQt6 unavailable; live 1.0.0 theme acceptance pending')
class QtTheme100(unittest.TestCase):
    def test_live_host_refresh_two_windows_and_four_modes(self):
        from beespector.app import BeespectorWindow
        qt = QApplication.instance() or QApplication([])
        qt.setQuitOnLastWindowClosed(False)
        original_palette = QPalette(qt.palette())
        original_font = QFont(qt.font())
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'XDG_CONFIG_HOME': td, 'APPDATA': td}):
            a = BeespectorWindow(); b = BeespectorWindow()
            try:
                a.show(); b.show(); qt.processEvents()
                canvas = a.view.colour_scheme
                display_font = a.view.display_font()
                for retro, theme, alt, disabled in (
                    (False, 'dark', '#252526', '#808080'),
                    (True, 'light', '#c0c0c0', '#808080'),
                    (True, 'dark', '#333333', '#999999'),
                    (False, 'light', '#f0f0f0', '#808080')):
                    a.set_application_theme(theme); a.toggle_retro_theme(retro)
                    qt.processEvents()
                    for w in (a,b): w._apply_queued_shell_theme()
                    # Change the actual application palette and font after windows exist.
                    host = QPalette(original_palette)
                    host.setColor(QPalette.ColorRole.Window, QColor('#ff00ff'))
                    host.setColor(QPalette.ColorRole.PlaceholderText, QColor('#ff00ff'))
                    host_font = QFont(original_font); host_font.setPointSize(13 if theme == 'dark' else 14)
                    qt.setPalette(host); qt.setFont(host_font)
                    qt.processEvents(); qt.processEvents()
                    for w in (a,b):
                        self.assertEqual(w.settings['application_theme'], theme)
                        self.assertEqual(w.font().pointSize(), 11 if retro else host_font.pointSize())
                        self.assertNotEqual(w.palette().color(QPalette.ColorRole.Window).name(), '#ff00ff')
                        self.assertEqual(w.palette().color(QPalette.ColorRole.PlaceholderText).name(), disabled)
                        w.show_shortcuts(); qt.processEvents()
                        self.assertEqual(w.shortcuts_d.table.palette().color(QPalette.ColorRole.AlternateBase).name(), alt)
                        combo = w.shortcuts_d.category
                        item = combo.model().item(0)
                        item.setEnabled(False)
                        try:
                            combo.showPopup(); qt.processEvents()
                            self.assertEqual(combo.view().palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text).name(), disabled)
                        finally:
                            combo.hidePopup(); item.setEnabled(True); w.shortcuts_d.hide(); qt.processEvents()
                    self.assertEqual(qt.palette(), host)
                    self.assertEqual(qt.font(), host_font)
                    self.assertEqual(a.view.colour_scheme, canvas)
                    self.assertEqual(a.view.display_font(), display_font)
            finally:
                a.close(); b.close(); qt.processEvents()
                qt.setPalette(original_palette); qt.setFont(original_font)
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
