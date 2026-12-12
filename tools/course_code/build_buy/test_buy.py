import unittest

from connectors import CANDIDATES, EXPECTED, WEEK, LogBased, acceptance
from tco import OPTIONS, break_even, tco


class Suite(unittest.TestCase):
    def test_log_based_reaches_the_expected_table(self):
        c = LogBased()
        c.run(WEEK)
        self.assertEqual(c.table, EXPECTED)

    def test_each_other_candidate_fails_one_thing(self):
        failed = {n: [k for k, ok in acceptance(m).items() if not ok] for n, m in CANDIDATES.items()}
        self.assertEqual(failed['vendor, log-based'], [])
        self.assertIn('deleted orders disappear', failed['vendor, standard'])
        self.assertEqual(failed['in-house prototype'], ['new column arrives'])


class Cost(unittest.TestCase):
    def test_tco_by_hand(self):
        o = dict(setup=10, licence=5, per_million=0.1, days_month=1, exit=2)
        self.assertEqual(tco(o, [10, 10]), 10 + 2 * (5 + 12 * (1 + 0.5)) + 2)

    def test_break_even_is_the_first_volume(self):
        a, b = OPTIONS.values()
        r = break_even(a, b)
        self.assertLessEqual(tco(b, [r] * 3), tco(a, [r] * 3))
        self.assertGreater(tco(b, [r - 1] * 3), tco(a, [r - 1] * 3))


if __name__ == '__main__':
    unittest.main()
