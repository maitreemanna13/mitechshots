import unittest

import tco as T


class TcoTests(unittest.TestCase):
    def setUp(self):
        runs = T.simulate(trials=2000)
        self.b = dict(T.BASE, migration_weeks=T.percentile(runs, 0.8))
        self.runs = runs

    def test_pert_mean(self):
        self.assertEqual(T.pert_mean(1, 4, 7), 4)

    def test_risks_push_estimate_up(self):
        self.assertGreater(T.percentile(self.runs, 0.8), T.percentile(T.simulate(trials=2000, with_risks=False), 0.8))
        self.assertGreater(T.percentile(self.runs, 0.5), sum(m for _, m, _ in T.PACKAGES.values()))

    def test_npv_discounts(self):
        self.assertAlmostEqual(T.npv([108], 0.08), 100)

    def test_refresh_only_in_year_two(self):
        stay = T.onprem_costs(self.b)
        self.assertGreater(stay[1] - stay[2], T.BASE['onprem_hw_refresh'] * 0.5)

    def test_hard_case_still_positive_but_smaller(self):
        full = T.business_case(self.b)
        hard = T.business_case(dict(self.b, analyst_hours_saved=0))
        self.assertGreater(full['npv'], hard['npv'])
        self.assertGreater(hard['npv'], 0)

    def test_break_even_gives_zero_npv(self):
        be = T.break_even(self.b, 'cloud_run_y1', 100, 5000)
        c = dict(self.b, cloud_run_y1=be, analyst_hours_saved=0)
        self.assertAlmostEqual(T.business_case(c)['npv'], 0, delta=1)

    def test_tornado_sorted(self):
        widths = [r[0] for r in T.tornado(self.b)]
        self.assertEqual(widths, sorted(widths, reverse=True))


if __name__ == '__main__':
    unittest.main()
