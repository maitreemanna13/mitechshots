import unittest
from decimal import Decimal

import migrate as M


class MigrateTests(unittest.TestCase):
    def setUp(self):
        self.items = M.inventory()
        self.status = M.classify(self.items)

    def test_retired_have_no_live_consumers(self):
        cons = M.consumers(self.items)
        for name, s in self.status.items():
            if s == 'retire':
                self.assertTrue(all(self.status[c] == 'retire' for c in cons[name]))

    def test_layer_plan_needs_no_bridges(self):
        r = M.evaluate(self.items, self.status, M.plan(self.items, self.status, M.STRATEGIES['by dependency layer']))
        self.assertEqual(r['bridges'], 0)

    def test_capacity_respected(self):
        when = M.plan(self.items, self.status, M.STRATEGIES['by team'])
        for m in set(when.values()):
            load = sum(2 if self.status[n] == 'refactor' else 1 for n, w in when.items() if w == m)
            self.assertLessEqual(load, M.CAPACITY)

    def test_validation_catches_defects_that_sums_miss(self):
        src = M.source_rows(200)
        res = {c: ok for c, _, _, ok in M.validate(src, M.migrated_with_defects(src))}
        self.assertTrue(res['row count'] and res['sum(amount)'])
        self.assertFalse(res['checksum ts'] or res['checksum amount'] or res['checksum country'])

    def test_identical_copy_passes(self):
        src = M.source_rows(200)
        self.assertTrue(all(ok for *_, ok in M.validate(src, [dict(r) for r in src])))

    def test_scale_matters_in_checksum(self):
        a = [dict(id=1, ts=0, amount=Decimal('12.50'), country='UK')]
        b = [dict(id=1, ts=0, amount=Decimal('12.5'), country='UK')]
        self.assertNotEqual(M.checksum(a, 'amount'), M.checksum(b, 'amount'))


if __name__ == '__main__':
    unittest.main()
