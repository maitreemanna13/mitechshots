import unittest

import deps as D


class Deps(unittest.TestCase):
    def setUp(self):
        self.edges = D.lineage()

    def test_parse(self):
        t, s = D.parse('MERGE INTO dw.d USING stg.x s ON (1=1) JOIN ref.y r ON 1=1')
        self.assertEqual((t, s), ('dw.d', ['ref.y', 'stg.x']))

    def test_cycle_found(self):
        big = [g for g in D.scc(self.edges) if len(g) > 1]
        self.assertEqual(big, [['dw.claims_adjust', 'dw.fact_claims']])

    def test_waves_respect_order_and_limit(self):
        plan, load = D.waves(self.edges, 40000)
        where = {n: w for w, gs in enumerate(plan) for g in gs for n in g}
        self.assertTrue(all(where[a] <= where[b] for a, b in self.edges))
        self.assertTrue(all(gb <= 40000 for gb in load))
        self.assertEqual(sum(load), sum(D.SIZE_GB.values()))
        self.assertEqual(where['dw.fact_claims'], where['dw.claims_adjust'])

    def test_oversized_group_rejected(self):
        with self.assertRaises(ValueError):
            D.waves(self.edges, 30000)

    def test_hidden_contracts(self):
        self.assertIn(('actuarial extract', 'stg.policy'), D.hidden_contracts(self.edges))
        self.assertNotIn(('board pack', 'mart.finance'), D.hidden_contracts(self.edges))


if __name__ == '__main__':
    unittest.main()
