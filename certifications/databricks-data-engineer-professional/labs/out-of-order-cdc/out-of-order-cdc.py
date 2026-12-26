# Databricks notebook source
# MAGIC %md
# MAGIC # Out-of-order and late CDC events
# MAGIC
# MAGIC See how SEQUENCE BY resolves out-of-order changes, including an update that arrives after a newer one, in AUTO CDC.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the source with seq 10 for account 11 (balance 900).
# MAGIC - Add an AUTO CDC SCD1 flow from balances_cdc into balances and run.
# MAGIC - Append a late event seq 8 (balance 500) and run again.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Source and late event

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.balances_cdc AS SELECT * FROM VALUES (11, 900.0, 10), (12, 50.0, 3) AS t(account_id, balance, seq);
# MAGIC -- after the first pipeline run:
# MAGIC INSERT INTO bank_lab.balances_cdc VALUES (11, 500.0, 8);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Pipeline source

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REFRESH STREAMING TABLE balances;
# MAGIC CREATE FLOW balances_flow AS AUTO CDC INTO balances
# MAGIC FROM stream(bank_lab.balances_cdc) KEYS (account_id) SEQUENCE BY seq STORED AS SCD TYPE 1;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Remove the flow from the pipeline or delete the pipeline; drop balances_cdc.
