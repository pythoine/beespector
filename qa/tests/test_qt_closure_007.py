"""Live headless Qt tests. Skipped explicitly if PyQt6 cannot be imported."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM']='offscreen'
try:
    from PyQt6.QtCore import QObject, Qt, pyqtSignal
    from PyQt6.QtGui import QContextMenuEvent
    from PyQt6.QtCore import QPoint
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit
    QT_AVAILABLE=True
except ImportError:
    QT_AVAILABLE=False

@unittest.skipUnless(QT_AVAILABLE,'PyQt6 unavailable; live Qt acceptance pending')
class QtClosure007(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        cls.qt.setQuitOnLastWindowClosed(False)

    def wait_until(self, condition, timeout=5):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            self.qt.processEvents()
            if condition(): return
            time.sleep(.005)
        self.fail('Timed out waiting for Qt lifecycle condition')

    def test_retired_job_does_not_deliver_and_remains_owned(self):
        from beespector.jobs import Job, has_jobs
        from threading import Event
        gate=Event(); started=Event(); received=[]; owner=QObject()
        class Worker(QObject):
            done=pyqtSignal(object); failed=pyqtSignal(str)
            def run(self):
                started.set(); gate.wait(2); self.done.emit(2**40)
        job=Job(owner,Worker(),received.append,received.append,lambda:received.append('cleared'))
        job.start()
        try:
            self.wait_until(started.is_set); job.cancel(); self.assertTrue(has_jobs(owner))
        finally:
            gate.set(); self.wait_until(lambda:not has_jobs(owner))
        self.assertEqual(received,[])
        job=Job(owner,Worker(),received.append,received.append,lambda:received.append('cleared')); job.start()
        self.wait_until(lambda:not has_jobs(owner)); self.assertEqual(received,[2**40,'cleared'])

    def test_sparse_hexview_signals_preserve_large_offsets(self):
        from beespector.hex_view import HexView
        from beespector.byte_source import ByteSource
        from beespector.dialogs import GoToDialog, OffsetResultsDialog
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'large'; offset=4*1024**3+12
            with p.open('wb') as f: f.seek(offset); f.write(b'abc')
            view=HexView(); observed=[]; selections=[]; view.cursorChanged.connect(observed.append); view.selectionChanged.connect(lambda a,b:selections.append((a,b)))
            with ByteSource(p) as source:
                view.set_source(source); view.set_selection(offset,2)
                self.assertEqual(observed[-1],offset+1); self.assertEqual(selections[-1],(offset,offset+2))
                result=OffsetResultsDialog('Results'); jumps=[]; result.jumpRequested.connect(jumps.append); result.set_rows([(offset,'match')]); result.list.setCurrentRow(0); result._jump(); self.assertEqual(jumps,[offset]); result.close()
                goto=GoToDialog(); jumps=[]; goto.requested.connect(jumps.append); goto.requested.emit(offset); self.assertEqual(jumps,[offset]); goto.close()
                view.set_source(None)
            view.close()

    def test_search_keys_local_to_input(self):
        from beespector.app import SearchBar
        bar=SearchBar(); calls=[]; bar.requested.connect(lambda *a:calls.append(a)); bar.show(); bar.entry.setText('a'); bar.entry.setFocus()
        QTest.keyClick(bar.entry,Qt.Key.Key_Return); QTest.keyClick(bar.entry,Qt.Key.Key_Return,Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual([a[-1] for a in calls],['forward','backward'])
        dialog=QDialog(); entry=QLineEdit(dialog); entry.show(); dialog.show(); entry.setFocus(); QTest.keyClick(entry,Qt.Key.Key_Return)
        self.assertEqual(len(calls),2); dialog.close(); bar.close()

    def test_full_compare_invalidation_and_close(self):
        from beespector import app as runtime
        from beespector.jobs import has_jobs
        from beespector.bookmarks import BookmarkStore
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td}):
            a=Path(td)/'a'; b=Path(td)/'b'; a.write_bytes(b'abc'); b.write_bytes(b'axc')
            with patch.object(runtime,'BOOKMARK_STORE',BookmarkStore(Path(td)/'bookmarks.json')):
                w=runtime.BeespectorWindow(); w.show()
                try:
                    w.open_path(a,w._primary_pane); w._load_compared(b)
                    self.assertTrue(w.a_next.shortcut().isEmpty()); self.assertTrue(w.a_prev.shortcut().isEmpty())
                    event=QContextMenuEvent(QContextMenuEvent.Reason.Mouse,QPoint(3,3),QPoint(3,3))
                    self.assertFalse(w.eventFilter(w.view,event))
                    w.run_comparison(); self.wait_until(lambda:not has_jobs(w)); self.assertIsNotNone(w._compare_result)
                    b.write_bytes(b'replaced'); w._check_external(); self.assertIsNone(w._compare_result); self.assertFalse(w.a_compare_summary.isEnabled())
                    w._primary_pane.info_d._hash(); w.close(); self.wait_until(lambda:w not in runtime.WINDOWS); self.assertFalse(has_jobs(w))
                finally:
                    if w in runtime.WINDOWS: w.close(); self.wait_until(lambda:w not in runtime.WINDOWS)

    def test_searchbar_refinement_two_panes_and_library(self):
        from beespector import app as runtime
        from beespector.jobs import has_jobs
        from beespector.bookmarks import BookmarkStore
        from PyQt6.QtWidgets import QToolButton
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {'XDG_CONFIG_HOME':td, 'APPDATA':td}):
            a=Path(td)/'a'; b=Path(td)/'b'; a.write_bytes(b'...abc...abc'); b.write_bytes(b'.....xyz...xyz')
            with patch.object(runtime,'BOOKMARK_STORE',BookmarkStore(Path(td)/'bookmarks.json')):
                w=runtime.BeespectorWindow(); w.show()
                try:
                    w.open_path(a,w._primary_pane); w._load_compared(b)
                    primary,compared=w._primary_pane,w._compared_pane
                    w.set_toolbar_visibility('search',False)
                    self.assertTrue(primary.search_bar.isHidden()); self.assertTrue(compared.search_bar.isHidden())
                    w.activateWindow(); self.qt.processEvents()
                    w._activate_pane(primary); w.a_find.trigger(); self.qt.processEvents()
                    self.assertFalse(primary.search_bar.isHidden()); self.assertFalse(compared.search_bar.isHidden())
                    self.assertTrue(primary.search_bar.entry.hasFocus())
                    for pane in (primary,compared):
                        bar=pane.search_bar
                        self.assertEqual(len(bar.findChildren(QToolButton)), 3)
                        self.assertTrue(all(button in bar.findChildren(QToolButton) for button in (bar.prev,bar.next,bar.find_all)))
                        self.assertTrue(all(not button.icon().isNull() for button in (bar.prev,bar.next,bar.find_all)))
                    compared.search_bar.entry.setFocus(); self.qt.processEvents()
                    self.assertIs(w._active_pane,compared); w.a_find.trigger(); self.assertTrue(compared.search_bar.entry.hasFocus())
                    primary.search_bar.entry.setText('abc'); compared.search_bar.entry.setText('xyz')
                    with patch.object(primary.view,'center_on_offset',wraps=primary.view.center_on_offset) as center:
                        QTest.keyClick(primary.search_bar.entry,Qt.Key.Key_Return)
                        self.wait_until(lambda:not has_jobs(w)); self.assertEqual(primary.view.selection_range(),(3,6)); center.assert_called_with(3)
                    QTest.keyClick(compared.search_bar.entry,Qt.Key.Key_Return)
                    self.wait_until(lambda:not has_jobs(w)); self.assertEqual(compared.view.selection_range(),(5,8)); self.assertEqual(primary.view.selection_range(),(3,6))
                    compared.search_bar.next.click(); self.wait_until(lambda:not has_jobs(w)); self.assertEqual(compared.view.selection_range(),(11,14))
                    QTest.keyClick(compared.search_bar.entry,Qt.Key.Key_Return,Qt.KeyboardModifier.ShiftModifier)
                    self.wait_until(lambda:not has_jobs(w)); self.assertEqual(compared.view.selection_range(),(5,8))
                    compared.search_bar.find_all.click(); self.wait_until(lambda:not has_jobs(w))
                    self.assertEqual(compared.findall_d.list.count(),2); self.assertEqual(primary.findall_d.list.count(),0)
                    compared.findall_d.hide()
                    for layout in ('floating','left','right'):
                        w.set_library_layout(layout); self.qt.processEvents()
                        self.assertEqual(w.settings['library_layout'],layout)
                        self.assertEqual(w.library_d.isVisible(),layout=='floating')
                        self.assertEqual(w._library_sidebar.isVisible(),layout!='floating')
                    w.set_library_visible(False)
                finally:
                    w.close(); self.wait_until(lambda:w not in runtime.WINDOWS)
