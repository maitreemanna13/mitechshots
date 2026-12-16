import unittest
from ring import Ring, by_range, mod_n

KEYS = [f'P{i:05d}' for i in range(10_000)]
FOUR, FIVE = ['n1', 'n2', 'n3', 'n4'], ['n1', 'n2', 'n3', 'n4', 'n5']


class Sharding(unittest.TestCase):
    def test_mod_n_moves_most(self):
        self.assertEqual(sum(mod_n(k, FOUR) != mod_n(k, FIVE) for k in KEYS), 7908)

    def test_ring_moves_only_to_new_node(self):
        a, b = Ring(FOUR, 100), Ring(FIVE, 100)
        moved = [k for k in KEYS if a.owners(k)[0] != b.owners(k)[0]]
        self.assertEqual(len(moved), 2172)
        self.assertTrue(all(b.owners(k)[0] == 'n5' for k in moved))

    def test_replicas_distinct(self):
        r = Ring(FIVE, 100)
        self.assertTrue(all(len(set(r.owners(k, 3))) == 3 for k in KEYS[:500]))

    def test_range(self):
        self.assertEqual(by_range(364, [(90, 'q1'), (181, 'q2'), (273, 'q3'), (366, 'q4')]), 'q4')


if __name__ == '__main__':
    unittest.main()
