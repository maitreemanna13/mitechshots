"""Step 2: fix the skewed join three ways, and prove every fix returns exactly the same rows.

The required semantics are a LEFT join: every transaction is kept, including those with a NULL
customer_id (they simply get no segment). Each fix must preserve that.

  Fix A  isolate the NULL keys: they can never match, so they skip the join and are added back
  Fix B  Fix A + salt the hot keys: spread each hot key over SALTS sub-keys, replicate its dimension row
  Fix C  let Adaptive Query Execution split skewed partitions at run time (no code change)

The partition figures are row counts per shuffle partition (deterministic). Wall-clock timings are
deliberately not printed: on a laptop they say little about a cluster. Benchmark on your own cluster.

Run:  python fix_skew.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from statistics import median

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from lab_data import customers, spark_session, transactions

SALTS = 8          # sub-keys per hot key; size it from the hot key's share, see the chapter
PARTITIONS = 16


def partition_rows(df: DataFrame, *keys: str) -> list:
    """Rows per shuffle partition when df is hash-partitioned on keys (as a sort-merge join would)."""
    rows = (df.repartition(PARTITIONS, *keys)
              .groupBy(F.spark_partition_id().alias("p")).count().collect())
    return sorted(r["count"] for r in rows)


def report(label: str, sizes: list) -> None:
    print(f"{label:<34} largest {sizes[-1]:>7,}  median {median(sizes):>7,.0f}  "
          f"ratio {sizes[-1] / median(sizes):5.1f}x")


def same_rows(expected: DataFrame, actual: DataFrame) -> bool:
    """Multiset equality: the same rows, the same number of times, in any order."""
    cols = sorted(expected.columns)
    e, a = expected.select(cols), actual.select(cols)
    return e.exceptAll(a).count() == 0 and a.exceptAll(e).count() == 0


def summary(df: DataFrame) -> str:
    r = df.agg(F.count("*").alias("rows"), F.round(F.sum("amount"), 2).alias("amount"),
               F.count("segment").alias("matched")).collect()[0]
    return f"rows {r['rows']:,}  amount {r['amount']:,.2f}  matched {r['matched']:,}"


def main() -> None:
    spark = spark_session("skew-fix")
    txn, cust = transactions(spark), customers(spark)

    print("== Join semantics with NULL keys ==")
    print(f"inner join keeps {txn.join(cust, 'customer_id', 'inner').count():,} rows "
          f"(NULL keys never match, so they are dropped)")
    baseline = txn.join(cust, "customer_id", "left")
    print(f"left join keeps  {baseline.count():,} rows (NULL keys kept, segment is NULL)")
    print(f"baseline: {summary(baseline)}")

    print("\n== Rows per join partition ==")
    report("baseline (all rows hashed)", partition_rows(txn, "customer_id"))

    # Fix A: NULL keys can never satisfy customer_id = customer_id, so they need no shuffle at all.
    nulls = txn.filter(F.col("customer_id").isNull()).withColumn("segment", F.lit(None).cast("string"))
    keyed = txn.filter(F.col("customer_id").isNotNull())
    fix_a = keyed.join(cust, "customer_id", "left").unionByName(nulls)
    report("A: NULLs isolated", partition_rows(keyed, "customer_id"))

    # Fix B: find hot keys from the data (here: any key with more than 1% of the rows) and salt them.
    total = keyed.count()
    hot = [r["customer_id"] for r in keyed.groupBy("customer_id").count()
           .filter(F.col("count") > total * 0.01).orderBy("customer_id").collect()]
    is_hot = F.col("customer_id").isin(hot)
    keyed_s = keyed.withColumn("salt", F.when(is_hot, F.col("txn_id") % SALTS).otherwise(F.lit(0)))
    cust_s = cust.withColumn("salt", F.explode(F.when(is_hot, F.sequence(F.lit(0), F.lit(SALTS - 1)))
                                                .otherwise(F.array(F.lit(0)))))
    fix_b = (keyed_s.join(cust_s, ["customer_id", "salt"], "left").drop("salt")
             .unionByName(nulls))
    print(f"hot keys found: {', '.join(hot)}; dimension rows after salting: {cust_s.count():,} "
          f"(was {cust.count():,})")
    report("B: NULLs isolated + hot keys salted", partition_rows(keyed_s, "customer_id", "salt"))

    # Fix C: AQE splits any partition over skewedPartitionFactor x median and over the byte threshold.
    # The thresholds are lowered only because this demo's partitions are a few MB, not hundreds.
    spark.conf.set("spark.sql.adaptive.enabled", "true")
    spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
    spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "512KB")
    spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "512KB")
    fix_c = txn.join(cust, "customer_id", "left")

    def skew_split(query: DataFrame) -> bool:
        query.collect()
        # the final adaptive plan, read after execution (an internal API: fine for a lab, not for production code)
        return "SortMergeJoin(skew=true)" in query._jdf.queryExecution().executedPlan().toString()

    # AQE measures shuffle BYTES, after compression. If the query only needs the key column, the shuffle
    # carries one repeated string for the hot key, which compresses to almost nothing: no skew detected.
    key_only = skew_split(fix_c.groupBy("segment").count())
    with_payload = skew_split(fix_c.groupBy("segment").agg(F.sum("amount"), F.max("txn_id")))
    print(f"C: AQE split the skewed partition, key column only shuffled: {key_only}")
    print(f"C: AQE split the skewed partition, payload columns shuffled: {with_payload}")

    print("\n== Correctness: every fix against the baseline ==")
    for label, df in (("A", fix_a), ("B", fix_b), ("C", fix_c)):
        print(f"{label}: same rows as baseline: {same_rows(baseline, df)}  ({summary(df)})")
    spark.stop()


if __name__ == "__main__":
    main()
