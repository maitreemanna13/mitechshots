import unittest

import etl as E


class Etl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.day1, cls.day2 = E.staging(3000, seed=3), E.staging(1000, seed=4, start_id=3001)
        cls.correct = E.balances(E.run(E.modern_set, [cls.day1, cls.day2])[0])

    def test_equivalent_on_clean_runs(self):
        legacy = E.balances(E.run(E.legacy_cursor, [self.day1, self.day2])[0])
        self.assertEqual(E.compare(legacy, self.correct), [])

    def test_modern_rerun_is_idempotent(self):
        db, _ = E.run(E.modern_set, [self.day1, self.day2, self.day2])
        self.assertEqual(E.compare(E.balances(db), self.correct), [])
        self.assertEqual(db.execute('SELECT count(*) FROM ledger').fetchone()[0], 4000)

    def test_legacy_rerun_double_counts(self):
        db, _ = E.run(E.legacy_cursor, [self.day1, self.day2, self.day2])
        self.assertGreater(len(E.compare(E.balances(db), self.correct)), 0)

    def test_statement_counts(self):
        self.assertEqual(E.run(E.legacy_cursor, [self.day2])[1], [3 * 1000 + 1])
        self.assertEqual(E.run(E.modern_set, [self.day2])[1], [3])


if __name__ == '__main__':
    unittest.main()
