from deps import STEPS, levels, run
from writes import append, count, replace_partition, table

print('== 1. Order from dependency metadata ==')
for i, lv in enumerate(levels(STEPS)):
    print(f'level {i}: {", ".join(lv)}')

print('\n== 2. A cycle is refused ==')
try:
    levels(dict(STEPS, extract_policies=['report']))
except ValueError as e:
    print('refused:', e)

print('\n== 3. Fail once, then restart from the checkpoint ==')
attempts = {'n': 0}


def action(step):
    if step == 'claims_fact' and attempts['n'] == 0:
        attempts['n'] += 1
        raise RuntimeError('warehouse unavailable')


cp = {}
first = run(STEPS, cp, action, '2026-12-14')
print(f'attempt 1 executed {len(first)}:', ', '.join(first))
print('  failed:', [s for (_, s), v in cp.items() if v == 'failed'], 'blocked:', [s for (_, s), v in cp.items() if v == 'blocked'])
second = run(STEPS, cp, action, '2026-12-14')
print(f'attempt 2 executed {len(second)}:', ', '.join(second))
print(f'total {len(first) + len(second)} executions; rerunning everything would have been {len(first) + len(STEPS)}')
print('all done:', all(cp[('2026-12-14', s)] == 'done' for s in STEPS))

print('\n== 4. Retrying a write that failed half way ==')
print(f"{'write mode':<20}{'after retry':>12}{'after a second full rerun':>28}")
for name, write in (('append', append), ('replace partition', replace_partition)):
    con = table()
    try:
        write(con, '2026-12-14', fail_after=2)
    except RuntimeError:
        pass
    write(con, '2026-12-14')
    after_retry = count(con, '2026-12-14')
    write(con, '2026-12-14')
    print(f'{name:<20}{after_retry:>12}{count(con, "2026-12-14"):>28}')
print('expected rows for the day: 4')
