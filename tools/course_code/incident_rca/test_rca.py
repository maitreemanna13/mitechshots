import unittest

import rca as R


class RCA(unittest.TestCase):
    def test_lineage(self):
        self.assertIn('silver.cards', R.ancestors('gold.daily_totals'))
        self.assertNotIn('gold.customer_360', R.descendants('silver.txn_fx'))
        self.assertIn('ml.fraud_features', R.descendants('silver.txn_fx'))

    def test_candidates_only_upstream_in_window(self):
        cands = [c for c in R.candidates('gold.daily_totals') if c[4] == 'CANDIDATE']
        self.assertEqual(len(cands), 4)
        self.assertFalse(any(a in ('gold.customer_360', 'finance_dashboard') for _, a, *_ in cands))

    def test_bisect_finds_c5_in_log_steps(self):
        rows = R.sample()
        culprit, n, _ = R.bisect(rows, R.transform(rows))
        self.assertEqual(culprit[0], 'c5')
        self.assertLessEqual(n, 3)

    def test_severity_and_durations(self):
        self.assertEqual(R.severity(1, 1), 'SEV1')
        self.assertEqual(R.severity(3, 3), 'SEV4')
        d = R.durations()
        self.assertEqual(d['time to detect'].total_seconds() / 3600, 32.25)


if __name__ == '__main__':
    unittest.main()
