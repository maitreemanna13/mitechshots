import unittest

import evalkit as E


class EvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = E.suite()
        cls.r1, cls.r2 = E.run_suite(cls.tasks, 'v1'), E.run_suite(cls.tasks, 'v2')

    def test_metric_ordering(self):
        m = E.metrics(self.tasks, self.r1)
        self.assertLessEqual(m['pass^k'], m['pass@1'])
        self.assertLessEqual(m['pass@1'], m['pass@k'])

    def test_permissions_regression_visible(self):
        self.assertLess(E.by_category(self.tasks, self.r2)['permissions'],
                        E.by_category(self.tasks, self.r1)['permissions'])

    def test_bootstrap_interval_ordered(self):
        lo, hi = E.bootstrap_delta(E.task_rates(self.tasks, self.r1), E.task_rates(self.tasks, self.r2))
        self.assertLess(lo, hi)

    def test_judge_bias(self):
        j = E.judge_report(E.judged_answers())
        self.assertGreater(j['false_pass_long'], j['false_pass_short'])

    def test_trace_has_tool_spans(self):
        spans = E.trace_run(self.tasks[0], 'v1')
        self.assertTrue(any(a.get('gen_ai.tool.name') for _, _, a in spans))


if __name__ == '__main__':
    unittest.main()
