import unittest

from requirements_model import AGREED, DRAFT, capacity, duplicates, evaluate, lint, missing
from scans import percentile, run


class Requirements(unittest.TestCase):
    def test_agreed_requirements_are_testable(self):
        self.assertEqual([lint(r) for r in AGREED], [[]] * len(AGREED))

    def test_lint_finds_vague_words_and_missing_owner(self):
        self.assertEqual(lint(DRAFT[2]), ['vague: robust, scalable', 'no owner', 'no measure'])

    def test_functional_requirement_needs_no_limit(self):
        self.assertEqual(lint(DRAFT[3]), [])


class Designs(unittest.TestCase):
    def test_event_time_loader_loses_late_scans(self):
        self.assertGreater(missing(run('event-time')), 0)

    def test_arrival_time_loader_is_complete_and_unique(self):
        con = run('arrival-time')
        self.assertEqual((missing(con), duplicates(con)), (0, 0))

    def test_the_outage_breaks_the_gap_limit_in_both(self):
        for design in ('event-time', 'arrival-time'):
            met = {rid: ok for rid, _, _, ok in evaluate(run(design), AGREED)}
            self.assertFalse(met['N1b'])


class Numbers(unittest.TestCase):
    def test_nearest_rank(self):
        self.assertEqual(percentile(range(1, 101), 95), 95)
        self.assertEqual(percentile([7], 95), 7)

    def test_capacity(self):
        self.assertEqual(capacity(86400, 0.5, 12, 1000, 10),
                         {'average events/s': 1.0, 'peak events/s': 1.0, 'raw GB per day': 0.09, 'raw TB kept': 0.0})


if __name__ == '__main__':
    unittest.main()
