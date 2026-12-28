"""1.0.2 ELF header and matched-signature regressions (no Qt required)."""
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from beespector.byte_source import ByteSource
from beespector.elf_core import parse_elf_header, PN_XNUM, SHN_XINDEX, SHN_LORESERVE
from beespector.metadata import embedded_metadata, identification_metadata, metadata_snapshot, _elf_metadata
from beespector.signatures import identify_source, identify_source_match, library_rows


def elf(cls=2, endian='<', **overrides):
    size, phsize, shsize = (52, 32, 40) if cls == 1 else (64, 56, 64)
    fields = dict(type=2, machine=62, version=1, entry=0, phoff=0, shoff=0,
                  flags=0, ehsize=size, phentsize=phsize, phnum=0,
                  shentsize=shsize, shnum=0, shstrndx=0)
    fields.update(overrides)
    ident = b'\x7fELF' + bytes((cls, 1 if endian == '<' else 2, 1, 3)) + bytes(8)
    return ident + struct.pack(endian + ('HHIIIIIHHHHHH' if cls == 1 else 'HHIQQQIHHHHHH'), *fields.values())


def section_zero(cls=2, endian='<', *, count=0, index=0, phnum=0):
    return struct.pack(endian + ('IIIIIIIIII' if cls == 1 else 'IIQQQQIIQQ'),
                       0, 0, 0, 0, 0, count, index, phnum, 0, 0)


class SparseSource:
    """A huge synthetic source; only small explicitly supplied blocks exist."""
    def __init__(self, size, blocks, name='file.elf'):
        self.size, self.blocks, self.path = size, blocks, Path(name)
        self.reads = []
    def read(self, offset, length):
        self.reads.append((offset, length))
        assert 0 <= offset and 0 <= length <= 1024
        result = bytearray(max(0, min(length, self.size-offset)))
        for at, blob in self.blocks.items():
            start, end = max(at, offset), min(at+len(blob), offset+len(result))
            if start < end:
                result[start-offset:end-offset] = blob[start-at:end-at]
        return bytes(result)


