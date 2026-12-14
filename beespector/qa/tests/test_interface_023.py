"""Scoped popup, separator and About corrections."""
import ast
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
APPEARANCE = (ROOT/'appearance.py').read_text()
APP = (ROOT/'app.py').read_text()
DIALOGS = (ROOT/'dialogs.py').read_text()


class Interface023(unittest.TestCase):
    def test_popup_palette_authority(self):
        tree = ast.parse(APPEARANCE)
        palette = next(n for n in tree.body if isinstance(n, ast.Assign)
                       and isinstance(n.targets[0], ast.Name) and n.targets[0].id == '_POPUP_PALETTES')
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_popup_colours')
        ns = {}
        exec(compile(ast.Module(body=[palette,fn], type_ignores=[]), '<palette>', 'exec'), ns)
        colours = ns['_popup_colours']
        self.assertEqual(colours(False,'dark'),('#252526','#dcdcdc','#094771','#333333'))
        self.assertEqual(colours(False,'light'),('#f4f4f4','#202020','#0b64a0','#b2b2b2'))
        self.assertEqual(colours(False,'light',True),('#ffffff','#202020','#0b64a0','#aaaaaa'))
        self.assertEqual(colours(True,'dark'),('#434444','#ffffff','#49667f',None))
        self.assertEqual(colours(True,'light'),('#ffffff','#000000','#000080',None))

    def test_all_selectors_use_one_delegate(self):
        self.assertIn('self.mode=ThemedComboBox(self)', APP)
        self.assertEqual(DIALOGS.count('self.category=ThemedComboBox('),2)
        self.assertNotIn('=QComboBox(', APP+DIALOGS)
        for term in ('class _ComboPopupDelegate(QStyledItemDelegate)',
                     'option.state &= ~QStyle.StateFlag.State_HasFocus',
                     'super().paint(painter, option, index)', 'painter.fillRect(option.rect',
                     'widget.setPalette(palette)', 'WA_TranslucentBackground, False',
                     'popup is not self.window()', 'radius = 0 if retro else 4',
                     'super().showPopup()'):
            self.assertIn(term, APPEARANCE)
        for qss in (ROOT/'assets/themes').rglob('*.qss'):
            self.assertIn('combobox-popup: 0;',qss.read_text())

    def test_bevel_and_separator_geometry(self):
        self.assertIn('SC_ComboBoxArrow',APPEARANCE)
        self.assertIn('((shadow, shadow), (face, face)) if pressed else ((face, dark), (light, shadow))', APPEARANCE)
        self.assertIn('PM_ToolBarSeparatorExtent',APPEARANCE)
        self.assertIn('line.setHeight(min(24, self.height()))',APPEARANCE)
        self.assertIn('line.moveCenter(self.rect().center())',APPEARANCE)
        self.assertIn('self.shortcut_toolbar.addWidget(ShortcutSeparator(self.shortcut_toolbar))',APP)
        self.assertIn('for action in old_separators: action.deleteLater()',APP)
        self.assertIn('self.shortcut_toolbar.setFixedHeight(32)',APP)
        for rel,dim in [('chicago95/chicago95.qss','width: 12px; height: 12px;'),('raleigh-dark/raleigh-dark.qss','width: 9px; height: 9px;')]:
            self.assertIn(dim,(ROOT/'assets/themes'/rel).read_text())

    def test_about_requested_text(self):
        self.assertIn("Bruno Machado (<a href='https://github.com/brunonlinespace/'>brunonlinespace</a>)<br>",DIALOGS)
        self.assertEqual(DIALOGS.count('https://github.com/brunonlinespace/'),1)
        self.assertIn('attribution=("<br>Retro appearance:',DIALOGS)
        self.assertNotIn('See bundled theme attribution and licences.',DIALOGS)


os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import QApplication
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT,'PyQt6 unavailable; visual popup/geometry acceptance pending')
class QtInterface023(unittest.TestCase):
    def test_popup_theme_switch_and_separator(self):
        from beespector.app import BeespectorWindow
        from beespector.appearance import ThemedComboBox, _ComboPopupDelegate, ShortcutSeparator
        qt=QApplication.instance() or QApplication([])
        qt.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            w=BeespectorWindow(); w.show()
            try:
                # Switch in both directions so no Retro palette remains in Modern.
                for retro,theme,surface,fg,highlight in [
                    (False,'dark','#252526','#dcdcdc','#094771'),
                    (True,'light','#ffffff','#000000','#000080'),
                    (True,'dark','#434444','#ffffff','#49667f'),
                    (False,'light','#f4f4f4','#202020','#0b64a0')]:
                    w.set_application_theme(theme); w.toggle_retro_theme(retro)
                    w._apply_queued_shell_theme(); qt.processEvents()
                    w._set_compare_panel_visible(True)
                    def check_combo(combo, expected_surface, fixed_height=True):
                        self.assertIsInstance(combo,ThemedComboBox)
                        combo.showPopup(); qt.processEvents()
                        try:
                            self.assertIsInstance(combo.view().itemDelegate(),_ComboPopupDelegate)
                            self.assertEqual(combo.view().palette().color(QPalette.ColorRole.Base).name(),expected_surface)
                            self.assertEqual(combo.view().palette().color(QPalette.ColorRole.Text).name(),fg)
                            self.assertEqual(combo.view().palette().color(QPalette.ColorRole.Highlight).name(),highlight)
                            if fixed_height: self.assertEqual(combo.height(),32)
                        finally:
                            combo.hidePopup(); qt.processEvents()
                    for pane in (w._primary_pane,w._compared_pane):
                        check_combo(pane.search_bar.mode,surface)
                    for location in ('left','right','floating'):
                        w.set_library_layout(location); qt.processEvents()
                        library=w.library_d.library if location=='floating' else w.library_side
                        check_combo(library.category,surface)
                    w.set_library_visible(False)
                    w.show_shortcuts(); qt.processEvents()
                    check_combo(w.shortcuts_d.category,'#ffffff' if not retro and theme=='light' else surface,False)
                    w.shortcuts_d.hide()
                    separators=[x for x in w.global_toolbar.shortcut_toolbar.findChildren(ShortcutSeparator) if x.isVisible()]
                    for separator in separators:
                        self.assertEqual(separator.height(),32)
                        if not retro:
                            image=separator.grab().toImage()
                            colour=QColor('#333333' if theme=='dark' else '#b8b8b8')
                            # Test actual line height and centring on an offscreen 1x surface.
                            if image.devicePixelRatio()==1:
                                matching=[y for y in range(image.height()) if image.pixelColor((image.width()-1)//2,y)==colour]
                                self.assertEqual(matching,list(range(4,28)))
            finally:
                w.close(); qt.processEvents()
