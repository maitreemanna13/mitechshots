# Databricks notebook source
# MAGIC %md
# MAGIC # Multi-task job with dependencies
# MAGIC
# MAGIC Build a three-task DAG: bronze load, silver clean, then two gold tasks that run in parallel after silver.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a job with task `bronze_load` (SQL: reload transactions_raw).
# MAGIC - Add `silver_clean` depending on `bronze_load`.
# MAGIC - Add `gold_daily` and `gold_segment`, each depending on `silver_clean`.
# MAGIC - Run the job and open the graph view.

# COMMAND ----------

# MAGIC %md
# MAGIC ### gold_segment task (SQL file)

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE workspace.bank_lab.gold_segment AS
# MAGIC SELECT c.segment, count(DISTINCT t.account_id) AS accounts, sum(t.amount) AS total
# MAGIC FROM workspace.bank_lab.transactions_silver t
# MAGIC JOIN workspace.bank_lab.customers_managed c ON t.account_id % 10 + 1 = c.customer_id
# MAGIC GROUP BY c.segment;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the job when done; `DROP TABLE workspace.bank_lab.gold_segment;`
