"""Tests for the project-walkthrough answers: Change Data Feed for incremental processing,
idempotent writes on retry, and RESTORE after a bad load."""
import os, shutil, stat
from pathlib import Path
from pyspark.sql import SparkSession, functions as F
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'projtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
     .config('spark.sql.warehouse.dir', (W / 'wh').resolve().as_posix()))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')

# ---------------------------------------------------------------- 1. Change Data Feed
spark.sql('''CREATE TABLE silver_orders (order_id INT, customer_id STRING, amount DECIMAL(10,2), status STRING)
USING DELTA TBLPROPERTIES (delta.enableChangeDataFeed = true)''')
spark.sql("INSERT INTO silver_orders VALUES (1,'C1',100.00,'NEW'),(2,'C2',80.00,'NEW'),(3,'C1',45.00,'NEW')")   # v1
spark.sql("UPDATE silver_orders SET status = 'SHIPPED', amount = 90.00 WHERE order_id = 1")                       # v2
spark.sql("DELETE FROM silver_orders WHERE order_id = 3")                                                       # v3
spark.sql("INSERT INTO silver_orders VALUES (4,'C3',300.00,'NEW')")                                              # v4
print('== changes since version 2 (last processed = 1)')
spark.sql('''
SELECT order_id, amount, status, _change_type, _commit_version
FROM table_changes('silver_orders', 2)
ORDER BY _commit_version, order_id, _change_type''').show()

# ---------------------------------------------------------------- 2. idempotent writes on retry
spark.sql('CREATE TABLE gold_daily (day STRING, revenue DECIMAL(10,2)) USING DELTA')
def write_batch(df, batch_id):
    (df.write.format('delta').mode('append')
       .option('txnAppId', 'gold_daily_loader')     # stable id of this writer
       .option('txnVersion', batch_id)              # monotonically increasing batch number
       .saveAsTable('gold_daily'))
day1 = spark.createDataFrame([('2026-11-01', 500.00)], 'day string, revenue double').selectExpr('day', 'CAST(revenue AS DECIMAL(10,2)) revenue')
write_batch(day1, 1)
write_batch(day1, 1)          # retry after a "failure": skipped, no duplicate
day2 = spark.createDataFrame([('2026-11-02', 650.00)], 'day string, revenue double').selectExpr('day', 'CAST(revenue AS DECIMAL(10,2)) revenue')
write_batch(day2, 2)
print('gold_daily rows after a retried batch:', spark.table('gold_daily').count())

# ---------------------------------------------------------------- 3. RESTORE after a bad load
before = spark.sql('DESCRIBE HISTORY silver_orders').agg(F.max('version')).first()[0]
spark.sql("UPDATE silver_orders SET amount = amount * 100")          # bad deployment multiplies every amount
print('after bad load :', [(r.order_id, float(r.amount)) for r in spark.sql('SELECT * FROM silver_orders ORDER BY order_id').collect()])
spark.sql(f'RESTORE TABLE silver_orders TO VERSION AS OF {before}')
print('after RESTORE  :', [(r.order_id, float(r.amount)) for r in spark.sql('SELECT * FROM silver_orders ORDER BY order_id').collect()])
spark.sql('DESCRIBE HISTORY silver_orders').select('version', 'operation').orderBy('version').show()
spark.stop()
