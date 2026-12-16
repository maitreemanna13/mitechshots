import random
from engine import ResultCache, broadcast_join, shuffle_join, spread

rnd = random.Random(5)
WORKERS = 8
regions = [{'region_id': i, 'region_name': f'region_{i}'} for i in range(50)]
policies = [{'policy_id': i, 'product': rnd.choice(['motor', 'home', 'travel'])} for i in range(20_000)]
customers = [{'customer_id': i, 'segment': rnd.choice(['retail', 'broker'])} for i in range(100_000)]
claims = [{'claim_id': i, 'policy_id': rnd.randrange(20_000), 'region_id': rnd.randrange(50),
           'customer_id': rnd.randrange(100_000),
           'month': 1 + i * 12 // 200_000} for i in range(200_000)]
FACT_B, DIM_B = 120, 60           # model row sizes in bytes
claim_parts = spread(claims, WORKERS)

print('== 1. Join claims (200,000 rows) to a dimension, 8 workers; model bytes over the network ==')
for name, dim, key in (('regions (50 rows)', regions, 'region_id'), ('policies (20,000 rows)', policies, 'policy_id'),
                       ('customers (100,000 rows)', customers, 'customer_id')):
    out_b, sent_b = broadcast_join(claim_parts, dim, key, DIM_B)
    out_s, sent_s, _ = shuffle_join(claim_parts, spread(dim, WORKERS, 9), key, FACT_B, DIM_B)
    assert sum(map(len, out_b)) == sum(map(len, out_s)) == 200_000
    print(f'{name:<25} broadcast {sent_b:>11,} bytes   shuffle {sent_s:>11,} bytes')

print('\n== 2. Partition pruning: claims for March only ==')
by_month = {m: [c for c in claims if c['month'] == m] for m in range(1, 13)}
scanned = sum(len(v) for m, v in by_month.items() if m == 3)
print(f'partitioned by month: scan {scanned:,} rows of {len(claims):,} ({scanned / len(claims):.0%}); '
      f'unpartitioned: scan all {len(claims):,}')

print('\n== 3. Skew: one broker policy has 40% of claims ==')
skewed = [dict(c, policy_id=0) if rnd.random() < 0.4 else c for c in claims]
parts = spread(skewed, WORKERS)
for salt in (1, 8):
    _, sent, tasks = shuffle_join(parts, spread(policies, WORKERS, 9), 'policy_id', FACT_B, DIM_B, salt=salt)
    print(f'salt {salt}: rows per task min {min(tasks):,} max {max(tasks):,} '
          f'(max/average {max(tasks) / (sum(tasks) / len(tasks)):.2f}); bytes {sent:,}')

print('\n== 4. Result cache keyed by query and table version ==')
cache = ResultCache()
q = 'SELECT region_id, count(*) FROM claims GROUP BY region_id'
version = 1
for i in range(10):
    if i == 6:
        version = 2                                        # a new load commits a new table version
    cache.run(q, version, lambda: len(claims))
print(f'10 runs: {cache.hits} hits, {cache.misses} misses (a load before run 7 made the cached result unusable)')
