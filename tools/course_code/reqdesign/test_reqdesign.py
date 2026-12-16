import unittest
from requirements import REQUIREMENTS, decisions, problems, trace


def req(**kw):
    base = {'id': 'X', 'kind': 'latency', 'text': 'Scores visible', 'target': 30, 'unit': 's', 'owner': 'team'}
    base.update(kw)
    return base


class RequirementTests(unittest.TestCase):
    def test_vague_requirement_flagged(self):
        self.assertTrue(problems(req(text='Make it fast', target=None, unit=None)))

    def test_number_without_unit_flagged(self):
        self.assertIn('target without a unit', problems(req(unit=None)))

    def test_good_requirement_passes(self):
        self.assertEqual(problems(req()), [])

    def test_streaming_rule(self):
        self.assertEqual(decisions([req(target=60)])[0][1], 'streaming path (event log + stream processor)')
        self.assertEqual(decisions([req(target=600)]), [])

    def test_trace(self):
        unmet, orphans = trace(REQUIREMENTS[:2], {'a': ['R1'], 'b': []})
        self.assertEqual((unmet, orphans), (['R2'], ['b']))


if __name__ == '__main__':
    unittest.main()
