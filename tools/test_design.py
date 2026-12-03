"""Tests for the design-question examples: a metadata-driven ingestion loop, a version-guarded idempotent MERGE,
and a source-to-target reconciliation."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'designtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
     .config('spark.sql.warehouse.dir', (W / 'wh').resolve().as_posix()))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')

# ---------------------------------------------------------------- source systems (stand-ins)
spark.createDataFrame([(1, 'Asha', '2026-11-01 10:00:00'), (2, 'Ravi', '2026-11-01 11:00:00')],
                      'customer_id int, name string, updated_at string').createOrReplaceTempView('src_crm_customer')
spark.createDataFrame([(10, 1, 120.0, '2026-11-01 09:00:00'), (11, 2, 80.0, '2026-11-02 09:00:00')],
                      'order_id int, customer_id int, amount double, updated_at string').createOrReplaceTempView('src_erp_orders')
spark.createDataFrame([('IN', 'India'), ('US', 'United States')], 'code string, name string').createOrReplaceTempView('src_ref_country')

# ---------------------------------------------------------------- 1. metadata-driven ingestion
spark.sql('CREATE TABLE ingest_config (source STRING, source_object STRING, target STRING, load_type STRING, '
          'keys STRING, watermark_col STRING, active BOOLEAN) USING DELTA')
spark.sql('''INSERT INTO ingest_config VALUES
 ('crm', 'src_crm_customer', 'bronze_crm_customer', 'incremental', 'customer_id', 'updated_at', true),
 ('erp', 'src_erp_orders',   'bronze_erp_orders',   'incremental', 'order_id',    'updated_at', true),
 ('ref', 'src_ref_country',  'bronze_ref_country',  'full',        'code',        NULL,         true)''')
spark.sql('CREATE TABLE ingest_watermark (target STRING, last_value STRING) USING DELTA')

def ingest(cfg):
    """One generic loader for every source; behaviour comes from the config row."""
    df = spark.table(cfg.source_object)
    if cfg.load_type == 'incremental':
        wm = spark.sql(f"SELECT MAX(last_value) FROM ingest_watermark WHERE target = '{cfg.target}'").first()[0]
        if wm:
            df = df.filter(F.col(cfg.watermark_col) > wm)
    df = df.withColumn('_source', F.lit(cfg.source)).withColumn('_loaded_at', F.current_timestamp())
    n = df.count()
    if not spark.catalog.tableExists(cfg.target) or cfg.load_type == 'full':
        df.write.format('delta').mode('overwrite').saveAsTable(cfg.target)
    else:
        df.createOrReplaceTempView('incoming')
        on = ' AND '.join(f't.{k} = s.{k}' for k in cfg.keys.split(','))
        spark.sql(f'MERGE INTO {cfg.target} t USING incoming s ON {on} '
                  'WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *')
    if cfg.load_type == 'incremental' and n:
        new_wm = df.agg(F.max(cfg.watermark_col)).first()[0]
        spark.sql(f"DELETE FROM ingest_watermark WHERE target = '{cfg.target}'")
        spark.sql(f"INSERT INTO ingest_watermark VALUES ('{cfg.target}', '{new_wm}')")
    return n

def run_all(label):
    loaded = {c.target: ingest(c) for c in spark.table('ingest_config').filter('active').collect()}
    print(label, loaded)

run_all('run 1:')
run_all('run 2 (no changes):')
spark.createDataFrame([(2, 'Ravi K', '2026-11-03 08:00:00'), (3, 'Meera', '2026-11-03 09:00:00')],
                      'customer_id int, name string, updated_at string') \
    .union(spark.table('src_crm_customer')).createOrReplaceTempView('src_crm_customer_v2')
spark.table('src_crm_customer_v2').filter("NOT (customer_id = 2 AND name = 'Ravi')").createOrReplaceTempView('src_crm_customer')
run_all('run 3 (1 changed, 1 new):')
spark.sql('SELECT customer_id, name, updated_at FROM bronze_crm_customer ORDER BY customer_id').show()

# ---------------------------------------------------------------- 2. version-guarded idempotent MERGE (out-of-order events)
spark.sql('CREATE TABLE account_balance (account_id STRING, balance DECIMAL(18,2), version BIGINT) USING DELTA')
def apply_events(rows):
    spark.createDataFrame(rows, 'account_id string, balance decimal(18,2), version bigint').createOrReplaceTempView('events')
    spark.sql('''
MERGE INTO account_balance t
USING (
  SELECT account_id, balance, version FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY version DESC) AS rn
    FROM events) WHERE rn = 1          -- latest event per key within the batch
) s
ON t.account_id = s.account_id
WHEN MATCHED AND s.version > t.version THEN UPDATE SET *   -- older or repeated events change nothing
WHEN NOT MATCHED THEN INSERT *''')
from decimal import Decimal as D
apply_events([('A1', D('100.00'), 1), ('A1', D('150.00'), 2)])
apply_events([('A1', D('120.00'), 3)])
apply_events([('A1', D('150.00'), 2)])              # late, out-of-order duplicate of version 2
apply_events([('A1', D('120.00'), 3)])              # replay of version 3
print('balance after out-of-order and replayed events:', spark.sql('SELECT balance, version FROM account_balance').first())

# ---------------------------------------------------------------- 3. reconciliation: counts, sums and row hashes
spark.createDataFrame([(10, 1, 120.0), (11, 2, 80.0), (12, 3, 55.5), (13, 3, 10.0)],
                      'order_id int, customer_id int, amount double').createOrReplaceTempView('source_orders')
spark.createDataFrame([(10, 1, 120.0), (11, 2, 85.0), (12, 3, 55.5), (14, 4, 7.0)],
                      'order_id int, customer_id int, amount double').createOrReplaceTempView('target_orders')
spark.sql('''
SELECT 'source' AS side, COUNT(*) AS row_count, SUM(amount) AS total_amount FROM source_orders
UNION ALL
SELECT 'target', COUNT(*), SUM(amount) FROM target_orders''').show()
spark.sql('''
WITH s AS (SELECT order_id, sha2(concat_ws('|', customer_id, amount), 256) AS h FROM source_orders),
     t AS (SELECT order_id, sha2(concat_ws('|', customer_id, amount), 256) AS h FROM target_orders)
SELECT COALESCE(s.order_id, t.order_id) AS order_id,
       CASE WHEN t.order_id IS NULL THEN 'missing in target'
            WHEN s.order_id IS NULL THEN 'extra in target'
            ELSE 'values differ' END AS issue
FROM s FULL OUTER JOIN t ON s.order_id = t.order_id
WHERE s.h IS DISTINCT FROM t.h
ORDER BY order_id''').show()
spark.stop()
