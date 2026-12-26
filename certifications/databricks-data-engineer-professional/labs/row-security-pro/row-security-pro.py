# Databricks notebook source
# MAGIC %md
# MAGIC # Row-level security from a mapping table
# MAGIC
# MAGIC Filter rows by a user-to-region mapping table instead of hard-coded groups, so access changes are data changes.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the mapping table with your own user name (current_user()).
# MAGIC - Create the filter function using EXISTS against the mapping table.
# MAGIC - Apply it and query; then add GB to your mapping and query again.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Mapping-based row filter

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.user_regions AS SELECT current_user() AS user_name, 'IN' AS region;
# MAGIC CREATE OR REPLACE TABLE bank_lab.transactions_secure AS SELECT * FROM VALUES (1, 'IN', 100.0), (2, 'GB', 50.0), (3, 'US', 75.0), (4, 'IN', 20.0) AS t(tx_id, region, amount);
# MAGIC CREATE OR REPLACE FUNCTION bank_lab.region_rows(r STRING) RETURN
# MAGIC   is_account_group_member('global_risk')
# MAGIC   OR EXISTS (SELECT 1 FROM bank_lab.user_regions m WHERE m.user_name = current_user() AND m.region = r);
# MAGIC ALTER TABLE bank_lab.transactions_secure SET ROW FILTER bank_lab.region_rows ON (region);
# MAGIC SELECT * FROM bank_lab.transactions_secure;
# MAGIC INSERT INTO bank_lab.user_regions VALUES (current_user(), 'GB');
# MAGIC SELECT * FROM bank_lab.transactions_secure;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `ALTER TABLE bank_lab.transactions_secure DROP ROW FILTER;` then drop the two tables and the function.
