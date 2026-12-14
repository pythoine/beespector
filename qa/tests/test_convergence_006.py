"""Behavioural closure tests for the 0.0.6 technical port."""
import ast
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from beespector import REPOSITORY_URL, ISSUES_URL
from beespector.byte_source import ByteSource, SourceChangedError
from beespector.analysis_tools import atomic_write_bytes, export_range
from beespector.metadata import (filesystem_metadata, metadata_snapshot, embedded_metadata,
    serialise_metadata_snapshot, MAX_ZIP_MEMBERS, MAX_ZIP_CENTRAL_DIRECTORY)
from beespector.signatures import identify_source, SIGNATURES, library_rows

ROOT = Path(__file__).resolve().parents[2]


class Convergence006Tests(unittest.TestCase):
    def test_metadata_descriptor_and_replaced_path_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'sample.bin'; p.write_bytes(b'original')
            with ByteSource(p) as source:
                inode=os.fstat(source.fileno()).st_ino
                p.rename(p.with_name('old.bin')); p.write_bytes(b'replacement')
                self.assertEqual(dict(filesystem_metadata(source))['Inode'],str(inode))
                with self.assertRaises(SourceChangedError): metadata_snapshot(source)

    def test_metadata_in_place_change_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'sample.bin'; p.write_bytes(b'original')
            with ByteSource(p) as source:
                p.write_bytes(b'new content with different size')
                with self.assertRaises(SourceChangedError): metadata_snapshot(source)

    def test_json_preserves_duplicate_properties_and_order(self):
        snap={'Embedded Metadata':[('Comment','one'),('Comment','two')], 'Integrity':[('SHA-256','abc')]}
        self.assertEqual(serialise_metadata_snapshot(snap),{'schema':1,'sections':[
            {'name':'Embedded Metadata','items':[{'property':'Comment','value':'one'},{'property':'Comment','value':'two'}]},
            {'name':'Integrity','items':[{'property':'SHA-256','value':'abc'}]}]})

    def test_normal_zip_and_zip64_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            for zip64 in (False,True):
                p=Path(td)/f'{zip64}.docx'
                with patch.object(zipfile,'ZIP64_LIMIT',1 if zip64 else zipfile.ZIP64_LIMIT):
                    with zipfile.ZipFile(p,'w') as archive:
                        archive.writestr('[Content_Types].xml','types')
                        archive.writestr('word/document.xml','document')
                with ByteSource(p) as source:
                    rows=dict(embedded_metadata(source))
                self.assertEqual(rows['Format'],'ZIP-family container',rows)
                self.assertEqual(rows['Likely container subtype (member-name hints)'],'DOCX/ZIP container',rows)
                self.assertEqual(rows['Members'],'2')

    def test_oversized_zip_count_skipped_before_zipfile(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'large.zip'
            p.write_bytes(b'PK\x03\x04'+struct.pack('<4s4H2LH',b'PK\x05\x06',0,0,MAX_ZIP_MEMBERS+1,MAX_ZIP_MEMBERS+1,0,4,0))
            with ByteSource(p) as source, patch('zipfile.ZipFile') as parser:
                self.assertIn('exceeds inspection limits',dict(embedded_metadata(source))['Archive metadata'])
                parser.assert_not_called()

    def test_oversized_central_directory_skipped_before_zipfile(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'large.zip'; size=MAX_ZIP_CENTRAL_DIRECTORY+1
            with p.open('wb') as out:
                out.write(b'PK\x03\x04'); out.seek(4+size)
                out.write(struct.pack('<4s4H2LH',b'PK\x05\x06',0,0,1,1,size,4,0))
            with ByteSource(p) as source, patch('zipfile.ZipFile') as parser:
                self.assertIn('exceeds inspection limits',dict(embedded_metadata(source))['Archive metadata'])
                parser.assert_not_called()

    def test_forged_member_count_rejected_before_zipfile(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'forged.zip'
            with zipfile.ZipFile(p,'w') as archive:
                archive.writestr('a','a'); archive.writestr('b','b')
            data=bytearray(p.read_bytes()); eocd=data.rfind(b'PK\x05\x06'); struct.pack_into('<2H',data,eocd+8,1,1); p.write_bytes(data)
            with ByteSource(p) as source, patch('zipfile.ZipFile') as parser:
                self.assertIn('member count disagrees',dict(embedded_metadata(source))['Archive metadata'])
                parser.assert_not_called()

    def test_zip64_locator_cannot_bypass_preflight(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'large.zip'; size=MAX_ZIP_CENTRAL_DIRECTORY+1
            with p.open('wb') as out:
                out.write(b'PK\x03\x04'); out.seek(4+size); end=out.tell()
                out.write(struct.pack('<4sQ2H2L4Q',b'PK\x06\x06',44,45,45,0,0,1,1,size,4))
                out.write(struct.pack('<4sLQL',b'PK\x06\x07',0,end,1))
                # Non-saturated legacy fields would bypass a sentinel-only check.
                out.write(struct.pack('<4s4H2LH',b'PK\x05\x06',0,0,1,1,0,4,0))
            with ByteSource(p) as source, patch('zipfile.ZipFile') as parser:
                self.assertIn('exceeds inspection limits',dict(embedded_metadata(source))['Archive metadata'])
                parser.assert_not_called()

    def test_signature_positive_versions_and_truncated_near_misses(self):
        cases=[('a.vmdk',b'KDMV','VMware VMDK'),('a.e01',bytes.fromhex('455646090D0AFF00'),'EnCase EWF v1'),('a.ex01',bytes.fromhex('455646320D0A8100'),'EnCase EWF v2')]
        cases += [(f'a{v}.qcow2',b'QFI\xfb'+struct.pack('>I',v),name) for v,name in [(1,'QCOW image v1'),(2,'QCOW2 image v2'),(3,'QCOW2 image v3')]]
        with tempfile.TemporaryDirectory() as td:
            for i,(name,magic,expected) in enumerate(cases):
                p=Path(td)/name; p.write_bytes(magic+b'\0'*64)
                with ByteSource(p) as source: self.assertEqual(identify_source(source).name,expected)
                p.write_bytes(magic[:-1]+b'\0'*64 if magic[-1]!=0 else magic[:-2]+b'\0'*64)
                with ByteSource(p) as source:
                    sig=identify_source(source)
                    self.assertTrue(sig is None or sig.name!=expected,name)
            p=Path(td)/'old.e01'; p.write_bytes(b'EVF'+b'\0'*64)
            with ByteSource(p) as source:
                sig=identify_source(source); self.assertTrue(sig is None or sig.name!='EnCase EWF v1')
            p=Path(td)/'old.qcow2'; p.write_bytes(b'QFI'+b'\0'*64)
            with ByteSource(p) as source:
                sig=identify_source(source); self.assertTrue(sig is None or not sig.name.startswith('QCOW'))

    def test_vhd_footer_not_header(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'disk.vhd'; p.write_bytes(b'\0'*512+b'conectix'+b'\0'*504)
            with ByteSource(p) as source: self.assertEqual(identify_source(source).name,'Virtual PC VHD')
            p.write_bytes(b'conectix'+b'\0'*1016)
            with ByteSource(p) as source:
                sig=identify_source(source); self.assertTrue(sig is None or sig.name!='Virtual PC VHD')

    def test_export_protects_other_open_source_and_aliases(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a=root/'a'; b=root/'b'; a.write_bytes(b'aaaa'); b.write_bytes(b'bbbb')
            alias=root/'alias'; os.link(b,alias)
            with ByteSource(a) as primary, ByteSource(b) as compared:
                protected=lambda:[primary,compared]
                for target in (b,alias):
                    with self.assertRaises(ValueError): atomic_write_bytes(primary,target,b'json',protected_sources=protected)
                    with self.assertRaises(ValueError): export_range(primary,0,4,target,protected_sources=protected)
                with self.assertRaises(ValueError): export_range(compared,0,4,a,protected_sources=protected)
                output=root/'out'; export_range(primary,0,4,output,protected_sources=protected)
                self.assertEqual(output.read_bytes(),b'aaaa')
            self.assertEqual(b.read_bytes(),b'bbbb'); self.assertEqual(a.read_bytes(),b'aaaa')

    def test_export_rechecks_newly_opened_target_at_commit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a=root/'a'; b=root/'b'; a.write_bytes(b'aaaa'); b.write_bytes(b'bbbb')
            with ByteSource(a) as primary, ByteSource(b) as compared:
                protected=[]
                def progress(*_): protected.append(compared)
                with self.assertRaises(ValueError): export_range(primary,0,4,b,progress=progress,protected_sources=lambda:protected)
            self.assertEqual(b.read_bytes(),b'bbbb'); self.assertEqual(set(root.iterdir()),{a,b})

    def test_repository_and_catalogue_identity(self):
        self.assertEqual(REPOSITORY_URL,'https://github.com/brunonlinespace/beespector')
        self.assertEqual(ISSUES_URL,REPOSITORY_URL+'/issues')
        self.assertEqual(len(SIGNATURES),259); self.assertEqual(len(library_rows()),270)

    def test_main_constructs_independent_windows_for_every_path(self):
        # Exercise the actual entry function without requiring a Qt installation.
        tree=ast.parse((ROOT/'app.py').read_text()); fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        created=[]
        class App:
            def __init__(self,args): self.args=args
            def arguments(self): return self.args
            def __getattr__(self,name): return lambda *args: None
            def exec(self): return 0
        class Window:
            def __init__(self,path): created.append(path)
            def _update_enabled(self): pass
            def show(self): pass
        env=dict(QApplication=App,BeespectorWindow=Window,sys=sys,ICON_PATH=Path('/nonexistent-beespector-test-icon'),APP_NAME='Beespector',APP_VERSION='0.1.0',APPSTREAM_ID='beespector',ORGANISATION='test',ORGANISATION_DOMAIN='test')
        cleanup=[]
        env.update(uninstall_dialog_theme_filter=lambda:cleanup.append('filter'),
                   QCoreApplication=type('Core',(),{'sendPostedEvents':staticmethod(lambda *args:cleanup.append('deferred'))}),
                   QEvent=type('Event',(),{'Type':type('Type',(),{'DeferredDelete':52})}))
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'app.py','exec'),env)
        self.assertEqual(env['main'](['first file.bin','second.bin','third.bin']),0)
        self.assertEqual(created,['first file.bin','second.bin','third.bin'])
        created.clear(); env['main']([]); self.assertEqual(created,[None])
        created.clear(); env['main'](['--','-leading-dash.bin']); self.assertEqual(created,['-leading-dash.bin'])
        self.assertEqual(cleanup,['filter','deferred']*3)


if __name__=='__main__': unittest.main()
