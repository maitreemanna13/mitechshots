import unittest

import cost as C


class CostGovernanceTest(unittest.TestCase):
    def setUp(self):
        self.rows = C.usage()

    def test_tags_and_showback(self):
        share, untagged = C.tag_compliance(self.rows)
        self.assertEqual(sorted(untagged), ['ml-sandbox', 'nightly-legacy'])
        sb = C.showback(self.rows)
        total = sum(r['cost'] for r in self.rows)
        self.assertAlmostEqual(sum(t for _, _, t in sb.values()), total, delta=0.5)   # nothing lost or doubled

    def test_forecast(self):
        status = {t: v[3] for t, v in C.forecast(self.rows).items()}
        self.assertEqual(status, {'billing-data': 'OVER', 'network-planning': 'warn', 'ops-analytics': 'ok'})

    def test_policy(self):
        v = C.policy_violations()
        self.assertEqual(len(v), 6)
        self.assertIn(('ml-sandbox', '10 nodes > 8'), v)
        self.assertEqual(C.policy_violations([('ok', 'jobs', 't', 4, 1, 50, None, False)]), [])

    def test_waste(self):
        ideas = C.waste(self.rows)
        self.assertEqual([i[0] for i in ideas if i[2]], ['billing-adhoc', 'nightly-legacy', 'ml-sandbox'])
        legacy = [s for n, _, s in ideas if n == 'nightly-legacy'][0]
        month = sum(r['cost'] for r in self.rows if r['cluster'] == 'nightly-legacy') / C.TODAY * C.DAYS
        self.assertAlmostEqual(legacy, month * (1 - 1.0 / 2.2), delta=0.1)


if __name__ == '__main__':
    unittest.main()
