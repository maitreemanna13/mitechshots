"""Tests every code example in the modelling-challenges and fact-to-fact join sections."""
import time
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false')
         .config('spark.ui.showConsoleProgress', 'false').config('spark.sql.shuffle.partitions', '8').getOrCreate())
spark.sparkContext.setLogLevel('OFF')

# ------------------------------------------------------------------ 1. the fan-out trap
sales = spark.createDataFrame([
    ('L1', 'O1', 'C1', '2026-11-01', 100.0), ('L2', 'O1', 'C1', '2026-11-01', 50.0),
    ('L3', 'O2', 'C1', '2026-11-02', 30.0), ('L4', 'O3', 'C2', '2026-11-02', 80.0),
], 'order_line_id string, order_id string, customer_id string, sale_date string, sales_amount double')
returns = spark.createDataFrame([
    ('R1', 'L1', 'C1', '2026-11-05', 40.0), ('R2', 'L3', 'C1', '2026-11-06', 30.0),
], 'return_id string, order_line_id string, customer_id string, return_date string, return_amount double')
sales.createOrReplaceTempView('fact_sales'); returns.createOrReplaceTempView('fact_returns')

print('== naive join on customer_id')
spark.sql('''
SELECT s.customer_id,
       COUNT(*)             AS joined_rows,
       SUM(s.sales_amount)  AS total_sales,
       SUM(r.return_amount) AS total_returns
FROM fact_sales s
JOIN fact_returns r ON s.customer_id = r.customer_id
GROUP BY s.customer_id''').show()

print('== drill-across')
spark.sql('''
WITH s AS (SELECT customer_id, SUM(sales_amount) AS total_sales
           FROM fact_sales GROUP BY customer_id),
     r AS (SELECT customer_id, SUM(return_amount) AS total_returns
           FROM fact_returns GROUP BY customer_id)
SELECT COALESCE(s.customer_id, r.customer_id) AS customer_id,
       COALESCE(s.total_sales, 0)             AS total_sales,
       COALESCE(r.total_returns, 0)           AS total_returns
FROM s FULL OUTER JOIN r ON s.customer_id = r.customer_id
ORDER BY customer_id''').show()

print('== union all, then aggregate')
spark.sql('''
SELECT customer_id,
       SUM(sales_amount)  AS total_sales,
       SUM(return_amount) AS total_returns
FROM (
  SELECT customer_id, sales_amount, 0 AS return_amount FROM fact_sales
  UNION ALL
  SELECT customer_id, 0, return_amount FROM fact_returns
) t
GROUP BY customer_id
ORDER BY customer_id''').show()

print('== line-level join on the shared key')
spark.sql('''
SELECT s.order_line_id, s.sales_amount,
       COALESCE(r.returned, 0)                  AS returned,
       s.sales_amount - COALESCE(r.returned, 0) AS net_amount
FROM fact_sales s
LEFT JOIN (SELECT order_line_id, SUM(return_amount) AS returned
           FROM fact_returns GROUP BY order_line_id) r
  ON s.order_line_id = r.order_line_id
ORDER BY s.order_line_id''').show()

# ------------------------------------------------------------------ 2. scale: estimate before joining
N_CUST, S_PER, R_PER = 1000, 300, 30
big_s = (spark.range(N_CUST * S_PER)
         .select((F.col('id') % N_CUST).cast('string').alias('customer_id'), (F.rand(1) * 100).alias('sales_amount')))
big_r = (spark.range(N_CUST * R_PER)
         .select((F.col('id') % N_CUST).cast('string').alias('customer_id'), (F.rand(2) * 20).alias('return_amount')))
big_s.cache().count(); big_r.cache().count()
big_s.createOrReplaceTempView('big_sales'); big_r.createOrReplaceTempView('big_returns')
print('inputs', big_s.count(), big_r.count())

print('== estimate the join size')
spark.sql('''
SELECT SUM(s.n * r.n) AS rows_the_join_will_produce,
       MAX(s.n * r.n) AS rows_from_worst_key
FROM (SELECT customer_id, COUNT(*) AS n FROM big_sales   GROUP BY customer_id) s
JOIN (SELECT customer_id, COUNT(*) AS n FROM big_returns GROUP BY customer_id) r
  ON s.customer_id = r.customer_id''').show()

t = time.time()
naive = spark.sql('SELECT COUNT(*) c, SUM(s.sales_amount) ss FROM big_sales s JOIN big_returns r ON s.customer_id = r.customer_id').collect()[0]
t_naive = time.time() - t
true_sales = big_s.agg(F.sum('sales_amount')).collect()[0][0]
t = time.time()
da = spark.sql('''
WITH s AS (SELECT customer_id, SUM(sales_amount) total_sales FROM big_sales GROUP BY customer_id),
     r AS (SELECT customer_id, SUM(return_amount) total_returns FROM big_returns GROUP BY customer_id)
SELECT COUNT(*) c, SUM(total_sales) ss FROM s FULL OUTER JOIN r ON s.customer_id = r.customer_id''').collect()[0]
t_da = time.time() - t
print(f'naive: rows={naive.c:,} sales={naive.ss:,.0f} ({naive.ss / true_sales:.0f}x true) time={t_naive:.1f}s')
print(f'drill: rows={da.c:,} sales={da.ss:,.0f} true={true_sales:,.0f} time={t_da:.1f}s')

