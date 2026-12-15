from checker import HISTORIES, linearizable, sequential
from replicas import LAG, WRITES, converged, dashboard, loader

print('== 1. Which models allow each history? ==')
print(f"{'history':<40}{'linearizable':<14}sequential")
for name, h in HISTORIES.items():
    print(f"{name:<40}{str(linearizable(h)):<14}{sequential(h)}")

print(f'\n== 2. Session guarantees with lagging replicas {LAG} ==')
print(f"{'client':<36}{'routing':<16}{'violations':>10}{'reads on primary':>18}")
for use in (False, True):
    m, p = loader(use)
    print(f"{'loader reads its own write':<36}{'version token' if use else 'round-robin':<16}{m:>10}{p:>18}")
for use in (False, True):
    b, p = dashboard(use)
    print(f"{'dashboard never goes backwards':<36}{'version token' if use else 'round-robin':<16}{b:>10}{p:>18}")

print('\n== 3. Eventual consistency: when do all copies agree? ==')
last = max(WRITES)
first = next(t for t in range(last, last + 20) if converged(t))
print(f'last write at tick {last}; all copies agree from tick {first}, after the slowest lag of {max(LAG.values())}')
