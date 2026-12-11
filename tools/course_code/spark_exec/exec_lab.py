"""Spark execution lab: how actions become jobs, stages and tasks.

For each experiment the lab runs one action under its own job group and reads Spark's status tracker:
how many jobs ran, how many stages ran or were skipped, how many tasks ran, and how many shuffle
exchanges the physical plan contains. These counts are deterministic for a given configuration
(AQE and broadcast joins are switched off), unlike timings, which are not printed.

Run:  python exec_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

INPUT_PARTITIONS = 8
SHUFFLE_PARTITIONS = 16
ROWS = 1_000_000


def spark_session(app: str = "spark-exec") -> SparkSession:
    spark = (SparkSession.builder.master("local[4]").appName(app)
             .config("spark.ui.enabled", "false")
             .config("spark.ui.showConsoleProgress", "false")
             .config("spark.sql.shuffle.partitions", str(SHUFFLE_PARTITIONS))
             .config("spark.sql.adaptive.enabled", "false")
             .config("spark.sql.autoBroadcastJoinThreshold", "-1")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def base(spark: SparkSession) -> DataFrame:
    """One million rows in 8 partitions; k has 100 distinct values."""
    return spark.range(0, ROWS, numPartitions=INPUT_PARTITIONS).withColumn("k", F.col("id") % 100)


def exchanges(df: DataFrame) -> int:
    """Shuffle exchanges in the executed physical plan (each one is a stage boundary)."""
    plan = df._jdf.queryExecution().executedPlan().toString()
    return sum(1 for line in plan.splitlines() if "Exchange" in line and "ReusedExchange" not in line)


def measure(spark: SparkSession, label: str, action) -> dict:
    """Run action() in its own job group and count what the scheduler did."""
    sc = spark.sparkContext
    sc.setJobGroup(label, label)
    result = action()
    tracker = sc.statusTracker()
    jobs = sorted(tracker.getJobIdsForGroup(label))
    ran = skipped = tasks = 0
    for job in jobs:
        for stage_id in tracker.getJobInfo(job).stageIds:
            info = tracker.getStageInfo(stage_id)
            if info is None or info.numCompletedTasks == 0:
                skipped += 1
            else:
                ran += 1
                tasks += info.numCompletedTasks
    sc.setLocalProperty("spark.jobGroup.id", None)
    return {'label': label, 'jobs': len(jobs), 'stages_run': ran, 'stages_skipped': skipped,
            'tasks': tasks, 'result': result}


def experiments(spark: SparkSession) -> list:
    df = base(spark)
    grouped = df.groupBy("k").count()
    cached = df.groupBy("k").agg(F.sum("id").alias("total")).cache()
    keys = df.select("k").distinct()
    out = [
        measure(spark, "1 transformations only", lambda: df.filter("k < 50").withColumn("x", F.col("id") * 2) and None),
        measure(spark, "2 filter + collect (narrow)", lambda: len(df.filter("id < 5").collect())),
        measure(spark, "3 count", lambda: df.filter("k < 50").count()),
        measure(spark, "4 groupBy + collect", lambda: len(grouped.collect())),
        measure(spark, "5 repartition(4) + count", lambda: df.repartition(4).count()),
        measure(spark, "6 coalesce(2) + count", lambda: df.coalesce(2).count()),
        measure(spark, "7 orderBy + limit(3)", lambda: [r["id"] for r in df.orderBy(F.col("id").desc()).limit(3).collect()]),
        measure(spark, "8 sort-merge join + count", lambda: df.join(keys, "k").count()),
        measure(spark, "9 cached agg, first action", lambda: len(cached.collect())),
        measure(spark, "10 cached agg, second action", lambda: len(cached.collect())),
    ]
    plans = {
        "filter": exchanges(df.filter("k < 50")),
        "groupBy": exchanges(grouped),
        "repartition(4)": exchanges(df.repartition(4)),
        "coalesce(2)": exchanges(df.coalesce(2)),
        "join": exchanges(df.join(keys, "k")),
    }
    partitions = {
        "input": df.rdd.getNumPartitions(),
        "after groupBy": grouped.rdd.getNumPartitions(),
        "after repartition(4)": df.repartition(4).rdd.getNumPartitions(),
        "after coalesce(2)": df.coalesce(2).rdd.getNumPartitions(),
    }
    cached.unpersist()
    return out, plans, partitions


def main() -> None:
    spark = spark_session()
    rows, plans, partitions = experiments(spark)
    print(f"local[4], {INPUT_PARTITIONS} input partitions, spark.sql.shuffle.partitions={SHUFFLE_PARTITIONS}, "
          "AQE off, broadcast off\n")
    print(f"{'experiment':<32}{'jobs':>5}{'stages run':>12}{'skipped':>9}{'tasks':>7}  result")
    print('-' * 80)
    for r in rows:
        print(f"{r['label']:<32}{r['jobs']:>5}{r['stages_run']:>12}{r['stages_skipped']:>9}{r['tasks']:>7}  "
              f"{r['result']}")
    print('\nShuffle exchanges in the physical plan')
    for name, n in plans.items():
        print(f"  {name:<16}{n}")
    print('\nPartitions')
    for name, n in partitions.items():
        print(f"  {name:<22}{n}")
    spark.stop()


if __name__ == '__main__':
    main()
