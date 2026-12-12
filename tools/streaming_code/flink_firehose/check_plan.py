"""Build the execution plan of firehose_job.py with the real Kafka and Firehose connector jars, without a broker or AWS.

env.execute() is replaced by printing the plan's operators: every builder call reaches the Java connectors
and the job graph is built, but nothing is submitted. Set FLINK_JARS to the folder that holds the jars.
"""
import json
import os
import runpy

from pyflink.datastream import StreamExecutionEnvironment

JARS = [os.path.join(os.environ["FLINK_JARS"], n) for n in
        ("flink-sql-connector-kafka-3.4.0-1.20.jar", "flink-sql-connector-aws-kinesis-firehose-5.1.0-1.20.jar")]
_create = StreamExecutionEnvironment.get_execution_environment


def env_with_jars(*args, **kwargs):
    env = _create(*args, **kwargs)
    env.add_jars(*["file:///" + j.replace("\\", "/") for j in JARS])
    return env


def show_plan(self, job_name=None):
    nodes = json.loads(self.get_execution_plan())["nodes"]
    print(f"plan ok  {job_name}: {len(nodes)} operators")
    for n in nodes:
        print(f"plan ok    {n['type']}  (parallelism {n['parallelism']})")


StreamExecutionEnvironment.get_execution_environment = staticmethod(env_with_jars)
StreamExecutionEnvironment.execute = show_plan
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "firehose_job.py"), run_name="__main__")