print('== physical plan of a big fact-to-fact join (broadcast off)')
spark.conf.set('spark.sql.autoBroadcastJoinThreshold', '-1')
plan = spark.sql('SELECT * FROM big_sales s JOIN big_returns r ON s.customer_id = r.customer_id')._jdf.queryExecution().executedPlan().toString()
print([w for w in ['SortMergeJoin', 'Exchange hashpartitioning', 'Sort ['] if w in plan])

# ------------------------------------------------------------------ 3. salting a hot key
spark.conf.set('spark.sql.autoBroadcastJoinThreshold', '-1')
hot = (spark.range(200000).select(F.when(F.col('id') < 150000, F.lit('C0')).otherwise((F.col('id') % 500).cast('string')).alias('customer_id'),
                                   F.lit(1.0).alias('sales_amount')))
cust_ret = spark.sql('SELECT customer_id, SUM(return_amount) AS total_returns FROM fact_returns GROUP BY customer_id') \
    .union(spark.createDataFrame([('C0', 5.0)], 'customer_id string, total_returns double'))
SALT = 16
salted_fact = hot.withColumn('salt', (F.rand(7) * SALT).cast('int'))
salted_dim = cust_ret.crossJoin(spark.range(SALT).withColumnRenamed('id', 'salt'))
j1 = salted_fact.join(salted_dim, ['customer_id', 'salt']).agg(F.count('*'), F.sum('total_returns')).collect()[0]
j0 = hot.join(cust_ret, 'customer_id').agg(F.count('*'), F.sum('total_returns')).collect()[0]
print('salted equals plain:', tuple(j1) == tuple(j0), tuple(j1))
print('salted partition sizes for C0:',
      sorted(r[1] for r in salted_fact.filter("customer_id='C0'").groupBy('salt').count().collect())[:3], '...')

# ------------------------------------------------------------------ 4. late-arriving dimension: inferred member
dim_customer = spark.createDataFrame([(1, 'C1', 'Asha', False), (2, 'C2', 'Ravi', False)],
                                     'customer_sk int, customer_id string, name string, is_inferred boolean')
fact_in = spark.createDataFrame([('O10', 'C1', 50.0), ('O11', 'C9', 70.0)], 'order_id string, customer_id string, amount double')
dim_customer.createOrReplaceTempView('dim_customer'); fact_in.createOrReplaceTempView('staged_orders')
inferred = spark.sql('''
SELECT (SELECT MAX(customer_sk) FROM dim_customer)
         + ROW_NUMBER() OVER (ORDER BY o.customer_id) AS customer_sk,
       o.customer_id, 'Unknown (pending)' AS name, true AS is_inferred
FROM (SELECT DISTINCT customer_id FROM staged_orders) o
LEFT ANTI JOIN dim_customer d ON o.customer_id = d.customer_id''')
dim2 = dim_customer.unionByName(inferred); dim2.createOrReplaceTempView('dim_customer')
print('== dimension after inferred members'); dim2.show()
spark.sql('''SELECT o.order_id, d.customer_sk, o.amount FROM staged_orders o
JOIN dim_customer d ON o.customer_id = d.customer_id ORDER BY o.order_id''').show()

# ------------------------------------------------------------------ 5. SCD2 point-in-time join
scd = spark.createDataFrame([
    (1, 'C1', 'Pune',   '2025-01-01', '2026-06-30'),
    (2, 'C1', 'Mumbai', '2026-07-01', '9999-12-31'),
], 'customer_sk int, customer_id string, city string, valid_from string, valid_to string')
orders = spark.createDataFrame([('O1', 'C1', '2026-03-10', 100.0), ('O2', 'C1', '2026-08-15', 60.0)],
                               'order_id string, customer_id string, order_date string, amount double')
scd.createOrReplaceTempView('dim_customer_scd2'); orders.createOrReplaceTempView('orders')
print('== wrong: join on business key only')
spark.sql('''SELECT o.order_id, d.city, o.amount FROM orders o
JOIN dim_customer_scd2 d ON o.customer_id = d.customer_id ORDER BY 1, 2''').show()
print('== right: version valid on the order date')
spark.sql('''
SELECT o.order_id, d.customer_sk, d.city, o.amount
FROM orders o
JOIN dim_customer_scd2 d
  ON  o.customer_id = d.customer_id
  AND o.order_date BETWEEN d.valid_from AND d.valid_to
ORDER BY o.order_id''').show()
spark.stop()
