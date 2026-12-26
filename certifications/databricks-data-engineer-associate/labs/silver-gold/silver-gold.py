# Databricks notebook source
# MAGIC %md
# MAGIC # Silver to gold: aggregates and a materialized view
# MAGIC
# MAGIC Build a gold daily-spend-per-account table and the same logic as a materialized view, and compare them.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a gold table with CREATE OR REPLACE TABLE AS SELECT.
# MAGIC - Create a materialized view with the same query.
# MAGIC - Insert one new silver row, then refresh the MV and re-query both.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Gold table and materialized view

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.daily_spend AS
# MAGIC SELECT account_id, date(ts) AS day, sum(amount) AS total, count(*) AS tx_count, approx_count_distinct(currency) AS currencies
# MAGIC FROM bank_lab.transactions_silver GROUP BY ALL;
# MAGIC
# MAGIC CREATE OR REPLACE MATERIALIZED VIEW bank_lab.daily_spend_mv AS
# MAGIC SELECT account_id, date(ts) AS day, sum(amount) AS total, count(*) AS tx_count
# MAGIC FROM bank_lab.transactions_silver GROUP BY ALL;
# MAGIC
# MAGIC INSERT INTO bank_lab.transactions_silver VALUES (8000, 1, 999.99, 'INR', TIMESTAMP'2026-12-01 09:00:00');
# MAGIC REFRESH MATERIALIZED VIEW bank_lab.daily_spend_mv;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP MATERIALIZED VIEW bank_lab.daily_spend_mv; DROP TABLE bank_lab.daily_spend;`
