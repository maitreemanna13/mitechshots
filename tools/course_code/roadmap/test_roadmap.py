import unittest

import roadmap as R


class RoadmapTests(unittest.TestCase):
    def check_plan(self, plan, extra=None):
        extra = extra or {}
        lanes = {}
        for i, (start, end) in plan.items():
            self.assertEqual(end - start + 1, R.INITIATIVES[i][1])
            for d in tuple(R.INITIATIVES[i][3]) + tuple(extra.get(i, ())):
                self.assertLess(plan[d][1], start, f'{i} starts before {d} ends')
            for q in range(start, end + 1):
                lanes[q] = lanes.get(q, 0) + 1
        self.assertLessEqual(max(lanes.values()), R.TEAMS)

    def test_plans_respect_dependencies_and_capacity(self):
        self.check_plan(R.schedule(R.value_first))
        self.check_plan(R.schedule(R.in_id_order, R.PLATFORM_FIRST_DEPS), R.PLATFORM_FIRST_DEPS)

    def test_value_first_beats_platform_first(self):
        a = sum(R.value_by_quarter(R.schedule(R.in_id_order, R.PLATFORM_FIRST_DEPS)))
        b = sum(R.value_by_quarter(R.schedule(R.value_first)))
        self.assertGreater(b, 2 * a)

    def test_deadline_met(self):
        self.assertEqual(R.deadlines_missed(R.schedule(R.value_first)), [])

    def test_unlocked_value(self):
        self.assertEqual(R.unlocked_value('I1'), 3 + 4 + 3)

    def test_naming_standard(self):
        check = R.STANDARDS['naming: domain_layer_name']
        self.assertTrue(check({'name': 'risk_gold_positions_2'}))
        self.assertFalse(check({'name': 'Job7_load'}))

    def test_fix_makes_pipeline_compliant(self):
        p = R.make_pipelines()[0]
        R.fix(p)
        self.assertTrue(all(c(p) for c in R.STANDARDS.values()))

    def test_ci_beats_manual(self):
        self.assertGreater(R.adoption('ci checks')[-1], R.adoption('manual review')[-1])
        self.assertEqual(R.adoption('no enforcement')[-1], R.adoption('no enforcement')[0])


if __name__ == '__main__':
    unittest.main()
