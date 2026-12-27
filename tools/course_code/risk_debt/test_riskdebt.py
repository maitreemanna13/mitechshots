import unittest

import riskdebt as R


class RiskDebtTests(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(R.band(16), 'high')
        self.assertEqual(R.band(9), 'medium')
        self.assertEqual(R.band(4), 'low')

    def test_mitigations_respect_budget_and_reduce_score(self):
        base = sum(R.register().values())
        prev = base
        for budget in (50, 100, 150, 225):
            _, spent, residual = R.plan_mitigations(budget)
            self.assertLessEqual(spent, budget)
            self.assertLessEqual(sum(residual.values()), prev)
            prev = sum(residual.values())
        self.assertEqual(sum(R.band(v) == 'high' for v in residual.values()), 0)

    def test_every_mitigation_reduces_its_risk(self):
        for rid, _, _, nl, ni in R.MITIGATIONS:
            _, l, i, _ = R.RISKS[rid]
            self.assertLess(R.score(nl, ni), R.score(l, i))

    def test_maturity_priority_uses_evidence(self):
        top = R.maturity_gaps()[0]
        self.assertEqual(top[0], (top[4] - top[3]) * R.MATURITY[top[1]][3])

    def test_ratio_order_loses_least(self):
        results = {n: R.simulate_debt(o)[0] for n, o in R.orders().items()}
        self.assertEqual(min(results, key=results.get), 'interest per hour first')
        self.assertEqual(results['no debt work'], 12 * sum(i for i, _ in R.DEBT.values()))

    def test_debt_capacity_limits_payment(self):
        _, fixed = R.simulate_debt(R.orders()['biggest first'], months=1)
        self.assertEqual(fixed, {})


if __name__ == '__main__':
    unittest.main()
