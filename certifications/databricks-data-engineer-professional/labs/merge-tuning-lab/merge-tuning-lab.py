# Databricks notebook source
# MAGIC %md
# MAGIC # Speed up a MERGE with pruning
# MAGIC
# MAGIC Measure a MERGE into a large clustered table, then add a clustering-column predicate to the match condition and compare files scanned.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create and OPTIMIZE the large table.
# MAGIC - Run MERGE without a date predicate; read numTargetFilesAdded/Removed and scan metrics in DESCRIBE HISTORY and the query profile.
# MAGIC - Run MERGE with the date predicate and compare.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Large table and two MERGEs

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_big CLUSTER BY (txn_date) AS
# MAGIC SELECT id AS tx_id, date_add('2026-01-01', CAST(id % 365 AS INT)) AS txn_date, rand(21) * 900 AS amount FROM range(5000000);
# MAGIC OPTIMIZE bank_lab.tx_big;
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_updates AS
# MAGIC SELECT tx_id, txn_date, amount + 1 AS amount FROM bank_lab.tx_big WHERE txn_date >= '2026-12-29' LIMIT 2000;
# MAGIC
# MAGIC MERGE INTO bank_lab.tx_big t USING bank_lab.tx_updates s
# MAGIC ON t.tx_id = s.tx_id
# MAGIC WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
# MAGIC
# MAGIC MERGE INTO bank_lab.tx_big t USING bank_lab.tx_updates s
# MAGIC ON t.tx_id = s.tx_id AND t.txn_date >= '2026-12-29'
# MAGIC WHEN MATCHED THEN UPDATE SET t.amount = s.amount;
# MAGIC DESCRIBE HISTORY bank_lab.tx_big LIMIT 2;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.tx_big; DROP TABLE bank_lab.tx_updates;`
