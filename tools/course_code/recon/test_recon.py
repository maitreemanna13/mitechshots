import unittest
from data import AUDIT, SOURCE, faulty_target
from recon import balanced, drill, fingerprint, totals


class Recon(unittest.TestCase):
    def setUp(self):
        self.t = faulty_target()

    def test_balance_catches_two(self):
        self.assertEqual([d for d, a in AUDIT.items() if not balanced(*a)], ['d2', 'd4'])

    def test_totals_miss_the_swap(self):
        self.assertEqual(totals(SOURCE['d5']), totals(self.t['d5']))

    def test_fingerprint_catches_all(self):
        self.assertEqual([d for d in SOURCE if fingerprint(SOURCE[d]) != fingerprint(self.t[d])], ['d2', 'd3', 'd4', 'd5'])

    def test_drill(self):
        self.assertEqual(drill(SOURCE['d4'], self.t['d4']), ['Y402 appears 2 times'])
        self.assertEqual(len(drill(SOURCE['d5'], self.t['d5'])), 2)


if __name__ == '__main__':
    unittest.main()
