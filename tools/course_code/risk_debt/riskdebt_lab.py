"""Lab: score a risk register and fund mitigations, assess maturity on evidence, and pay down technical debt."""
import riskdebt as R

reg = R.register()
print(f'1. Risk register ({len(R.RISKS)} risks, score = likelihood x impact)')
for rid, s in sorted(reg.items(), key=lambda kv: -kv[1]):
    desc, l, i, owner = R.RISKS[rid]
    print(f'   {rid} {s:>2} {R.band(s):<7}{desc} ({owner})')

print('\n2. Mitigation budget: greedy by score reduction per thousand')
print(f"   {'budget':>8}{'spent':>7}{'total score':>13}{'high risks':>12}  funded")
print(f"   {0:>8}{0:>7}{sum(reg.values()):>13}{sum(R.band(v) == 'high' for v in reg.values()):>12}  -")
for budget in (50, 100, 150, 225):
    chosen, spent, residual = R.plan_mitigations(budget)
    print(f"   {budget:>8}{spent:>7}{sum(residual.values()):>13}{sum(R.band(v) == 'high' for v in residual.values()):>12}  "
          + ' '.join(c[0] for c in chosen))

print('\n3. Maturity: self-assessed versus evidence-based (levels 1-5), gap x importance')
for prio, cap, self_s, ev, target in R.maturity_gaps():
    flag = '  <- self-assessment higher than evidence' if self_s > ev else ''
    print(f'   {cap:<28}self {self_s}  evidence {ev}  target {target}  priority {prio}{flag}')
print(f'   level 3 means: {R.EVIDENCE[3]}')

print('\n4. Technical debt: 60 hours a month for 12 months, hours lost to interest')
results = {name: R.simulate_debt(order) for name, order in R.orders().items()}
for name, (lost, fixed) in results.items():
    print(f'   {name:<26}{lost:>6,.0f} hours lost   {len(fixed)} of {len(R.DEBT)} items fixed')
best = R.orders()['interest per hour first']
print('   interest per hour order: ' + ', '.join(f'{k} ({R.DEBT[k][0]}/{R.DEBT[k][1]})' for k in best[:3]) + ', ...')
