"""Delta schema enforcement, schema evolution, column mapping and the Change Data Feed.

    python schema_lab.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Works in a temporary folder, removed afterwards.
"""
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.errors import AnalysisException  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402


def session():
    b = (SparkSession.builder.master('local[2]').appName('schema_lab')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def short(exc):
    text = str(exc).strip().splitlines()[0].split(' (Table ID')[0]      # the table ID is random
    return text if len(text) <= 110 else text[:107] + '...'


def cols(spark, path):
    return ', '.join(f'{f.name} {f.dataType.simpleString()}' for f in spark.read.format('delta').load(path).schema)


def main():
    base = tempfile.mkdtemp(prefix='schema_lab_')
    spark = session()
    try:
        t = os.path.join(base, 'customers').replace('\\', '/')
        q = f'delta.`{t}`'
        spark.sql(f"CREATE TABLE {q} (id INT, name STRING, tier STRING) USING delta")
        spark.sql(f"INSERT INTO {q} VALUES (1, 'Asha', 'gold'), (2, 'Ben', 'silver')")

        print('== 1. Schema enforcement ==')
        extra = spark.sql("SELECT 3 AS id, 'Cai' AS name, 'gold' AS tier, 'GB' AS country")
        try:
            extra.write.format('delta').mode('append').save(t)
            print('append with an extra column: accepted')
        except AnalysisException as exc:
            print(f'append with an extra column: rejected - {short(exc)}')
        wrong = spark.sql("SELECT 'four' AS id, 'Dee' AS name, 'gold' AS tier")
        try:
            wrong.write.format('delta').mode('append').save(t)
            print('append with id as a string: accepted')
        except AnalysisException as exc:
            print(f'append with id as a string: rejected - {short(exc)}')

        print('\n== 2. Schema evolution with mergeSchema ==')
        extra.write.format('delta').mode('append').option('mergeSchema', 'true').save(t)
        print(f'schema now: {cols(spark, t)}')
        rows = spark.sql(f'SELECT id, country FROM {q} ORDER BY id').collect()
        print(f'existing rows get NULL: {[(r.id, r.country) for r in rows]}')

        print('\n== 3. Rename and drop a column (needs column mapping) ==')
        try:
            spark.sql(f'ALTER TABLE {q} RENAME COLUMN tier TO loyalty_tier')
            print('rename without column mapping: accepted')
        except Exception as exc:                                   # noqa: BLE001
            print(f'rename without column mapping: rejected - {type(exc).__name__}')
        spark.sql(f"""ALTER TABLE {q} SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name',
                      'delta.minReaderVersion' = '2', 'delta.minWriterVersion' = '5')""")
        spark.sql(f'ALTER TABLE {q} RENAME COLUMN tier TO loyalty_tier')
        spark.sql(f'ALTER TABLE {q} DROP COLUMN country')
        print(f'after rename and drop: {cols(spark, t)}')
        hist = spark.sql(f'DESCRIBE HISTORY {q}').select('version', 'operation').collect()
        print('history: ' + ', '.join(f'{h.version} {h.operation}' for h in sorted(hist, key=lambda h: h.version)))

        print('\n== 4. Change Data Feed ==')
        c = os.path.join(base, 'accounts').replace('\\', '/')
        cq = f'delta.`{c}`'
        spark.sql(f"""CREATE TABLE {cq} (id INT, balance INT) USING delta
                      TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')""")
        spark.sql(f'INSERT INTO {cq} VALUES (1, 100), (2, 200), (3, 300)')
        spark.sql(f'UPDATE {cq} SET balance = 250 WHERE id = 2')
        spark.sql(f'DELETE FROM {cq} WHERE id = 3')
        spark.sql(f"""MERGE INTO {cq} t USING (SELECT 1 AS id, 120 AS balance UNION ALL SELECT 4, 400) s
                      ON t.id = s.id WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")
        changes = (spark.read.format('delta').option('readChangeFeed', 'true').option('startingVersion', 1).load(c)
                   .select('id', 'balance', '_change_type', '_commit_version').collect())
        for r in sorted(changes, key=lambda r: (r._commit_version, r.id, r._change_type)):
            print(f'version {r._commit_version}: id {r.id} balance {r.balance:>3d} {r._change_type}')
        since2 = (spark.read.format('delta').option('readChangeFeed', 'true').option('startingVersion', 3)
                  .load(c).count())
        print(f'change rows from version 3 onwards (what an incremental consumer reads next): {since2}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
