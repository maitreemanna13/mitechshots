import unittest

from pipeline import crash_test, mark_first, rows_first, rows_first_by_key
from quality_math import busiest, catch_up, in_parallel, in_series, minutes_down


class Reliability(unittest.TestCase):
    def test_order_of_writes_decides_the_failure(self):
        self.assertEqual(crash_test(mark_first)['duplicates'], 0)
        self.assertGreater(crash_test(mark_first)['lost rows'], 0)
        self.assertEqual(crash_test(rows_first)['lost rows'], 0)
        self.assertGreater(crash_test(rows_first)['duplicates'], 0)

    def test_by_key_survives_every_crash_point(self):
        r = crash_test(rows_first_by_key)
        self.assertEqual((r['lost rows'], r['duplicates']), (0, 0))


class Arithmetic(unittest.TestCase):
    def test_availability(self):
        self.assertAlmostEqual(in_series(0.9, 0.9), 0.81)
        self.assertAlmostEqual(in_parallel(0.9, 2), 0.99)
        self.assertEqual(minutes_down(0.999), 43.2)

    def test_catch_up(self):
        self.assertIsNone(catch_up(100, 100, 10))
        self.assertEqual(catch_up(100, 200, 10), 10.0)

    def test_one_key_cannot_be_split(self):
        self.assertEqual(busiest({'a': 10}, 64), 1.0)


if __name__ == '__main__':
    unittest.main()
