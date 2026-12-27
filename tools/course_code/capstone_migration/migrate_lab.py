"""Lab: classify a Hive estate, compare migration wave plans, and validate a migrated table."""
from collections import Counter

import migrate as M

items = M.inventory()
status = M.classify(items)
size = {k: round(sum(i['size_tb'] for i in items if status[i['name']] == k), 1) for k in ('retire', 'lift', 'refactor')}
print(f'1. Inventory: {len(items)} datasets, {sum(i["size_tb"] for i in items):.1f} TB')
for k in ('retire', 'lift', 'refactor'):
    names = [n for n, s in status.items() if s == k]
    print(f'   {k:<9}{len(names):>3} datasets {size[k]:>6.1f} TB' + (f'  ({", ".join(sorted(names))})' if k == 'retire' else ''))

print(f'\n2. Wave plans: {M.CAPACITY} datasets a month (refactors count double)')
print(f"   {'strategy':<22}{'months':>7}{'bridges':>9}{'dual-run TB-months':>20}{'cost k':>9}{'first mart month':>18}")
results = {}
for name, order in M.STRATEGIES.items():
    r = M.evaluate(items, status, M.plan(items, status, order))
    results[name] = r
    print(f"   {name:<22}{r['months']:>7}{r['bridges']:>9}{r['dual_tb_months']:>20}{r['cost']:>9}{r['first_mart']:>18}")
best = min(results, key=lambda n: results[n]['cost'])
print(f'   lowest cost: {best}; a bridge is a reverse sync from cloud back to Hadoop ({M.BRIDGE_COST:.0f}k each)')

print('\n3. Validate a migrated table (5,000 rows)')
src = M.source_rows()
dst = M.migrated_with_defects(src)
for check, a, b, ok in M.validate(src, dst):
    print(f"   {check:<18}{str(a):>16}{str(b):>16}  {'ok' if ok else 'MISMATCH'}")
scale = sum(str(a['amount']) != str(b['amount']) for a, b in zip(src, dst))
example = next(b['amount'] for a, b in zip(src, dst) if str(a['amount']) != str(b['amount']))
print(f'   count and sum agree, yet {scale} amounts lost their scale (e.g. {example}): count-and-sum checks alone would pass')

print('\n4. Fix: read timestamps as UTC, copy amounts as DECIMAL, keep empty strings; validate again')
fixed = [dict(r, ts=r['ts'] + 3600, amount=s['amount'], country='' if r['country'] is None else r['country'])
         for r, s in zip(dst, src)]
results = M.validate(src, fixed)
print(f"   {sum(ok for *_, ok in results)}/{len(results)} checks pass")
