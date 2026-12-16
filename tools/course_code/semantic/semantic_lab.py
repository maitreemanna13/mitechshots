from semantic import build, compile_query, rows_in, share_vs_replicate

db = build()
print(f'base orders: {rows_in(db, "orders"):,} rows; agg_daily: {rows_in(db, "agg_daily"):,} rows')


def run(metrics, dims=(), where=None, consumer='analyst'):
    sql, params, src = compile_query(metrics, dims, where, consumer)
    rows = [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in db.execute(sql, params)]
    return rows, src, sql


print('\n== 1. Aggregate routing: the layer picks the smallest correct source ==')
for metrics, dims in ((['revenue', 'orders'], ['region']), (['aov'], ['region']), (['customers'], ['region'])):
    rows, src, _ = run(metrics, dims)
    print(f'{"+".join(metrics):<15} by region -> {src:<9} reads {rows_in(db, src):>7,} rows: {rows}')

print('\n== 2. Why distinct counts and ratios cannot be summed from the aggregate ==')
true_customers = db.execute('SELECT COUNT(DISTINCT customer_id) FROM orders').fetchone()[0]
per_day = db.execute('SELECT SUM(c) FROM (SELECT COUNT(DISTINCT customer_id) AS c FROM orders GROUP BY day)').fetchone()[0]
print(f'distinct customers over 30 days: {true_customers:,}; sum of daily distinct counts: {per_day:,}')
true_aov = db.execute('SELECT SUM(amount) / COUNT(*) FROM orders').fetchone()[0]
avg_of_avgs = db.execute('SELECT AVG(revenue * 1.0 / orders) FROM agg_daily').fetchone()[0]
print(f'average order value: {true_aov:.2f} (ratio of sums); average of group averages: {avg_of_avgs:.2f}')

print('\n== 3. Row policy is applied whatever the consumer asks ==')
for consumer in ('analyst', 'partner_north'):
    print(f'{consumer:<14} {run(["revenue"], ["region"], consumer=consumer)[0]}')
rows, _, sql = run(['revenue'], [], where={'region': 'south'}, consumer='partner_north')
print(f'partner_north asking for south: {rows}  (no rows pass the policy)')
print(f'compiled: {sql}')
for bad in ((['margin'], ['region']), (['revenue'], ['email'])):
    try:
        compile_query(*bad)
    except KeyError as e:
        print(f'refused: {e}')

print('\n== 4. Cross-region consumer: live share or replicate? (transfer in cost units per day) ==')
print(f'{"queries/day":>12} {"share":>8} {"replicate":>10}')
for q in (10, 50, 100, 500):
    share, repl = share_vs_replicate(query_gb=2, queries_per_day=q, daily_delta_gb=150)
    print(f'{q:>12} {share:>8,.0f} {repl:>10,.0f}  -> {"share" if share < repl else "replicate"}')
print('break-even at 75 queries a day (150 GB delta / 2 GB per query)')
