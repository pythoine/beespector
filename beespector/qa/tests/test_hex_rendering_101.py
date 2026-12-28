"""1.0.1 rendering regressions: actual method bodies without Qt, plus live Qt checks."""
import ast
import hashlib
import math
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from beespector.color_engine import detected_string_mask
from beespector.colour_schemes import COLOUR_SCHEMES

PKG = Path(__file__).resolve().parents[2]


def load_methods():
    # Run the actual HexView method bodies, not a reimplementation of the math.
    tree = ast.parse((PKG / 'hex_view.py').read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'HexView')
    names = {'_logical_size', '_total_rows', '_visible_rows', '_paint_rows',
             '_row_to_scroll', '_scroll_to_row', '_update_scrollbars',
             '_visible_block', '_invalidate_visible_cache', 'set_colour_scheme',
             'set_source', 'set_logical_size_override', 'ensure_cursor_visible',
             'center_on_offset', 'scroll_to_offset'}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in methods} == names
    ns = dict(ceil=math.ceil, COLOUR_SCHEMES=COLOUR_SCHEMES,
              detected_string_mask=detected_string_mask, ByteSource=object)
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(PKG/'hex_view.py'), 'exec'), ns)
    return type('HeadlessHexView', (), {**{k: ns[k] for k in names}, 'MAX_SCROLL': 1_500_000_000})


class Bar:
    def __init__(self):
        self.max = self.val = self.page = 0

    def maximum(self): return self.max
    def value(self): return self.val
    def setValue(self, value): self.val = max(0, min(value, self.max))
    def setRange(self, low, high):
        self.max = high
        self.setValue(self.val)
    def setPageStep(self, step): self.page = step


class MemorySource:
    def __init__(self, data):
        self.data = data
        self.size = len(data)
        self.reads = []

    def verify_unchanged(self): return True

    def read(self, offset, length):
        assert 0 <= offset <= self.size and 0 <= length <= self.size-offset
        self.reads.append((offset, length))
        return self.data[offset:offset+length]


def make_view(size=0, height=125):
    v = load_methods()()
    v.source = SimpleNamespace(size=size, verify_unchanged=lambda: True)
    v._read_error_timer=Mock(); v._read_errors=[]; v._reported_sources=set()
    v.logical_size_override = None
    v.bytes_per_row = 16
    v.header_h, v.line_h, v.char_w = 40., 20., 8.
    v.height = height
    v.vbar, v.hbar = Bar(), Bar()
    v.verticalScrollBar = lambda: v.vbar
    v.horizontalScrollBar = lambda: v.hbar
    v.viewport = lambda: SimpleNamespace(height=lambda: v.height, width=lambda: 600, update=lambda: None)
    v._content_width = lambda: 800
    v._emit_selection = Mock()
    v.colour_scheme = 'detected_strings_dark'
    v._invalidate_visible_cache()
    v._update_scrollbars()
    return v


