# Databricks notebook source
# MAGIC %md
# MAGIC # Governed tags and an ABAC masking policy
# MAGIC
# MAGIC Tag sensitive columns with a governed tag and mask every tagged column in a schema with one ABAC policy that excludes a privileged group.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a governed tag `pii` with allowed values email and phone (Catalog → Govern → Governed tags).
# MAGIC - Tag the email and phone columns.
# MAGIC - Create a column mask policy on the schema for columns tagged pii.
# MAGIC - Query as a user outside pii_readers.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Tags and policy

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE FUNCTION bank_lab.mask_text(v STRING) RETURN concat('***', right(v, 2));
# MAGIC ALTER TABLE bank_lab.customers_raw ALTER COLUMN email SET TAGS ('pii' = 'email');
# MAGIC ALTER TABLE bank_lab.customers_raw ALTER COLUMN phone SET TAGS ('pii' = 'phone');
# MAGIC CREATE POLICY mask_pii_columns
# MAGIC ON SCHEMA workspace.bank_lab
# MAGIC COMMENT 'Mask every column tagged pii'
# MAGIC COLUMN MASK bank_lab.mask_text
# MAGIC TO `account users` EXCEPT `pii_readers`
# MAGIC FOR TABLES
# MAGIC MATCH COLUMNS has_tag('pii') AS c
# MAGIC ON COLUMN c;
# MAGIC SELECT * FROM bank_lab.customers_raw;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP POLICY mask_pii_columns ON SCHEMA workspace.bank_lab;` remove the tags, drop the function.
