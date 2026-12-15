from collections import Counter
from ring import Ring, by_range, h, mod_n

KEYS = [f'P{i:05d}' for i in range(10_000)]
FOUR, FIVE = ['n1', 'n2', 'n3', 'n4'], ['n1', 'n2', 'n3', 'n4', 'n5']

print('== 1. Adding a fifth node: how many of 10,000 keys move? ==')
moved = sum(mod_n(k, FOUR) != mod_n(k, FIVE) for k in KEYS)
print(f'hash modulo N              {moved:>6} moved (with perfect balance about 2,000, one fifth, would move)')
for v in (1, 100):
    a, b = Ring(FOUR, v), Ring(FIVE, v)
    m = sum(a.owners(k)[0] != b.owners(k)[0] for k in KEYS)
    print(f'ring, {v:>3} virtual node{"s" if v > 1 else " "}  {m:>6} moved (all of them to n5: {all(b.owners(k)[0] == "n5" for k in KEYS if a.owners(k)[0] != b.owners(k)[0])})')

print('\n== 2. Balance across five nodes (keys per node) ==')
for label, fn in (('hash modulo N', lambda k: mod_n(k, FIVE)), ('ring, 1 virtual node', lambda k, r=Ring(FIVE, 1): r.owners(k)[0]),
                  ('ring, 100 virtual nodes', lambda k, r=Ring(FIVE, 100): r.owners(k)[0])):
    c = Counter(fn(k) for k in KEYS)
    print(f'{label:<26}{sorted(c.values())}  largest/smallest {max(c.values()) / min(c.values()):.2f}')

print('\n== 3. Claims by date: range partitions make a hot spot ==')
bounds = [(90, 'q1'), (181, 'q2'), (273, 'q3'), (366, 'q4')]
today = [(364, f'C{i}') for i in range(1_000)]                       # 1,000 claims filed on day 364
week = range(358, 365)
print('ranges by quarter: today\'s writes per partition', dict(Counter(by_range(d, bounds) for d, _ in today)),
      '| a 7-day query reads', len({by_range(d, bounds) for d in week}), 'partition')
hashed = Counter(f'h{h(c) % 4}' for _, c in today)
print('hash of claim id:  today\'s writes per partition', dict(sorted(hashed.items())),
      '| a 7-day query reads', 4, 'partitions')

print('\n== 4. Three replicas per key on five nodes: losing nodes ==')
ring = Ring(FIVE, 100)
placement = {k: ring.owners(k, 3) for k in KEYS}
for down in (['n2'], ['n2', 'n4'], ['n2', 'n4', 'n5']):
    live = [sum(n not in down for n in owners) for owners in placement.values()]
    print(f'down {", ".join(down):<12} no copy left {sum(x == 0 for x in live):>5} | '
          f'fewer than 2 copies {sum(x < 2 for x in live):>5} | majority available {sum(x >= 2 for x in live):>5}')
