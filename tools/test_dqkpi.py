from pyspark.sql import SparkSession
spark = (SparkSession.builder.master('local[1]').config('spark.ui.enabled','false').config('spark.ui.showConsoleProgress','false').getOrCreate())
spark.sparkContext.setLogLevel('OFF')
spark.createDataFrame([
 ('2026-11-07','sales','gold.fact_sales','completeness','customer_id not null', 'critical', 1000000, 999800),
 ('2026-11-07','sales','gold.fact_sales','uniqueness','one row per order line','critical', 1000000, 1000000),
 ('2026-11-07','sales','gold.fact_sales','validity','amount > 0',             'high',     1000000,  998000),
 ('2026-11-07','crm','silver.customer','validity','email format',             'medium',    200000,  190000),
 ('2026-11-07','crm','silver.customer','completeness','phone not null',       'low',       200000,  150000),
], 'run_date string, domain string, table_name string, dimension string, rule string, severity string, rows_checked long, rows_passed long').createOrReplaceTempView('dq_check_results')
spark.createDataFrame([
 ('2026-11-07','gold.fact_sales','07:00','06:42'),('2026-11-06','gold.fact_sales','07:00','07:35'),
 ('2026-11-07','silver.customer','06:00','05:50'),('2026-11-06','silver.customer','06:00','05:55'),
], 'run_date string, table_name string, sla_time string, landed_time string').createOrReplaceTempView('dq_freshness')
spark.createDataFrame([
 ('INC-101','gold.fact_sales','2026-11-03 06:00','2026-11-03 09:00','2026-11-03 13:00','pipeline'),
 ('INC-102','silver.customer','2026-11-05 02:00','2026-11-05 02:30','2026-11-05 04:30','consumer'),
], 'incident_id string, table_name string, started_at string, detected_at string, resolved_at string, found_by string').createOrReplaceTempView('dq_incidents')
q1 = '''
SELECT domain,
       ROUND(100 * SUM(rows_passed) / SUM(rows_checked), 2) AS row_pass_pct,
       ROUND(100 * SUM(w * rows_passed / rows_checked) / SUM(w), 2) AS dq_score
FROM (SELECT *, CASE severity WHEN 'critical' THEN 4 WHEN 'high' THEN 3
                              WHEN 'medium' THEN 2 ELSE 1 END AS w
      FROM dq_check_results WHERE run_date = '2026-11-07') t
GROUP BY domain ORDER BY domain'''
q2 = '''
SELECT table_name,
       ROUND(100 * AVG(CASE WHEN landed_time <= sla_time THEN 1 ELSE 0 END), 1) AS freshness_sla_pct
FROM dq_freshness GROUP BY table_name ORDER BY table_name'''
q3 = '''
SELECT COUNT(*) AS incidents,
       ROUND(AVG((unix_timestamp(detected_at, 'yyyy-MM-dd HH:mm') - unix_timestamp(started_at, 'yyyy-MM-dd HH:mm')) / 3600), 2) AS mttd_hours,
       ROUND(AVG((unix_timestamp(resolved_at, 'yyyy-MM-dd HH:mm') - unix_timestamp(detected_at, 'yyyy-MM-dd HH:mm')) / 3600), 2) AS mttr_hours,
       ROUND(SUM((unix_timestamp(resolved_at, 'yyyy-MM-dd HH:mm') - unix_timestamp(started_at, 'yyyy-MM-dd HH:mm')) / 3600), 2) AS data_downtime_hours,
       ROUND(100 * AVG(CASE WHEN found_by = 'consumer' THEN 1 ELSE 0 END), 0) AS pct_found_by_consumers
FROM dq_incidents'''
for q in (q1,q2,q3): spark.sql(q).show()
spark.stop()
