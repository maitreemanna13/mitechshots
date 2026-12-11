"""Chapter: Lab - Kafka, PyFlink and MongoDB with Docker (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Kafka Docker image documentation, the Apache Flink documentation (Docker setup, PyFlink, Kafka
and MongoDB SQL connectors, window table-valued functions) and the pymongo API; explanations, code, examples and
diagrams are original. The Docker Compose stack, Dockerfile and PyFlink job are marked untested: this course's test
environment does not run Docker or PyFlink. The local pure-Python equivalent in tools/course_code/local_stack is
tested by tools/test_course_code.py.
"""

COMPOSE = '''services:
  kafka:
    image: apache/kafka:3.8.0
    ports: ["9092:9092"]
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      KAFKA_LISTENERS: HOST://:9092,DOCKER://:29092,CONTROLLER://:9093
      KAFKA_ADVERTISED_LISTENERS: HOST://localhost:9092,DOCKER://kafka:29092
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: HOST:PLAINTEXT,DOCKER:PLAINTEXT,CONTROLLER:PLAINTEXT
      KAFKA_INTER_BROKER_LISTENER_NAME: DOCKER
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@kafka:9093
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1

  mongo:
    image: mongo:7.0
    ports: ["27017:27017"]

  jobmanager:
    build: ./flink
    command: jobmanager
    ports: ["8081:8081"]          # Flink web UI
    volumes: ["./job:/opt/job"]
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: jobmanager
        parallelism.default: 1

  taskmanager:
    build: ./flink
    command: taskmanager
    depends_on: [jobmanager]
    volumes: ["./job:/opt/job"]
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: jobmanager
        taskmanager.numberOfTaskSlots: 2'''

DOCKERFILE = '''# flink/Dockerfile: Flink 1.18.1 with Python, PyFlink and the two SQL connector jars
FROM flink:1.18.1-scala_2.12-java11
RUN apt-get update -y && apt-get install -y python3 python3-pip && rm -rf /var/lib/apt/lists/* \\
    && ln -s /usr/bin/python3 /usr/bin/python
RUN pip3 install apache-flink==1.18.1
ADD --chmod=644 https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-kafka/3.2.0-1.18/flink-sql-connector-kafka-3.2.0-1.18.jar /opt/flink/lib/
ADD --chmod=644 https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-mongodb/1.2.0-1.18/flink-sql-connector-mongodb-1.2.0-1.18.jar /opt/flink/lib/'''

JOB = '''# job/payments_job.py: totals per account per minute, from Kafka into MongoDB
from pyflink.table import EnvironmentSettings, TableEnvironment

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.get_config().set("execution.checkpointing.interval", "10 s")
t_env.get_config().set("parallelism.default", "1")   # one partition: more source subtasks would sit idle

t_env.execute_sql("""
CREATE TABLE payments (
  event_id   STRING,
  account    STRING,
  amount     DECIMAL(12, 2),
  event_time TIMESTAMP(3),
  WATERMARK FOR event_time AS event_time - INTERVAL '30' SECOND
) WITH (
  'connector' = 'kafka',
  'topic' = 'payments',
  'properties.bootstrap.servers' = 'kafka:29092',
  'properties.group.id' = 'flink-payments',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json'
)""")

t_env.execute_sql("""
CREATE TABLE minute_totals (
  _id          STRING,
  account      STRING,
  window_start TIMESTAMP(3),
  total        DECIMAL(14, 2),
  n            BIGINT,
  PRIMARY KEY (_id) NOT ENFORCED
) WITH (
  'connector' = 'mongodb',
  'uri' = 'mongodb://mongo:27017',
  'database' = 'monitoring',
  'collection' = 'minute_totals'
)""")

t_env.execute_sql("""
INSERT INTO minute_totals
SELECT CONCAT(account, '|', DATE_FORMAT(window_start, 'yyyy-MM-dd HH:mm')),
       account, window_start, SUM(amount), COUNT(*)
FROM TABLE(TUMBLE(TABLE payments, DESCRIPTOR(event_time), INTERVAL '1' MINUTES))
GROUP BY account, window_start, window_end""")'''

PRODUCER = '''# produce.py: run on your machine after the stack is up (pip install confluent-kafka)
import time
from confluent_kafka import Producer

from pipeline import EVENTS, to_json      # the lab's events and record format

p = Producer({"bootstrap.servers": "localhost:9092", "enable.idempotence": True})
for event in EVENTS:
    p.produce("payments", key=event[1], value=to_json(event))
    p.flush()
    time.sleep(1)    # longer than Flink's 200 ms watermark interval, so watermarks follow each record'''

COMMANDS = '''# 1. start the stack (first build downloads images and jars)
docker compose up -d --build

# 2. create the topic: one partition, so the watermark follows one ordered stream
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic payments --partitions 1 --replication-factor 1

# 3. submit the job, then check it is RUNNING at http://localhost:8081
docker compose exec jobmanager ./bin/flink run -py /opt/job/payments_job.py

# 4. send the events (from course_code/local_stack, with produce.py beside pipeline.py)
python produce.py

# 5. read the results
docker compose exec mongo mongosh --quiet monitoring \\
  --eval 'db.minute_totals.find().sort({_id: 1}).forEach(d => print(d._id, d.total, d.n))'

# 6. stop and remove everything, including data
docker compose down -v'''

