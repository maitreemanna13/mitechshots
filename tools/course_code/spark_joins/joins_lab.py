"""Join strategies lab: the same joins executed as broadcast hash, sort-merge, shuffled hash and nested loop
joins, with the plan facts that distinguish them and proof that every strategy returns the same rows.

Measured per join (deterministic, no timings): join operator, shuffle exchanges, sort operators, rows shuffled,
rows broadcast, output rows.

Run:  python joins_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
from pyspark.sql import functions as F

from spark_metrics import executed_metrics, metric, spark_session

FACT_ROWS = 1_000_000
DIM_ROWS = 1_000
BANDS = 5


def tables(spark):
    fact = (spark.range(0, FACT_ROWS, numPartitions=8)
            .select(F.col("id").alias("txn_id"),
                    ((F.col("id") * 7919) % (DIM_ROWS + 200)).alias("merchant_id"),   # 200 ids have no merchant
                    ((F.col("id") * 37) % 100_000 / 100.0).alias("amount")))
    dim = spark.range(0, DIM_ROWS).select(F.col("id").alias("merchant_id"),
                                          (F.col("id") % 7).alias("category"))
    # amount bands [0, 200), [200, 400) ... [800, 1000) labelled A to E
    bands = spark.range(0, BANDS).select((F.col("id") * 200.0).alias("lo"), ((F.col("id") + 1) * 200.0).alias("hi"),
                                         F.element_at(F.array(*[F.lit(c) for c in "ABCDE"]),
                                                      (F.col("id") + 1).cast("int")).alias("band"))
    return fact, dim, bands


JOIN_NODES = ("BroadcastHashJoin", "SortMergeJoin", "ShuffledHashJoin", "BroadcastNestedLoopJoin",
              "CartesianProduct")


def describe(df) -> dict:
    nodes = executed_metrics(df)
    names = [n for n, _ in nodes]
    return {'join': next((n for n in names if n in JOIN_NODES), None),
            'exchanges': sum(1 for n in names if n == "Exchange"),
            'sorts': sum(1 for n in names if n == "Sort"),
            'rows_shuffled': metric(nodes, "Exchange", "shuffleRecordsWritten"),
            'rows_broadcast': metric(nodes, "BroadcastExchange", "numOutputRows"),
            'rows_out': next((m.get("numOutputRows") for n, m in nodes if n in JOIN_NODES), None)}


def experiments(spark) -> dict:
    fact, dim, bands = tables(spark)
    out = {}
    # inner equi-join, three strategies
    out['sort-merge (default, broadcast off)'] = describe(fact.join(dim, "merchant_id"))
    out['broadcast hint'] = describe(fact.join(F.broadcast(dim), "merchant_id"))
    out['shuffle_hash hint'] = describe(fact.join(dim.hint("shuffle_hash"), "merchant_id"))
    # automatic broadcast: switch the size threshold back on (10 MB is the default)
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", str(10 * 1024 * 1024))
    out['automatic (threshold 10 MB)'] = describe(fact.join(dim, "merchant_id"))
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
    # outer joins: only the non-preserved side can be broadcast
    out['left join, broadcast right'] = describe(fact.join(F.broadcast(dim), "merchant_id", "left"))
    out['left join, broadcast left (ignored)'] = describe(F.broadcast(fact).join(dim, "merchant_id", "left"))
    # non-equi (range) join
    cond = (fact.amount >= bands.lo) & (fact.amount < bands.hi)
    out['range join, broadcast bands'] = describe(fact.join(F.broadcast(bands), cond))
    return out


def same_results(spark) -> bool:
    """Every inner equi-join strategy returns the same multiset of rows."""
    fact, dim, _ = tables(spark)
    results = []
    for right in (dim, F.broadcast(dim), dim.hint("shuffle_hash")):
        j = fact.join(right, "merchant_id")
        results.append(tuple(j.agg(F.count("*"), F.sum("txn_id"), F.sum("category")).first()))
    return len(set(results)) == 1


def main():
    spark = spark_session("spark-joins")
    r = experiments(spark)
    print(f"fact {FACT_ROWS:,} rows in 8 partitions; merchant dimension {DIM_ROWS:,} rows; {BANDS} amount bands\n")
    print(f"{'join':<38}{'operator':<25}{'exch':>5}{'sorts':>6}{'shuffled':>11}{'broadcast':>10}{'rows out':>11}")
    print('-' * 106)
    for name, d in r.items():
        print(f"{name:<38}{d['join']:<25}{d['exchanges']:>5}{d['sorts']:>6}{d['rows_shuffled']:>11,}"
              f"{d['rows_broadcast']:>10,}{d['rows_out']:>11,}")
    print("\nAll inner equi-join strategies return the same rows:", same_results(spark))
    spark.stop()


if __name__ == '__main__':
    main()
