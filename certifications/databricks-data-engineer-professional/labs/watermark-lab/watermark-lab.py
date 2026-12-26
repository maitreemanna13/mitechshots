# Databricks notebook source
# MAGIC %md
# MAGIC # Watermarks and late events
# MAGIC
# MAGIC Aggregate authorisations in 10-minute windows with a 15-minute watermark, then add on-time and very late events and see which are counted.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create auth_stream with events at 09:00–09:25.
# MAGIC - Run the windowed aggregation (availableNow, append mode).
# MAGIC - Append events at 10:30 (watermark moves to 10:15) and run again: earlier windows are emitted.
# MAGIC - Append an event at 09:05 (now very late) and run again: it is dropped.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Step 1 data

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.auth_stream (card_id INT, amount DOUBLE, event_time TIMESTAMP);
# MAGIC INSERT INTO bank_lab.auth_stream VALUES (1, 10, '2026-12-01 09:01:00'), (2, 20, '2026-12-01 09:04:00'), (1, 30, '2026-12-01 09:12:00'), (3, 40, '2026-12-01 09:24:00');

# COMMAND ----------

# MAGIC %md
# MAGIC ### Windowed aggregation

# COMMAND ----------

from pyspark.sql import functions as F
def run():
    (spark.readStream.table("workspace.bank_lab.auth_stream")
       .withWatermark("event_time", "15 minutes")
       .groupBy(F.window("event_time", "10 minutes"))
       .agg(F.count("*").alias("auths"), F.sum("amount").alias("total"))
       .writeStream.outputMode("append")
       .option("checkpointLocation", "/Volumes/workspace/bank_lab/landing/_chk/auth_windows")
       .trigger(availableNow=True).toTable("workspace.bank_lab.auth_windows").awaitTermination())
run()

# COMMAND ----------

# MAGIC %md
# MAGIC ### Step 2 and step 3 data (run the Python cell after each)

# COMMAND ----------

# MAGIC %sql
# MAGIC INSERT INTO bank_lab.auth_stream VALUES (4, 50, '2026-12-01 10:30:00');
# MAGIC -- run(), then:
# MAGIC INSERT INTO bank_lab.auth_stream VALUES (5, 99, '2026-12-01 09:05:00');
# MAGIC -- run() again

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop auth_stream and auth_windows and remove the checkpoint folder.
