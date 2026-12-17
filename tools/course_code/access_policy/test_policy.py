import unittest

import policy as P


class Policy(unittest.TestCase):
    def test_role_explosion(self):
        self.assertEqual(len(P.rbac_roles()), 72)

    def test_matrix_holds(self):
        self.assertEqual(P.check(P.connect()), [])

    def test_row_filter_and_masks(self):
        db = P.connect()
        self.assertEqual([r[0] for r in db.execute('SELECT account_id FROM v_sam')], [4])
        self.assertEqual(db.execute('SELECT balance, email FROM v_sam').fetchone(), (None, '***'))

    def test_purpose_limits_pii(self):
        saved = dict(P.USERS['lena'])
        try:
            P.USERS['lena']['clearance'] = 'pii'           # clearance alone is not enough
            self.assertNotIn('lena', P.who_sees(P.connect(), 'email'))
        finally:
            P.USERS['lena'] = saved

    def test_quotes_escaped(self):
        self.assertEqual(P.sql_list(["O'Brien"]), "'O''Brien'")


if __name__ == '__main__':
    unittest.main()