CHAPTER = {
    'slug': 'local-kafka-pyflink-mongodb-lab',
    'title': 'Lab: Kafka, PyFlink and MongoDB with Docker',
    'description': 'Build a local Kafka, PyFlink and MongoDB pipeline with Docker Compose, and test its windowing, '
                   'deduplication and replay logic with a pure-Python equivalent.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Docker stack (untested here): apache/kafka 3.8.0 (KRaft), Flink 1.18.1 with PyFlink 1.18.1, '
                'flink-sql-connector-kafka 3.2.0-1.18, flink-sql-connector-mongodb 1.2.0-1.18, mongo 7.0. Local '
                'equivalent tested with Python 3.10.',
    'lab_minutes': 90,
    'prerequisites': [
        'Apache Flink and PyFlink, Event Time, Windows and Watermarks, and Exactly-Once Semantics (earlier in this '
        'module). Docker Desktop or Docker Engine with Compose for the Docker part.',
    ],
    'objectives': [
        'Run Kafka in KRaft mode, a Flink cluster with PyFlink, and MongoDB with Docker Compose.',
        'Write a PyFlink Table API job that windows a Kafka topic by event time and upserts into MongoDB.',
        'Predict the job\'s output, including late and duplicate events, from a tested local equivalent.',
        'Explain why an upsert sink keyed by a deterministic _id makes replay after a crash safe.',
        'Diagnose the common local-stack failures: listeners, idle source subtasks and missing jars.',
    ],
    'why': '<p>Reading about Kafka and Flink is not the same as having run them together. A local stack lets you '
           'break things safely: kill the job, replay the topic, change the watermark, and see what lands in the '
           'database.</p>'
           '<p>This chapter has two parts. The Docker part gives a complete Compose stack, Dockerfile, PyFlink job, '
           'producer and commands; it is marked <strong>untested</strong> because this course\'s build machine '
           'does not run Docker, so check it against the versions you install. The local part runs the same logic '
           'in plain Python, with tested output: it tells you exactly what the Flink job should write, so you can '
           'check your stack against it.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Platform Engineer'],
    'outcomes': [
        'A Docker Compose stack for Kafka, Flink with PyFlink, and MongoDB.',
        'A PyFlink job with event-time windows and an upsert sink.',
        'A tested reference for what the job should produce, before and after a crash.',
    ],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Kafka</strong> holds the <code>payments</code> topic. The producer on your machine connects to
<code>localhost:9092</code>; containers connect to <code>kafka:29092</code>. Two listeners are needed because the
broker must advertise an address each client can reach.</li>
<li><strong>Flink</strong> runs as a JobManager (coordinates, serves the web UI on port 8081) and a TaskManager
(runs the work). The PyFlink job is submitted to the JobManager.</li>
<li><strong>MongoDB</strong> stores one document per account per minute, keyed by <code>_id</code>.</li>
<li><strong>The job</strong> reads payments, groups them into one-minute event-time windows per account, and writes
the total and count when each window closes.</li>
</ul>''',
        'intermediate': '''
<p><strong>What the local equivalent produces</strong> (watermark = largest event time minus 30 seconds):</p>
<ul>
<li>Six documents: acct-1 10:00 total 22.75 (3 events), acct-2 10:00 40.00, acct-2 10:01 15.00, acct-3 10:01 99.00,
acct-2 10:02 20.00, acct-3 10:02 1.00.</li>
<li>e05 (10:00:10) arrives when the watermark is 10:00:32: behind the watermark, but its window has not closed, so it
is counted.</li>
<li>e07 (10:00:58) arrives after the 10:00 windows have closed: dropped as late.</li>
<li>e03 is sent twice; with deduplication it is counted once. Without it, acct-1 10:00 becomes 30.00 from 4
events.</li>
<li>acct-1 10:03 (from e10) stays open: nothing moves the watermark past 10:04 in a stream that never ends.</li>
</ul>
<p><strong>The Flink job as written has no deduplication step</strong>, so on the Docker stack expect acct-1 10:00 to
show 30.00 and 4. Adding deduplication is one of the extensions.</p>''',
        'advanced': '''
