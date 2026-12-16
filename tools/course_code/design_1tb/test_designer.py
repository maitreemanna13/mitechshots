import unittest
from designer import OPTIONS, PROBLEMS, Workload, best, fit, storage_tb

BY = {o.name: o for o in OPTIONS}


class DesignerTests(unittest.TestCase):
    def test_choices_for_the_five_problems(self):
        self.assertEqual([best(w) for w in PROBLEMS],
                         ['single node', 'single node', 'serverless SQL', 'serverless SQL', 'always-on stream'])

    def test_startup_rules_out_short_windows(self):
        r = fit(Workload('x', 1000, 5), BY['Spark job cluster'])
        self.assertFalse(r['ok'])
        self.assertIn('start-up', r['why'])

    def test_single_node_has_a_ceiling(self):
        self.assertFalse(fit(Workload('x', 1000, 60), BY['single node'])['ok'])

    def test_streaming_cost_does_not_depend_on_freshness(self):
        s = BY['always-on stream']
        self.assertEqual(fit(Workload('a', 1000, 60), s)['cost'], fit(Workload('b', 1000, 1), s)['cost'])

    def test_simplicity_margin(self):
        self.assertEqual(best(PROBLEMS[0]), 'single node')
        self.assertEqual(best(PROBLEMS[0], margin=0), 'Spark job cluster')

    def test_storage(self):
        self.assertAlmostEqual(storage_tb(Workload('x', 1000, 60)), 182.5)


if __name__ == '__main__':
    unittest.main()
