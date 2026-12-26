# Databricks notebook source
# MAGIC %md
# MAGIC # Create a volume and upload files
# MAGIC
# MAGIC Create a managed volume, upload a small CSV and query it in place with read_files.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a managed volume `landing`.
# MAGIC - In Catalog Explorer open the volume and choose Upload to this volume; upload `branches.csv` into a folder `branches/`.
# MAGIC - Query the file with read_files and check the inferred types.
# MAGIC - List the folder with LIST.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Volume and read_files

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE VOLUME IF NOT EXISTS workspace.bank_lab.landing COMMENT 'Lab landing zone';
# MAGIC LIST '/Volumes/workspace/bank_lab/landing/branches/';
# MAGIC SELECT * FROM read_files('/Volumes/workspace/bank_lab/landing/branches/', format => 'csv', header => true);

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep the volume: later labs write generated files into it.
