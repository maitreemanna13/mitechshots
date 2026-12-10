"""Tests for mdm_lab.py.  Run: python -m unittest test_mdm.py"""
import random
import unittest

import mdm_lab as m


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.con = m.build()

    def test_crosswalk(self):
        rows = dict(self.con.execute('SELECT source_id, master_id FROM xwalk').fetchall())
        self.assertEqual(rows, {'K1': 'M1', 'R10': 'M1', 'W7': 'M1', 'K2': 'M2', 'R11': 'M2',
                                'K3': 'M3', 'R12': 'M4', 'W8': 'M5'})

    def test_same_name_different_person_not_merged(self):
        x = dict(self.con.execute('SELECT source_id, master_id FROM xwalk').fetchall())
        self.assertNotEqual(x['K2'], x['R12'])

    def test_name_only_rule_false_merge(self):
        naive = m.match(self.con, {'name only': m.NAME_ONLY_RULE})
        self.assertEqual(len(set(naive.values())), 4)
        self.assertEqual(naive['K2'], naive['R12'])

    def test_clusters_independent_of_pair_order(self):
        ids = [r[1] for r in m.SOURCE_RECORDS]
        pairs = [('K1', 'R10'), ('K1', 'W7'), ('R10', 'W7'), ('K2', 'R11')]
        expected = m.clusters(pairs, sorted(ids))
        rng = random.Random(3)
        for _ in range(5):
            p = pairs[:]
            rng.shuffle(p)
            self.assertEqual(m.clusters([(b, a) for a, b in p], sorted(ids)), expected)


class SurvivorshipTests(unittest.TestCase):
    def setUp(self):
        self.con = m.build()

    def golden(self, mid):
        return self.con.execute('SELECT name, dob, postcode, email, country, source_count FROM golden_customer '
                                'WHERE master_id = ?', (mid,)).fetchone()

    def test_asha(self):
        self.assertEqual(self.golden('M1'), ('Asha Rao', '1990-04-12', 'LS1 4AB', 'asha@example.com', 'GB', 3))

    def test_ben_email_from_crm(self):
        self.assertEqual(self.golden('M2')[3], 'ben.hale@example.com')

    def test_unmapped_country_is_null(self):
        self.assertIsNone(self.golden('M5')[4])

    def test_unmapped_codes_reported(self):
        self.assertEqual(self.con.execute(m.UNMAPPED_CODES).fetchall(), [('web', 'XX', 1)])

    def test_checks(self):
        self.assertEqual(set(m.run_checks(self.con).values()), {0})


class SemanticLayerTests(unittest.TestCase):
    def setUp(self):
        self.con = m.build()

    def test_teams_disagree_semantic_layer_matches_masters(self):
        self.assertEqual(self.con.execute(m.TEAM_A_CUSTOMERS).fetchone()[0], 7)
        self.assertEqual(self.con.execute(m.TEAM_B_CUSTOMERS).fetchone()[0], 5)
        self.assertEqual(self.con.execute(m.compile_query(['customers'])).fetchone()[0], 5)

    def test_by_country(self):
        rows = self.con.execute(m.compile_query(['revenue', 'customers'], ['country'])).fetchall()
        self.assertEqual(rows, [('(unmapped)', 10, 1), ('GB', 270, 3), ('IE', 40, 1)])

    def test_ratio_is_not_additive(self):
        total = self.con.execute(m.compile_query(['revenue_per_customer'])).fetchone()[0]
        parts = self.con.execute(m.compile_query(['revenue_per_customer'], ['country'])).fetchall()
        self.assertEqual(total, 64.0)
        self.assertNotEqual(sum(p[1] for p in parts), total)

    def test_unknown_names_rejected(self):
        with self.assertRaises(m.SemanticError):
            m.compile_query(['revenue'], ['segment'])
        with self.assertRaises(m.SemanticError):
            m.compile_query(['profit'])

    def test_compiled_sql_has_no_injection_path(self):
        with self.assertRaises(m.SemanticError):
            m.compile_query(['revenue'], ['country; DROP TABLE fact_txn'])

    def test_reconciliation(self):
        self.assertEqual(m.reconcile(self.con), (320, 320, 320))


if __name__ == '__main__':
    unittest.main()
