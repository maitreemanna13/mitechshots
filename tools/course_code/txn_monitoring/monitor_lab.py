"""Case study: real-time transaction monitoring with duplicates, out-of-order and late events, CDC, crashes and
reconciliation.

    python monitor_lab.py
"""
from monitor import ARRIVALS, checksum, clock, open_ids, reconcile, reference, run


def main():
    print(f'== Input: {len(ARRIVALS)} arrivals ({sum(t == "txns" for t, _ in ARRIVALS)} transactions incl. one '
          f'duplicate, {sum(t == "controls" for t, _ in ARRIVALS)} control changes and heartbeats) ==')

    print('\n== 1. Streaming run: alerts in the order they are emitted ==')
    alerts, late, log = {}, {}, []
    m, pending = run(ARRIVALS, alerts, late, log=log)
    for n, a in log:
        print(f'  arrival {str(n):>3s}: {a["alert_id"]:14s} card {a["card"]}  event time {a["at"]}')
    print(f'records still buffered before the end-of-input flush: {pending}')
    print(f'late table: {sorted(late)} (T13 at {clock(480)} arrived when the watermark was {clock(500)})')

    print('\n== 2. Without the event-time buffer (rules applied in arrival order) ==')
    naive = {}
    run(ARRIVALS, naive, {}, buffer=False)
    ref = reference(ARRIVALS)
    print(f'  alerts not in the reference: {sorted(set(naive) - set(ref))}')
    print(f'  reference alerts missed:     {sorted(set(ref) - set(naive))}')
    print('  T09 was checked before the limit change at 10:06:40 arrived; T06 was checked before T05 arrived;')
    print('  T10 was compared with T04 (GB) because T13 (DE) had not arrived; T13 was then compared with T11 (DE)')

    print('\n== 3. Streaming against the batch reference ==')
    print(f'  reference: {sorted(ref)}')
    print(f'  streaming: {open_ids(alerts)}')
    added, withdrawn = reconcile(alerts, late, ARRIVALS)
    print(f'  correction job added {added}, withdrew {withdrawn}')
    print(f'  open alerts now equal the reference: {open_ids(alerts) == sorted(ref)}')

    print('\n== 4. A crash after every arrival in turn (checkpoint every 5 arrivals) ==')
    base = {}
    run(ARRIVALS, base, {})
    results, extra_writes = set(), 0
    for crash in range(1, len(ARRIVALS) + 1):
        store, log2 = {}, []
        run(ARRIVALS, store, {}, checkpoint_every=5, crash_after=crash, log=log2)
        results.add(checksum(store))
        extra_writes += len(log2) - len(base)
    print(f'  crash points: {len(ARRIVALS)}   distinct final alert stores: {len(results)}   '
          f'same as without a crash: {results == {checksum(base)}}')
    print(f'  alert writes repeated by replays, all absorbed by the upsert: {extra_writes}')
    print(f'  an append-only alert log would have held {extra_writes} duplicate alerts across those runs')


if __name__ == '__main__':
    main()
