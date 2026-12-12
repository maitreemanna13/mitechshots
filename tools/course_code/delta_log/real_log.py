"""Read the transaction log of a real Delta table and compare it with the model.

    python real_log.py

Needs PySpark 3.5, delta-spark 3.2 and Java. Creates a partitioned table, appends, deletes, optimises, and appends
until a checkpoint is written, printing the actions in each commit file.
"""
import glob
import json
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from delta import configure_spark_with_delta_pip  # noqa: E402
from pyspark.sql import SparkSession  # noqa: E402


def session():
    b = (SparkSession.builder.master('local[2]').appName('real_log')
         .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog'))
    spark = configure_spark_with_delta_pip(b).getOrCreate()
    spark.sparkContext.setLogLevel('OFF')
    return spark


def commit(path, version):
    with open(os.path.join(path, '_delta_log', f'{version:020d}.json')) as f:
        return [json.loads(line) for line in f if line.strip()]


def describe(actions):
    kinds = {}
    for a in actions:
        k = next(iter(a))
        kinds[k] = kinds.get(k, 0) + 1
    info = next(a['commitInfo'] for a in actions if 'commitInfo' in a)
    adds = [a['add'] for a in actions if 'add' in a]
    change = sorted({str(a['dataChange']).lower() for a in adds})
    parts = ', '.join(f'{k} x{n}' for k, n in sorted(kinds.items()))
    extra = f'; add dataChange={"/".join(change)}' if adds else ''
    return (f'{info["operation"]:9s} {parts}; isBlindAppend={info.get("isBlindAppend")}; '
            f'isolationLevel={info.get("isolationLevel")}{extra}')


def main():
    base = tempfile.mkdtemp(prefix='real_log_')
    spark = session()
    try:
        t = os.path.join(base, 'sales')
        q = f'delta.`{t}`'
        spark.sql(f"CREATE TABLE {q} (id INT, d STRING) USING delta PARTITIONED BY (d)")
        spark.sql(f"INSERT INTO {q} VALUES (1, 'd1'), (2, 'd2')")
        spark.sql(f"INSERT INTO {q} VALUES (3, 'd1')")
        spark.sql(f"DELETE FROM {q} WHERE d = 'd2'")
        spark.sql(f"OPTIMIZE {q} WHERE d = 'd1'")
        print('== Commits of a real Delta table ==')
        for v in range(5):
            print(f'version {v}: {describe(commit(t, v))}')
        meta = next(a['metaData'] for a in commit(t, 0) if 'metaData' in a)
        print(f'version 0 metaData partitionColumns: {meta["partitionColumns"]}')
        first_add = next(a['add'] for a in commit(t, 1) if 'add' in a)
        print(f'an add action carries: {", ".join(sorted(first_add))}')

        for i in range(6):
            spark.sql(f"INSERT INTO {q} VALUES ({10 + i}, 'd3')")
        log = os.path.join(t, '_delta_log')
        cps = sorted(os.path.basename(p) for p in glob.glob(os.path.join(log, '*.checkpoint.parquet')))
        with open(os.path.join(log, '_last_checkpoint')) as f:
            last = json.load(f)
        print('\n== After 11 commits (versions 0 to 10) ==')
        print(f'checkpoint files: {cps}')
        print(f'_last_checkpoint version: {last["version"]}')
        rows = spark.read.format('delta').load(t).count()
        v4 = spark.read.format('delta').option('versionAsOf', 4).load(t).count()
        print(f'rows now: {rows}; rows at version 4: {v4}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
