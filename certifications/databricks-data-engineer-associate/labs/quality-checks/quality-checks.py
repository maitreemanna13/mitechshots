# Databricks notebook source
# MAGIC %md
# MAGIC # Data quality checks with constraints
# MAGIC
# MAGIC Enforce rules on a silver table with NOT NULL and CHECK constraints, and write a validation query that counts violations before loading.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Add a CHECK constraint that currency is one of INR, GBP, USD, and set account_id NOT NULL.
# MAGIC - Try to insert a row with currency 'XYZ' and see the error.
# MAGIC - Write a validation query that counts rule failures in a staging set.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Constraints and a validation query

# COMMAND ----------

# MAGIC %sql
# MAGIC ALTER TABLE bank_lab.transactions_silver ALTER COLUMN account_id SET NOT NULL;
# MAGIC ALTER TABLE bank_lab.transactions_silver ADD CONSTRAINT valid_ccy CHECK (currency IN ('INR', 'GBP', 'USD'));
# MAGIC INSERT INTO bank_lab.transactions_silver VALUES (8100, 3, 12.00, 'XYZ', current_timestamp());
# MAGIC
# MAGIC WITH staging AS (SELECT * FROM VALUES (1, 3, 10.0, 'INR'), (2, NULL, 5.0, 'GBP'), (3, 4, -1.0, 'ABC') AS s(tx_id, account_id, amount, currency))
# MAGIC SELECT count_if(account_id IS NULL) AS missing_account,
# MAGIC        count_if(currency NOT IN ('INR', 'GBP', 'USD')) AS bad_currency,
# MAGIC        count(*) AS total
# MAGIC FROM staging;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `ALTER TABLE bank_lab.transactions_silver DROP CONSTRAINT valid_ccy;`
