"""Lab: estimate a migration with ranges and risks, compare five-year TCO, and build an ROI case with sensitivity."""
import tco as T

print('1. Estimate (person-weeks)')
likely = sum(m for _, m, _ in T.PACKAGES.values())
pert = sum(T.pert_mean(*v) for v in T.PACKAGES.values())
runs = T.simulate()
no_risk = T.simulate(with_risks=False)
p50, p80 = T.percentile(runs, 0.5), T.percentile(runs, 0.8)
print(f'   sum of most-likely values    {likely:>6.0f}')
print(f'   sum of PERT means            {pert:>6.0f}')
print(f'   simulation P80, no risks     {T.percentile(no_risk, 0.8):>6.0f}')
print(f'   simulation P50 with risks    {p50:>6.0f}')
print(f'   simulation P80 with risks    {p80:>6.0f}   -> plan and fund at P80: {p80 * T.WEEK_COST:,.0f}k')

b = dict(T.BASE, migration_weeks=p80)
case = T.business_case(b)
print('\n2. Five-year cost (thousands): stay on premises versus migrate')
print(f"   {'year':<10}" + ''.join(f'{y:>8}' for y in range(1, 6)) + f"{'total':>9}")
for label, key in (('stay', 'stay'), ('migrate', 'move'), ('benefit', 'benefit'), ('net gain', 'net')):
    vals = case[key]
    print(f'   {label:<10}' + ''.join(f'{v:>8,.0f}' for v in vals) + f'{sum(vals):>9,.0f}')

hard = T.business_case(dict(b, analyst_hours_saved=0))
print('\n3. Business case (8% discount rate)')
print(f"   one-off investment (migration at P80 + {b['dual_run_months']} months dual running): {case['invest']:,.0f}k")
print(f"   with analyst time benefit: NPV {case['npv']:,.0f}k, payback {case['payback_years']:.1f} years, ROI {case['roi']:.0%}")
print(f"   hard savings only:         NPV {hard['npv']:,.0f}k, payback {hard['payback_years']:.1f} years, ROI {hard['roi']:.0%}")

print('\n4. Sensitivity: each input moved -20% and +20% (change in NPV, thousands)')
for width, key, lo, hi in T.tornado(b):
    print(f'   {key:<22}{lo:>+8,.0f}{hi:>+8,.0f}')

be = T.break_even(b, 'cloud_run_y1', 100, 5000)
print(f"\n5. Break-even: on hard savings alone, year-one cloud run cost can rise from {b['cloud_run_y1']:,}k to "
      f'{be:,.0f}k before NPV reaches zero ({be / b["cloud_run_y1"] - 1:+.0%})')
