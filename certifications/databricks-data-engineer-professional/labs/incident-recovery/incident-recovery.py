# Databricks notebook source
# MAGIC %md
# MAGIC # Production incident recovery drill
# MAGIC
# MAGIC Recover from a bad deployment that wrote wrong values: find the failing change, restore the table, rerun the affected dates with parameter overrides and record what happened.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the job notebook below with parameter run_date and run it for 2026-12-01 and 2026-12-02.
# MAGIC - Introduce the bug (multiply by 100) and run 2026-12-03.
# MAGIC - Detect it with the validation query; use DESCRIBE HISTORY to find the bad write.
# MAGIC - RESTORE to the version before it, fix the code, and run 2026-12-03 again with a parameter override.
# MAGIC - Write three lines of incident notes: cause, impact, fix.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Job notebook (daily rebuild)

# COMMAND ----------

dbutils.widgets.text("run_date", "2026-12-01")
d = dbutils.widgets.get("run_date")
MULTIPLIER = 1          # the bug: change to 100 for the drill
spark.sql(f"""
  CREATE TABLE IF NOT EXISTS workspace.bank_lab.daily_spend_job (day DATE, account_id INT, total DECIMAL(18,2))""")
spark.sql(f"""
  MERGE INTO workspace.bank_lab.daily_spend_job t
  USING (SELECT date(ts) AS day, account_id, sum(amount) * {MULTIPLIER} AS total
         FROM workspace.bank_lab.transactions_silver WHERE date(ts) = '{d}' GROUP BY ALL) s
  ON t.day = s.day AND t.account_id = s.account_id
  WHEN MATCHED THEN UPDATE SET total = s.total
  WHEN NOT MATCHED THEN INSERT *""")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Detect and restore

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT day, sum(total) AS day_total FROM bank_lab.daily_spend_job GROUP BY day ORDER BY day;
# MAGIC DESCRIBE HISTORY bank_lab.daily_spend_job;
# MAGIC -- choose the version before the bad MERGE
# MAGIC RESTORE TABLE bank_lab.daily_spend_job TO VERSION AS OF 2;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the job; `DROP TABLE bank_lab.daily_spend_job;`
