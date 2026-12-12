from gaps import baseline, gaps
from roadmap import ITEMS, history_available, schedule, transitions

print('== 1. Gaps found in the data, not in a workshop ==')
for name, kind, evidence in gaps(baseline()):
    print(f'{name:<15} {kind:<10} {evidence}')

print('\n== 2. The roadmap, with and without real people ==')
free, real = schedule(one_at_a_time=False), schedule()
print(f"{'item':<24}{'unlimited people':<19}{'one item per team'}")
for item in ITEMS:
    print(f'{item:<24}{"%2d to %2d" % free[item]:<19}{"%2d to %2d" % real[item]}')
print('finished in week', max(e for _, e in free.values()), 'or', max(e for _, e in real.values()))

print('\n== 3. What a delay of three weeks does ==')
end = max(e for _, e in real.values())
for item in ITEMS:
    late = schedule(delay={item: 3})
    print(f"{item:<24} end +{max(e for _, e in late.values()) - end}, liquidity report +{late['liquidity report'][1] - real['liquidity report'][1]}")

print('\n== 4. The same work, account keys first ==')
better = dict(sorted(ITEMS.items(), key=lambda x: x[0] == 'repair customer keys'))
plan = schedule(better)
print('liquidity report in week', plan['liquidity report'][1], 'instead of', real['liquidity report'][1])
print('everything in week', max(e for _, e in plan.values()), 'instead of', end)

print('\n== 5. Transition states of the better plan ==')
for week, done in transitions(plan, [7, 11, 16]):
    print(f"week {week}: {', '.join(done)}")

print('\n== 6. The gap that only time can close ==')
print('a year of history is available in week', history_available(plan, 52))
print('if it starts after the reports, in week', max(e for _, e in plan.values()) + 2 + 52)
