"""Plan iot_job.py with the real Kinesis and Firehose connector jars. Nothing connects to AWS."""
import glob
import os

from pyflink.datastream import StreamExecutionEnvironment
from pyflink.table import StreamTableEnvironment

import iot_job

env = StreamExecutionEnvironment.get_execution_environment()
env.add_jars(*["file:///" + p.replace("\\", "/") for p in glob.glob(os.path.join(os.environ["FLINK_JARS"], "*kinesis*.jar"))])
plan = iot_job.main(StreamTableEnvironment.create(env), run=False)
for line in plan.split("== Optimized Physical Plan ==")[0].splitlines():
    if "Sink(" in line:
        print("plan ok ", line.strip()[:110])
