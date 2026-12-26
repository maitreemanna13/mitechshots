# Databricks notebook source
# MAGIC %md
# MAGIC # Incremental loads with COPY INTO
# MAGIC
# MAGIC Load files idempotently with COPY INTO: re-running it skips files already loaded, and new files are picked up.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create an empty target table with the schema.
# MAGIC - Run COPY INTO and note the number of rows loaded.
# MAGIC - Run the same COPY INTO again: nothing is loaded.
# MAGIC - Add a new file with the Python cell and run COPY INTO a third time.

# COMMAND ----------

# MAGIC %md
# MAGIC ### COPY INTO

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS bank_lab.transactions_copy (tx_id INT, account_id INT, amount DECIMAL(12,2), currency STRING, ts TIMESTAMP);
# MAGIC COPY INTO bank_lab.transactions_copy
# MAGIC FROM (SELECT CAST(tx_id AS INT), CAST(account_id AS INT), CAST(amount AS DECIMAL(12,2)), currency, CAST(ts AS TIMESTAMP)
# MAGIC       FROM '/Volumes/workspace/bank_lab/landing/tx_csv/')
# MAGIC FILEFORMAT = CSV
# MAGIC FORMAT_OPTIONS ('header' = 'true');

# COMMAND ----------

# MAGIC %md
# MAGIC ### Add one more file

# COMMAND ----------

dbutils.fs.put("/Volumes/workspace/bank_lab/landing/tx_csv/part-3.csv",
               "tx_id,account_id,amount,currency,ts\n5000,7,120.50,INR,2026-12-12 10:00:00\n5001,8,-40.00,GBP,2026-12-12 10:05:00", True)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.transactions_copy;`
