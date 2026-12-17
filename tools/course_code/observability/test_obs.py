import unittest

import obs as O


class Observability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tel = O.simulate()

    def test_every_log_carries_trace_and_span(self):
        import json
        for line in self.tel.logs:
            rec = json.loads(line)
            self.assertTrue(rec['trace_id'] and rec['span_id'].startswith(rec['trace_id']))

    def test_critical_path(self):
        spans = [s for s in self.tel.spans if s['trace_id'] == 'run-15']
        path = O.critical_path(spans)
        self.assertEqual(path[-1], 'publish')
        self.assertIn('transform', path)
        self.assertNotIn('fx_rates', path)

    def test_anomalies_found_only_on_incident_day(self):
        found = {(t, n) for t, n, *_ in O.anomalies(self.tel.metrics, 15)}
        self.assertEqual(found, {('validate', 'pass_ratio'), ('transform', 'duration_min')})
        self.assertEqual(O.anomalies([m for m in self.tel.metrics if m['day'] < 15], 14), [])

    def test_logs_explain(self):
        warns = O.logs_for(self.tel, 'run-15/validate', 'WARN')
        self.assertEqual(warns[0]['reason'], 'amount is null')


if __name__ == '__main__':
    unittest.main()
