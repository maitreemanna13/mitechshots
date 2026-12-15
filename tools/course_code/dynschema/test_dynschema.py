import sqlite3
import unittest
from data import CLAIMS, CLAIMS_HEADER, DAYS, MAPPINGS, REGISTERED
from mapping import compile_select, decide, drift, q


class DynamicSchema(unittest.TestCase):
    def test_claims_transformed(self):
        con = sqlite3.connect(':memory:')
        con.execute('CREATE TABLE raw_claims (' + ', '.join(f'"{c}" TEXT' for c in CLAIMS_HEADER) + ')')
        con.executemany('INSERT INTO raw_claims VALUES (?, ?, ?, ?)', CLAIMS)
        con.execute(compile_select('raw_claims', 'claims', MAPPINGS['claims']))
        rows = con.execute('SELECT * FROM claims ORDER BY claim_id').fetchall()
        self.assertEqual(rows[0], ('C-101', 1250.0, 'OPEN', 2026))
        self.assertEqual(rows[2][2], 'OPEN')

    def test_unsafe_identifier_refused(self):
        with self.assertRaises(ValueError):
            q('a"; DROP TABLE x; --')

    def test_policies(self):
        got = [tuple(decide(p, drift(REGISTERED, h, r), REGISTERED)[0] for p in ('evolve', 'ignore', 'fail'))
               for _, h, r in DAYS]
        self.assertEqual(got, [('load',) * 3, ('load', 'load', 'stop'), ('load',) * 3, ('stop',) * 3,
                               ('load', 'stop', 'stop')])


if __name__ == '__main__':
    unittest.main()
