from cluster import CORES, STREAM_SLO_S, simulate

POLICIES = [('fifo', 'shared, first come first served'), ('priority', 'streaming tasks queue first'),
            ('preempt', 'streaming kills batch tasks'), ('cap', 'batch capped at 10 of 16 cores'),
            ('pools', 'separate pools: 8 streaming, 8 batch')]
COLS = ['stream p50 s', 'stream max s', 'micro-batches over SLO', 'backfill finished at s', 'wasted core-s',
        'idle core-s while work waited']
HEAD = ['p50', 'max', 'over SLO', 'backfill', 'wasted', 'idle']


def table(task_scale):
    print(f'{"policy":<10}' + ''.join(f'{h:>10}' for h in HEAD))
    for name, _ in POLICIES:
        r = simulate(name, task_scale=task_scale)
        print(f'{name:<10}' + ''.join(f'{r[c]:>10}' for c in COLS))


print(f'{CORES} cores; streaming objective: each micro-batch done within {STREAM_SLO_S} s')
for name, note in POLICIES:
    print(f'  {name:<9} {note}')

print('\n== 1. Backfill with short tasks (6 to 14 s) ==')
table(1)
print('\n== 2. About the same backfill work in long tasks (60 to 140 s) ==')
table(10)

print('\n== 3. Tuning the cap (long tasks): streaming safety against backfill time ==')
for cap in (14, 12, 10, 8):
    r = simulate('cap', batch_cap=cap, task_scale=10)
    print(f'batch cap {cap:>2}: over SLO {r["micro-batches over SLO"]:>2}, max {r["stream max s"]:>3} s, '
          f'backfill done at {r["backfill finished at s"]} s')
