"""Build the execution plan of datastream_job.py with the real legacy Kinesis connector jar, without AWS.

env.execute() is replaced by printing the plan's operators, so the FlinkKinesisConsumer is constructed in the
JVM and the job graph is built, but nothing is submitted and no AWS call is made.
Set FLINK_LEGACY_JAR to flink-sql-connector-kinesis-5.1.0-1.20.jar (kept apart from the other jars, because it
also registers the 'kinesis' table factory).
"""
import json
import os
import runpy

from pyflink.datastream import StreamExecutionEnvironment

JAR = os.environ["FLINK_LEGACY_JAR"]
_create = StreamExecutionEnvironment.get_execution_environment


def env_with_jar(*args, **kwargs):
    env = _create(*args, **kwargs)
    env.add_jars("file:///" + JAR.replace("\\", "/"))
    return env


def show_plan(self, job_name=None):
    nodes = json.loads(self.get_execution_plan())["nodes"]
    print(f"plan ok  {job_name}: {len(nodes)} operators")
    for n in nodes:
        print(f"plan ok    {n['type']}  (parallelism {n['parallelism']})")


StreamExecutionEnvironment.get_execution_environment = staticmethod(env_with_jar)
StreamExecutionEnvironment.execute = show_plan
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "datastream_job.py"), run_name="__main__")
