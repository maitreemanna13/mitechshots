"""MERGE for CDC batches and SCD Type 2 on Delta.

    python merge_lab.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Works in a temporary folder, removed afterwards.
"""
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402

# A CDC batch: (id, name, city, op, seq). Several changes per key, out of order, and a delete.
BATCH = [
    (1, 'Asha', 'Leeds', 'u', 11),
    (1, 'Asha', 'York', 'u', 12),
    (2, 'Ben', 'Bath', 'd', 13),
    (3, 'Cai', 'Hull', 'i', 10),
    (1, 'Asha', 'Derby', 'u', 9),      # older than the change at seq 12
]


def session():
    b = (SparkSession.builder.master('local[2]').appName('merge_lab')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def values(rows):
    return ', '.join(f"({i}, '{n}', '{c}', '{o}', {s})" for i, n, c, o, s in rows)


def show(spark, sql):
    return [tuple(r) for r in spark.sql(sql).collect()]


def main():
    base = tempfile.mkdtemp(prefix='merge_lab_')
    spark = session()
    try:
        t = os.path.join(base, 'customers').replace('\\', '/')
        q = f'delta.`{t}`'
        spark.sql(f"CREATE TABLE {q} (id INT, name STRING, city STRING, seq INT) USING delta")
        spark.sql(f"INSERT INTO {q} VALUES (1, 'Asha', 'Bristol', 5), (2, 'Ben', 'Bath', 6)")
        spark.sql(f'CREATE OR REPLACE TEMP VIEW batch AS SELECT * FROM VALUES {values(BATCH)} '
                  'AS t(id, name, city, op, seq)')

        print('== 1. Naive MERGE straight from the batch ==')
        try:
            spark.sql(f"""MERGE INTO {q} t USING batch s ON t.id = s.id
                          WHEN MATCHED THEN UPDATE SET name = s.name, city = s.city, seq = s.seq
                          WHEN NOT MATCHED THEN INSERT (id, name, city, seq) VALUES (s.id, s.name, s.city, s.seq)""")
            print('accepted')
        except Exception as exc:                                    # noqa: BLE001
            msg = str(exc).strip().splitlines()[0]
            print(f'rejected: {type(exc).__name__}: {msg[:100]}')

        print('\n== 2. Keep the latest change per key, then MERGE with deletes and a sequence guard ==')
        spark.sql("""CREATE OR REPLACE TEMP VIEW latest AS
                     SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY id ORDER BY seq DESC) AS rn FROM batch)
                     WHERE rn = 1""")
        print(f'latest per key: {show(spark, "SELECT id, city, op, seq FROM latest ORDER BY id")}')
        m = spark.sql(f"""MERGE INTO {q} t USING latest s ON t.id = s.id
              WHEN MATCHED AND s.op = 'd' AND s.seq > t.seq THEN DELETE
              WHEN MATCHED AND s.op <> 'd' AND s.seq > t.seq THEN UPDATE SET name = s.name, city = s.city, seq = s.seq
              WHEN NOT MATCHED AND s.op <> 'd' THEN INSERT (id, name, city, seq) VALUES (s.id, s.name, s.city, s.seq)""")
        r = m.first()
        print(f'merge metrics: affected {r.num_affected_rows}, updated {r.num_updated_rows}, '
              f'deleted {r.num_deleted_rows}, inserted {r.num_inserted_rows}')
        print(f'table: {show(spark, f"SELECT id, city, seq FROM {q} ORDER BY id")}')
        spark.sql(f"""MERGE INTO {q} t USING latest s ON t.id = s.id
              WHEN MATCHED AND s.op = 'd' AND s.seq > t.seq THEN DELETE
              WHEN MATCHED AND s.op <> 'd' AND s.seq > t.seq THEN UPDATE SET name = s.name, city = s.city, seq = s.seq
              WHEN NOT MATCHED AND s.op <> 'd' THEN INSERT (id, name, city, seq) VALUES (s.id, s.name, s.city, s.seq)""")
        print(f'same batch applied again: {show(spark, f"SELECT id, city, seq FROM {q} ORDER BY id")}')

        print('\n== 3. SCD Type 2 with one MERGE (the staged-union pattern) ==')
        d = os.path.join(base, 'dim_customer').replace('\\', '/')
        dq = f'delta.`{d}`'
        spark.sql(f"""CREATE TABLE {dq} (id INT, city STRING, valid_from INT, valid_to INT, is_current BOOLEAN)
                      USING delta""")
        spark.sql(f"INSERT INTO {dq} VALUES (1, 'Bristol', 5, NULL, true), (2, 'Bath', 6, NULL, true)")
        spark.sql("""CREATE OR REPLACE TEMP VIEW changes AS
                     SELECT * FROM VALUES (1, 'York', 12), (2, 'Bath', 13), (3, 'Hull', 10) AS t(id, city, seq)""")
        scd2 = f"""MERGE INTO {dq} t
            USING (
              SELECT c.id AS merge_key, c.* FROM changes c
              UNION ALL
              SELECT NULL AS merge_key, c.* FROM changes c
              JOIN {dq} d ON c.id = d.id AND d.is_current AND d.city <> c.city
            ) s
            ON t.id = s.merge_key AND t.is_current
            WHEN MATCHED AND t.city <> s.city THEN UPDATE SET is_current = false, valid_to = s.seq
            WHEN NOT MATCHED THEN INSERT (id, city, valid_from, valid_to, is_current)
                                  VALUES (s.id, s.city, s.seq, NULL, true)"""
        spark.sql(scd2)
        for row in show(spark, f'SELECT * FROM {dq} ORDER BY id, valid_from'):
            print(f'  {row}')
        spark.sql(scd2)
        n = spark.sql(f'SELECT count(*) FROM {dq}').first()[0]
        print(f'rows after applying the same changes again: {n}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
