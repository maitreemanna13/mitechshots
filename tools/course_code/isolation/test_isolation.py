import unittest
from cluster import arrivals, simulate


class IsolationTests(unittest.TestCase):
    def test_about_the_same_backfill_work_at_both_task_sizes(self):
        short = sum(t.size for t in arrivals(60) if t.kind == 'batch')
        long_ = sum(t.size for t in arrivals(60, task_scale=10) if t.kind == 'batch')
        self.assertLess(abs(short - long_) / short, 0.01)

    def test_fifo_breaks_streaming_slo(self):
        self.assertGreater(simulate('fifo')['micro-batches over SLO'], 0)

    def test_priority_fails_only_with_long_tasks(self):
        self.assertEqual(simulate('priority')['micro-batches over SLO'], 0)
        self.assertGreater(simulate('priority', task_scale=10)['micro-batches over SLO'], 0)

    def test_preemption_protects_streaming_but_wastes_work(self):
        r = simulate('preempt', task_scale=10)
        self.assertEqual(r['stream max s'], 5)
        self.assertGreater(r['wasted core-s'], 0)

    def test_pools_isolate_but_leave_cores_idle(self):
        r = simulate('pools', task_scale=10)
        self.assertEqual(r['micro-batches over SLO'], 0)
        self.assertGreater(r['idle core-s while work waited'], 0)

    def test_cap_leaving_four_cores_keeps_slo(self):
        self.assertEqual(simulate('cap', batch_cap=12, task_scale=10)['micro-batches over SLO'], 0)


if __name__ == '__main__':
    unittest.main()
