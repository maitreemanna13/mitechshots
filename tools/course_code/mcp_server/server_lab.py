"""Lab: run the catalogue MCP server as a subprocess over stdio and exercise schemas, validation, permissions,
pagination, size caps and the audit log."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


class StdioClient:
    def __init__(self, caller):
        env = dict(os.environ, CATALOG_CALLER=caller, PYTHONIOENCODING='utf-8')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'catalog_server.py')], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, env=env, encoding='utf-8')
        self.n = 0

    def request(self, method, params=None):
        self.n += 1
        params = dict(params or {})
        params['_meta'] = {'io.modelcontextprotocol/protocolVersion': '2026-07-28'}
        self.p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params}) + '\n')
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def call(self, name, **args):
        return self.request('tools/call', {'name': name, 'arguments': args})

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


c = StdioClient('analyst-metering')
print('1. Server started as a subprocess; tools and generated input schemas')
print('   ' + c.request('server/discover')['result']['serverInfo']['name'])
for t in c.request('tools/list')['result']['tools']:
    props = ', '.join(f"{k}: {v['type']}" + (f"={v['default']!r}" if 'default' in v else '')
                      for k, v in t['inputSchema']['properties'].items())
    print(f"   {t['name']}({props})  required {t['inputSchema']['required']}")

print('\n2. A good call')
r = c.call('aggregate', table='meter_daily', measure='kwh', group_by='region')['result']
print(f"   kwh by region: {r['structuredContent']['rows']}")

print('\n3. Validation and safe SQL')
for args in ({'table': 'meter_daily', 'measure': 'kwh'},
             {'table': 'meter_daily', 'measure': 'kwh', 'group_by': 3},
             {'table': 'meter_daily', 'measure': 'kwh', 'group_by': 'region', 'where': '1=1'}):
    r = c.call('aggregate', **args)
    print(f"   {sorted(args)} -> protocol error {r['error']['code']}: {r['error']['message']}")
r = c.call('aggregate', table='meter_daily', measure='kwh', group_by='region; DROP TABLE meter_daily')['result']
print(f"   injection in group_by -> isError {r['isError']}: {r['content'][0]['text']}")

print('\n4. Authorization by caller')
r = c.call('sample_rows', table='billing_daily', n=2)['result']
print(f"   analyst-metering on billing_daily: {r['content'][0]['text']}")
b = StdioClient('analyst-billing')
r = b.call('sample_rows', table='billing_daily', n=2)['result']
print(f"   analyst-billing on billing_daily: {r['structuredContent']['rows']}")
b.close()

print('\n5. Pagination and size caps')
a = StdioClient('platform-admin')
r1 = a.call('list_tables', limit=1)['result']['structuredContent']
r2 = a.call('list_tables', limit=1, cursor=r1['nextCursor'])['result']['structuredContent']
print(f"   page 1 {[t['name'] for t in r1['tables']]} nextCursor {r1['nextCursor']}; page 2 "
      f"{[t['name'] for t in r2['tables']]} nextCursor {r2.get('nextCursor')}")
r = a.call('aggregate', table='meter_daily', measure='kwh', group_by='meter_id')['result']['structuredContent']
print(f"   by meter_id: {r['total_rows']} groups, returned {len(r['rows'])}, truncated {r['truncated']}")
r = a.call('sample_rows', table='meter_daily', n=500)['result']['structuredContent']
print(f"   asked for 500 rows, got {len(r['rows'])}, capped {r['capped']}")
a.close()

print('\n6. Audit log of the metering analyst\'s session')
for e in c.request('debug/audit')['result']['audit']:
    print(f"   #{e['seq']} {e['caller']} {e['tool']} {e['args']} -> {e['outcome']}")
c.close()
