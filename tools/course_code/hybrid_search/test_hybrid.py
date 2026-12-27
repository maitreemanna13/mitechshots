import unittest

import hybrid as H


class HybridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = H.corpus(n=300)
        cls.qs = H.queries(cls.docs)
        cls.bm25, cls.dense = H.BM25(cls.docs), H.Dense(cls.docs)

    def test_bm25_finds_exact_codes(self):
        codes = [q for q in self.qs if q['kind'] == 'fault code']
        res = H.evaluate(lambda t: self.bm25.search(t), codes)
        self.assertEqual(res['all'][1], 1.0)

    def test_dense_matches_synonyms(self):
        self.assertGreater(H.embed('bearing vibration')['bearing'], 0)
        self.assertEqual(set(H.embed('bushing shaking')), set(H.embed('bearing vibration')))
        self.assertNotIn('bearing', H.embed('journal'))              # jargon outside the model vocabulary

    def test_rrf_uses_ranks_only(self):
        a, b = [('x', 100.0), ('y', 1.0)], [('y', 0.9), ('z', 0.1)]
        fused = dict(H.rrf(a, b))
        self.assertAlmostEqual(fused['y'], 1 / 62 + 1 / 61)
        self.assertGreater(fused['y'], fused['x'])

    def test_weighted_fusion_beats_either_retriever(self):
        best = H.evaluate(lambda t: H.weighted(self.dense.search(t), self.bm25.search(t), 0.3), self.qs)['all'][2]
        for f in (self.bm25.search, self.dense.search):
            self.assertGreater(best, H.evaluate(lambda t: f(t), self.qs)['all'][2])

    def test_reranker_counts_pairs_and_keeps_tail(self):
        rr = H.Reranker(self.docs)
        cands = self.bm25.search('pump leak', k=30)
        out = rr.rerank('pump leak', cands, top=10)
        self.assertEqual(rr.pairs, 10)
        self.assertEqual(out[10:], cands[10:])
        self.assertEqual(sorted(i for i, _ in out), sorted(i for i, _ in cands))

    def test_prefilter_never_returns_short_lists(self):
        allow = {d['id'] for d in self.docs if d['site'] == 'north'}
        res = H.filtered(lambda allow=None: self.bm25.search('pump fault code', allow=allow), allow, 'pre')
        self.assertEqual(len(res), 10)
        self.assertTrue(all(i in allow for i, _ in res))

    def test_metrics(self):
        r, mrr, ndcg = H.metrics([('a', 1), ('b', 1), ('c', 1)], {'b', 'z'}, k=3)
        self.assertEqual((r, mrr), (0.5, 0.5))
        self.assertLess(ndcg, 1.0)

    def test_rewrite(self):
        self.assertEqual(H.rewrite('BRG vib'), 'bearing vibration')


if __name__ == '__main__':
    unittest.main()
