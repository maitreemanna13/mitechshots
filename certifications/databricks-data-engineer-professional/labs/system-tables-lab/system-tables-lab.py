# Databricks notebook source
# MAGIC %md
# MAGIC # Monitor jobs with system tables
# MAGIC
# MAGIC Query system.lakeflow tables to find failing and slowing jobs over the last 30 days, and turn one query into an alert.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Count failed runs per job (run rows are time-sliced, so aggregate by run_id first).
# MAGIC - Compute median run duration per job per week.
# MAGIC - Save the failure query and create an alert when any job has more than 2 failures in a day.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Failures and durations

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH runs AS (
# MAGIC   SELECT workspace_id, job_id, run_id, min(period_start_time) AS started, max(period_end_time) AS ended,
# MAGIC          max_by(result_state, period_end_time) AS result_state
# MAGIC   FROM system.lakeflow.job_run_timeline
# MAGIC   WHERE period_start_time >= current_date() - INTERVAL 30 DAYS
# MAGIC   GROUP BY ALL)
# MAGIC SELECT r.job_id, j.name, count_if(r.result_state = 'FAILED') AS failed_runs, count(*) AS runs,
# MAGIC        percentile(timestampdiff(SECOND, r.started, r.ended), 0.5) AS median_seconds
# MAGIC FROM runs r
# MAGIC LEFT JOIN (SELECT job_id, workspace_id, max_by(name, change_time) AS name FROM system.lakeflow.jobs GROUP BY ALL) j
# MAGIC   ON r.job_id = j.job_id AND r.workspace_id = j.workspace_id
# MAGIC GROUP BY ALL ORDER BY failed_runs DESC;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the alert if you created one.
