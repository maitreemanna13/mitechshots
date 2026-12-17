import unittest
from decimal import Decimal

import recon as R


class Recon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = R.generate()

    def test_hops_only_lose_rows(self):
        sizes = [len(rows) for _, rows in R.hops(self.src)]
        self.assertEqual(sizes, sorted(sizes, reverse=True))

    def test_breaks_explain_the_difference(self):
        rep = R.hops(self.src)[-1][1]
        b = R.breaks(self.src, rep)
        expected = sum(r['amount'] * R.FX[r['currency']] for r in self.src)
        reported = sum(r['gbp'] for r in rep)
        missing = sum(v for _, kind, v in b if kind.startswith('missing'))
        self.assertLess(abs(expected - missing - reported), Decimal('1'))   # only rounding left

    def test_timing_clears_next_day(self):
        b1 = R.breaks(self.src, R.hops(self.src)[-1][1])
        b2 = R.breaks(self.src, R.hops(self.src, 1)[-1][1], 1)
        cleared = {k for k, *_ in b1} - {k for k, *_ in b2}
        self.assertEqual(cleared, {k for k, kind, _ in b1 if kind == 'missing: timing'})
        self.assertFalse(any(kind == 'missing: timing' for _, kind, _ in b2))

    def test_rounding_within_tolerance(self):
        rep = R.report(self.src)
        self.assertFalse(any(kind == 'value' for _, kind, _ in R.breaks(self.src, rep, 1)))


if __name__ == '__main__':
    unittest.main()
