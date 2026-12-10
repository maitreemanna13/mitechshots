"""Synthetic, deterministic data for the Spark data skew lab.

A scaled-down copy of the chapter's banking scenario: a transactions fact table whose join key
(customer_id) is skewed in two ways, and a small customers dimension.

    20% of rows  customer_id is NULL (card payments with no linked customer)
    30% of rows  customer_id = 'C0000001' (one hot key: a payment aggregator account)
    10% of rows  customer_id = 'C0000002' (a second hot key)
    40% of rows  spread evenly over 8,000 ordinary customers (each about 15 rows)

Every value is derived from the row id with arithmetic, never from a random generator, so each run
produces exactly the same rows on any machine and any number of partitions.

Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

ROWS = 300_000          # transactions; the pattern, not the size, is what matters locally
CUSTOMERS = 20_000      # ordinary customers, plus the two hot accounts


def spark_session(app: str, **conf: str) -> SparkSession:
    """A small local session. AQE and broadcast joins are switched off unless a step turns them on,
    so the baseline shows the plain sort-merge join behaviour."""
    builder = (SparkSession.builder.master("local[4]").appName(app)
               .config("spark.ui.enabled", "false")
               .config("spark.sql.shuffle.partitions", "16")
               .config("spark.sql.adaptive.enabled", "false")
               .config("spark.sql.autoBroadcastJoinThreshold", "-1"))
    for key, value in conf.items():
        builder = builder.config(key, value)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def transactions(spark: SparkSession) -> DataFrame:
    bucket = F.col("id") % 10
    ordinary = F.concat(F.lit("C"), F.lpad(((F.col("id") * 7919) % CUSTOMERS + 3).cast("string"), 7, "0"))
    return (spark.range(ROWS)
            .withColumn("customer_id",
                        F.when(bucket < 2, F.lit(None).cast("string"))
                         .when(bucket < 5, F.lit("C0000001"))
                         .when(bucket == 5, F.lit("C0000002"))
                         .otherwise(ordinary))
            .withColumn("amount", ((F.col("id") * 37) % 10_000) / 100.0 + 1.0)
            .withColumnRenamed("id", "txn_id"))


def customers(spark: SparkSession) -> DataFrame:
    """One row per customer: C0000001 to C0020002 (the two hot accounts are C0000001 and C0000002)."""
    return (spark.range(1, CUSTOMERS + 3)
            .withColumn("customer_id", F.concat(F.lit("C"), F.lpad(F.col("id").cast("string"), 7, "0")))
            .withColumn("segment", F.when(F.col("id") <= 2, F.lit("aggregator"))
                                    .when(F.col("id") % 3 == 0, F.lit("retail"))
                                    .when(F.col("id") % 3 == 1, F.lit("business"))
                                    .otherwise(F.lit("private")))
            .drop("id"))
