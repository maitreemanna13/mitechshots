import unittest

import plan as P


class Plan(unittest.TestCase):
    def test_transfer(self):
        self.assertAlmostEqual(P.usable_fraction(), 143 / 168)
        self.assertAlmostEqual(P.transfer_days(100, 10) * 10, P.transfer_days(100, 1))

    def test_catch_up(self):
        self.assertAlmostEqual(P.catch_up_days(5, 400), 5 * 400 / 1600)
        with self.assertRaises(ValueError):
            P.catch_up_days(1, 2000)

    def test_waves_respect_dependencies(self):
        for lanes in (1, 2):
            rows = {r['name']: r for r in P.waves(1, lanes)}
            for name, _, _, deps, _, _ in P.DOMAINS:
                self.assertTrue(all(rows[d]['end'] <= rows[name]['start'] + 1e-9 for d in deps))

    def test_lanes_shorten_but_cost(self):
        one, two = P.total_weeks(P.waves(1, 1)), P.total_weeks(P.waves(1, 2))
        self.assertLess(two, one)
        m1, e1, _, p1 = P.economics(one, 1)
        m2, e2, _, p2 = P.economics(two, 2)
        self.assertGreater(m2 + p2, m1 + p1)   # faster, but later break-even in this model

    def test_bytes_are_not_the_bottleneck(self):
        self.assertLess(P.total_weeks(P.waves(1)) - P.total_weeks(P.waves(10)), 3)


if __name__ == '__main__':
    unittest.main()
