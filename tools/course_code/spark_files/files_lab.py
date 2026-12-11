"""Files lab: small files, partition pruning, compaction and caching, measured from the scan node of each
executed plan (files read, table partitions read, scan tasks, rows).

  1. The same 240,000 rows as 480 small files and, after compaction, as 4 files with identical contents.
  2. A table partitioned by day (30 days): which filters prune partitions and which read everything.
  3. The same query on a filtered DataFrame without and with cache(): the cached run reads no files.

Run:  python files_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import os
import shutil
import tempfile

from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType

from spark_metrics import executed_metrics, metric, spark_session

ROWS = 240_000
DAYS = 30
SMALL_FILES = 480


def events(spark):
    return spark.range(0, ROWS, numPartitions=8).select(
        "id",
        F.date_add(F.lit("2026-01-01").cast("date"), (F.col("id") % DAYS).cast("int")).alias("day"),
        (F.col("id") % 50).alias("store"),
        ((F.col("id") * 37) % 10_000 / 100.0).alias("amount"))


def scan(df) -> dict:
    nodes = executed_metrics(df)
    return {'files': metric(nodes, "Scan", "numFiles"),
            'table_partitions': metric(nodes, "Scan", "numPartitions"),
            'rows_scanned': metric(nodes, "Scan", "numOutputRows"),
            'tasks': df._jdf.queryExecution().executedPlan().execute().getNumPartitions(),
            'cache_scan': any(n.startswith("InMemoryTableScan") for n, _ in nodes)}


def checksum(df):
    row = F.crc32(F.concat_ws("|", *[F.col(c).cast("string") for c in sorted(df.columns)]))
    return tuple(df.agg(F.count("*"), F.sum(row)).first())


def small_vs_compacted(spark, root) -> dict:
    small, compact = os.path.join(root, "small"), os.path.join(root, "compact")
    events(spark).repartition(SMALL_FILES).write.parquet(small)
    # compaction: read the small files and rewrite them as a few larger ones
    spark.read.parquet(small).repartition(4).write.parquet(compact)
    s, c = spark.read.parquet(small), spark.read.parquet(compact)
    return {'small': scan(s), 'compacted': scan(c), 'same_rows': checksum(s) == checksum(c)}


def pruning(spark, root) -> dict:
    path = os.path.join(root, "by_day")
    events(spark).repartition("day").write.partitionBy("day").parquet(path)
    t = spark.read.parquet(path)
    is_weekend = F.udf(lambda d: d.weekday() >= 5, BooleanType())
    queries = {
        'no filter': t,
        "day = '2026-01-15'": t.filter(F.col("day") == "2026-01-15"),
        "day between 01-10 and 01-16": t.filter(F.col("day").between("2026-01-10", "2026-01-16")),
        'dayofweek(day) in (1, 7)': t.filter(F.dayofweek("day").isin(1, 7)),
        'store = 7 (not a partition column)': t.filter(F.col("store") == 7),
        'Python UDF on day': t.filter(is_weekend("day")),
    }
    out = {}
    for name, q in queries.items():
        out[name] = scan(q)
        out[name]['rows_returned'] = q.count()
    return out


def caching(spark, root) -> dict:
    base = spark.read.parquet(os.path.join(root, "compact")).filter("store < 10")
    query = lambda df: df.groupBy("day").agg(F.sum("amount"))
    uncached = scan(query(base))
    cached = base.cache()
    cached.count()                                  # cache() is lazy: an action fills it
    from_cache = scan(query(cached))
    cached.unpersist(blocking=True)
    return {'uncached': uncached, 'cached': from_cache}


def experiments(spark, root) -> dict:
    return {'files': small_vs_compacted(spark, root), 'pruning': pruning(spark, root), 'cache': caching(spark, root)}


def main():
    spark = spark_session("spark-files")
    root = tempfile.mkdtemp(prefix="files_lab_")
    try:
        r = experiments(spark, root)
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)
    f = r['files']
    print(f"1. {ROWS:,} rows written as {SMALL_FILES} small files and as 4 compacted files\n")
    print(f"{'layout':<12}{'files read':>11}{'scan tasks':>12}{'rows':>10}")
    for name in ('small', 'compacted'):
        d = f[name]
        print(f"{name:<12}{d['files']:>11,}{d['tasks']:>12,}{d['rows_scanned']:>10,}")
    print("   compacted copy has identical rows:", f['same_rows'])
    print(f"\n2. Table partitioned by day ({DAYS} days)\n")
    print(f"{'filter':<38}{'day partitions read':>20}{'files read':>12}{'rows returned':>15}")
    for name, d in r['pruning'].items():
        print(f"{name:<38}{d['table_partitions']:>20}{d['files']:>12}{d['rows_returned']:>15,}")
    c = r['cache']
    print("\n3. The same query on a filtered DataFrame, without and with cache()")
    for name in ('uncached', 'cached'):
        print(f"   {name:<9}: files read {c[name]['files']}, plan reads the in-memory cache: {c[name]['cache_scan']}")


if __name__ == '__main__':
    main()
