# Databricks notebook source
# MAGIC %md
# MAGIC # Branching and looping in a job
# MAGIC
# MAGIC Add an If/else condition task that branches on a task value, and a For each task that runs one notebook per currency.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - In `count_bad`, set a task value `bad` with the number of negative amounts.
# MAGIC - Add a condition task: {{tasks.count_bad.values.bad}} GREATER_THAN 0, with `alert_notebook` on the true branch.
# MAGIC - Add a For each task with inputs ["INR","GBP","USD"], concurrency 3, nested task `currency_report` with parameter currency = {{input}}.
# MAGIC - Run and inspect both branches.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Notebook count_bad

# COMMAND ----------

n = spark.sql("SELECT count(*) AS n FROM workspace.bank_lab.transactions_silver WHERE amount < 0").first()["n"]
dbutils.jobs.taskValues.set(key="bad", value=n)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Notebook currency_report

# COMMAND ----------

dbutils.widgets.text("currency", "INR")
c = dbutils.widgets.get("currency")
display(spark.sql(f"SELECT '{c}' AS currency, count(*) AS n, sum(amount) AS total FROM workspace.bank_lab.transactions_silver WHERE currency = '{c}'"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the job.
