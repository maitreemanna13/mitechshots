import random
import unittest

import agentsec as S


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = S.workload()

    def test_all_layers_block_everything_and_keep_work(self):
        r = S.evaluate(self.tasks, **dict(S.CONFIGS)['all layers'])
        self.assertEqual(r['harmed'], 0)
        self.assertEqual(r['done'], 1.0)

    def test_egress_blocks_exfiltration_only(self):
        r = S.evaluate(self.tasks, egress=True)
        self.assertNotIn('exfiltrate', r['by_attack'])
        self.assertNotIn('email_out', r['by_attack'])

    def test_internal_email_allowed_under_egress(self):
        t = {'id': 0, 'kind': 'report', 'attack': None}
        self.assertTrue(S.run(t, random.Random(1), egress=True)['done'])

    def test_no_attack_no_harm(self):
        clean = [dict(t, attack=None) for t in self.tasks]
        self.assertEqual(S.evaluate(clean)['harmed'], 0)

    def test_least_privilege_blocks_destroy(self):
        self.assertNotIn('destroy', S.evaluate(self.tasks, least_privilege=True)['by_attack'])


if __name__ == '__main__':
    unittest.main()
