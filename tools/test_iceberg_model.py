"""Modelling layers on Iceberg: Data Vault hub and satellite in silver, star schema in gold with an SCD2 point-in-time
key lookup, a grain test, and a roll-up to the ultimate parent read through an EOD tag."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession
W = Path(__file__).parent / 'icebergmodel'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
spark = (SparkSession.builder.master('local[1]')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.jars.packages', 'org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.6.1')
         .config('spark.sql.extensions', 'org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions')
         .config('spark.sql.catalog.risk', 'org.apache.iceberg.spark.SparkCatalog')
         .config('spark.sql.catalog.risk.type', 'hadoop')
         .config('spark.sql.catalog.risk.warehouse', (W / 'warehouse').resolve().as_posix())
         .getOrCreate())
spark.sparkContext.setLogLevel('OFF')
q = lambda s: spark.sql(s)
for ns in ('bronze', 'silver', 'gold'):
    q(f'CREATE NAMESPACE IF NOT EXISTS risk.{ns}')

# ---------------------------------------------------------------- bronze: counterparty records from two sources
spark.createDataFrame([
    ('MUREX',  'MX-77',  'LEI-ACME-UK', 'Acme Bank UK Ltd',  'A',   '2026-01-01 00:00:00'),
    ('LOANS',  'LN-501', 'LEI-ACME-UK', 'ACME BANK UK LTD',  'A',   '2026-01-01 00:00:00'),
    ('MUREX',  'MX-77',  'LEI-ACME-UK', 'Acme Bank UK Ltd',  'BBB', '2026-11-03 00:00:00'),
    ('MUREX',  'MX-90',  'LEI-ACME-DE', 'Acme Bank GmbH',    'A',   '2026-01-01 00:00:00'),
], 'source string, source_id string, lei string, name string, rating string, load_ts string') \
    .selectExpr('*', 'CAST(load_ts AS TIMESTAMP) AS load_dts').drop('load_ts').createOrReplaceTempView('bronze_counterparty')

# ---------------------------------------------------------------- silver option: Data Vault hub + satellite
q('''CREATE TABLE risk.silver.hub_counterparty (
  counterparty_hk STRING, lei STRING, load_dts TIMESTAMP, record_source STRING) USING iceberg''')
q('''CREATE TABLE risk.silver.sat_counterparty_details (
  counterparty_hk STRING, load_dts TIMESTAMP, hash_diff STRING,
  name STRING, rating STRING, record_source STRING) USING iceberg''')
q('''
INSERT INTO risk.silver.hub_counterparty
SELECT sha2(lei, 256), lei, MIN(load_dts), MIN_BY(source, load_dts)
FROM bronze_counterparty b
WHERE NOT EXISTS (SELECT 1 FROM risk.silver.hub_counterparty h WHERE h.lei = b.lei)
GROUP BY lei''')
q('''
INSERT INTO risk.silver.sat_counterparty_details
SELECT counterparty_hk, load_dts, hash_diff, name, rating, record_source FROM (
  SELECT sha2(lei, 256) AS counterparty_hk, load_dts,
         sha2(concat_ws('|', upper(name), rating), 256) AS hash_diff,
         name, rating, source AS record_source,
         LAG(sha2(concat_ws('|', upper(name), rating), 256))
           OVER (PARTITION BY lei ORDER BY load_dts, source) AS prev_hash
  FROM bronze_counterparty)
WHERE prev_hash IS NULL OR prev_hash <> hash_diff''')
print('hub rows:', q('SELECT COUNT(*) FROM risk.silver.hub_counterparty').first()[0],
      '| satellite rows:', q('SELECT COUNT(*) FROM risk.silver.sat_counterparty_details').first()[0])
q('''SELECT h.lei, s.rating, s.load_dts, s.record_source
FROM risk.silver.hub_counterparty h JOIN risk.silver.sat_counterparty_details s USING (counterparty_hk)
ORDER BY h.lei, s.load_dts''').show(truncate=False)

# ---------------------------------------------------------------- gold: dimensions
q('''CREATE TABLE risk.gold.dim_counterparty (
  counterparty_sk BIGINT, lei STRING, name STRING, rating STRING,
  ultimate_parent_lei STRING, valid_from DATE, valid_to DATE, is_current BOOLEAN) USING iceberg''')
q('''INSERT INTO risk.gold.dim_counterparty VALUES
 (1, 'LEI-ACME-UK', 'Acme Bank UK Ltd', 'A',   'LEI-ACME-GRP', DATE'2026-01-01', DATE'2026-11-02', false),
 (2, 'LEI-ACME-UK', 'Acme Bank UK Ltd', 'BBB', 'LEI-ACME-GRP', DATE'2026-11-03', DATE'9999-12-31', true),
 (3, 'LEI-ACME-DE', 'Acme Bank GmbH',   'A',   'LEI-ACME-GRP', DATE'2026-01-01', DATE'9999-12-31', true)''')
q('''CREATE TABLE risk.gold.dim_book (book_sk BIGINT, book STRING, desk STRING, legal_entity STRING) USING iceberg''')
q('''INSERT INTO risk.gold.dim_book VALUES (10, 'FX-LDN', 'FX', 'Bank PLC'), (20, 'RATES', 'Rates', 'Bank PLC')''')

# ---------------------------------------------------------------- gold: fact at a declared grain
q('''CREATE TABLE risk.gold.fact_position_eod (
  business_date DATE, position_id STRING, counterparty_sk BIGINT, book_sk BIGINT,
  currency STRING, notional DECIMAL(18,2), market_value DECIMAL(18,2))
USING iceberg PARTITIONED BY (days(business_date))
COMMENT 'Grain: one row per position per business date' ''')
spark.createDataFrame([
    ('2026-11-02', 'P1', 'LEI-ACME-UK', 'FX-LDN', 'USD', 1000000.0, 12000.0),
    ('2026-11-02', 'P2', 'LEI-ACME-DE', 'RATES',  'EUR', 2500000.0, -8000.0),
    ('2026-11-03', 'P1', 'LEI-ACME-UK', 'FX-LDN', 'USD', 1000000.0, 15000.0),
    ('2026-11-03', 'P2', 'LEI-ACME-DE', 'RATES',  'EUR', 2500000.0, -6000.0),
    ('2026-11-03', 'P3', 'LEI-ACME-UK', 'RATES',  'GBP',  750000.0,  4000.0),
], 'business_date string, position_id string, lei string, book string, currency string, notional double, market_value double') \
    .selectExpr('CAST(business_date AS DATE) business_date', 'position_id', 'lei', 'book', 'currency',
                'CAST(notional AS DECIMAL(18,2)) notional', 'CAST(market_value AS DECIMAL(18,2)) market_value') \
    .createOrReplaceTempView('silver_positions')
q('''
INSERT INTO risk.gold.fact_position_eod
SELECT p.business_date, p.position_id, c.counterparty_sk, b.book_sk,
       p.currency, p.notional, p.market_value
FROM silver_positions p
JOIN risk.gold.dim_counterparty c
  ON  c.lei = p.lei
  AND p.business_date BETWEEN c.valid_from AND c.valid_to     -- version valid on the business date
JOIN risk.gold.dim_book b ON b.book = p.book''')
q("ALTER TABLE risk.gold.fact_position_eod CREATE TAG `eod_2026_11_03`")

print('== grain test: duplicates on (business_date, position_id)')
print(q('''SELECT COUNT(*) FROM (SELECT business_date, position_id FROM risk.gold.fact_position_eod
          GROUP BY 1, 2 HAVING COUNT(*) > 1)''').first()[0])
print('== P1 rating used on each business date')
q('''SELECT f.business_date, f.position_id, c.counterparty_sk, c.rating
FROM risk.gold.fact_position_eod f JOIN risk.gold.dim_counterparty c USING (counterparty_sk)
WHERE f.position_id = 'P1' ORDER BY 1''').show()
print('== exposure by ultimate parent and desk, read through the EOD tag')
q('''
SELECT c.ultimate_parent_lei, b.desk,
       SUM(f.notional)     AS notional,
       SUM(f.market_value) AS market_value
FROM risk.gold.fact_position_eod VERSION AS OF 'eod_2026_11_03' f
JOIN risk.gold.dim_counterparty c ON f.counterparty_sk = c.counterparty_sk
JOIN risk.gold.dim_book b         ON f.book_sk = b.book_sk
WHERE f.business_date = DATE'2026-11-03'
GROUP BY c.ultimate_parent_lei, b.desk
ORDER BY b.desk''').show()
spark.stop()
