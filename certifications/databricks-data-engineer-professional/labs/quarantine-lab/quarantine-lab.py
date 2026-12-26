# Databricks notebook source
# MAGIC %md
# MAGIC # Quarantine bad records
# MAGIC
# MAGIC Route invalid loan records to a quarantine table with the failed rule names, while silver receives only valid rows, from one rule set.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create loans_raw in the SQL editor.
# MAGIC - Create a Python pipeline with the source below and run it.
# MAGIC - Compare row counts and read the failed rule flags in quarantine.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Source data

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.loans_raw AS SELECT * FROM VALUES
# MAGIC  (1, 101, 5000.0, 'home'), (2, 102, 1200.0, 'car'), (3, NULL, 800.0, 'personal'), (4, 104, -50.0, 'car'),
# MAGIC  (5, 105, 9000.0, 'boat'), (6, 106, 300.0, 'personal'), (7, 107, 15000.0, 'home'), (8, 108, 700.0, 'car') AS t(loan_id, customer_id, amount, product);

# COMMAND ----------

# MAGIC %md
# MAGIC ### Pipeline source

# COMMAND ----------

from pyspark import pipelines as dp
from pyspark.sql import functions as F
RULES = {
    "has_customer": "customer_id IS NOT NULL",
    "positive_amount": "amount > 0",
    "known_product": "product IN ('home', 'car', 'personal')",
}
@dp.table(name="loans_silver")
@dp.expect_all_or_drop(RULES)
def loans_silver():
    return spark.readStream.table("bank_lab.loans_raw")

@dp.table(name="loans_quarantine")
def loans_quarantine():
    df = spark.readStream.table("bank_lab.loans_raw")
    ok = {name: F.coalesce(F.expr(cond), F.lit(False)) for name, cond in RULES.items()}   # NULL counts as a failure
    failed = F.array_compact(F.array(*[F.when(~c, F.lit(name)) for name, c in ok.items()]))
    return df.withColumn("failed_rules", failed).filter(F.size("failed_rules") > 0)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Delete the pipeline; `DROP TABLE bank_lab.loans_raw;`
