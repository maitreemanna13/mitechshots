import unittest
from decimal import Decimal

import typemap as T


class TypeMap(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(T.map_type('NUMBER(9)')[0], 'INT')
        self.assertEqual(T.map_type('NUMBER(18,0)')[0], 'BIGINT')
        self.assertEqual(T.map_type('NUMBER(14,2)')[0], 'DECIMAL(14,2)')
        self.assertTrue(T.map_type('NUMBER')[1])  # unbounded always warns

    def test_oracle_date_keeps_time(self):
        self.assertEqual(T.map_type('DATE', 'oracle')[0], 'TIMESTAMP_NTZ')
        self.assertEqual(T.map_type('DATE', 'teradata')[0], 'DATE')

    def test_decimal_fit(self):
        self.assertEqual(T.fit_decimal('123.456', 5, 2), (Decimal('123.46'), True))
        self.assertEqual(T.fit_decimal('1234.5', 5, 2), (None, True))
        self.assertEqual(T.fit_decimal('0.05', 5, 2), (Decimal('0.05'), False))

    def test_profile(self):
        self.assertEqual(T.profile_decimal(['0.0425', '12']), (8, 4))  # 2 integer + 2 headroom + 4 scale
        self.assertEqual(T.profile_decimal(['1000']), (6, 0))  # trailing zeros are integer digits
        self.assertIsNone(T.profile_decimal(['1' * 40]))  # more than 28 digits: no silent rounding

    def test_ddl(self):
        out, warnings = T.convert_ddl('CREATE TABLE a.b (X NUMBER(10,2) NOT NULL, Y CHAR(2))')
        self.assertIn('x DECIMAL(10,2)', out)
        self.assertEqual([c for c, _ in warnings], ['y'])

    def test_semantics(self):
        self.assertEqual(T.char_compare('A', 'A  ', 3), (True, False))
        self.assertIsNone(T.oracle_empty(''))
        self.assertEqual(T.to_utc('2026-03-29T03:30:00+02:00'), T.to_utc('2026-03-29T01:30:00+00:00'))


if __name__ == '__main__':
    unittest.main()
