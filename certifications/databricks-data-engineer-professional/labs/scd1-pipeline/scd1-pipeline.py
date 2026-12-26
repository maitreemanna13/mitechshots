# Databricks notebook source
# MAGIC %md
# MAGIC # SCD Type 1 with AUTO CDC
# MAGIC
# MAGIC Apply a CDC feed of inserts, updates and deletes to a current-state customer table with AUTO CDC in a declarative pipeline.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the CDC source table with the SQL below (outside the pipeline).
# MAGIC - Create a pipeline (catalog workspace, schema bank_lab) with the pipeline SQL.
# MAGIC - Run it and check the result.
# MAGIC - Append a second batch of changes and run again.

# COMMAND ----------

# MAGIC %md
# MAGIC ### CDC source (run in the SQL editor)

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_cdc_raw AS SELECT * FROM VALUES
# MAGIC  ('I', 1, 1, 'Asha', 'retail', 'Pune'), ('I', 2, 2, 'Ben', 'retail', 'Leeds'), ('I', 3, 3, 'Chen', 'premium', 'Austin'),
# MAGIC  ('U', 4, 1, 'Asha', 'premium', 'Pune'), ('D', 5, 2, NULL, NULL, NULL) AS t(op, seq, customer_id, name, segment, city);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Pipeline source

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REFRESH STREAMING TABLE customers_scd1;
# MAGIC CREATE FLOW customers_scd1_flow AS AUTO CDC INTO customers_scd1
# MAGIC FROM stream(bank_lab.customers_cdc_raw)
# MAGIC KEYS (customer_id)
# MAGIC APPLY AS DELETE WHEN op = 'D'
# MAGIC SEQUENCE BY seq
# MAGIC COLUMNS * EXCEPT (op, seq)
# MAGIC STORED AS SCD TYPE 1;

# COMMAND ----------

# MAGIC %md
# MAGIC ### Second batch (SQL editor), then run the pipeline again

# COMMAND ----------

# MAGIC %sql
# MAGIC INSERT INTO bank_lab.customers_cdc_raw VALUES ('U', 7, 3, 'Chen', 'private', 'Austin'), ('U', 6, 3, 'Chen', 'premium', 'Dallas');

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep the source for the next lab; delete the pipeline at the end.
