import itertools
import unittest
from content import findings
from contract import EVENTS, assess, conforms
from solutions import SOLUTIONS, EventLog, Intervals, Overwrite


class Blocks(unittest.TestCase):
    def test_overwriting_fails_only_where_the_past_matters(self):
        r = assess(Overwrite)
        self.assertFalse(conforms(r))
        self.assertTrue(r['one key can be erased'])
        self.assertFalse(r['value at any time, late events included'])

    def test_two_designs_conform(self):
        self.assertTrue(conforms(assess(EventLog)) and conforms(assess(Intervals)))

    def test_the_conforming_designs_agree_for_every_arrival_order(self):
        for order in itertools.permutations(EVENTS):
            stores = [EventLog(), Intervals()]
            for s in stores:
                for e in order:
                    s.put(*e)
            a, b = ([s.as_of(k, t) for k in ('ACC-1', 'ACC-2') for t in range(0, 40, 5)] for s in stores)
            self.assertEqual(a, b)

    def test_checks_do_not_disturb_each_other(self):
        self.assertEqual(assess(EventLog), assess(EventLog))

    def test_unused_content_is_found(self):
        self.assertEqual(len(findings()), 4)


if __name__ == '__main__':
    unittest.main()
