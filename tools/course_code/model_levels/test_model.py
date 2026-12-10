"""Checks the model lab.  Run:  python -m unittest test_model.py"""
import sqlite3
import unittest

from model_lab import LOGICAL, check_model, generate_ddl, load, resolve_many_to_many


class ModelTests(unittest.TestCase):
    def test_many_to_many_is_flagged_then_resolved(self):
        self.assertTrue(any('many-to-many' in p for p in check_model(LOGICAL)))
        self.assertEqual(check_model(resolve_many_to_many(LOGICAL)), [])

    def test_missing_identifier_is_flagged(self):
        bad = {'entities': {'X': {'id': 'x_id', 'attrs': {'name': 'TEXT'}}}, 'relationships': []}
        self.assertEqual(len(check_model(bad)), 1)

    def test_ddl_builds_and_enforces_keys(self):
        con = sqlite3.connect(':memory:')
        con.execute('PRAGMA foreign_keys = ON')
        con.executescript(generate_ddl(resolve_many_to_many(LOGICAL)))
        load(con)
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute("INSERT INTO posting VALUES (99, '2026-01-01', 1, 'NOPE')")
        self.assertEqual(con.execute('SELECT COUNT(*) FROM customer_account').fetchone()[0], 4)

    def test_optional_recursive_relationship_is_nullable(self):
        ddl = generate_ddl(resolve_many_to_many(LOGICAL))
        self.assertIn('referred_by_customer_id INTEGER,', ddl)


if __name__ == '__main__':
    unittest.main()
