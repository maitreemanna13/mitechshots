"""Benchmarking lab: compare a baseline and an optimised version of the same query by the work Spark did
(deterministic counts), prove they return the same answer, and optionally time them properly.

Question: revenue by customer segment for the last 7 days of orders.
  baseline   date filter in a Python UDF (no partition pruning), sort-merge join, all columns read
  optimised  built-in date filter (pruned), broadcast join of the small customer table, only needed columns

Default output contains only counts, so it is identical on every run. With --timings the lab also runs each
version several times after a warm-up and prints median and range of wall-clock time; those numbers vary
from run to run and machine to machine, which is the point of reporting a range.

Run:  python benchmark_lab.py            (work metrics)
      python benchmark_lab.py --timings  (adds timings)
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import datetime as dt
import os
import shutil
import statistics
import sys
import tempfile
import time

from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType

from spark_metrics import executed_metrics, metric, spark_session

ORDERS = 600_000
DAYS = 30
CUSTOMERS = 2_000
FIRST_DAY = dt.date(2026, 11, 1)
LAST_WEEK_START = FIRST_DAY + dt.timedelta(days=DAYS - 7)


def write_data(spark, root):
    orders = spark.range(0, ORDERS, numPartitions=8).select(
        F.col("id").alias("order_id"),
        F.date_add(F.lit(FIRST_DAY.isoformat()).cast("date"), (F.col("id") % DAYS).cast("int")).alias("day"),
        ((F.col("id") * 7919) % CUSTOMERS).alias("customer_id"),
        ((F.col("id") * 37) % 20_000 / 100.0).alias("amount"),
        F.sha2(F.col("id").cast("string"), 256).alias("payload"))          # a wide column nobody needs
    customers = spark.range(0, CUSTOMERS).select(
        F.col("id").alias("customer_id"),
        F.element_at(F.array(*[F.lit(s) for s in ("retail", "smb", "enterprise", "public")]),
                     (F.col("id") % 4 + 1).cast("int")).alias("segment"))
    orders.repartition("day").write.partitionBy("day").parquet(os.path.join(root, "orders"))
    customers.coalesce(1).write.parquet(os.path.join(root, "customers"))


def baseline(spark, root):
    orders = spark.read.parquet(os.path.join(root, "orders"))
    customers = spark.read.parquet(os.path.join(root, "customers"))
    in_last_week = F.udf(lambda d: d >= LAST_WEEK_START, BooleanType())
    recent = orders.filter(in_last_week("day"))
    return recent.join(customers, "customer_id").groupBy("segment").agg(F.round(F.sum("amount"), 2).alias("revenue"))


def optimised(spark, root):
    orders = spark.read.parquet(os.path.join(root, "orders")).select("day", "customer_id", "amount")
    customers = spark.read.parquet(os.path.join(root, "customers"))
    recent = orders.filter(F.col("day") >= F.lit(LAST_WEEK_START.isoformat()).cast("date"))
    return recent.join(F.broadcast(customers), "customer_id").groupBy("segment") \
        .agg(F.round(F.sum("amount"), 2).alias("revenue"))


VERSIONS = {'baseline': baseline, 'optimised': optimised}


def work(df, group: str) -> dict:
    sc = df.sparkSession.sparkContext
    sc.setJobGroup(group, group)             # a group per measurement, so its jobs can be found afterwards
    try:
        nodes = executed_metrics(df)
    finally:
        sc.setLocalProperty("spark.jobGroup.id", None)
    tracker = sc.statusTracker()
    tasks = sum(tracker.getStageInfo(s).numTasks for j in tracker.getJobIdsForGroup(group)
                for s in tracker.getJobInfo(j).stageIds if tracker.getStageInfo(s))
    return {'partitions_read': metric(nodes, "Scan", "numPartitions"),
            'files_read': metric(nodes, "Scan", "numFiles"),
            'python_rows': metric(nodes, "BatchEvalPython", "pythonNumRowsReceived"),
            'shuffle_records': metric(nodes, "Exchange", "shuffleRecordsWritten"),
            'shuffle_bytes': metric(nodes, "Exchange", "dataSize"),
            'broadcast_rows': metric(nodes, "BroadcastExchange", "numOutputRows"),
            'tasks': tasks}


def answer(df):
    return sorted((r.segment, r.revenue) for r in df.collect())


def timings(spark, root, runs=5) -> dict:
    out = {}
    for name, build in VERSIONS.items():
        build(spark, root).write.format("noop").mode("overwrite").save()          # warm-up, not counted
        samples = []
        for _ in range(runs):
            start = time.perf_counter()
            build(spark, root).write.format("noop").mode("overwrite").save()
            samples.append(time.perf_counter() - start)
        out[name] = samples
    return out


def experiments(spark, root) -> dict:
    write_data(spark, root)
    return {'work': {n: work(b(spark, root), f"bench-{n}") for n, b in VERSIONS.items()},
            'answers': {n: answer(b(spark, root)) for n, b in VERSIONS.items()}}


def main():
    spark = spark_session("spark-benchmark")
    root = tempfile.mkdtemp(prefix="bench_lab_")
    try:
        r = experiments(spark, root)
        t = timings(spark, root) if "--timings" in sys.argv else None
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)
    w = r['work']
    print(f"{ORDERS:,} orders over {DAYS} days (one Parquet partition per day); {CUSTOMERS:,} customers")
    print(f"Question: revenue by segment since {LAST_WEEK_START} (last 7 days)\n")
    labels = [('partitions_read', 'day partitions read'), ('files_read', 'files read'),
              ('python_rows', 'rows sent to Python'), ('shuffle_records', 'rows shuffled'),
              ('shuffle_bytes', 'shuffle data (bytes, uncompressed)'), ('broadcast_rows', 'rows broadcast'),
              ('tasks', 'tasks run')]
    print(f"{'work metric':<38}{'baseline':>14}{'optimised':>14}")
    print('-' * 66)
    for key, label in labels:
        print(f"{label:<38}{w['baseline'][key]:>14,}{w['optimised'][key]:>14,}")
    same = r['answers']['baseline'] == r['answers']['optimised']
    print("\nSame answer from both versions:", same)
    for segment, revenue in r['answers']['optimised']:
        print(f"  {segment:<11}{revenue:>14,.2f}")
    if t:
        print("\nWall-clock seconds, 5 runs after a warm-up (varies by machine and run):")
        for name, s in t.items():
            print(f"  {name:<10} median {statistics.median(s):.2f}  min {min(s):.2f}  max {max(s):.2f}")


if __name__ == '__main__':
    main()
