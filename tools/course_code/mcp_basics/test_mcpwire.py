import json
import unittest

import mcpwire as W


class WireTests(unittest.TestCase):
    def setUp(self):
        self.server = W.CatalogServer()
        self.client = W.Client(self.server)

    def test_every_result_has_result_type_and_server_info(self):
        r = self.client.request('tools/list')['result']
        self.assertEqual(r['resultType'], 'complete')
        self.assertIn(W.META + 'serverInfo', r['_meta'])

    def test_missing_version_is_rejected(self):
        raw = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list', 'params': {}})
        self.assertEqual(json.loads(self.server.handle(raw))['error']['code'], -32022)

    def test_execution_error_is_a_result(self):
        r = self.client.request('tools/call', {'name': 'row_count', 'arguments': {'table': 'x'}})
        self.assertNotIn('error', r)
        self.assertTrue(r['result']['isError'])

    def test_unknown_method(self):
        self.assertEqual(self.client.request('tasks/list')['error']['code'], -32601)

    def test_host_asks_before_destructive_tool(self):
        host = W.Host(W.Client(self.server), True, approve=lambda n, a: True)
        host.call('drop_partition', {'table': 'silver.meters', 'date': '2026-11-01'})
        self.assertEqual(host.asked, 1)
        self.assertEqual(self.server.dropped, [('silver.meters', '2026-11-01')])

    def test_structured_content_matches_text(self):
        r = self.client.request('tools/call', {'name': 'search_datasets', 'arguments': {'term': 'billing'}})['result']
        self.assertEqual(r['structuredContent']['tables'], ['gold.billing_daily'])
        self.assertEqual(r['content'][0]['text'], 'gold.billing_daily')


if __name__ == '__main__':
    unittest.main()
