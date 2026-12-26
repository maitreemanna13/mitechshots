# Databricks notebook source
# MAGIC %md
# MAGIC # Retries and repairing a failed run
# MAGIC
# MAGIC Make a task fail on purpose, see retries happen, then fix the input and use Repair run to rerun only the failed task.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the switch table with fail = true.
# MAGIC - In `flaky`, raise an exception when fail is true.
# MAGIC - Set retries = 2 with a 1-minute interval on `flaky`, and run the job.
# MAGIC - After it fails, set fail = false and use Repair run.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Control table

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.lab_switch AS SELECT true AS fail;
# MAGIC -- after the failed run:
# MAGIC UPDATE bank_lab.lab_switch SET fail = false;

# COMMAND ----------

# MAGIC %md
# MAGIC ### Notebook flaky

# COMMAND ----------

fail = spark.table("workspace.bank_lab.lab_switch").first()["fail"]
if fail:
    raise RuntimeError("Simulated failure: source not ready")
print("source ready")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the job; `DROP TABLE bank_lab.lab_switch;`
