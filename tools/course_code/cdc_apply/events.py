"""Change events in the shape Debezium produces (the value of each Kafka record), generated from a scripted history
of one source table. Field names follow Debezium's envelope: before, after, source, op, ts_ms.

op: r = snapshot read, c = create, u = update, d = delete. After a delete Debezium also emits a tombstone (a record
with the same key and a null value) by default, so a compacted topic can drop the key; it is represented as None.
"""

SNAPSHOT = [  # rows present when the connector starts
    {'id': 1, 'name': 'Asha', 'tier': 'silver', 'limit_gbp': 1000},
    {'id': 2, 'name': 'Ben', 'tier': 'gold', 'limit_gbp': 5000},
    {'id': 3, 'name': 'Chen', 'tier': 'silver', 'limit_gbp': 1500},
]
CHANGES = [  # (op, id, new values or None) applied to the source after the snapshot
    ('u', 1, {'tier': 'gold', 'limit_gbp': 4000}),
    ('c', 4, {'name': 'Dara', 'tier': 'bronze', 'limit_gbp': 500}),
    ('u', 2, {'limit_gbp': 7500}),
    ('d', 3, None),
    ('u', 4, {'tier': 'silver', 'limit_gbp': 1200}),
    ('u', 1, {'limit_gbp': 6000}),
    ('c', 5, {'name': 'Eve', 'tier': 'gold', 'limit_gbp': 3000}),
    ('d', 2, None),
]


def generate():
    """Returns (events, final source table). Each event is (key, value) as it would sit in Kafka."""
    table, events, lsn, ts = {}, [], 1000, 1_700_000_000_000
    for row in SNAPSHOT:
        table[row['id']] = dict(row)
        events.append(({'id': row['id']}, envelope(None, dict(row), 'r', lsn, ts, snapshot=True)))
        lsn += 8
    for op, key, values in CHANGES:
        lsn += 8
        ts += 60_000
        before = dict(table[key]) if key in table else None
        if op == 'd':
            del table[key]
            events.append(({'id': key}, envelope(before, None, 'd', lsn, ts)))
            events.append(({'id': key}, None))                         # tombstone
        else:
            after = dict(before or {'id': key}, **values)
            table[key] = after
            events.append(({'id': key}, envelope(before, dict(after), op, lsn, ts)))
    return events, table


def envelope(before, after, op, lsn, ts, snapshot=False):
    return {'before': before, 'after': after, 'op': op, 'ts_ms': ts,
            'source': {'connector': 'postgresql', 'db': 'bank', 'table': 'customers', 'lsn': lsn,
                       'ts_ms': ts, 'snapshot': 'true' if snapshot else 'false'}}


def unwrap(value):
    """Roughly what Debezium's ExtractNewRecordState SMT produces with delete rewriting on: the 'after' row plus
    __op and __deleted fields; deletes keep the 'before' row marked deleted."""
    if value is None:
        return None
    row = dict(value['after'] or value['before'])
    row['__op'] = value['op']
    row['__deleted'] = 'true' if value['op'] == 'd' else 'false'
    return row
