"""Delta table maintenance: OPTIMIZE, VACUUM, deletion vectors and liquid clustering.

    python maint_lab.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Works in a temporary folder, removed afterwards. File counts are
deterministic because every insert writes one file.
"""
import glob
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402


def session():
    b = (SparkSession.builder.master('local[1]').appName('maint_lab')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '1')
         # VACUUM lists files with this many tasks; the default of 10000 is far too many for a laptop
         .config('spark.sql.sources.parallelPartitionDiscovery.parallelism', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def short(exc):
    text = str(exc).strip().splitlines()[0]
    return text if len(text) <= 100 else text[:97] + '...'


def live_files(spark, q):
    return spark.sql(f'DESCRIBE DETAIL {q}').first().numFiles


def parquet_on_disk(path):
    """Data files only: checkpoints under _delta_log are not counted."""
    return len([p for p in glob.glob(os.path.join(path, '**', '*.parquet'), recursive=True)
                if '_delta_log' not in p])


def last_metrics(spark, q, *keys):
    m = spark.sql(f'DESCRIBE HISTORY {q} LIMIT 1').first().operationMetrics
    return ', '.join(f'{k}={m.get(k)}' for k in keys)


def main():
    base = tempfile.mkdtemp(prefix='maint_lab_')
    spark = session()
    try:
        t = os.path.join(base, 'events').replace('\\', '/')
        q = f'delta.`{t}`'
        spark.sql(f'CREATE TABLE {q} (id INT, device STRING, value INT) USING delta')
        for i in range(12):                                   # twelve small appends, one file each
            spark.sql(f"INSERT INTO {q} SELECT id, concat('d', id % 4), id FROM range({i * 100}, {i * 100 + 100}) "
                      "AS r(id)")
        print('== 1. Small files, then OPTIMIZE ==')
        print(f'live files after 12 appends: {live_files(spark, q)}')
        spark.sql(f'OPTIMIZE {q}')
        print(f'OPTIMIZE: {last_metrics(spark, q, "numRemovedFiles", "numAddedFiles")}')
        print(f'live files: {live_files(spark, q)}; parquet files on disk: {parquet_on_disk(t)} '
              '(old files stay until VACUUM)')

        print('\n== 2. VACUUM and time travel ==')
        try:
            spark.sql(f'VACUUM {q} RETAIN 0 HOURS')
            print('VACUUM RETAIN 0 HOURS: ran')
        except Exception as exc:                              # noqa: BLE001
            print(f'VACUUM RETAIN 0 HOURS: refused - {short(exc)}')
        spark.conf.set('spark.databricks.delta.retentionDurationCheck.enabled', 'false')
        dry = spark.sql(f'VACUUM {q} RETAIN 0 HOURS DRY RUN').count()
        print(f'with the safety check disabled (lab only), DRY RUN lists {dry} files to delete')
        print(f'version 5 readable before VACUUM: {spark.read.format("delta").option("versionAsOf", 5).load(t).count()}'
              ' rows')
        spark.sql(f'VACUUM {q} RETAIN 0 HOURS')
        print(f'parquet files on disk after VACUUM: {parquet_on_disk(t)}')
        v5 = spark.read.format('delta').option('versionAsOf', 5).load(t)
        print(f'version 5 after VACUUM, count(*): {v5.count()}   <- answered from the log statistics, no file opened')
        try:
            v5.selectExpr('sum(value)').collect()
            print('version 5 after VACUUM, sum(value): still readable')
        except Exception as exc:                              # noqa: BLE001
            print(f'version 5 after VACUUM, sum(value): fails ({type(exc).__name__}); its data files are gone')
        spark.conf.set('spark.databricks.delta.retentionDurationCheck.enabled', 'true')

        print('\n== 3. DELETE without and with deletion vectors ==')
        for dv in ('false', 'true'):
            p = os.path.join(base, f'dv_{dv}').replace('\\', '/')
            pq = f'delta.`{p}`'
            spark.sql(f"""CREATE TABLE {pq} (id INT, device STRING) USING delta
                          TBLPROPERTIES ('delta.enableDeletionVectors' = '{dv}')""")
            spark.sql(f"INSERT INTO {pq} SELECT id, concat('d', id % 4) FROM range(0, 1000) AS r(id)")
            spark.sql(f'DELETE FROM {pq} WHERE id = 7')
            print(f'deletion vectors {dv:5s}: {last_metrics(spark, pq, "numRemovedFiles", "numAddedFiles", "numDeletionVectorsAdded", "numDeletedRows")}')

        # OPTIMIZE in open-source Delta 3.2 fails with a single clustering column, so this table uses two
        print('\n== 4. Liquid clustering ==')
        c = os.path.join(base, 'clustered').replace('\\', '/')
        cq = f'delta.`{c}`'
        try:
            spark.sql(f'CREATE TABLE {cq} (id INT, device STRING) USING delta CLUSTER BY (device, id)')
            for i in range(4):
                spark.sql(f"INSERT INTO {cq} SELECT id, concat('d', id % 4) FROM range({i * 50}, {i * 50 + 50}) "
                          "AS r(id)")
            cols = spark.sql(f'DESCRIBE DETAIL {cq}').first()
            print(f'clustering columns: {cols.clusteringColumns}')
            spark.sql(f'OPTIMIZE {cq}')
            print(f'OPTIMIZE on a clustered table: {last_metrics(spark, cq, "numRemovedFiles", "numAddedFiles")}')
        except Exception as exc:                              # noqa: BLE001
            print(f'CLUSTER BY: not available here - {short(exc)}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
