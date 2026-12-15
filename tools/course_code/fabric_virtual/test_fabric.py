import unittest
from layer import copy_nightly, filter_pushdown, from_copy, no_pushdown, semijoin_pushdown
from sources import billing, crm


class Fabric(unittest.TestCase):
    def test_all_plans_agree(self):
        answers = {p(crm(), billing(), 'IE') for p in (no_pushdown, filter_pushdown, semijoin_pushdown)}
        self.assertEqual(answers, {51502})

    def test_pushdown_moves_fewer_rows(self):
        moved = []
        for p in (no_pushdown, filter_pushdown, semijoin_pushdown):
            c, b = crm(), billing()
            p(c, b, 'IE')
            moved.append(c.rows_sent + b.rows_sent)
        self.assertEqual(moved, [12000, 10100, 101])

    def test_copy_is_stale(self):
        c, b = crm(), billing()
        copy = copy_nightly(c, b)
        b.con.execute('INSERT INTO invoice VALUES (10000, 40, 5000)')
        self.assertEqual(semijoin_pushdown(c, b, 'IE') - from_copy(copy, 'IE'), 5000)

    def test_outage(self):
        b = billing(); b.up = False
        with self.assertRaises(ConnectionError):
            semijoin_pushdown(crm(), b, 'IE')


if __name__ == '__main__':
    unittest.main()
