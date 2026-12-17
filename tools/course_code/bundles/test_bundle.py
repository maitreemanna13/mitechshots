import copy
import unittest

import bundle as B


class Bundles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = B.load()

    def test_dev_mode(self):
        r = B.resolve(self.cfg, 'dev')
        job = r['resources']['jobs']['shipments_daily']
        self.assertTrue(job['name'].startswith('[dev maya_okoro] '))
        self.assertEqual(job['schedule']['pause_status'], 'PAUSED')
        self.assertIn('/Users/', r['workspace']['root_path'])

    def test_prod_resolution_and_policy(self):
        r = B.resolve(self.cfg, 'prod')
        job = r['resources']['jobs']['shipments_daily']
        self.assertEqual(job['tasks'][0]['parameters'][1], 'kestrel_prod')
        self.assertEqual(job['job_clusters'][0]['new_cluster']['num_workers'], 6)
        self.assertEqual(B.policy(r), [])
        bad = copy.deepcopy(self.cfg)
        bad['targets']['prod']['variables']['catalog'] = 'kestrel_dev'
        self.assertTrue(B.policy(B.resolve(bad, 'prod')))

    def test_deploy_idempotent(self):
        ws = B.Workspace('h')
        r = B.resolve(self.cfg, 'prod')
        self.assertEqual(ws.deploy(r)[0][0], 'create')
        self.assertEqual(ws.deploy(r)[0][0], 'unchanged')
        self.assertEqual(len(ws.jobs), 1)

    def test_dev_copies_isolated(self):
        ws = B.Workspace('h')
        a, b = B.resolve(self.cfg, 'dev'), B.resolve(self.cfg, 'dev', user='tom.reyes@kestrel.example')
        ws.deploy(a)
        ws.deploy(b)
        ws.destroy(a['workspace']['root_path'])
        self.assertEqual([j['name'] for j in ws.jobs.values()], ['[dev tom_reyes] shipments-daily-dev'])


if __name__ == '__main__':
    unittest.main()
