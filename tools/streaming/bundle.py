"""Build assets/downloads/streaming-examples.zip from tools/streaming_code (brief section 17).

The archive has a fixed file order and fixed timestamps, so it changes only when an example changes.
"""
import io
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from sec_spark_kafka import COMPOSE

CODE = os.path.join(os.path.dirname(HERE), 'streaming_code')
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'downloads', 'streaming-examples.zip')
URL = 'assets/downloads/streaming-examples.zip'
TOP = 'streaming-examples/'

README = '''# MiTechShots streaming examples

Code from the MiTechShots guides on Kafka, Kinesis, Firehose, Spark and Flink. The pages explain each file:
https://mitechshots.com/Streaming%20Architecture%20Reference.html

## Start here: no setup

These folders need only Python 3.10 or later. Run the tests inside a folder:

    cd exercises
    python -m unittest

| Folder | What it shows |
|---|---|
| `exercises` | Six coding exercises with solutions |
| `kafka_semantics` | At-most-once, at-least-once and exactly-once, simulated |
| `kafka_sizing` | Brokers, partitions and disk from a workload |
| `capacity` | Size and monthly cost for Kafka, Kinesis, Spark, Flink and Firehose |
| `schema_compat` | Which schema changes are compatible |
| `cdc_apply` | Apply change events that arrive repeated or late |
| `firehose_transform` | Lambda transformation for Firehose |
| `project_fanout` | One topic, four destinations, each with its own retries |
| `kinesis_client`, `firehose_client` | Producers and a consumer, tested against an in-memory service |
| `project_fraud`, `project_iot` | `python -m unittest` tests the alert application and the partition keys |

## Spark examples

Tested with Java 8, PySpark 3.5.0 and Delta 3.2.0. The first run downloads the Delta jars.

    pip install -r requirements-spark.txt
    cd spark_kafka
    python processing.py

Also: `spark_kafka/cdc_delta.py`, `spark_kafka/multisink.py`, `spark_kinesis/processing_local.py`,
`spark_firehose/to_firehose_local.py`, `project_bank/run_local.py`, `project_cdc/rebuild_and_serve.py`.
They read local files in place of Kafka, Kinesis and Firehose. Keep the folders side by side, because some projects
import modules from `spark_kafka`.

## Flink examples

Tested with PyFlink 1.20.6. Use a separate environment, because its requirements conflict with other packages.

    pip install -r requirements-flink.txt
    cd flink_kafka
    python processing_local.py

Also: `flink_kafka/sql_local.py`, `flink_kafka/usecases_local.py`, `flink_kinesis/sql_local.py`, and `run_local.py` in
`project_fraud`, `project_aws` and `project_iot`. On Windows, use a path without spaces. Scripts called `check_*` also
need the connector jars named on the PyFlink page, with their paths in the variable `FLINK_JARS`.

## Files with a real connection

`txn_job.py`, `datastream_job.py`, `firehose_job.py`, `fraud_job.py`, `iot_job.py`, `fanout_job.py`, `project_aws/main.py`,
`producer.py` and `consumer.py` connect to Kafka or AWS. They were checked without a connection: no example here has
run against a Kafka broker or an AWS account. `docker-compose.yml` starts a local Kafka broker for your own tests:

    docker compose up -d
    docker compose down -v      # stops Kafka and deletes its data

**AWS costs money.** The files in `firehose_config` and `project_aws/stack.yaml` describe resources that AWS bills by the hour or
by volume. Delete them after a test. Take credentials from an IAM role or an AWS profile, never from the code.

## Recorded output

A file `name.out.txt` holds the output of `name.py` from our run. Its first line is a checksum of the source code.
`record.py` runs the scripts in its folder again and replaces these files.
'''
SPARK = 'pyspark==3.5.0\ndelta-spark==3.2.0\n'
FLINK = 'apache-flink==1.20.6\n'
AWS = '# Only for real AWS calls and for firehose_config/check_configs.py\nboto3>=1.40\nbotocore>=1.40\n'


def files():
    out = {'README.md': README, 'requirements-spark.txt': SPARK, 'requirements-flink.txt': FLINK, 'requirements-aws.txt': AWS,
           'docker-compose.yml': COMPOSE.strip('\n') + '\n'}
    for d, dirs, names in os.walk(CODE):
        dirs[:] = sorted(x for x in dirs if x != '__pycache__')
        for n in sorted(names):
            if n.endswith(('.py', '.json', '.yaml', '.out.txt')):
                p = os.path.join(d, n)
                with open(p, encoding='utf-8', newline='') as f:
                    out[os.path.relpath(p, CODE).replace(os.sep, '/')] = f.read().replace('\r\n', '\n')
    return out


def build():
    """Write the archive if its content changed; return (number of files, size in KB)."""
    buf, fs = io.BytesIO(), files()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(fs):
            info = zipfile.ZipInfo(TOP + name, (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, fs[name].encode('utf-8'))
    data = buf.getvalue()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if not os.path.exists(OUT) or open(OUT, 'rb').read() != data:
        with open(OUT, 'wb') as f:
            f.write(data)
    return len(fs), round(len(data) / 1024)


if __name__ == '__main__':
    print('%d files, %d KB' % build())
