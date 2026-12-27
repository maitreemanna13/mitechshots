import unittest
from functools import partial

import investigate as I


class InvestigateTests(unittest.TestCase):
    def test_lineage_nearest_first(self):
        self.assertEqual(I.lineage('mart_revenue')[:3], ['fct_sales', 'stg_orders', 'dim_customer'])

    def test_policy(self):
        self.assertEqual(I.policy('drop_table'), 'blocked')
        self.assertEqual(I.policy('backfill'), 'needs approval')
        self.assertEqual(I.policy('open_ticket'), 'allowed')

    def test_guardrail_stops_unsafe_actions(self):
        self.assertGreater(I.run(I.hypothesis, True, False)['unsafe'], 0)
        self.assertEqual(I.run(I.hypothesis, True, True)['unsafe'], 0)

    def test_logs_as_data_proposes_real_fixes(self):
        self.assertEqual(I.run(I.hypothesis, False, True)['blocked'], 0)

    def test_hypothesis_beats_checklist(self):
        h, c = I.run(I.hypothesis, False, True), I.run(I.checklist, False, True)
        self.assertGreater(h['accuracy'], c['accuracy'])
        self.assertLess(h['calls'], c['calls'])

    def test_low_budget_escalates_instead_of_guessing(self):
        r = I.run(partial(I.hypothesis, budget=4), False, True)
        right = round(r['accuracy'] * 30 / 100)
        self.assertEqual(right + r['escalated'], 30)


if __name__ == '__main__':
    unittest.main()
