"""Lab: grade three capstone submissions, then plan 20 hours of improvement for each."""
import capstone as C

print(f'1. Rubric: {len(C.DELIVERABLES)} deliverables, weights sum to {sum(C.WEIGHTS.values())}; '
      f'pass {C.PASS_SCORE:.0f}, distinction {C.DISTINCTION:.0f}')
print('   gates (must be at least "adequate"): ' + ', '.join(C.GATES))

print('\n2. Three submissions')
print(f"   {'submission':<14}{'score':>7}  {'result':<14}failed gates")
for name, sub in C.SUBMISSIONS.items():
    score, result, gates = C.grade(sub)
    print(f"   {name:<14}{score:>7.1f}  {result:<14}{', '.join(gates) or '-'}")

print('\n3. Where the points went (weighted points lost per deliverable)')
print(f"   {'deliverable':<14}" + ''.join(f'{n:>14}' for n in C.SUBMISSIONS))
for k in C.WEIGHTS:
    print(f'   {k:<14}' + ''.join(f'{C.WEIGHTS[k] * (4 - s.get(k, 0)) / 4:>14.1f}' for s in C.SUBMISSIONS.values()))

print('\n4. Twenty more hours each, gates first, then best points per hour')
for name, sub in C.SUBMISSIONS.items():
    plan, new = C.best_improvement(sub, 20, C.HOURS_PER_LEVEL)
    score, result, _ = C.grade(new)
    print(f"   {name:<14}{' '.join(plan):<52}-> {score:.1f} {result}")

print('\n5. Moderation: two reviewers scored the balanced submission')
r1 = C.SUBMISSIONS['balanced']
r2 = dict(r1, adrs=1, cost=4, presentation=2)
spread = C.reviewer_spread([r1, r2])
flag = [k for k, v in spread.items() if v >= 2]
print(f'   reviewer A {C.grade(r1)[0]:.1f} {C.grade(r1)[1]}; reviewer B {C.grade(r2)[0]:.1f} {C.grade(r2)[1]}')
print('   spread of 2 or more on: ' + ', '.join(flag) + ' -> moderate before releasing the grade')
