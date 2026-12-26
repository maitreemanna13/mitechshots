import unittest

import numpy as np

import ann as A


class AnnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x, cls.q = A.dataset(n=1200, queries=40)
        cls.truth, _ = A.exact(cls.x, cls.q)

    def test_ivf_recall_rises_with_nprobe(self):
        ivf = A.IVF(nlist=24).build(self.x)
        r1, c1 = A.evaluate(ivf, self.x, self.q, self.truth, nprobe=1)
        r8, c8 = A.evaluate(ivf, self.x, self.q, self.truth, nprobe=8)
        self.assertGreaterEqual(r8, r1)
        self.assertGreater(c8, c1)
        self.assertEqual(sum(ivf.list_sizes()), len(self.x))
        self.assertLess(c8, len(self.x))

    def test_heuristic_beats_simple_linking(self):
        simple = A.HNSW(m=8, heuristic=False).build(self.x)
        diverse = A.HNSW(m=8, heuristic=True).build(self.x)
        rs, _ = A.evaluate(simple, self.x, self.q, self.truth, ef=40)
        rd, cd = A.evaluate(diverse, self.x, self.q, self.truth, ef=40)
        self.assertGreater(rd, rs)
        self.assertGreater(rd, 0.95)
        self.assertLess(cd, len(self.x))
        self.assertTrue(all(len(v) <= 16 for v in diverse.graph[0].values()))

    def test_deletes(self):
        gone = np.arange(0, len(self.x), 4)
        h = A.HNSW(m=8).build(self.x)
        h.delete(gone)
        ivf = A.IVF(nlist=24).build(self.x)
        ivf.delete(gone)
        for v in self.q[:10]:
            self.assertFalse(set(h.search(v, 10, ef=40)[0]) & set(gone))
            self.assertFalse(set(ivf.search(v, 10, nprobe=4)[0]) & set(gone))
        self.assertEqual(sum(ivf.list_sizes()), len(self.x) - len(gone))

    def test_memory(self):
        ivf = A.IVF(nlist=24).build(self.x)
        vec, extra = A.memory(ivf, self.x)
        self.assertEqual(vec, len(self.x) * 32 * 4)
        self.assertEqual(extra, 24 * 32 * 4 + 4 * len(self.x))


if __name__ == '__main__':
    unittest.main()
