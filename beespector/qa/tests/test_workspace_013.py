"""Workspace visibility and file lifecycle regression coverage (0.1.3)."""
import ast
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

APP=Path(__file__).resolve().parents[2]/'app.py'
WINDOW=next(n for n in ast.parse(APP.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='BeespectorWindow')

def method(name):
    node=next(n for n in WINDOW.body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(APP),'exec'),ns)
    return ns[name]

class Bar:
    def __init__(self,value=0,maximum=500): self.v=value; self.m=maximum
    def value(self): return self.v
    def maximum(self): return self.m
    def setValue(self,value): self.v=max(0,min(value,self.m))

class Pane:
    def __init__(self):
        self.source=object(); self.hidden=False
        self.v=Bar(15); self.h=Bar(20)
        self.view=SimpleNamespace(verticalScrollBar=lambda:self.v,horizontalScrollBar=lambda:self.h,_scroll_to_row=lambda v:v,_row_to_scroll=lambda v:v,setFocus=Mock())
    def isHidden(self): return self.hidden
    def setVisible(self,visible): self.hidden=not visible

class Workspace013(unittest.TestCase):
    def fixture(self):
        a,b=Pane(),Pane(); state=SimpleNamespace(_primary_pane=a,_compared_pane=b,_active_pane=b,_compare_panel_visible=True,_syncing_pane_scroll=False,_hidden_scroll=None,_compare_result=object(),_compare_thread=object(),_search_thread=object(),_compare_source=b.source,source=a.source,_pane_splitter=SimpleNamespace(equalize=Mock()),a_compare_panel=SimpleNamespace(blockSignals=Mock(return_value=False),setChecked=Mock()),_update_enabled=Mock(),_update_position=Mock(),statusBar=Mock(),end_comparison=Mock(),_cancel_search=Mock(),_cancel_compare=Mock(),_clear_compare_result=Mock())
        for name in ('_set_compare_panel_visible','_sync_pane_scroll','_activate_pane','_ensure_compare_page','toggle_compared_panel','_close_pane_file'):
            setattr(state,name,lambda *a,_name=name,**kw:method(_name)(state,*a,**kw))
        return state,a,b
    def test_hide_show_keeps_source_result_and_jobs(self):
        w,a,b=self.fixture(); retained=(b.source,w._compare_result,w._compare_thread,w._search_thread)
        w.toggle_compared_panel(False)
        self.assertTrue(b.hidden); self.assertFalse(w._compare_panel_visible); self.assertIs(w._active_pane,a)
        w._activate_pane(b); self.assertIs(w._active_pane,a)
        w._sync_pane_scroll(a,'vertical',32); self.assertEqual(b.v.value(),15)
        w.toggle_compared_panel(True)
        self.assertFalse(b.hidden); self.assertTrue(w._compare_panel_visible); self.assertEqual(retained,(b.source,w._compare_result,w._compare_thread,w._search_thread))
        w._sync_pane_scroll(a,'vertical',32); self.assertEqual(b.v.value(),32)
        for fn in (w.end_comparison,w._cancel_search,w._cancel_compare,w._clear_compare_result): fn.assert_not_called()
        w.a_compare_panel.setChecked.assert_called_with(True)
    def test_restore_clamped_scroll(self):
        w,a,b=self.fixture(); a.v.v=450; a.h.v=400
        w.toggle_compared_panel(False); a.v.m=300; a.v.v=300; a.h.m=100; a.h.v=100
        def expand(): a.v.m=500; a.h.m=500
        w._pane_splitter.equalize.side_effect=expand
        w.toggle_compared_panel(True)
        self.assertEqual((a.v.v,a.h.v,b.v.v,b.h.v),(450,400,450,400))
    def test_close_secondary_dispatches_file_close_not_end(self):
        w,a,b=self.fixture(); w._clear_compared_data=Mock(); w._close_pane_file(b)
        w._clear_compared_data.assert_called_once_with(); w.end_comparison.assert_not_called()
    def test_open_existing_and_compare_reveal(self):
        w,a,b=self.fixture(); w.toggle_compared_panel(False)
        self.assertTrue(w._ensure_compare_page()); self.assertFalse(b.hidden)
        code=APP.read_text()
        self.assertIn('def run_comparison(self):\n        if not self.source or not self._compare_source or self._compare_thread: return\n        self._set_compare_panel_visible(True)',code)
        self.assertIn('for pane in (self._primary_pane,self._compared_pane):\n            if pane is not None and pane.source is not None and (pane._source_stale or pane.source.changed_on_disk()):',code)

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; live workspace lifecycle acceptance pending')
class QtWorkspace013(unittest.TestCase):
    def test_hidden_secondary_lifecycle(self):
        from beespector import app as runtime
        from beespector.jobs import has_jobs
        from beespector.bookmarks import BookmarkStore
        qt=QApplication.instance() or QApplication([]); qt.setQuitOnLastWindowClosed(False)
        def wait_for(fn):
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                qt.processEvents()
                if fn(): return
                time.sleep(.005)
            self.fail('Qt workspace timeout')
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td,'APPDATA':td}):
            a=Path(td)/'a'; b=Path(td)/'b'; a.write_bytes(b'abc'*4096); b.write_bytes(b'axc'*4096)
            with patch.object(runtime,'BOOKMARK_STORE',BookmarkStore(Path(td)/'bookmarks.json')):
                w=runtime.BeespectorWindow(); w.show()
                try:
                    w.open_path(a,w._primary_pane); w._load_compared(b); qt.processEvents()
                    primary,secondary=w._primary_pane,w._compared_pane; source=secondary.source
                    secondary.search_bar.set_state('text','axc'); secondary.view.set_selection(50,4)
                    w.run_comparison(); wait_for(lambda:not has_jobs(w)); result=w._compare_result; self.assertIsNotNone(result)
                    selection=secondary.view.selection_range(); w._activate_pane(secondary)
                    w.a_compare_panel.trigger(); qt.processEvents()
                    self.assertTrue(secondary.isHidden()); self.assertFalse(w.a_compare_panel.isChecked()); self.assertIs(w._active_pane,primary)
                    self.assertIs(secondary.source,source); self.assertIs(w._compare_result,result)
                    self.assertEqual(secondary.view.selection_range(),selection); self.assertEqual(secondary.search_bar.state(),('text','axc'))
                    self.assertTrue(w.a_compare_summary.isEnabled())
                    w._activate_pane(secondary); self.assertIs(w._active_pane,primary)
                    w.a_switch_layout.trigger(); qt.processEvents(); self.assertTrue(secondary.isHidden())
                    w.a_compare_panel.trigger(); qt.processEvents()
                    self.assertTrue(secondary.isVisible()); self.assertIs(secondary.source,source); self.assertIs(w._compare_result,result)
                    self.assertEqual(secondary.view.selection_range(),selection)
                    w.a_compare_panel.trigger(); b.write_bytes(b'changed'); w._check_external()
                    self.assertIsNone(w._compare_result); self.assertTrue(secondary.isHidden()); self.assertIs(secondary.source,source)
                    w.a_compare_panel.trigger(); w._activate_pane(secondary); w.a_close.trigger()
                    self.assertIs(w._compared_pane,secondary); self.assertIsNone(secondary.source); self.assertTrue(w.a_compare_panel.isChecked())
                    w._load_compared(b); w.a_compare_panel.trigger(); self.assertTrue(secondary.isHidden())
                    w.a_compare_now.trigger(); wait_for(lambda:not has_jobs(w)); self.assertTrue(w.a_compare_panel.isChecked()); self.assertIsNotNone(w._compare_result)
                    w.a_compare_panel.trigger(); w.a_close.trigger(); qt.processEvents()
                    self.assertIs(w._primary_pane,secondary); self.assertTrue(secondary.isVisible()); self.assertIsNone(w._compared_pane); self.assertEqual(secondary.role,'Primary')
                    w._load_compared(a); w.a_compare_panel.trigger(); w.a_compare_end.trigger(); qt.processEvents()
                    self.assertIsNone(w._compared_pane); self.assertIsNone(w._compare_result); self.assertFalse(w.a_compare_panel.isChecked()); self.assertIs(w._primary_pane,secondary)
                finally:
                    w.close(); wait_for(lambda:w not in runtime.WINDOWS)
