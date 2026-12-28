"""Source-integrity regressions for 1.0.3, including actual headless method bodies."""
import ast
import hashlib
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from beespector.byte_source import ByteSource, SourceChangedError
from beespector.analysis_tools import range_checksums
from beespector.compare_engine import VisibleDifferenceProvider, compare_two
from beespector.metadata import metadata_snapshot
from beespector.search_engine import find_forward
from beespector.bookmarks import source_fingerprint
from test_hex_rendering_101 import make_view

PKG=Path(__file__).resolve().parents[2]

class Integrity103(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'source'; self.path.write_bytes(b'ABCD'*64)
        self.source=ByteSource(self.path); self.addCleanup(self.source.close)

    def test_eof_and_negative_arguments(self):
        self.assertEqual(self.source.read(254,99),b'CD')
        self.assertEqual(self.source.read(256,1),b'')
        with self.assertRaises(ValueError): self.source.read(-1,1)
        self.path.write_bytes(b'Z')
        with self.assertRaises(SourceChangedError): self.source.read(256,1)

    @unittest.skipIf(os.name=='nt','POSIX ctime is change time; Windows differs')
    def test_same_size_restored_mtime(self):
        st=self.path.stat(); self.path.write_bytes(b'Z'*256)
        os.utime(self.path,ns=(st.st_atime_ns,st.st_mtime_ns))
        if self.path.stat().st_ctime_ns==st.st_ctime_ns: self.skipTest('filesystem ctime did not advance')
        with self.assertRaises(SourceChangedError): self.source.read(0,4)
        self.assertTrue(self.source.changed_on_disk())

    @unittest.skipUnless(hasattr(os,'pread'),'pread-specific fault injection')
    def test_change_during_read(self):
        real=os.pread
        def mutate(fd,n,offset):
            data=real(fd,n,offset); self.path.write_bytes(b'Q'*128); return data
        with patch('beespector.byte_source.os.pread',side_effect=mutate):
            with self.assertRaises(SourceChangedError) as err: self.source.read(0,4)
        self.assertIs(err.exception.source,self.source)

    @unittest.skipUnless(hasattr(os,'pread'),'pread-specific fault injection')
    def test_short_reads_reassembled_and_early_eof_rejected(self):
        real=os.pread
        with patch('beespector.byte_source.os.pread',side_effect=lambda fd,n,off:real(fd,min(2,n),off)):
            self.assertEqual(self.source.read(0,8),b'ABCDABCD')
        with patch('beespector.byte_source.os.pread',return_value=b''):
            with self.assertRaises(SourceChangedError): self.source.read(0,4)
        with self.assertRaises(SourceChangedError): self.source.read(0,4)

    @unittest.skipUnless(hasattr(os,'pread'),'pread-specific fault injection')
    def test_io_error_is_sticky(self):
        with patch('beespector.byte_source.os.pread',side_effect=OSError('injected I/O failure')):
            with self.assertRaises(SourceChangedError) as err: self.source.read(0,4)
        self.assertIsInstance(err.exception.__cause__,OSError)
        self.assertTrue(self.source.changed_on_disk())
        with self.assertRaises(SourceChangedError): self.source.verified_clone()

    def test_clone_final_revalidation_and_cleanup(self):
        real=self.source.verify_unchanged
        with patch.object(self.source,'verify_unchanged',side_effect=[True,SourceChangedError(source=self.source)]) as check:
            with self.assertRaises(SourceChangedError): self.source.verified_clone()
        self.assertEqual(check.call_count,2)
        self.assertTrue(self.source.changed_on_disk())

    def test_cache_hit_cannot_return_old_bytes(self):
        view=make_view(); view.set_source(self.source)
        self.assertEqual(view._visible_block(0,4)[0],b'ABCD')
        self.path.write_bytes(b'X')
        with self.assertRaises(SourceChangedError): view._visible_block(0,4)

    def test_cached_comparison_detects_either_source_and_clears(self):
        other=Path(self.tmp.name)/'other'; other.write_bytes(b'ABCD')
        with ByteSource(other) as second:
            provider=VisibleDifferenceProvider(self.source,second)
            self.assertEqual(provider.mask(0,8),b'\0'*4+b'\1'*4)
            other.write_bytes(b'Q')
            with self.assertRaises(SourceChangedError) as err: provider.mask(0,8)
            self.assertIs(err.exception.source,second)
            self.assertIsNone(provider._key); self.assertEqual(provider._mask,b'')

    def test_compare_final_progress_cannot_publish_changed_result(self):
        other=Path(self.tmp.name)/'other'; other.write_bytes(b'ABCD'*64)
        with ByteSource(other) as second:
            def progress(done,total):
                if done==total: other.write_bytes(b'Z')
            with self.assertRaises(SourceChangedError): compare_two(self.source,second,progress=progress)

    def test_compare_empty_and_cancelled_tail(self):
        other=Path(self.tmp.name)/'empty'; other.touch()
        with ByteSource(other) as second:
            cancelled=[]
            self.assertIsNone(compare_two(self.source,second,progress=lambda *_:cancelled.append(True),cancelled=lambda:bool(cancelled)))
            other.write_bytes(b'Z')
            with self.assertRaises(SourceChangedError): compare_two(self.source,second)

    def test_checksum_cancellation_after_final_read(self):
        real=self.source.read; cancelled=[]
        def read(*args):
            data=real(*args); cancelled.append(True); return data
        with patch.object(self.source,'read',side_effect=read):
            self.assertIsNone(self.source.sha256(cancelled=lambda:bool(cancelled)))
            cancelled.clear()
            self.assertIsNone(range_checksums(self.source,0,256,cancelled=lambda:bool(cancelled)))

    def test_checksum_final_verification(self):
        real=self.source.read
        def read(*args):
            data=real(*args); self.path.write_bytes(b'X'); return data
        with patch.object(self.source,'read',side_effect=read):
            with self.assertRaises(SourceChangedError): range_checksums(self.source,0,256)

    def test_checksum_search_and_metadata_fail_after_change(self):
        self.assertEqual(self.source.sha256(),hashlib.sha256(b'ABCD'*64).hexdigest())
        self.assertEqual(find_forward(self.source,b'CD'),2)
        self.path.write_bytes(b'X')
        for fn in (lambda:self.source.sha256(),lambda:range_checksums(self.source,0,0),lambda:find_forward(self.source,b'CD'),lambda:metadata_snapshot(self.source),lambda:source_fingerprint(self.source)):
            with self.assertRaises(SourceChangedError): fn()

    def test_identity_and_root_manifest_contract(self):
        self.assertEqual(hashlib.sha256((PKG/'identity.json').read_bytes()).hexdigest(),IDENTITY_HASH)

    def test_deferred_error_exact_binding_and_deduplication(self):
        tree=ast.parse((PKG/'hex_view.py').read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='HexView')
        names={'_defer_read_error','_deliver_read_errors'}
        ns={}; exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'hex_view.py','exec'),ns)
        v=SimpleNamespace(source=self.source,_difference_provider=None,_invalidate_visible_cache=Mock(),_read_errors=[],_reported_sources=set(),_read_error_timer=Mock(),sourceReadFailed=Mock())
        err=SourceChangedError(source=self.source)
        ns['_defer_read_error'](v,err); ns['_defer_read_error'](v,err)
        self.assertEqual(len(v._read_errors),1)
        ns['_deliver_read_errors'](v); v.sourceReadFailed.emit.assert_called_once_with(self.source)
        v._reported_sources.clear(); ns['_defer_read_error'](v,err); v.source=object()
        ns['_deliver_read_errors'](v); self.assertEqual(v.sourceReadFailed.emit.call_count,1)

    def test_controller_ignores_replaced_source_and_revokes_current_once(self):
        tree=ast.parse((PKG/'app.py').read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='BeespectorWindow')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_source_read_failed')
        ns={'SOURCE_CHANGED_MESSAGE':'Reload required'}; exec(compile(ast.Module(body=[method],type_ignores=[]),'app.py','exec'),ns)
        pane=SimpleNamespace(source=self.source,_source_stale=False,_signature_cached=True,_signature='old',bookmark_fingerprint='old',last_pattern=b'old',role='Primary',view=Mock())
        w=SimpleNamespace(_closing=False,_primary_pane=pane,_compared_pane=None,_reset_pane_dialogs=Mock(),_cancel_search=Mock(),_cancel_analysis=Mock(),_cancel_compare=Mock(),_clear_compare_result=Mock(),_update_enabled=Mock(),sig_label=Mock(),statusBar=Mock())
        fn=ns['_source_read_failed']; fn(w,object()); self.assertFalse(pane._source_stale)
        fn(w,self.source); fn(w,self.source)
        self.assertTrue(pane._source_stale); self.assertFalse(pane._signature_cached); self.assertIsNone(pane._signature); self.assertIsNone(pane.bookmark_fingerprint)
        pane.view.invalidate_source_data.assert_called_once(); w._reset_pane_dialogs.assert_called_once_with(pane); w._clear_compare_result.assert_called_once(); self.assertTrue(self.source.changed_on_disk())


