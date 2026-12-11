"""Shared helpers for the local PySpark examples.

The examples run Spark in local mode with no Kafka broker. Each one replaces the Kafka source with a file
source that carries the same JSON strings a Kafka topic would hold, so the code after
CAST(value AS STRING) is the code you would run against Kafka.
"""
import glob
import os
import shutil
import sys
import tempfile

os.environ.setdefault('PYSPARK_PYTHON', sys.executable)        # workers use the same interpreter as the driver

from pyspark.sql import SparkSession

TXN_FIELDS = ['transaction_id', 'customer_id', 'account_id', 'transaction_amount', 'currency', 'transaction_type',
              'merchant_id', 'transaction_status', 'event_time', 'ingestion_time']


def spark_session(app, delta=False):
    """A small local session. With delta=True, the Delta Lake jars come from DELTA_JARS or the local Ivy cache."""
    b = (SparkSession.builder.master('local[2]').appName(app)
         .config('spark.sql.shuffle.partitions', '2')
         .config('spark.ui.enabled', 'false')
         .config('spark.sql.session.timeZone', 'UTC'))
    if delta:
        jars = os.environ.get('DELTA_JARS') or ','.join(sorted(glob.glob(os.path.expanduser('~/.ivy2/jars/io.delta_*.jar'))))
        if not jars:
            raise SystemExit('Delta Lake jars not found: set DELTA_JARS to a comma-separated list of jar paths')
        b = (b.config('spark.jars', jars)
             .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
             .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
             .config('spark.databricks.delta.snapshotPartitions', '1'))
    spark = b.getOrCreate()
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def workdir(name):
    d = os.path.join(tempfile.gettempdir(), 'mts_spark_' + name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    return d


def write_batches(folder, batches):
    """Write one JSON-lines file per list. With maxFilesPerTrigger=1, each file becomes one micro-batch."""
    os.makedirs(folder, exist_ok=True)
    for i, lines in enumerate(batches):
        with open(os.path.join(folder, f'part-{i:03d}.json'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')


def show(rows, cols):
    """Print rows as a fixed-width table, so the recorded output is stable and readable."""
    data = [[('' if r[c] is None else str(r[c])) for c in cols] for r in rows]
    widths = [max([len(c)] + [len(d[i]) for d in data]) for i, c in enumerate(cols)]
    print('  ' + '  '.join(c.ljust(w) for c, w in zip(cols, widths)))
    for d in data:
        print('  ' + '  '.join(v.ljust(w) for v, w in zip(d, widths)))
    if not data:
        print('  (no rows)')
