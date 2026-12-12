"""Small helpers shared by the Spark labs: a deterministic local session, and the metrics Spark records on
each node of an executed physical plan (rows, shuffle records, files read). Timing and memory metrics vary
from run to run and are deliberately left out.

Tested with: Python 3.10, PySpark 3.5.0, Java 8.
"""
import os
import sys

from pyspark.sql import DataFrame, SparkSession

# Python UDF workers must use the same Python version as the driver.
os.environ["PYSPARK_PYTHON"] = sys.executable

VARIABLE = ('time', 'memory', 'peak', 'probe', 'bytes', 'size', 'blocks')
# Kept although their names match VARIABLE: deterministic for a given plan and configuration.
KEEP = ('dataSize', 'localBlocksFetched', 'spillSize')


def spark_session(app: str, shuffle_partitions: int = 16, **conf: str) -> SparkSession:
    """local[4], UI and progress bar off, AQE and automatic broadcast off unless conf turns them on."""
    builder = (SparkSession.builder.master("local[4]").appName(app)
               .config("spark.ui.enabled", "false")
               .config("spark.ui.showConsoleProgress", "false")
               .config("spark.sql.shuffle.partitions", str(shuffle_partitions))
               .config("spark.sql.adaptive.enabled", "false")
               .config("spark.sql.autoBroadcastJoinThreshold", "-1"))
    for key, value in conf.items():
        builder = builder.config(key.replace('__', '.'), value)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def executed_metrics(df: DataFrame, run: bool = True) -> list:
    """Run df (unless run=False) and return [(node name, {metric: value})] for every executed plan node,
    keeping only deterministic metrics (counts of rows, records, files, partitions). Adaptive plans are
    walked through their final plan and query stages."""
    if run:
        # Execute the physical plan inside the JVM: the plan's metrics are recorded without moving rows
        # to Python (df.collect() would give the same metrics, much more slowly for large results).
        df._jdf.queryExecution().toRdd().count()
    nodes = []

    def walk(plan):
        values, it = {}, plan.metrics().iterator()
        while it.hasNext():
            kv = it.next()
            name = kv._1()
            if name in KEEP or not any(v in name.lower() for v in VARIABLE):
                values[name] = kv._2().value()
        name = plan.nodeName().strip()
        nodes.append((name, values))
        # With AQE the final plan sits inside AdaptiveSparkPlan, and each stage inside a query stage node.
        if name.startswith("AdaptiveSparkPlan"):
            walk(plan.executedPlan())
            return
        if name.endswith("QueryStage"):
            walk(plan.plan())
            return
        children = plan.children()
        for i in range(children.size()):
            walk(children.apply(i))

    walk(df._jdf.queryExecution().executedPlan())
    return nodes


def metric(nodes: list, node_prefix: str, name: str) -> int:
    """Sum of one metric over all nodes whose name starts with node_prefix."""
    return sum(m.get(name, 0) for n, m in nodes if n.startswith(node_prefix))


def physical_plan(df: DataFrame) -> str:
    return df._jdf.queryExecution().executedPlan().toString()


def optimized_plan(df: DataFrame) -> str:
    return df._jdf.queryExecution().optimizedPlan().toString()
