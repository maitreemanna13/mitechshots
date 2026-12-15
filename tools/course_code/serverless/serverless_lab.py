from functions import Idempotent, Naive, chunks_needed, events, monthly_cost, waves

print('== 1. Six deliveries of five files ==')
naive, safe = Naive(), Idempotent()
for e in events():
    naive.handle(e)
    print(f"{e['key']} {e['version']}: {safe.handle(e)}")
print(f'rows loaded: naive {naive.total()}, idempotent {safe.total()} (the files hold {120 + 90 + 100 + 110})')

print('\n== 2. A job that takes 40 minutes, with a 15-minute limit per run ==')
print('runs needed, using 80% of the limit:', chunks_needed(40, 15))
print('runs needed, using 100% of the limit:', chunks_needed(40, 15, 1.0), '(no room for a slow day)')

print('\n== 3. 1,000 files at once, 100 copies allowed, 20 database connections ==')
parallel, n, failing = waves(1000, 100, 20)
print(f'useful copies {parallel}, waves {n}, copies with no connection {failing}')
parallel, n, failing = waves(1000, 20, 20)
print(f'limited to 20 copies: useful {parallel}, waves {n}, copies with no connection {failing}')

print('\n== 4. Cost per month in made-up units ==')
for runs in (50, 2000, 20000):
    per_use, cluster = monthly_cost(runs, 60, 2, 0.0001, 24, 1.0)
    print(f'{runs:>6} runs a day: per use {per_use:>8}, cluster always on {cluster:>6} -> {"per use is cheaper" if per_use < cluster else "cluster is cheaper" if cluster < per_use else "the same"}')
