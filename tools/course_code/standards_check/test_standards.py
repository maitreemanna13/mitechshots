import unittest

from standards import JANUARY, JUNE, practice_level, ratchet, violations


class Standards(unittest.TestCase):
    def test_clean_table_has_no_problem(self):
        self.assertFalse([v for v in violations(JANUARY) if v[1] == 'silver_scans'])

    def test_money_needs_both_name_and_type(self):
        ddl = 'CREATE TABLE silver_x (x_id TEXT NOT NULL, total_pence REAL, loaded_at_utc TEXT);'
        self.assertEqual(violations(ddl), {('S4', 'silver_x', 'total_pence')})

    def test_new_table_is_blocked_and_old_debt_is_not(self):
        r = ratchet(violations(JANUARY), violations(JUNE))
        self.assertEqual({t for _, t, _ in r['blocked by']}, {'silver_refunds'})
        self.assertEqual({t for _, t, _ in r['still open']}, {'CustomerMaster'})

    def test_fixed_problem_cannot_return(self):
        base = violations(JANUARY) & violations(JUNE)           # the baseline after June
        self.assertTrue(ratchet(base, violations(JANUARY))['blocked by'])

    def test_levels(self):
        self.assertEqual([practice_level(n) for n in (6, 4, 2, 1)], ['standard', 'common', 'emerging', 'isolated'])


if __name__ == '__main__':
    unittest.main()
