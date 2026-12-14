"""Theme authority, typography and Retro popup regressions."""
import os
import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THEMES = ROOT / 'assets/themes'
RETRO = ('chicago95/chicago95.qss', 'raleigh-dark/raleigh-dark.qss')


class Theme018(unittest.TestCase):
    def test_separate_raleigh_and_shared_indicators(self):
        self.assertFalse((THEMES/'chicago95/chicago95-dark.qss').exists())
        light, dark = [(THEMES/path).read_text() for path in RETRO]
        self.assertIn('raleigh_root / "raleigh-dark.qss"', (ROOT/'appearance.py').read_text())
        indicators = lambda text: set(re.findall(r'__CHICAGO95_ROOT__/[^"\n]*(?:checkbox|radio)[^"\n]*\.png', text))
        self.assertTrue(indicators(light))
        self.assertEqual(indicators(light), indicators(dark))

    def test_retro_list_popup_selection(self):
        for path, selection in zip(RETRO, ('#000080', '#49667f')):
            qss = (THEMES/path).read_text()
            self.assertRegex(qss, r'QComboBox\s*\{[^}]*combobox-popup:\s*0;')
            self.assertRegex(qss, r'QComboBox QAbstractItemView\s*\{[^}]*show-decoration-selected:\s*1;\s*outline:\s*0;')
            self.assertRegex(qss, rf'QComboBox QAbstractItemView::item:selected\s*\{{[^}}]*background-color: {selection};[^}}]*border: 0px;')

    def test_modern_palette_restored(self):
        # Retain the original palette hashes. Reverse only the approved 0.2.1
        # geometry changes before hashing the pre-0.2.0 stylesheet section.
        marker = '\n/* Toolbar divider colours from 0.1.8; other shell colours remain 0.1.9. */'
        def original_geometry(text):
            heights = {'globalShortcut':36, 'globalMenu':36, 'searchButton':32,
                       'searchSelector':32, 'searchEntry':32, 'librarySearch':26,
                       'libraryCategory':26}
            lines=text.splitlines(keepends=True)
            for i,line in enumerate(lines):
                for control,height in heights.items():
                    if f'beeGeometry="{control}"' not in line: continue
                    line=line.replace('min-height: 30px;',f'min-height: {height}px;')
                    if control in ('globalShortcut','searchButton'):
                        line=line.replace('min-width: 30px;',f'min-width: {height}px;')
                    lines[i]=line
                    break
            return ''.join(lines).replace('Byte Library filter controls: 32px','Byte Library filter controls: 28px')
        light = original_geometry((THEMES/'linspectacles-light.qss').read_text().split(marker, 1)[0])
        dark = original_geometry((THEMES/'linspectacles-dark.qss').read_text().split(marker, 1)[0])
        self.assertEqual(hashlib.sha256(light.encode()).hexdigest(), 'b26c2e67abc1e78e708545c23ef1f67da0e7aafd8d5677567377f24434d3ffc3')
        self.assertEqual(hashlib.sha256(dark.encode()).hexdigest(), '8c4827ef5c1e3d206baf38d1c4039d76b67d68dab218cbb6b7da47ec1df30db3')

    def test_ui_typography(self):
        appearance=(ROOT/'appearance.py').read_text()
        self.assertIn('QFont("MS Sans Serif", 11)', appearance)
        self.assertIn('window.setFont(QFont(original_font))', appearance)
        self.assertNotIn('setPointSize(10)', appearance)
        self.assertNotIn('ui_font.setPointSize(10)', (ROOT/'app.py').read_text())
        self.assertNotIn('fixed_font.setPointSize(10)', (ROOT/'dialogs.py').read_text())

    def test_original_close_assets(self):
        for path,digest in [('chicago95/original/gtk-3.0/buttons/icon-close.png', '778d380a749690ea362153ef64c3d3d25a22bd48a1fcc963cfb2beac8541d182'), ('raleigh-dark/original/generic/16/window-close.png', 'd5d43015ee74e1c27c918a6203b41ec1286fbb5db02afe922e0294eb74ec50dd')]:
            self.assertEqual(hashlib.sha256((THEMES/path).read_bytes()).hexdigest(),digest)
        app=(ROOT/'app.py').read_text()
        self.assertIn('self._refresh_library_close_icon()',app)
        self.assertIn('button.setIcon(icon)',app)
        self.assertIn('button.setText("×" if icon.isNull() else "")',app)
        self.assertIn('self._library_close.setFixedSize(26,26)',app)


os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtWidgets import QApplication, QWidget, QComboBox, QVBoxLayout, QStyle
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, 'PyQt6 unavailable; live popup rendering acceptance pending')
class QtTheme018(unittest.TestCase):
    def test_popup_style_and_typography_across_themes(self):
        from beespector.appearance import apply_retro_theme, apply_linspectacles_theme, retro_theme_resources
        qt = QApplication.instance() or QApplication([])
        qt.setQuitOnLastWindowClosed(False)
        host = QWidget()
        layout = QVBoxLayout(host)
        combo = QComboBox(host)
        combo.addItems(['All', 'ASCII', 'Archives', 'Audio/Video'])
        layout.addWidget(combo)
        try:
            for retro in (False, True, False):
                for theme in ('light', 'dark'):
                    if retro:
                        apply_retro_theme(host, theme, retro_theme_resources())
                    else:
                        apply_linspectacles_theme(host, theme)
                    host.show()
                    qt.processEvents()
                    self.assertEqual(host.font().pointSize(), 11 if retro else qt.font().pointSize())
                    self.assertEqual(combo.font().pointSize(), host.font().pointSize())
                    if retro:
                        combo.showPopup(); qt.processEvents()
                        self.assertEqual(combo.style().styleHint(QStyle.StyleHint.SH_ComboBox_Popup, None, combo), 0)
                        combo.hidePopup()
                    combo.setCurrentIndex(3)
                    self.assertEqual(combo.currentText(), 'Audio/Video')
        finally:
            combo.hidePopup(); host.close(); qt.processEvents()
