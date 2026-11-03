import hashlib, tempfile, unittest
from pathlib import Path
from beespector.byte_source import ByteSource
from beespector.compare_engine import (
    compare_two, compare_exact_sources, difference_mask,
    find_next_difference_start, find_previous_difference_start,
)


class CompareEngineTests(unittest.TestCase):
    def _sources(self,root,a,b):
        pa=root/'a.bin'; pb=root/'b.bin'; pa.write_bytes(a); pb.write_bytes(b)
        return pa,pb

    def test_identical_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'abcdef',b'abcdef')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2)
            self.assertTrue(r.identical); self.assertEqual(r.different_bytes,0); self.assertEqual(r.range_count,0)
            self.assertIsNone(r.first_difference); self.assertIsNone(r.last_difference)

    def test_changed_ranges_coalesce_across_chunks(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'AAAAxxxxBBBB',b'AAAAyyyyBBBB')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2)
            self.assertEqual(r.different_bytes,4); self.assertEqual(r.range_count,1)
            self.assertEqual((r.ranges[0].start,r.ranges[0].end,r.ranges[0].state),(4,8,'changed'))
            self.assertEqual((r.first_difference,r.last_difference),(4,7))

    def test_unequal_lengths_are_explicit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'abc',b'abcXYZ')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2)
            self.assertEqual(r.different_bytes,3); self.assertEqual(r.ranges[-1].state,'only_compared'); self.assertEqual((r.ranges[-1].start,r.ranges[-1].end),(3,6))
            self.assertEqual((r.first_difference,r.last_difference),(3,5))

    def test_index_limit_never_caps_true_counts_or_first_last(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'abcdefghi',b'XbXdXfXhX')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2,max_ranges=2)
                mask=difference_mask(sa,sb,0,9)
            self.assertTrue(r.truncated); self.assertEqual(len(r.ranges),2)
            self.assertEqual(r.range_count,5); self.assertEqual(r.different_bytes,5)
            self.assertEqual((r.first_difference,r.last_difference),(0,8))
            self.assertEqual(mask,b'\x01\x00\x01\x00\x01\x00\x01\x00\x01')

    def test_zero_index_limit_means_unlimited(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'abcdefghi',b'XbXdXfXhX')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2,max_ranges=0)
            self.assertFalse(r.truncated); self.assertEqual(r.index_limit,0); self.assertEqual(len(r.ranges),5)

    def test_exact_navigation_is_independent_of_index_limit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'abcdefghi',b'XbXdXfXhX')
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2,max_ranges=1)
                self.assertEqual(r.range_count,5); self.assertEqual(len(r.ranges),1)
                self.assertEqual(find_next_difference_start(sa,sb,0),2)
                self.assertEqual(find_next_difference_start(sa,sb,6),8)
                self.assertEqual(find_next_difference_start(sa,sb,8),0)  # wrap
                self.assertEqual(find_previous_difference_start(sa,sb,8),6)
                self.assertEqual(find_previous_difference_start(sa,sb,0),8)  # wrap

    def test_navigation_preserves_unequal_tail_as_its_own_range(self):
        # A changed common-byte range can touch an unequal-length tail.  The
        # tail remains a distinct semantic difference range and exact
        # navigation must still stop at its boundary beyond the pre-index.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b"abcX",b"abcYtail")
            with ByteSource(a) as sa, ByteSource(b) as sb:
                r=compare_two(sa,sb,chunk_size=2,max_ranges=1)
                self.assertEqual(r.range_count,2); self.assertTrue(r.truncated)
                self.assertEqual((r.ranges[0].start,r.ranges[0].end,r.ranges[0].state),(3,4,"changed"))
                self.assertEqual(find_next_difference_start(sa,sb,3,wrap=False),4)
                self.assertEqual(find_previous_difference_start(sa,sb,4,wrap=False),3)
                self.assertEqual(find_next_difference_start(sa,sb,4,wrap=True),3)
                self.assertEqual(find_previous_difference_start(sa,sb,3,wrap=True),4)

    def test_generic_engine_accepts_three_sources_for_future_ui(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); paths=[]
            for i,data in enumerate((b'abc',b'axc',b'ayc')):
                p=root/f'{i}.bin'; p.write_bytes(data); paths.append(p)
            sources=[ByteSource(p) for p in paths]
            try: r=compare_exact_sources(sources,chunk_size=1)
            finally:
                for source in sources: source.close()
            self.assertEqual(r.source_sizes,(3,3,3)); self.assertEqual(r.different_bytes,1); self.assertEqual(r.range_count,1)

    def test_sources_remain_read_only_and_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); a,b=self._sources(root,b'one',b'two')
            before=(hashlib.sha256(a.read_bytes()).hexdigest(),hashlib.sha256(b.read_bytes()).hexdigest())
            with ByteSource(a) as sa, ByteSource(b) as sb: compare_two(sa,sb)
            after=(hashlib.sha256(a.read_bytes()).hexdigest(),hashlib.sha256(b.read_bytes()).hexdigest())
            self.assertEqual(before,after)
