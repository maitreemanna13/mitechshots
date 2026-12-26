# Databricks notebook source
# MAGIC %md
# MAGIC # Auto Loader into a bronze table
# MAGIC
# MAGIC Ingest new files incrementally with Auto Loader and an availableNow trigger, then run again to see only new files processed.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Write batch 1 files with the generator cell.
# MAGIC - Start the Auto Loader stream with availableNow; it stops when done.
# MAGIC - Write batch 2 and run the same stream again.
# MAGIC - Compare counts after each run.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generate a batch of JSON files

# COMMAND ----------

import json, random
def write_batch(n):
    rows = [{"tx_id": n * 1000 + i, "account_id": random.randint(1, 50), "amount": round(random.uniform(1, 900), 2), "channel": random.choice(["card", "upi", "branch"])} for i in range(200)]
    dbutils.fs.put(f"/Volumes/workspace/bank_lab/landing/tx_json/batch-{n}.json", "\n".join(json.dumps(r) for r in rows), True)
write_batch(1)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Run Auto Loader

# COMMAND ----------

from pyspark.sql.functions import col
base = "/Volumes/workspace/bank_lab/landing"
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", f"{base}/_chk/tx_bronze/schema")
   .load(f"{base}/tx_json/")
   .withColumn("_file", col("_metadata.file_path"))
   .writeStream
   .option("checkpointLocation", f"{base}/_chk/tx_bronze")
   .trigger(availableNow=True)
   .toTable("workspace.bank_lab.tx_bronze")
   .awaitTermination())
print(spark.table("workspace.bank_lab.tx_bronze").count())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.tx_bronze;` and remove `/Volumes/workspace/bank_lab/landing/_chk/tx_bronze` with `dbutils.fs.rm(..., True)`.
