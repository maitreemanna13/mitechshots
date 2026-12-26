# Databricks notebook source
# MAGIC %md
# MAGIC # GDPR erasure across layers
# MAGIC
# MAGIC Erase one customer from bronze, silver and gold, purge deletion vectors, and see that time travel still exposes old data until VACUUM after the retention period.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the tables and the request.
# MAGIC - Delete the customer in every table listed in a registry.
# MAGIC - Show that VERSION AS OF still returns the customer.
# MAGIC - Purge and VACUUM (with default retention the old files remain for 7 days; do not lower retention in production).
# MAGIC - Log the erasure.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Erasure

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.er_bronze AS SELECT id % 10 AS customer_id, id AS tx_id FROM range(100);
# MAGIC CREATE OR REPLACE TABLE bank_lab.er_silver AS SELECT * FROM bank_lab.er_bronze;
# MAGIC CREATE OR REPLACE TABLE bank_lab.er_gold AS SELECT customer_id, count(*) AS n FROM bank_lab.er_silver GROUP BY customer_id;
# MAGIC CREATE OR REPLACE TABLE bank_lab.erasure_requests AS SELECT 7 AS customer_id, current_timestamp() AS requested_at;
# MAGIC CREATE OR REPLACE TABLE bank_lab.erasure_log (customer_id INT, table_name STRING, deleted_at TIMESTAMP);
# MAGIC
# MAGIC DELETE FROM bank_lab.er_bronze WHERE customer_id IN (SELECT customer_id FROM bank_lab.erasure_requests);
# MAGIC DELETE FROM bank_lab.er_silver WHERE customer_id IN (SELECT customer_id FROM bank_lab.erasure_requests);
# MAGIC DELETE FROM bank_lab.er_gold WHERE customer_id IN (SELECT customer_id FROM bank_lab.erasure_requests);
# MAGIC INSERT INTO bank_lab.erasure_log SELECT 7, t, current_timestamp() FROM VALUES ('er_bronze'), ('er_silver'), ('er_gold') AS v(t);
# MAGIC
# MAGIC SELECT count(*) FROM bank_lab.er_silver VERSION AS OF 0 WHERE customer_id = 7;
# MAGIC REORG TABLE bank_lab.er_silver APPLY (PURGE);
# MAGIC VACUUM bank_lab.er_silver;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop the five er_ / erasure tables.
