import unittest
from datetime import timedelta

import drift as D


class Drift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.morning, cls.promo, cls.release, cls.arrivals = D.feed()

    def test_normal_batch_clean(self):
        self.assertEqual(D.schema_drift(D.CONTRACT, self.morning, self.base), [])

    def test_release_breaks_contract(self):
        found = {(s, f) for s, f, _ in D.schema_drift(D.CONTRACT, self.release, self.base)}
        self.assertIn(('breaking', 'amount'), found)
        self.assertIn(('breaking', 'merchant_id'), found)
        self.assertIn(('additive', 'device'), found)

    def test_rename_detected(self):
        msgs = [m for _, f, m in D.schema_drift(D.CONTRACT, self.release, self.base) if f == 'merchant_ref']
        self.assertIn('merchant_id renamed', msgs[0])

    def test_psi_bands(self):
        self.assertEqual(D.band(D.data_drift(self.base, self.morning)['channel']), 'stable')
        self.assertNotEqual(D.band(D.data_drift(self.base, self.promo)['channel']), 'stable')
        self.assertEqual(D.band(D.data_drift(self.base, self.release, lambda r: r['amount'])['amount']), 'major shift')

    def test_freshness_two_ways(self):
        self.assertEqual(len(D.freshness(self.arrivals, D.DAY + timedelta(hours=12, minutes=30))), 2)
        self.assertEqual(len(D.freshness(self.arrivals[:-1], D.DAY + timedelta(hours=10))), 0)


if __name__ == '__main__':
    unittest.main()
