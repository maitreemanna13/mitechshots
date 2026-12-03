"""Iceberg tests for the bank risk lakehouse walkthrough: hidden partitioning, MERGE, end-of-day tags, time travel,
metadata tables, changelog view for incremental processing, rollback, partition evolution, and table metadata."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession
W = Path(__file__).parent / 'icebergtest'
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

# ---------------------------------------------------------------- table with hidden partitioning and business metadata
q('CREATE NAMESPACE IF NOT EXISTS risk.silver')
q('''
CREATE TABLE risk.silver.positions (
  position_id    STRING        COMMENT 'Unique position key from the trading system',
  book           STRING        COMMENT 'Trading book',
  counterparty_id STRING       COMMENT 'Golden counterparty ID from MDM',
  notional       DECIMAL(18,2) COMMENT 'Notional in book currency',
  currency       STRING        COMMENT 'ISO 4217 currency code',
  business_date  DATE          COMMENT 'Risk business date (end-of-day cut-off)',
  updated_at     TIMESTAMP     COMMENT 'Last change time in the source'
) USING iceberg
PARTITIONED BY (days(business_date), bucket(16, counterparty_id))
COMMENT 'Positions by business date, conformed from 12 trading systems'
TBLPROPERTIES (
  'data_owner'             = 'market-risk-data-owner',
  'steward'                = 'risk-data-stewards',
  'classification'         = 'confidential',
  'cde'                    = 'true',
  'source_systems'         = 'murex,calypso,summit',
  'format-version'         = '2',
  'write.merge.mode'       = 'copy-on-write',
  'write.update.mode'      = 'copy-on-write',
  'write.delete.mode'      = 'copy-on-write'
)''')

q('''INSERT INTO risk.silver.positions VALUES
 ('P1','FX-LDN','CP001', 1000000.00,'USD', DATE'2026-11-06', TIMESTAMP'2026-11-06 18:00:00'),
 ('P2','RATES', 'CP002', 2500000.00,'EUR', DATE'2026-11-06', TIMESTAMP'2026-11-06 18:05:00'),
 ('P3','FX-LDN','CP003',  750000.00,'GBP', DATE'2026-11-06', TIMESTAMP'2026-11-06 18:10:00')''')
q("ALTER TABLE risk.silver.positions CREATE TAG `eod_2026_11_06`")

# next day: one position amended, one new, via MERGE
spark.createDataFrame([
    ('P1', 'FX-LDN', 'CP001', 1200000.00, 'USD', '2026-11-06', '2026-11-07 09:00:00'),
    ('P4', 'CREDIT', 'CP004', 500000.00, 'USD', '2026-11-07', '2026-11-07 17:00:00'),
], 'position_id string, book string, counterparty_id string, notional double, currency string, business_date string, updated_at string') \
    .selectExpr('position_id', 'book', 'counterparty_id', 'CAST(notional AS DECIMAL(18,2)) notional', 'currency',
                'CAST(business_date AS DATE) business_date', 'CAST(updated_at AS TIMESTAMP) updated_at') \
    .createOrReplaceTempView('staged_positions')
q('''
MERGE INTO risk.silver.positions t
USING staged_positions s
ON t.position_id = s.position_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *''')
q("ALTER TABLE risk.silver.positions CREATE TAG `eod_2026_11_07`")

print('== current')
q('SELECT position_id, notional, business_date FROM risk.silver.positions ORDER BY position_id').show()
print('== as reported at end of day 2026-11-06 (tag)')
q("SELECT position_id, notional FROM risk.silver.positions VERSION AS OF 'eod_2026_11_06' ORDER BY position_id").show()

print('== metadata tables')
q('SELECT snapshot_id, operation, summary["added-records"] AS added, summary["deleted-records"] AS deleted FROM risk.silver.positions.snapshots ORDER BY committed_at').show(truncate=False)
q('SELECT name, type FROM risk.silver.positions.refs ORDER BY name').show()
q('SELECT partition.business_date_day AS day, partition.counterparty_id_bucket AS bucket, record_count, file_count FROM risk.silver.positions.partitions ORDER BY 1, 2').show()

# ---------------------------------------------------------------- incremental: changelog between the two EOD tags
snap6 = q("SELECT snapshot_id FROM risk.silver.positions.refs WHERE name = 'eod_2026_11_06'").first()[0]
snap7 = q("SELECT snapshot_id FROM risk.silver.positions.refs WHERE name = 'eod_2026_11_07'").first()[0]
q(f'''CALL risk.system.create_changelog_view(
  table => 'risk.silver.positions',
  options => map('start-snapshot-id', '{snap6}', 'end-snapshot-id', '{snap7}'),
  identifier_columns => array('position_id'),
  changelog_view => 'positions_changes')''')
print('== changes between the two end-of-day tags')
q('SELECT position_id, notional, _change_type FROM positions_changes ORDER BY position_id, _change_type').show()

# ---------------------------------------------------------------- rollback after a bad load
good = q('SELECT snapshot_id FROM risk.silver.positions.snapshots ORDER BY committed_at DESC LIMIT 1').first()[0]
q('UPDATE risk.silver.positions SET notional = notional * 1000')
print('after bad load:', [float(r[0]) for r in q('SELECT notional FROM risk.silver.positions ORDER BY position_id').collect()])
q(f"CALL risk.system.rollback_to_snapshot('risk.silver.positions', {good})")
print('after rollback:', [float(r[0]) for r in q('SELECT notional FROM risk.silver.positions ORDER BY position_id').collect()])

# ---------------------------------------------------------------- partition evolution: no rewrite of old data
q('ALTER TABLE risk.silver.positions ADD PARTITION FIELD book')
q("""INSERT INTO risk.silver.positions VALUES
 ('P5','RATES','CP002', 100000.00,'EUR', DATE'2026-11-08', TIMESTAMP'2026-11-08 17:00:00')""")
print('== partition specs used by data files')
q('SELECT spec_id, COUNT(*) AS files FROM risk.silver.positions.files GROUP BY spec_id ORDER BY spec_id').show()
print('query across both specs:', q("SELECT COUNT(*) FROM risk.silver.positions WHERE business_date >= DATE'2026-11-06'").first()[0])

# ---------------------------------------------------------------- business metadata travels with the table
print('== table properties')
props = {r.key: r.value for r in q('SHOW TBLPROPERTIES risk.silver.positions').collect()}
print('PROPS', {k: props[k] for k in ('data_owner', 'steward', 'classification', 'cde', 'source_systems')})
print('comment on notional:', [r.comment for r in q('DESCRIBE TABLE risk.silver.positions').collect() if r.col_name == 'notional'][0])

# ---------------------------------------------------------------- maintenance: compaction and snapshot expiry keep EOD tags
print('snapshots before maintenance:', q('SELECT COUNT(*) FROM risk.silver.positions.snapshots').first()[0])
q("CALL risk.system.rewrite_data_files(table => 'risk.silver.positions', options => map('min-input-files', '2'))").show()
q("""CALL risk.system.expire_snapshots(table => 'risk.silver.positions',
     older_than => TIMESTAMP '2999-01-01 00:00:00', retain_last => 1)""").show()
print('snapshots after expiry:', q('SELECT COUNT(*) FROM risk.silver.positions.snapshots').first()[0])
print('EOD 2026-11-06 still readable:', [(r[0], float(r[1])) for r in q("SELECT position_id, notional FROM risk.silver.positions VERSION AS OF 'eod_2026_11_06' ORDER BY 1").collect()])
spark.stop()
