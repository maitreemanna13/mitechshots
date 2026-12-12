import unittest

from waves import BY_LAYER, BY_OUTCOME, READS, REPORTS_FIRST, bridges, complete, evaluate, fits


class Services(unittest.TestCase):
    def test_no_single_service_fits_everything(self):
        good = [set(fits(w)[0]) for w in ('nightly finance reports', 'fraud signals', 'credit model training')]
        self.assertEqual(set.intersection(*good), set())


class Waves(unittest.TestCase):
    def test_no_feeds_before_or_after(self):
        self.assertEqual(bridges(set()), [])
        self.assertEqual(bridges(set(READS)), [])

    def test_one_feed_serves_several_readers(self):
        moved = {'uk accounts'}                          # read by accounts and customers, both still on the old side
        self.assertEqual(bridges(moved), [('uk accounts', 'new to old')])

    def test_a_moved_report_with_old_inputs_is_not_complete(self):
        self.assertFalse(complete('liquidity report', set(REPORTS_FIRST[0])))

    def test_all_plans_end_complete(self):
        self.assertEqual({evaluate(p)[-1][3] for p in (BY_LAYER, BY_OUTCOME, REPORTS_FIRST)}, {15})

    def test_a_forgotten_component_is_refused(self):
        with self.assertRaises(ValueError):
            evaluate(BY_OUTCOME[:2])


if __name__ == '__main__':
    unittest.main()
