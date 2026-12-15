import sqlite3
from connectors import ApiReader, FakeApi, FakeTopic, FileReader, TableReader, TopicReader
from onboard import onboard

db = sqlite3.connect(':memory:')
db.execute('CREATE TABLE policy (policy_id TEXT, holder TEXT, premium INTEGER)')
db.executemany('INSERT INTO policy VALUES (?, ?, ?)', [('P1', 'Ann', 120), ('P2', 'Ben', 95), ('P3', None, 210)])
api = FakeApi([{'claim_id': f'C{i}', 'amount': 100 * i} for i in range(1, 11)])
topic = FakeTopic()
for i in range(5):
    topic.send(i % 2, {'payment_id': f'Y{i}', 'pence': 1000 + i})
broker_file = 'broker_id,name,commission\nB1,North,12\nB2,South,15\nB3,East,n/a\nB4,West,10\nB5,Coast,11\n'

SOURCES = [
    ({'name': 'brokers', 'kind': 'file'}, lambda: FileReader(broker_file)),
    ({'name': 'policies', 'kind': 'database'}, lambda: TableReader(db, 'policy')),
    ({'name': 'claims', 'kind': 'api'}, lambda: ApiReader(api)),
    ({'name': 'payments', 'kind': 'topic'}, lambda: TopicReader(topic)),
]

print('== 1. Four sources, four metadata rows, one onboarding function ==')
state = {}
for meta, make in SOURCES:
    rows, state[meta['name']], prof = onboard(meta, make)
    keys = [p['column'] for p in prof if p['candidate_key']]
    print(f"{meta['name']:<9} {meta['kind']:<9} rows {len(rows):>2}, unique in the sample: {keys}")

print('\n== 2. Proposed column metadata, for a person to confirm ==')
for meta, make in SOURCES[:2]:
    for p in onboard(meta, make)[2]:
        print(f"{meta['name']:<9} {p['column']:<11} {p['type']:<8} nulls {p['nulls']}{'  <- ' + p['note'] if p['note'] else ''}")

print('\n== 3. The API: pages and a rate limit ==')
print(f"calls {api.calls}, retries {state['claims']['retries']}, rows 10")

print('\n== 4. The topic: second run reads only what is new ==')
for i in range(5, 8):
    topic.send(i % 2, {'payment_id': f'Y{i}', 'pence': 1000 + i})
rows, state['payments'], _ = onboard({'name': 'payments', 'kind': 'topic'}, lambda: TopicReader(topic), state['payments'])
print(f"new rows {len(rows)}: {[r['payment_id'] for r in rows]}; offsets now {state['payments']['offsets']}")

print('\n== 5. A kind without a reader ==')
try:
    onboard({'name': 'legacy', 'kind': 'sftp_xml'}, lambda: None)
except ValueError as e:
    print('refused:', e)
