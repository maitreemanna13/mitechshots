import unittest

from arch import TARGET, apply, broken, check_plan, deployed, drift, parallel_run, trace_gaps
from states_lab import BIG_BANG, SERVE, STAGED


class Levels(unittest.TestCase):
    def test_claim_has_no_entity(self):
        self.assertEqual(trace_gaps(), (['Claim'], []))

    def test_drift_names_the_reader_of_an_undocumented_table(self):
        self.assertIn('deployed, not documented: tmp_claims_export (read by penalties)', drift(deployed()))


class Plans(unittest.TestCase):
    def test_apply_does_not_change_the_input(self):
        state = {'a': []}
        apply(state, {'add': {'b': ['a']}, 'remove': ['a']})
        self.assertEqual(state, {'a': []})

    def test_target_itself_is_consistent(self):
        self.assertEqual(broken(TARGET), [])

    def test_replacing_first_breaks_invoices(self):
        report, _ = check_plan(BIG_BANG, SERVE)
        self.assertEqual(report[0][1], ['old_invoices reads missing old_scans'])

    def test_staged_plan_works_at_every_step_and_arrives(self):
        report, leftovers = check_plan(STAGED, SERVE)
        self.assertEqual([p for _, p in report], [[]] * 4)
        self.assertEqual(leftovers, [])


class ParallelRun(unittest.TestCase):
    def test_needs_enough_days(self):
        self.assertFalse(parallel_run({'d1': (1, 1)}, {'d1': (1, 1)})[1])

    def test_missing_day_is_a_mismatch(self):
        self.assertFalse(parallel_run({'d1': (1, 1)}, {}, days_needed=1)[1])


if __name__ == '__main__':
    unittest.main()
