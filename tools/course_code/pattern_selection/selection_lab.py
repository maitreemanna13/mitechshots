from collections import Counter
from domains import domains
from selector import choose, templates, wave

ds = {d['name']: d for d in domains()}
choices = {n: choose(d) for n, d in ds.items()}

print('== 1. Patterns chosen by the rules, for 50 domains ==')
for key in ('ingestion', 'ownership', 'isolation', 'sharing'):
    print(f'{key:<10}', dict(sorted(Counter(c[key] for c in choices.values()).items())))
print('contracts needed:', sum(c['contract'] for c in choices.values()))

print('\n== 2. How many different set-ups must the platform offer? ==')
t = templates(choices)
print(f'{len(t)} templates cover all 50 domains')
for combo, n in t.most_common():
    print(f'  {n:>2}  {" + ".join(combo)}')

print('\n== 3. Domains that cannot start ==')
blocked = sorted(n for n, c in choices.items() if c['ownership'].startswith('blocked'))
print(', '.join(f"{n} (read by {ds[n]['readers']})" for n in blocked))

print('\n== 4. "We need it in seconds." Do the readers? ==')
claimed = [n for n, d in ds.items() if d['latency'] == 'seconds']
checked = {n: choose(ds[n], check_need=True)['ingestion'] for n in claimed}
print(f'{len(claimed)} domains ask for streaming; after asking their readers: {dict(Counter(checked.values()))}')
print('still streaming:', sorted(n for n, v in checked.items() if v == 'streaming'))
print('templates after asking:', len(templates({n: choose(d, check_need=True) for n, d in ds.items()})))

print('\n== 5. Waves ==')
waves = {}
for n, d in ds.items():
    waves.setdefault(wave(d, choices[n]), []).append(n)
for w in sorted(waves):
    label = 'fix ownership first' if w == 0 else f'wave {w}'
    print(f'{label:<20} {len(waves[w]):>2}: {", ".join(sorted(waves[w])[:6])}{" ..." if len(waves[w]) > 6 else ""}')
