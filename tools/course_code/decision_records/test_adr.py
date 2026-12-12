import unittest

from adr import RECORDS, due, lint, parse
from matrix import choose, simulate


class Log(unittest.TestCase):
    def test_parse(self):
        r = parse(RECORDS['ADR-004'])
        self.assertEqual((r['status'], r['supersedes']), ('accepted', 'ADR-001'))

    def test_only_the_incomplete_record_is_reported(self):
        self.assertEqual(lint(RECORDS), ['ADR-003: missing Options, Revisit when'])

    def test_changed_assumption_makes_a_decision_due(self):
        self.assertEqual([d[0] for d in due(RECORDS, {'nightly_change_share': 0.42})], ['ADR-004'])

    def test_one_sided_replacement_is_reported(self):
        broken = {**RECORDS, 'ADR-001': RECORDS['ADR-001'].replace('Status: superseded', 'Status: accepted')}
        self.assertIn('ADR-004: ADR-001 should be marked superseded', lint(broken))

    def test_superseded_decisions_are_not_due(self):
        self.assertEqual(due(RECORDS, {'customer_rows': 900000}), [])

    def test_limit_is_exclusive(self):
        self.assertEqual(due(RECORDS, {'raw_tb': 2}), [])


class Evidence(unittest.TestCase):
    def test_only_plain_merge_ends_wrong(self):
        self.assertEqual([simulate(s)[1] for s in ('full reload', 'merge', 'merge + weekly compare')], [0, 1, 0])

    def test_limit_beats_score(self):
        options = {'a': {'risk': 1, 's': 5}, 'b': {'risk': 0, 's': 2}}
        self.assertEqual(choose(options, {'risk': 0}, {'s': 1}), ({'a': ['risk']}, {'b': 2.0}))


if __name__ == '__main__':
    unittest.main()
