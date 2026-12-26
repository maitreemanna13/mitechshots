# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze to silver: clean and standardise
# MAGIC
# MAGIC Turn raw transactions into a clean silver table: trim strings, standardise currency codes, drop invalid rows and remove duplicates.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Inject duplicates and invalid rows into a copy of bronze.
# MAGIC - Write a PySpark cleaning function that standardises currency, drops NULL account_id and deduplicates on tx_id.
# MAGIC - Save as `transactions_silver` and compare counts.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Add duplicates and bad rows to bronze

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.tx_bronze_dirty AS
# MAGIC SELECT * FROM bank_lab.transactions_raw
# MAGIC UNION ALL SELECT * FROM bank_lab.transactions_raw WHERE tx_id < 10
# MAGIC UNION ALL SELECT 7001, NULL, 10.00, ' inr', TIMESTAMP'2026-12-05 10:00:00'
# MAGIC UNION ALL SELECT 7002, 5, 20.00, 'usd ', TIMESTAMP'2026-12-05 11:00:00';

# COMMAND ----------

# MAGIC %md
# MAGIC ### Clean and write silver

# COMMAND ----------

from pyspark.sql import functions as F
def clean(df):
    return (df.withColumn("currency", F.upper(F.trim("currency")))
              .filter(F.col("account_id").isNotNull())
              .dropDuplicates(["tx_id"]))
silver = spark.table("workspace.bank_lab.tx_bronze_dirty").transform(clean)
silver.write.mode("overwrite").saveAsTable("workspace.bank_lab.transactions_silver")
display(spark.sql("SELECT currency, count(*) FROM workspace.bank_lab.transactions_silver GROUP BY currency"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.tx_bronze_dirty;` Keep transactions_silver.
