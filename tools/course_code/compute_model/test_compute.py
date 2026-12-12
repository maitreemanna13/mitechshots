import unittest

from compute import all_purpose, per_run


class Compute(unittest.TestCase):
    def test_all_purpose_single_run(self):
        r = all_purpose([(0, 10)], 1.0, 30, 5)
        self.assertEqual(r['billed_units'], 5 + 10 + 30)
        self.assertEqual(r['delays'], [5])

    def test_all_purpose_stays_up_between_close_runs(self):
        r = all_purpose([(0, 10), (20, 10)], 1.0, 30, 5)
        self.assertEqual(r['delays'], [5, 0])
        self.assertEqual(r['billed_units'], 5 + 10 + 5 + 10 + 30)

    def test_all_purpose_restarts_after_timeout(self):
        r = all_purpose([(0, 10), (100, 10)], 1.0, 30, 5)
        self.assertEqual(r['delays'], [5, 5])
        self.assertEqual(r['billed_units'], (5 + 10 + 30) * 2)

    def test_per_run(self):
        r = per_run([(0, 10), (50, 20)], 0.5, 4, 7)
        self.assertEqual(r['billed_units'], 0.5 * (14 + 24))
        self.assertEqual(r['idle_instance_minutes'], 7)


if __name__ == '__main__':
    unittest.main()
