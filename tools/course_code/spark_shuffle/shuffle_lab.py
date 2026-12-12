"""Shuffles, spills and serialization lab.

Measures, from the executed plan's metrics (deterministic counts, no timings):
  1 partial aggregation    groupBy shuffles one row per key per map task, not every row
  2 shuffle width          the same rows shuffled with all columns or only the needed ones (dataSize)
  3 shuffle blocks         map tasks x reduce partitions: why too many shuffle partitions hurts
  4 spill                  a sort forced to spill to disk (spillSize above zero) with identical results
  5 JVM to Python          rows that cross into a Python worker: none for built-ins, every row for a UDF

Run:  python shuffle_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark.sql import functions as F
from pyspark.sql.types import LongType

from spark_metrics import executed_metrics, metric, spark_session

ROWS = 1_000_000
MAP_PARTITIONS = 8
KEYS = 1_000
UDF_ROWS = 100_000          # rows used for the Python UDF comparison (Python is slow row by row)
SORT_ROWS = 300_000         # rows in the sort experiment (collected to the driver for a checksum)
SPILL_THRESHOLD = 20_000      # rows held by a sorter before it is forced to spill (an internal test setting)


def data(spark):
    return (spark.range(0, ROWS, numPartitions=MAP_PARTITIONS)
            .withColumn("k", (F.col("id") * 7919) % KEYS)
            .withColumn("amount", (F.col("id") % 10_000) / 100.0)
            .withColumn("payload", F.lit("x" * 60)))


def exchange(nodes):
    return {'records': metric(nodes, "Exchange", "shuffleRecordsWritten"),
            'data_size': metric(nodes, "Exchange", "dataSize"),
            'blocks': metric(nodes, "Exchange", "localBlocksFetched")}


def shuffle_experiments(spark) -> dict:
    df = data(spark)
    out = {}
    # 1 partial aggregation: map-side combine before the shuffle
    out['groupBy'] = exchange(executed_metrics(df.groupBy("k").agg(F.sum("amount"))))
    out['repartition_then_groupBy'] = exchange(executed_metrics(
        df.repartition(16, "k").groupBy("k").agg(F.sum("amount"))))
    # 2 width: same repartition, all columns versus the two needed
    out['wide'] = exchange(executed_metrics(df.repartition(16, "k")))
    out['narrow'] = exchange(executed_metrics(df.select("k", "amount").repartition(16, "k")))
    # 3 blocks: 8 map tasks x N reduce partitions
    out['blocks_16'] = exchange(executed_metrics(df.select("k").repartition(16, "k")))['blocks']
    out['blocks_200'] = exchange(executed_metrics(df.select("k").repartition(200, "k")))['blocks']
    # 5 JVM to Python
    plus_one = F.udf(lambda x: x + 1, LongType())
    small = df.filter(F.col("id") < UDF_ROWS)
    builtin = small.select((F.col("id") + 1).alias("v"))
    python = small.select(plus_one("id").alias("v"))
    b_nodes, p_nodes = executed_metrics(builtin), executed_metrics(python)
    out['python_rows_builtin'] = metric(b_nodes, "BatchEvalPython", "pythonNumRowsReceived")
    out['python_rows_udf'] = metric(p_nodes, "BatchEvalPython", "pythonNumRowsReceived")
    out['same_sum'] = (builtin.agg(F.sum("v")).first()[0] == python.agg(F.sum("v")).first()[0])
    return out


def sort_experiment(spark) -> dict:
    """4: sort within 16 partitions; returns whether the sort spilled and a checksum of the order."""
    df = data(spark).filter(F.col("id") < SORT_ROWS).select("id", "k")
    q = df.repartition(16, "k").sortWithinPartitions("k", "id")
    rows = q.collect()
    nodes = executed_metrics(q, run=False)
    # checksum of the sorted output: position-weighted, so any ordering difference changes it
    checksum = sum((i % 997) * r["id"] for i, r in enumerate(rows)) % 1_000_000_007
    return {'spilled': metric(nodes, "Sort", "spillSize") > 0, 'rows': len(rows), 'checksum': checksum}


def run_all() -> dict:
    spark = spark_session("spark-shuffle")
    out = shuffle_experiments(spark)
    out['sort_default'] = sort_experiment(spark)
    spark.stop()
    # The spill threshold is read when the application starts, so it needs a new session.
    spark = spark_session("spark-shuffle-spill",
                          spark__shuffle__spill__numElementsForceSpillThreshold=str(SPILL_THRESHOLD))
    out['sort_forced'] = sort_experiment(spark)
    spark.stop()
    return out


def main():
    r = run_all()
    print(f"{ROWS:,} rows, {MAP_PARTITIONS} map tasks, {KEYS} keys\n")
    g, rg = r['groupBy'], r['repartition_then_groupBy']
    print("1 Partial aggregation (shuffle records written)")
    print(f"   groupBy(k).sum                 {g['records']:>9,}   (one per key per map task: {MAP_PARTITIONS} x {KEYS})")
    print(f"   repartition(k), then groupBy   {rg['records']:>9,}   (every row)")
    print("2 Shuffle width (uncompressed row bytes shuffled, dataSize)")
    print(f"   all 4 columns                  {r['wide']['data_size']:>12,}")
    print(f"   only k and amount              {r['narrow']['data_size']:>12,}")
    print("3 Shuffle blocks fetched = map tasks x reduce partitions")
    print(f"   16 partitions                  {r['blocks_16']:>9,}")
    print(f"   200 partitions                 {r['blocks_200']:>9,}")
    d, f = r['sort_default'], r['sort_forced']
    print(f"4 Spill during sortWithinPartitions ({SORT_ROWS:,} rows)")
    print(f"   default settings               spilled {d['spilled']}   rows {d['rows']:,}   checksum {d['checksum']}")
    print(f"   forced spill every {SPILL_THRESHOLD:,} rows  spilled {f['spilled']}   rows {f['rows']:,}   "
          f"checksum {f['checksum']}")
    print(f"5 Rows sent to a Python worker ({UDF_ROWS:,}-row input)")
    print(f"   built-in expression            {r['python_rows_builtin']:>9,}")
    print(f"   Python UDF                     {r['python_rows_udf']:>9,}")
    print(f"   same result                    {r['same_sum']}")


if __name__ == '__main__':
    main()
