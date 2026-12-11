"""Failures lab: bad input and failing tasks, each with and without the setting that handles it.

  1. JSON with malformed lines read in PERMISSIVE, DROPMALFORMED and FAILFAST modes, keeping bad lines in
     a _corrupt_record column so they can be quarantined.
  2. A file deleted between planning and execution: fails by default; skipped with ignoreMissingFiles.
  3. A corrupt Parquet file: fails by default; skipped with ignoreCorruptFiles.
  4. A task that fails on its first attempt: the job succeeds with task retries (local[4,2]) and fails
     without them (local[4,1]).

Run:  python failures_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import glob
import os
import shutil
import tempfile

from pyspark import TaskContext
from pyspark.sql import functions as F

from spark_metrics import spark_session

GOOD_LINES = [
    '{"order_id": 1, "amount": 10.5, "country": "GB"}',
    '{"order_id": 2, "amount": 7.25, "country": "FR"}',
    '{"order_id": 3, "amount": 99.0, "country": "GB"}',
    '{"order_id": 5, "amount": 3.0, "country": "DE"}',
]
BAD_LINES = [
    '{"order_id": 4, "amount": 12.0, "country": "GB"',          # truncated
    '{"order_id": "six", "amount": 1.0, "country": "IE"}',        # wrong type for the schema
]
SCHEMA = "order_id INT, amount DOUBLE, country STRING, _corrupt_record STRING"


def short_error(e: Exception) -> str:
    """The first meaningful phrase of a Spark error, stable across runs."""
    text = str(e)
    for key in ("Malformed records are detected in record parsing", "FileNotFoundException",
                "FAILED_READ_FILE", "Could not read footer", "is not a Parquet file",
                "Task failed on its first attempt", "Job aborted due to stage failure"):
        if key in text:
            return key
    return text.splitlines()[0][:80]


def read_modes(spark, root) -> dict:
    path = os.path.join(root, "orders.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(GOOD_LINES[:3] + BAD_LINES + GOOD_LINES[3:]) + "\n")
    out = {}
    permissive = spark.read.schema(SCHEMA).option("mode", "PERMISSIVE").json(path).cache()
    good = permissive.filter(F.col("_corrupt_record").isNull())
    bad = permissive.filter(F.col("_corrupt_record").isNotNull())
    out['PERMISSIVE'] = {'rows': permissive.count(), 'good': good.count(), 'quarantined': bad.count(),
                         'quarantined_text': [r._corrupt_record[:22] for r in bad.orderBy("_corrupt_record").collect()]}
    dropped = spark.read.schema(SCHEMA.replace(", _corrupt_record STRING", "")).option("mode", "DROPMALFORMED")         .json(path)
    # count() needs no columns, so fields are not parsed and only lines that are not JSON at all are dropped;
    # collecting the rows parses every field and drops the wrong-type line too.
    out['DROPMALFORMED'] = {'count': dropped.count(), 'collected': len(dropped.collect())}
    try:
        spark.read.schema(SCHEMA.replace(", _corrupt_record STRING", "")).option("mode", "FAILFAST").json(path).count()
        out['FAILFAST'] = {'result': 'succeeded'}
    except Exception as e:
        out['FAILFAST'] = {'result': 'failed: ' + short_error(e)}
    permissive.unpersist()
    return out


def write_parts(spark, folder, parts=4):
    spark.range(0, 400, numPartitions=parts).write.parquet(folder)
    return sorted(glob.glob(os.path.join(folder, "part-*.parquet")))


def count_or_error(df) -> str:
    try:
        return f"{df.count():,} rows"
    except Exception as e:
        return "failed: " + short_error(e)


def missing_files(spark, root) -> dict:
    folder = os.path.join(root, "missing")
    files = write_parts(spark, folder)
    out = {}
    for ignore in ("false", "true"):
        spark.conf.set("spark.sql.files.ignoreMissingFiles", ignore)
        df = spark.read.parquet(folder)                    # files are listed now ...
        if ignore == "false":
            os.remove(files[0])                            # ... and one disappears before the job runs
        out[ignore] = count_or_error(df)
    spark.conf.set("spark.sql.files.ignoreMissingFiles", "false")
    return out


def corrupt_files(spark, root) -> dict:
    folder = os.path.join(root, "corrupt")
    write_parts(spark, folder)
    with open(os.path.join(folder, "part-99999-broken.parquet"), "wb") as f:
        f.write(b"this is not parquet data" * 10)
    out = {}
    for ignore in ("false", "true"):
        spark.conf.set("spark.sql.files.ignoreCorruptFiles", ignore)
        # give a schema so the corrupt file is met while reading data, not while inferring the schema
        out[ignore] = count_or_error(spark.read.schema("id BIGINT").parquet(folder))
    spark.conf.set("spark.sql.files.ignoreCorruptFiles", "false")
    return out


def flaky(x):
    ctx = TaskContext.get()
    if ctx.partitionId() == 3 and ctx.attemptNumber() == 0:
        raise RuntimeError("Task failed on its first attempt")
    return x


def retries(max_failures: int) -> dict:
    spark = spark_session(f"spark-failures-retry-{max_failures}", spark__master=f"local[4,{max_failures}]")
    sc = spark.sparkContext
    sc.setJobGroup("flaky", "flaky")
    try:
        try:
            total = sc.parallelize(range(100), 8).map(flaky).sum()
            result = f"succeeded, sum {total:,}"
        except Exception as e:
            result = "failed: " + short_error(e)
        failed = sum(sc.statusTracker().getStageInfo(s).numFailedTasks
                     for j in sc.statusTracker().getJobIdsForGroup("flaky")
                     for s in sc.statusTracker().getJobInfo(j).stageIds
                     if sc.statusTracker().getStageInfo(s))
        return {'result': result, 'failed_attempts': failed}
    finally:
        spark.stop()


def experiments(root) -> dict:
    spark = spark_session("spark-failures")
    try:
        out = {'modes': read_modes(spark, root), 'missing': missing_files(spark, root),
               'corrupt': corrupt_files(spark, root)}
    finally:
        spark.stop()
    out['retries'] = {n: retries(n) for n in (2, 1)}
    return out


def main():
    root = tempfile.mkdtemp(prefix="failures_lab_")
    try:
        r = experiments(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    m = r['modes']
    print(f"1. orders.json: {len(GOOD_LINES)} good lines, {len(BAD_LINES)} malformed (truncated; wrong type)")
    p = m['PERMISSIVE']
    print(f"   PERMISSIVE    : {p['rows']} rows, {p['good']} good, {p['quarantined']} kept in _corrupt_record:")
    for text in p['quarantined_text']:
        print(f"                   {text}...")
    d = m['DROPMALFORMED']
    print(f"   DROPMALFORMED : count() {d['count']}, rows collected {d['collected']}")
    print(f"   FAILFAST      : {m['FAILFAST']['result']}")
    print("\n2. One of 4 Parquet files deleted after the DataFrame was created (400 rows written)")
    print(f"   ignoreMissingFiles=false: {r['missing']['false']}")
    print(f"   ignoreMissingFiles=true : {r['missing']['true']}")
    print("\n3. 4 good Parquet files (400 rows) plus one corrupt file")
    print(f"   ignoreCorruptFiles=false: {r['corrupt']['false']}")
    print(f"   ignoreCorruptFiles=true : {r['corrupt']['true']}")
    print("\n4. Partition 3 fails on its first attempt")
    for n, d in r['retries'].items():
        print(f"   local[4,{n}] (task maxFailures {n}): {d['result']}; failed task attempts {d['failed_attempts']}")


if __name__ == '__main__':
    main()
