"""Migrating a Hive-style Parquet table to Delta, with reconciliation before cut-over.

    python migrate_lab.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Builds a partitioned Parquet table like one exported from HDFS,
copies it to a Delta table (CTAS) and converts a second copy in place (CONVERT TO DELTA), then reconciles counts and
order-independent checksums per partition and runs a dual-write day before cut-over.
"""
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402


def session():
    b = (SparkSession.builder.master('local[2]').appName('migrate_lab')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def profile(spark, source):
    """Per-partition row count, sum and an order-independent checksum of every row."""
    rows = spark.sql(f"""SELECT dt, count(*) AS n, sum(amount) AS total,
                                sum(crc32(concat_ws('|', id, account, amount))) AS checksum
                         FROM {source} GROUP BY dt ORDER BY dt""").collect()
    return {r.dt: (r.n, r.total, r.checksum) for r in rows}


def compare(a, b):
    keys = sorted(set(a) | set(b))
    return [k for k in keys if a.get(k) != b.get(k)]


def main():
    base = tempfile.mkdtemp(prefix='migrate_lab_')
    spark = session()
    try:
        legacy = os.path.join(base, 'hdfs_export', 'payments').replace('\\', '/')
        (spark.sql("""SELECT id, concat('a', id % 7) AS account, CAST(id % 97 AS DECIMAL(10, 2)) AS amount,
                             concat('2026-03-0', 1 + id % 3) AS dt FROM range(0, 3000) AS r(id)""")
         .write.partitionBy('dt').parquet(legacy))
        src = f'parquet.`{legacy}`'
        before = profile(spark, src)
        print('== 1. Legacy Parquet table (as exported from HDFS) ==')
        for dt, (n, total, _) in before.items():
            print(f'dt={dt}: {n} rows, amount {total}')

        print('\n== 2. Two ways to get to Delta ==')
        copy = os.path.join(base, 'lakehouse', 'payments').replace('\\', '/')
        spark.sql(f"CREATE TABLE delta.`{copy}` USING delta PARTITIONED BY (dt) AS SELECT * FROM {src}")
        inplace = os.path.join(base, 'inplace').replace('\\', '/')
        shutil.copytree(legacy, inplace)
        spark.sql(f"CONVERT TO DELTA parquet.`{inplace}` PARTITIONED BY (dt DATE)")      # Spark infers DATE from dt=...
        op = spark.sql(f'DESCRIBE HISTORY delta.`{inplace}`').first().operation
        print(f'CTAS copy: new files written; CONVERT TO DELTA: files kept, log added (history: {op})')

        print('\n== 3. Reconcile per partition: count, sum and checksum ==')
        for label, path in (('CTAS copy', copy), ('converted in place', inplace)):
            diff = compare(before, profile(spark, f'delta.`{path}`'))
            print(f'{label:20s} partitions that differ: {diff}')

        print('\n== 4. A load that silently dropped rows is caught ==')
        broken = os.path.join(base, 'broken').replace('\\', '/')
        spark.sql(f"""CREATE TABLE delta.`{broken}` USING delta PARTITIONED BY (dt) AS
                      SELECT * FROM {src} WHERE NOT (dt = '2026-03-02' AND id % 500 = 1)""")
        after = profile(spark, f'delta.`{broken}`')
        for dt in compare(before, after):
            print(f'dt={dt}: legacy {before[dt][0]} rows, lakehouse {after[dt][0]} rows')

        print('\n== 5. Dual-write day: both systems load the same new partition ==')
        new_day = "SELECT id, concat('a', id % 7) AS account, CAST(id % 97 AS DECIMAL(10, 2)) AS amount, " \
                  "DATE'2026-03-04' AS dt FROM range(3000, 3400) AS r(id)"
        spark.sql(new_day).write.mode('append').partitionBy('dt').parquet(legacy)
        spark.sql(f'INSERT INTO delta.`{copy}` {new_day}')
        diff = compare(profile(spark, f'parquet.`{legacy}`'), profile(spark, f'delta.`{copy}`'))
        print(f'partitions that differ after the dual-write day: {diff}')
        print(f'ready to cut over: {not diff}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
