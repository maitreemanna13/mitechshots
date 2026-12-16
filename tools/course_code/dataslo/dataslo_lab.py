from history import MINUTES, data_age, simulate
from slo import alerts, attainment, good_minutes

loads = simulate()
ages = data_age(loads)
SLO, THRESHOLD = 0.99, 120

print('== 1. SLIs over 30 days ==')
good = good_minutes(ages, THRESHOLD)
complete = sum(r >= 0.995 * e for _, _, r, e, _ in loads) / len(loads)
quality = sum(p for *_, p in loads) / len(loads)
print(f'freshness: data at most {THRESHOLD} min old in {attainment(good):.2%} of minutes (SLO {SLO:.0%})')
print(f'completeness: {complete:.2%} of loads had at least 99.5% of expected rows')
print(f'quality: {quality:.2%} of loads passed all checks; loads run {len(loads)} of {30 * 24}')

print('\n== 2. Freshness error budget ==')
budget = (1 - SLO) * MINUTES
bad = MINUTES - sum(good)
print(f'budget {budget:.0f} bad minutes; used {bad}; {"left " + str(round(budget - bad)) if bad <= budget else "overspent by " + str(round(bad - budget))}')
for day in (16, 17, 23, 24, 25):
    seg = good[day * 1440:(day + 1) * 1440]
    print(f'day {day + 1}: {1440 - sum(seg)} bad minutes')

print('\n== 3. Multi-window burn-rate alerts ==')


def when(m):
    return f'day {m // 1440 + 1} {m % 1440 // 60:02d}:{m % 60:02d}'


for label, rules in (('windows for a service (1 h + 5 min, 6 h + 30 min)', [('page', 60, 5, 14.4), ('ticket', 360, 30, 6.0)]),
                     ('windows for hourly batches (6 h + 1 h, 3 days + 6 h)', [('page', 360, 60, 14.4), ('ticket', 4320, 360, 1.0)])):
    found = alerts(good, SLO, rules)
    print(f'{label}: {len(found)} alerts')
    for start, end, name in found if len(found) <= 6 else []:
        print(f'  {name:<7} opened {when(start)}, last triggered {when(end)}')
naive = sum(1 for m in range(MINUTES) if ages[m] > THRESHOLD and (m == 0 or ages[m - 1] <= THRESHOLD))
print(f'a naive alert on every breach would have fired {naive} times')
