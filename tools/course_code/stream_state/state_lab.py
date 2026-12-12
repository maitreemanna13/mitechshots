"""State, checkpoints and savepoints lab.

    python state_lab.py

Pure Python. Models barrier checkpoints, recovery, rescaling from a savepoint and state TTL.
"""
from checkpoint_model import (SOURCES, expected, restore_rescaled, run, split_state, ttl_run)


def checkpoints():
    print('== 1. A checkpoint with aligned barriers (exactly-once mode) ==')
    full = run(aligned=True)
    cp = full['checkpoint']
    print(f'checkpoint offsets {cp["offsets"]}; state {cp["state"]}')
    print(f'records from after a barrier that entered the snapshot: {full["after_barrier"]}')
    print(f'no failure: final state {full["state"]}  correct: {full["state"] == expected()}')

    print('\n== 2. Crash after 11 records, restore from the checkpoint, replay ==')
    for aligned in (True, False):
        crashed = run(aligned=aligned, crash_after=11)
        restored = run(aligned=aligned, restore=crashed['checkpoint'])
        diff = {k: restored['state'][k] - v for k, v in expected().items() if restored['state'][k] != v}
        mode = 'aligned (exactly-once)  ' if aligned else 'not aligned (at-least-once)'
        print(f'{mode}: post-barrier records in snapshot {crashed["after_barrier"]}; '
              f'checkpoint state {crashed["checkpoint"]["state"]}')
        print(f'  after restore: {restored["state"]}  correct: {not diff}' +
              (f'  over-counted by {diff}' if diff else ''))


def rescale():
    print('\n== 3. Savepoint at parallelism 2, restored at parallelism 3 ==')
    state = {f'acct-{i}': i * 10 for i in range(1, 13)}
    old = split_state(state, 2)
    print('keys per subtask at parallelism 2:', [sum(len(g) for g in p.values()) for p in old])
    new = restore_rescaled(old, 3)
    print('keys per subtask at parallelism 3:', [sum(len(g) for g in p.values()) for p in new])
    merged = {k: v for p in new for g in p.values() for k, v in g.items()}
    print(f'all state restored unchanged: {merged == state}')
    reads = [sorted({i for i, p in enumerate(old) if set(p) & set(n)}) for n in new]
    print(f'old subtasks each new subtask reads from: {reads}')


def ttl():
    print('\n== 4. State TTL over 6 hours: 20 active cards plus one-off cards ==')
    events = []
    for minute in range(360):
        events.append((minute, f'card-{minute % 20}'))       # 20 cards active all the time
        events.append((minute, f'oneoff-{minute}'))          # a new card seen once, every minute
    for ttl_minutes in (None, 60, 10):
        peak, end, lost = ttl_run(events, ttl_minutes)
        label = 'no TTL' if ttl_minutes is None else f'TTL {ttl_minutes} min'
        print(f'  {label:11s} peak entries {peak:4d}, entries at end {end:4d}, active cards that lost state {lost}')
    print('  (each active card returns every 20 minutes, so a 10-minute TTL removes state that is still needed)')


if __name__ == '__main__':
    print(f'inputs: channel A {len(SOURCES["A"])} records, channel B {len(SOURCES["B"])} records\n')
    checkpoints()
    rescale()
    ttl()
