import unittest

import estimate as E


class EstimateTests(unittest.TestCase):
    def test_clickstream_numbers(self):
        r = E.estimate(E.PROMPTS['clickstream'])
        self.assertEqual(r['events_day'], 2e9)
        self.assertAlmostEqual(r['avg_per_s'], 2e9 / 86400)
        self.assertAlmostEqual(r['raw_tb_day'], 2.0)
        self.assertAlmostEqual(r['stored_tb'], 2.0 * 730 / 6)

    def test_iot_rate(self):
        self.assertAlmostEqual(E.estimate(E.PROMPTS['iot'])['avg_per_s'], 200_000)

    def test_diagnose_single_and_double_slips(self):
        p = E.PROMPTS['clickstream']
        self.assertEqual(E.diagnose(100, 100, p), 'ok')
        self.assertIn('unit slip', E.diagnose(1000, 1, p))
        both = E.diagnose(8, 1, p)
        self.assertIn('hours and days', both)
        self.assertIn('peak', both)

    def test_too_low(self):
        self.assertTrue(E.diagnose(1, 1000, E.PROMPTS['iot']).startswith('/1000'))

    def test_fmt(self):
        self.assertEqual(E.fmt(2e9), '2.0bn')
        self.assertEqual(E.fmt(23148), '23.1k')


if __name__ == '__main__':
    unittest.main()
