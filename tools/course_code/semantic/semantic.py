"""A small semantic layer over SQLite: governed metrics, aggregate routing and row policies.

orders(order_id, day, region, product, customer_id, amount) is the base table.
agg_daily(day, region, product, revenue, orders) is a pre-aggregate built from it.
"""
import sqlite3

METRICS = {
    # name: (expression on base, expression on agg or None if it cannot be answered from the agg)
    'revenue':   ('SUM(amount)', 'SUM(revenue)'),
    'orders':    ('COUNT(*)', 'SUM(orders)'),
    'aov':       ('SUM(amount) * 1.0 / COUNT(*)', 'SUM(revenue) * 1.0 / SUM(orders)'),   # ratio of sums
    'customers': ('COUNT(DISTINCT customer_id)', None),                                  # not additive
}
AGG_DIMS = {'day', 'region', 'product'}
DIMS = AGG_DIMS | {'customer_id'}
POLICIES = {'analyst': None, 'partner_north': "region = 'north'"}   # consumer -> row filter


def build(n_orders=100_000, days=30) -> sqlite3.Connection:
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE orders(order_id INT, day INT, region TEXT, product INT, customer_id INT, amount REAL)')
    rows, x = [], 2026

    def u():                                    # deterministic pseudo-random number in [0, 1)
        nonlocal x
        x = (x * 1103515245 + 12345) % 2**31
        return x / 2**31

    for i in range(n_orders):
        r = u()                                 # skewed regions: 40%, 30%, 20%, 10%
        region = 'north' if r < 0.4 else 'south' if r < 0.7 else 'east' if r < 0.9 else 'west'
        base = {'north': 40, 'south': 60, 'east': 90, 'west': 150}[region]
        product = int(u() ** 2 * 20)           # a few products sell far more
        rows.append((i, int(u() * days), region, product, int(u() * 5_000), round(base + u() * 100, 2)))
    db.executemany('INSERT INTO orders VALUES (?,?,?,?,?,?)', rows)
    db.execute('''CREATE TABLE agg_daily AS
                  SELECT day, region, product, SUM(amount) AS revenue, COUNT(*) AS orders
                  FROM orders GROUP BY day, region, product''')
    return db


def compile_query(metrics, dims=(), where=None, consumer='analyst'):
    """Returns (sql, params, source table). Refuses unknown metrics and dimensions; always applies the consumer's
    policy. Filter values are bound as parameters, never pasted into the SQL text."""
    if consumer not in POLICIES:
        raise PermissionError(f'unknown consumer {consumer}')
    for m in metrics:
        if m not in METRICS:
            raise KeyError(f'unknown metric {m}')
    for d in list(dims) + list(where or {}):
        if d not in DIMS:
            raise KeyError(f'unknown dimension {d}')
    use_agg = set(dims) <= AGG_DIMS and all(METRICS[m][1] for m in metrics) and (
        where is None or set(where) <= AGG_DIMS)
    source = 'agg_daily' if use_agg else 'orders'
    exprs = [f'{METRICS[m][1 if use_agg else 0]} AS {m}' for m in metrics]
    conds = [f'{k} = ?' for k in (where or {})]
    params = list((where or {}).values())
    if POLICIES[consumer]:
        conds.append(POLICIES[consumer])           # trusted text owned by the platform team
    sql = f'SELECT {", ".join(list(dims) + exprs)} FROM {source}'
    if conds:
        sql += ' WHERE ' + ' AND '.join(conds)
    if dims:
        sql += ' GROUP BY ' + ', '.join(dims) + ' ORDER BY ' + ', '.join(dims)
    return sql, params, source


def rows_in(db, table):
    return db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]


def share_vs_replicate(query_gb, queries_per_day, daily_delta_gb, transfer_per_gb=1.0):
    """Cross-region transfer per day in cost units: live share reads across regions on every query;
    replication copies each day's change once. transfer_per_gb is a placeholder; use current prices."""
    return queries_per_day * query_gb * transfer_per_gb, daily_delta_gb * transfer_per_gb
