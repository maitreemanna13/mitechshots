"""A plain Parquet folder (a data lake table) against a Delta table (a lakehouse table), under the same four events.

    python lake_lab.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Everything is written to a temporary folder and removed afterwards.
1. A job dies after writing one data file but before finishing.
2. A job appends rows whose amount column is a string.
3. Rows for one customer must be deleted.
4. An auditor asks what the table contained before the delete.
"""
import glob
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.errors import AnalysisException  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402

ROWS = [(1, 'c1', 10.0), (2, 'c2', 20.0), (3, 'c1', 30.0), (4, 'c3', 40.0)]
LATE = [(5, 'c2', 50.0), (6, 'c3', 60.0)]


def session():
    b = (SparkSession.builder.master('local[2]').appName('lake_lab')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def rows(spark, data, amount_type='double'):
    """A DataFrame from (id, customer, amount) tuples, built with SQL VALUES (no createDataFrame)."""
    vals = ', '.join(f"({i}, '{c}', {a!r})" if amount_type == 'string' else f"({i}, '{c}', CAST({a} AS DOUBLE))"
                     for i, c, a in data)
    return spark.sql(f'SELECT * FROM VALUES {vals} AS t(id, customer, amount)')


def summary(df):
    r = df.selectExpr('count(*) AS n', 'sum(amount) AS total').first()
    return f'{r.n} rows, total {r.total}'


def first_line(exc):
    return str(exc).strip().splitlines()[0][:100]


def main():
    base = tempfile.mkdtemp(prefix='lake_lab_')
    spark = session()
    try:
        lake, delta = os.path.join(base, 'lake'), os.path.join(base, 'delta')
        df = rows(spark, ROWS).coalesce(1)
        df.write.parquet(lake)
        df.write.format('delta').save(delta)
        print('== 0. Starting point ==')
        print(f'parquet folder: {summary(spark.read.parquet(lake))}')
        print(f'delta table   : {summary(spark.read.format("delta").load(delta))}')

        print('\n== 1. A job writes one data file, then dies before finishing ==')
        late = rows(spark, LATE).coalesce(1)
        staging = os.path.join(base, 'staging')
        late.write.parquet(staging)
        part = glob.glob(os.path.join(staging, 'part-*.parquet'))[0]
        shutil.copy(part, os.path.join(lake, 'part-99999-crashed.parquet'))
        shutil.copy(part, os.path.join(delta, 'part-99999-crashed.parquet'))
        print(f'parquet folder: {summary(spark.read.parquet(lake))}   <- half-finished job is visible')
        print(f'delta table   : {summary(spark.read.format("delta").load(delta))}   <- file not in the log, '
              'so not in the table')
        os.remove(os.path.join(lake, 'part-99999-crashed.parquet'))

        print('\n== 2. A job appends amount as a string ==')
        bad = rows(spark, [(7, 'c1', 'seventy')], 'string')
        bad.write.mode('append').parquet(lake)
        print('parquet folder: append accepted')
        try:
            spark.read.parquet(lake).selectExpr('sum(amount)').collect()
            print('parquet folder: read succeeded')
        except Exception as exc:                          # noqa: BLE001 - show whatever the reader raises
            print(f'parquet folder: reading now fails - {type(exc).__name__}')
        try:
            bad.write.format('delta').mode('append').save(delta)
            print('delta table   : append accepted')
        except AnalysisException as exc:
            print(f'delta table   : append rejected - {first_line(exc)}')
        for f in glob.glob(os.path.join(lake, 'part-*.parquet')):
            if spark.read.parquet(f).schema['amount'].dataType.simpleString() == 'string':
                os.remove(f)

        print('\n== 3. Delete customer c1 ==')
        print('parquet folder: no DELETE; rewrite every file that holds c1 and swap folders yourself')
        spark.sql(f"DELETE FROM delta.`{delta}` WHERE customer = 'c1'")
        print(f'delta table   : DELETE FROM ... WHERE customer = \'c1\' -> '
              f'{summary(spark.read.format("delta").load(delta))}')

        print('\n== 4. What did the table hold before the delete? ==')
        hist = spark.sql(f'DESCRIBE HISTORY delta.`{delta}`').select('version', 'operation').collect()
        for h in sorted(hist, key=lambda h: h.version):
            print(f'delta version {h.version}: {h.operation}')
        v0 = spark.read.format('delta').option('versionAsOf', 0).load(delta)
        print(f'delta table, version 0: {summary(v0)}')
        print('parquet folder: no history; only what is in the folder now')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
