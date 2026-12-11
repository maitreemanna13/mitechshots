"""Adaptive Query Execution lab: the same queries with AQE off and on, reading from the executed plan what
AQE changed at run time.

  1. Coalescing: 200 shuffle partitions of a small aggregate merged into fewer reduce partitions.
  2. Join switch: a join planned as sort-merge becomes a broadcast hash join once the real size is known.
  3. Skew join: a partition holding 40% of the rows is split into several tasks.

Every count printed is deterministic for this data and configuration (no timings). Results are checked equal
with AQE off and on.

Run:  python aqe_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark.sql import functions as F

from spark_metrics import executed_metrics, metric, spark_session

SHUFFLE_PARTITIONS = 200
FACT_ROWS = 1_000_000
HOT_ROWS = 400_000          # rows given key 0 in the skewed fact
KEYS = 1_000


def aggregate(spark):
    return spark.range(0, FACT_ROWS, numPartitions=8).groupBy((F.col("id") % KEYS).alias("k")).count()


def switch_join(spark):
    fact = spark.range(0, FACT_ROWS, numPartitions=8).select((F.col("id") % KEYS).alias("k"), "id")
    # The dimension is an aggregate: before it runs, Spark cannot know it has only 1,000 rows.
    dim = spark.range(0, 100_000, numPartitions=4).groupBy((F.col("id") % KEYS).alias("k")) \
        .agg(F.max("id").alias("latest"))
    return fact.join(dim, "k")


def skewed_join(spark):
    fact = spark.range(0, FACT_ROWS, numPartitions=8).select(
        F.when(F.col("id") < HOT_ROWS, 0).otherwise(F.col("id") % KEYS).alias("k"), "id")
    dim = spark.range(0, KEYS).select(F.col("id").alias("k"), (F.col("id") % 7).alias("category"))
    return fact.join(dim, "k")


JOINS = ("BroadcastHashJoin", "SortMergeJoin", "ShuffledHashJoin")


def describe(df) -> dict:
    nodes = executed_metrics(df)
    names = [n for n, _ in nodes]
    reads = [m for n, m in nodes if n == "AQEShuffleRead"]
    exchanges = [m for n, m in nodes if n == "Exchange"]
    return {
        'join': next((n for n in names if n.split('(')[0] in JOINS), '-'),
        # reduce-side partitions: what AQE reads, or the exchange's own partitions without AQE
        'reduce_partitions': [r.get('numPartitions') for r in reads] or [e.get('numPartitions') for e in exchanges],
        'coalesced': sum(r.get('numCoalescedPartitions', 0) for r in reads),
        'skewed': sum(r.get('numSkewedPartitions', 0) for r in reads),
        'splits': sum(r.get('numSkewedSplits', 0) for r in reads),
        'rows_shuffled': metric(nodes, "Exchange", "shuffleRecordsWritten"),
    }


def checksum(df):
    return tuple(df.agg(F.count("*"), F.sum("id"), F.sum("k")).first())


def largest_partition_rows(spark) -> int:
    """Rows in the biggest of the 200 hash partitions of the skewed fact: the work of its slowest task."""
    fact = skewed_join(spark).select("k", "id")
    return (fact.repartition(SHUFFLE_PARTITIONS, "k").withColumn("partition", F.spark_partition_id())
            .groupBy("partition").count().agg(F.max("count")).first()[0])


def run(spark, aqe: bool) -> dict:
    spark.conf.set("spark.sql.adaptive.enabled", str(aqe).lower())
    out = {'aggregate': describe(aggregate(spark))}
    # Join switch: broadcasting stays off for static planning; AQE may broadcast below its run-time threshold.
    spark.conf.set("spark.sql.adaptive.autoBroadcastJoinThreshold", "10MB")
    out['join switch'] = describe(switch_join(spark))
    sums = [checksum(switch_join(spark))]
    # Skew join: no broadcasting at all, so the join stays sort-merge and only skew handling can help.
    spark.conf.set("spark.sql.adaptive.autoBroadcastJoinThreshold", "-1")
    out['skewed join'] = describe(skewed_join(spark))
    sums += [checksum(skewed_join(spark)), checksum(aggregate(spark).withColumnRenamed("count", "id"))]
    out['checksums'] = tuple(sums)
    return out


def experiments(spark) -> dict:
    # Small byte targets so the effects appear with lab-sized data (defaults: 64 MB and 256 MB).
    spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "256KB")
    spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "256KB")
    r = {'off': run(spark, False), 'on': run(spark, True)}
    spark.conf.set("spark.sql.adaptive.enabled", "false")
    r['largest'] = largest_partition_rows(spark)
    return r


def main():
    spark = spark_session("spark-aqe", shuffle_partitions=SHUFFLE_PARTITIONS)
    r = experiments(spark)
    print(f"spark.sql.shuffle.partitions = {SHUFFLE_PARTITIONS}; fact {FACT_ROWS:,} rows, {KEYS:,} keys\n")
    print(f"{'query':<14}{'AQE':<5}{'join':<26}{'reduce partitions':<20}{'coalesced':>10}{'skewed':>8}"
          f"{'splits':>8}{'shuffled':>11}")
    print('-' * 102)
    for q in ('aggregate', 'join switch', 'skewed join'):
        for mode in ('off', 'on'):
            d = r[mode][q]
            parts = ' + '.join(str(p) for p in d['reduce_partitions'])
            print(f"{q:<14}{mode:<5}{d['join']:<26}{parts:<20}{d['coalesced']:>10}{d['skewed']:>8}"
                  f"{d['splits']:>8}{d['rows_shuffled']:>11,}")
    print(f"\nWithout AQE the largest of the {SHUFFLE_PARTITIONS} skewed-join partitions holds "
          f"{r['largest']:,} of {FACT_ROWS:,} fact rows.")
    print("Same results with AQE off and on:", r['off']['checksums'] == r['on']['checksums'])
    spark.stop()


if __name__ == '__main__':
    main()
