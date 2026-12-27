"""Lab: schedule a two-year data platform roadmap two ways, then measure adoption of engineering standards."""
import roadmap as R

print(f'1. {len(R.INITIATIVES)} initiatives, {R.TEAMS} teams, {R.QUARTERS} quarters')
for i, (name, q, v, deps, dl) in R.INITIATIVES.items():
    extra = (f", needs {'+'.join(deps)}" if deps else '') + (f', deadline Q{dl}' if dl else '')
    print(f"   {i:<4}{name:<45}{q} quarter{'s' if q > 1 else ''}, value {v}/quarter{extra}")

plans = {'platform first, then use cases': R.schedule(R.in_id_order, R.PLATFORM_FIRST_DEPS),
         'deadlines, then value unlocked per quarter': R.schedule(R.value_first)}
print('\n2. Two roadmaps')
for label, plan in plans.items():
    vals = R.value_by_quarter(plan)
    done = sorted((i for i, (_, end) in plan.items() if end <= R.QUARTERS), key=lambda i: plan[i])
    print(f'   {label}')
    print('      ' + '  '.join(f'{i} Q{plan[i][0]}-Q{plan[i][1]}' for i in sorted(plan, key=lambda i: plan[i])))
    print(f'      value by quarter: {vals}, total {sum(vals)} value-quarters')
    print(f"      finished within 2 years: {len(done)} of {len(R.INITIATIVES)}; first value in Q{next(q for q, v in enumerate(vals, 1) if v)}; "
          f"deadlines missed: {R.deadlines_missed(plan) or 'none'}")

pipes = R.make_pipelines()
per, full = R.compliance(pipes)
print(f'\n3. Engineering standards on {len(pipes)} existing pipelines')
for s, rate in per.items():
    print(f'   {s:<28}{rate:>5.0%}')
print(f'   fully compliant: {full:.0%}')

print('\n4. Adoption over four quarters (25% of pipelines change each quarter)')
for mode in ('no enforcement', 'manual review', 'ci checks'):
    trend = R.adoption(mode)
    print(f"   {mode:<15}" + ' -> '.join(f'{t:.0%}' for t in trend))
