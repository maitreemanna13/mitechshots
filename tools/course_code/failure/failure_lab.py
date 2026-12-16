import random
from detector import Adaptive, FixedTimeout, heartbeat_gaps, run
from stream import AppendSink, UpsertSink, run_job

print('== 1. Heartbeats every 100 ms for 10,000 beats from a live node (seeded jitter and rare pauses) ==')
live = heartbeat_gaps(10_000, seed=21)
print(f'pauses over 300 ms in this trace: {sum(g > 300 for g in live)}')
for name, d in (('fixed 150 ms', FixedTimeout(150)), ('fixed 500 ms', FixedTimeout(500)), ('fixed 1,000 ms', FixedTimeout(1_000)), ('adaptive', Adaptive())):
    alarms, _ = run(d, live, crashed=False)
    _, detect = run(d, heartbeat_gaps(5_000, seed=22, crash_at=5_000), crashed=True)
    print(f'{name:<15} false suspicions {alarms:>3}; a real crash noticed after {detect:,.0f} ms of silence')


print('\nA node in another region: heartbeats every 250 ms +/- 20, no pauses, same detectors')
rnd = random.Random(23)
remote = [250 + rnd.gauss(0, 20) for _ in range(2_000)]
for name, d in (('fixed 150 ms', FixedTimeout(150)), ('fixed 500 ms', FixedTimeout(500)), ('adaptive', Adaptive())):
    alarms, detect = run(d, remote, crashed=True)
    print(f'{name:<15} false suspicions {alarms:>4}; a crash noticed after {detect:,.0f} ms')
print('no detector here is both fast and free of false suspicions: choose by what each mistake costs')

print('\n== 2. Stream job: 1,000 claim events, checkpoint every 100, crash after 457 ==')
events = [{'event_id': f'E{i:04d}', 'amount': 10} for i in range(1_000)]
for name, sink in (('append sink', AppendSink()), ('upsert sink', UpsertSink())):
    cp, replayed = run_job(events, sink, 100, crash_after=457)
    print(f'{name:<12} restarted from offset {cp}, replayed {replayed}; rows in sink {sink.count():,} '
          f'(duplicates {sink.count() - len(events)})')

print('\n== 3. Checkpoint interval against replay after a crash at event 457 ==')
for every in (10, 40, 100, 250):
    _, replayed = run_job(events, UpsertSink(), every, crash_after=457)
    print(f'checkpoint every {every:>3}: {1_000 // every:>3} checkpoints, {replayed:>3} events replayed')
