import math
from autoscale import PER_WORKER, arrivals, fixed, reactive, run, scheduled_plus_reactive
from laws import amdahl, linear, usl

print('== 1. Scaling models, 1,000 events/s per node (ASSUMED: serial 5%, sigma 0.03, kappa 0.0005) ==')
print(f"{'nodes':>5} {'linear':>9} {'Amdahl':>9} {'USL':>9}")
for n in (1, 4, 8, 16, 32, 64, 128):
    print(f'{n:>5} {linear(n, 1000):>9,.0f} {amdahl(n, 1000, 0.05):>9,.0f} {usl(n, 1000, 0.03, 0.0005):>9,.0f}')
best = max(range(1, 200), key=lambda n: usl(n, 1000, 0.03, 0.0005))
print(f'USL peak at {best} nodes ({usl(best, 1000, 0.03, 0.0005):,.0f} events/s); adding nodes after that lowers throughput')

print('\n== 2. One day of arrivals, four provisioning policies ==')
rates = arrivals()
print(f'arrivals: lowest {min(rates):,.0f}/s, highest {max(rates):,.0f}/s')
for name, pol in (('fixed 12 workers', fixed(12)), ('fixed 30 workers', fixed(30)), ('reactive', reactive()),
                  ('scheduled + reactive', scheduled_plus_reactive())):
    mx, behind, cost = run(rates, pol)
    print(f'{name:<21} worst delay {mx:>6,.0f} s; minutes over 30 s {behind:>4}; worker-minutes {cost:>6,}')

print('\n== 3. Headroom to survive losing one zone at peak ==')
peak = max(rates)
for zones in (2, 3, 4):
    per_zone = math.ceil(peak / PER_WORKER / 0.7 / (zones - 1))
    print(f'{zones} zones: {per_zone} workers per zone, {per_zone * zones} total '
          f'(spare share {1 - (zones - 1) / zones:.0%})')
