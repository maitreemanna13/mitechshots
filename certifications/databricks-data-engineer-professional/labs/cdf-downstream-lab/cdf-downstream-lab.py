# Databricks notebook source
# MAGIC %md
# MAGIC # Change data feed for downstream processing
# MAGIC
# MAGIC Enable change data feed on a silver table, make inserts, updates and deletes, and apply only those changes to a downstream table.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the table with CDF enabled and note the version after creation.
# MAGIC - Make the changes.
# MAGIC - Read changes with table_changes and look at _change_type.
# MAGIC - Apply the post-images and deletes to a downstream table with MERGE.

# COMMAND ----------

# MAGIC %md
# MAGIC ### CDF table and changes

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.accounts_cdf (account_id INT, balance DECIMAL(12,2)) TBLPROPERTIES (delta.enableChangeDataFeed = true);
# MAGIC INSERT INTO bank_lab.accounts_cdf VALUES (11, 1500), (12, -200), (21, 830.5), (41, 25000), (51, 90);
# MAGIC CREATE OR REPLACE TABLE bank_lab.account_flags AS SELECT account_id, balance < 0 AS overdrawn FROM bank_lab.accounts_cdf;
# MAGIC UPDATE bank_lab.accounts_cdf SET balance = -10 WHERE account_id = 51;
# MAGIC INSERT INTO bank_lab.accounts_cdf VALUES (61, 300);
# MAGIC DELETE FROM bank_lab.accounts_cdf WHERE account_id = 41;
# MAGIC SELECT account_id, balance, _change_type, _commit_version FROM table_changes('bank_lab.accounts_cdf', 2) ORDER BY _commit_version;

# COMMAND ----------

# MAGIC %md
# MAGIC ### Apply only the changes

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO bank_lab.account_flags t
# MAGIC USING (SELECT * FROM table_changes('bank_lab.accounts_cdf', 2) WHERE _change_type IN ('insert', 'update_postimage', 'delete')
# MAGIC        QUALIFY row_number() OVER (PARTITION BY account_id ORDER BY _commit_version DESC) = 1) s
# MAGIC ON t.account_id = s.account_id
# MAGIC WHEN MATCHED AND s._change_type = 'delete' THEN DELETE
# MAGIC WHEN MATCHED THEN UPDATE SET overdrawn = s.balance < 0
# MAGIC WHEN NOT MATCHED AND s._change_type != 'delete' THEN INSERT (account_id, overdrawn) VALUES (s.account_id, s.balance < 0);
# MAGIC SELECT * FROM bank_lab.account_flags ORDER BY account_id;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.accounts_cdf; DROP TABLE bank_lab.account_flags;`
