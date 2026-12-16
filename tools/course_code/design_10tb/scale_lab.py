from scale import LATE, backfill_hours, join_plan, layout, recompute

for tb in (5, 10):
    print(f'== 1. Layout at {tb} TB/day (4x compression, 512 MB files, 20 regions, 730 days) ==')
    for k, v in layout(tb).items():
        print(f'  {k:<40} {v:>12,.1f}' if isinstance(v, float) else f'  {k:<40} {v:>12,}')
    print()

print('== 2. Daily gold job: GB read per day at 10 TB/day ==')
print('late arrival assumed: ' + ', '.join(f'{share:.0%} ' + ('on time' if d == 0 else f'up to {d} day{"s" * (d > 1)} late')
                                            for d, share in LATE))
r = recompute(10)
for k, v in r.items():
    ratio = '' if k == 'full recompute' else f'  ({r["full recompute"] / v:,.0f} times less)'
    print(f'  {k:<34} {v:>12,.0f} GB{ratio}')

print('\n== 3. Joining 2,500 GB of daily facts to a dimension (practical broadcast limit 1 GB, assumed) ==')
for dim in (0.5, 50):
    print(f'  dimension {dim} GB:', join_plan(2500, dim))

print('\n== 4. Backfill: reprocess two years of 10 TB/day from compressed bronze ==')
for nodes in (50, 200, 500):
    print(f'  {nodes:>3} nodes at 80 GB per node-hour: {backfill_hours(10, 730, nodes=nodes):>6.1f} hours')
