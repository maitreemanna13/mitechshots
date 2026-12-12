"""Apache Iceberg in Spark: snapshots, hidden partitioning, partition evolution and merge-on-read deletes.

    python iceberg_lab.py

Needs PySpark 3.5, Java and the iceberg-spark-runtime-3.5_2.12 1.6.1 package (Spark downloads it on first run
into its local cache). Uses a Hadoop catalog in a temporary folder, removed afterwards.
"""
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession  # noqa: E402


def session(warehouse):
    spark = (SparkSession.builder.master('local[2]').appName('iceberg_lab')
             .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
             .config('spark.sql.shuffle.partitions', '2')
             .config('spark.sql.session.timeZone', 'UTC')
             .config('spark.jars.packages', 'org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.6.1')
             .config('spark.sql.extensions', 'org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions')
             .config('spark.sql.catalog.lab', 'org.apache.iceberg.spark.SparkCatalog')
             .config('spark.sql.catalog.lab.type', 'hadoop')
             .config('spark.sql.catalog.lab.warehouse', warehouse).getOrCreate())
    spark.sparkContext.setLogLevel('OFF')
    return spark


def one(spark, sql):
    return spark.sql(sql).first()[0]


def main():
    base = tempfile.mkdtemp(prefix='iceberg_lab_')
    spark = session(os.path.join(base, 'wh').replace('\\', '/'))
    t = 'lab.db.payments'
    try:
        spark.sql(f'''CREATE TABLE {t} (id INT, account STRING, amount DOUBLE, ts TIMESTAMP)
                      USING iceberg PARTITIONED BY (days(ts))''')
        spark.sql(f'''INSERT INTO {t} VALUES
            (1, 'a1', 10.0, TIMESTAMP '2026-03-01 09:00:00'), (2, 'a2', 20.0, TIMESTAMP '2026-03-01 15:00:00'),
            (3, 'a1', 30.0, TIMESTAMP '2026-03-02 10:00:00'), (6, 'a4', 60.0, TIMESTAMP '2026-03-02 12:00:00')''')
        spark.sql(f"INSERT INTO {t} VALUES (4, 'a3', 40.0, TIMESTAMP '2026-03-02 11:00:00')")

        print('== 1. Hidden partitioning: days(ts) ==')
        for r in spark.sql(f'SELECT partition.ts_day AS day, record_count FROM {t}.partitions ORDER BY day').collect():
            print(f'partition ts_day={r.day}: {r.record_count} rows')
        print('queries filter on ts, not on a separate date column:')
        q = spark.sql(f"SELECT * FROM {t} WHERE ts >= TIMESTAMP '2026-03-02 00:00:00'")
        print(f"  WHERE ts >= '2026-03-02' -> {q.count()} rows")

        print('\n== 2. Snapshots and time travel ==')
        snaps = spark.sql(f'SELECT snapshot_id, operation FROM {t}.snapshots ORDER BY committed_at').collect()
        for i, s in enumerate(snaps):
            print(f'snapshot {i + 1}: {s.operation}')
        first = snaps[0].snapshot_id
        print(f'rows now: {one(spark, f"SELECT count(*) FROM {t}")}; '
              f'rows at the first snapshot: {one(spark, f"SELECT count(*) FROM {t} VERSION AS OF {first}")}')

        print('\n== 3. Partition evolution: from days(ts) to hours(ts), without rewriting old data ==')
        spark.sql(f'ALTER TABLE {t} REPLACE PARTITION FIELD days(ts) WITH hours(ts)')
        spark.sql(f"INSERT INTO {t} VALUES (5, 'a2', 50.0, TIMESTAMP '2026-03-03 08:00:00')")
        for r in spark.sql(f'SELECT spec_id, count(*) AS files FROM {t}.files GROUP BY spec_id ORDER BY spec_id'
                           ).collect():
            print(f'partition spec {r.spec_id}: {r.files} data file(s)')
        print(f"rows on 2026-03-01 or later, across both specs: "
              f"{one(spark, f'SELECT count(*) FROM {t} WHERE ts >= TIMESTAMP {chr(39)}2026-03-01 00:00:00{chr(39)}')}")

        print('\n== 4. DELETE with copy-on-write, then with merge-on-read ==')
        def content():
            rows = spark.sql(f'SELECT content, count(*) AS n FROM {t}.files GROUP BY content ORDER BY content')
            kinds = {0: 'data', 1: 'position delete', 2: 'equality delete'}
            return ', '.join(f'{r.n} {kinds[r.content]}' for r in rows.collect())
        print(f'before: {content()}')
        spark.sql(f"DELETE FROM {t} WHERE id = 1")
        print(f'after DELETE id=1 (copy-on-write, the default): {content()}')
        spark.sql(f"ALTER TABLE {t} SET TBLPROPERTIES ('write.delete.mode'='merge-on-read')")
        spark.sql(f"DELETE FROM {t} WHERE id = 3")
        print(f'after DELETE id=3 (merge-on-read): {content()}')
        print(f'rows now: {one(spark, f"SELECT count(*) FROM {t}")}')
        r = spark.sql("""CALL lab.system.rewrite_data_files(table => 'db.payments',
                         options => map('delete-file-threshold', '1'))""").first()
        print(f'rewrite_data_files: {r.rewritten_data_files_count} data file(s) rewritten; now {content()}')
        r = spark.sql("""CALL lab.system.rewrite_position_delete_files(table => 'db.payments',
                         options => map('rewrite-all', 'true'))""").first()
        print(f'rewrite_position_delete_files: {r.rewritten_delete_files_count} rewritten, '
              f'{r.added_delete_files_count} added; now {content()}')
        print(f'rows still: {one(spark, f"SELECT count(*) FROM {t}")}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
