# Databricks notebook source
# MAGIC %md
# MAGIC # Row filter and column mask
# MAGIC
# MAGIC Hide card numbers from everyone except a group, and show each user only rows for their region, with a row filter and a column mask.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the table and two SQL functions.
# MAGIC - Attach the mask and the row filter.
# MAGIC - Query as yourself; you are not in the `pii_readers` group, so numbers are masked.
# MAGIC - Remove the filter and mask at the end.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Mask and filter

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_pii AS SELECT * FROM VALUES
# MAGIC  (1, 'Asha', 'IN', '4000-0000-0000-0002'), (2, 'Ben', 'GB', '4000-0000-0000-0010'),
# MAGIC  (3, 'Chen', 'US', '4000-0000-0000-0028'), (4, 'Dara', 'IN', '4000-0000-0000-0036') AS t(customer_id, name, region, card_number);
# MAGIC
# MAGIC CREATE OR REPLACE FUNCTION bank_lab.mask_card(card STRING) RETURN
# MAGIC   CASE WHEN is_account_group_member('pii_readers') THEN card ELSE concat('****-****-****-', right(card, 4)) END;
# MAGIC CREATE OR REPLACE FUNCTION bank_lab.region_filter(region STRING) RETURN
# MAGIC   is_account_group_member('global_risk') OR region = 'IN';
# MAGIC
# MAGIC ALTER TABLE bank_lab.customers_pii ALTER COLUMN card_number SET MASK bank_lab.mask_card;
# MAGIC ALTER TABLE bank_lab.customers_pii SET ROW FILTER bank_lab.region_filter ON (region);
# MAGIC SELECT * FROM bank_lab.customers_pii;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `ALTER TABLE bank_lab.customers_pii DROP ROW FILTER; ALTER TABLE bank_lab.customers_pii ALTER COLUMN card_number DROP MASK;`
# MAGIC - `DROP TABLE bank_lab.customers_pii; DROP FUNCTION bank_lab.mask_card; DROP FUNCTION bank_lab.region_filter;`
