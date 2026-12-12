import unittest

from catalog import Denied, Metastore


def ms():
    m = Metastore()
    m.add_user('u', 'g')
    m.create_table('c.s.t', [{'x': 1}, {'x': 2}])
    return m


class Access(unittest.TestCase):
    def test_needs_all_three(self):
        m = ms()
        m.grant('SELECT', 'c.s.t', 'g')
        with self.assertRaises(Denied):
            m.select('u', 'c.s.t')
        m.grant('USE CATALOG', 'c', 'g')
        m.grant('USE SCHEMA', 'c.s', 'g')
        self.assertEqual(len(m.select('u', 'c.s.t')), 2)

    def test_catalog_level_inheritance(self):
        m = ms()
        for p in ('USE CATALOG', 'USE SCHEMA', 'SELECT'):
            m.grant(p, 'c', 'g')
        self.assertEqual(len(m.select('u', 'c.s.t')), 2)

    def test_use_privileges_alone_give_no_data(self):
        m = ms()
        m.grant('USE CATALOG', 'c', 'u')
        m.grant('USE SCHEMA', 'c.s', 'u')
        with self.assertRaises(Denied):
            m.select('u', 'c.s.t')

    def test_revoke(self):
        m = ms()
        for p in ('USE CATALOG', 'USE SCHEMA', 'SELECT'):
            m.grant(p, 'c', 'g')
        m.revoke('SELECT', 'c', 'g')
        with self.assertRaises(Denied):
            m.select('u', 'c.s.t')

    def test_filter_and_mask(self):
        m = ms()
        for p in ('USE CATALOG', 'USE SCHEMA', 'SELECT'):
            m.grant(p, 'c', 'g')
        m.set_row_filter('c.s.t', lambda _, __, r: r['x'] > 1)
        m.set_mask('c.s.t', 'x', lambda _, __, v: -v)
        self.assertEqual(m.select('u', 'c.s.t'), [{'x': -2}])


class Lifecycle(unittest.TestCase):
    def test_external_keeps_files(self):
        m = ms()
        m.create_table('c.s.e', [{'x': 1}], kind='external', location='s3://b/e')
        m.drop('c.s.e', 0)
        self.assertIn('s3://b/e', m.storage)
        with self.assertRaises(Denied):
            m.undrop('c.s.e', 1)

    def test_recovery_window(self):
        m = ms()
        m.drop('c.s.t', 0)
        self.assertEqual(m.purge(7), [])
        m.undrop('c.s.t', 7)
        m.drop('c.s.t', 10)
        self.assertEqual(m.purge(18), ['c.s.t'])
        self.assertNotIn('managed://c.s.t', m.storage)


if __name__ == '__main__':
    unittest.main()
