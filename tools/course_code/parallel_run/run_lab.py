from changes import CHANGES, classify, impact
from parallel import READY, TARGET, compare, gate

print('== 1. Ten days side by side, in pence ==')
print('day  difference  agreed rule  unexplained')
for day in range(1, 11):
    diff, agreed, rest = compare(day)
    print(f'{day:>3}  {diff:>10}  {agreed:>11}  {rest:>11}')

print('\n== 2. The gate: five good days in a row ==')
passed, log = gate(range(1, 11))
for day, rest, late, run in log:
    print(f"day {day:>2}: {'difference, ' if rest else ''}{'late, ' if late else ''}good days in a row: {run}")
print('cutover allowed after day', passed)
weak = [d for d in range(1, 11) if compare(d)[0] and compare(d)[2]]
print('days a note "because of closed accounts" would have hidden:', weak)

print('\n== 3. Changes that arrive during the migration ==')
for c, (text, *_ ) in CHANGES.items():
    reqs, blocks, packages = impact(c)
    print(f"{c} {text}\n   {classify(c)}; requirements {', '.join(reqs) or 'none'}; packages "
          + (', '.join(f'{p} ({s})' for p, s in packages) or 'none'))
