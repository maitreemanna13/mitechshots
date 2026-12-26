# Databricks notebook source
# MAGIC %md
# MAGIC # SCD Type 2 history with AUTO CDC
# MAGIC
# MAGIC Keep full customer history with validity periods, and limit new versions to the columns that matter with TRACK HISTORY ON.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Add the SCD2 flow to the same pipeline file.
# MAGIC - Run the pipeline and inspect versions per customer.
# MAGIC - Insert a change to name only and run again: no new version, the current row updates.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Add to the pipeline source

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REFRESH STREAMING TABLE customers_scd2;
# MAGIC CREATE FLOW customers_scd2_flow AS AUTO CDC INTO customers_scd2
# MAGIC FROM stream(bank_lab.customers_cdc_raw)
# MAGIC KEYS (customer_id)
# MAGIC APPLY AS DELETE WHEN op = 'D'
# MAGIC SEQUENCE BY seq
# MAGIC COLUMNS * EXCEPT (op, seq)
# MAGIC STORED AS SCD TYPE 2
# MAGIC TRACK HISTORY ON segment, city;

# COMMAND ----------

# MAGIC %md
# MAGIC ### Name-only change, then rerun the pipeline

# COMMAND ----------

# MAGIC %sql
# MAGIC INSERT INTO bank_lab.customers_cdc_raw VALUES ('U', 8, 1, 'Asha K', 'premium', 'Pune');
# MAGIC SELECT customer_id, name, segment, city, __START_AT, __END_AT FROM workspace.bank_lab.customers_scd2 ORDER BY customer_id, __START_AT;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the pipeline (drops its tables); `DROP TABLE bank_lab.customers_cdc_raw;`
