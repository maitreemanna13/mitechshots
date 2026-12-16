import unittest

import secure as S


class Secure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.custs = S.customers()
        cls.clms = S.claims(cls.custs)

    def test_luhn(self):
        self.assertTrue(S.luhn_ok('4111111111111111'))
        self.assertFalse(S.luhn_ok('4111111111111112'))

    def test_scan(self):
        found = S.scan(self.custs)
        self.assertEqual({c: k for c, (k, _) in found.items()}, {'email': 'email', 'phone': 'uk phone', 'card': 'card number'})

    def test_tokens_keep_joins(self):
        t_c = S.protect(self.custs, {'customer_ref'}, S.token)
        t_k = S.protect(self.clms, {'customer_ref'}, S.token)
        self.assertEqual(S.join_count(t_c, t_k), S.join_count(self.custs, self.clms))
        self.assertEqual(len({c['customer_ref'] for c in t_c}), len(self.custs))  # no collisions

    def test_plain_hash_is_reversible(self):
        refs = [c['customer_ref'] for c in self.custs[:50]]
        space = range(10000, 100000)
        self.assertEqual(S.dictionary_attack([S.plain_hash(r) for r in refs], space, S.plain_hash), 50)
        self.assertEqual(S.dictionary_attack([S.token(r) for r in refs], space, lambda v: S.token(v, b'x')), 0)

    def test_controls(self):
        failed = [n for n, f in S.controls() if f]
        self.assertEqual(failed, ['marketing events', 'call recordings', 'broker extract'])


if __name__ == '__main__':
    unittest.main()
