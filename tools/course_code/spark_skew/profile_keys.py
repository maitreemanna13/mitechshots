"""Step 1: profile the join key before changing any code.

Answers three questions with numbers instead of guesses:
  1. Which key values dominate, and how many rows have a NULL key?
  2. How do the rows land in shuffle partitions when the join hashes on customer_id?
  3. How unbalanced is that (largest partition against the median)?

A sort-merge join hash-partitions both sides on the join key into spark.sql.shuffle.partitions
partitions, so repartition(n, key) reproduces the same row placement the join's shuffle would use.

Run:  python profile_keys.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from statistics import median

from pyspark.sql import functions as F

from lab_data import spark_session, transactions


def main() -> None:
    spark = spark_session("skew-profile")
    txn = transactions(spark)
    total = txn.count()

    print("== 1. Key distribution ==")
    top = (txn.groupBy("customer_id").count()
              .orderBy(F.desc("count"), F.asc_nulls_first("customer_id")).limit(4).collect())
    for row in top:
        key = "NULL" if row["customer_id"] is None else row["customer_id"]
        print(f"{key:>10}  {row['count']:>7,} rows  {row['count'] / total:6.1%}")
    distinct = txn.select("customer_id").distinct().count()
    print(f"{total:,} rows, {distinct:,} distinct keys (NULL counts as one)")

    print("\n== 2. Rows per shuffle partition, hashing on customer_id ==")
    parts = (txn.repartition(16, "customer_id")
                .groupBy(F.spark_partition_id().alias("partition"))
                .agg(F.count("*").alias("rows"),
                     F.countDistinct("customer_id").alias("keys"),
                     F.sum(F.col("customer_id").isNull().cast("int")).alias("null_rows"))
                .orderBy("partition").collect())
    for p in parts:
        print(f"partition {p['partition']:>2}: {p['rows']:>7,} rows  {p['keys']:>5,} non-NULL keys  {p['null_rows']:>7,} NULL")

    sizes = sorted(p["rows"] for p in parts)
    print("\n== 3. Imbalance ==")
    print(f"largest {sizes[-1]:,} rows, median {median(sizes):,.0f} rows, "
          f"ratio {sizes[-1] / median(sizes):.1f}x")
    print("All NULL keys hash to the same value, so every NULL row lands in one partition.")
    spark.stop()


if __name__ == "__main__":
    main()
