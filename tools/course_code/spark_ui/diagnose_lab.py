"""Spark UI diagnosis lab: run three labelled jobs with event logging on, then read the event log (the same
file the Spark History Server shows) and diagnose each stage from its task metrics.

  daily_totals    a small aggregate with 2,000 shuffle partitions  -> many tiny tasks
  join_customers  a join where one key holds 40% of the rows       -> skew, and spill in the hot task
  store_summary   a balanced aggregate                             -> no findings

Only counts are used (records, tasks, tasks that spilled), so the report is the same on every run.

Run:  python diagnose_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import glob
import json
import os
import shutil
import statistics
import tempfile
from collections import defaultdict

from pyspark.sql import functions as F

from spark_metrics import spark_session

ROWS = 1_000_000
HOT_ROWS = 400_000
SPILL_THRESHOLD = 100_000      # force a sort to spill after this many records (stands in for a small heap)

# diagnosis rules
SKEW_RATIO = 5                 # busiest task reads 5x the median or more
SKEW_MIN_TASKS = 10
TINY_MEDIAN = 100              # median task reads fewer than 100 records ...
TINY_MIN_TASKS = 500           # ... across at least 500 tasks


def run_jobs(spark):
    sc = spark.sparkContext
    facts = spark.range(0, ROWS, numPartitions=8)

    sc.setJobDescription("daily_totals")
    spark.conf.set("spark.sql.shuffle.partitions", "2000")
    facts.groupBy((F.col("id") % 365).alias("day")).count().write.format("noop").mode("overwrite").save()

    sc.setJobDescription("join_customers")
    spark.conf.set("spark.sql.shuffle.partitions", "200")
    orders = facts.select(F.when(F.col("id") < HOT_ROWS, 0).otherwise(F.col("id") % 1000).alias("customer"), "id")
    customers = spark.range(0, 1000).select(F.col("id").alias("customer"), (F.col("id") % 7).alias("segment"))
    orders.join(customers, "customer").write.format("noop").mode("overwrite").save()

    sc.setJobDescription("store_summary")
    spark.conf.set("spark.sql.shuffle.partitions", "16")
    facts.groupBy((F.col("id") % 50).alias("store")).agg(F.sum("id")).write.format("noop").mode("overwrite").save()
    sc.setJobDescription(None)


def read_event_log(path) -> dict:
    """Per stage: job description, task count, and per-task records read and spill flags."""
    stages = defaultdict(lambda: {'job': None, 'records': [], 'spilled': 0})
    with open(path, encoding='utf-8') as f:
        for line in f:
            e = json.loads(line)
            kind = e['Event']
            if kind == 'SparkListenerStageSubmitted':
                sid = e['Stage Info']['Stage ID']
                stages[sid]['job'] = (e.get('Properties') or {}).get('spark.job.description')
            elif kind == 'SparkListenerTaskEnd' and e.get('Task Metrics'):
                m, sid = e['Task Metrics'], e['Stage ID']
                read = m['Shuffle Read Metrics']['Total Records Read'] + m['Input Metrics']['Records Read']
                stages[sid]['records'].append(read)
                if m['Disk Bytes Spilled'] > 0:
                    stages[sid]['spilled'] += 1
    return dict(stages)


def diagnose(stage: dict) -> list:
    rec = stage['records']
    findings = []
    if not rec:
        return findings
    median, busiest = statistics.median(rec), max(rec)
    if len(rec) >= SKEW_MIN_TASKS and median > 0 and busiest >= SKEW_RATIO * median:
        findings.append(f"skew: busiest task reads {busiest / median:.0f}x the median")
    if stage['spilled']:
        findings.append(f"spill in {stage['spilled']} task(s)")
    if len(rec) >= TINY_MIN_TASKS and median < TINY_MEDIAN:
        empty = sum(1 for r in rec if r == 0)
        findings.append(f"tiny tasks: median {median:.0f} records over {len(rec):,} tasks, {empty:,} read nothing")
    return findings


def experiments(root) -> dict:
    spark = spark_session("spark-ui-diagnosis",
                          spark__eventLog__enabled="true",
                          spark__eventLog__dir="file:///" + root.replace("\\", "/"),
                          spark__shuffle__spill__numElementsForceSpillThreshold=str(SPILL_THRESHOLD))
    try:
        run_jobs(spark)
    finally:
        spark.stop()                      # the event log is complete once the application ends
    (log,) = glob.glob(os.path.join(root, "*"))
    return read_event_log(log)


def main():
    root = tempfile.mkdtemp(prefix="eventlog_")
    try:
        stages = experiments(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # Stage ids of stages that run at the same time can differ between runs, so order by job, then size.
    order = ['daily_totals', 'join_customers', 'store_summary']
    rows = sorted((s for s in stages.values() if s['records']),
                  key=lambda s: (order.index(s['job']), len(s['records']), sum(s['records'])))
    print(f"{'job':<16}{'tasks':>7}{'records':>12}{'busiest':>10}{'median':>9}  findings")
    print('-' * 100)
    for s in rows:
        rec = s['records']
        print(f"{s['job']:<16}{len(rec):>7,}{sum(rec):>12,}{max(rec):>10,}{statistics.median(rec):>9,.0f}  "
              f"{'; '.join(diagnose(s)) or '-'}")

if __name__ == '__main__':
    main()
