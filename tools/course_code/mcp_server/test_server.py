import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def run(caller, *msgs):
    env = dict(os.environ, CATALOG_CALLER=caller)
    lines = ''.join(json.dumps(m) + '\n' for m in msgs)
    out = subprocess.run([sys.executable, os.path.join(HERE, 'catalog_server.py')], input=lines, capture_output=True,
                         text=True, env=env, timeout=30).stdout
    return [json.loads(l) for l in out.splitlines()]


def call(i, name, **args):
    return {'jsonrpc': '2.0', 'id': i, 'method': 'tools/call',
            'params': {'name': name, 'arguments': args, '_meta': {'io.modelcontextprotocol/protocolVersion': '2026-07-28'}}}


class ServerTests(unittest.TestCase):
    def test_permission_and_audit(self):
        r = run('analyst-billing', call(1, 'sample_rows', table='meter_daily'), {'id': 2, 'method': 'debug/audit'})
        self.assertTrue(r[0]['result']['isError'])
        self.assertIn('Permission denied', r[1]['result']['audit'][0]['outcome'])

    def test_injection_rejected(self):
        r = run('platform-admin', call(1, 'aggregate', table='meter_daily', measure='kwh', group_by='1; DROP TABLE x'))
        self.assertTrue(r[0]['result']['isError'])

    def test_validation_errors(self):
        r = run('platform-admin', call(1, 'sample_rows', table='meter_daily', n='5'))
        self.assertEqual(r[0]['error']['code'], -32602)

    def test_version_required(self):
        m = call(1, 'list_tables')
        m['params']['_meta'] = {}
        self.assertEqual(run('platform-admin', m)[0]['error']['code'], -32022)

    def test_pagination_covers_all_tables(self):
        r = run('platform-admin', call(1, 'list_tables', limit=1), call(2, 'list_tables', limit=1, cursor='1'))
        names = [t['name'] for x in r for t in x['result']['structuredContent']['tables']]
        self.assertEqual(names, ['billing_daily', 'meter_daily'])


if __name__ == '__main__':
    unittest.main()
