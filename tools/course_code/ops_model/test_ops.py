import unittest

from ops import ExpectationFailed, apply_expectations, run_job

T = [('a', [], 'All succeeded', 1), ('b', ['a'], 'All succeeded', 0), ('c', ['a'], 'All succeeded', 0),
     ('d', ['b', 'c'], 'None failed', 0), ('e', ['b', 'c'], 'All failed', 0), ('f', ['b', 'c'], 'All done', 0)]


class Jobs(unittest.TestCase):
    def test_retry_then_success(self):
        s, a = run_job(T, lambda t, n: not (t == 'a' and n == 1))
        self.assertEqual(s['a'], 'Succeeded')
        self.assertEqual(a['a'], 2)

    def test_unmet_conditions(self):
        s, _ = run_job(T, lambda t, n: t != 'b')
        self.assertEqual((s['b'], s['d'], s['e'], s['f']), ('Failed', 'Upstream failed', 'Excluded', 'Succeeded'))

    def test_upstream_failure_propagates(self):
        s, _ = run_job(T, lambda t, n: t != 'a')
        self.assertEqual(s['b'], 'Upstream failed')
        self.assertEqual(s['e'], 'Succeeded')          # both inputs failed upstream

    def test_repair_reruns_failed_and_dependants(self):
        first, _ = run_job(T, lambda t, n: t != 'b')
        s, a = run_job(T, lambda t, n: True, previous=first)
        self.assertEqual(sorted(a), ['b', 'd', 'e', 'f'])
        self.assertEqual(s['d'], 'Succeeded')


class Expectations(unittest.TestCase):
    rows = [{'x': 1}, {'x': -1}]

    def test_warn_keeps(self):
        out, m = apply_expectations(self.rows, [('pos', lambda r: r['x'] > 0, 'warn')])
        self.assertEqual((len(out), m['pos']), (2, 1))

    def test_drop(self):
        out, _ = apply_expectations(self.rows, [('pos', lambda r: r['x'] > 0, 'drop')])
        self.assertEqual(out, [{'x': 1}])

    def test_fail(self):
        with self.assertRaises(ExpectationFailed):
            apply_expectations(self.rows, [('pos', lambda r: r['x'] > 0, 'fail')])


if __name__ == '__main__':
    unittest.main()
