import unittest

from decision import flip_point, normalise, ranking, totals

S = {'A': {'x': 5, 'y': 1}, 'B': {'x': 1, 'y': 5}}


class Decision(unittest.TestCase):
    def test_normalise(self):
        self.assertEqual(normalise({'x': 1, 'y': 3}), {'x': 0.25, 'y': 0.75})

    def test_totals(self):
        self.assertEqual(totals({'x': 3, 'y': 1}, S), {'A': 4.0, 'B': 2.0})

    def test_tie_breaks_by_name(self):
        self.assertEqual(ranking({'x': 1, 'y': 1}, S), ['A', 'B'])

    def test_flip_point(self):
        self.assertEqual(flip_point({'x': 3, 'y': 1}, S, 'y'), (3.5, 'B'))
        self.assertEqual(flip_point({'x': 3, 'y': 1}, S, 'x'), (0.5, 'B'))


if __name__ == '__main__':
    unittest.main()
