# Databricks notebook source
# MAGIC %md
# MAGIC # Compare layouts: none, liquid clustering and CLUSTER BY AUTO
# MAGIC
# MAGIC Measure data skipping for the same query on an unclustered table and a liquid-clustered table, and set CLUSTER BY AUTO on a managed table.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create both tables from the same SELECT, ordered randomly.
# MAGIC - OPTIMIZE both.
# MAGIC - Run the same customer filter on each and open the query profiles.
# MAGIC - Set CLUSTER BY AUTO on table B and read DESCRIBE DETAIL.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Two layouts

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_nolayout AS
# MAGIC SELECT id AS tx_id, CAST(rand(31) * 200000 AS INT) AS customer_id, rand(32) * 500 AS amount FROM range(4000000) ORDER BY rand(33);
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_liquid CLUSTER BY (customer_id) AS SELECT * FROM bank_lab.tx_nolayout;
# MAGIC OPTIMIZE bank_lab.tx_nolayout;
# MAGIC OPTIMIZE bank_lab.tx_liquid;
# MAGIC SELECT sum(amount) FROM bank_lab.tx_nolayout WHERE customer_id = 4242;
# MAGIC SELECT sum(amount) FROM bank_lab.tx_liquid WHERE customer_id = 4242;
# MAGIC ALTER TABLE bank_lab.tx_liquid CLUSTER BY AUTO;
# MAGIC DESCRIBE DETAIL bank_lab.tx_liquid;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.tx_nolayout; DROP TABLE bank_lab.tx_liquid;`
