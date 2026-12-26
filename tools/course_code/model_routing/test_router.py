import unittest

import router as R


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.tasks = R.eval_set()

    def test_eval_set_is_fixed(self):
        self.assertEqual(len(self.tasks), 160)
        self.assertEqual(self.tasks[0], R.eval_set()[0])

    def test_bigger_is_more_accurate_and_costlier(self):
        s = {m: R.summarise(R.run(R.policy_always(m), self.tasks)) for m in R.MODELS}
        self.assertLess(s['small-open']['accuracy'], s['medium']['accuracy'])
        self.assertLess(s['medium']['accuracy'], s['large']['accuracy'])
        self.assertLess(s['small-open']['cost per 1k tasks'], s['large']['cost per 1k tasks'])

    def test_cascade_between(self):
        large = R.summarise(R.run(R.policy_always('large'), self.tasks))
        cas = R.summarise(R.run(R.policy_cascade, self.tasks, cascade=True))
        self.assertLess(cas['cost per 1k tasks'], large['cost per 1k tasks'])
        self.assertLess(cas['accuracy'], large['accuracy'])

    def test_failover_and_regression(self):
        f = R.with_failover(self.tasks)
        self.assertGreater(f['correct with failover'], f['correct without failover'])
        old, new = R.regression(self.tasks, 'medium', {'extract': -0.6})
        self.assertLess(new['extract'], old['extract'])
        self.assertNotIn('candidate', R.MODELS)


if __name__ == '__main__':
    unittest.main()
