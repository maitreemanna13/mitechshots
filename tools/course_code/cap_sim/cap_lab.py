from store import NODES, Cluster, wait_for

SCRIPT = [  # (client node, operation, key, value)
    ('A', 'write', 'policy_42', 'active'),
    ('A', 'write', 'policy_42', 'lapsed'),
    ('B', 'write', 'policy_42', 'renewed'),
    ('A', 'read', 'policy_42', None),
    ('C', 'read', 'policy_42', None),
    ('A', 'write', 'policy_42', 'cancelled'),
    ('B', 'read', 'policy_42', None),
]

print('== 1. A partition: {A} cannot reach {B, C} ==')
for mode in ('CP', 'AP'):
    c = Cluster(mode)
    c.write('A', 'policy_42', 'new')
    c.partition({'A'}, {'B', 'C'})
    served = refused = 0
    acked, log = [], []
    for node, op, key, value in SCRIPT[:]:
        if op == 'write':
            r = c.write(node, key, value)
            if r == 'ok':
                acked.append((c.clock, value))
        else:
            r, value = c.read(node, key)
        served += r == 'ok'
        refused += r == 'refused'
        log.append(f'{node} {op} {value or "-"}: {r}')
    side_values = {n: c.data[n]['policy_42'][1] for n in NODES}
    c.heal()
    final = c.data['A']['policy_42'][1]
    lost = sorted({v for v in side_values.values() if v != final and v in [a for _, a in acked]})
    print(f'{mode}: served {served}, refused {refused}; during the partition replicas held {side_values}')
    print('   ', '; '.join(log))
    print(f'    after healing all replicas say {final!r}; the last acknowledged write on the other side, '
          f'now silently gone: {lost or "none"}')

print('\n== 2. No partition: latency against consistency (PACELC "else") ==')
print(f"{'wait for':<26}{'model latency':>14}  can a read miss the latest write?")
for n, label, note in ((1, 'one replica', 'yes, if that replica lags'),
                       (2, 'a majority (2 of 3)', 'no, if writes also wait for a majority'),
                       (3, 'all replicas', 'no, but one slow replica slows everyone')):
    print(f'{label:<26}{wait_for(n):>11} ms  {note}')
print('write majority + read majority = 2 + 2 > 3 replicas, so every read set overlaps every write set')
