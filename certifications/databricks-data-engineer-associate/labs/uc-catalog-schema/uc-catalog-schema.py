# Databricks notebook source
# MAGIC %md
# MAGIC # Create a schema and explore the Unity Catalog hierarchy
# MAGIC
# MAGIC Create the lab schema used by every other lab, then explore the three-level namespace (catalog.schema.object) in SQL and Catalog Explorer.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Check which catalogs you can see with `SHOW CATALOGS`. Free Edition gives you a catalog called `workspace`.
# MAGIC - Create the schema `workspace.bank_lab` with a comment.
# MAGIC - Set it as the current schema so later statements can use short names.
# MAGIC - Open Catalog Explorer, find the schema and read its details and permissions tabs.
# MAGIC - On a paid workspace where you have CREATE CATALOG, you can instead create a catalog `bank_dev` and use `bank_dev.bank_lab`.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Create and use the lab schema

# COMMAND ----------

# MAGIC %sql
# MAGIC SHOW CATALOGS;
# MAGIC CREATE SCHEMA IF NOT EXISTS workspace.bank_lab
# MAGIC   COMMENT 'Practice schema for the Databricks Data Engineer labs (synthetic data only)';
# MAGIC USE CATALOG workspace;
# MAGIC USE SCHEMA bank_lab;
# MAGIC SELECT current_catalog(), current_schema();
# MAGIC DESCRIBE SCHEMA EXTENDED workspace.bank_lab;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep the schema for the next labs. At the very end: `DROP SCHEMA workspace.bank_lab CASCADE;`
