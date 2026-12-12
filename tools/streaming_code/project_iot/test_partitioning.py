import unittest

from partitioning import load, partition_key, shard_of


class PartitioningTest(unittest.TestCase):
    def test_a_normal_device_always_has_one_key(self):
        self.assertEqual({partition_key('D-7', s) for s in range(100)}, {'D-7'})

    def test_a_hot_gateway_uses_its_parts(self):
        self.assertEqual(len({partition_key('GW-1', s) for s in range(100)}), 8)

    def test_shard_is_in_range_and_stable(self):
        self.assertTrue(all(0 <= shard_of(f'D-{i}', 5) < 5 for i in range(500)))
        self.assertEqual(shard_of('D-1', 5), shard_of('D-1', 5))

    def test_splitting_lowers_the_peak(self):
        events = [('GW-1', s) for s in range(1000)]
        self.assertEqual(max(load(events, 8, lambda d, s: d)), 1000)
        self.assertLess(max(load(events, 8, partition_key)), 1000)


if __name__ == '__main__':
    unittest.main()
