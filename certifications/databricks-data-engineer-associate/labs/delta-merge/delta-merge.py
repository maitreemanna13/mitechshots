# Databricks notebook source
# MAGIC %md
# MAGIC # Upsert account balances with MERGE
# MAGIC
# MAGIC Apply a daily file of balance updates and new accounts to a Delta table with one MERGE, then inspect the operation metrics.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the target and the updates table.
# MAGIC - Deduplicate the updates to the latest row per account.
# MAGIC - Run MERGE with WHEN MATCHED UPDATE and WHEN NOT MATCHED INSERT.
# MAGIC - Read the MERGE metrics from DESCRIBE HISTORY.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Target and updates

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.accounts (account_id INT, customer_id INT, balance DECIMAL(12,2), updated_at TIMESTAMP);
# MAGIC INSERT INTO bank_lab.accounts VALUES
# MAGIC  (11, 1, 1500.00, TIMESTAMP'2026-12-01 00:00:00'), (12, 1, -200.00, TIMESTAMP'2026-12-01 00:00:00'),
# MAGIC  (21, 2, 830.50, TIMESTAMP'2026-12-01 00:00:00'), (41, 4, 25000.00, TIMESTAMP'2026-12-01 00:00:00'),
# MAGIC  (51, 5, 90.00, TIMESTAMP'2026-12-01 00:00:00');
# MAGIC CREATE OR REPLACE TABLE bank_lab.accounts_updates AS SELECT * FROM VALUES
# MAGIC  (11, 1, 1750.00, TIMESTAMP'2026-12-02 08:00:00'),
# MAGIC  (21, 2, 800.00,  TIMESTAMP'2026-12-02 09:00:00'),
# MAGIC  (21, 2, 780.00,  TIMESTAMP'2026-12-02 17:00:00'),
# MAGIC  (61, 6, 300.00,  TIMESTAMP'2026-12-02 10:00:00') AS t(account_id, customer_id, balance, updated_at);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Deduplicate and MERGE

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO bank_lab.accounts t
# MAGIC USING (SELECT * FROM bank_lab.accounts_updates
# MAGIC        QUALIFY row_number() OVER (PARTITION BY account_id ORDER BY updated_at DESC) = 1) s
# MAGIC ON t.account_id = s.account_id
# MAGIC WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
# MAGIC WHEN NOT MATCHED THEN INSERT *;
# MAGIC SELECT * FROM bank_lab.accounts ORDER BY account_id;
# MAGIC DESCRIBE HISTORY bank_lab.accounts LIMIT 1;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.accounts_updates;` Keep accounts for the time travel lab.