<p><strong>Why the job sets parallelism to 1.</strong> Flink's Kafka source tracks a watermark per partition and the
operator's watermark is the minimum across its inputs. With one partition and several source subtasks, the subtasks
with no partition never advance, so no window ever closes. Either match parallelism to partitions or set
<code>table.exec.source.idle-timeout</code>.</p>
<p><strong>Why the producer sleeps.</strong> Flink emits watermarks periodically (every 200 ms by default,
<code>pipeline.auto-watermark-interval</code>), not after every record. If all eleven records arrive within one
interval, the watermark has not moved when e07 arrives, and e07 is counted. The local model advances the watermark
after every record; a one-second pause between records makes the real job behave the same way. This is a real
property of streaming systems: late-data outcomes depend on arrival timing, which is why tests feed data in
controlled steps.</p>
<p><strong>Replay and the sink.</strong> The MongoDB connector writes in upsert mode when the table has a primary key,
and its documented delivery guarantee is at-least-once: after a failure, Flink restores the last checkpoint and
replays from its Kafka offsets, so some windows are written again. In the local run (checkpoint every 4 records,
crash after record 10, restart from the checkpoint after record 8):</p>
<ul>
<li>Upsert by <code>_id</code> (<code>replace_one</code> with <code>upsert=True</code>): 8 writes, 6 documents,
identical checksum to the run without a crash.</li>
<li>Insert with the same <code>_id</code>: fails on replay with a duplicate key.</li>
<li>Insert with generated ids: 8 documents, two of them duplicates.</li>
</ul>
<p>A deterministic key turns at-least-once delivery into a correct final state.</p>''',
        'architect': '''
