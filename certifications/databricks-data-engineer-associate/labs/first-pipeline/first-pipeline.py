# Databricks notebook source
# MAGIC %md
# MAGIC # A simple declarative pipeline
# MAGIC
# MAGIC Build a Lakeflow Spark Declarative Pipeline with a bronze streaming table (Auto Loader), a silver streaming table with expectations and a gold materialized view.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - In Jobs & Pipelines create an ETL pipeline; set the default catalog `workspace` and schema `bank_lab`; serverless.
# MAGIC - Put the SQL below in the pipeline's source file.
# MAGIC - Click Run pipeline (a triggered update) and open the graph.
# MAGIC - Check the data quality tab for the expectations.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Pipeline source

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REFRESH STREAMING TABLE tx_bronze_p AS
# MAGIC SELECT *, _metadata.file_path AS _file
# MAGIC FROM STREAM read_files('/Volumes/workspace/bank_lab/landing/tx_json/', format => 'json');
# MAGIC
# MAGIC CREATE OR REFRESH STREAMING TABLE tx_silver_p (
# MAGIC   CONSTRAINT valid_amount EXPECT (amount > 0) ON VIOLATION DROP ROW,
# MAGIC   CONSTRAINT known_channel EXPECT (channel IN ('card', 'upi', 'branch'))
# MAGIC ) AS SELECT tx_id, account_id, CAST(amount AS DECIMAL(12,2)) AS amount, channel FROM STREAM tx_bronze_p;
# MAGIC
# MAGIC CREATE OR REFRESH MATERIALIZED VIEW spend_by_channel_p AS
# MAGIC SELECT channel, count(*) AS tx, sum(amount) AS total FROM tx_silver_p GROUP BY channel;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the pipeline; this drops its tables.
