"""Validate the Kinesis source and every sink in sql_pipelines.py with EXPLAIN against the real connector jars.

Set FLINK_JARS to a directory holding flink-sql-connector-aws-kinesis-streams-5.1.0-1.20.jar,
flink-sql-connector-aws-kinesis-firehose-5.1.0-1.20.jar, flink-sql-connector-dynamodb-5.1.0-1.20.jar,
flink-sql-connector-kafka-3.4.0-1.20.jar and flink-sql-connector-opensearch-1.2.0-1.19.jar (and nothing that
also registers a 'kinesis' factory, such as flink-sql-connector-kinesis). Planning creates the source and
each sink, which validates their options, but opens no connection to AWS, Kafka or OpenSearch.
"""
import glob
import os

from pyflink.table import EnvironmentSettings, TableEnvironment

import sql_pipelines as q

JARS = ";".join("file:///" + p.replace("\\", "/") for p in sorted(glob.glob(os.path.join(os.environ["FLINK_JARS"], "*.jar"))))
FILL = {"${OPENSEARCH_USER}": "placeholder", "${OPENSEARCH_PASSWORD}": "placeholder"}


def fill(sql):
    for k, v in FILL.items():
        sql = sql.replace(k, v)
    return sql


for name, ddl in q.SINKS.items():
    t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
    t_env.get_config().set("pipeline.jars", JARS)
    t_env.execute_sql(q.KINESIS_SOURCE)
    t_env.execute_sql(q.DEDUP)
    t_env.execute_sql(fill(ddl))
    try:
        plan = t_env.explain_sql(q.INSERTS[name])
    except Exception as e:                                   # report and carry on with the next sink
        cause = [l for l in str(e).splitlines() if "Caused by" in l or "ValidationException" in l]
        print(f"FAILED   {name:<24} {(cause[-1] if cause else str(e).splitlines()[0])[:200]}")
        continue
    source_ok = "TableSourceScan(table=[[default_catalog, default_database, bank_txn" in plan
    sink_line = next(l.strip() for l in plan.splitlines() if l.strip().startswith("Sink(table=["))
    print(f"plan ok  {name:<24} source={'kinesis' if source_ok else '?'}  {sink_line[:60]}")
