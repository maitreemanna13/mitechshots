from collections import Counter
from catalogue import build
from plan import FULL_BELOW, SLOTS, group, levels, night, ready, rules, strategy, waves

src = build()
print('== 1. The estate ==')
print('by kind:  ', dict(Counter(s['kind'] for s in src)))
print('by domain:', dict(Counter(s['domain'] for s in src)))
print('personal data in', sum(s['personal'] for s in src), 'sources')

print('\n== 2. Readiness: metadata must be complete before onboarding ==')
blocked = {s['id']: ready(s) for s in src if ready(s)}
print(len(src) - len(blocked), 'ready;', len(blocked), 'waiting:')
for k, v in blocked.items():
    print(f'  {k}: {", ".join(v)}')
live = [s for s in src if s['id'] not in blocked]

print(f'\n== 3. Load strategy chosen by rule (full below {FULL_BELOW:,} rows) ==')
for k, n in sorted(Counter(strategy(s) for s in live).items(), key=lambda x: -x[1]):
    print(f'  {n:>3}  {k}')

print('\n== 4. Quality rules generated ==')
rc = Counter(r for s in live for r in rules(s))
print('  total', sum(rc.values()), '|', ', '.join(f'{k} {v}' for k, v in rc.items()))

print('\n== 5. Schedule groups and nightly waves ==')
print('  groups:', dict(Counter(group(s) for s in live)))
nightly = [s for s in live if group(s) == 'nightly']
lv = levels(nightly)
print(f'  nightly: {len(nightly)} sources in {len(lv)} levels {[len(x) for x in lv]}; with {SLOTS} slots: '
      f'{waves([len(x) for x in lv])} waves')

print('\n== 6. What the framework replaces ==')
files = len({group(s) for s in live}) + 2 + len(live)        # DAG files, sources.yml + schema.yml, one model each
print(f'  bespoke: {len(live)} pipelines to write and maintain')
print(f'  framework: {len(live)} metadata rows, 4 reader plug-ins, {files} generated files, one test suite')

print('\n== 7. A night with five failures ==')
fails = {'S001': 'transient', 'S017': 'transient', 'S033': 'transient', 'S002': 'data', 'S024': 'config'}
counts, out = night(nightly, {k: v for k, v in fails.items() if k in {s['id'] for s in nightly}})
print(' ', dict(counts))
print('  failed:', [k for k, v in out.items() if v == 'failed'],
      '| blocked behind them:', sum(v == 'blocked' for v in out.values()))
print('  restart after fixes runs', sum(v in ('failed', 'blocked') for v in out.values()), 'of', len(nightly))
