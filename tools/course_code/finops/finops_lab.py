"""Lab: meet a 30% cost-reduction mandate on a data platform without double counting savings."""
import finops as F

m = F.make_month()
base = F.total(m)
print(f'1. Monthly platform cost: {base:,.0f}')
for k, v in F.costs(m).items():
    print(f'   {k:<18}{v:>10,.0f}  {v / base:>4.0%}')
alloc = F.allocation(m)
compute = sum(alloc.values())
print('   compute by team: ' + ', '.join(f'{t} {v / compute:.0%}' for t, v in alloc.items()))

print('\n2. Each lever on its own (the naive view)')
naive = F.standalone(m)
for name, saving, days, risk in naive:
    print(f'   {name:<38}{saving:>8,.0f}  {days:>3} days  {risk}')
print(f'   naive sum {sum(s for _, s, _, _ in naive):,.0f} = {sum(s for _, s, _, _ in naive) / base:.1%} of cost')

print('\n3. The same levers applied in sequence, in three waves (savings measured on what is left)')
target = base * 0.7
reached = None
order = F.by_name([n for _, names in F.WAVES for n in names])
steps, final = F.sequential(m, order)
i = 0
for wave, names in F.WAVES:
    print(f'   {wave}')
    for _ in names:
        name, saving, now, days, risk = steps[i]
        i += 1
        flag = ''
        if reached is None and now <= target:
            reached, flag = name, '   <- 30% reached'
        print(f'      {name:<38}{saving:>8,.0f}  cumulative {1 - now / base:>5.1%}{flag}')
print(f'   total {1 - F.total(final) / base:.1%} ({(base - F.total(final)) * 12:,.0f} a year) versus a naive {sum(s for _, s, _, _ in naive) / base:.1%}')

print('\n4. Order matters: commit before or after rightsizing')
good, _ = F.sequential(m, F.by_name(['rightsize under-used clusters', 'one-year commitment on prod compute']))
bad, _ = F.sequential(m, F.by_name(['one-year commitment on prod compute', 'rightsize under-used clusters']))
print(f'   rightsize then commit: {good[-1][2]:,.0f} a month')
print(f'   commit then rightsize: {bad[-1][2]:,.0f} a month  (+{(bad[-1][2] - good[-1][2]) * 12:,.0f} a year paid for unused commitment)')

print('\n5. Allocation after the programme')
after = F.allocation(final)
print(f"   untagged compute {alloc['untagged'] / compute:.0%} -> {after['untagged'] / sum(after.values()):.0%}: "
      'tagging is a separate lever; untagged spend cannot be shown back to a team')
