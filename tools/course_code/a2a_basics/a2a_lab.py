"""Lab: an incident agent delegates a data-quality check to another team's agent over A2A."""
import a2a as A

remote = A.DQAgent()
client = A.Client(remote)

print('1. Discovery: the Agent Card at /.well-known/agent-card.json')
c = client.card
print(f"   {c['name']} v{c['version']} by {c['provider']['organization']}")
print(f"   interface {client.interface['protocolBinding']} {client.interface['url']} (A2A {client.interface['protocolVersion']})")
print(f"   skills {[s['id'] for s in c['skills']]}, streaming {c['capabilities']['streaming']}, "
      f"auth {list(c['securitySchemes'])}")

print('\n2. A complete request')
status, r = client.send([{'text': 'check silver.meter_reads for 2026-11-04'}])
t = r['result']
print(f"   {t['id']} in {t['contextId']}: {t['status']['state']}")
rep = t['artifacts'][0]['parts'][0]['data']
print(f"   artifact {t['artifacts'][0]['name']}: passed {rep['passed']}, issues {rep['issues']}")

print('\n3. Input required: a multi-turn task in one contextId')
status, r = client.send([{'text': 'please check silver.meter_reads, the load looked odd'}])
t = r['result']
print(f"   {t['id']}: {t['status']['state']}: {t['status']['message']['parts'][0]['text']}")
status, r = client.send([{'data': {'date': '2026-11-03'}}], task=t)
t2 = r['result']
print(f"   reply with a data part on the same task: {t2['id']} {t2['status']['state']}, "
      f"issues {t2['artifacts'][0]['parts'][0]['data']['issues']}")

print('\n4. Streaming events (SSE in the real protocol)')
status, r = client.send([{'text': 'check silver.meter_reads for 2026-11-03'}], method='SendStreamingMessage')
for e in r['result']['events']:
    kind = next(iter(e))
    print(f"   {kind}: {e[kind].get('state') or e[kind].get('artifact')}")

print('\n5. Push notifications and cancel')
status, r = client.send([{'text': 'check gold.billing_daily'}], push_url='https://incident-agent.corvane.internal/hooks/a2a')
t = r['result']
status, r = client.call('CancelTask', {'id': t['id']})
print(f"   {t['id']} was {t['status']['state']}, cancel -> {r['result']['status']['state']}")
for url, state in remote.pushed:
    print(f'   webhook POST {url}: {state}')
status, r = client.call('CancelTask', {'id': 'task-1'})
print(f"   cancel a completed task -> {r['result']['error']}")

print('\n6. Refusals before any work')
status, r = A.Client(remote, token=None).send([{'text': 'check silver.meter_reads for 2026-11-04'}])
print(f"   no credentials: HTTP {status}, {r['title']}")
status, r = A.Client(remote, version='0.3').send([{'text': 'check silver.meter_reads for 2026-11-04'}])
print(f"   A2A-Version 0.3: HTTP {status}, {r['type']}")
status, r = client.send([{'text': 'check silver.meter_reads for 2026-10-01'}])
print(f"   unknown date: {r['result']['status']['state']}: {r['result']['status']['message']['parts'][0]['text']}")
print(f'\n   tasks held by the remote agent: {len(remote.tasks)}')
