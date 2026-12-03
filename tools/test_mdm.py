from pyspark.sql import SparkSession
spark = (SparkSession.builder.master('local[1]').config('spark.ui.enabled','false').config('spark.ui.showConsoleProgress','false').getOrCreate())
spark.sparkContext.setLogLevel('OFF')
spark.createDataFrame([
 ('CRM', 'CRM-1', 'Asha Rao',   'asha.rao@mail.com',    '+91 98450 12345', 'Pune',   '2026-01-10'),
 ('WEB', 'WEB-7', 'asha rao',   ' ASHA.RAO@MAIL.COM ',  None,              'Mumbai', '2026-09-01'),
 ('LOY', 'LOY-3', 'A. Rao',     None,                   '98450-12345',     'Mumbai', '2026-05-05'),
 ('CRM', 'CRM-2', 'Ravi Kumar', 'ravi@mail.com',        '9000000001',      'Delhi',  '2026-02-01'),
 ('WEB', 'WEB-9', 'Ravi Kumarr','ravi.k@other.com',     '9000000002',      'Delhi',  '2026-08-01'),
], 'source string, source_id string, name string, email string, phone string, city string, updated_at string').createOrReplaceTempView('customer_sources')

STD = '''
CREATE OR REPLACE TEMP VIEW std AS
SELECT *,
       NULLIF(LOWER(TRIM(email)), '')                         AS email_n,
       RIGHT(REGEXP_REPLACE(phone, '[^0-9]', ''), 10)         AS phone_n,
       CASE source WHEN 'CRM' THEN 1 WHEN 'LOY' THEN 2 ELSE 3 END AS trust
FROM customer_sources'''
MATCH = '''
CREATE OR REPLACE TEMP VIEW matched AS
WITH pass1 AS (
  SELECT *, MIN(source_id) OVER (PARTITION BY COALESCE(email_n, source_id)) AS g1
  FROM std),
pass2 AS (
  SELECT *, MIN(g1) OVER (PARTITION BY COALESCE(phone_n, source_id)) AS g2
  FROM pass1)
SELECT *, MIN(g2) OVER (PARTITION BY g1) AS master_id
FROM pass2'''
XREF = '''SELECT master_id, source, source_id FROM matched ORDER BY master_id, source_id'''
GOLDEN = '''
SELECT master_id,
       MIN_BY(name, trust)                                          AS name,
       MAX_BY(email_n, CASE WHEN email_n IS NOT NULL THEN updated_at END) AS email,
       MIN_BY(phone_n, CASE WHEN phone_n IS NOT NULL THEN trust END)      AS phone,
       MAX_BY(city, updated_at)                                     AS city,
       COUNT(*)                                                     AS source_records
FROM matched
GROUP BY master_id
ORDER BY master_id'''
REVIEW = '''
SELECT a.master_id AS record_a, b.master_id AS record_b, a.name AS name_a, b.name AS name_b,
       LEVENSHTEIN(LOWER(a.name), LOWER(b.name)) AS name_distance
FROM matched a JOIN matched b
  ON a.master_id < b.master_id AND a.city = b.city
WHERE LEVENSHTEIN(LOWER(a.name), LOWER(b.name)) <= 2'''
spark.sql(STD); spark.sql(MATCH)
spark.sql('SELECT source_id, email_n, phone_n, g1, g2, master_id FROM matched ORDER BY source_id').show()
spark.sql(XREF).show(); spark.sql(GOLDEN).show(truncate=False); spark.sql(REVIEW).show()
spark.stop()
