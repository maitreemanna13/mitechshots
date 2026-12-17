import unittest

import case as C


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.manifest = C.generate()
        cls.gl = C.gl_totals(cls.files)

    def test_v1_green_but_wrong(self):
        landed, fx = C.landing(self.files, '02:00')
        v1 = C.run_v1(landed, fx)
        self.assertEqual(v1['status'], 'SUCCESS')
        self.assertGreater(abs(v1['gbp'] - C.gl_gbp(self.gl)), 1000)

    def test_attribution_is_complete(self):
        landed, fx = C.landing(self.files, '02:00')
        target, got, parts = C.attribute(self.files, landed, fx)
        self.assertEqual(sum(a for _, a in parts), got - target)
        self.assertLess(abs(parts[-1][1]), C.TOLERANCE_GBP)

    def test_controls_hold_then_publish(self):
        v2 = C.run_v2(*C.landing(self.files, '02:00'), self.manifest, self.gl)
        self.assertEqual(v2['status'], 'HELD')
        self.assertEqual(len(v2['reasons']), 2)
        v2 = C.run_v2(*C.landing(self.files, '03:00'), self.manifest, self.gl)
        self.assertEqual(v2['status'], 'PUBLISHED')
        self.assertEqual(v2['rows'], sum(m['rows'] for m in self.manifest))


if __name__ == '__main__':
    unittest.main()
