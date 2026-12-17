import unittest

import dqprofile as P


class Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.ledger = P.generate()

    def test_pattern(self):
        self.assertEqual(P.pattern('AC12345678'), 'AA99999999')
        self.assertEqual(P.pattern('ac1x'), 'aa9a')

    def test_profile_counts(self):
        prof = P.profile(self.rows)
        self.assertEqual(prof['channel']['nulls'], sum(r['channel'] is None for r in self.rows))
        self.assertEqual(prof['txn_id']['distinct'], len(self.ledger))

    def test_dimensions_bounded(self):
        dims, (raw, dedup, true) = P.dimensions(self.rows, self.ledger)
        self.assertTrue(all(0 <= v <= 1 for v in dims.values()))
        self.assertGreater(dims['accuracy'], 0.99)
        self.assertGreater(abs(dedup - true) / true, 0.1)   # a high row score can hide a large total error

    def test_suggestions_skip_nullable(self):
        rules = P.suggest(P.profile(self.rows))
        self.assertNotIn('channel is not null', rules)
        self.assertIn('txn_id is not null', rules)


if __name__ == '__main__':
    unittest.main()
