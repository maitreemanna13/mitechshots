import unittest

import ci as C
import ci_lab as L


class CI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = C.load_workflow()

    def test_on_key_and_order(self):
        self.assertIn('pull_request', self.wf['on'])
        o = C.order(self.wf['jobs'])
        self.assertLess(o.index('unit'), o.index('build'))
        self.assertLess(o.index('build'), o.index('deploy-dev'))

    def test_path_filter(self):
        ok, reason = C.triggered(self.wf, {'type': 'pull_request', 'ref': 'refs/heads/x', 'changed': ['docs/a.md']})
        self.assertFalse(ok)
        ok, _ = C.triggered(self.wf, {'type': 'push', 'ref': 'refs/tags/v1.0.0', 'changed': []})
        self.assertTrue(ok)

    def test_bug_blocks_build(self):
        _, _, res, _ = C.run(self.wf, {'type': 'pull_request', 'ref': 'refs/heads/f', 'changed': ['src/transform.py']},
                             changes={'src/transform.py': L.BUG})
        status = {j: s for j, s, _ in res}
        self.assertEqual(status['unit'], 'failure')
        self.assertEqual(status['build'], 'skipped')

    def test_promotion_same_artifact_and_approval(self):
        envs = {}
        C.run(self.wf, {'type': 'push', 'ref': 'refs/heads/main', 'changed': ['src/transform.py']}, environments=envs)
        _, _, res, envs = C.run(self.wf, {'type': 'push', 'ref': 'refs/tags/v2.3.0', 'changed': []}, environments=envs)
        self.assertEqual(dict((j, s) for j, s, _ in res)['deploy-prod'], 'waiting')
        C.run(self.wf, {'type': 'push', 'ref': 'refs/tags/v2.3.0', 'changed': []}, approvals=('production',), environments=envs)
        self.assertEqual(envs['dev'], envs['production'])


if __name__ == '__main__':
    unittest.main()
