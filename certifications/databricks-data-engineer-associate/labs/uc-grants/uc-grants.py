# Databricks notebook source
# MAGIC %md
# MAGIC # Grant Unity Catalog permissions
# MAGIC
# MAGIC Grant a group read access to one schema, check it with SHOW GRANTS, then revoke it.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Grant read access on bank_lab to the group.
# MAGIC - Check grants on the schema and on a table (inherited).
# MAGIC - Revoke SELECT and check again.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Grant, check, revoke

# COMMAND ----------

# MAGIC %sql
# MAGIC GRANT USE CATALOG ON CATALOG workspace TO `account users`;
# MAGIC GRANT USE SCHEMA, SELECT ON SCHEMA workspace.bank_lab TO `account users`;
# MAGIC SHOW GRANTS ON SCHEMA workspace.bank_lab;
# MAGIC SHOW GRANTS `account users` ON TABLE workspace.bank_lab.transactions_silver;
# MAGIC REVOKE SELECT ON SCHEMA workspace.bank_lab FROM `account users`;
# MAGIC SHOW GRANTS ON SCHEMA workspace.bank_lab;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Also revoke USE SCHEMA if you granted it only for the lab.
