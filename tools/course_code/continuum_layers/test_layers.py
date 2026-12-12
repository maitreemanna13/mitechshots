import unittest
from layers import LAYERS, check, resolve
from repository import build, search, stale, uncovered


class Layers(unittest.TestCase):
    def test_the_most_specific_stricter_rule_wins(self):
        rules, refused = resolve(LAYERS)
        self.assertEqual(rules['retention_years'], (10, 'organisation'))
        self.assertEqual(rules['max_retries'], (5, 'foundation'))
        self.assertEqual(refused, [])

    def test_loosening_is_refused_and_the_old_rule_stays(self):
        rules, refused = resolve(LAYERS + [('project', {'retention_years': 5})])
        self.assertEqual(rules['retention_years'][0], 10)
        self.assertEqual(refused, [('project', 'retention_years', 5, 10, 'organisation')])

    def test_a_silent_pipeline_does_not_pass(self):
        rules, _ = resolve(LAYERS)
        self.assertEqual(len(check({}, rules)), len(rules))

    def test_retired_and_draft_assets_are_not_offered(self):
        names = [r[0] for r in search(build(), ['oracle', 'streaming'])]
        self.assertEqual(names, ['Northmoor change capture for Oracle'])

    def test_gaps_and_stale_assets(self):
        con = build()
        self.assertEqual(uncovered(con, ['masking', 'history']), ['masking'])
        self.assertEqual(stale(con, 2026), [('table format standard', 2022)])


if __name__ == '__main__':
    unittest.main()
