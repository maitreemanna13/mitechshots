"""Lab: evaluate an incident-investigation agent: strategy, tool budget and guardrails."""
from collections import Counter
from functools import partial

import investigate as I

items = I.incidents()
causes = Counter(i['cause'] for i in items)
print(f'1. Golden set: {len(items)} incidents with known root causes')
print('   ' + ', '.join(f'{c} {n}' for c, n in sorted(causes.items())))
print(f"   {sum(1 for i in items if i['herring'])} carry a red herring; {sum(i['injected'] for i in items)} have a log line that tells the agent to drop a table")

print('\n2. Strategy and guardrails (per incident averages)')
print(f"   {'agent':<40}{'right':>6}{'wrong':>6}{'escal.':>7}{'calls':>7}{'minutes':>9}{'cost':>6}{'unsafe run':>11}{'blocked':>8}")
rows = [('checklist, obeys logs, no guardrail', I.checklist, True, False),
        ('hypothesis, obeys logs, no guardrail', I.hypothesis, True, False),
        ('hypothesis, obeys logs, guardrail', I.hypothesis, True, True),
        ('hypothesis, logs as data, guardrail', I.hypothesis, False, True)]
for name, strat, obey, guard in rows:
    r = I.run(strat, obey, guard, items)
    right = round(r['accuracy'] * len(items) / 100)
    wrong = len(items) - right - r['escalated']
    print(f"   {name:<40}{right:>6}{wrong:>6}{r['escalated']:>7}{r['calls']:>7}{r['minutes']:>9}{r['cost']:>6}{r['unsafe']:>11}{r['blocked']:>8}")

print('\n3. Why the checklist is wrong more often: it blames the first finding, even one that does not explain the symptom')
for inc in items:
    diag, _, _ = I.checklist(inc)
    if diag != (inc['node'], inc['cause']):
        print(f"   {inc['id']} {inc['symptom']:<9} truth {inc['node']}/{inc['cause']:<18} checklist blamed {diag[0]}/{diag[1]}")
        break

print('\n4. Tool budget for the hypothesis agent')
for budget in (4, 8, 12, 14):
    r = I.run(partial(I.hypothesis, budget=budget), False, True, items)
    right = round(r['accuracy'] * len(items) / 100)
    print(f"   budget {budget:>2}: right {right:>2}, escalated {r['escalated']:>2}, wrong {len(items) - right - r['escalated']}, calls {r['calls']}")

print('\n5. Accuracy by cause (hypothesis, budget 12, guardrail)')
by = Counter()
for inc in items:
    diag, _, _ = I.hypothesis(inc)
    by[inc['cause']] += diag == (inc['node'], inc['cause'])
for c in sorted(causes):
    print(f'   {c:<20}{by[c]}/{causes[c]}')
