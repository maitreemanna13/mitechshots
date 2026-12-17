import unittest

import golden as G

REQ = {'name': 'carrier-invoices', 'team': 'billing-data', 'owner': 'priya.nair@kestrel.example', 'tier': 'gold',
       'pii': True, 'privacy_review': 'PR-118', 'on_call': 'billing-oncall', 'workers': 4}


class GoldenPathTest(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(G.check_request(REQ), [])
        self.assertEqual(G.check_request(dict(REQ, privacy_review=None)), ['PII needs a privacy review id'])
        self.assertEqual(len(G.check_request({'name': 'X'})), 4)

    def test_scaffold_and_maturity(self):
        files = G.scaffold(REQ)
        self.assertEqual(len(files), 9)
        self.assertIn('cost_centre: CC-220', files['resources/carrier_invoices_job.yml'])
        self.assertEqual(G.maturity(G.scaffold_checks(files, REQ)), ('gold', []))
        silver = G.maturity(G.scaffold_checks(G.scaffold(dict(REQ, tier='silver')), dict(REQ, tier='silver')))
        self.assertEqual(silver, ('silver', ['slo']))

    def test_provision_idempotent(self):
        state = {}
        self.assertEqual(len(G.provision(state, REQ)), 7)
        self.assertEqual(G.provision(state, REQ), [])
        state[('schema', 'kestrel_prod.carrier_invoices')] = {'owner': 'someone'}
        self.assertEqual(G.provision(state, REQ), [('update', 'schema', 'kestrel_prod.carrier_invoices')])

    def test_scorecards(self):
        levels = {n: G.maturity(p)[0] for n, p in G.EXISTING.items()}
        self.assertEqual(levels, {'shipments-daily': 'gold', 'carrier-rates': 'silver', 'fuel-surcharge': 'bronze',
                                  'depot-capacity': 'at risk', 'customs-docs': 'at risk'})

    def test_dora(self):
        before = G.dora(G.deploy_log(**G.BEFORE), 91)
        after = G.dora(G.deploy_log(**G.AFTER), 91)
        self.assertGreater(after['deploys per week'], before['deploys per week'])
        self.assertLess(after['median change lead time (h)'], before['median change lead time (h)'])
        self.assertLess(after['change fail rate'], before['change fail rate'])


if __name__ == '__main__':
    unittest.main()
