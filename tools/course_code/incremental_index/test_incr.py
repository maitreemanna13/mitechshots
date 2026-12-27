import unittest

import incr as I


class IncrementalTests(unittest.TestCase):
    def test_unchanged_source_costs_nothing(self):
        src, idx, emb = I.source(n=30), I.Index(), I.Embedder()
        I.sync(idx, src, emb, 'full')
        before = emb.calls
        for s in ('doc', 'chunk'):
            I.sync(idx, src, emb, s)
        self.assertEqual(emb.calls, before)

    def test_chunk_sync_reembeds_only_the_edited_paragraph(self):
        src, idx, emb = I.source(n=10), I.Index(), I.Embedder()
        I.sync(idx, src, emb, 'full')
        src = {k: list(v) for k, v in src.items()}
        src['doc-003'][1] = 'a brand new paragraph'
        before = emb.calls
        I.sync(idx, src, emb, 'chunk')
        self.assertEqual(emb.calls - before, 1)

    def test_strategies_leave_clean_index(self):
        for s in ('doc', 'chunk', 'full'):
            _, _, a, _ = I.simulate(s, days=4)
            self.assertEqual((a['stale'], a['orphans'], a['wrong'], a['missing']), (0, 0, 0, 0), s)

    def test_naive_upsert_leaves_stale_and_orphans(self):
        _, _, a, _ = I.simulate('naive upsert', days=4)
        self.assertGreater(a['stale'], 0)
        self.assertGreater(a['orphans'], 0)

    def test_fixed_windows_shift_on_insert(self):
        paras = ['one ' * 30, 'two ' * 30, 'three ' * 30]
        a = {I.h(c) for c in I.chunks(paras, 'fixed')}
        b = {I.h(c) for c in I.chunks(['zero ' * 10] + paras, 'fixed')}
        self.assertFalse(a & b)
        p = {I.h(c) for c in I.chunks(paras, 'paragraph')}
        q = {I.h(c) for c in I.chunks(['zero ' * 10] + paras, 'paragraph')}
        self.assertEqual(len(p & q), 3)

    def test_blue_green_full_coverage_after_backfill(self):
        cover, _ = I.blue_green(I.source(n=20), 0.5, switch_early=False)
        self.assertEqual(cover, 1.0)


if __name__ == '__main__':
    unittest.main()
