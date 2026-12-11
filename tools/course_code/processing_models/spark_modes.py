"""One aggregation, three ways of running it: batch, streaming micro-batches, and incremental scheduled runs.

    python spark_modes.py

Needs PySpark 3.5 and Java. Shows that the same files give the same totals whether read in one batch job, in four
micro-batches, or in two scheduled availableNow runs sharing a checkpoint, and which queries Spark's experimental
continuous mode accepts. Only acceptance is checked; the continuous query is stopped at once, so no timings appear.
"""
import json
import os
import shutil
import sys
import tempfile

os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, functions as F  # noqa: E402
from pyspark.errors import AnalysisException  # noqa: E402

FILES = [  # one list per file: (account, amount)
    [('acct-1', 10), ('acct-2', 5), ('acct-1', 7)],
    [('acct-3', 40), ('acct-2', 15)],
    [('acct-1', 3), ('acct-3', 2), ('acct-4', 60)],
    [('acct-2', 30), ('acct-4', 1)],
]
SCHEMA = 'account string, amount int'


def session():
    spark = (SparkSession.builder.master('local[2]').appName('spark_modes')
             .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
             .config('spark.sql.shuffle.partitions', '2')
             .config('spark.sql.session.timeZone', 'UTC').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def write_file(folder, i, rows):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f'part-{i}.json')
    with open(path, 'w') as f:
        for acct, amt in rows:
            f.write(json.dumps({'account': acct, 'amount': amt}) + '\n')
    os.utime(path, (1_700_000_000 + i, 1_700_000_000 + i))


def totals(df):
    return df.groupBy('account').agg(F.sum('amount').alias('total'), F.count('*').alias('n'))


def show(rows):
    return ', '.join(f'{a} {t} ({n})' for a, t, n in sorted(rows))


def streamed(spark, src, ck, per_trigger=None):
    """Runs an availableNow query on src with checkpoint ck. Returns (final totals, input rows per batch)."""
    reader = spark.readStream.schema(SCHEMA)
    if per_trigger:
        reader = reader.option('maxFilesPerTrigger', per_trigger)
    latest = {}

    def keep(df, batch_id):
        latest['rows'] = [(r.account, r.total, r.n) for r in df.collect()]   # one action per batch

    q = (totals(reader.json(src)).writeStream.outputMode('complete').foreachBatch(keep)
         .option('checkpointLocation', ck).trigger(availableNow=True).start())
    q.awaitTermination()
    return latest.get('rows', []), [p['numInputRows'] for p in q.recentProgress]


def first_line(exc):
    text = str(exc).strip().splitlines()[0]
    return text if len(text) <= 110 else text[:107] + '...'


def main():
    base = tempfile.mkdtemp(prefix='spark_modes_')
    spark = session()
    try:
        src = os.path.join(base, 'in')
        for i, rows in enumerate(FILES):
            write_file(src, i, rows)

        print('== 1. The same four files, three ways ==')
        batch = [(r.account, r.total, r.n) for r in totals(spark.read.schema(SCHEMA).json(src)).collect()]
        print(f'batch job (spark.read)             : {show(batch)}')
        one, sizes_one = streamed(spark, src, os.path.join(base, 'ck1'))
        print(f'availableNow, all files at once    : {show(one)}   input rows per batch {sizes_one}')
        four, sizes_four = streamed(spark, src, os.path.join(base, 'ck4'), per_trigger=1)
        print(f'availableNow, one file per batch   : {show(four)}   input rows per batch {sizes_four}')
        print(f'all three equal: {sorted(batch) == sorted(one) == sorted(four)}')

        print('\n== 2. Incremental scheduled runs: same checkpoint, new data between runs ==')
        src2 = os.path.join(base, 'in2')
        for i, rows in enumerate(FILES[:2]):
            write_file(src2, i, rows)
        ck = os.path.join(base, 'ck_sched')
        run1, sizes1 = streamed(spark, src2, ck)
        print(f'run 1 (files 0-1): input rows per batch {sizes1}  totals {show(run1)}')
        for i, rows in enumerate(FILES[2:], start=2):
            write_file(src2, i, rows)
        run2, sizes2 = streamed(spark, src2, ck)
        print(f'run 2 (files 2-3 added): input rows per batch {sizes2}  totals {show(run2)}')
        print(f'run 2 read only the new files: {sum(sizes2) == sum(len(f) for f in FILES[2:])}')
        print(f'run 2 totals equal the full batch job: {sorted(run2) == sorted(batch)}')

        print('\n== 3. What continuous processing accepts and refuses (checked when the query starts) ==')
        rate = spark.readStream.format('rate').option('rowsPerSecond', 1).load()
        cases = [
            ('map and filter on the rate source', rate.where('value % 2 = 0').select((F.col('value') * 10)
                                                                                     .alias('x')), 'append'),
            ('aggregation on the rate source', rate.groupBy().count(), 'complete'),
            ('file source', spark.readStream.schema(SCHEMA).json(src), 'append'),
        ]
        for n, (label, df, mode) in enumerate(cases):
            try:
                q = (df.writeStream.format('memory').queryName(f'cont_{n}').outputMode(mode)
                     .option('checkpointLocation', os.path.join(base, f'ck_cont_{n}'))
                     .trigger(continuous='1 second').start())
                q.stop()
                print(f'{label}: accepted')
            except AnalysisException as exc:
                print(f'{label}: refused - {first_line(exc)}')
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
