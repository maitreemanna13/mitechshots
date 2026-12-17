import unittest

import cde as C


class Cde(unittest.TestCase):
    def test_selection(self):
        _, cdes = C.select_cdes()
        self.assertEqual(cdes, ['exposure_amount', 'counterparty_id', 'risk_rating', 'product_code'])
        self.assertAlmostEqual(C.score('exposure_amount'), 3 * 3 + 1 + 6.4 + 5)

    def test_generation_repeatable(self):
        self.assertEqual(C.generate(100), C.generate(100))

    def test_cde_threshold_catches_more(self):
        q = C.quality(C.generate())
        _, cdes = C.select_cdes()
        strict = C.report_status(q, set(cdes))
        loose = C.report_status(q, set())
        self.assertEqual(strict['capital (RWA)'][0], ['risk_rating'])
        self.assertEqual(loose['capital (RWA)'][0], [])

    def test_checks(self):
        self.assertFalse(C.CHECKS['exposure_amount'](-1))
        self.assertFalse(C.CHECKS['risk_rating']('NR'))


if __name__ == '__main__':
    unittest.main()
