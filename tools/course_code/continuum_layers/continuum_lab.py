from layers import LAYERS, check, resolve
from repository import build, search, stale, uncovered

rules, refused = resolve(LAYERS)
print('== 1. The standard for a Northmoor pipeline, and who set each rule ==')
for rule, (value, layer) in rules.items():
    print(f"{rule:<16} {', '.join(value) if isinstance(value, list) else value}  ({layer})")

print('\n== 2. A project tries to change it ==')
_, refused = resolve(LAYERS + [('project', {'freshness_hours': 4, 'retention_years': 5, 'table_format': ['csv']})])
for layer, rule, value, old, by in refused:
    print(f'refused: {layer} sets {rule} to {value}, {by} requires {old}')
print('accepted: freshness_hours 4, which is stricter')

print('\n== 3. A real pipeline against the standard ==')
pipeline = {'max_retries': 3, 'table_format': ['delta'], 'retention_years': 10, 'checks': ['schema is declared', 'totals reconcile']}
print('\n'.join(check(pipeline, rules)))

print('\n== 4. Reuse before you build ==')
con = build()
needs = ['change capture', 'oracle', 'history', 'masking']
for name, layer, n in search(con, needs):
    print(f'{n} of {len(needs)}  {name}  ({layer})')
print('nobody covers:', ', '.join(uncovered(con, needs)))
print('not reviewed for more than 3 years:', stale(con, 2026))
