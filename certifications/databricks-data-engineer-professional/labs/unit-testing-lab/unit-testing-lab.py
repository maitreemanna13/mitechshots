# Databricks notebook source
# MAGIC %md
# MAGIC # Unit tests for PySpark transformations
# MAGIC
# MAGIC Write pure transformation functions and pytest tests with assertDataFrameEqual and assertSchemaEqual, run them locally or in a notebook.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the two files below.
# MAGIC - Run `pytest -q` locally (or `pytest.main(["-q", "tests"])` in a notebook from a Git folder).
# MAGIC - Break the function (remove the dedupe) and watch the test fail with a readable diff.

# COMMAND ----------

# MAGIC %md
# MAGIC ### src/bank/transforms.py

# COMMAND ----------

from pyspark.sql import DataFrame, functions as F

def clean_tx(df: DataFrame) -> DataFrame:
    return (df.withColumn("currency", F.upper(F.trim(F.coalesce("currency", F.lit("INR")))))
              .filter(F.col("amount") != 0)
              .dropDuplicates(["tx_id"]))

# COMMAND ----------

# MAGIC %md
# MAGIC ### tests/test_transforms.py

# COMMAND ----------

import pytest
from pyspark.sql import SparkSession
from pyspark.testing import assertDataFrameEqual, assertSchemaEqual
from bank.transforms import clean_tx

@pytest.fixture(scope="session")
def spark():
    return SparkSession.builder.master("local[1]").getOrCreate()

def test_clean_tx(spark):
    src = spark.createDataFrame([(1, " usd", 10.0), (1, " usd", 10.0), (2, None, 5.0), (3, "gbp", 0.0)], "tx_id INT, currency STRING, amount DOUBLE")
    expected = spark.createDataFrame([(1, "USD", 10.0), (2, "INR", 5.0)], "tx_id INT, currency STRING, amount DOUBLE")
    out = clean_tx(src)
    assertSchemaEqual(out.schema, expected.schema)
    assertDataFrameEqual(out, expected)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Nothing in the workspace.
