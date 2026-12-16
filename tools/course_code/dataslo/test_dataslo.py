import unittest
from history import data_age, simulate
from slo import alerts, attainment, burn, good_minutes


class SloTests(unittest.TestCase):
    def test_attainment(self):
        self.assertEqual(attainment(good_minutes([10, 200, 50, 130], 120)), 0.5)

    def test_burn_rate(self):
        good = [True] * 90 + [False] * 10
        self.assertAlmostEqual(burn(good, 100, 100, 0.99), 10.0)

    def test_alert_needs_both_windows(self):
        good = [True] * 600 + [False] * 30 + [True] * 600
        fired = alerts(good, 0.99, [('page', 60, 5, 14.4)])
        self.assertEqual(len(fired), 1)
        self.assertGreaterEqual(fired[0][0], 600)

    def test_no_alert_when_healthy(self):
        self.assertEqual(alerts([True] * 2000, 0.99, [('page', 60, 5, 14.4)]), [])

    def test_simulation_repeatable_and_ages_non_negative(self):
        loads = simulate()
        self.assertEqual(loads, simulate())
        self.assertGreaterEqual(min(data_age(loads)), 0)


if __name__ == '__main__':
    unittest.main()
