"""Case study lab: a scaled-down version of a pipeline that missed its SLA, fixed one step at a time.

The pipeline: daily revenue by merchant category and amount band for the last 7 days of card transactions.
Each step changes one thing; each is measured by the work Spark did, and every step must produce exactly the
same output as the original.

  v0 original     Python UDFs for the date window and amount band; sort-merge join to merchants
                  (one merchant has 30% of transactions); 100 output partitions
  v1 prune        built-in date filter: only 7 of 20 day partitions are read
  v2 built-ins    amount band with when/otherwise: no rows sent to Python
  v3 broadcast    broadcast the small merchant table: no join shuffle, so no skewed join task
  v4 output       size the output: 2 files instead of hundreds

Run:  python case_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import datetime as dt
import glob
import os
import shutil
import tempfile

from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType, StringType

from spark_metrics import busiest_reduce_task, executed_metrics, metric, spark_session

TRANSACTIONS = 100_000
DAYS = 20
MERCHANTS = 2_000
SHUFFLE_PARTITIONS = 48
HOT_SHARE = 0.30               # merchant 0 (a large marketplace) has 30% of transactions
FIRST_DAY = dt.date(2026, 11, 1)
WINDOW_START = FIRST_DAY + dt.timedelta(days=DAYS - 7)


def write_data(spark, root):
    tx = spark.range(0, TRANSACTIONS, numPartitions=8).select(
        F.col("id").alias("tx_id"),
        F.date_add(F.lit(FIRST_DAY.isoformat()).cast("date"), (F.col("id") % DAYS).cast("int")).alias("day"),
        F.when((F.col("id") / DAYS).cast("long") % 10 < 3, 0).otherwise((F.col("id") * 7919) % MERCHANTS).alias("merchant_id"),
        ((F.col("id") * 37) % 50_000 / 100.0).alias("amount"))
    merchants = spark.range(0, MERCHANTS).select(
        F.col("id").alias("merchant_id"),
        F.element_at(F.array(*[F.lit(c) for c in ("grocery", "fuel", "travel", "online", "dining")]),
                     (F.col("id") % 5 + 1).cast("int")).alias("category"),
        *[F.sha2(F.concat(F.lit(f"attr{i}"), F.col("id").cast("string")), 256).alias(f"attr_{i}")
          for i in range(6)])                                                  # wide columns nobody needs
    tx.repartition("day").write.partitionBy("day").parquet(os.path.join(root, "transactions"))
    merchants.coalesce(1).write.parquet(os.path.join(root, "merchants"))


def band_builtin(col):
    return (F.when(col < 50, "small").when(col < 200, "medium").otherwise("large"))


@F.udf(StringType())
def band_udf(amount):
    return "small" if amount < 50 else ("medium" if amount < 200 else "large")


@F.udf(BooleanType())
def in_window(day):
    return day >= WINDOW_START


def pipeline(spark, root, step: int):
    tx = spark.read.parquet(os.path.join(root, "transactions"))
    merchants = spark.read.parquet(os.path.join(root, "merchants"))
    if step >= 1:
        tx = tx.filter(F.col("day") >= F.lit(WINDOW_START.isoformat()).cast("date"))
    else:
        tx = tx.filter(in_window("day"))
    tx = tx.withColumn("band", band_builtin(F.col("amount")) if step >= 2 else band_udf("amount"))
    if step >= 3:
        # Spark already reads only merchant_id and category (column pruning); broadcasting is the change.
        joined = tx.join(F.broadcast(merchants), "merchant_id")
    else:
        joined = tx.join(merchants, "merchant_id")
    result = joined.groupBy("day", "category", "band").agg(F.count("*").alias("transactions"),
                                                           F.round(F.sum("amount"), 2).alias("revenue"))
    return result.repartition(2) if step >= 4 else result.repartition(100)


STEPS = ['v0 original', 'v1 prune', 'v2 built-ins', 'v3 broadcast', 'v4 output']


def checksum(df):
    row = F.crc32(F.concat_ws("|", *[F.col(c).cast("string") for c in sorted(df.columns)]))
    return tuple(df.agg(F.count("*"), F.sum(row)).first())


def measure(spark, root, step: int) -> dict:
    df = pipeline(spark, root, step)
    busiest = busiest_reduce_task(df, f"case-{step}")          # runs the query once ...
    nodes = executed_metrics(df, run=False)                     # ... and reads that run's plan metrics
    out = os.path.join(root, f"out_{step}")
    pipeline(spark, root, step).write.parquet(out)
    return {'partitions_read': metric(nodes, "Scan", "numPartitions"),
            'python_rows': metric(nodes, "BatchEvalPython", "pythonNumRowsReceived"),
            'rows_shuffled': metric(nodes, "Exchange", "shuffleRecordsWritten"),
            'busiest_task': busiest,
            'output_files': len(glob.glob(os.path.join(out, "part-*"))),
            'checksum': checksum(spark.read.parquet(out))}


def experiments(spark, root) -> dict:
    write_data(spark, root)
    return {'steps': {name: measure(spark, root, i) for i, name in enumerate(STEPS)}}


def main():
    spark = spark_session("spark-case-study", shuffle_partitions=SHUFFLE_PARTITIONS)
    root = tempfile.mkdtemp(prefix="case_lab_")
    try:
        r = experiments(spark, root)
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)
    print(f"{TRANSACTIONS:,} transactions over {DAYS} days; {MERCHANTS:,} merchants; merchant 0 has "
          f"{HOT_SHARE:.0%} of transactions; report window from {WINDOW_START}\n")
    head = (f"{'step':<15}{'partitions read':>16}{'rows to Python':>16}{'rows shuffled':>15}{'busiest task':>14}"
            f"{'output files':>14}")
    print(head)
    print('-' * len(head))
    for name, d in r['steps'].items():
        print(f"{name:<15}{d['partitions_read']:>16,}{d['python_rows']:>16,}{d['rows_shuffled']:>15,}"
              f"{d['busiest_task']:>14,}{d['output_files']:>14,}")
    sums = {d['checksum'] for d in r['steps'].values()}
    first = next(iter(r['steps'].values()))['checksum']
    print(f"\nEvery step writes the same {first[0]} rows with the same checksum:", len(sums) == 1)


if __name__ == '__main__':
    main()
