import unittest

from scope import JOBS, critical_path, finish_times, needed_for, with_change, work_statement_gaps


class Scope(unittest.TestCase):
    def test_scope_is_transitive_and_leaves_out_the_rest(self):
        s = needed_for('liquidity_report')
        self.assertIn('extract_pl', s)
        self.assertNotIn('load_customers', s)

    def test_path_adds_up_to_the_finish_time(self):
        self.assertEqual(sum(JOBS[j][0] for j in critical_path('liquidity_report')), finish_times()['liquidity_report'])

    def test_work_outside_the_critical_path_changes_nothing(self):
        self.assertEqual(finish_times(with_change(extract_uk=5))['liquidity_report'], finish_times()['liquidity_report'])

    def test_path_moves_when_the_longest_job_shrinks(self):
        self.assertIn('extract_uk', critical_path('liquidity_report', with_change(extract_pl=10)))

    def test_contradiction_in_scope(self):
        s = dict.fromkeys(['sponsor', 'problem', 'measure', 'baseline', 'target', 'decision date'], 'x')
        self.assertEqual(work_statement_gaps({**s, 'in scope': ['a'], 'out of scope': ['a']}), ['both in and out of scope: a'])


if __name__ == '__main__':
    unittest.main()
