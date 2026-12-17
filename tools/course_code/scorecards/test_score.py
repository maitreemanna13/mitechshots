import unittest

import score as S


class Scorecards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = S.simulate()
        cls.rows = {r['dataset']: r for r in S.scorecard(cls.runs)}

    def test_red_tier1_hidden_by_average(self):
        self.assertEqual(self.rows['gold.daily_totals']['status'], 'RED')
        self.assertGreater(S.overall(list(self.rows.values())), 0.98)

    def test_budget(self):
        rs = [{'good': True}] * 99 + [{'good': False}]
        self.assertAlmostEqual(S.budget_left(rs, 0.99), 0.0)
        self.assertAlmostEqual(S.burn(rs, 100, 100, 0.99), 1.0)

    def test_burn_alerts_only_real_problems(self):
        alerts = S.alerts_burn(self.runs)
        self.assertEqual({n for n, *_ in alerts}, {'gold.daily_totals', 'gold.customer_360'})
        self.assertLess(len(alerts), len(S.alerts_naive(self.runs)) // 10)

    def test_noisy_dataset_within_slo(self):
        self.assertNotEqual(self.rows['marketing_extract']['status'], 'RED')


if __name__ == '__main__':
    unittest.main()
