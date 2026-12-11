"""Consumer groups and delivery semantics lab.

    python group_lab.py

Pure Python, no Kafka needed. See group_model.py for what the model includes and leaves out.
"""
from group_model import Broker, moved, range_assign, round_robin_assign, run_with_crash, sticky_assign

TOPICS = {'orders': 6, 'payments': 6}


def show(assignment):
    for m in sorted(assignment):
        tps = assignment[m]
        print(f'  {m}: {len(tps):2d} partitions  ' + ' '.join(f'{t[0]}-{t[1]}' for t in tps))


def assignment():
    print('== 1. Assigning 2 topics x 6 partitions to a group ==')
    three = ['c1', 'c2', 'c3']
    four = ['c1', 'c2', 'c3', 'c4']
    print('range, 4 consumers (per topic: 6 = 2+2+1+1)')
    show(range_assign(four, TOPICS))
    print('round robin, 4 consumers (across topics)')
    show(round_robin_assign(four, TOPICS))
    print('range, 7 consumers on 6-partition topics: idle members')
    r7 = range_assign([f'c{i}' for i in range(1, 8)], TOPICS)
    print('  idle: ' + ', '.join(m for m in sorted(r7) if not r7[m]))

    print('\n== 2. Rebalance when a 4th consumer joins (partitions that change owner) ==')
    for name, fn in (('range', range_assign), ('round robin', round_robin_assign)):
        print(f'{name:12s} moved {moved(fn(three, TOPICS), fn(four, TOPICS)):2d} of 12')
    before = sticky_assign(three, TOPICS, {})
    after = sticky_assign(four, TOPICS, before)
    print(f'{"sticky":12s} moved {moved(before, after):2d} of 12')
    show(after)
    print('eager protocol: every member stops all 12 partitions during the rebalance')
    print(f'cooperative protocol: only the {moved(before, after)} moving partitions are revoked')


def lag():
    print('\n== 3. Lag = log end offset - committed offset ==')
    end = {0: 1200, 1: 1180, 2: 1310}
    committed = {0: 1200, 1: 900, 2: 1305}
    for p in end:
        print(f'  partition {p}: end {end[p]:5d}  committed {committed[p]:5d}  lag {end[p] - committed[p]}')
    print(f'  group lag {sum(end[p] - committed[p] for p in end)}; partition 1 holds '
          f'{(end[1] - committed[1]) * 100 // sum(end[p] - committed[p] for p in end)}% of it')


def delivery():
    print('\n== 4. A crash while processing offset 6 of 10 records ==')
    records = [f'pay-{i}' for i in range(10)]
    for mode in ('at-most-once', 'at-least-once', 'idempotent'):
        sink = run_with_crash(records, mode, crash_at=6)
        missing = sorted(set(records) - set(sink))
        dupes = len(sink) - len(set(sink))
        print(f'  {mode:14s} output rows {len(sink):2d}  missing {missing or "none"}  duplicates {dupes}')


def producer_retries():
    print('\n== 5. Producer retry after a lost acknowledgement ==')
    for idem in (False, True):
        b = Broker(idempotent=idem)
        b.write(pid=7, seq=0, value='pay-0')
        b.write(pid=7, seq=1, value='pay-1')           # written, but the acknowledgement is lost
        result = b.write(pid=7, seq=1, value='pay-1')  # the producer retries the same batch
        print(f'  enable.idempotence={str(idem).lower():5s} retry: {result:17s} log {b.log}')


if __name__ == '__main__':
    assignment()
    lag()
    delivery()
    producer_retries()
