# Databricks notebook source
# MAGIC %md
# MAGIC # Metadata-driven ingestion for many feeds
# MAGIC
# MAGIC Load several file feeds with one parameterised function driven by a configuration table, instead of one notebook per feed.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Generate sample files for the three feeds.
# MAGIC - Create the config table: feed name, path, format, target table.
# MAGIC - Run the generic loader over every config row; each feed gets its own checkpoint.
# MAGIC - Add a fourth feed by inserting a config row only, and run again.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Sample files

# COMMAND ----------

import json
v = "/Volumes/workspace/bank_lab/landing/feeds"
dbutils.fs.put(f"{v}/cards/c1.json", "\n".join(json.dumps({"card_id": i, "account_id": i % 7, "status": "active"}) for i in range(20)), True)
dbutils.fs.put(f"{v}/branches/b1.csv", "branch_id,city\n1,Pune\n2,Leeds\n3,Austin", True)
dbutils.fs.put(f"{v}/fx_rates/r1.csv", "ccy,rate_to_inr,day\nGBP,107.5,2026-12-01\nUSD,84.9,2026-12-01", True)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Configuration table

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.feed_config AS SELECT * FROM VALUES
# MAGIC  ('cards', 'cards', 'json', 'bronze_cards'),
# MAGIC  ('branches', 'branches', 'csv', 'bronze_branches'),
# MAGIC  ('fx_rates', 'fx_rates', 'csv', 'bronze_fx_rates') AS t(feed, folder, fmt, target);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generic loader

# COMMAND ----------

from pyspark.sql.functions import col, current_timestamp, lit
v = "/Volumes/workspace/bank_lab/landing/feeds"
def load_feed(feed, folder, fmt, target):
    reader = (spark.readStream.format("cloudFiles").option("cloudFiles.format", fmt)
              .option("cloudFiles.schemaLocation", f"{v}/_chk/{feed}/schema"))
    if fmt == "csv":
        reader = reader.option("header", "true")
    q = (reader.load(f"{v}/{folder}/")
         .withColumn("_file", col("_metadata.file_path")).withColumn("_loaded_at", current_timestamp())
         .writeStream.option("checkpointLocation", f"{v}/_chk/{feed}").trigger(availableNow=True)
         .toTable(f"workspace.bank_lab.{target}"))
    q.awaitTermination()
    return q.lastProgress["numInputRows"] if q.lastProgress else 0
for r in spark.table("workspace.bank_lab.feed_config").collect():
    print(r.feed, load_feed(r.feed, r.folder, r.fmt, r.target))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop the bronze_* tables and feed_config; remove `/Volumes/workspace/bank_lab/landing/feeds`.
