import unittest

import assess as A


class Assess(unittest.TestCase):
    def test_features(self):
        sql = "SELECT NVL(a,0), DECODE(b,1,2) FROM t WHERE ROWNUM < 5 AND x = y(+) CONNECT BY PRIOR id = p"
        self.assertEqual(A.features(sql), {'CONNECT BY': 1, 'ROWNUM': 1, 'DECODE': 1, 'NVL': 1, '(+) outer join': 1})

    def test_no_false_positive(self):
        self.assertEqual(A.features('SELECT nvl_flag, decoded FROM rownum_audit'), {})

    def test_effort(self):
        s = {'sql': 'EXECUTE IMMEDIATE x; SELECT NVL(a, 0) FROM t'}
        self.assertAlmostEqual(A.script_effort(s), 2 + 5 + 0.1)

    def test_deterministic_estate(self):
        self.assertEqual(A.estate(), A.estate())
        s = A.summary(*A.estate())
        self.assertEqual((s['tables'], s['scripts'], s['cold_tables'], s['unused_scripts']), (120, 60, 48, 28))

    def test_write_only_tables(self):
        # In Python, '-' binds tighter than '&', so both spellings mean (written - read) & cold.
        written, read, cold = {'a', 'b', 'c'}, {'b'}, {'a', 'b'}
        self.assertEqual(written - read & cold, {'a'})
        self.assertEqual((written - read) & cold, {'a'})


if __name__ == '__main__':
    unittest.main()
