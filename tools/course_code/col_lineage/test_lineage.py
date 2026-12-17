import unittest

import lineage as L


class Lineage(unittest.TestCase):
    def test_parse(self):
        target, inputs, direct, indirect = L.parse(L.JOBS['stg_exposure'])
        self.assertEqual(target, 'stg.exposure')
        self.assertEqual(inputs, ['core.accounts', 'core.customers'])
        self.assertEqual(direct['exposure'], ([('core.accounts', 'balance'), ('core.accounts', 'undrawn')], 'TRANSFORMATION'))
        self.assertEqual(direct['account_id'][1], 'IDENTITY')
        self.assertEqual(indirect[('core.accounts', 'status')], {'FILTER'})

    def test_split_respects_brackets(self):
        self.assertEqual(L.split_top('SUM(a, b) AS x, c AS y'), ['SUM(a, b) AS x', ' c AS y'])

    def test_upstream(self):
        up, _ = L.graph([L.event(j) for j in L.JOBS])
        srcs = {n for n in L.walk(up, ('reg.large_exposures', 'total_exposure')) if n not in up}
        self.assertEqual(srcs, {('core.accounts', 'balance'), ('core.accounts', 'undrawn'), ('ref.fx_rates', 'rate')})

    def test_column_level_is_narrower(self):
        events = [L.event(j) for j in L.JOBS]
        _, down = L.graph(events)
        self.assertLess(len(L.walk(down, ('core.accounts', 'undrawn'))), len(L.table_level_impact(events, 'core.accounts')))

    def test_dead_end(self):
        self.assertEqual(L.dead_ends([L.event(j) for j in L.JOBS]), ['stg.card_exposure'])


if __name__ == '__main__':
    unittest.main()