class ELF102Tests(unittest.TestCase):
    def test_valid_classes_and_byte_orders(self):
        for cls in (1, 2):
            for endian in ('<', '>'):
                with self.subTest(cls=cls, endian=endian):
                    blob = elf(cls, endian)
                    with tempfile.TemporaryDirectory() as td:
                        p = Path(td)/'sample.elf'; p.write_bytes(blob)
                        with ByteSource(p) as src:
                            rows = dict(metadata_snapshot(src)['Embedded Metadata'])
                    self.assertEqual(rows['Class'], '32-bit' if cls == 1 else '64-bit')
                    self.assertEqual(rows['Endianness'], 'Little endian' if endian == '<' else 'Big endian')
                    self.assertEqual(rows['Architecture'], 'x86-64')
                    self.assertIn('payloads not validated', rows['Status'])

    def test_invalid_identification(self):
        for index, value in ((4, 0), (4, 3), (5, 0), (5, 3), (6, 0), (6, 2)):
            with self.subTest(index=index, value=value):
                blob = bytearray(elf()); blob[index] = value
                rows = dict(embedded_metadata(SparseSource(len(blob), {0:blob})))
                self.assertEqual(rows['Format'], 'ELF')
                self.assertTrue(rows['Status'].startswith('Invalid ELF:'))
                self.assertNotIn('Architecture', rows)

    def test_original_incomplete_fixture_rejected(self):
        blob = bytearray(64); blob[:8] = b'\x7fELF\x02\x01\x01\x03'
        blob[16:18] = (2).to_bytes(2,'little'); blob[18:20] = (62).to_bytes(2,'little')
        rows = dict(embedded_metadata(SparseSource(len(blob), {0:blob})))
        self.assertIn('Unsupported ELF object version 0', rows['Status'])
        self.assertNotIn('Object type', rows)

    def test_header_size_and_object_version(self):
        for cls in (1, 2):
            for args in (dict(version=0),dict(version=2),dict(ehsize=0),dict(ehsize=65)):
                blob = elf(cls, **args)
                self.assertEqual(parse_elf_header(blob, file_size=len(blob)).status,'invalid')

    def test_truncated_header(self):
        for cls in (1, 2):
            blob = elf(cls)
            for n in range(1,len(blob)):
                with self.subTest(cls=cls,n=n):
                    self.assertEqual(parse_elf_header(blob[:n], file_size=n).status,'invalid')
        self.assertEqual(parse_elf_header(b'not ELF').status,'not_elf')
        self.assertEqual(parse_elf_header(b'').status,'not_elf')

    def test_architectures(self):
        machines = {3:'x86',8:'MIPS',20:'PowerPC',21:'PowerPC64',40:'ARM',62:'x86-64',183:'AArch64',243:'RISC-V',258:'LoongArch',65534:'Machine 65534'}
        for code, expected in machines.items():
            blob = elf(machine=code)
            self.assertEqual(dict(embedded_metadata(SparseSource(len(blob), {0:blob})))['Architecture'],expected)

    def test_normal_table_bounds(self):
        for cls in (1,2):
            hs, ps, ss = (52,32,40) if cls==1 else (64,56,64)
            blob = elf(cls,phoff=hs,phnum=2,shoff=hs+2*ps,shnum=2,shstrndx=1)
            size=hs+2*ps+2*ss
            self.assertEqual(parse_elf_header(blob,file_size=size).status,'valid')
            self.assertEqual(parse_elf_header(blob,file_size=size-1).status,'invalid')
            for kwargs in (dict(phoff=0,phnum=1),dict(phoff=hs,phnum=1,phentsize=ps-1),
                           dict(phoff=hs,phnum=1000),dict(shoff=0,shnum=1),
                           dict(shoff=hs,shnum=1,shentsize=ss-1),dict(shoff=hs,shnum=2,shstrndx=2)):
                self.assertEqual(parse_elf_header(elf(cls,**kwargs),file_size=size).status,'invalid')

    def test_extended_numbering_bounded_integration(self):
        for cls in (1,2):
            for endian in ('<','>'):
                hs,ps,ss=(52,32,40) if cls==1 else (64,56,64)
                count=SHN_LORESERVE+1; phnum=PN_XNUM; index=SHN_LORESERVE
                shoff=hs+ps*phnum; size=shoff+ss*count
                blob=elf(cls,endian,phoff=hs,phnum=PN_XNUM,shoff=shoff,shnum=0,shstrndx=SHN_XINDEX)
                z=section_zero(cls,endian,count=count,index=index,phnum=phnum)
                pending=parse_elf_header(blob,file_size=size)
                self.assertEqual((pending.status,pending.section_zero_offset,pending.section_zero_entry_size),('needs_section_zero',shoff,ss))
                resolved=parse_elf_header(blob,file_size=size,section_zero=z)
                self.assertEqual((resolved.status,resolved.program_header_count),('valid',phnum))
                src=SparseSource(size,{0:blob,shoff:z})
                rows=dict(embedded_metadata(src))
                self.assertIn('payloads not validated',rows['Status'])
                self.assertIn((shoff,ss),src.reads)
                self.assertEqual(sum(o==shoff for o,n in src.reads),1)
                src.reads.clear()
                self.assertEqual(dict(_elf_metadata(src)),rows)
                self.assertEqual(src.reads,[(0,64),(shoff,ss)])
                self.assertEqual(parse_elf_header(blob,file_size=size-1,section_zero=z).status,'invalid')

    def test_reserved_direct_encodings(self):
        for reserved in (SHN_LORESERVE,0xff01,0xfffe,0xffff):
            self.assertEqual(parse_elf_header(elf(shoff=64,shnum=reserved),file_size=10000000).status,'invalid')
        for reserved in (SHN_LORESERVE,0xff01,0xfffe):
            self.assertEqual(parse_elf_header(elf(shoff=64,shnum=2,shstrndx=reserved),file_size=10000000).status,'invalid')

    def test_malformed_extended_numbering(self):
        for cls in (1,2):
            hs,ps,ss=(52,32,40) if cls==1 else (64,56,64)
            shoff=hs+ps*PN_XNUM
            blob=elf(cls,phoff=hs,phnum=PN_XNUM,shoff=shoff,shnum=0,shstrndx=SHN_XINDEX)
            size=shoff+ss*(SHN_LORESERVE+1)
            for values in (dict(count=SHN_LORESERVE-1,index=SHN_LORESERVE,phnum=PN_XNUM),
                           dict(count=SHN_LORESERVE+1,index=SHN_LORESERVE-1,phnum=PN_XNUM),
                           dict(count=SHN_LORESERVE+1,index=SHN_LORESERVE+1,phnum=PN_XNUM),
                           dict(count=SHN_LORESERVE+1,index=SHN_LORESERVE,phnum=PN_XNUM-1)):
                self.assertEqual(parse_elf_header(blob,file_size=size,section_zero=section_zero(cls,**values)).status,'invalid')
            self.assertEqual(parse_elf_header(blob,file_size=size,section_zero=b'\0'*(ss-1)).status,'invalid')
            self.assertEqual(parse_elf_header(blob,file_size=shoff+ss-1).status,'invalid')
        self.assertEqual(parse_elf_header(elf(phnum=PN_XNUM),file_size=64).status,'invalid')
        self.assertEqual(parse_elf_header(elf(shstrndx=SHN_XINDEX),file_size=64).status,'invalid')


