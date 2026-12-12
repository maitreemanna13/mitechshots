import unittest
from gaps import baseline, gaps
from roadmap import ITEMS, schedule, transitions


class Gaps(unittest.TestCase):
    def test_measured_gaps(self):
        found = {(n, k) for n, k, _ in gaps(baseline())}
        self.assertIn(('risk_class', 'missing'), found)
        self.assertIn(('customer_key', 'quality'), found)
        self.assertIn(('account_key', 'quality'), found)
        self.assertIn(('FAXNO', 'no target'), found)

    def test_a_clean_attribute_has_no_gap(self):
        self.assertNotIn('currency', {n for n, _, _ in gaps(baseline())})

    def test_order_is_respected(self):
        plan = schedule()
        for item, (_, _, before, _) in ITEMS.items():
            for b in before:
                self.assertLessEqual(plan[b][1], plan[item][0])

    def test_one_team_does_one_item_at_a_time(self):
        plan = schedule()
        for team in {t for t, *_ in ITEMS.values()}:
            spans = sorted(plan[i] for i in ITEMS if ITEMS[i][0] == team)
            self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])))

    def test_people_make_the_plan_longer(self):
        self.assertGreater(max(schedule().values(), key=lambda s: s[1])[1], max(schedule(one_at_a_time=False).values(), key=lambda s: s[1])[1])

    def test_a_circle_is_reported(self):
        with self.assertRaises(ValueError):
            schedule({'a': ('t', 1, ['b'], []), 'b': ('t', 1, ['a'], [])})

    def test_a_better_order_finishes_earlier(self):
        better = dict(sorted(ITEMS.items(), key=lambda x: x[0] == 'repair customer keys'))
        self.assertLess(schedule(better)['liquidity report'][1], schedule()['liquidity report'][1])

    def test_transitions_grow(self):
        states = transitions(schedule(), [7, 11, 16])
        self.assertTrue(set(states[0][1]) < set(states[1][1]) < set(states[2][1]))


if __name__ == '__main__':
    unittest.main()
