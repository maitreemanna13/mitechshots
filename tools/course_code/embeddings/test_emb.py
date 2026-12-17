import unittest

import numpy as np

import emb as E


class EmbeddingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx, cls.vecs = E.word_vectors(E.corpus())

    def test_synonyms_are_neighbours(self):
        for a, b in [('customer', 'client'), ('shipment', 'delivery'), ('employee', 'staff')]:
            self.assertEqual(E.nearest(a, self.idx, self.vecs, k=1)[0][0], b)

    def test_vectors_are_unit_length(self):
        self.assertTrue(np.allclose(np.linalg.norm(self.vecs, axis=1), 1, atol=1e-6))

    def test_search(self):
        q = 'which table has client purchases'
        self.assertEqual(E.top1(E.vector_scores(q, E.CATALOG, self.idx, self.vecs)), 'sales.fct_orders')
        self.assertIsNone(E.top1(E.vector_scores('invoice 88231', E.CATALOG, self.idx, self.vecs)))
        self.assertEqual(E.top1(E.hybrid_scores('invoice 88231', E.CATALOG, self.idx, self.vecs)), 'fin.fct_invoices')

    def test_columns_and_quantize(self):
        pairs = dict((a, b) for a, b, _ in E.match_columns(['cust_id', 'loyalty_tier'], ['customer_id', 'credit_limit']))
        self.assertEqual(pairs, {'cust_id': 'customer_id', 'loyalty_tier': None})
        V = np.random.default_rng(1).normal(size=(5, 8)).astype(np.float32)
        Qv, s = E.quantize(V)
        self.assertEqual(Qv.dtype, np.int8)
        self.assertLess(np.abs(E.dequantize(Qv, s) - V).max(), 0.05)


if __name__ == '__main__':
    unittest.main()
