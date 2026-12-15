"""One generic loader. What differs between sources lives in metadata rows, not in code."""
from sources import rows

METADATA = [
    {'source': 'policies', 'target': 'policies', 'key': 'policy_id'},
    {'source': 'claims',   'target': 'claims',   'key': 'claim_id'},
    {'source': 'brokers',  'target': 'brokers',  'key': 'broker_id'},
    {'source': 'payments', 'target': 'payments', 'key': 'payment_id'},
    {'source': 'agents',   'target': 'agents',   'key': 'agent_id'},
    {'source': 'regions',  'target': 'regions',  'key': 'region_id'},
]


def load(con, m, read=rows):
    head, data = read(m['source'])
    cols = head + ['loaded_by']
    con.execute(f"CREATE TABLE IF NOT EXISTS {m['target']} ({', '.join(cols)})")
    con.executemany(f"INSERT INTO {m['target']} VALUES ({', '.join('?' * len(cols))})",
                    [[v.strip() for v in r] + ['framework'] for r in data])
    con.execute('INSERT INTO audit VALUES (?, ?)', (m['target'], len(data)))


def run(con, metadata=METADATA):
    for m in metadata:
        load(con, m)
