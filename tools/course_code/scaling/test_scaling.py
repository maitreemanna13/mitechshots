import unittest
from autoscale import arrivals, fixed, reactive, run
from laws import amdahl, linear, usl


class LawTests(unittest.TestCase):
    def test_one_node_equal(self):
        self.assertEqual(linear(1, 10), amdahl(1, 10, 0.1))
        self.assertEqual(usl(1, 10, 0.1, 0.01), 10)

    def test_amdahl_ceiling(self):
        self.assertLess(amdahl(10_000, 1, 0.05), 20)

    def test_usl_retrograde(self):
        self.assertLess(usl(200, 1, 0.03, 0.0005), usl(40, 1, 0.03, 0.0005))


class AutoscaleTests(unittest.TestCase):
    def test_enough_fixed_capacity_never_lags(self):
        self.assertEqual(run([5_000.0] * 120, fixed(10))[1], 0)

    def test_too_little_capacity_lags(self):
        self.assertGreater(run([5_000.0] * 120, fixed(3))[1], 0)

    def test_reactive_cheaper_than_peak_fixed(self):
        rates = arrivals()
        self.assertLess(run(rates, reactive())[2], run(rates, fixed(30))[2])


if __name__ == '__main__':
    unittest.main()
