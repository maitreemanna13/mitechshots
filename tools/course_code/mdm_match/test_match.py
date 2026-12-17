import unittest

import match as X


class Match(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = X.generate()
        cls.scored = [(i, j, X.weight(cls.recs[i], cls.recs[j])) for i, j in X.pairs(cls.recs)]

    def test_weights(self):
        a = {'first': 'A', 'last': 'B', 'dob': '1990-01-01', 'postcode': 'X', 'email': None}
        self.assertGreater(X.weight(a, dict(a)), 15)
        self.assertLess(X.weight(a, dict(a, first='Z', last='Y', dob='1990-02-02', postcode='Q')), 0)

    def test_higher_upper_trades_merges_for_review(self):
        low = X.evaluate(self.recs, self.scored, 12, 4)
        high = X.evaluate(self.recs, self.scored, 16, 4)
        self.assertGreater(low['false_merges'], 0)
        self.assertEqual(high['false_merges'], 0)
        self.assertGreater(high['review'], low['review'])

    def test_second_blocking_pass_helps(self):
        both = [(i, j, X.weight(self.recs[i], self.recs[j])) for i, j in X.pairs(self.recs, ('birth year', 'surname and postcode'))]
        self.assertLess(X.evaluate(self.recs, both, 16, 4)['missed'], X.evaluate(self.recs, self.scored, 16, 4)['missed'])

    def test_reference_dates(self):
        self.assertEqual(X.label('K64', '2024-12-31'), 'Financial services')
        self.assertIsNone(X.label('K64', '2025-01-01'))
        self.assertEqual(X.current_code('K64', '2025-06-30'), 'K64.1')


if __name__ == '__main__':
    unittest.main()
