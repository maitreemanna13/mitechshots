"""The same data problem in Python, SQL and PySpark. Python and SQL (SQLite) run at build time and must agree; PySpark is shown as not run."""
import contextlib
import io
import sqlite3
import textwrap

from dsaref import kit
from dsaref.kit import chapter, h3, p, py, table, untested

SPARK_WHY = 'needs a Spark session, which this site build does not start. It follows the SQL above, which did run.'


def _py_data(tables):
    out = []
    for name, (cols, rows) in tables.items():
        out.append(f"{name} = [  # ({', '.join(cols)})")
        out += [f'    {r!r},' for r in rows]
        out.append(']')
    return '\n'.join(out)


def _sqlite(tables, query):
    con = sqlite3.connect(':memory:')
    try:
        for name, (cols, rows) in tables.items():
            con.execute(f"CREATE TABLE {name} ({', '.join(cols)})")
            con.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(cols))})", rows)
        cur = con.execute(query)
        return [d[0] for d in cur.description], cur.fetchall()
    finally:
        con.close()


def _fmt(head, rows):
    cells = [list(head)] + [['NULL' if v is None else str(v) for v in r] for r in rows]
    widths = [max(len(c[i]) for c in cells) for i in range(len(head))]
    lines = ['  '.join(c[i].ljust(widths[i]) for i in range(len(head))).rstrip() for c in cells]
    lines.insert(1, '  '.join('-' * w for w in widths))
    return '\n'.join(lines) + ('' if rows else '\n(no rows)')


def _sql_block(tables, query, note):
    query = textwrap.dedent(query).strip('\n')
    head, rows = _sqlite(tables, query)
    kit.STATS['run'] += 1
    return kit._block(query, 'SQL', out=_fmt(head, rows), note=f'<p class="py-where">{note}</p>'), rows


def three_ways(n, title, task, tables, python, sql, spark, choose, extra=()):
    src = _py_data(tables) + '\n\n' + textwrap.dedent(python).strip('\n')
    ns = {'__name__': '__dsa__'}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, f'<comparison {n}>', 'exec'), ns)
    sql_html, rows = _sql_block(tables, sql, f'Ran with SQLite {sqlite3.sqlite_version} on the same rows when this page was built; '
                                             'the build checks that it returns exactly what the Python version returns.')
    assert [tuple(r) for r in ns['result']] == rows, (title, ns['result'], rows)
    html = h3(f'{n}. {title}') + p(task) + py(src) + sql_html + untested(spark, 'PySpark', SPARK_WHY)
    for text, query in extra:
        html += p(text) + _sql_block(tables, query, f'Ran with SQLite {sqlite3.sqlite_version} when this page was built, to show the pitfall.')[0]
    return html + p('**Which to use:** ' + choose)


