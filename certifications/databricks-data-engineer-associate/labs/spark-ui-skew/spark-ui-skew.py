# Databricks notebook source
# MAGIC %md
# MAGIC # Find skew and spill in the Spark UI
# MAGIC
# MAGIC Run a deliberately skewed aggregation on classic compute and find the skewed task and any spill in the Spark UI; then fix it with a broadcast join.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Generate the skewed table with the SQL below.
# MAGIC - Join it to a small account table and aggregate.
# MAGIC - Open Spark UI → Stages, sort tasks by duration, compare max with median and look for spill columns.
# MAGIC - Re-run with a BROADCAST hint and compare.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Skewed data and the query

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.skewed_tx AS
# MAGIC SELECT id AS tx_id, CASE WHEN rand(1) < 0.9 THEN 1 ELSE CAST(rand(2) * 1000 AS INT) + 2 END AS account_id, rand(3) * 100 AS amount
# MAGIC FROM range(10000000);
# MAGIC CREATE OR REPLACE TABLE bank_lab.small_accounts AS SELECT id AS account_id, id % 4 AS segment FROM range(1, 1003);
# MAGIC SELECT a.segment, sum(t.amount) FROM bank_lab.skewed_tx t JOIN bank_lab.small_accounts a USING (account_id) GROUP BY a.segment;
# MAGIC SELECT /*+ BROADCAST(a) */ a.segment, sum(t.amount) FROM bank_lab.skewed_tx t JOIN bank_lab.small_accounts a USING (account_id) GROUP BY a.segment;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.skewed_tx; DROP TABLE bank_lab.small_accounts;` and terminate the cluster.
