from designer import OPTIONS, PROBLEMS, Workload, best, fit, storage_tb

print('Options (assumptions): GB per node-hour, start-up, max nodes, price per node-hour, ops rank')
for o in OPTIONS:
    print(f'  {o.name:<18} {o.gb_per_node_h:>4g} GB  {o.startup_min:>3g} min  {o.max_nodes:>3}  {o.price_node_h:g}  {o.ops}')

print('\n== 1. Five design problems: daily cost in units, or why an option cannot fit ==')
for w in PROBLEMS:
    print(f'\n{w.name}  (lakehouse storage over {w.retention_days} days: {storage_tb(w):,.1f} TB)')
    for o in OPTIONS:
        r = fit(w, o)
        if r['ok']:
            runs = 'continuous' if r['runs'] == 'continuous' else f'{r["runs"]} run{"s" * (r["runs"] != 1)}/day'
            shown = f'{r["cost"]:>7.1f}  ({r["nodes"]} node{"s" * (r["nodes"] != 1)}, {runs})'
        else:
            shown = f'    -    {r["why"]}'
        print(f'  {o.name:<18} {shown}')
    print(f'  choice: {best(w)}')

print('\n== 2. The freshness ladder: 100 GB/day as the target tightens ==')
for minutes in (1440, 60, 15, 5, 1):
    w = Workload(f'100 GB/day, {minutes} min', 100, minutes)
    costs = {o.name: fit(w, o) for o in OPTIONS}
    choice = best(w)
    print(f'{minutes:>5} min -> {choice:<18} {costs[choice]["cost"]:>6.1f} units/day')

print('\n== 3. Simplicity rule: the simplest option within 10% of the cheapest ==')
w = PROBLEMS[0]
for o in OPTIONS:
    print(f'  {o.name:<18} {fit(w, o)["cost"]:.3f}')
print(f'  cheapest is Spark by under 1%; choice: {best(w)}; with no margin: {best(w, margin=0)}')
