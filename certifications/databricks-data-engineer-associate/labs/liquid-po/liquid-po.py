# Databricks notebook source
# MAGIC %md
# MAGIC # Liquid clustering and predictive optimization
# MAGIC
# MAGIC Create a liquid-clustered table, change its keys, run OPTIMIZE, and check whether predictive optimization is enabled for the schema.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the table clustered by account_id.
# MAGIC - Run OPTIMIZE and read DESCRIBE DETAIL (clusteringColumns).
# MAGIC - Change keys to (account_id, txn_date) without rewriting.
# MAGIC - Check predictive optimization status with DESCRIBE SCHEMA EXTENDED.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Clustered table

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_clustered CLUSTER BY (account_id) AS
# MAGIC SELECT id AS tx_id, CAST(rand(5) * 5000 AS INT) AS account_id, date_add('2026-01-01', CAST(rand(6) * 365 AS INT)) AS txn_date, rand(7) * 1000 AS amount
# MAGIC FROM range(2000000);
# MAGIC OPTIMIZE bank_lab.tx_clustered;
# MAGIC DESCRIBE DETAIL bank_lab.tx_clustered;
# MAGIC ALTER TABLE bank_lab.tx_clustered CLUSTER BY (account_id, txn_date);
# MAGIC DESCRIBE DETAIL bank_lab.tx_clustered;
# MAGIC DESCRIBE SCHEMA EXTENDED workspace.bank_lab;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.tx_clustered;`
