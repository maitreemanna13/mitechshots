"""Validate every SQL pipeline in sql_pipelines.py with EXPLAIN against the real connector jars.

    FLINK_PYTHON=... python record.py check_plans.py        (or run it directly in a PyFlink 1.20.6 env)

Set FLINK_JARS to a directory holding: flink-sql-connector-kafka-3.4.0-1.20.jar,
flink-connector-jdbc-3.4.0-1.20.jar, postgresql-42.7.15.jar, flink-sql-connector-mongodb-2.0.0-1.20.0.jar,
flink-sql-connector-aws-kinesis-streams-5.1.0-1.20.jar, flink-sql-connector-aws-kinesis-firehose-5.1.0-1.20.jar
and flink-sql-parquet-1.20.6.jar. Planning creates each connector's table sink, which validates the
options, but opens no connection.
"""
import glob
import os

from pyflink.table import EnvironmentSettings, TableEnvironment

import sql_pipelines as q

JARS = ";".join("file:///" + p.replace("\\", "/") for p in sorted(glob.glob(os.path.join(os.environ["FLINK_JARS"], "*.jar"))))
FILL = {"${PG_PASSWORD}": "placeholder", "${MONGO_URI}": "mongodb://mongo:27017"}


def fill(sql):
    for k, v in FILL.items():
        sql = sql.replace(k, v)
    return sql


for name, ddl in q.SINKS.items():
    t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
    t_env.get_config().set("pipeline.jars", JARS)
    t_env.execute_sql(q.KAFKA_SOURCE)
    t_env.execute_sql(fill(ddl))
    try:
        plan = t_env.explain_sql(q.INSERTS[name])
    except Exception as e:                                   # report and carry on with the next sink
        cause = [l for l in str(e).splitlines() if "Caused by" in l or "ValidationException" in l]
        print(f"FAILED   {name:<24} {(cause[-1] if cause else str(e).splitlines()[0])[:200]}")
        continue
    sink_line = next(l.strip() for l in plan.splitlines() if l.strip().startswith("Sink(table=["))
    print(f"plan ok  {name:<24} {sink_line[:60]}")
