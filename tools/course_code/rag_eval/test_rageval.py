import unittest

import rageval as R


class RagEvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks, cls.where = R.knowledge(n_equipment=40)
        cls.qs = R.questions(cls.chunks, cls.where, n=120)

    def test_perfect_system_scores_one(self):
        outs = [dict(retrieved=sorted(q['support']) + [], claims=[(q['gold'], next(iter(q['support'])))] if q['gold'] else [])
                for q in self.qs]
        s = R.summary(R.score(self.chunks, self.qs, outs))
        for k in ('recall@5', 'mrr', 'grounded', 'citation', 'correct', 'abstain_ok'):
            self.assertEqual(s[k], 1.0, k)

    def test_hallucination_lowers_groundedness(self):
        q = next(q for q in self.qs if q['gold'])
        out = dict(retrieved=['c000'], claims=[((q['entity'], q['attr'], 'made-up value'), 'c000')])
        r = R.score(self.chunks, [q], [out])[0]
        self.assertEqual((r['grounded'], r['correct']), (0.0, 0.0))

    def test_wrong_citation_is_caught(self):
        q = next(q for q in self.qs if q['gold'])
        gold = next(iter(q['support']))
        other = next(c for c in self.chunks if c != gold)
        r = R.score(self.chunks, [q], [dict(retrieved=[gold, other], claims=[(q['gold'], other)])])[0]
        self.assertEqual((r['grounded'], r['citation']), (1.0, 0.0))

    def test_kappa(self):
        self.assertEqual(R.agreement([1, 0, 1, 0], [1, 0, 1, 0])[1], 1.0)
        po, kappa, n = R.agreement([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual((po, kappa, n), (0.5, 0.0, 4))

    def test_bootstrap_contains_point_estimate(self):
        a = [0, 1] * 50
        b = [1, 1] * 50
        d, lo, hi = R.bootstrap_diff(a, b, n=500)
        self.assertEqual(d, 0.5)
        self.assertLessEqual(lo, d)
        self.assertGreaterEqual(hi, d)


if __name__ == '__main__':
    unittest.main()
