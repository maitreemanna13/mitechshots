import unittest
from scale import backfill_hours, join_plan, layout, recompute


class ScaleTests(unittest.TestCase):
    def test_layout_at_10tb(self):
        r = layout(10)
        self.assertEqual(r['files/day'], 5000)
        self.assertEqual(r['scan GB: by date and region'], 125.0)
        self.assertLess(r['scan GB: by date and region'], r['scan GB: by date, clustered by region'])

    def test_incremental_reads_less(self):
        r = recompute(10)
        self.assertEqual(r['full recompute'] / r['new rows only, merged into gold'], 730)
        self.assertEqual(r['reprocess touched partitions'], 8 * 2500)

    def test_join_strategy(self):
        self.assertEqual(join_plan(2500, 0.5)['strategy'], 'broadcast')
        big = join_plan(2500, 50)
        self.assertEqual(big['strategy'], 'shuffle')
        self.assertEqual(big['hot key task GB'], 125.0)
        self.assertEqual(big['salt buckets for hot key'], 500)

    def test_backfill_scales_with_nodes(self):
        self.assertAlmostEqual(backfill_hours(10, 730, nodes=50) / backfill_hours(10, 730, nodes=200), 4)


if __name__ == '__main__':
    unittest.main()
