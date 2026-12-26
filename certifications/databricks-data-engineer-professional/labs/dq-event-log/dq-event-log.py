# Databricks notebook source
# MAGIC %md
# MAGIC # Data quality metrics from the event log
# MAGIC
# MAGIC Query the pipeline event log for expectation results per update and build a daily drop-rate query you could alert on.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Find the event log with the event_log() table-valued function on one of the pipeline's tables.
# MAGIC - Filter flow_progress events and parse the data quality details.
# MAGIC - Compute passed and failed records per expectation.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Expectation metrics

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH ev AS (
# MAGIC   SELECT timestamp, origin.flow_name AS flow,
# MAGIC          explode(from_json(details:flow_progress:data_quality:expectations,
# MAGIC                  'ARRAY<STRUCT<name STRING, dataset STRING, passed_records BIGINT, failed_records BIGINT>>')) AS e
# MAGIC   FROM event_log(TABLE(workspace.bank_lab.loans_silver))
# MAGIC   WHERE event_type = 'flow_progress' AND details:flow_progress:data_quality IS NOT NULL)
# MAGIC SELECT date(timestamp) AS day, e.dataset, e.name,
# MAGIC        sum(e.passed_records) AS passed, sum(e.failed_records) AS failed,
# MAGIC        round(sum(e.failed_records) / nullif(sum(e.passed_records + e.failed_records), 0), 4) AS fail_rate
# MAGIC FROM ev GROUP BY ALL ORDER BY day, e.name;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Nothing created.