def chapters():
    return [
        chapter('three-ways-windows', 'Same Problem in Python, SQL and PySpark: Windows and Ranking', 'Intermediate',
            p('Interviews and real work both switch between languages: a coding round in Python, a SQL round, a Spark pipeline. Each problem below is solved three ways on the same small table. The Python and the SQL both run when the page is built (SQL on SQLite, which ships with Python), and the build fails if their results differ. The PySpark version follows the same logic but is not run here.'),
            table(('', 'Python', 'SQL', 'PySpark'),
                  ('Best for', 'Custom logic, small data, interview coding rounds', 'Data already in a database or warehouse; set-based questions', 'Data too big for one machine; pipelines in a lakehouse'),
                  ('Grouping', 'dict / defaultdict, itertools.groupby on sorted data', '`GROUP BY`, `PARTITION BY`', '`groupBy`, `Window.partitionBy` (a shuffle)'),
                  ('Ordering within a group', 'sort, then iterate', 'window `ORDER BY`', 'window `orderBy` (sort per partition)'),
                  ('Watch out for', 'Memory, and sort stability assumptions', 'NULL semantics, default window frames, engine dialects', 'Shuffles, skew, non-deterministic `row_number` ties')),
            three_ways(1, 'Latest record per key', 'A change feed has several rows per customer. Keep only the most recent row for each customer.',
                       {'customer_updates': (('customer_id', 'updated_at', 'email'),
                                             [('c1', '2026-01-01', 'a@old.com'), ('c1', '2026-03-01', 'a@new.com'), ('c2', '2026-02-01', 'b@x.com'),
                                              ('c1', '2026-02-01', 'a@mid.com'), ('c3', '2026-01-15', 'c@x.com'), ('c3', '2026-01-15', 'c@x.com')])},
                       '''
                       latest = {}
                       for customer_id, updated_at, email in customer_updates:
                           if customer_id not in latest or updated_at > latest[customer_id][1]:
                               latest[customer_id] = (customer_id, updated_at, email)
                       result = sorted(latest.values())
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT customer_id, updated_at, email
                       FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) AS rn
                             FROM customer_updates)
                       WHERE rn = 1
                       ORDER BY customer_id;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       w = Window.partitionBy("customer_id").orderBy(F.desc("updated_at"))
                       latest = (customer_updates.withColumn("rn", F.row_number().over(w))
                                 .where("rn = 1").drop("rn").orderBy("customer_id"))
                       ''',
                       'all three are one pass over the data per key. If two rows share the latest timestamp, Python keeps the first one seen while SQL and Spark pick either; add a tie-breaker column (an ingestion sequence number) to the `ORDER BY` so reruns give the same answer.'),
            three_ways(2, 'Top 2 products per category', 'Total revenue per product, then the two best products in each category. Break ties by product name.',
                       {'sales': (('category', 'product', 'amount'),
                                  [('books', 'b1', 10), ('books', 'b2', 30), ('books', 'b1', 25), ('books', 'b3', 20),
                                   ('games', 'g1', 50), ('games', 'g2', 50), ('games', 'g3', 5), ('toys', 't1', 7)])},
                       '''
                       from collections import defaultdict
                       totals = defaultdict(int)
                       for category, product, amount in sales:
                           totals[(category, product)] += amount
                       by_category = defaultdict(list)
                       for (category, product), revenue in totals.items():
                           by_category[category].append((-revenue, product))
                       result = [(c, product, -neg) for c in sorted(by_category) for neg, product in sorted(by_category[c])[:2]]
                       for row in result:
                           print(row)
                       ''',
                       '''
                       WITH totals AS (
                         SELECT category, product, SUM(amount) AS revenue FROM sales GROUP BY category, product),
                       ranked AS (
                         SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC, product) AS rn FROM totals)
                       SELECT category, product, revenue FROM ranked WHERE rn <= 2 ORDER BY category, rn;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       totals = sales.groupBy("category", "product").agg(F.sum("amount").alias("revenue"))
                       w = Window.partitionBy("category").orderBy(F.desc("revenue"), "product")
                       top2 = totals.withColumn("rn", F.row_number().over(w)).where("rn <= 2")
                       ''',
                       'aggregate first, then rank: ranking raw rows is the classic Top-K trap. Use `RANK` or `DENSE_RANK` instead of `ROW_NUMBER` if tied products should all be returned (games has a tie here).'),
            three_ways(3, 'Running balance per account', 'Show each transaction with the account balance after it.',
                       {'transactions': (('account', 'ts', 'amount'), [('a1', 1, 100), ('a1', 2, -30), ('a2', 1, 50), ('a1', 3, 20), ('a2', 2, -50)])},
                       '''
                       from itertools import groupby
                       result = []
                       for account, rows in groupby(sorted(transactions), key=lambda r: r[0]):
                           balance = 0
                           for _, ts, amount in rows:
                               balance += amount
                               result.append((account, ts, amount, balance))
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT account, ts, amount,
                              SUM(amount) OVER (PARTITION BY account ORDER BY ts
                                                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
                       FROM transactions
                       ORDER BY account, ts;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       w = (Window.partitionBy("account").orderBy("ts")
                            .rowsBetween(Window.unboundedPreceding, Window.currentRow))
                       balances = transactions.withColumn("balance", F.sum("amount").over(w))
                       ''',
                       'write the frame explicitly. With `ORDER BY` and no frame, the default is `RANGE ... CURRENT ROW`, which adds all rows with the same timestamp at once, so two transactions at the same time show the same balance.'),
            three_ways(4, 'Login streaks (gaps and islands)', 'For each user, find runs of consecutive login days: first day, last day and length. A user can log in twice on one day.',
                       {'logins': (('user_id', 'day'), [('u1', '2026-01-01'), ('u1', '2026-01-02'), ('u1', '2026-01-02'), ('u1', '2026-01-03'),
                                                         ('u1', '2026-01-05'), ('u1', '2026-01-06'), ('u2', '2026-01-01'), ('u2', '2026-01-03')])},
                       '''
                       from datetime import date
                       from itertools import groupby
                       days = sorted({(user, date.fromisoformat(d)) for user, d in logins})       # set removes repeat logins
                       result = []
                       for user, rows in groupby(days, key=lambda r: r[0]):
                           ds = [d for _, d in rows]
                           for _, run in groupby(enumerate(ds), key=lambda t: t[1].toordinal() - t[0]):
                               run = [d for _, d in run]
                               result.append((user, run[0].isoformat(), run[-1].isoformat(), len(run)))
                       for row in result:
                           print(row)
                       ''',
                       '''
                       WITH d AS (SELECT DISTINCT user_id, day FROM logins),
                       g AS (SELECT user_id, day,
                                    julianday(day) - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY day) AS grp
                             FROM d)
                       SELECT user_id, MIN(day) AS first_day, MAX(day) AS last_day, COUNT(*) AS days
                       FROM g GROUP BY user_id, grp ORDER BY user_id, first_day;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       d = logins.select("user_id", F.to_date("day").alias("day")).distinct()
                       w = Window.partitionBy("user_id").orderBy("day")
                       streaks = (d.withColumn("rn", F.row_number().over(w))
                                  .withColumn("grp", F.expr("date_sub(day, rn)"))
                                  .groupBy("user_id", "grp")
                                  .agg(F.min("day").alias("first_day"), F.max("day").alias("last_day"), F.count("*").alias("days")))
                       ''',
                       'the trick is the same everywhere: date minus row number is constant within a run. Remove duplicate days first, or a repeat login breaks the run. In the warehouse dialect, replace `julianday` with its date-difference function.'),
            three_ways(5, 'Sessions with a 30-minute inactivity gap', 'Split each user\'s clicks into sessions; a gap of more than 30 minutes starts a new one. Times are minutes.',
                       {'clicks': (('user_id', 'ts'), [('u1', 0), ('u1', 10), ('u1', 50), ('u1', 55), ('u1', 200), ('u2', 5), ('u2', 30)])},
                       '''
                       from itertools import groupby
                       result = []
                       for user, rows in groupby(sorted(clicks), key=lambda r: r[0]):
                           session, prev = 0, None
                           for _, ts in rows:
                               if prev is None or ts - prev > 30:
                                   session += 1
                                   result.append([user, session, ts, ts, 0])
                               result[-1][3], result[-1][4] = ts, result[-1][4] + 1
                               prev = ts
                       result = [tuple(r) for r in result]
                       for row in result:
                           print(row)
                       ''',
                       '''
                       WITH flagged AS (
                         SELECT user_id, ts,
                                CASE WHEN ts - LAG(ts) OVER (PARTITION BY user_id ORDER BY ts) <= 30 THEN 0 ELSE 1 END AS new_session
                         FROM clicks),
                       numbered AS (
                         SELECT user_id, ts,
                                SUM(new_session) OVER (PARTITION BY user_id ORDER BY ts ROWS UNBOUNDED PRECEDING) AS session_no
                         FROM flagged)
                       SELECT user_id, session_no, MIN(ts) AS start_ts, MAX(ts) AS end_ts, COUNT(*) AS clicks
                       FROM numbered GROUP BY user_id, session_no ORDER BY user_id, session_no;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       w = Window.partitionBy("user_id").orderBy("ts")
                       flagged = clicks.withColumn("new_session",
                           F.when(F.col("ts") - F.lag("ts").over(w) <= 30, 0).otherwise(1))
                       sessions = (flagged.withColumn("session_no", F.sum("new_session").over(w.rowsBetween(Window.unboundedPreceding, 0)))
                                   .groupBy("user_id", "session_no")
                                   .agg(F.min("ts").alias("start_ts"), F.max("ts").alias("end_ts"), F.count("*").alias("clicks")))
                       ''',
                       'flag the starts with `LAG`, then a running sum of the flags numbers the sessions. The first row has no previous value: `LAG` returns NULL, the comparison is not true, and the `ELSE` branch correctly starts a session.'),
            three_ways(6, 'Year-over-year change', 'Revenue change against the previous calendar year per product. Some products skip a year.',
                       {'yearly': (('product', 'year', 'revenue'), [('p1', 2024, 100), ('p1', 2025, 120), ('p1', 2026, 90),
                                                                    ('p2', 2025, 50), ('p2', 2026, 75), ('p3', 2024, 10), ('p3', 2026, 20)])},
                       '''
                       revenue = {(product, year): rev for product, year, rev in yearly}
                       result = []
                       for product, year, rev in sorted(yearly):
                           prev = revenue.get((product, year - 1))
                           change = round(100 * (rev - prev) / prev, 1) if prev else None
                           result.append((product, year, rev, prev, change))
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT c.product, c.year, c.revenue, p.revenue AS prev_revenue,
                              ROUND(100.0 * (c.revenue - p.revenue) / p.revenue, 1) AS pct_change
                       FROM yearly c
                       LEFT JOIN yearly p ON p.product = c.product AND p.year = c.year - 1
                       ORDER BY c.product, c.year;
                       ''',
                       '''
                       from pyspark.sql import functions as F
                       prev = yearly.select("product", (F.col("year") + 1).alias("year"), F.col("revenue").alias("prev_revenue"))
                       yoy = (yearly.join(prev, ["product", "year"], "left")
                              .withColumn("pct_change", F.round(100 * (F.col("revenue") - F.col("prev_revenue")) / F.col("prev_revenue"), 1)))
                       ''',
                       'join on `year - 1` rather than using `LAG`: `LAG` returns the previous **row**, which is two years back when a year is missing.',
                       extra=[('The `LAG` version looks shorter but compares p3\'s 2026 with 2024:', '''
                              SELECT product, year, revenue, LAG(revenue) OVER (PARTITION BY product ORDER BY year) AS prev_row_revenue
                              FROM yearly WHERE product = 'p3' ORDER BY year;''')]),
        ),
        chapter('three-ways-joins', 'Same Problem in Python, SQL and PySpark: Joins, Reshaping and Statistics', 'Intermediate',
            three_ways(7, 'Orders with no matching customer (anti-join)', 'Find orders whose customer is not in the customer table, including orders with no customer id. The customer table contains a NULL id.',
                       {'customers': (('customer_id',), [('c1',), ('c2',), (None,)]),
                        'orders': (('order_id', 'customer_id'), [(1, 'c1'), (2, 'c3'), (3, 'c2'), (4, 'c4'), (5, None)])},
                       '''
                       known = {c for (c,) in customers if c is not None}
                       result = [order for order in orders if order[1] not in known]
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT o.order_id, o.customer_id
                       FROM orders o
                       WHERE NOT EXISTS (SELECT 1 FROM customers c WHERE c.customer_id = o.customer_id)
                       ORDER BY o.order_id;
                       ''',
                       '''
                       orphans = orders.join(customers, on="customer_id", how="left_anti")
                       ''',
                       'use `NOT EXISTS` or a left anti join. `NOT IN` against a list containing NULL returns no rows at all, because `x NOT IN (..., NULL)` is never true.',
                       extra=[('The same question with `NOT IN` silently returns nothing:', '''
                              SELECT order_id FROM orders
                              WHERE customer_id NOT IN (SELECT customer_id FROM customers);''')]),
            three_ways(8, 'Price at the time of each trade (as-of join)', 'Attach to each trade the latest price at or before the trade time for its symbol; NULL if there is none.',
                       {'prices': (('symbol', 'ts', 'price'), [('X', 1, 100), ('X', 5, 105), ('X', 9, 103), ('Y', 2, 50)]),
                        'trades': (('trade_id', 'symbol', 'ts'), [(1, 'X', 0), (2, 'X', 5), (3, 'X', 7), (4, 'Y', 10), (5, 'Z', 3)])},
                       '''
                       import bisect
                       from collections import defaultdict
                       times, values = defaultdict(list), defaultdict(list)
                       for symbol, ts, price in sorted(prices):
                           times[symbol].append(ts)
                           values[symbol].append(price)
                       result = []
                       for trade_id, symbol, ts in trades:
                           i = bisect.bisect_right(times[symbol], ts) - 1
                           result.append((trade_id, symbol, ts, values[symbol][i] if i >= 0 else None))
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT t.trade_id, t.symbol, t.ts,
                              (SELECT p.price FROM prices p
                               WHERE p.symbol = t.symbol AND p.ts <= t.ts
                               ORDER BY p.ts DESC LIMIT 1) AS price
                       FROM trades t
                       ORDER BY t.trade_id;
                       ''',
                       '''
                       from pyspark.sql import Window, functions as F
                       t, p = trades.alias("t"), prices.alias("p")
                       joined = t.join(p, (F.col("t.symbol") == F.col("p.symbol")) & (F.col("p.ts") <= F.col("t.ts")), "left")
                       w = Window.partitionBy("t.trade_id").orderBy(F.col("p.ts").desc_nulls_last())
                       as_of = (joined.withColumn("rn", F.row_number().over(w)).where("rn = 1")
                                .select("t.trade_id", "t.symbol", "t.ts", "p.price"))
                       ''',
                       'Python uses binary search per trade (O(log n)); the SQL subquery is fast with an index on `(symbol, ts)`. The PySpark range join can produce many rows per trade before the filter, so restrict the time range or use an engine\'s native as-of join where available.'),
            three_ways(9, 'Pivot rows into columns', 'Revenue per region with one column per quarter; missing combinations are 0.',
                       {'revenue': (('region', 'quarter', 'amount'), [('EU', 'Q1', 10), ('EU', 'Q2', 20), ('US', 'Q1', 5), ('EU', 'Q1', 7), ('US', 'Q3', 9)])},
                       '''
                       quarters = ["Q1", "Q2", "Q3"]
                       table = {}
                       for region, quarter, amount in revenue:
                           table.setdefault(region, dict.fromkeys(quarters, 0))[quarter] += amount
                       result = [(region, *table[region].values()) for region in sorted(table)]
                       for row in result:
                           print(row)
                       ''',
                       '''
                       SELECT region,
                              SUM(CASE WHEN quarter = 'Q1' THEN amount ELSE 0 END) AS q1,
                              SUM(CASE WHEN quarter = 'Q2' THEN amount ELSE 0 END) AS q2,
                              SUM(CASE WHEN quarter = 'Q3' THEN amount ELSE 0 END) AS q3
                       FROM revenue
                       GROUP BY region
                       ORDER BY region;
                       ''',
                       '''
                       pivoted = (revenue.groupBy("region")
                                  .pivot("quarter", ["Q1", "Q2", "Q3"])      # listing values avoids an extra pass to find them
                                  .sum("amount").fillna(0))
                       ''',
                       'conditional aggregation works in every SQL dialect; some also have a `PIVOT` clause. Fix the list of columns in advance: a pivot whose columns depend on the data changes the table schema whenever a new value appears.'),
            three_ways(10, 'Median per group without a median function', 'The median latency per service. SQLite has no median or percentile function, so compute it from row numbers.',
                       {'latencies': (('service', 'ms'), [('api', 10), ('api', 30), ('api', 20), ('api', 40), ('db', 5), ('db', 7), ('db', 100), ('cache', 1)])},
                       '''
                       import statistics
                       from collections import defaultdict
                       by_service = defaultdict(list)
                       for service, ms in latencies:
                           by_service[service].append(ms)
                       result = [(s, float(statistics.median(v))) for s, v in sorted(by_service.items())]
                       for row in result:
                           print(row)
                       ''',
                       '''
                       WITH ranked AS (
                         SELECT service, ms,
                                ROW_NUMBER() OVER (PARTITION BY service ORDER BY ms) AS rn,
                                COUNT(*) OVER (PARTITION BY service) AS n
                         FROM latencies)
                       SELECT service, AVG(ms) AS median_ms
                       FROM ranked
                       WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
                       GROUP BY service
                       ORDER BY service;
                       ''',
                       '''
                       from pyspark.sql import functions as F
                       exact = latencies.groupBy("service").agg(F.median("ms").alias("median_ms"))                # Spark 3.4+
                       approx = latencies.groupBy("service").agg(F.percentile_approx("ms", 0.5).alias("median_ms"))
                       ''',
                       'the row-number method is portable and exact: with n rows it averages rows (n+1)/2 and (n+2)/2 using integer division, which are the same row when n is odd. On big data prefer an approximate percentile (mergeable, no full sort per group) and say so in the report.'),
        ),
    ]
