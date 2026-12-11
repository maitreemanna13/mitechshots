"""Tests for diagnose_lab.py.  Run: python -m unittest test_diagnose_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import diagnose_lab as lab


class RuleTests(unittest.TestCase):
    def test_skew_rule(self):
        f = lab.diagnose({'records': [100] * 19 + [1000], 'spilled': 0})
        self.assertTrue(any(x.startswith('skew') for x in f))
        self.assertEqual(lab.diagnose({'records': [100] * 20, 'spilled': 0}), [])

    def test_tiny_rule(self):
        f = lab.diagnose({'records': [0] * 400 + [5] * 600, 'spilled': 0})
        self.assertEqual(len(f), 1)
        self.assertIn('400 read nothing', f[0])

    def test_spill_rule(self):
        self.assertEqual(lab.diagnose({'records': [10, 10], 'spilled': 2}), ['spill in 2 task(s)'])


class EventLogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(prefix="eventlog_test_")
        cls.stages = lab.experiments(cls.root)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def findings(self, job):
        return {sid: lab.diagnose(s) for sid, s in self.stages.items() if s['job'] == job and s['records']}

    def test_join_stage_is_skewed_and_spills(self):
        reduce = [s for s in self.stages.values() if s['job'] == 'join_customers' and len(s['records']) == 200]
        self.assertEqual(len(reduce), 1)
        s = reduce[0]
        self.assertGreaterEqual(max(s['records']), lab.HOT_ROWS)
        self.assertEqual(s['spilled'], 1)

    def test_daily_totals_has_tiny_tasks(self):
        found = [f for fs in self.findings('daily_totals').values() for f in fs]
        self.assertTrue(any(f.startswith('tiny tasks') for f in found))

    def test_store_summary_is_clean(self):
        self.assertTrue(all(not fs for fs in self.findings('store_summary').values()))

    def test_every_stage_has_a_job(self):
        self.assertEqual({s['job'] for s in self.stages.values()},
                         {'daily_totals', 'join_customers', 'store_summary'})


if __name__ == '__main__':
    unittest.main()
