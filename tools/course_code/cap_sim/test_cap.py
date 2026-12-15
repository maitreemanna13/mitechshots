import unittest
from store import Cluster, wait_for


def run(mode):
    c = Cluster(mode)
    c.write('A', 'k', 'v0')
    c.partition({'A'}, {'B', 'C'})
    results = [c.write('A', 'k', 'a'), c.write('B', 'k', 'b'), c.read('A', 'k')[0]]
    c.heal()
    return results, c.data['C']['k'][1]


class Cap(unittest.TestCase):
    def test_cp_minority_refuses(self):
        self.assertEqual(run('CP'), (['refused', 'ok', 'refused'], 'b'))

    def test_ap_answers_and_loses_one_side(self):
        self.assertEqual(run('AP'), (['ok', 'ok', 'ok'], 'b'))   # b was written later, so a is lost

    def test_quorum_latency(self):
        self.assertEqual([wait_for(n) for n in (1, 2, 3)], [2, 30, 90])

    def test_heal_converges(self):
        c = Cluster('AP')
        c.partition({'A'}, {'B', 'C'})
        c.write('B', 'k', 'x')
        c.write('A', 'k', 'y')
        c.heal()
        self.assertEqual({c.data[n]['k'][1] for n in 'ABC'}, {'y'})


if __name__ == '__main__':
    unittest.main()
