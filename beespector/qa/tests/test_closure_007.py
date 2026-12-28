"""Real filesystem and pure-Python regression gates for the 0.0.7 closure."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from beespector.byte_source import ByteSource, SourceChangedError
from beespector.analysis_tools import export_range
from beespector.bookmarks import BookmarkStore
from beespector.settings import load_settings, save_settings, config_path
from beespector.search_engine import find_forward

ROOT=Path(__file__).resolve().parents[2]
class Closure007(unittest.TestCase):
    @unittest.skipUnless(hasattr(os,'mkfifo'),'POSIX FIFO fixture')
    def test_fifo_is_rejected_without_writer(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'pipe'; os.mkfifo(p)
            code='from beespector.byte_source import ByteSource\nimport sys\ntry: ByteSource(sys.argv[1])\nexcept ValueError: sys.exit(0)\nsys.exit(1)'
            proc=subprocess.run([sys.executable,'-c',code,str(p)],cwd=ROOT.parent,timeout=3)
            self.assertEqual(proc.returncode,0)

    @unittest.skipUnless(hasattr(os,'mkfifo') and hasattr(os,'O_NONBLOCK'),'POSIX special-file race')
    def test_fifo_substituted_after_precheck(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'file'; p.write_bytes(b'hello')
            real_open=os.open; switched=False
            def replace_then_open(path,flags,*args):
                nonlocal switched
                self.assertTrue(flags & os.O_NONBLOCK)
                if not switched: p.unlink(); os.mkfifo(p); switched=True
                return real_open(path,flags,*args)
            with patch('beespector.byte_source.os.open',side_effect=replace_then_open):
                with self.assertRaises(ValueError): ByteSource(p)

    def test_retargeted_original_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'a'; b=Path(td)/'b'; link=Path(td)/'link'
            a.write_bytes(b'a'); b.write_bytes(b'b'); link.symlink_to(a)
            with ByteSource(link) as source:
                link.unlink(); link.symlink_to(b)
                with self.assertRaises(SourceChangedError): source.verify_unchanged()
                with self.assertRaises(SourceChangedError): source.verified_clone()
                with self.assertRaises(SourceChangedError): source.read(0,1)

    def test_cancel_after_final_progress_leaves_target_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'a'; b=Path(td)/'b'; a.write_bytes(b'1234'); b.write_bytes(b'original')
            cancelled=[]
            with ByteSource(a) as source:
                with self.assertRaises(InterruptedError): export_range(source,0,4,b,progress=lambda *args:cancelled.append(True),cancelled=lambda:bool(cancelled))
            self.assertEqual(b.read_bytes(),b'original'); self.assertEqual(set(Path(td).iterdir()),{a,b})

    def test_bookmarks_keep_independent_mutations_and_protect_inspected_database(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'bookmarks.json'; victim=Path(td)/'victim'; victim.write_bytes(b'untouched'); os.link(victim,db.with_suffix('.tmp'))
            a,b=BookmarkStore(db),BookmarkStore(db)
            a.add('x',100,1,'one'); b.add('x',100,2,'two')
            self.assertEqual([row.offset for row in a.list('x',100)],[1,2]); self.assertEqual(victim.read_bytes(),b'untouched')
            with ByteSource(db) as source:
                before=source.read(0,source.size)
                with self.assertRaises(ValueError): b.add('x',100,3)
                self.assertEqual(db.read_bytes(),before)
            a.remove('x',100,1); self.assertEqual([row.offset for row in b.list('x',100)],[2])

    def test_concurrent_process_bookmarks(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'bookmarks.json'
            code='from beespector.bookmarks import BookmarkStore\nfrom pathlib import Path\nimport sys\ns=BookmarkStore(Path(sys.argv[1])); start=int(sys.argv[2])\nfor i in range(start,start+20): s.add("x",1000,i)'
            procs=[subprocess.Popen([sys.executable,'-c',code,str(db),str(i*20)],cwd=ROOT.parent) for i in range(3)]
            try:
                for proc in procs: self.assertEqual(proc.wait(timeout=10),0)
            finally:
                for proc in procs:
                    if proc.poll() is None: proc.kill(); proc.wait()
            self.assertEqual([row.offset for row in BookmarkStore(db).list('x',1000)],list(range(60)))

    def test_settings_key_merge_and_internal_target_protection(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'XDG_CONFIG_HOME':td}):
            a=load_settings(); b=load_settings(); a0=a.copy(); b0=b.copy()
            a['show_ascii']=False; b['font_size']=16
            save_settings(a,baseline=a0); save_settings(b,baseline=b0)
            self.assertFalse(load_settings()['show_ascii']); self.assertEqual(load_settings()['font_size'],16)
            db=config_path(); victim=Path(td)/'victim'; victim.write_bytes(b'untouched'); os.link(victim,db.with_suffix('.tmp'))
            save_settings(b,baseline=b0); self.assertEqual(victim.read_bytes(),b'untouched')
            with ByteSource(db) as source:
                before=source.read(0,source.size)
                with self.assertRaises(ValueError): save_settings(a)
                self.assertEqual(db.read_bytes(),before)

    def test_sparse_large_offset_search_and_bookmark(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'large'; pos=4*1024**3+123
            with p.open('wb') as f: f.seek(pos); f.write(b'MARKER')
            with ByteSource(p) as source:
                self.assertEqual(find_forward(source,b'MARKER',pos-5),pos)
                out=Path(td)/'out'; export_range(source,pos,6,out); self.assertEqual(out.read_bytes(),b'MARKER')
                store=BookmarkStore(Path(td)/'db'); store.add('large',source.size,pos); self.assertEqual(store.list('large',source.size)[0].offset,pos)

    def test_job_and_interaction_contracts(self):
        app=(ROOT/'app.py').read_text(); dialogs=(ROOT/'dialogs.py').read_text(); jobs=(ROOT/'jobs.py').read_text()
        self.assertNotIn('.wait(',app+dialogs); self.assertIn('if has_jobs(self):',app)
        self.assertIn('self.cancelled.set()',jobs); self.assertIn('_JOBS.discard(self)',jobs)
        self.assertIn('_compare_job_sources',app); self.assertIn('def _comparison_valid',app)
        self.assertIn('verified_source=clone',app); self.assertNotIn('_show_toolbar_context(event.globalPos())',app)
        self.assertNotIn('pyqtSignal(int)',dialogs+(ROOT/'hex_view.py').read_text()); self.assertIn('progress=pyqtSignal(object,object)',app)
