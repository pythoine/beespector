import os
import tempfile
import unittest
from pathlib import Path

from beespector.analysis_tools import atomic_write_bytes, export_range
from beespector.byte_source import ByteSource, SourceChangedError, SOURCE_CHANGED_MESSAGE


ROOT = Path(__file__).resolve().parents[2]
APP_SOURCE = (ROOT / 'app.py').read_text(encoding='utf-8')
DIALOG_SOURCE = (ROOT / 'dialogs.py').read_text(encoding='utf-8')


class SourceIntegrity005Tests(unittest.TestCase):
    def test_direct_hardlink_and_symlink_outputs_are_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source_path = root / 'source.bin'
            source_path.write_bytes(b'ORIGINAL')
            hard = root / 'hard.bin'
            os.link(source_path, hard)
            with ByteSource(source_path) as source:
                self.assertTrue(source.same_file(source_path))
                self.assertTrue(source.same_file(hard))
                with self.assertRaises(ValueError):
                    export_range(source, 0, 4, source_path)
                with self.assertRaises(ValueError):
                    export_range(source, 0, 4, hard)
                with self.assertRaises(ValueError):
                    atomic_write_bytes(source, hard, b'NO')
                if os.name != 'nt':
                    link = root / 'link.bin'
                    link.symlink_to(source_path.name)
                    self.assertTrue(source.same_file(link))
                    with self.assertRaises(ValueError):
                        atomic_write_bytes(source, link, b'NO')
            self.assertEqual(source_path.read_bytes(), b'ORIGINAL')

    def test_atomic_write_and_range_export_preserve_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source_path = root / 'source.bin'
            source_path.write_bytes(bytes(range(32)))
            out1 = root / 'range.bin'
            out2 = root / 'metadata.json'
            with ByteSource(source_path) as source:
                export_range(source, 4, 8, out1)
                atomic_write_bytes(source, out2, b'{"ok":true}\n')
            self.assertEqual(source_path.read_bytes(), bytes(range(32)))
            self.assertEqual(out1.read_bytes(), bytes(range(4, 12)))
            self.assertEqual(out2.read_bytes(), b'{"ok":true}\n')
            self.assertFalse(any(p.name.endswith('.beespector.tmp') for p in root.iterdir()))

    def test_verified_clone_is_same_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'sample.bin'
            path.write_bytes(b'abcdef')
            with ByteSource(path) as source, source.verified_clone() as clone:
                self.assertEqual(clone.snapshot.identity_tuple(), source.snapshot.identity_tuple())
                self.assertEqual(clone.read(0, 6), b'abcdef')
                self.assertTrue(clone.verify_unchanged())

    def test_path_replacement_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / 'sample.bin'
            old = root / 'old.bin'
            path.write_bytes(b'AAAA')
            with ByteSource(path) as source:
                os.replace(path, old)
                path.write_bytes(b'BBBB')
                with self.assertRaises(SourceChangedError):
                    source.read(0, 4)
                with self.assertRaises(SourceChangedError):
                    source.verified_clone()
                with self.assertRaises(SourceChangedError):
                    source.verify_unchanged()
                self.assertTrue(source.changed_on_disk())

    def test_in_place_modification_is_detected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'sample.bin'
            path.write_bytes(b'AAAA')
            with ByteSource(path) as source:
                path.write_bytes(b'BBBBBBBB')
                with self.assertRaises(SourceChangedError):
                    source.verify_unchanged()
                self.assertTrue(source.changed_on_disk())

    def test_worker_contract_uses_sources_not_path_reopens(self):
        self.assertIn('def __init__(self,source,pattern,start,direction)', APP_SOURCE)
        self.assertIn('with self.source.verified_clone() as s:', APP_SOURCE)
        self.assertIn('worker=SearchWorker(pane.source,bytes(pattern)', APP_SOURCE)
        self.assertIn('def __init__(self,source,kind,args)', APP_SOURCE)
        self.assertIn('with self.source.verified_clone() as source:', APP_SOURCE)
        self.assertIn('worker=AnalysisWorker(pane.source,kind,args)', APP_SOURCE)
        self.assertNotIn('SearchWorker(str(pane.source.path)', APP_SOURCE)
        self.assertNotIn('AnalysisWorker(str(pane.source.path)', APP_SOURCE)

    def test_dual_pane_and_detach_use_source_identity(self):
        self.assertIn('other.source.same_file(new.path)', APP_SOURCE)
        self.assertIn('if self.source.same_file(resolved):', APP_SOURCE)
        self.assertIn('try: pane.source.verify_unchanged()', APP_SOURCE)
        self.assertIn('QMessageBox.warning(self,"Detach File",str(exc))', APP_SOURCE)

    def test_comparison_worker_verifies_both_sources(self):
        self.assertIn('def __init__(self,primary_source,compared_source,index_limit)', APP_SOURCE)
        self.assertIn('with self.primary_source.verified_clone() as a, self.compared_source.verified_clone() as b:', APP_SOURCE)
        self.assertIn('a.verify_unchanged(); b.verify_unchanged()', APP_SOURCE)
        self.assertIn('worker=CompareWorker(self.source,self._compare_source,limit)', APP_SOURCE)
        self.assertNotIn('CompareWorker(str(self.source.path)', APP_SOURCE)

    def test_results_are_reverified_before_gui_acceptance(self):
        self.assertIn('self._analysis_source=pane.source', APP_SOURCE)
        self.assertIn('pane.source is not source', APP_SOURCE)
        self.assertIn('source.verify_unchanged()', APP_SOURCE)
        self.assertIn('self._search_source=pane.source', APP_SOURCE)
        self.assertGreaterEqual(APP_SOURCE.count('source.verify_unchanged()'), 2)
        self.assertIn('if not self.source or not self._compare_source or self.source.changed_on_disk() or self._compare_source.changed_on_disk():', APP_SOURCE)

    def test_metadata_export_and_hash_use_open_source_identity(self):
        self.assertIn('atomic_write_bytes(self.source,path,payload,protected_sources=self._protected_sources)', DIALOG_SOURCE)
        self.assertIn('def __init__(self,source: ByteSource)', DIALOG_SOURCE)
        self.assertIn('with self.source.verified_clone() as s:', DIALOG_SOURCE)
        self.assertIn('w=HashWorker(self.source)', DIALOG_SOURCE)
        self.assertNotIn('w=HashWorker(self.path)', DIALOG_SOURCE)

    def test_source_change_message_is_stable(self):
        self.assertEqual(SOURCE_CHANGED_MESSAGE, 'File changed on disk — Reload required.')
        self.assertIn('msg==SOURCE_CHANGED_MESSAGE', APP_SOURCE)


if __name__ == '__main__':
    unittest.main()
