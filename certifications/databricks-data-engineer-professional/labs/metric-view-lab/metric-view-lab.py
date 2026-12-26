# Databricks notebook source
# MAGIC %md
# MAGIC # Governed KPIs with a metric view
# MAGIC
# MAGIC Define approval rate and net spend once in a metric view and query them at different grains with MEASURE().
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Generate the fact table.
# MAGIC - Create the metric view with YAML.
# MAGIC - Query approval rate by region, then by channel, then overall.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Metric view

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.auth_outcomes AS
# MAGIC SELECT id AS auth_id, element_at(array('IN', 'GB', 'US'), CAST(id % 3 + 1 AS INT)) AS region,
# MAGIC        element_at(array('card', 'upi'), CAST(id % 2 + 1 AS INT)) AS channel,
# MAGIC        rand(41) < 0.9 AS approved, round(rand(42) * 300, 2) AS amount, date_add('2026-12-01', CAST(id % 14 AS INT)) AS day
# MAGIC FROM range(1000);
# MAGIC
# MAGIC CREATE OR REPLACE VIEW bank_lab.auth_metrics
# MAGIC WITH METRICS LANGUAGE YAML AS $$
# MAGIC version: 0.1
# MAGIC source: workspace.bank_lab.auth_outcomes
# MAGIC dimensions:
# MAGIC   - name: region
# MAGIC     expr: region
# MAGIC   - name: channel
# MAGIC     expr: channel
# MAGIC   - name: day
# MAGIC     expr: day
# MAGIC measures:
# MAGIC   - name: authorisations
# MAGIC     expr: COUNT(1)
# MAGIC   - name: approval_rate
# MAGIC     expr: SUM(CASE WHEN approved THEN 1 ELSE 0 END) / COUNT(1)
# MAGIC   - name: approved_spend
# MAGIC     expr: SUM(CASE WHEN approved THEN amount ELSE 0 END)
# MAGIC $$;
# MAGIC
# MAGIC SELECT region, MEASURE(approval_rate) AS approval_rate, MEASURE(authorisations) AS n FROM bank_lab.auth_metrics GROUP BY region;
# MAGIC SELECT channel, MEASURE(approval_rate) FROM bank_lab.auth_metrics GROUP BY channel;
# MAGIC SELECT MEASURE(approval_rate) FROM bank_lab.auth_metrics;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP VIEW bank_lab.auth_metrics; DROP TABLE bank_lab.auth_outcomes;`
