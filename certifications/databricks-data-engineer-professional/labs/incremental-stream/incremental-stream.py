# Databricks notebook source
# MAGIC %md
# MAGIC # Incremental streaming transformation
# MAGIC
# MAGIC Build a bronze → silver streaming transformation that processes only new rows each run, using a Delta table as the streaming source.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create both tables and append batch 1.
# MAGIC - Run the streaming transformation with availableNow.
# MAGIC - Append batch 2 and run again; only new rows are processed.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Source tables

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.merchants AS SELECT * FROM VALUES (1, 'Grocer', 'food'), (2, 'Rail', 'travel'), (3, 'Cafe', 'food') AS t(merchant_id, name, category);
# MAGIC CREATE OR REPLACE TABLE bank_lab.auth_events (auth_id BIGINT, card_id INT, merchant_id INT, amount DECIMAL(12,2), event_time TIMESTAMP);
# MAGIC INSERT INTO bank_lab.auth_events SELECT id, id % 40, id % 3 + 1, round(rand(11) * 500, 2), timestamp'2026-12-01 09:00:00' + make_interval(0, 0, 0, 0, 0, CAST(id AS INT), 0) FROM range(0, 500);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Streaming transformation

# COMMAND ----------

from pyspark.sql import functions as F
m = spark.table("workspace.bank_lab.merchants")
(spark.readStream.table("workspace.bank_lab.auth_events")
   .filter("amount > 0")
   .join(m, "merchant_id", "left")
   .withColumn("is_large", F.col("amount") > 400)
   .writeStream.option("checkpointLocation", "/Volumes/workspace/bank_lab/landing/_chk/auth_clean")
   .trigger(availableNow=True).toTable("workspace.bank_lab.auth_clean").awaitTermination())
print(spark.table("workspace.bank_lab.auth_clean").count())

# COMMAND ----------

# MAGIC %md
# MAGIC ### Batch 2

# COMMAND ----------

# MAGIC %sql
# MAGIC INSERT INTO bank_lab.auth_events SELECT id, id % 40, id % 3 + 1, round(rand(12) * 500, 2), timestamp'2026-12-01 18:00:00' + make_interval(0, 0, 0, 0, 0, CAST(id AS INT), 0) FROM range(500, 700);

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep auth_events and merchants for the next labs; drop auth_clean at the end.