<p><strong>Local stacks are for learning and tests, not sizing.</strong> One broker with replication factor 1, one
TaskManager and an unauthenticated MongoDB are fine on a laptop and wrong everywhere else. Keep the Compose file in
the repository so every engineer runs the same versions, and pin image and connector versions: the Kafka and MongoDB
connectors are released separately from Flink and each build targets specific Flink versions.</p>
<p><strong>Make the local stack testable.</strong> The pattern in this chapter generalises: keep the business logic
(windowing rules, keys, deduplication) small enough to mirror in plain code, generate deterministic input, and check
the real stack's output against the reference. Integration tests can then run the stack in CI with
Testcontainers or Compose and compare results.</p>
<p><strong>From laptop to production.</strong> The same job moves to a managed Kafka, a Flink deployment on Kubernetes
(the Flink Kubernetes Operator) or a managed Flink service, and a replicated MongoDB. What changes: replication and
<code>min.insync.replicas</code>, checkpoint storage on durable object storage, secrets for connection strings,
savepoints for upgrades, and monitoring of consumer lag, checkpoint duration and watermark progress.</p>''',
    },
    'diagrams': [
        {
            'id': 'stack',
            'title': 'The local stack',
            'caption': 'Your machine produces to Kafka on localhost:9092; Flink reads from kafka:29092 inside the '
                       'Compose network and writes to MongoDB.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Local Kafka, Flink and MongoDB stack</title>
<desc id="st-d">A producer on the host sends to Kafka at localhost 9092. Inside Docker, the Flink JobManager and TaskManager run the PyFlink job, which reads Kafka at kafka 29092 and writes to MongoDB at mongo 27017. The Flink web UI is on port 8081.</desc>
<rect class="dg-box" x="10" y="80" width="110" height="50" rx="4"/><text class="dg-txt" x="22" y="102">produce.py</text><text class="dg-mut" x="22" y="120">on the host</text>
<rect class="dg-mut" x="150" y="20" width="480" height="170" rx="6" fill="none"/><text class="dg-mut" x="160" y="40">docker compose network</text>
<g class="dg-acc"><rect x="170" y="80" width="110" height="50" rx="4"/><rect x="340" y="60" width="140" height="90" rx="4"/><rect x="520" y="80" width="100" height="50" rx="4"/></g>
<g class="dg-txt"><text x="182" y="102">Kafka</text><text x="352" y="82">Flink</text><text x="532" y="102">MongoDB</text></g>
<g class="dg-mut"><text x="182" y="120">payments</text><text x="352" y="102">JobManager :8081</text><text x="352" y="122">TaskManager</text><text x="352" y="142">payments_job.py</text><text x="532" y="120">minute_totals</text>
<text x="122" y="75">:9092</text><text x="285" y="95">:29092</text><text x="484" y="95">upsert</text></g>
<g class="dg-line"><line x1="120" y1="105" x2="170" y2="105"/><line x1="280" y1="105" x2="340" y2="105"/><line x1="480" y1="105" x2="520" y2="105"/></g>
</svg>''',
        },
        {
            'id': 'event-outcomes',
            'title': 'What happens to each event',
            'caption': 'From the local equivalent. The watermark is the largest event time so far minus 30 seconds.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="eo-t eo-d" class="dg">
<title id="eo-t">Event outcomes</title>
<desc id="eo-d">Most events are counted in their window. The second copy of e03 is skipped by deduplication. e05 at 10:00:10 is behind the watermark of 10:00:32 but its window is open, so it is counted. e06 at 10:01:30 moves the watermark to 10:01:00 and closes the 10:00 windows. e07 at 10:00:58 then arrives after its window closed and is dropped. e10 at 10:03:31 sits in a window that stays open.</desc>
<g class="dg-acc"><rect x="10" y="10" width="620" height="30" rx="3"/><rect x="10" y="80" width="620" height="30" rx="3"/><rect x="10" y="115" width="620" height="30" rx="3"/></g>
<g class="dg-warn"><rect x="10" y="45" width="620" height="30" rx="3"/><rect x="10" y="150" width="620" height="30" rx="3"/></g>
<rect class="dg-box" x="10" y="185" width="620" height="30" rx="3"/>
<g class="dg-txt"><text x="20" y="30">e01-e04, e06, e08, e09: counted in their windows</text>
<text x="20" y="65">e03 sent again: skipped by deduplication (counted twice without it)</text>
<text x="20" y="100">e05 10:00:10, watermark 10:00:32: window still open - counted</text>
<text x="20" y="135">e06 10:01:30: watermark 10:01:00 - the 10:00 windows close and are written</text>
<text x="20" y="170">e07 10:00:58: its window already closed - dropped as late</text>
<text x="20" y="205">e10 10:03:31: window 10:03 stays open while the stream runs</text></g>
</svg>''',
        },
        {
            'id': 'replay-sinks',
            'title': 'Crash and replay against three sinks',
            'caption': 'From the local equivalent: crash after record 10, restart from the checkpoint after record 8.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Replay against sinks</title>
<desc id="rs-d">Upsert by _id: 8 writes, 6 documents, same checksum as without the crash. Insert with the same _id: fails on replay with a duplicate key. Insert with generated ids: 8 documents, two duplicates.</desc>
<rect class="dg-acc" x="10" y="15" width="620" height="40" rx="3"/>
<g class="dg-warn"><rect x="10" y="65" width="620" height="40" rx="3"/><rect x="10" y="115" width="620" height="40" rx="3"/></g>
<g class="dg-txt"><text x="20" y="40">replace_one by _id, upsert: 8 writes, 6 documents, checksum unchanged</text>
<text x="20" y="90">insert_one with the same _id: duplicate key error on replay</text>
<text x="20" y="140">insert with generated ids: 8 documents, 2 duplicates</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run the tested local equivalent to learn what the pipeline should produce, then build the Docker '
                'stack and check its output against it.',
        'setup': '<p>Local part: Python 3.10 or later, no other dependencies. Docker part: Docker with Compose v2 and '
                 'about 4 GB of free memory; create a folder with <code>docker-compose.yml</code>, '
                 '<code>flink/Dockerfile</code> and <code>job/payments_job.py</code> from the blocks below. The Docker '
                 'blocks are <strong>untested</strong> on this course\'s build machine; versions were checked to '
                 'exist on Docker Hub and Maven Central.</p>',
        'steps': [
            '<strong>Run</strong> <code>python stack_lab.py</code> and <code>python -m unittest test_pipeline.py</code> '
            'in <code>course_code/local_stack</code>. Note the six documents and the fate of e03, e05 and e07.',
            '<strong>Build the stack</strong> with the commands block. Check the job is RUNNING in the Flink UI.',
            '<strong>Produce</strong> the events with <code>produce.py</code> and read <code>minute_totals</code> '
            'with mongosh.',
            '<strong>Compare</strong> with the local output. Expect acct-1 10:00 to be 30.00 from 4 events, because '
            'the Flink job has no deduplication.',
            '<strong>Break it</strong>: cancel the job in the UI, resubmit it, and confirm the documents are '
            'unchanged after the topic is read again from the earliest offset.',
        ],
        'code': [
            {'title': 'pipeline.py (local equivalent)', 'lang': 'python', 'status': 'tested',
             'file': 'local_stack/pipeline.py'},
            {'title': 'stack_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'local_stack/stack_lab.py',
             'output': 'local_stack/stack_lab'},
            {'title': 'test_pipeline.py', 'lang': 'python', 'status': 'tested',
             'file': 'local_stack/test_pipeline.py'},
            {'title': 'docker-compose.yml', 'lang': 'yaml', 'status': 'untested', 'src': COMPOSE},
            {'title': 'flink/Dockerfile', 'lang': 'text', 'status': 'untested', 'src': DOCKERFILE},
            {'title': 'job/payments_job.py (PyFlink)', 'lang': 'python', 'status': 'untested', 'src': JOB},
            {'title': 'produce.py', 'lang': 'python', 'status': 'untested', 'src': PRODUCER},
            {'title': 'Commands', 'lang': 'bash', 'status': 'untested', 'src': COMMANDS},
        ],
        'verify': '''<ul>
<li>Local: six documents, acct-1 10:00 total 22.75 from 3 events; 1 duplicate skipped, 1 late row dropped; window
acct-1 10:03 still open.</li>
<li>Local: after the crash, upsert gives 8 writes, 6 documents and the same checksum; insert with the same _id fails;
generated ids give 8 documents.</li>
<li>Docker: six documents in <code>monitoring.minute_totals</code>, matching the local totals except acct-1 10:00
(30.00, 4) because the job does not deduplicate.</li>
</ul>''',
        'extend': '''<ul>
<li>Add deduplication to the Flink job (Flink SQL's <code>ROW_NUMBER()</code> deduplication pattern) and check how it
interacts with the window: does the event-time attribute survive?</li>
<li>Recreate the topic with three partitions, keep parallelism 1, and observe the watermark in the Flink UI.</li>
<li>Remove the one-second pause in <code>produce.py</code> and see whether e07 is counted.</li>
<li>Write a CI test that starts the stack, produces the events and compares MongoDB with the local reference.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-listeners',
            'title': 'The producer could connect, then could not',
            'industry': 'Any',
            'kind': 'Troubleshooting',
            'context': 'A developer\'s producer on the host timed out against a Kafka container.',
            'architecture': 'Kafka in Docker with one listener advertised as kafka:9092.',
            'volume': 'Local.',
            'problem': 'The first connection succeeded; sends then failed with unresolved host "kafka".',
            'symptoms': '<ul><li>Bootstrap worked; metadata returned an address the host cannot resolve.</li></ul>',
            'impact': 'Lost afternoon.',
            'investigation': '<ol><li>Read the advertised listeners.</li><li>Understand bootstrap versus advertised '
                             'addresses.</li></ol>',
            'root_cause': 'Clients use the bootstrap address only to fetch metadata, then connect to the advertised '
                          'address, which was only resolvable inside Docker.',
            'mitigation': 'Add "kafka" to the hosts file (fragile).',
            'solution': 'Two listeners: HOST advertised as localhost:9092 and DOCKER as kafka:29092.',
            'steps': '<ol><li>Separate listeners.</li><li>Security protocol map.</li><li>Inter-broker listener.</li>'
                     '</ol>',
            'code': {'lang': 'yaml', 'status': 'untested', 'title': 'Listener settings',
                     'src': '''KAFKA_LISTENERS: HOST://:9092,DOCKER://:29092,CONTROLLER://:9093
KAFKA_ADVERTISED_LISTENERS: HOST://localhost:9092,DOCKER://kafka:29092
KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: HOST:PLAINTEXT,DOCKER:PLAINTEXT,CONTROLLER:PLAINTEXT
KAFKA_INTER_BROKER_LISTENER_NAME: DOCKER'''},
            'alternatives': '<ul><li>Run the producer inside the Compose network.</li></ul>',
            'tradeoffs': 'Two addresses to document.',
            'validation': 'Produce from host and container.',
            'monitoring': 'Not applicable.',
            'interview': '"Bootstrap gets metadata; clients then use the advertised listener."',
        },
        {
            'id': 'sc-no-windows',
            'title': 'The job ran but MongoDB stayed empty',
            'industry': 'Any',
            'kind': 'Troubleshooting',
            'context': 'A PyFlink job read a one-partition topic with default parallelism 4.',
            'architecture': 'The lab\'s stack without parallelism.default: 1.',
            'volume': 'Local.',
            'problem': 'Records were read but no window results were written.',
            'symptoms': '<ul><li>Source subtasks 1 to 3 showed no watermark in the Flink UI.</li></ul>',
            'impact': 'Confusion about whether the sink worked.',
            'investigation': '<ol><li>Watermarks tab per subtask.</li><li>Partition count versus parallelism.</li></ol>',
            'root_cause': 'Idle source subtasks held the minimum watermark at its lowest value.',
            'mitigation': 'Send data to more partitions.',
            'solution': 'Parallelism equal to the partition count, or a source idle timeout.',
            'steps': '<ol><li>Set parallelism.</li><li>Or set the idle timeout.</li></ol>',
            'code': {'lang': 'python', 'status': 'untested', 'title': 'Either setting',
                     'src': '''t_env.get_config().set("parallelism.default", "1")
# or
t_env.get_config().set("table.exec.source.idle-timeout", "10 s")'''},
            'alternatives': '<ul><li>More partitions.</li></ul>',
            'tradeoffs': 'Idle timeout can make a quiet partition\'s later data late.',
            'validation': 'Windows appear in MongoDB.',
            'monitoring': 'Watermark per subtask.',
            'interview': '"No output from a windowed job: check watermarks per source subtask first."',
        },
        {
            'id': 'sc-missing-jar',
            'title': '"Could not find any factory for identifier mongodb"',
            'industry': 'Any',
            'kind': 'Troubleshooting',
            'context': 'A job was submitted to a stock Flink image.',
            'architecture': 'Flink 1.18 image without connector jars.',
            'volume': 'Local.',
            'problem': 'Submission failed at CREATE TABLE.',
            'symptoms': '<ul><li>ValidationException naming the connector identifier.</li></ul>',
            'impact': 'Job never starts.',
            'investigation': '<ol><li>List /opt/flink/lib.</li><li>Check the connector build matches the Flink '
                             'version.</li></ol>',
            'root_cause': 'SQL connectors are separate jars, released separately from Flink.',
            'mitigation': 'Pass jars with pipeline.jars.',
            'solution': 'Build the image with the connector jars for the exact Flink minor version.',
            'steps': '<ol><li>Pick versions.</li><li>Add jars in the Dockerfile.</li><li>Rebuild.</li></ol>',
            'code': {'lang': 'bash', 'status': 'untested', 'title': 'Check the jars',
                     'src': 'docker compose exec jobmanager ls /opt/flink/lib | grep connector'},
            'alternatives': '<ul><li>t_env.get_config().set("pipeline.jars", "file:///path/to.jar").</li></ul>',
            'tradeoffs': 'Image rebuilds on upgrades.',
            'validation': 'CREATE TABLE succeeds.',
            'monitoring': 'Not applicable.',
            'interview': '"Connector jars are versioned per Flink release; pin both."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['kafka'], 'format': 'Conceptual',
         'q': 'Why does the Kafka container need two listeners?',
         'hint': 'Who connects from where.', 'solution': 'The host reaches the broker as localhost:9092; containers '
                                                         'reach it as kafka:29092. Each client must be given an '
                                                         'address it can resolve.',
         'why': 'Advertised listeners.', 'alternatives': 'Run all clients in Docker.',
         'mistakes': 'One listener advertised as kafka.', 'interview': 'Bootstrap then advertised.',
         'related': ['#scenarios']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['flink'], 'format': 'Multiple choice',
         'q': 'Which Flink process serves the web UI on port 8081?',
         'options': ['TaskManager', 'JobManager', 'Kafka', 'MongoDB'], 'answer': 1,
         'hint': 'Coordinator.', 'solution': 'The JobManager.', 'why': 'It coordinates jobs.',
         'alternatives': 'None.', 'mistakes': 'TaskManager.', 'interview': 'JobManager coordinates.',
         'related': ['#diagrams']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['sink'], 'format': 'Conceptual',
         'q': 'Why is the document _id built from account and window start?',
         'hint': 'Replay.', 'solution': 'So the same window always maps to the same document: rewriting it after a '
                                        'replay overwrites instead of adding a duplicate.',
         'why': 'Deterministic keys make writes idempotent.', 'alternatives': 'Generated ids (duplicates).',
         'mistakes': 'Letting MongoDB generate ids.', 'interview': 'Deterministic _id.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['late'], 'format': 'Conceptual',
         'q': 'Why is e07 dropped but e05 counted, though both are behind the watermark?',
         'hint': 'Window state.', 'solution': 'e05\'s window had not closed when it arrived; e07\'s window had '
                                              'already closed and been written.',
         'why': 'Lateness is decided per window.', 'alternatives': 'Allowed lateness.',
         'mistakes': 'Assuming everything behind the watermark is dropped.', 'interview': 'Closed windows drop.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using pipeline.py, process the first seven events and print the watermark (in seconds) and the ids '
              'of the windows that closed.',
         'hint': 'e06 closes the 10:00 windows.',
         'solution': "from pipeline import WindowJob, EVENTS, to_json\n"
                     "job = WindowJob()\n"
                     "out = []\n"
                     "for e in EVENTS[:7]:\n"
                     "    out += job.process(to_json(e), lambda d: None)\n"
                     "print(job.watermark, [d['_id'] for d in out])",
         'output': "36060 ['acct-1|2026-01-01 10:00', 'acct-2|2026-01-01 10:00']",
         'why': '10:01:30 minus 30 s is 10:01:00 = 36060 s.', 'alternatives': 'None.',
         'mistakes': 'Expecting acct-3 10:01 to close.', 'interview': 'Window end at or before watermark.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Crash after record 7 with checkpoints every 4 records, upserting. How many writes and documents?',
         'hint': 'Replay from record 4.',
         'solution': "from pipeline import EVENTS, Collection, run, to_json\n"
                     "c = Collection()\n"
                     "run([to_json(e) for e in EVENTS], lambda d: c.replace_one({'_id': d['_id']}, d, upsert=True),\n"
                     "    checkpoint_every=4, crash_after=7)\n"
                     "print(c.writes, len(c.find()))",
         'output': '8 6',
         'why': 'The two 10:00 windows close at record 7 and are written again after the restart.',
         'alternatives': 'Checkpoint more often.', 'mistakes': 'Expecting 8 documents.',
         'interview': 'Writes repeat, documents do not.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['parallelism'], 'format': 'Debugging',
         'q': 'The job reads records but writes nothing; the topic has one partition and parallelism is 4. Why?',
         'hint': 'Minimum watermark.', 'solution': 'Three source subtasks have no partition and never advance their '
                                                   'watermark, so the minimum never passes any window end.',
         'why': 'Watermark is a minimum across inputs.', 'alternatives': 'Idle timeout.',
         'mistakes': 'Blaming the sink.', 'interview': 'Idle subtasks hold the watermark.',
         'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['timing'], 'format': 'Scenario',
         'q': 'All events are produced in one burst. Could e07 be counted on the real stack?',
         'hint': 'Periodic watermarks.', 'solution': 'Yes. Flink emits watermarks periodically (200 ms by default), '
                                                     'so in a burst the watermark may not have passed 10:01:00 when '
                                                     'e07 is processed.',
         'why': 'Late-data outcomes depend on arrival timing.', 'alternatives': 'Pause between records in tests.',
         'mistakes': 'Expecting exact reproducibility from bursts.', 'interview': 'Control timing in tests.',
         'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['guarantees'], 'format': 'Conceptual',
         'q': 'The MongoDB sink is at-least-once. Why does the collection still end up correct after a failure?',
         'hint': 'Upsert.', 'solution': 'Replayed windows are recomputed from the same input and written with the '
                                        'same _id, so the upsert replaces the document with identical values.',
         'why': 'Idempotent writes.', 'alternatives': 'Transactional sinks.',
         'mistakes': 'Insert-only sinks.', 'interview': 'At-least-once plus idempotent equals correct state.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['versions'], 'format': 'Technology selection',
         'q': 'How do you choose connector jar versions for a Flink image?',
         'hint': 'Suffix.', 'solution': 'Externalised connectors are released with a suffix naming the Flink version '
                                        'they target (for example 3.2.0-1.18); pick a release built for your Flink '
                                        'minor version and pin it.',
         'why': 'Connectors are released separately.', 'alternatives': 'Managed Flink with bundled connectors.',
         'mistakes': 'Latest connector for an older Flink.', 'interview': 'Pin both versions.',
         'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['dedup'], 'format': 'Architecture design',
         'q': 'Where would you deduplicate in this pipeline, and how long must ids be kept?',
         'hint': 'Before the window.', 'solution': 'Before windowing, keyed by event_id, keeping ids at least as long '
                                                   'as a duplicate can still be counted: the watermark delay plus '
                                                   'the window size, plus margin for upstream resend delays.',
         'why': 'Duplicates after a window closes are dropped as late anyway.',
         'alternatives': 'Producer idempotence (covers producer retries only).',
         'mistakes': 'Unbounded dedup state.', 'interview': 'Dedup state needs a TTL.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['testing'], 'format': 'Open-ended',
         'q': 'How would you test the Docker pipeline in CI?',
         'hint': 'Reference.', 'solution': 'Start the stack (Compose or Testcontainers), wait for health, create the '
                                           'topic, submit the job, produce deterministic events with pauses, poll '
                                           'MongoDB until the expected count or a timeout, and compare with the '
                                           'local reference.',
         'why': 'The reference says what to expect.', 'alternatives': 'Flink MiniCluster tests.',
         'mistakes': 'Fixed sleeps instead of polling.', 'interview': 'Reference plus polling.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['production'], 'format': 'Architecture design',
         'q': 'List what must change to run this pipeline in production.',
         'hint': 'Durability, security, operations.', 'solution': 'Replicated Kafka with min.insync.replicas; '
                                                                  'Flink on Kubernetes or a managed service with '
                                                                  'checkpoints on object storage and savepoints for '
                                                                  'upgrades; replicated, authenticated MongoDB; '
                                                                  'secrets management; deduplication; monitoring of '
                                                                  'lag, checkpoints and watermarks.',
         'why': 'The local stack trades all of these for simplicity.', 'alternatives': 'Managed services.',
         'mistakes': 'Promoting the Compose file.', 'interview': 'Same job, different platform.',
         'related': ['real-time-cdc/transaction-monitoring-case-study']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['open-windows'], 'format': 'Scenario',
         'q': 'The last minute of the day never appears in MongoDB until the next morning. Why, and what do you do?',
         'hint': 'acct-1 10:03.', 'solution': 'No event after it moves the watermark past its end. Options: an idle '
                                              'timeout does not help (it excludes idle inputs but does not advance '
                                              'time); send heartbeat events, or use a processing-time fallback for '
                                              'quiet periods, and document the delay.',
         'why': 'Event time only moves with events.', 'alternatives': 'Accept the delay.',
         'mistakes': 'Expecting an idle timeout to close windows.', 'interview': 'Heartbeats move event time.',
         'related': ['real-time-cdc/event-time-windows-watermarks']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['local-model'], 'format': 'Open-ended',
         'q': 'What are the risks of trusting a pure-Python reference for a Flink job?',
         'hint': 'Simplifications.', 'solution': 'It can encode the same misunderstanding as the job, and it '
                                                 'simplifies timing (watermarks per record, one partition). Keep it '
                                                 'small, state its simplifications, and test the real stack against '
                                                 'it with controlled input.',
         'why': 'A reference is only as good as its assumptions.', 'alternatives': 'Flink batch mode over the same '
                                                                                   'input.',
         'mistakes': 'Treating the model as the specification.', 'interview': 'State the simplifications.',
         'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'One Kafka listener for host and containers', 'why': 'Clients get unreachable addresses.',
         'detect': 'Bootstrap works, sends fail.', 'instead': 'Separate listeners.', 'caveat': 'None.'},
        {'title': 'Parallelism above partition count', 'why': 'Idle subtasks hold the watermark.',
         'detect': 'No window output.', 'instead': 'Match parallelism, or an idle timeout.',
         'caveat': 'Idle timeout can make data late.'},
        {'title': 'Connector jar for the wrong Flink version', 'why': 'Factory not found or class errors.',
         'detect': 'Failure at CREATE TABLE.', 'instead': 'Pin matching versions.', 'caveat': 'None.'},
        {'title': 'Insert-only sink with generated ids', 'why': 'Replays add duplicates.',
         'detect': 'More documents than windows.', 'instead': 'Upsert by a deterministic _id.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Local stack choices.',
        'rows': [
            ('Learn and debug logic', 'Pure-Python reference', 'Fast, tested, simplified timing.'),
            ('Check real connectors', 'Docker Compose stack', 'Real behaviour, slower.'),
            ('CI integration tests', 'Testcontainers or Compose plus reference', 'Poll, do not sleep.'),
            ('Sink writes', 'Upsert by deterministic key', 'Safe replays.'),
            ('Topic partitions', 'Equal to source parallelism', 'Watermarks advance.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Containers reach the lab\'s Kafka at:', 'options': ['kafka:29092', 'localhost:9092',
                                                                       'mongo:27017', 'jobmanager:8081'],
             'answer': 0, 'explain': 'The DOCKER listener.', 'topic': 'Kafka'},
            {'q': 'The MongoDB table writes in upsert mode because:', 'options': ['It declares a primary key',
                                                                                  'Of the URI', 'Of checkpoints',
                                                                                  'Of the JSON format'],
             'answer': 0, 'explain': 'Primary key on the sink table.', 'topic': 'Sink'},
            {'q': 'A window closes when:', 'options': ['The watermark reaches its end', 'A record arrives',
                                                       'A checkpoint completes', 'The producer flushes'],
             'answer': 0, 'explain': 'Event time.', 'topic': 'Windows'},
            {'q': 'After a crash with an upsert sink, documents are:', 'options': ['Rewritten with the same values',
                                                                                   'Duplicated', 'Lost',
                                                                                   'Deleted'],
             'answer': 0, 'explain': 'Idempotent.', 'topic': 'Replay'},
            {'q': 'Flink emits watermarks by default:', 'options': ['Every 200 ms', 'After every record',
                                                                    'At checkpoints', 'Never'],
             'answer': 0, 'explain': 'pipeline.auto-watermark-interval.', 'topic': 'Watermarks'},
            {'q': 'Without deduplication, acct-1 10:00 totals:', 'options': ['30.00', '22.75', '27.75', '35.00'],
             'answer': 0, 'explain': 'e03 counted twice.', 'topic': 'Dedup'},
        ],
        'assignment': '<p>Build the Docker stack, run the lab, and submit the mongosh output with a comparison '
                      'against the local reference, explaining every difference. Then add deduplication to the Flink '
                      'job or explain why your attempt did not work.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: stack running 3, comparison 4, deduplication 3. Pass: 4 '
                   'of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Two Kafka listeners: host and Docker network.', 'Connector jars match the Flink minor version.',
                  'Parallelism equal to partitions, or watermarks stall.', 'Watermarks are periodic in Flink.',
                  'Primary key on the sink table means upsert.', 'Deterministic _id makes replays safe.'],
        'terms': [('KRaft', 'Kafka without ZooKeeper.'), ('Advertised listener', 'Address returned to clients.'),
                  ('JobManager', 'Flink coordinator.'), ('TaskManager', 'Flink worker.'),
                  ('Upsert', 'Insert or replace by key.'), ('Window TVF', 'Flink SQL table-valued window '
                                                                          'function.')],
        'configs': [('parallelism.default', '1 in the lab', 'Match partitions'),
                    ('execution.checkpointing.interval', '10 s in the lab', 'Checkpoint frequency'),
                    ('table.exec.source.idle-timeout', 'off (default)', 'Exclude idle inputs from watermark'),
                    ('pipeline.auto-watermark-interval', '200 ms (default)', 'Watermark emission'),
                    ('scan.startup.mode', 'earliest-offset in the lab', 'Where Kafka reading starts')],
        'practices': ['Pin all versions.', 'Keep a tested reference.', 'Feed tests with controlled timing.',
                      'Upsert by deterministic keys.'],
        'talking': ['A local stack is for learning and tests.', 'At-least-once plus idempotent writes gives correct '
                    'state.', 'No output usually means no watermark.'],
    },
    'references': [
        {'title': 'Apache Kafka Docker image (apache/kafka) documentation',
         'url': 'https://hub.docker.com/r/apache/kafka', 'version': '3.8.0',
         'note': 'KRaft single-node configuration and listener environment variables.'},
        {'title': 'Apache Flink documentation: Docker setup',
         'url': 'https://nightlies.apache.org/flink/flink-docs-release-1.18/docs/deployment/resource-providers/'
                'standalone/docker/', 'version': '1.18',
         'note': 'Session cluster with Compose and enabling Python in the image.'},
        {'title': 'Apache Flink documentation: MongoDB SQL connector',
         'url': 'https://nightlies.apache.org/flink/flink-docs-release-1.18/docs/connectors/table/mongodb/',
         'version': '1.18', 'note': 'Options, upsert mode and delivery guarantees.'},
        {'title': 'Apache Flink documentation: Window table-valued functions',
         'url': 'https://nightlies.apache.org/flink/flink-docs-release-1.18/docs/dev/table/sql/queries/'
                'window-tvf/', 'version': '1.18', 'note': 'TUMBLE and window aggregation.'},
        {'title': 'PyMongo documentation: Collection.replace_one',
         'url': 'https://pymongo.readthedocs.io/en/stable/api/pymongo/collection.html', 'version': 'stable',
         'note': 'Upsert with replace_one.'},
    ],
}
