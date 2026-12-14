"""Theme resource/persistence regression checks; live Qt test when available."""
import hashlib, json, os, re, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from beespector.settings import config_path, load_settings, save_settings
ROOT=Path(__file__).resolve().parents[2]

class Theme010(unittest.TestCase):
    def test_resources_only_referenced_control_images(self):
        themes=ROOT/'assets/themes'; referenced=set()
        for qss in themes.rglob('*.qss'):
            for family,rel in re.findall(r'url\("__(CHICAGO95|RALEIGH)_ROOT__/(.*?)"\)',qss.read_text()):
                path=themes/('chicago95' if family=='CHICAGO95' else 'raleigh-dark')/rel
                self.assertTrue(path.is_file(),str(path)); referenced.add(path)
        app=(ROOT/'app.py').read_text()
        for family,rel in [('chicago95','original/gtk-3.0/buttons/icon-close.png'),('raleigh-dark','original/generic/16/window-close.png')]:
            self.assertIn(rel,app)
            path=themes/family/rel
            self.assertTrue(path.is_file(),str(path)); referenced.add(path)
        self.assertEqual(referenced,set(themes.rglob('*.png')))
        self.assertEqual(len(list(themes.rglob('*.qss'))),4)
        self.assertFalse(any('icons' in p.parts for p in themes.rglob('*')))
    def test_independent_settings_and_theme_only_merge(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            old=load_settings(); self.assertEqual((old['application_theme'],old['retro_theme']),('dark',False))
            save_settings(dict(old,colour_scheme='detected_strings_light',library_layout='right'),baseline=old)
            save_settings({'application_theme':'light','retro_theme':True},baseline=old)
            data=load_settings(); self.assertEqual((data['application_theme'],data['retro_theme'],data['colour_scheme'],data['library_layout']),('light',True,'detected_strings_light','right'))
            raw=json.loads(config_path().read_text()); raw.update(application_theme='invalid',retro_theme='false'); config_path().write_text(json.dumps(raw))
            data=load_settings(); self.assertEqual((data['application_theme'],data['retro_theme']),('dark',False))
    def test_native_chooser_and_window_scoped_appearance_contract(self):
        app=(ROOT/'app.py').read_text(); appearance=(ROOT/'appearance.py').read_text(); dialogs=(ROOT/'dialogs.py').read_text()
        for term in ('QFileDialog.getOpenFileName(None,','QFileDialog.getSaveFileName(None,','QFontDialog(self.view.display_font(),None)','self._shell_theme_timer.stop()','QApplication.activePopupWidget()'):
            self.assertIn(term,app)
        self.assertIn('QFileDialog.getSaveFileName(None,',dialogs)
        self.assertIn('fusion_style.setParent(application)',appearance)
        self.assertNotIn('application.setStyleSheet(',appearance)
        self.assertNotIn('application.setStyle(',appearance)
        self.assertNotIn('QDockWidget',app)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live Qt acceptance pending')
class QtTheme010(unittest.TestCase):
    def test_four_modes_two_windows_and_compared(self):
        from beespector.app import BeespectorWindow
        from beespector.toolbar_icons import theme_name
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        host_palette=qt.palette(); host_qss=qt.styleSheet(); host_font=qt.font()
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            a=BeespectorWindow(); b=BeespectorWindow()
            try:
                pane=a._make_compared_pane(); font=a.view.display_font(); canvas=a.view.colour_scheme
                for retro in (False,True):
                    for theme in ('dark','light'):
                        a.set_application_theme(theme); a.toggle_retro_theme(retro)
                        qt.processEvents(); a._apply_queued_shell_theme(); b._apply_queued_shell_theme(); qt.processEvents()
                        self.assertEqual(a.settings['application_theme'],theme); self.assertEqual(b.settings['application_theme'],theme)
                        self.assertEqual(theme_name(pane.search_bar),theme); self.assertEqual(theme_name(b),theme)
                        self.assertEqual(a.view.display_font(),font); self.assertEqual(a.view.colour_scheme,canvas)
                        self.assertTrue(a.styleSheet()); self.assertEqual(qt.styleSheet(),host_qss); self.assertEqual(qt.palette(),host_palette); self.assertEqual(qt.font(),host_font)
                self.assertEqual(load_settings()['application_theme'],'light'); self.assertTrue(load_settings()['retro_theme'])
            finally:
                a.close(); b.close(); qt.processEvents()
