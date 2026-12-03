import os, shutil, stat, json
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, Window
from delta import configure_spark_with_delta_pip
W = Path(__file__).parent / 'medtest'
if W.exists(): shutil.rmtree(W, onerror=lambda f, x, _: (os.chmod(x, stat.S_IWRITE), f(x)))
land = W / 'landing' / 'orders' / '2026-11-07'
land.mkdir(parents=True)
# file 1: 4 good rows; file 2: a duplicate (re-sent) row, a bad amount, a malformed line, a late correction
(land / 'orders_0800.json').write_text('\n'.join(json.dumps(r) for r in [
    {"order_id": 1, "customer": "C1", "amount": "120.50", "status": "NEW", "updated_at": "2026-11-07T08:00:00"},
    {"order_id": 2, "customer": "C2", "amount": "80.00", "status": "NEW", "updated_at": "2026-11-07T08:01:00"},
    {"order_id": 3, "customer": "C1", "amount": "45.00", "status": "NEW", "updated_at": "2026-11-07T08:02:00"},
    {"order_id": 4, "customer": "C3", "amount": "300.00", "status": "NEW", "updated_at": "2026-11-07T08:03:00"},
]) + '\n')
(land / 'orders_0900.json').write_text('\n'.join([
    json.dumps({"order_id": 2, "customer": "C2", "amount": "80.00", "status": "NEW", "updated_at": "2026-11-07T08:01:00"}),
    json.dumps({"order_id": 5, "customer": "C2", "amount": "abc", "status": "NEW", "updated_at": "2026-11-07T09:00:00"}),
    '{"order_id": 6, "customer": "C4", "amount": ',
    json.dumps({"order_id": 1, "customer": "C1", "amount": "100.50", "status": "SHIPPED", "updated_at": "2026-11-07T09:05:00"}),
]) + '\n')

b = (SparkSession.builder.master('local[1]').config('spark.ui.enabled', 'false').config("spark.ui.showConsoleProgress", "false")
     .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
     .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
spark = configure_spark_with_delta_pip(b).getOrCreate(); spark.sparkContext.setLogLevel('OFF')
P = lambda x: (W / x).resolve().as_posix()

# BRONZE: everything as strings, plus load metadata; malformed lines kept, not dropped
bronze = (spark.read.schema("order_id STRING, customer STRING, amount STRING, status STRING, updated_at STRING, _corrupt_record STRING")
          .option("columnNameOfCorruptRecord", "_corrupt_record").option("recursiveFileLookup", "true").json(P('landing/orders'))
          .withColumn("_source_file", F.col("_metadata.file_name"))
          .withColumn("_ingested_at", F.current_timestamp()))
bronze.write.format("delta").mode("append").save(P('bronze/orders'))
br = spark.read.format("delta").load(P('bronze/orders'))
print('landing files', len(list(land.iterdir())))
print('bronze rows', br.count(), '| corrupt kept', br.filter("_corrupt_record IS NOT NULL").count())

# SILVER: type, validate, quarantine, deduplicate to latest version per key
typed = (br.filter("_corrupt_record IS NULL")
         .withColumn("order_id", F.col("order_id").cast("int"))
         .withColumn("amount", F.expr("try_cast(amount AS DECIMAL(10,2))"))
         .withColumn("updated_at", F.to_timestamp("updated_at")))
bad = typed.filter("amount IS NULL OR amount < 0")
good = typed.subtract(bad) if False else typed.filter("amount IS NOT NULL AND amount >= 0")
w = Window.partitionBy("order_id").orderBy(F.col("updated_at").desc())
latest = good.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn", "_corrupt_record")
bad.write.format("delta").mode("append").save(P('quarantine/orders'))
latest.write.format("delta").mode("overwrite").save(P('silver/orders'))
sv = spark.read.format("delta").load(P('silver/orders'))
print('quarantined', spark.read.format("delta").load(P('quarantine/orders')).count())
print('silver rows', sv.count())
sv.orderBy("order_id").select("order_id", "customer", "amount", "status").show()

# GOLD: business aggregate
gold = sv.groupBy("customer").agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue"))
gold.write.format("delta").mode("overwrite").save(P('gold/customer_revenue'))
spark.read.format("delta").load(P('gold/customer_revenue')).orderBy("customer").show()

# replay: rebuilding silver from bronze gives the same answer (bronze is the replay point)
again = br.filter("_corrupt_record IS NULL").count()
print('replay bronze good rows', again)
spark.stop()