IDENTITY_HASH='c4956eceec4fe3dd11364d468edcdfdc55029fc472b5768af768a842be38dfa5'

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    from beespector.hex_view import HexView
    QT=True
except ImportError:
    QT=False

@unittest.skipUnless(QT,'PyQt6 unavailable; GUI source error acceptance pending')
class LiveIntegrity103(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        cls.qt.setQuitOnLastWindowClosed(False)

    def test_failed_copy_and_paint_do_not_publish_stale_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'source'; path.write_bytes(b'ABCD'*100)
            with ByteSource(path) as source:
                v=HexView(); v.resize(640,240); v.set_source(source); v.show(); self.qt.processEvents()
                errors=[]; v.sourceReadFailed.connect(errors.append)
                self.qt.clipboard().setText('sentinel'); path.write_bytes(b'X'); v.copy_selection(); v.viewport().repaint(); self.qt.processEvents()
                self.assertEqual(self.qt.clipboard().text(),'sentinel'); self.assertEqual(errors,[source]); v.set_source(None); v.close()

    def test_replacement_discards_pending_notification(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'a'; b=Path(td)/'b'; a.write_bytes(b'ABCD'); b.write_bytes(b'XYZ')
            with ByteSource(a) as first, ByteSource(b) as second:
                v=HexView(); v.set_source(first); errors=[]; v.sourceReadFailed.connect(errors.append)
                a.write_bytes(b'Z'); v.copy_selection(); v.set_source(second); self.qt.processEvents(); self.assertEqual(errors,[]); v.close()
