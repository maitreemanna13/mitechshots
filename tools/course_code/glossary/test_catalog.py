import sqlite3
import unittest

import catalog as C


class Catalog(unittest.TestCase):
    def test_harvest_reads_database(self):
        conn = sqlite3.connect(':memory:')
        conn.execute('CREATE TABLE t (a INTEGER, b TEXT)')
        self.assertEqual(C.harvest(conn), {('t', 'a'): 'INTEGER', ('t', 'b'): 'TEXT'})

    def test_coverage(self):
        cv = C.coverage(C.build())
        self.assertEqual((cv['columns'], cv['described'], cv['linked'], cv['owned_tables']), (19, 7, 6, 3))

    def test_conflict_found(self):
        self.assertEqual(C.conflicts(), [('Active customer', 'Active client')])

    def test_stale(self):
        self.assertEqual([t for t, _, _ in C.stale()], ['cust_daily'])


if __name__ == '__main__':
    unittest.main()
