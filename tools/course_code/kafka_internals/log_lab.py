"""Kafka internals lab: partitioning, offsets, segments, retention, compaction, replication and failover.

    python log_lab.py

Pure Python, no Kafka needed. murmur2.py is Kafka's own key hash, ported and checked against Kafka's test values;
kafka_model.py is a small model of one partition (see its docstring for what it leaves out).
"""
from kafka_model import Log, NotEnoughReplicas, OffsetOutOfRange, Partition
from murmur2 import partition_for


def section(title):
    print(f'\n== {title} ==')


def partitioning():
    section('1. Keys to partitions (default partitioner, 6 partitions)')
    events = [('customer-17', 'login'), ('customer-42', 'add-card'), ('customer-17', 'pay 20'),
              ('customer-99', 'login'), ('customer-42', 'pay 75'), ('customer-17', 'logout')]
    logs = {}
    for key, value in events:
        p = partition_for(key, 6)
        logs.setdefault(p, Log()).append(key, value)
    for p in sorted(logs):
        print(f'partition {p}: ' + ', '.join(f'{r.offset}:{r.key}={r.value}' for r in logs[p].records()))
    keys = [f'customer-{i}' for i in range(10_000)]
    sizes = [0] * 6
    for k in keys:
        sizes[partition_for(k, 6)] += 1
    print(f'10,000 keys over 6 partitions: {sizes}')
    moved = sum(partition_for(k, 6) != partition_for(k, 8) for k in keys)
    print(f'keys that change partition when 6 partitions become 8: {moved:,} of 10,000')


def segments_and_retention():
    section('2. Segments, offsets and retention')
    log = Log(segment_records=4)
    for i in range(10):
        log.append(f'k{i % 3}', f'v{i}')
    print(f'log end offset {log.next_offset}; segment base offsets {log.segment_bases()}; '
          f'log start offset {log.log_start_offset}')
    deleted = log.apply_retention(max_segments=2)
    print(f'retention keeps 2 segments: deleted {deleted} records; log start offset now {log.log_start_offset}')
    try:
        log.read(2)
    except OffsetOutOfRange as e:
        print(f'consumer at committed offset 2: OffsetOutOfRange ({e})')
        print(f'  auto.offset.reset=earliest restarts at {log.log_start_offset}; latest at {log.next_offset}')


def compaction():
    section('3. Compaction (cleanup.policy=compact)')
    log = Log(segment_records=4)
    for key, value in [('acct-1', 'open'), ('acct-2', 'open'), ('acct-1', 'gold'), ('acct-3', 'open'),
                       ('acct-2', 'frozen'), ('acct-1', 'platinum'), ('acct-3', None), ('acct-2', 'open'),
                       ('acct-4', 'open'), ('acct-1', 'closed')]:
        log.append(key, value)
    show = lambda: ', '.join(f'{r.offset}:{r.key}={r.value or "<tombstone>"}' for r in log.records())
    print(f'before: {show()}')
    removed = log.compact()
    print(f'after compaction ({removed} removed): {show()}')
    print('  the active segment (offsets 8-9) is not cleaned; offsets keep their gaps')
    removed = log.compact(remove_tombstones=True)
    print(f'after delete.retention.ms ({removed} removed): {show()}')


def replication():
    section('4. Replication, ISR and high watermark (3 replicas, min.insync.replicas=2)')
    p = Partition(['b1', 'b2', 'b3'], min_insync=2)
    state = lambda: (f'leader={p.leader} epoch={p.epoch} ISR={p.isr} HW={p.hw} LEO=' +
                     str({b: r.log.next_offset for b, r in p.replicas.items() if r.alive}))
    p.produce([(f'tx-{i}', 'ok') for i in range(5)], acks='all')
    print(f'5 records acks=all            {state()}')
    p.replicas['b3'].fetching = False                 # b3 stalls (for example a long GC pause or a slow disk)
    p.produce([(f'tx-{i}', 'ok') for i in range(5, 6)], acks='all')
    print(f'b3 stalls; 1 acks=all waits until b3 leaves the ISR  {state()}')
    p.produce([(f'tx-{i}', 'ok') for i in range(6, 8)], acks='all')
    print(f'2 more acks=all               {state()}')
    acked_1 = p.produce([(f'tx-{i}', 'ok') for i in range(8, 10)], acks='1')
    print(f'2 records acks=1 (acked at {acked_1})  {state()}')
    print(f'consumer reads from 0: {len(p.consumer_read(0))} records (only below the HW)')

    section('5. Leader b1 fails before followers fetch')
    new = p.fail('b1')
    print(f'clean election from ISR -> {new}   {state()}')
    print('acks=all records 0-7 survive; acks=1 records 8-9 were acknowledged but are gone')
    try:
        p.produce([('tx-10', 'ok')], acks='all')
    except NotEnoughReplicas as e:
        print(f'acks=all now rejected: NotEnoughReplicas ({e})')
    p.produce([('tx-10', 'ok')], acks='1')
    print(f'acks=1 still accepted        {state()}')
    p.replicas['b3'].fetching = True
    p.replicate()
    print(f'b3 catches up and rejoins    {state()}')
    p.restart('b1')
    print(f'b1 returns, truncates, fetches {state()}')
    print(f'b1 offset 8 now holds {p.replicas["b1"].log.records()[8].key} (its unreplicated tx-8 and tx-9 were truncated)')


def unclean():
    section('6. Unclean leader election')
    for allow in (False, True):
        p = Partition(['b1', 'b2', 'b3'], min_insync=2, unclean_election=allow)
        p.produce([(f'tx-{i}', 'ok') for i in range(5)], acks='all')
        p.replicas['b3'].fetching = False
        p.produce([(f'tx-{i}', 'ok') for i in range(5, 8)], acks='all')
        acked = p.hw
        p.fail('b2')
        try:
            p.fail('b1')
            print(f'unclean.leader.election.enable={str(allow).lower()}: leader {p.leader}, '
                  f'LEO {p.replicas[p.leader].log.next_offset}; acknowledged records lost: '
                  f'{acked - p.replicas[p.leader].log.next_offset}')
        except RuntimeError as e:
            print(f'unclean.leader.election.enable={str(allow).lower()}: {e} (no acknowledged data lost)')


if __name__ == '__main__':
    partitioning()
    segments_and_retention()
    compaction()
    replication()
    unclean()
