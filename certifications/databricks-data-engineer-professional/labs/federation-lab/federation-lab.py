# Databricks notebook source
# MAGIC %md
# MAGIC # Query PostgreSQL with Lakehouse Federation
# MAGIC
# MAGIC Create a connection with credentials from secrets, a foreign catalog, and grant analysts read access without sharing the password.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Store the database user and password in a secret scope `pg_lab`.
# MAGIC - Create the connection and the foreign catalog.
# MAGIC - Grant USE CATALOG, USE SCHEMA and SELECT to an analyst group.
# MAGIC - Query and join with a Delta table.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Connection and foreign catalog

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE CONNECTION IF NOT EXISTS pg_loans TYPE postgresql
# MAGIC OPTIONS (host '<db-host>', port '5432', user secret('pg_lab', 'user'), password secret('pg_lab', 'password'));
# MAGIC CREATE FOREIGN CATALOG IF NOT EXISTS loans_pg USING CONNECTION pg_loans OPTIONS (database 'bank');
# MAGIC GRANT USE CATALOG ON CATALOG loans_pg TO `analysts`;
# MAGIC GRANT USE SCHEMA, SELECT ON SCHEMA loans_pg.public TO `analysts`;
# MAGIC SELECT l.*, c.segment FROM loans_pg.public.loans l JOIN workspace.bank_lab.customers_managed c ON l.customer_id = c.customer_id;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP CATALOG loans_pg; DROP CONNECTION pg_loans;` delete the secret scope.
