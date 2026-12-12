"""Local Spark session and printing helpers for the project code."""
import glob
import os
import shutil
import sys
import tempfile

os.environ.setdefault('PYSPARK_PYTHON', sys.executable)

from pyspark.sql import SparkSession


def spark_session(app):
    jars = os.environ.get('DELTA_JARS') or ','.join(sorted(glob.glob(os.path.expanduser('~/.ivy2/jars/io.delta_*.jar'))))
    spark = (SparkSession.builder.master('local[2]').appName(app)
             .config('spark.sql.shuffle.partitions', '2').config('spark.ui.enabled', 'false')
             .config('spark.sql.session.timeZone', 'UTC').config('spark.jars', jars)
             .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
             .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
             .config('spark.databricks.delta.snapshotPartitions', '1').getOrCreate())
    spark.sparkContext.setLogLevel('ERROR')
    return spark


def workdir(name):
    d = os.path.join(tempfile.gettempdir(), 'mts_project_' + name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    return d


def show(rows, cols):
    data = [['' if r[c] is None else str(r[c]) for c in cols] for r in rows]
    widths = [max([len(c)] + [len(d[i]) for d in data]) for i, c in enumerate(cols)]
    print('  ' + '  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip())
    for d in data:
        print('  ' + '  '.join(v.ljust(w) for v, w in zip(d, widths)).rstrip())
