import unittest
from stream_scale import key_skew, lifecycle, partitions, state, tiered


class PetabyteTests(unittest.TestCase):
    def test_partitions_bound_by_writes(self):
        p = partitions(100)
        self.assertEqual(p['for writes'], 348)
        self.assertEqual(p['with headroom'], 521)

    def test_tiered_storage_shrinks_brokers(self):
        t = tiered(100, 30, 1)
        self.assertEqual(t['all local TB'] / t['tiered: broker TB'], 30)

    def test_salting_spreads_a_hot_key(self):
        self.assertGreater(key_skew(hot_share=0.10), 5)
        self.assertLess(key_skew(hot_share=0.10, salt=64), 1.5)

    def test_incremental_checkpoints(self):
        s = state(500, 200, 0.05)
        self.assertEqual(s['state GB'], 100)
        self.assertAlmostEqual(s['incremental checkpoint s'], 5)

    def test_lifecycle_cheaper_and_complete(self):
        l = lifecycle(5)
        self.assertLess(l['lifecycle'], l['all hot'] / 4)
        self.assertAlmostEqual(sum(l['TB hot / infrequent / archive']), 5000, delta=1)


if __name__ == '__main__':
    unittest.main()
