import unittest

import aigov as A


class AiGov(unittest.TestCase):
    def test_tiers(self):
        tiers = {n: A.tier(*a) for n, *a in A.USE_CASES}
        self.assertEqual(tiers['credit decision assistant'], 'high')
        self.assertEqual(tiers['emotion detection on calls'], 'not allowed')
        self.assertEqual(tiers['marketing copy generator'], 'minimal')

    def test_filter_prevents_leaks(self):
        for user in A.USERS:
            for q in ('bonus pool and salary bands', 'enhanced review watchlist', 'litigation hold records'):
                allowed = {i for i, g, _ in A.DOCS if g & A.USERS[user]}
                self.assertTrue(set(A.retrieve(q, user)) <= allowed)
        self.assertEqual(A.leaks('bonus pool and salary bands', 'ana'), ['hr-101'])

    def test_gates_reduce_errors(self):
        rows = A.extract()
        loose = A.outcomes(rows, min_conf=0, lo=0, hi=float('inf'))
        strict = A.outcomes(rows)
        self.assertLess(strict['accept'][1], loose['accept'][1])
        self.assertEqual(sum(v[0] for v in strict.values()), len(rows))

    def test_training_excludes_generated(self):
        rows = A.extract(20)
        self.assertEqual(A.training_set(rows, []), [])


if __name__ == '__main__':
    unittest.main()
