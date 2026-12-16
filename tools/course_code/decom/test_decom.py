import unittest

import decom as D


class Decom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sims = D.simulate()

    def test_triangular_bounds(self):
        self.assertAlmostEqual(D.triangular(0.0, 4, 6, 10), 4)
        self.assertAlmostEqual(D.triangular(1.0, 4, 6, 10), 10)
        self.assertAlmostEqual(D.triangular(1 / 3, 4, 6, 10), 6)   # the mode sits at the CDF value (m-a)/(b-a)

    def test_mean_matches_theory(self):
        theory = sum((a + m + b) / 3 for _, a, m, b in D.TASKS)
        self.assertAlmostEqual(sum(self.sims) / len(self.sims), theory, delta=0.3)

    def test_most_likely_sum_is_unlikely(self):
        self.assertLess(D.prob_within(self.sims, 54), 0.1)
        self.assertLess(D.pct(self.sims, 50), D.pct(self.sims, 80))

    def test_register_order(self):
        names = [r[1] for r in D.register()]
        self.assertEqual(names[:2], ['hidden consumers found late', 'licence renewal forced before exit'])

    def test_gate(self):
        ready, missing = D.gate_ready()
        self.assertFalse(ready)
        self.assertEqual(len(missing), 3)
        self.assertTrue(D.gate_ready([('x', True)])[0])


if __name__ == '__main__':
    unittest.main()
