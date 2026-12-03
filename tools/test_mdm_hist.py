"""SCD Type 2 history for golden records in Delta: an update closes the old version and inserts a new one."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'mdmtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
     .config('spark.sql.warehouse.dir', W.resolve().as_posix()))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')

spark.sql('''CREATE TABLE golden_customer_hist (
  master_id STRING, name STRING, email STRING, city STRING, attr_hash STRING,
  valid_from TIMESTAMP, valid_to TIMESTAMP, is_current BOOLEAN) USING DELTA''')
spark.sql('''INSERT INTO golden_customer_hist VALUES
  ('CRM-1', 'Asha Rao', 'asha.rao@mail.com', 'Pune', sha2('Asha Rao|asha.rao@mail.com|Pune', 256),
   TIMESTAMP'2026-01-10 00:00:00', NULL, true),
  ('CRM-2', 'Ravi Kumar', 'ravi@mail.com', 'Delhi', sha2('Ravi Kumar|ravi@mail.com|Delhi', 256),
   TIMESTAMP'2026-02-01 00:00:00', NULL, true)''')

# today's golden records from the MDM hub: Asha moved, Ravi unchanged, a new customer arrived
spark.createDataFrame([
    ('CRM-1', 'Asha Rao', 'asha.rao@mail.com', 'Mumbai', '2026-09-01 00:00:00'),
    ('CRM-2', 'Ravi Kumar', 'ravi@mail.com', 'Delhi', '2026-09-01 00:00:00'),
    ('CRM-7', 'Meera Iyer', 'meera@mail.com', 'Chennai', '2026-09-01 00:00:00'),
], 'master_id string, name string, email string, city string, changed_at string').createOrReplaceTempView('golden_updates')

SQL = '''
MERGE INTO golden_customer_hist t
USING (
  -- every changed or new record, keyed so it matches its current row
  SELECT u.master_id AS merge_key, u.* FROM golden_updates u
  UNION ALL
  -- changed records again, with a NULL key, so they fall through to INSERT as the new version
  SELECT NULL AS merge_key, u.*
  FROM golden_updates u
  JOIN golden_customer_hist h
    ON h.master_id = u.master_id AND h.is_current
   AND h.attr_hash <> sha2(concat_ws('|', u.name, u.email, u.city), 256)
) s
ON t.master_id = s.merge_key AND t.is_current
WHEN MATCHED AND t.attr_hash <> sha2(concat_ws('|', s.name, s.email, s.city), 256) THEN
  UPDATE SET valid_to = CAST(s.changed_at AS TIMESTAMP), is_current = false
WHEN NOT MATCHED THEN
  INSERT (master_id, name, email, city, attr_hash, valid_from, valid_to, is_current)
  VALUES (s.master_id, s.name, s.email, s.city,
          sha2(concat_ws('|', s.name, s.email, s.city), 256),
          CAST(s.changed_at AS TIMESTAMP), NULL, true)'''
spark.sql(SQL).show()
spark.sql('SELECT master_id, city, valid_from, valid_to, is_current FROM golden_customer_hist ORDER BY master_id, valid_from').show()
# run it again: must change nothing
spark.sql(SQL)
print('rows after re-run:', spark.sql('SELECT COUNT(*) FROM golden_customer_hist').collect()[0][0])
print('city on 2026-05-01:', spark.sql('''SELECT city FROM golden_customer_hist WHERE master_id = 'CRM-1'
  AND TIMESTAMP'2026-05-01' >= valid_from AND (valid_to IS NULL OR TIMESTAMP'2026-05-01' < valid_to)''').collect())
spark.stop()
