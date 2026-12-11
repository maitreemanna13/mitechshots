"""CDC lab: Debezium-style change events applied to a target table, with re-sent and replayed events.

    python cdc_lab.py

Pure Python with SQLite (built in). No database server, Kafka or Debezium needed.
"""
import json
from collections import Counter

from apply import apply_guarded, apply_history, apply_naive, connect, current
from events import generate, unwrap


def main():
    events, source = generate()
    print('== 1. The change stream ==')
    ops = Counter('tombstone' if v is None else v['op'] for _, v in events)
    print(f'{len(events)} records: ' + ', '.join(f'{k}={ops[k]}' for k in ('r', 'c', 'u', 'd', 'tombstone')))
    k, v = events[3]
    print('first update, key ' + json.dumps(k) + ':')
    print('  before ' + json.dumps(v['before']))
    print('  after  ' + json.dumps(v['after']))
    print(f'  op {v["op"]}  source.lsn {v["source"]["lsn"]}')
    print('unwrapped delete: ' + json.dumps(unwrap(next(v for _, v in events if v and v['op'] == 'd'))))

    print('\n== 2. Apply once, in order ==')
    for name, fn, g in (('naive', apply_naive, False), ('guarded', apply_guarded, True)):
        db = connect()
        fn(db, events)
        print(f'{name:8s} matches source: {current(db, g) == source}  rows {sorted(current(db, g))}')

    # the connector restarts and re-sends the last 4 records (at-least-once), then an operator re-runs a repair
    # job that replays records 3 to 8 (older changes) after everything else has been applied
    stream = events + events[-4:] + events[3:9]
    print(f'\n== 3. Re-sent tail (4 records) and a replayed older range (6 records): {len(stream)} records ==')
    db = connect()
    apply_naive(db, stream)
    got = current(db)
    print(f'naive    matches source: {got == source}')
    for key in sorted(set(got) | set(source)):
        if got.get(key) != source.get(key):
            print(f'  id {key}: target {got.get(key)}  source {source.get(key)}')
    db = connect()
    applied, skipped = apply_guarded(db, stream)
    print(f'guarded  matches source: {current(db, True) == source}  applied {applied}, ignored as old {skipped}')

    print('\n== 4. History (SCD type 2) from the same stream, applied twice ==')
    db = connect()
    apply_history(db, stream)
    apply_history(db, stream)
    for r in db.execute('SELECT id, tier, limit_gbp, valid_from, valid_to FROM customers_history '
                        'WHERE id IN (1, 3) ORDER BY id, valid_from'):
        to = 'open' if r[4] is None else f'+{(r[4] - 1_700_000_000_000) // 60_000} min'
        print(f'  id {r[0]}  {r[1]:6s} {r[2]:5d}  from +{(r[3] - 1_700_000_000_000) // 60_000} min  to {to}')
    n = db.execute('SELECT COUNT(*) FROM customers_history').fetchone()[0]
    print(f'history rows {n}; open versions {db.execute("SELECT COUNT(*) FROM customers_history WHERE valid_to IS NULL").fetchone()[0]}'
          f' (= {len(source)} live source rows)')


if __name__ == '__main__':
    main()
