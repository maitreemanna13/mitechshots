# Databricks notebook source
# MAGIC %md
# MAGIC # Read a query profile
# MAGIC
# MAGIC Use the query profile to find the most expensive operator, the join strategy and spill, then change the query and compare.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a customer table.
# MAGIC - Run the slow query: aggregate a join and sort the full result.
# MAGIC - Open Query history → the query → See query profile; note top operators by time, join type and any spill.
# MAGIC - Rewrite: filter early, select only needed columns, limit the sorted output; compare.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Slow then better

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_big AS SELECT id AS customer_id, CASE WHEN id % 10 = 0 THEN 'premium' ELSE 'retail' END AS segment FROM range(200000);
# MAGIC SELECT c.segment, t.customer_id, sum(t.amount) AS total
# MAGIC FROM bank_lab.tx_nolayout t JOIN bank_lab.customers_big c USING (customer_id)
# MAGIC GROUP BY ALL ORDER BY total DESC;
# MAGIC
# MAGIC SELECT t.customer_id, sum(t.amount) AS total
# MAGIC FROM bank_lab.tx_nolayout t JOIN bank_lab.customers_big c USING (customer_id)
# MAGIC WHERE c.segment = 'premium'
# MAGIC GROUP BY t.customer_id ORDER BY total DESC LIMIT 100;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.customers_big;` (drop tx_nolayout too if you are done)
