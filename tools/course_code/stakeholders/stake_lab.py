"""Lab: map stakeholders, plan engagement, and compare a technically chosen release with an aligned one."""
import stakemap as S

print(f'1. Register: {len(S.STAKEHOLDERS)} stakeholders, {len(S.REQUIREMENTS)} requirements, capacity {S.CAPACITY} points')

print('\n2. Power-interest grid and engagement cadence')
g = S.grid()
for q in ('manage closely', 'keep satisfied', 'keep informed', 'monitor'):
    names = [n for n, v in g.items() if v == q]
    print(f"   {q:<15}{', '.join(names)}")
    print(f"   {'':<15}-> {S.CADENCE[q]}")

print('\n3. Two release plans')
plans = {'by technical appeal': S.plan_by(lambda r: -r[5]), 'aligned (musts by power)': S.plan_by(None, musts_first=True)}
for label, (chosen, used) in plans.items():
    support = S.projected_support(chosen)
    ok, weighted, blocked = S.approval(support)
    print(f"   {label}: {' '.join(r[0] for r in chosen)} ({used} pts), business value {sum(r[2] for r in chosen)}")
    print(f"      steering: {'approved' if ok else 'rejected'}, weighted support {weighted:+d}"
          f"{', blocked by ' + ' and '.join(blocked) if blocked else ''}")

print('\n4. Support before and after the aligned plan')
chosen, _ = plans['aligned (musts by power)']
after = S.projected_support(chosen)
for name, (_, p, i, before, _) in S.STAKEHOLDERS.items():
    mark = '' if after[name] >= before else '   <- plan a conversation'
    print(f'   {name:<27}{before:+d} -> {after[name]:+d}{mark}')

print('\n5. One message, framed per concern (manage closely and keep satisfied)')
for name in S.STAKEHOLDERS:
    if g[name] in ('manage closely', 'keep satisfied'):
        print(f'   {name:<27}lead with {S.framing(name)}')
