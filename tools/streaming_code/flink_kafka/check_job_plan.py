"""Build the execution plan of txn_job.py with the real Kafka connector jar, without a broker.

env.execute() is replaced by printing the plan's operators, so the job graph is constructed (every
builder call reaches the Java connector) but nothing is submitted. Set FLINK_JARS as for check_plans.py.
"""
import json
import os
import runpy

from pyflink.datastream import StreamExecutionEnvironment

KAFKA_JAR = os.path.join(os.environ["FLINK_JARS"], "flink-sql-connector-kafka-3.4.0-1.20.jar")
_create = StreamExecutionEnvironment.get_execution_environment


def env_with_jar(*args, **kwargs):
    env = _create(*args, **kwargs)
    env.add_jars("file:///" + KAFKA_JAR.replace("\\", "/"))
    return env


def show_plan(self, job_name=None):
    nodes = json.loads(self.get_execution_plan())["nodes"]
    print(f"plan ok  {job_name}: {len(nodes)} operators")
    for n in nodes:
        print(f"plan ok    {n['type']}  (parallelism {n['parallelism']})")


StreamExecutionEnvironment.get_execution_environment = staticmethod(env_with_jar)
StreamExecutionEnvironment.execute = show_plan
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "txn_job.py"), run_name="__main__")
