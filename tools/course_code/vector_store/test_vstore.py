import unittest

import numpy as np

import vstore as V


class VectorStoreTests(unittest.TestCase):
    def setUp(self):
        self.rows = V.corpus()
        self.model = V.TrigramModel()
        self.pipe = V.EmbeddingPipeline(self.model)
        self.store = V.VectorStore()
        self.store.upsert(self.rows, self.pipe.run(self.rows), self.model.name)
        self.qs = V.queries(self.rows)

    def test_cache_and_retries(self):
        m = V.TrigramModel(fail_every=4)
        p = V.EmbeddingPipeline(m)
        p.run(self.rows)
        self.assertEqual((p.stats['embedded'], p.stats['retries']), (150, 1))
        changed = [dict(r) for r in self.rows]
        changed[0]['text'] += ' edited'
        p.run(changed)
        self.assertEqual(p.stats['embedded'], 151)

    def test_filter_matters(self):
        self.assertLess(V.recall_at_k(self.store, self.model, self.qs, 1), 0.5)
        self.assertGreater(V.recall_at_k(self.store, self.model, self.qs, 1, where_site=True), 0.95)

    def test_model_guard(self):
        other = V.TrigramModel('tri-256-v2', seed=2)
        with self.assertRaises(ValueError):
            V.recall_at_k(self.store, other, self.qs, 3)
        self.assertLess(V.recall_at_k(self.store, other, self.qs, 3, where_site=True, check_model=False), 0.3)

    def test_float16(self):
        s16 = V.VectorStore()
        s16.upsert(self.rows, self.pipe.run(self.rows), self.model.name, dtype=np.float16)
        self.assertEqual(s16.bytes_stored() * 2, self.store.bytes_stored())


if __name__ == '__main__':
    unittest.main()
