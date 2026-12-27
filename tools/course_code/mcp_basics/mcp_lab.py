"""Lab: the MCP wire format end to end: discovery, tools, errors, resources, prompts and host-side consent."""
import json

import mcpwire as W

server = W.CatalogServer()
client = W.Client(server)

print('1. Discovery (no handshake: every request carries the protocol version in _meta)')
r = client.request('server/discover')['result']
print(f"   server {r['serverInfo']['name']} {r['serverInfo']['version']}, versions {r['supportedVersions']}, "
      f"capabilities {sorted(r['capabilities'])}")

print('\n2. Tools')
for t in client.request('tools/list')['result']['tools']:
    print(f"   {t['name']:<16} read-only hint {t['annotations'].get('readOnlyHint')}, "
          f"required args {t['inputSchema']['required']}")
r = client.request('tools/call', {'name': 'search_datasets', 'arguments': {'term': 'meter'}})['result']
print(f"   search_datasets('meter') -> text '{r['content'][0]['text']}', structured {r['structuredContent']}, "
      f"resultType {r['resultType']}")

print('\n3. Two kinds of error')
r = client.request('tools/call', {'name': 'row_count', 'arguments': {'table': 'silver.meter_read'}})
print(f"   tool execution error (a result): isError {r['result']['isError']}: {r['result']['content'][0]['text']}")
r = client.request('tools/call', {'name': 'delete_everything', 'arguments': {}})
print(f"   protocol error (JSON-RPC): code {r['error']['code']}: {r['error']['message']}")
old = W.Client(server, version='2025-11-25').request('tools/list')
print(f"   version mismatch: code {old['error']['code']}, supported {old['error']['data']['supported']}")

print('\n4. Resources and templates')
for res in client.request('resources/list')['result']['resources']:
    print(f"   {res['uri']}")
print('   template: ' + client.request('resources/templates/list')['result']['resourceTemplates'][0]['uriTemplate'])
body = json.loads(client.request('resources/read', {'uri': 'catalog://tables/silver.meters'})['result']['contents'][0]['text'])
print(f"   read silver.meters: owner {body['owner']}, columns {list(body['columns'])}")
r = client.request('resources/read', {'uri': 'catalog://tables/silver.nothing'})
print(f"   missing resource: code {r['error']['code']}")

print('\n5. Prompts')
r = client.request('prompts/get', {'name': 'investigate_failure',
                                   'arguments': {'table': 'silver.meter_reads', 'error': 'cannot cast kwh'}})['result']
print(f"   {r['messages'][0]['role']}: {r['messages'][0]['content']['text']}")

print('\n6. Consent in the host')
answers = []
host = W.Host(W.Client(server), trusted_server=True, approve=lambda n, a: answers.append(n) or False)
host.call('row_count', {'table': 'silver.meters'})
r = host.call('drop_partition', {'table': 'silver.meters', 'date': '2026-11-01'})
print(f"   trusted server: asked the user {host.asked}x (for {answers}); declined {r.get('declined')}; "
      f"partitions dropped {len(server.dropped)}")
host2 = W.Host(W.Client(server), trusted_server=False, approve=lambda n, a: True)
host2.call('row_count', {'table': 'silver.meters'})
host2.call('search_datasets', {'term': 'billing'})
print(f'   untrusted server: annotations ignored, asked the user {host2.asked}x for 2 read-only calls')

sent = sum(a for a, _ in client.log)
got = sum(b for _, b in client.log)
print(f'\n7. {len(client.log)} requests on the main client: {sent:,} bytes sent, {got:,} bytes received')
