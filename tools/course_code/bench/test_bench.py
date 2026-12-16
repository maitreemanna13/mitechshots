import unittest

import bench as B


class Bench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = B.runs()

    def test_percentile(self):
        self.assertEqual(B.pct([1, 2, 3, 4], 50), 2.5)
        self.assertEqual(B.pct([5], 95), 5)

    def test_deterministic(self):
        self.assertEqual(B.runs(), self.t)

    def test_cold_runs_mislead(self):
        cold = self.t[('customer 360 page', 'legacy')][0] / self.t[('customer 360 page', 'new')][0]
        warm = B.pct(self.t[('customer 360 page', 'legacy')][1:], 50) / B.pct(self.t[('customer 360 page', 'new')][1:], 50)
        self.assertLess(cold, 1)
        self.assertGreater(warm, 1)

    def test_weighted_below_unweighted(self):
        weighted = B.weighted_hours(self.t, 'legacy') / B.weighted_hours(self.t, 'new')
        self.assertLess(weighted, B.mean_of_speedups(self.t))
        lo, hi = B.bootstrap(self.t, n=200)
        self.assertLess(lo, hi)

    def test_sla(self):
        self.assertEqual([f[0] for f in B.sla_failures(self.t)], ['dashboard tiles'])


if __name__ == '__main__':
    unittest.main()
