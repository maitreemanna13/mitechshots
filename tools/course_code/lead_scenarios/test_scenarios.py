import unittest

import scenarios as S


class ScenarioTests(unittest.TestCase):
    def test_rubric_shape(self):
        for sc in S.SCENARIOS:
            for text, scores, effects in sc['options'].values():
                self.assertEqual(len(scores), len(S.RUBRIC))
                self.assertTrue(all(0 <= x <= 2 for x in scores))
                self.assertEqual(set(effects), {'exec', 'business', 'team', 'risk', 'weeks', 'cost'})

    def test_best_option_not_always_same_letter(self):
        self.assertGreater(len({S.pick(sc, 'balanced') for sc in S.SCENARIOS}), 1)

    def test_balanced_has_best_health_and_rubric(self):
        health = {st: S.outcome(S.play(st)[1]) for st in ('pleaser', 'purist', 'balanced')}
        self.assertEqual(max(health, key=health.get), 'balanced')

    def test_pleaser_accumulates_risk(self):
        self.assertGreater(S.play('pleaser')[1]['risk'], 10)

    def test_purist_loses_exec_trust(self):
        self.assertLess(S.play('purist')[1]['exec'], 0)

    def test_play_is_deterministic(self):
        self.assertEqual(S.play('balanced'), S.play('balanced'))


if __name__ == '__main__':
    unittest.main()
