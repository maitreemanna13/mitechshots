"""Build fraud_job.py's execution plan with the real Kafka connector jar. Nothing is submitted."""
import json
import os
import runpy

from pyflink.datastream import StreamExecutionEnvironment

JAR = os.path.join(os.environ["FLINK_JARS"], "flink-sql-connector-kafka-3.4.0-1.20.jar").replace("\\", "/")
create = StreamExecutionEnvironment.get_execution_environment


def with_jar(*args):
    env = create(*args)
    env.add_jars("file:///" + JAR)
    return env


def show_plan(self, job_name=None):
    nodes = json.loads(self.get_execution_plan())["nodes"]
    print(f"plan ok  {job_name}: {len(nodes)} operators")
    for n in nodes:
        print(f"plan ok    {n['type'][:70]}  (parallelism {n['parallelism']})")


StreamExecutionEnvironment.get_execution_environment = staticmethod(with_jar)
StreamExecutionEnvironment.execute = show_plan
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fraud_job.py"), run_name="__main__")
