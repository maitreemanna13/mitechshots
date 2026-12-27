import unittest

import riskreport as R


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.feed, self.ledger, self.held_back, self.fixes = R.generate()

    def test_quality_catches_three_defects(self):
        _, q = R.quality(self.feed)
        reasons = sorted(r for _, rs in q for r in rs)
        self.assertEqual(reasons, ['duplicate', 'missing rating', 'negative balance'])

    def test_reconciliation_breaks_then_passes(self):
        clean, _ = R.quality(self.feed)
        self.assertFalse(R.reconcile(clean, self.ledger)['sme'][3])
        fixed = clean + self.held_back
        for row in self.feed:
            if row['loan_id'] in self.fixes and row not in fixed:
                good = dict(row, balance=abs(row['balance']))
                if good['rating'] is None:
                    good['rating'] = self.fixes[row['loan_id']]
                fixed.append(good)
        self.assertTrue(all(v[3] for v in R.reconcile(fixed, self.ledger).values()))

    def test_stage_rules(self):
        base = dict(segment='sme', balance=100.0, limit=100.0, collateral=0.0)
        self.assertEqual(R.stage(dict(base, rating_orig=3, rating=4)), 1)
        self.assertEqual(R.stage(dict(base, rating_orig=3, rating=5)), 2)
        self.assertEqual(R.stage(dict(base, rating_orig=3, rating=7)), 3)

    def test_ecl_stage3_is_full_loss_given_default(self):
        row = dict(segment='card', balance=1000.0, limit=1000.0, collateral=0.0, rating_orig=5, rating=8)
        self.assertAlmostEqual(R.ecl(row), 750.0)

    def test_bitemporal_reproduces_old_view(self):
        s = R.Bitemporal()
        row = dict(loan_id='A', segment='sme', balance=10.0, limit=10.0, collateral=0.0, rating_orig=3, rating=3)
        s.record([row], '2026-12-31', '2027-01-05')
        s.record([dict(row, rating=6)], '2026-12-31', '2027-01-20')
        self.assertEqual(s.snapshot('2026-12-31', '2027-01-10')[0]['rating'], 3)
        self.assertEqual(s.snapshot('2026-12-31', '2027-01-31')[0]['rating'], 6)


if __name__ == '__main__':
    unittest.main()
