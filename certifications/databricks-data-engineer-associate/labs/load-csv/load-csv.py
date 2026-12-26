# Databricks notebook source
# MAGIC %md
# MAGIC # Load CSV files into a Delta table
# MAGIC
# MAGIC Generate CSV transaction files into the volume and load them into a typed Delta table with CREATE TABLE AS SELECT.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Run the Python cell to write three CSV files into the volume.
# MAGIC - Load them with read_files and an explicit schema hint for amount.
# MAGIC - Check row count and types.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generate sample CSV files

# COMMAND ----------

import random, datetime
random.seed(7)
base = "/Volumes/workspace/bank_lab/landing/tx_csv"
dbutils.fs.mkdirs(base)
for part in range(3):
    rows = ["tx_id,account_id,amount,currency,ts"]
    for i in range(part * 333, part * 333 + 333):
        ts = datetime.datetime(2026, 12, 1) + datetime.timedelta(minutes=17 * i)
        rows.append(f"{i},{random.randint(1, 50)},{round(random.uniform(-500, 2500), 2)},{random.choice(['INR', 'GBP', 'USD'])},{ts:%Y-%m-%d %H:%M:%S}")
    dbutils.fs.put(f"{base}/part-{part}.csv", "\n".join(rows), True)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Load into Delta

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.transactions_raw AS
# MAGIC SELECT tx_id, account_id, CAST(amount AS DECIMAL(12,2)) AS amount, currency, CAST(ts AS TIMESTAMP) AS ts
# MAGIC FROM read_files('/Volumes/workspace/bank_lab/landing/tx_csv/', format => 'csv', header => true);
# MAGIC SELECT count(*), min(ts), max(ts) FROM bank_lab.transactions_raw;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep the table for the next labs.
