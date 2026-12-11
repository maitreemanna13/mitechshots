"""Tests for sizing.py.  Run: python -m unittest test_sizing.py"""
import unittest

from sizing import Executor, Job, Node, size


class SizingTests(unittest.TestCase):
    def test_container_includes_overhead(self):
        self.assertAlmostEqual(Executor(cores=5, heap_gb=18).container_gb, 19.8, places=1)
        self.assertAlmostEqual(Executor(cores=1, heap_gb=2).container_gb, 2.375, places=3)   # 384 MB minimum

    def test_executors_per_node_limited_by_cores_or_memory(self):
        self.assertEqual(size(Job(100))['executors_per_node'], 3)                   # 15 usable cores // 5
        small_memory = Node(cores=64, memory_gb=48)
        self.assertEqual(size(Job(100), node=small_memory)['executors_per_node'], 2)  # 40 GB // 19.8 GB

    def test_cores_scale_with_volume_and_inverse_rate(self):
        a, b = size(Job(1024)), size(Job(1024, rate_mb_per_core_s=5.0))
        self.assertAlmostEqual(b['core_hours'], 2 * a['core_hours'])
        self.assertGreaterEqual(b['cores'], 2 * a['cores'] - 5)

    def test_longer_sla_same_work(self):
        a, b = size(Job(10240)), size(Job(10240, sla_minutes=240))
        self.assertEqual(a['core_hours'], b['core_hours'])
        self.assertLess(b['cores'], a['cores'])

    def test_shuffle_partitions(self):
        r = size(Job(10240))
        self.assertEqual(r['shuffle_partitions'], 26215)                             # 5,120 GB / 200 MB
        self.assertLessEqual(r['shuffle_mb_per_task'], 200)
        self.assertGreaterEqual(size(Job(1))['shuffle_partitions'], size(Job(1))['cores'])

    def test_node_hours(self):
        # a longer SLA does not change the cost when nodes are fully used
        self.assertAlmostEqual(size(Job(1024))['node_hours'], size(Job(1024, sla_minutes=240))['node_hours'], places=6)
        # 8-core executors leave 7 of 15 usable cores idle on each node
        self.assertGreater(size(Job(10240), executor=Executor(cores=8))['node_hours'],
                           1.5 * size(Job(10240))['node_hours'])

    def test_more_cores_per_executor_less_memory_per_task(self):
        self.assertLess(Executor(cores=8).per_task_mb, Executor(cores=5).per_task_mb)


if __name__ == '__main__':
    unittest.main()
