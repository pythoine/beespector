"""0.1.2 shortcut, orientation, check-indicator and Library geometry contracts."""
import ast
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from beespector.settings import config_path, load_settings, save_settings, DEFAULT_GLOBAL_SHORTCUTS

ROOT=Path(__file__).resolve().parents[2]
APP=(ROOT/'app.py').read_text()
WINDOW=next(n for n in ast.parse(APP).body if isinstance(n,ast.ClassDef) and n.name=='BeespectorWindow')

def method(name, **env):
    node=next(n for n in WINDOW.body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns=dict(env)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<method>','exec'),ns)
    return ns[name]

class Refinement012(unittest.TestCase):
    def test_shortcuts(self):
        actions={}
        for n in ast.walk(WINDOW):
            if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='_act' and isinstance(n.targets[0],ast.Attribute):
                args=n.value.args
                if len(args)>=3 and isinstance(args[2],ast.Constant) and isinstance(args[2].value,str): actions[n.targets[0].attr]=args[2].value
        expected={'a_open':'Ctrl+O','a_compare':'Ctrl+Shift+O','a_switch_layout':'Ctrl+F3','a_compare_summary':'Ctrl+S','a_compare_list':'Ctrl+D','a_strings':'Ctrl+Shift+S','a_swap_panes':'Shift+F3'}
        for k,v in expected.items(): self.assertEqual(actions[k],v)
        self.assertNotIn('a_open_folder',actions)
        self.assertNotIn('Ctrl+N',actions.values())
        self.assertNotIn('Ctrl+Shift+D',actions.values())
        self.assertEqual(len(actions),len(set(actions.values())))
    def test_orientation_and_destination_icon(self):
        events=[]
        action=SimpleNamespace(setText=lambda s:events.append(s))
        obj=SimpleNamespace(settings={'compare_layout':'side_by_side','compare_swapped':True},a_switch_layout=action,_apply_compare_layout=lambda **kw:events.append(kw),_set_action_icon=lambda a,k:events.append(k),_compare_result=object())
        obj.set_compare_layout=lambda layout:method('set_compare_layout')(obj,layout)
        result=obj._compare_result
        sync=method('_sync_compare_layout_action'); toggle=method('toggle_compare_layout')
        sync(obj); self.assertEqual(events[-2:],['Switch to Stacked','stacked'])
        toggle(obj); self.assertEqual(obj.settings['compare_layout'],'stacked'); self.assertEqual(events[-1],{'save':True})
        sync(obj); self.assertEqual(events[-2:],['Switch to Side by Side','side_by_side'])
        toggle(obj); self.assertEqual(obj.settings['compare_layout'],'side_by_side')
        self.assertTrue(obj.settings['compare_swapped']); self.assertIs(obj._compare_result,result)
        self.assertNotIn('compare_layout_actions',APP); self.assertIn('self.compare_settings_menu.addAction(self.a_switch_layout); self.compare_settings_menu.addAction(self.a_swap_panes)',APP)
    def test_pinned_orientation_migration(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            p=config_path(); p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'global_toolbar_shortcuts':['byte_library','stacked','side_by_side','compare_now'],'compare_layout':'stacked','compare_swapped':True,'search_bars_visible':False}))
            data=load_settings(); self.assertEqual(data['global_toolbar_shortcuts'],['byte_library','switch_layout','compare_now'])
            self.assertEqual(data['compare_layout'],'stacked'); self.assertTrue(data['compare_swapped']); self.assertFalse(data['search_bars_visible'])
            save_settings(data,baseline=data.copy()); self.assertEqual(json.loads(p.read_text()),data)
            save_settings(dict(data,global_toolbar_shortcuts=[]),baseline=data); self.assertEqual(load_settings()['global_toolbar_shortcuts'],[])
    def test_menu_indicators_and_library_geometry_contract(self):
        self.assertIn('if checkable: a.setIconVisibleInMenu(False)',APP)
        self.assertIn('proxy.setIconVisibleInMenu(source_action.isIconVisibleInMenu())',APP)
        for a in ('a_show_action_toolbars','a_show_search_bars','a_show_global_toolbar','a_show_shortcuts_bar'):
            line=next(line for line in APP.splitlines() if f'self.{a}=self._act' in line)
            self.assertIn('checkable=True',line)
        text=(ROOT/'dialogs.py').read_text(); self.assertIn('self.search.setFixedHeight(32); self.category.setFixedHeight(32)',text)
        for qss in (ROOT/'assets/themes').rglob('*.qss'):
            text=qss.read_text(); height=28 if qss.parent.name in ('chicago95','raleigh-dark') else 30
            for name in ('librarySearch','libraryCategory'):
                self.assertIn(f'beeGeometry="{name}"] {{ margin: 0px; padding-top: 0px; padding-bottom: 0px; min-height: {height}px; }}',text)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication,QStyleOptionMenuItem
    from PyQt6.QtCore import Qt
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live menu and Library geometry acceptance pending')
class QtRefinement012(unittest.TestCase):
    def test_layout_check_indicators_and_library_controls(self):
        from beespector.app import BeespectorWindow
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            w=BeespectorWindow()
            try:
                w.show(); w._make_compared_pane(); primary=w._primary_pane; secondary=w._compared_pane
                w.a_swap_panes.trigger(); self.assertIs(w._pane_splitter.widget(0),secondary)
                self.assertFalse(w.a_switch_layout.isCheckable()); w.a_switch_layout.trigger(); qt.processEvents()
                self.assertEqual(w._pane_splitter.orientation(),Qt.Orientation.Vertical); self.assertIs(w._pane_splitter.widget(0),secondary)
                self.assertEqual(w.a_switch_layout.text(),'Switch to Side by Side'); self.assertEqual(w.a_switch_layout.property('toolbarIconName'),'side_by_side')
                self.assertEqual(w.a_swap_panes.text(),'Swap Top ↔ Bottom')
                w.a_switch_layout.trigger(); qt.processEvents(); self.assertEqual(w._pane_splitter.orientation(),Qt.Orientation.Horizontal)
                self.assertEqual(w.a_switch_layout.text(),'Switch to Stacked'); self.assertEqual(w.a_switch_layout.property('toolbarIconName'),'stacked')
                self.assertIs(w._pane_splitter.widget(1),primary)
                toolbar_menu=next(a.menu() for a in w.view_menu.actions() if a.text()=='Toolbars')
                for retro in (False,True):
                    for theme in ('dark','light'):
                        w.set_application_theme(theme); w.toggle_retro_theme(retro); w._apply_queued_shell_theme(); qt.processEvents()
                        for a,setting in ((w.a_show_action_toolbars,'action_toolbars_visible'),(w.a_show_search_bars,'search_bars_visible')):
                            self.assertTrue(a.isCheckable()); self.assertFalse(a.isIconVisibleInMenu()); self.assertFalse(a.icon().isNull())
                            w.set_toolbar_visibility('actions' if setting=='action_toolbars_visible' else 'search',True)
                            opt=QStyleOptionMenuItem(); toolbar_menu.initStyleOption(opt,a)
                            self.assertTrue(opt.checked); self.assertTrue(opt.icon.isNull())
                            a.trigger(); self.assertFalse(w.settings[setting]); self.assertFalse(a.isChecked())
                            a.trigger(); self.assertTrue(w.settings[setting]); self.assertTrue(a.isChecked())
                        for placement in ('left','right','floating'):
                            w.set_library_layout(placement); qt.processEvents()
                            lib=w.library_d.library if placement=='floating' else w.library_side
                            self.assertEqual(lib.search.height(),32); self.assertEqual(lib.category.height(),32)
            finally: w.close(); qt.processEvents()
