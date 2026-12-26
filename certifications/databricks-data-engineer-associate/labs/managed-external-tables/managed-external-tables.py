# Databricks notebook source
# MAGIC %md
# MAGIC # Managed and external tables
# MAGIC
# MAGIC Create a managed table and an external table, compare where their files live and what DROP TABLE does to each.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a managed table with CREATE TABLE ... AS SELECT from generated rows.
# MAGIC - Create an external table with the same data and LOCATION on your external location.
# MAGIC - Compare `DESCRIBE DETAIL` for both: look at `location` and the table type.
# MAGIC - Drop both tables, then list the external path.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Managed versus external

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_managed AS
# MAGIC SELECT id AS customer_id, concat('Customer ', id) AS name,
# MAGIC        CASE WHEN id % 3 = 0 THEN 'premium' ELSE 'retail' END AS segment
# MAGIC FROM range(1, 11);
# MAGIC
# MAGIC CREATE TABLE bank_lab.customers_external
# MAGIC LOCATION 's3://your-lab-bucket/bank_lab/customers_external'
# MAGIC AS SELECT * FROM bank_lab.customers_managed;
# MAGIC
# MAGIC DESCRIBE DETAIL bank_lab.customers_managed;
# MAGIC DESCRIBE DETAIL bank_lab.customers_external;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE IF EXISTS bank_lab.customers_managed; DROP TABLE IF EXISTS bank_lab.customers_external;`
# MAGIC - Delete the S3 prefix yourself in the AWS console if you no longer need it.
