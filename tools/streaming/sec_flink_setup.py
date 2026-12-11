"""Group 5b: local PyFlink setup with Kafka (brief section 5.2). Versions: SOURCES.md, Phase 4."""
from ui import *
from sec_flink_arch import FD, FLINK_VERIFIED, KAFKA

MVN = 'https://repo1.maven.org/maven2/org/apache/flink'

VERSIONS = [
 ['Apache Flink', '<strong>1.20.6</strong> (1.20 is the long-term support line)', 'Latest is 2.3.1, but see the connector table below'],
 ['PyFlink', '<code>apache-flink==1.20.6</code>', 'Python 3.8, 3.9, 3.10 or 3.11'],
 ['Java', '11 (recommended)', 'Java 8 is deprecated since Flink 1.15; Java 17 support is experimental in the 1.x line'],
 ['Kafka connector', '<code>flink-sql-connector-kafka-3.4.0-1.20.jar</code>', 'Bundles kafka-clients 3.4.0; Kafka 4.x brokers accept Java clients from 2.1'],
 ['Kafka broker', '<code>apache/kafka:4.4.0</code>', 'The same broker as the Spark examples'],
 ['Docker image', '<code>flink:1.20.6-scala_2.12-java11</code>', 'Extended below with Python and PyFlink'],
]

CONNECTORS = [
 ['Kafka', '3.4.0-1.20', '5.1.0-2.2', '5.1.0-2.3'],
 ['JDBC', '3.4.0-1.20', '4.1.0-2.2', 'none yet'],
 ['MongoDB', '2.0.0-1.20.0', 'none yet', 'none yet'],
 ['Kinesis Data Streams and Firehose (AWS connectors)', '5.1.0-1.20', 'none yet (6.0.1 is for 2.0)', 'none yet'],
 ['OpenSearch', 'none (last release is for 1.19)', 'none yet', 'none yet'],
 ['Iceberg (<code>iceberg-flink-runtime</code>)', '1.12.0', '1.12.0', '1.12.0'],
 ['S3 file system (<code>flink-s3-fs-hadoop</code>)', 'ships with Flink', 'ships with Flink', 'ships with Flink'],
]

DOCKERFILE = '''
# Dockerfile: the official Flink image plus Python and PyFlink (pattern from the Flink Docker docs)
FROM flink:1.20.6-scala_2.12-java11
RUN apt-get update -y && \\
    apt-get install -y python3 python3-pip python3-dev && rm -rf /var/lib/apt/lists/*
RUN ln -s /usr/bin/python3 /usr/bin/python
RUN pip3 install apache-flink==1.20.6
# connectors on the classpath of every job
ADD https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-kafka/3.4.0-1.20/flink-sql-connector-kafka-3.4.0-1.20.jar /opt/flink/lib/
'''

COMPOSE = '''
# docker-compose.yml: Kafka 4.4 (KRaft, one node) and a Flink 1.20 session cluster. Local development only.
services:
  kafka:
    image: apache/kafka:4.4.0
    container_name: kafka
    ports:
      - "9092:9092"
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      # two listeners: containers use kafka:29092, programs on your machine use localhost:9092
      KAFKA_LISTENERS: INTERNAL://0.0.0.0:29092,EXTERNAL://0.0.0.0:9092,CONTROLLER://localhost:9093
      KAFKA_ADVERTISED_LISTENERS: INTERNAL://kafka:29092,EXTERNAL://localhost:9092
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,INTERNAL:PLAINTEXT,EXTERNAL:PLAINTEXT
      KAFKA_INTER_BROKER_LISTENER_NAME: INTERNAL
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@localhost:9093
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_NUM_PARTITIONS: 3

  jobmanager:
    build: .                      # the Dockerfile above
    image: pyflink:1.20.6
    ports:
      - "8081:8081"               # web UI and REST API
    command: jobmanager
    volumes:
      - ./jobs:/opt/jobs
      - ./state:/opt/state
    environment:
      - |
        FLINK_PROPERTIES=
        jobmanager.rpc.address: jobmanager
        execution.checkpointing.dir: file:///opt/state/checkpoints
        execution.checkpointing.savepoint-dir: file:///opt/state/savepoints

  taskmanager:
    image: pyflink:1.20.6
    depends_on:
      - jobmanager
    command: taskmanager
    scale: 1
    volumes:
      - ./jobs:/opt/jobs
      - ./state:/opt/state
    environment:
      - |
        FLINK_PROPERTIES=
        jobmanager.rpc.address: jobmanager
        taskmanager.numberOfTaskSlots: 4
'''

RUN = '''
docker compose build
docker compose up -d

# topics (the CLI scripts live in /opt/kafka/bin inside the apache/kafka image)
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic bank.txn.v1 --partitions 3 --replication-factor 1
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic bank.txn.alerts --partitions 3 --replication-factor 1

# sample data: the producer from the PySpark setup section writes to bank.txn.v1 on localhost:9092
python producer.py

# submit a PyFlink job to the session cluster (jobs/ is mounted at /opt/jobs)
docker compose exec jobmanager ./bin/flink run --python /opt/jobs/txn_job.py

# list running jobs; stop one with a savepoint; resume from it
docker compose exec jobmanager ./bin/flink list
docker compose exec jobmanager ./bin/flink stop --savepointPath file:///opt/state/savepoints <job-id>
docker compose exec jobmanager ./bin/flink run --fromSavepoint file:///opt/state/savepoints/<savepoint-dir> \\
  --python /opt/jobs/txn_job.py
'''

