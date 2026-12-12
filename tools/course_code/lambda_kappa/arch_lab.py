from events import LOG, total
from kappa_arch import catch_up_hours, may_switch, run
from lambda_arch import by_offset, by_time, overlap, query

truth = total(LOG)
print('== 1. The right answer ==')
print(truth)

print('\n== 2. Lambda: batch view + speed view ==')
for name, views in [('split by offset, same rules', by_offset(3)), ('split by event time', by_time(60)),
                    ('speed view not trimmed', overlap(3, 2)), ('speed code forgot refunds', by_offset(3, speed_signed=False))]:
    got = query(views)
    print(f"{name:<29}{str(got):<28}{'right' if got == truth else 'WRONG by ' + str({k: got[k] - truth[k] for k in truth if got[k] != truth[k]})}")

print('\n== 3. Tomorrow the batch view has recomputed everything ==')
print('speed code forgot refunds:', query(by_offset(7, speed_signed=False)))

print('\n== 4. Kappa: correct a rule by replaying ==')
print('version 1, live:      ', run(1))
for upto in (3, 7):
    print(f"version 2, offset {upto}:   {run(2, upto)}  switch readers: {may_switch(upto, LOG[-1][0])}")
print('log keeps offset 3 on:', run(2, first_kept=3), ' correct?', run(2, first_kept=3) == truth)

print('\n== 5. How long does a replay take? (arithmetic, not a measurement) ==')
for replay in (50_000, 12_000, 10_000):
    hours = catch_up_hours(2_000_000_000, replay, 10_000)
    print(f"read {replay:>6} per second, 10000 arrive: {'never catches up' if hours is None else f'{hours:.1f} hours'}")
