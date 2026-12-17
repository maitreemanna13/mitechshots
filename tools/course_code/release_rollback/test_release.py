import unittest

import release as R


class ReleaseTest(unittest.TestCase):
    def test_scan(self):
        self.assertEqual([f[2] for f in R.scan()], ['password-literal', 'private-key', 'aws-access-key-id'])
        self.assertEqual(R.scan({'a.py': 'pw = dbutils.secrets.get(scope="s", key="k")'}), [])

    def test_store_and_redaction(self):
        s = R.SecretStore()
        s.put('a/b', 'v1', 'admin')
        s.put('a/b', 'v2', 'admin')
        self.assertEqual(s.get('a/b', 'job'), 'v2')
        s.disable('a/b', 2, 'admin')
        self.assertEqual(s.get('a/b', 'job'), 'v1')
        self.assertEqual(R.redact('pw=v1', ['v1']), 'pw=[REDACTED]')

    def test_rotation(self):
        for order, expected in ((R.SAFE_ORDER, [True] * 4), (R.UNSAFE_ORDER, [False, False, True, True])):
            s, wh = R.SecretStore(), R.Warehouse()
            s.put('k/w', 'old', 'admin')
            wh.valid.add('old')
            self.assertEqual([ok for _, ok in R.rotate(s, wh, 'k/w', 'new', order)], expected)

    def test_semver(self):
        self.assertEqual(R.next_version('1.4.1', ['fix: x']), '1.4.2')
        self.assertEqual(R.next_version('1.4.1', ['fix: x', 'feat: y']), '1.5.0')
        self.assertEqual(R.next_version('1.4.1', ['feat!: z']), '2.0.0')
        self.assertEqual(R.next_version('1.4.1', ['docs: d']), '1.4.1')

    def test_blue_green(self):
        db = R.make_db()
        good = [(i, round(3.5 + (i % 17) * 0.25, 2)) for i in range(2010)]
        self.assertEqual(R.release(db, '1.5.0', good)[0], 'released')
        self.assertEqual(R.release(db, '1.5.1', [(i, w * 2) for i, w in good])[0], 'blocked before switch')
        self.assertEqual(R.current(db)[0], '1.5.0')

    def test_expand_contract(self):
        self.assertTrue(all(new for _, _, new in R.migrate(R.EXPAND_CONTRACT)))
        self.assertTrue(all(old for _, old, _ in R.migrate(R.EXPAND_CONTRACT)[:3]))
        self.assertFalse(R.migrate(R.ONE_STEP)[0][1])


if __name__ == '__main__':
    unittest.main()