LOCAL = '''
# Without Docker: PyFlink starts an embedded mini cluster inside the Python process.
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\\Scripts\\activate
python -m pip install apache-flink==1.20.6          # needs Java 11 on PATH (JAVA_HOME)
python txn_job.py                                    # add the Kafka jar with env.add_jars(...)
'''


def setup_section():
    blocks = [
     p('A local Flink environment for the examples on this page: a Kafka broker, a Flink session cluster with '
       'Python installed, and the Kafka connector on the classpath. Every version below was checked against the '
       'Flink downloads page, the Flink 1.20 documentation and Maven Central on 11 December 2026.'),
     h3('Choosing the Flink version: connectors decide'),
     p('Flink 2.3.1 is the newest release, but connectors are released separately and lag behind. For a pipeline '
       'that reads Kafka and writes to JDBC, MongoDB or AWS, only the 1.20 line has every connector, so the '
       'examples here use <strong>Flink 1.20.6</strong>. Published connector versions on Maven Central:'),
     table(['Connector', 'Flink 1.20', 'Flink 2.2', 'Flink 2.3'], CONNECTORS),
     note('Check this table again before upgrading: a Flink upgrade is blocked by the slowest connector your job '
          'uses. OpenSearch has no connector for 1.20 or 2.x; the destinations section shows the alternative.'),
     h3('Versions used on this page'),
     table(['Component', 'Version', 'Notes'], VERSIONS),
     h3('Docker image with PyFlink'),
     p('The official <code>flink</code> image has no Python. The Flink Docker documentation extends it with Python '
       'and PyFlink; this version also adds the Kafka connector jar to <code>/opt/flink/lib</code>, so every job can '
       'use it without shipping jars.'),
     code(DOCKERFILE, 'illustrative', 'dockerfile', 'Dockerfile'),
     h3('Docker Compose: Kafka plus a Flink session cluster'),
     p('Kafka needs two listeners: Flink runs in containers and reaches the broker as <code>kafka:29092</code>, '
       'while the producer on your machine uses <code>localhost:9092</code>. The JobManager and TaskManager get '
       'their settings from <code>FLINK_PROPERTIES</code>; four task slots let a job run with parallelism 4.'),
     code(COMPOSE, 'static', 'yaml', 'docker-compose.yml'),
     h3('Topics, sample data and job submission'),
     code(RUN, 'illustrative', 'bash', 'commands'),
     p(f'The sample producer is the one in <a href="{KAFKA}#spark-kafka-setup">PySpark with Kafka: Local Setup</a>; the '
       'Flink jobs read the same <code>bank.txn.v1</code> JSON events as the Spark examples, so you can compare the '
       'two engines on identical data.'),
     h3('The Flink dashboard'),
     ul(['Open <code>http://localhost:8081</code>. The overview shows available task slots and running jobs.',
         'Click a job to see its dataflow graph: chained operators appear as one box. Select an operator and open '
         'the <strong>Back Pressure</strong> tab to see how much of each second its subtasks are busy, '
         'backpressured or idle.',
         "The job's checkpoint monitoring tab (Overview, History, Summary, Configuration) shows each checkpoint's "
         'size and duration; the alignment duration, the time between the first and last barrier, grows when '
         'backpressure slows aligned checkpoints.',
         "A watermark stuck far in the past usually means an idle Kafka partition: check the operator's watermark "
         'metrics and the idleness setting of the watermark strategy.']),
     h3('Running without Docker'),
     code(LOCAL, 'illustrative', 'bash', 'local'),
     note('PyFlink starts a JVM, so Java must be installed even for local runs. Connector jars can be added in code '
          'with <code>env.add_jars("file:///path/flink-sql-connector-kafka-3.4.0-1.20.jar")</code> for DataStream jobs, '
          'or with the <code>pipeline.jars</code> setting for Table and SQL jobs. <code>flink run</code> accepts only one '
          '<code>--jarfile</code>, so jobs that need several connectors use <code>/opt/flink/lib</code> or a fat jar.'),
     refs([('Flink downloads and connector releases', 'https://flink.apache.org/downloads/'),
           ('PyFlink installation (1.20)', FD + '/dev/python/installation/'),
           ('Java compatibility', FD + '/deployment/java_compatibility/'),
           ('Flink with Docker (session mode, PyFlink image)', FD + '/deployment/resource-providers/standalone/docker/'),
           ('PyFlink dependency management', FD + '/dev/python/dependency_management/'),
           ('Command-line interface', FD + '/deployment/cli/'),
           ('Kafka SQL connector jar on Maven Central', MVN + '/flink-sql-connector-kafka/3.4.0-1.20/')], FLINK_VERIFIED),
    ]
    return ('flink-setup', 'PyFlink with Kafka: Local Setup', blocks)
