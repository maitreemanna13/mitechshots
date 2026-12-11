"""Memory lab: Spark's unified memory model as a calculator, checked against a running Spark, then two
memory failures and their fixes, observed rather than described.

  1. Executor memory layout for three executor sizes (pure arithmetic, Spark 3.5 defaults).
  2. The calculator's unified memory matches what Spark's own memory manager reports for this JVM.
  3. collect() of a large result fails on spark.driver.maxResultSize; aggregating first or streaming
     partition by partition succeeds.
  4. A cached DataFrame: cached partitions from Spark's storage info, InMemoryTableScan in the plan,
     released by unpersist().

Run:  python memory_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark import StorageLevel
from pyspark.sql import functions as F

from spark_metrics import physical_plan, spark_session

MB = 1024 * 1024
RESERVED = 300 * MB          # fixed reserved system memory
MEMORY_FRACTION = 0.6        # spark.memory.fraction
STORAGE_FRACTION = 0.5       # spark.memory.storageFraction
OVERHEAD_FACTOR = 0.10       # spark.executor.memoryOverheadFactor
OVERHEAD_MIN = 384 * MB

ROWS = 300_000
MAX_RESULT = "1m"            # spark.driver.maxResultSize for this lab (default 1g)


def layout(heap_mb: int, cores: int, pyspark_mb: int = 0, offheap_mb: int = 0) -> dict:
    """Memory of one executor, in MB, as Spark 3.5 divides it with default settings."""
    heap = heap_mb * MB
    overhead = max(OVERHEAD_MIN, int(heap * OVERHEAD_FACTOR))
    unified = int((heap - RESERVED) * MEMORY_FRACTION)
    to_mb = lambda b: round(b / MB)
    return {
        'container': to_mb(heap + overhead) + pyspark_mb + offheap_mb,   # what the cluster manager must grant
        'heap': heap_mb, 'overhead': to_mb(overhead), 'pyspark': pyspark_mb, 'offheap': offheap_mb,
        'reserved': to_mb(RESERVED), 'user': to_mb(heap - RESERVED - unified), 'unified': to_mb(unified),
        'protected_storage': to_mb(unified * STORAGE_FRACTION),
        # with every core running a task, each task may use at most 1/cores of the execution pool;
        # the pool is the whole unified region with no cache, half of it if cached data fills its protected part
        'per_task_max': to_mb(unified / cores), 'per_task_cache_full': to_mb(unified * (1 - STORAGE_FRACTION) / cores),
    }


def unified_matches_spark(spark) -> bool:
    """Compare the calculator with Spark's UnifiedMemoryManager for this (local mode) JVM."""
    jvm, sc = spark._jvm, spark.sparkContext._jsc.sc()
    system = jvm.java.lang.Runtime.getRuntime().maxMemory()
    expected = int((system - RESERVED) * MEMORY_FRACTION)
    mm = sc.env().memoryManager()
    reported = mm.maxOnHeapStorageMemory() + mm.onHeapExecutionMemoryUsed()   # idle: execution uses nothing
    return abs(reported - expected) <= 1


def driver_results(spark) -> dict:
    df = spark.range(0, ROWS, numPartitions=64).select("id", F.sha2(F.col("id").cast("string"), 256).alias("h"))
    out = {}
    try:
        df.collect()
        out['collect'] = 'succeeded'
    except Exception as e:                       # SparkException from the driver
        msg = str(e)
        out['collect'] = ('failed: results bigger than spark.driver.maxResultSize'
                          if 'bigger than spark.driver.maxResultSize' in msg else 'failed: ' + msg[:80])
    out['aggregate'] = df.agg(F.count("*").alias("n"), F.countDistinct("h").alias("distinct")).first().asDict()
    out['streamed'] = sum(1 for _ in df.toLocalIterator())        # one partition at a time
    return out


def cache_state(spark) -> dict:
    df = spark.range(0, ROWS, numPartitions=8).select("id", (F.col("id") % 97).alias("g"))
    df.persist(StorageLevel.MEMORY_AND_DISK)
    df.count()                                    # persist is lazy: an action fills the cache
    sc = spark.sparkContext._jsc.sc()
    infos = sc.getRDDStorageInfo()
    cached = sum(i.numCachedPartitions() for i in infos)
    total = sum(i.numPartitions() for i in infos)
    uses_cache = 'InMemoryTableScan' in physical_plan(df.groupBy("g").count())
    df.unpersist(blocking=True)
    after = sum(i.numCachedPartitions() for i in sc.getRDDStorageInfo())
    return {'cached': cached, 'partitions': total, 'plan_reads_cache': uses_cache, 'after_unpersist': after}


EXECUTORS = [
    ('4g heap, 4 cores', dict(heap_mb=4096, cores=4)),
    ('16g heap, 5 cores', dict(heap_mb=16384, cores=5)),
    ('16g heap, 5 cores, 2g PySpark', dict(heap_mb=16384, cores=5, pyspark_mb=2048)),
    ('32g heap, 8 cores', dict(heap_mb=32768, cores=8)),
]


def main():
    print("1. Executor memory layout, MB (Spark 3.5 defaults: fraction 0.6, storageFraction 0.5, overhead 10%)\n")
    cols = ('container', 'overhead', 'pyspark', 'user', 'unified', 'protected_storage', 'per_task_max',
            'per_task_cache_full')
    heads = ('container', 'overhead', 'python', 'user', 'unified', 'protected', 'task max', 'task, cache full')
    print(f"{'executor':<32}" + ''.join(f"{h:>11}" for h in heads[:-1]) + f"{heads[-1]:>17}")
    print('-' * 126)
    for name, kw in EXECUTORS:
        d = layout(**kw)
        print(f"{name:<32}" + ''.join(f"{d[c]:>11,}" for c in cols[:-1]) + f"{d[cols[-1]]:>17,}")

    spark = spark_session("spark-memory", spark__driver__maxResultSize=MAX_RESULT)
    print("\n2. Calculator unified memory equals Spark's memory manager for this JVM:", unified_matches_spark(spark))
    r = driver_results(spark)
    print(f"\n3. {ROWS:,} rows with a 64-character hash, spark.driver.maxResultSize = {MAX_RESULT}")
    print("   collect()             :", r['collect'])
    print("   aggregate, then first :", r['aggregate'])
    print(f"   toLocalIterator()     : {r['streamed']:,} rows streamed")
    c = cache_state(spark)
    print(f"\n4. persist(MEMORY_AND_DISK) then count(): {c['cached']} of {c['partitions']} partitions cached; "
          f"later query plan reads the cache: {c['plan_reads_cache']}; cached partitions after unpersist(): "
          f"{c['after_unpersist']}")
    spark.stop()


if __name__ == '__main__':
    main()
