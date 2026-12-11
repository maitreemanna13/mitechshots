"""Spark Structured Streaming lab: micro-batches from a file source, output modes, checkpoints, a crash and
restart, an idempotent foreachBatch sink, and the deterministic rate-micro-batch source.

    python stream_lab.py

Needs PySpark 3.5 and Java. Every query runs with trigger(availableNow=True) or stops after a fixed number of
batches, so the output is the same on every run. Input files and checkpoints go to a temporary folder.
"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, functions as F  # noqa: E402

SCHEMA = 'payment_id string, merchant string, amount int'


def session():
    spark = (SparkSession.builder.master('local[2]').appName('stream_lab')
             .config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
             .config('spark.sql.shuffle.partitions', '2')
             .config('spark.sql.session.timeZone', 'UTC').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def write_files(folder, first, count, rows=4):
    """JSON lines files with increasing modification times, so the file source picks them up in order."""
    for i in range(first, first + count):
        path = os.path.join(folder, f'payments-{i:02d}.json')
        with open(path, 'w') as f:
            for j in range(rows):
                f.write(json.dumps({'payment_id': f'p{i}-{j}', 'merchant': f'm{j % 2}', 'amount': 10 * i + j}) + '\n')
        os.utime(path, (1_700_000_000 + i, 1_700_000_000 + i))


def micro_batches(spark, base):
    print('== 1. A file source read as micro-batches (maxFilesPerTrigger=1, complete mode) ==')
    inp = os.path.join(base, 'in1')
    os.makedirs(inp)
    write_files(inp, 0, 3)
    stream = spark.readStream.schema(SCHEMA).option('maxFilesPerTrigger', 1).json(inp)
    totals = stream.groupBy('merchant').agg(F.count('*').alias('payments'), F.sum('amount').alias('amount'))
    q = (totals.writeStream.format('memory').queryName('totals').outputMode('complete')
         .option('checkpointLocation', os.path.join(base, 'ck1')).trigger(availableNow=True).start())
    q.awaitTermination()
    for p in q.recentProgress:
        print(f'  batch {p["batchId"]}: input rows {p["numInputRows"]}')
    for r in spark.sql('SELECT * FROM totals ORDER BY merchant').collect():
        print(f'  {r.merchant}: {r.payments} payments, amount {r.amount}')

    print('\n== 2. Output modes ==')
    try:
        totals.writeStream.format('memory').queryName('bad').outputMode('append').start()
    except Exception as e:
        print(f'  append + aggregation without watermark: {type(e).__name__}: {str(e).splitlines()[0]}')
    print('  complete: whole result table each batch; update: changed rows only; append: rows that are final')


class Targets:
    """Two sink tables in one SQLite file: a naive append, and an idempotent one that records batch IDs."""

    def __init__(self, path):
        self.path = path
        db = sqlite3.connect(path)
        db.execute('CREATE TABLE naive (payment_id TEXT, amount INTEGER, batch_id INTEGER)')
        db.execute('CREATE TABLE idem (payment_id TEXT, amount INTEGER, batch_id INTEGER)')
        db.execute('CREATE TABLE idem_batches (batch_id INTEGER PRIMARY KEY)')
        db.commit()
        db.close()
        self.crash_on = None
        self.calls = []

    def write(self, batch_df, batch_id):
        rows = [(r.payment_id, r.amount, batch_id) for r in batch_df.select('payment_id', 'amount').collect()]
        self.calls.append((batch_id, len(rows)))
        db = sqlite3.connect(self.path)
        db.executemany('INSERT INTO naive VALUES (?, ?, ?)', rows)
        with db:                                       # one transaction: rows and the batch marker together
            if not db.execute('SELECT 1 FROM idem_batches WHERE batch_id = ?', (batch_id,)).fetchone():
                db.executemany('INSERT INTO idem VALUES (?, ?, ?)', rows)
                db.execute('INSERT INTO idem_batches VALUES (?)', (batch_id,))
        db.commit()
        db.close()
        if batch_id == self.crash_on:
            self.crash_on = None
            raise RuntimeError(f'simulated crash after writing batch {batch_id}')

    def counts(self):
        db = sqlite3.connect(self.path)
        out = {t: db.execute(f'SELECT COUNT(*), COUNT(DISTINCT payment_id) FROM {t}').fetchone()
               for t in ('naive', 'idem')}
        db.close()
        return out


def restart(spark, base):
    print('\n== 3. Crash after a sink write, restart from the checkpoint ==')
    inp, ck = os.path.join(base, 'in2'), os.path.join(base, 'ck2')
    os.makedirs(inp)
    write_files(inp, 0, 3)
    targets = Targets(os.path.join(base, 'sink.db'))
    targets.crash_on = 1

    def run(label):
        targets.calls.clear()
        stream = spark.readStream.schema(SCHEMA).option('maxFilesPerTrigger', 1).json(inp)
        q = (stream.writeStream.foreachBatch(targets.write).option('checkpointLocation', ck)
             .trigger(availableNow=True).start())
        try:
            q.awaitTermination()
            status = 'finished'
        except Exception:
            status = 'FAILED (simulated crash)'
        print(f'  {label}: batches run {[b for b, _ in targets.calls]} -> {status}')

    run('run 1')
    committed = sorted(int(f) for f in os.listdir(os.path.join(ck, 'commits')) if f.isdigit())
    planned = sorted(int(f) for f in os.listdir(os.path.join(ck, 'offsets')) if f.isdigit())
    print(f'  checkpoint: offsets for batches {planned}, commits for batches {committed}')
    run('run 2 (restart)')
    write_files(inp, 3, 2)
    run('run 3 (2 new files)')
    for t, (n, distinct) in targets.counts().items():
        print(f'  {t:5s} sink: {n} rows, {distinct} distinct payments, duplicates {n - distinct}')


def rate_source(spark):
    print('\n== 4. rate-micro-batch: a fixed number of rows per batch, with set timestamps ==')
    rate = (spark.readStream.format('rate-micro-batch').option('rowsPerBatch', 3)
            .option('startTimestamp', 0).option('advanceMillisPerBatch', 1000).load())
    q = rate.writeStream.format('memory').queryName('rate').trigger(processingTime='0 seconds').start()
    deadline = time.time() + 120
    while (q.lastProgress is None or q.lastProgress['batchId'] < 2) and time.time() < deadline:
        time.sleep(0.2)
    q.stop()
    # formatted in Spark (session time zone UTC): collecting a timestamp converts it to the machine's time zone
    rows = spark.sql("SELECT value, date_format(timestamp, 'yyyy-MM-dd HH:mm:ss') AS ts FROM rate "
                     "WHERE value < 9 ORDER BY value").collect()
    for r in rows:
        print(f'  value {r.value}  timestamp {r.ts}')


def main():
    base = tempfile.mkdtemp(prefix='stream_lab_')
    spark = session()
    try:
        micro_batches(spark, base)
        restart(spark, base)
        rate_source(spark)
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    main()
