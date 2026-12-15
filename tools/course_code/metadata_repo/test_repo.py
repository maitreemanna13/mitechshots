import sqlite3
import unittest
from repo import build, check


class Repository(unittest.TestCase):
    def test_constraints_refuse(self):
        con = build()
        for sql in ("INSERT INTO dataset (system_id, name, target_table, load_type, key_columns) VALUES (1, 'q', 'bq', 'incremental', 'id')",
                    "INSERT INTO source_system VALUES (9, 'x', 'database', 'Ops', 'vault:x;password=1')",
                    "INSERT INTO dependency VALUES (10, 10)"):
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute(sql)

    def test_checks_find_seeded_problems(self):
        found = check(build())
        self.assertEqual(found['datasets without columns'], ['endorsement'])
        self.assertEqual(found['likely personal data not marked'], ['holder.email'])
        self.assertEqual(found['dependency cycles'], ['policy > holder > claim > policy'])
        self.assertEqual(found['watermark of unsuitable type'], [])

    def test_history_keeps_old_version(self):
        con = build()
        con.execute("UPDATE dataset SET load_type = 'incremental', watermark_column = 'amount', version = 2 WHERE dataset_id = 12")
        self.assertEqual(con.execute('SELECT load_type FROM dataset_history WHERE dataset_id = 12 AND version = 1').fetchone()[0], 'full')
        self.assertEqual(check(con)['watermark of unsuitable type'], ['claim.amount (decimal)'])

    def test_clean_repository_has_no_findings(self):
        con = build()
        con.execute('DELETE FROM dependency WHERE dataset_id = 11')
        self.assertEqual(check(con)['dependency cycles'], [])


if __name__ == '__main__':
    unittest.main()
