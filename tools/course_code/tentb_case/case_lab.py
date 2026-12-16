from platform_data import DRAFT, FINAL, REVISED
from review import cost, review, summary


def show(title, design):
    s = summary(design)
    print(f'== {title}: {s["PASS"]} pass, {s["FAIL"]} fail, {s["MISSING"]} missing; cost {cost(design):,} units/month ==')
    for rid, text, status, value, target, where in review(design):
        if status != 'PASS' or title.startswith('3'):
            shown = '-' if value is None else f'{value:g}'
            print(f'  {rid:<4}{status:<8}{text:<54} {shown:>6} (target {target:g})  {where}')


show('1. Draft design', DRAFT)
print()
show('2. Revised design', REVISED)
print()
show('3. Final design (new-row merges instead of touched partitions)', FINAL)

print('\n== 4. Where the money goes in the final design ==')
for name, c in sorted(FINAL.items(), key=lambda kv: -kv[1]['cost']):
    print(f'  {c["cost"]:>4}  {c["cost"] / cost(FINAL):>4.0%}  {name}')
