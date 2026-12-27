import unittest

import finops as F


class FinOpsTests(unittest.TestCase):
    def setUp(self):
        self.m = F.make_month()
        self.base = F.total(self.m)

    def test_month_is_deterministic(self):
        self.assertEqual(F.total(F.make_month()), self.base)

    def test_levers_do_not_mutate_original(self):
        F.sequential(self.m)
        self.assertEqual(F.total(self.m), self.base)

    def test_sequential_saving_below_naive_sum(self):
        naive = sum(s for _, s, _, _ in F.standalone(self.m))
        _, final = F.sequential(self.m)
        self.assertLess(self.base - F.total(final), naive)

    def test_mandate_met(self):
        order = F.by_name([n for _, names in F.WAVES for n in names])
        _, final = F.sequential(self.m, order)
        self.assertGreaterEqual(1 - F.total(final) / self.base, 0.30)

    def test_commit_after_rightsize_is_cheaper(self):
        good, _ = F.sequential(self.m, F.by_name(['rightsize under-used clusters', 'one-year commitment on prod compute']))
        bad, _ = F.sequential(self.m, F.by_name(['one-year commitment on prod compute', 'rightsize under-used clusters']))
        self.assertLess(good[-1][2], bad[-1][2])

    def test_tiering_keeps_deleted_tables_deleted(self):
        c = F.copy_month(self.m)
        F.lever_delete_unused(c)
        F.lever_tiering(c)
        self.assertTrue(all(t['tier'] == 'hot' for t in c['tables'] if t.get('deleted')))

    def test_waves_cover_every_lever_once(self):
        names = [n for _, ns in F.WAVES for n in ns]
        self.assertEqual(sorted(names), sorted(lv[0] for lv in F.LEVERS))


if __name__ == '__main__':
    unittest.main()
