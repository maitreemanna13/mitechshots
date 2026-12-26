# Databricks notebook source
# MAGIC %md
# MAGIC # Job parameters and task values
# MAGIC
# MAGIC Pass a run_date job parameter to a notebook and a task value from one task to the next.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - In `load`, read the parameter with dbutils.widgets and count rows for that date; set a task value.
# MAGIC - In `report`, receive the value as a task parameter `rows`.
# MAGIC - Add job parameter `run_date` with default `2026-12-01`.
# MAGIC - Run now with an override `run_date = 2026-12-02`.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Notebook load

# COMMAND ----------

from pyspark.sql import functions as F
dbutils.widgets.text("run_date", "2026-12-01")
run_date = dbutils.widgets.get("run_date")
n = spark.table("workspace.bank_lab.transactions_silver").filter(F.to_date("ts") == run_date).count()
dbutils.jobs.taskValues.set(key="rows", value=n)
print(run_date, n)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Notebook report (task parameter rows = {{tasks.load.values.rows}})

# COMMAND ----------

dbutils.widgets.text("rows", "0")
print("rows loaded:", dbutils.widgets.get("rows"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the job.
