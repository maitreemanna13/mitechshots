import unittest
from contracts import CONTRACTS, level, may_go_live, open_points
from evidence import build, measure


class Levels(unittest.TestCase):
    def setUp(self):
        self.con = build()

    def test_all_six_levels(self):
        cases = [({'x': True}, 'irrelevant'), ({'a': True, 'x': True}, 'consistent'), ({'a': True}, 'compliant'),
                 ({'a': True, 'b': True, 'x': True}, 'conformant'), ({'a': True, 'b': True}, 'fully conformant'), ({'b': False}, 'non-conformant')]
        for built, expected in cases:
            self.assertEqual(level({'a', 'b'}, built), expected)

    def test_a_second_attempt_that_doubles_rows_is_found(self):
        self.assertFalse(measure(self.con, 'campaign')['rerun safe'])

    def test_lost_rows_are_found(self):
        self.assertFalse(measure(self.con, 'credit')['totals reconcile'])

    def test_exceptions_end(self):
        built = measure(self.con, 'credit')
        self.assertTrue(may_go_live('credit', built, 30))
        self.assertFalse(may_go_live('credit', built, 31))

    def test_an_exception_hides_nothing(self):
        self.assertEqual(len(open_points('credit', measure(self.con, 'credit'), 20)), 2)
        self.assertEqual(level(CONTRACTS['credit'][0], measure(self.con, 'credit')), 'non-conformant')


if __name__ == '__main__':
    unittest.main()
