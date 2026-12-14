"""Approved 0.1.1 menu, geometry and shortcut contracts."""
import ast
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from beespector.settings import DEFAULT_GLOBAL_SHORTCUTS, SHORTCUT_SEPARATOR, config_path, load_settings, save_settings

ROOT = Path(__file__).resolve().parents[2]
APP = (ROOT/'app.py').read_text()
TREE = ast.parse(APP)
WINDOW = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'BeespectorWindow')

def method(name, **env):
    node = next(n for n in WINDOW.body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = dict(env)
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<method>', 'exec'), ns)
    return ns[name]

class Refinement011(unittest.TestCase):
    def test_default_inventory_and_explicit_empty(self):
        expected = ('open_compared','compare_now','differences','comparison_summary',SHORTCUT_SEPARATOR,'byte_library')
        self.assertEqual(DEFAULT_GLOBAL_SHORTCUTS, expected)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'XDG_CONFIG_HOME':td,'APPDATA':td}):
            self.assertEqual(load_settings()['global_toolbar_shortcuts'],list(expected))
            old=load_settings(); save_settings(dict(old,global_toolbar_shortcuts=[]),baseline=old)
            self.assertEqual(load_settings()['global_toolbar_shortcuts'],[])
            old=load_settings(); save_settings(dict(old,global_toolbar_shortcuts=list(expected)),baseline=old)
            self.assertEqual(load_settings()['global_toolbar_shortcuts'],list(expected))
    def test_reset_and_separator_rendering(self):
        events=[]; mapping={k:object() for k in DEFAULT_GLOBAL_SHORTCUTS if k!=SHORTCUT_SEPARATOR}
        obj=SimpleNamespace(settings={'global_toolbar_shortcuts':['byte_library','unknown']},global_toolbar=SimpleNamespace(set_shortcut_actions=lambda a:events.append(a)),_global_action_map=lambda:mapping,_save=lambda **kw:events.append(kw),statusBar=lambda:SimpleNamespace(showMessage=lambda *a:None))
        obj._refresh_global_shortcuts=lambda:method('_refresh_global_shortcuts',DEFAULT_GLOBAL_SHORTCUTS=DEFAULT_GLOBAL_SHORTCUTS,SHORTCUT_SEPARATOR=SHORTCUT_SEPARATOR)(obj)
        method('reset_global_toolbar_shortcuts',DEFAULT_GLOBAL_SHORTCUTS=DEFAULT_GLOBAL_SHORTCUTS)(obj)
        self.assertEqual(obj.settings['global_toolbar_shortcuts'],list(DEFAULT_GLOBAL_SHORTCUTS))
        self.assertEqual(events[0],[None if x==SHORTCUT_SEPARATOR else mapping[x] for x in DEFAULT_GLOBAL_SHORTCUTS]); self.assertEqual(events[1],{'force_shortcuts':True})
        obj.settings['global_toolbar_shortcuts']=[]; obj._refresh_global_shortcuts(); self.assertEqual(events[-1],[])
    def test_swap_and_library_cycle(self):
        calls=[]; obj=SimpleNamespace(settings={'compare_swapped':False,'library_layout':'left'},_apply_compare_layout=lambda **kw:calls.append(kw))
        obj._apply_library_layout=lambda **kw:calls.append(kw)
        obj.settings['library_last_sidebar']='left'
        obj.set_library_layout=lambda v:method('set_library_layout')(obj,v)
        swap=method('toggle_compare_swap'); swap(obj); self.assertTrue(obj.settings['compare_swapped']); swap(obj); self.assertFalse(obj.settings['compare_swapped'])
        cycle=method('cycle_library_location');
        for expected in ('floating','right','floating','left'):
            cycle(obj); self.assertEqual(obj.settings['library_layout'],expected); self.assertTrue(obj.settings['library_visible'])
    def test_shortcuts_and_menu_contract(self):
        actions={}
        for n in ast.walk(WINDOW):
            if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='_act' and len(n.value.args)>=3 and isinstance(n.value.args[2],ast.Constant) and isinstance(n.value.args[2].value,str):
                target=n.targets[0]
                if isinstance(target,ast.Attribute): actions[target.attr]=n.value.args[2].value
        expected={'a_info':'F4','a_swap_panes':'Shift+F3','a_detach':'Ctrl+Shift+T','a_next_colour':'F8','a_previous_colour':'Shift+F8','a_library':'F9','a_cycle_library':'Shift+F9'}
        for k,v in expected.items(): self.assertEqual(actions[k],v)
        self.assertEqual(len(actions.values()),len(set(actions.values())))
        for key in ('Alt+Return','Ctrl+Shift+L','Ctrl+Alt+Shift+D','Ctrl+Alt+Shift+L'): self.assertNotIn(key,APP)
        self.assertNotIn('addMenu("Comparison")',APP)
        self.assertIn('self.file_menu.addSeparator(); self.file_menu.addAction(self.a_exit)',APP)
        self.assertIn('if role=="compared": self._pane_proxy(menu,self.a_make_primary,role)',APP)
        self.assertIn('self.a_swap_panes=self._act("Swap Left ↔ Right",self.toggle_compare_swap,"Shift+F3")',APP)
        self.assertIn('"compare_swapped":bool(self.settings.get("compare_swapped",False))',APP)
        self.assertIn('self.help_menu.addAction(self.a_docs); self.help_menu.addAction(self.a_shortcuts); self.help_menu.addSeparator(); self.help_menu.addAction(self.a_github); self.help_menu.addAction(self.a_issue); self.help_menu.addSeparator(); self.help_menu.addAction(self.a_about)',APP)
    def test_uniform_control_stylesheet_geometry(self):
        for path in (ROOT/'assets/themes').rglob('*.qss'):
            text=path.read_text(); border=2 if path.parent.name in ('chicago95','raleigh-dark') else 1
            for name in ('globalShortcut','searchButton','globalMenu','searchSelector','searchEntry','librarySearch','libraryCategory','libraryButton','actionButton'):
                with self.subTest(theme=path.name, control=name):
                    rule=next(line for line in text.splitlines() if f'beeGeometry="{name}"' in line)
                    size=(52 if name=='actionButton' else 32)-2*border
                    self.assertEqual(int(re.search(r'min-height: (\d+)px;',rule).group(1)),size)
                    if name in ('globalShortcut','searchButton','actionButton'):
                        self.assertEqual(int(re.search(r'min-width: (\d+)px;',rule).group(1)),size)
        self.assertEqual(APP.count('setFixedHeight(32)'),6)
        self.assertIn('self.shortcut_toolbar.setFixedHeight(32)',APP)

    def test_geometry_contract(self):
        for term in ('self.mode.setFixedSize(118,32)','self.entry.setMinimumWidth(180)','self.entry.setFixedHeight(32)','button.setFixedSize(32,32)','button.setIconSize(QSize(24,24))','button.setFixedSize(32,32)','button.setIconSize(QSize(28,28))','hl.setContentsMargins(8,5,8,5)','<b>{self.role}:</b>'):
            self.assertIn(term,APP)
        for path in (ROOT/'assets/themes').rglob('*.qss'):
            text=path.read_text(); self.assertIn('QLabel#FileRoleLabel { font-weight: bold; }',text); self.assertIn('QLabel#FilePathLabel { font-weight: normal; }',text); self.assertIn('beeGeometry="actionButton"',text)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication,QToolButton
    from PyQt6.QtCore import QSize
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live geometry acceptance pending')
class QtRefinement011(unittest.TestCase):
    def test_geometry_and_actions_across_themes(self):
        from beespector.app import BeespectorWindow
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            w=BeespectorWindow()
            try:
                w.show(); w._make_compared_pane()
                for retro in (False,True):
                    for theme in ('dark','light'):
                        w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme(); qt.processEvents()
                        for pane in (w._primary_pane,w._compared_pane):
                            bar=pane.search_bar
                            self.assertEqual(bar.mode.size(),QSize(118,32)); self.assertEqual(bar.entry.height(),32)
                            for b in (bar.prev,bar.next,bar.find_all): self.assertEqual(b.size(),QSize(32,32)); self.assertEqual(b.iconSize(),QSize(24,24))
                            for b in pane.action_bar.findChildren(QToolButton):
                                if b.property('beeGeometry')=='actionButton': self.assertEqual(b.size(),QSize(52,52)); self.assertEqual(b.iconSize(),QSize(32,32))
                        for b in w.global_toolbar.buttons: self.assertEqual(b.height(),32)
                        self.assertEqual(w.global_toolbar.shortcut_toolbar.height(),32)
                        for b in w.global_toolbar.shortcut_toolbar.findChildren(QToolButton):
                            if b.property('beeGeometry')=='globalShortcut': self.assertEqual(b.size(),QSize(32,32)); self.assertEqual(b.iconSize(),QSize(28,28))
                self.assertFalse(w.a_swap_panes.isCheckable()); self.assertEqual(w._compared_pane.role,'Secondary')
                w.a_swap_panes.trigger(); self.assertTrue(w.settings['compare_swapped']); self.assertIs(w._pane_splitter.widget(0),w._compared_pane)
                w.a_swap_panes.trigger(); self.assertFalse(w.settings['compare_swapped']); self.assertIs(w._pane_splitter.widget(0),w._primary_pane)
                w.reset_global_toolbar_shortcuts(); self.assertEqual(load_settings()['global_toolbar_shortcuts'],list(DEFAULT_GLOBAL_SHORTCUTS))
            finally: w.close(); qt.processEvents()