class Rendering101(unittest.TestCase):
    def test_complete_and_partial_rows(self):
        v = make_view(16*10)
        self.assertEqual((v._visible_rows(), v._paint_rows(), v.vbar.maximum()), (4, 5, 6))
        v.height = 120; v._update_scrollbars()
        self.assertEqual((v._visible_rows(), v._paint_rows(), v.vbar.maximum()), (4, 4, 6))
        v.height = 40; v._update_scrollbars()
        self.assertEqual((v._visible_rows(), v._paint_rows()), (1, 0))
        v.height = 41; v._update_scrollbars()
        self.assertEqual((v._visible_rows(), v._paint_rows()), (1, 1))

    def test_empty_short_exact_and_partial_final_row(self):
        for size, expected in [(0,0),(1,0),(64,0),(65,1),(16*10-1,6)]:
            with self.subTest(size=size):
                v = make_view(size)
                self.assertEqual(v.vbar.maximum(), expected)
                if size:
                    v.center_on_offset(size-1)
                    self.assertEqual(v._scroll_to_row(v.vbar.value()), expected)
                    self.assertLess((size-1)//16-v._scroll_to_row(v.vbar.value()), v._visible_rows())

    def test_resize_and_font_metrics(self):
        v = make_view(160)
        v.height = 180; v._update_scrollbars()
        self.assertEqual(v.vbar.maximum(), 3)
        v.line_h = 28; v.header_h = 56; v._update_scrollbars()
        self.assertEqual(v.vbar.maximum(), 6)
        v.cursor_offset = 159; v.ensure_cursor_visible()
        self.assertEqual(v.vbar.value(), 6)

    def test_equal_logical_comparison_range(self):
        a, b = make_view(65), make_view(160)
        a.set_logical_size_override(160); b.set_logical_size_override(160)
        self.assertEqual(a.vbar.maximum(), b.vbar.maximum())
        b.scroll_to_offset(159); a.vbar.setValue(b.vbar.value())
        self.assertEqual(a._scroll_to_row(a.vbar.value()), 6)
        self.assertEqual(b._scroll_to_row(b.vbar.value()), 6)
        a.set_logical_size_override(None)
        self.assertEqual(a.vbar.maximum(), 1)

    def test_large_integer_mapping_endpoints_and_rounding(self):
        for logical in [1_500_000_001, 2**54+37, 2**100+123]:
            v = make_view((logical+4)*16)
            m = v.vbar.maximum()
            self.assertEqual(m, v.MAX_SCROLL)
            rows = [0, 1, logical//7, logical//2, logical-1, logical]
            mapped = [v._row_to_scroll(r) for r in rows]
            self.assertEqual(mapped, [(r*m+logical//2)//logical for r in rows])
            self.assertEqual(mapped, sorted(mapped))
            self.assertEqual((mapped[0], mapped[-1]), (0,m))
            values = [0,1,m//7,m//2,m-1,m]
            decoded = [v._scroll_to_row(i) for i in values]
            self.assertEqual(decoded, [(i*logical+m//2)//m for i in values])
            self.assertEqual(decoded, sorted(decoded))
            self.assertEqual((decoded[0],decoded[-1]), (0,logical))
            self.assertEqual(v.vbar.page, max(1,(4*m+logical//2)//logical))

    def test_normal_mapping_large_offset_and_centered_navigation(self):
        v = make_view(2**31+257)
        v.center_on_offset(2**31+16)
        self.assertEqual(v._scroll_to_row(v.vbar.value()), (2**31+16)//16-2)
        v.cursor_offset = v.source.size-1; v.ensure_cursor_visible()
        self.assertEqual(v.vbar.value(), v.vbar.maximum())
        self.assertEqual(v._row_to_scroll(-1), 0)
        v = make_view(0)
        self.assertEqual((v._row_to_scroll(100),v._scroll_to_row(100)), (0,0))

    def test_context_matches_whole_source_for_all_subblocks(self):
        for data in [b'ABCD', b'\0ABCD\0xyz\xff12345\0', b'abc\0def', b'', b'\x00'*3+b'long printable run'*4+b'\x80']:
            full = detected_string_mask(data, minimum=4)
            v = make_view(); v.source = MemorySource(data)
            for start in range(len(data)+1):
                for count in range(len(data)-start+1):
                    with self.subTest(data=data,start=start,count=count):
                        block, mask = v._visible_block(start,count)
                        self.assertEqual(block,data[start:start+count])
                        self.assertEqual(mask,full[start:start+count])
                        if count:
                            before=min(3,start); after=min(3,len(data)-start-count)
                            self.assertEqual(v.source.reads[-1],(start-before,count+before+after))

    def test_cache_scheme_source_and_comparison_padding(self):
        v = make_view(); a=MemorySource(b'\0ABCD'); b=MemorySource(b'\0AB\0D')
        v.set_source(a); v.set_logical_size_override(500)
        self.assertEqual(v._visible_block(3,2),(b'CD',(True,True)))
        self.assertEqual(v._visible_block(3,2),(b'CD',(True,True)))
        self.assertEqual(a.reads,[(0,5)])
        for scheme, value in COLOUR_SCHEMES.items():
            if value.mode != 'detected_strings':
                v.set_colour_scheme(scheme)
                self.assertEqual(v._visible_block(3,2),(b'CD',(False,False)))
                self.assertEqual(a.reads[-1],(3,2))
        v.set_colour_scheme('detected_strings_light')
        self.assertEqual(v._visible_block(3,2),(b'CD',(True,True)))
        v.set_source(b)
        self.assertEqual(v._visible_block(3,2),(b'\0D',(False,False)))
        self.assertEqual(v._visible_block(16,0),(b'',()))
        self.assertEqual(b.reads,[(0,5)])

    def test_locked_root_readme(self):
        readme = (PKG.parent/'README.md').read_bytes()
        self.assertEqual(readme.count(b'Current release: **1.0.4**'),1)
        original = readme.replace(b'Current release: **1.0.4**', b'Current release: **1.0.0**')
        # The 1.0.4-approved README exception is limited to the four repository URLs.
        self.assertEqual(readme.count(b'https://github.com/pythoine/beespector'),4)
        self.assertNotIn(b'https://github.com/brunonlinespace/beespector',readme)
        original = original.replace(b'https://github.com/pythoine/beespector',b'https://github.com/brunonlinespace/beespector')
        self.assertEqual(hashlib.sha256(original).hexdigest(), '0d78cccebd14434727d5a243b43ae9af9364ca53f6a89087325fcabf1f49262d')


os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
    from beespector.hex_view import HexView
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, 'PyQt6 unavailable; live rendering acceptance pending')
class LiveRendering101(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setQuitOnLastWindowClosed(False)

    def test_eof_resize_font_and_partial_paint(self):
        v = HexView(); v.resize(900,230); v.set_source(MemorySource(b'A'*1600+b'B')); v.show()
        try:
            self.qt.processEvents()
            for height, font in [(230,11),(250,14),(330,10)]:
                v.resize(900,height); v.set_font_size(font); self.qt.processEvents()
                v.set_cursor(v.source.size-1); v.center_on_offset(v.source.size-1)
                self.qt.processEvents(); v.viewport().grab()
                top=v._scroll_to_row(v.verticalScrollBar().value())
                last=(v.source.size-1)//v.bytes_per_row
                self.assertEqual(v.verticalScrollBar().value(),v.verticalScrollBar().maximum())
                self.assertLessEqual(v.header_h+(last-top+1)*v.line_h,v.viewport().height())
                self.assertIn(v._paint_rows()-v._visible_rows(),(0,1))
        finally: v.close()

    def test_comparison_geometry_context_and_large_signals(self):
        a,b=HexView(),HexView()
        try:
            for v,data in [(a,b'\0ABCD'),(b,b'\0A\0D'+b'\0'*1600)]:
                v.resize(900,230); v.set_source(MemorySource(data)); v.set_logical_size_override(1604); v.show()
            self.qt.processEvents()
            a.verticalScrollBar().valueChanged.connect(b.verticalScrollBar().setValue)
            a.scroll_to_offset(1603); self.qt.processEvents()
            self.assertEqual(a.verticalScrollBar().value(),b.verticalScrollBar().value())
            self.assertEqual(a._visible_block(3,2),(b'CD',(True,True)))
            self.assertEqual(b._visible_block(2,2),(b'\0D',(False,False)))
            # Synthetic source avoids allocating multi-GiB memory.
            a.hide(); a.set_source(SimpleNamespace(size=2**31+512,read=lambda off,n:b'\0'*n,verify_unchanged=lambda: True))
            a.set_logical_size_override(None); emitted=[]
            a.cursorChanged.connect(emitted.append); a.set_cursor(2**31+12)
            self.assertEqual(emitted[-1],2**31+12)
        finally: a.close(); b.close()
