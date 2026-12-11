"""Catalyst and physical plans lab: watch the optimiser rewrite queries, and measure what the rewrites save.

Experiments (all counts are deterministic; no timings):
  1 column pruning      select 2 of 6 columns: the Parquet scan reads only those 2
  2 constant folding    id > 1000 * 900 is folded to a literal before execution
  3 predicate pushdown  a filter on a Parquet column is pushed into the scan; row-group statistics
                        then let the scan skip rows, more so when the data is sorted by the filter column
  4 a Python UDF        the same filter written as a Python UDF cannot be pushed down: every row is read,
                        sent to Python and back (BatchEvalPython)
  5 filter through join a filter written after a join is moved below it, to the side it concerns
  6 whole-stage codegen operators fused into generated code, and what breaks the fusion

Run:  python plans_lab.py
Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import os
import shutil
import tempfile

from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType

from spark_metrics import executed_metrics, metric, optimized_plan, physical_plan, spark_session

ROWS = 200_000
CUTOFF = ROWS - 5_000          # the filter keeps the last 5,000 ids
ROW_GROUP_BYTES = 64 * 1024      # small row groups, so statistics-based skipping is visible on small data


def write_data(spark, root):
    """Two copies of the same 200,000 rows: one in id order, one shuffled by a hash of id."""
    df = (spark.range(ROWS)
          .withColumn("account", (F.col("id") % 5000).cast("int"))
          .withColumn("amount", ((F.col("id") * 37) % 10_000) / 100.0)
          .withColumn("channel", F.element_at(F.array(F.lit("card"), F.lit("web"), F.lit("branch")),
                                              (F.col("id") % 3 + 1).cast("int")))
          .withColumn("note", F.lit("x" * 20))
          .withColumn("year", F.lit(2026)))
    sorted_path, shuffled_path = os.path.join(root, "sorted"), os.path.join(root, "shuffled")
    (df.coalesce(4).sortWithinPartitions("id").write.option("parquet.block.size", ROW_GROUP_BYTES)
       .mode("overwrite").parquet(sorted_path))
    (df.orderBy(F.hash("id")).coalesce(4).write.option("parquet.block.size", ROW_GROUP_BYTES)
       .mode("overwrite").parquet(shuffled_path))
    return sorted_path, shuffled_path


def read_schema(plan: str) -> str:
    return plan.split("ReadSchema: ")[1].split("\n")[0].strip() if "ReadSchema: " in plan else ""


def pushed_filters(plan: str) -> str:
    return plan.split("PushedFilters: ")[1].split("]")[0] + "]" if "PushedFilters: " in plan else ""


def experiments(spark, sorted_path, shuffled_path) -> dict:
    s, h = spark.read.parquet(sorted_path), spark.read.parquet(shuffled_path)
    out = {}

    # 1 column pruning
    q = s.select("id", "amount")
    out['pruned_schema'] = read_schema(physical_plan(q))
    out['full_schema'] = read_schema(physical_plan(s))

    # 2 constant folding
    out['folded'] = "900000" in optimized_plan(s.filter(F.col("id") > F.lit(1000) * F.lit(900)))

    # 3 predicate pushdown and row-group skipping
    pred = F.col("id") >= CUTOFF
    for name, df in [('sorted', s), ('shuffled', h)]:
        q = df.filter(pred).select("id")
        nodes = executed_metrics(q)
        out[f'pushdown_{name}'] = {'pushed': pushed_filters(physical_plan(q)),
                                   'rows_scanned': metric(nodes, "Scan", "numOutputRows"),
                                   'rows_returned': metric(nodes, "Filter", "numOutputRows")}

    # 4 the same predicate as a Python UDF
    big = F.udf(lambda i: i >= CUTOFF, BooleanType())
    q = s.filter(big("id")).select("id")
    nodes = executed_metrics(q)
    out['udf'] = {'pushed': pushed_filters(physical_plan(q)),
                  'python_node': any(n.startswith("BatchEvalPython") for n, _ in nodes),
                  'rows_scanned': metric(nodes, "Scan", "numOutputRows"),
                  'rows_returned': len(q.collect())}

    # 5 a filter after a join is pushed below the join
    accounts = spark.range(5000).select(F.col("id").cast("int").alias("account"),
                                        (F.col("id") % 4).alias("tier"))
    q = s.join(accounts, "account").filter(F.col("channel") == "web")
    opt = optimized_plan(q)
    join_line = next(i for i, line in enumerate(opt.splitlines()) if "Join" in line)
    filter_lines = [i for i, line in enumerate(opt.splitlines()) if "channel" in line and "Filter" in line]
    out['filter_below_join'] = bool(filter_lines) and min(filter_lines) > join_line
    nodes = executed_metrics(q)
    out['join_rows_shuffled'] = metric(nodes, "Exchange", "shuffleRecordsWritten")
    out['join_rows'] = metric(nodes, "SortMergeJoin", "numOutputRows")

    # 6 whole-stage code generation
    plain = s.filter(F.col("amount") > 50).groupBy("channel").agg(F.sum("amount"))
    with_udf = s.filter(big("id")).groupBy("channel").agg(F.sum("amount"))
    def codegen(df):
        return sum(1 for n, _ in executed_metrics(df, run=False) if n.startswith("WholeStageCodegen"))
    out['codegen_plain'], out['codegen_udf'] = codegen(plain), codegen(with_udf)
    return out


def main():
    spark = spark_session("spark-plans")
    root = tempfile.mkdtemp(prefix="plans_lab_")
    try:
        r = experiments(spark, *write_data(spark, root))
        print("1 Column pruning")
        print(f"   full scan reads  {r['full_schema']}")
        print(f"   select 2 reads   {r['pruned_schema']}")
        print(f"2 Constant folding: 1000 * 900 folded to 900000 before execution: {r['folded']}")
        print(f"3 Predicate pushdown (id >= {CUTOFF}, {ROWS:,} rows, 64 KB row groups)")
        for name in ('sorted', 'shuffled'):
            p = r[f'pushdown_{name}']
            print(f"   {name:<9} pushed {p['pushed']}  rows scanned {p['rows_scanned']:>7,}  "
                  f"returned {p['rows_returned']:,}")
        u = r['udf']
        print(f"4 Same predicate as a Python UDF: pushed {u['pushed']}  BatchEvalPython {u['python_node']}  "
              f"rows scanned {u['rows_scanned']:,}  returned {u['rows_returned']:,}")
        print(f"5 Filter written after the join was moved below it: {r['filter_below_join']}  "
              f"(rows shuffled {r['join_rows_shuffled']:,}, joined rows {r['join_rows']:,})")
        print(f"6 WholeStageCodegen blocks: filter + aggregate {r['codegen_plain']}, "
              f"same with a Python UDF filter {r['codegen_udf']}")
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
