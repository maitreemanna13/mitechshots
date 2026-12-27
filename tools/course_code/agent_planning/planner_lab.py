"""Lab: one backfill task, four planning patterns: static plan, plan-and-execute, ReAct and reflection."""
import random
from collections import Counter

import planner as P

js = P.jobs()
kinds = Counter(s for j in js for s in j['dates'].values())
print(f'1. {len(js)} backfill jobs x {len(P.DATES)} dates: ' + ', '.join(f'{k} {kinds[k]}' for k in
      ('ready', 'loaded', 'drift', 'flaky', 'missing')))
print('   goal: every available date loaded exactly once, missing dates reported; loading twice duplicates rows')

print('\n2. One ReAct run, step by step (no slips)')
job = next(j for j in js if {'drift', 'flaky', 'loaded'} <= set(j['dates'].values()))
print('   job ' + job['id'] + ': ' + ', '.join(f'{d[-2:]} {s}' for d, s in job['dates'].items()))
trace = []
r = P.react(job, random.Random(0), slip=0.0, trace=trace)
for line in trace:
    print('   ' + line)
print(f"   model calls {r['calls']}, tool calls {r['wh'].tool_calls}, goal met {P.score(job, r['wh'], r['reported'])['ok']}")

print(f"\n3. All jobs, model slips 10% of the time\n   {'pattern':<22}{'success':>8}{'duplicates':>11}{'unfinished':>11}"
      f"{'model calls':>12}{'tool calls':>11}")
rows = (('static plan', P.static_plan, {}), ('plan-and-execute', P.plan_execute, {}), ('ReAct', P.react, {}),
        ('ReAct + reflection', P.reflect, {}), ('plan + reflection', P.reflect, {'base': 'plan'}))
for name, fn, kw in rows:
    s = P.evaluate(fn, js, **kw)
    print(f"   {name:<22}{s['success']:>8.0%}{s['dup']:>11}{s['unfinished']:>11}{s['calls']:>12.1f}{s['tools']:>11.1f}")
print('   replanning fixes errors it can see; a critic that checks the goal also catches silent omissions')

print('\n4. Slip rate versus success')
print(f"   {'slip':<6}{'plan-and-execute':>17}{'ReAct':>8}{'plan + reflection':>19}")
for slip in (0.0, 0.1, 0.2, 0.3):
    a = P.evaluate(P.plan_execute, js, slip=slip)['success']
    b = P.evaluate(P.react, js, slip=slip)['success']
    c = P.evaluate(P.reflect, js, slip=slip, base='plan')['success']
    print(f'   {slip:<6}{a:>17.0%}{b:>8.0%}{c:>19.0%}')

print('\n5. Step budget for ReAct')
for steps in (8, 12, 16, 24):
    s = P.evaluate(P.react, js, max_steps=steps)
    print(f"   max {steps:>2} model calls: success {s['success']:.0%}, unfinished dates {s['unfinished']}")
