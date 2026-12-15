import sqlite3
import unittest
from data import CLAIMS, POLICIES, RULES
from rules import compile_rule, decide, evaluate, volume


def db():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE policies (policy_id TEXT)')
    con.executemany('INSERT INTO policies VALUES (?)', [(p,) for p in POLICIES])
    con.execute('CREATE TABLE claims (row_id INTEGER, claim_id TEXT, policy_id TEXT, amount REAL, status TEXT)')
    con.executemany('INSERT INTO claims VALUES (?, ?, ?, ?, ?)', CLAIMS)
    return con


class Quality(unittest.TestCase):
    def test_failing_rows(self):
        got = [x['ids'] for x in evaluate(db(), RULES)]
        self.assertEqual(got, [[4, 5], [9], [3], [6], [7], [8]])

    def test_modes(self):
        res = evaluate(db(), RULES)
        self.assertEqual(decide(res, 'batch'), ('stop', set()))
        self.assertEqual(decide(res, 'row'), ('publish', {3, 4, 5, 6, 8, 9}))

    def test_threshold(self):
        self.assertEqual(evaluate(db(), RULES)[-1]['verdict'], 'warn')

    def test_volume(self):
        self.assertEqual(volume(12, 40, 0.5)[1], 'warn')

    def test_unsafe_name(self):
        with self.assertRaises(ValueError):
            compile_rule(dict(dataset='claims; --', column='x', rule='not_null'))


if __name__ == '__main__':
    unittest.main()
