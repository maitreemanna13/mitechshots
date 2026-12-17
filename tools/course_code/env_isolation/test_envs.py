import sqlite3
import unittest

import envs as E


class Envs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prod = E.make_prod()

    def test_config_and_hardcoded(self):
        self.assertEqual(E.config('prod')['catalog'], 'kestrel_prod')
        self.assertEqual({f for f, _ in E.hardcoded()}, {'models/dim_customer.sql', 'jobs/export.py'})

    def test_test_data_safe_and_intact(self):
        t = E.build_test(self.prod)
        self.assertEqual(E.orphans(t), 0)
        self.assertEqual(E.leak_scan(t, self.prod), [])
        self.assertEqual(t.execute('select count(*) from customers').fetchone()[0], 20)

    def test_parity_finds_type_drift(self):
        dev = sqlite3.connect(':memory:')
        dev.execute('create table customers (customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, postcode TEXT)')
        dev.execute('create table shipments (shipment_id TEXT PRIMARY KEY, customer_id TEXT, weight_kg TEXT, status TEXT)')
        self.assertEqual(E.parity({'dev': dev, 'prod': self.prod}), [('dev', 'shipments', 'weight_kg', 'type TEXT vs prod REAL')])

    def test_access_and_leaks(self):
        self.assertEqual(len(E.access_violations()), 2)
        dev = sqlite3.connect(':memory:')
        dev.execute('create table c (email TEXT)')
        dev.executemany('insert into c values (?)', self.prod.execute('select email from customers limit 3'))
        self.assertEqual(E.leak_scan(dev, self.prod), [('c', 'email', 3)])


if __name__ == '__main__':
    unittest.main()
