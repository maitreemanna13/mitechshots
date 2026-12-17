import unittest

import gov as G


class Gov(unittest.TestCase):
    def test_scores(self):
        s = G.area_scores()
        self.assertEqual(len(s), 11)
        self.assertEqual(s['metadata'], (1.5, 1))

    def test_gaps_critical_first(self):
        g = G.gaps()
        crit = [r[0] in G.CRITICAL for r in g]
        self.assertEqual(crit, sorted(crit, reverse=True))
        self.assertEqual(g[0][0], 'metadata')

    def test_queue(self):
        self.assertEqual(G.wait_days(10, 10), float('inf'))
        self.assertAlmostEqual(G.wait_days(1, 2), 15.0)

    def test_hybrid_beats_both(self):
        h = G.model('hybrid')[0]
        self.assertLess(h, G.model('centralised')[0])
        self.assertLess(h, G.model('federated')[0])


if __name__ == '__main__':
    unittest.main()
