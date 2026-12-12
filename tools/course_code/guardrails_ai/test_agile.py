import unittest
from guardrails import CHANGES, route
from training import as_known_join, build, fingerprint, guess_from, latest_join, refused_sources


class Agile(unittest.TestCase):
    def test_small_changes_need_nobody(self):
        self.assertEqual(route(CHANGES['add a column to the credit table']), ('team', []))

    def test_all_broken_rules_are_reported_together(self):
        who, why = route(CHANGES['publish branch opening hours'])
        self.assertEqual((who, why), ('blocked', ['no owner', 'storage is public']))

    def test_shape_changes_go_to_architecture(self):
        self.assertEqual(route(CHANGES['change the shared customer key'])[0], 'architecture')

    def test_unknown_source_is_refused(self):
        self.assertEqual(refused_sources('credit', ['web clicks']), ['web clicks'])

    def test_today_knows_the_future(self):
        con = build()
        self.assertEqual(guess_from(latest_join(con)), (4, 4))
        self.assertEqual(guess_from(as_known_join(con)), (2, 4))

    def test_fingerprint_ignores_order(self):
        rows = as_known_join(build())
        self.assertEqual(fingerprint(rows), fingerprint(rows[::-1]))


if __name__ == '__main__':
    unittest.main()
