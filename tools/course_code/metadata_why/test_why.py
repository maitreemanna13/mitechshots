import sqlite3
import unittest
import bespoke
import framework


def fresh():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE audit (target, row_count)')
    return con


class Why(unittest.TestCase):
    def test_same_rows_loaded(self):
        a, b = fresh(), fresh()
        for job in bespoke.JOBS:
            job(a)
        framework.run(b)
        for m in framework.METADATA:
            t = m['target']
            self.assertEqual(a.execute(f'SELECT count(*) FROM {t}').fetchone(), b.execute(f'SELECT count(*) FROM {t}').fetchone())

    def test_framework_audits_and_trims_everything(self):
        b = fresh()
        framework.run(b)
        self.assertEqual(b.execute('SELECT count(*) FROM audit').fetchone()[0], 6)
        self.assertEqual(b.execute("SELECT name FROM brokers WHERE broker_id = 'B1'").fetchone()[0], 'North Ltd')

    def test_bespoke_drifted(self):
        a = fresh()
        for job in bespoke.JOBS:
            job(a)
        self.assertEqual(a.execute('SELECT count(*) FROM audit').fetchone()[0], 5)
        self.assertEqual(a.execute("SELECT name FROM brokers WHERE broker_id = 'B1'").fetchone()[0], ' North Ltd')

    def test_new_source_is_one_row(self):
        b = fresh()
        framework.run(b, framework.METADATA + [{'source': 'products', 'target': 'products', 'key': 'product_id'}])
        self.assertEqual(b.execute('SELECT count(*) FROM products').fetchone()[0], 2)


if __name__ == '__main__':
    unittest.main()
