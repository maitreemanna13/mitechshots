# Databricks notebook source
# MAGIC %md
# MAGIC # Time travel and RESTORE
# MAGIC
# MAGIC Read earlier versions of a Delta table, find a bad change in history and roll back with RESTORE.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Run a mistaken UPDATE that sets all balances to 0.
# MAGIC - Use DESCRIBE HISTORY to find the version before it.
# MAGIC - Compare the current table with VERSION AS OF that version.
# MAGIC - RESTORE the table to that version.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Break, inspect and restore

# COMMAND ----------

# MAGIC %sql
# MAGIC UPDATE bank_lab.accounts SET balance = 0;
# MAGIC DESCRIBE HISTORY bank_lab.accounts;
# MAGIC -- replace 3 with the version just before the UPDATE
# MAGIC SELECT account_id, balance FROM bank_lab.accounts VERSION AS OF 3;
# MAGIC RESTORE TABLE bank_lab.accounts TO VERSION AS OF 3;
# MAGIC SELECT account_id, balance FROM bank_lab.accounts ORDER BY account_id;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Nothing to remove; RESTORE creates a new version.
