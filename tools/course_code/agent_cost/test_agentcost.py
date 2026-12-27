import unittest

import agentcost as C


class CostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = C.tasks(n=3000)

    def test_each_lever_reduces_cost(self):
        steps = [{}, {'cache': True}, {'cache': True, 'route': True},
                 {'cache': True, 'route': True, 'budget': 16},
                 {'cache': True, 'route': True, 'budget': 16, 'batch': True}]
        costs = [C.scenario(self.ts, **kw)['monthly'] for kw in steps]
        self.assertEqual(costs, sorted(costs, reverse=True))

    def test_cache_cheaper_after_first_call(self):
        self.assertEqual(C.call_cost('large', 0, True), C.call_cost('large', 0, False))
        self.assertLess(C.call_cost('large', 1, True), C.call_cost('large', 1, False))

    def test_routing_loses_when_small_model_fails_often(self):
        self.assertGreater(C.scenario(self.ts, cache=True, route=True, small_fail=0.95)['monthly'],
                           C.scenario(self.ts, cache=True)['monthly'])

    def test_more_workers_less_wait(self):
        self.assertGreater(C.queue_wait(3)['p95'], C.queue_wait(6)['p95'])


if __name__ == '__main__':
    unittest.main()