class Signature102Tests(unittest.TestCase):
    def test_hdf5_alternative_offsets_and_single_read_per_offset(self):
        magic=bytes.fromhex('894844460D0A1A0A')
        for offset in (0,512,1024,2048,4096,8192,16384,32768,65536):
            with self.subTest(offset=offset):
                src=SparseSource(65544,{offset:magic},'sample.h5')
                rows=dict(identification_metadata(src))
                self.assertEqual(rows['Likely signature'],'HDF5')
                self.assertEqual(rows['Signature offset'],f'0x{offset:X}' if offset>=10 else str(offset))
                self.assertEqual(len(src.reads),len({o for o,n in src.reads}))
        src=SparseSource(65544,{512:magic,65536:magic},'sample.h5')
        self.assertEqual(identify_source_match(src)[1],512)
        self.assertIn('0x10000',next(r[4] for r in library_rows() if r[1]=='HDF5'))

    def test_end_relative_signatures(self):
        for name,magic,expected in [('disk.dmg',b'koly','Apple DMG'),('disk.vhd',b'conectix','Virtual PC VHD')]:
            for size in (512,1024,4097):
                offset=size-512
                src=SparseSource(size,{offset:magic},name)
                rows=dict(identification_metadata(src))
                self.assertEqual(rows['Likely signature'],expected)
                self.assertEqual(rows['Signature offset'],f'0x{offset:X}' if offset>=10 else str(offset))
            short=SparseSource(511,{0:magic},name)
            self.assertNotEqual(dict(identification_metadata(short))['Likely signature'],expected)

    def test_guard_and_legacy_api(self):
        src=SparseSource(32,{0:b'RIFF',8:b'WEBP'},'picture.webp')
        sig,off=identify_source_match(src)
        self.assertEqual((sig.name,off),('WebP image',8))
        self.assertEqual(identify_source(src),sig)
        src=SparseSource(32,{8:b'WEBP'},'picture.webp')
        self.assertNotEqual(dict(identification_metadata(src))['Likely signature'],'WebP image')
        src=SparseSource(9,{8:b'WEBP'},'picture.webp')
        self.assertNotEqual(dict(identification_metadata(src))['Likely signature'],'WebP image')

    def test_catalogue_and_library_unchanged(self):
        # Hash exactly the immutable catalogue and library formatting, including
        # historical ordering and offsets. Populated from verified baseline.
        import json
        from beespector.signatures import SIGNATURES
        data=json.dumps([(s.category,s.name,s.pattern.hex(),s.description,s.offset,s.extensions,s.offsets,s.guard.hex(),s.guard_offset,s.auto_detect) for s in SIGNATURES],ensure_ascii=False).encode()
        self.assertEqual(hashlib.sha256(data).hexdigest(), 'ef6d018ea42b3aa4e92b6515835ababaabb2ccdf196bb5e664f67958e522d83f')
        rows=json.dumps([(a,b,c.hex(),d,e,f,g) for a,b,c,d,e,f,g in library_rows()],ensure_ascii=False).encode()
        self.assertEqual(hashlib.sha256(rows).hexdigest(),'57bfd78398f842acea49c6b3f1d26b32abefd2548d90aabebff52dee39154cbb')
