"""Group 3: Kafka Connect, Schema Registry and data contracts, CDC with Debezium, sinks, and practice."""
from ui import *

CONNECT = svg(860, 300, 'Kafka Connect architecture',
              'A Connect cluster of three workers in distributed mode. A PostgreSQL source connector runs two tasks that '
              'write change events to Kafka; an S3 sink connector runs three tasks that read from Kafka and write files. '
              'Workers store connector configs, source offsets and status in three compacted Kafka topics.',
              box(20, 110, 140, 70, 'PostgreSQL', 'WAL / pgoutput') +
              '<rect x="190" y="20" width="420" height="200" rx="16" fill="#fffdf9" stroke="#e3d3bd" stroke-width="1.5"/>' +
              text(400, 42, 'Connect cluster (distributed mode, group.id=connect-prod)', 13, INK, weight='700') +
              ''.join(box(205 + 137 * i, 56, 127, 150, '', '', '#f6ede1') + text(268 + 137 * i, 78, f'Worker {i + 1}', 13, INK, weight='700') for i in range(3)) +
              box(215, 96, 107, 40, 'src task 0', fill='#fbe6d4', stroke='#a9471f', size=12) +
              box(352, 96, 107, 40, 'src task 1', fill='#fbe6d4', stroke='#a9471f', size=12) +
              box(215, 148, 107, 40, 's3 task 0', size=12) + box(352, 148, 107, 40, 's3 task 1', size=12) +
              box(489, 148, 107, 40, 's3 task 2', size=12) +
              box(690, 110, 150, 70, 'Kafka', 'corebank.public.*') +
              box(690, 220, 150, 60, 'Amazon S3', 'Parquet files') +
              box(190, 240, 420, 46, 'connect-configs · connect-offsets · connect-status', 'compacted internal topics', '#f6ede1', size=12.5) +
              arrow(160, 145, 213, 116) + arrow(612, 116, 688, 130, 'produce') + arrow(688, 165, 612, 175) + text(650, 192, 'consume', 12) +
              arrow(765, 182, 765, 218))

PARTS = [
 ['Worker', 'A JVM process that runs connectors and tasks and serves the REST API (port 8083 by default).'],
 ['Connector', 'A configured instance of a plugin; it plans work and splits it into tasks.'],
 ['Task', 'The unit that moves data. Parallelism is <code>tasks.max</code> (a source may create fewer, for example one per table; a sink is limited by topic partitions).'],
 ['Converter', 'Turns Connect\'s internal records into bytes and back (JSON, Avro, Protobuf, JSON Schema, String, ByteArray).'],
 ['Single Message Transform (SMT)', 'A lightweight per-record change applied in the worker: rename, mask, route, filter, flatten. Not for joins or aggregations.'],
 ['Standalone mode', 'One worker; source offsets in a local file (<code>offset.storage.file.filename</code>). For development or a single-node edge agent.'],
 ['Distributed mode', 'Workers sharing a <code>group.id</code>; configs, offsets and status in Kafka topics (<code>config.storage.topic</code> with a single partition, <code>offset.storage.topic</code> and <code>status.storage.topic</code>, all compacted). Tasks rebalance when workers join or fail. Use this in production.'],
]

REST = '''# create or update a connector (idempotent PUT)
curl -s -X PUT http://connect:8083/connectors/pg-core-banking/config \\
     -H 'Content-Type: application/json' -d @pg-core-banking.json

curl -s http://connect:8083/connectors/pg-core-banking/status        # connector and task states
curl -s -X POST "http://connect:8083/connectors/pg-core-banking/restart?includeTasks=true&onlyFailed=true"

# offset management (Kafka 3.6+): the connector must be STOPPED first
curl -s -X PUT    http://connect:8083/connectors/s3-payments/stop
curl -s           http://connect:8083/connectors/s3-payments/offsets   # read
curl -s -X DELETE http://connect:8083/connectors/s3-payments/offsets   # reset: sink re-reads per auto.offset.reset
curl -s -X PATCH  http://connect:8083/connectors/s3-payments/offsets \\
     -H 'Content-Type: application/json' \\
     -d '{"offsets":[{"partition":{"kafka_topic":"payments.card.v1","kafka_partition":3},"offset":{"kafka_offset":120000}}]}'
curl -s -X PUT    http://connect:8083/connectors/s3-payments/resume'''

ERRORS = [
 ['<code>errors.tolerance</code>', '<code>none</code>', '<code>none</code>: the first bad record fails the task. <code>all</code>: skip records that fail in conversion or transforms (and, for sinks, route them to the DLQ).'],
 ['<code>errors.retry.timeout</code>', '<code>0</code>', 'How long to retry a failed operation; <code>-1</code> retries forever.'],
 ['<code>errors.retry.delay.max.ms</code>', '<code>60000</code>', 'Maximum back-off between retries.'],
 ['<code>errors.log.enable</code>', '<code>false</code>', 'Log every tolerated error.'],
 ['<code>errors.log.include.messages</code>', '<code>false</code>', 'Include key, value and headers in the log. Keep off where records hold PII.'],
 ['<code>errors.deadletterqueue.topic.name</code>', 'empty', 'Sink connectors only: topic that receives failed records.'],
 ['<code>errors.deadletterqueue.topic.replication.factor</code>', '<code>3</code>', 'RF for the DLQ topic if Connect creates it.'],
 ['<code>errors.deadletterqueue.context.headers.enable</code>', '<code>false</code>', 'Add <code>__connect.errors.*</code> headers (topic, partition, offset, exception) so the DLQ can be triaged and replayed.'],
]

SMT = '''"transforms": "mask,route,dropTest",
"transforms.mask.type": "org.apache.kafka.connect.transforms.MaskField$Value",
"transforms.mask.fields": "card_number",
"transforms.mask.replacement": "****",
"transforms.route.type": "org.apache.kafka.connect.transforms.RegexRouter",
"transforms.route.regex": "corebank\\\\.public\\\\.(.*)",
"transforms.route.replacement": "cdc.$1.v1",
"transforms.dropTest.type": "org.apache.kafka.connect.transforms.Filter",
"transforms.dropTest.predicate": "isTest",
"predicates": "isTest",
"predicates.isTest.type": "org.apache.kafka.connect.transforms.predicates.HasHeaderKey",
"predicates.isTest.name": "test-record"'''

LICENCES = [
 ['Kafka Connect framework and built-in SMTs', 'Apache 2.0', 'Part of Apache Kafka.'],
 ['Debezium source connectors and Debezium JDBC sink', 'Apache 2.0', 'Debezium 3.7 connectors need Java 17+ and Kafka Connect 3.1 or later.'],
 ['MongoDB Kafka connector', 'Apache 2.0', 'Source and sink in one plugin (current docs: v3.1).'],
 ['Confluent S3 sink, Confluent JDBC connector', 'Confluent Community License', 'Free to use, including in production, but not to offer as a competing managed service. Read the licence before adoption.'],
 ['Confluent Schema Registry and Avro/Protobuf/JSON Schema converters', 'Confluent Community License (core features)', 'Apicurio Registry (Apache 2.0) and AWS Glue Schema Registry are alternatives.'],
 ['Managed options', 'Commercial', 'Amazon MSK Connect and Confluent Cloud connectors run Connect for you and are billed per use.'],
]

COMPAT = [
 ['BACKWARD (default)', 'New schema can read data written with the previous schema', 'Delete a field; add a field with a default', 'Consumers first'],
 ['FORWARD', 'Previous schema can read data written with the new schema', 'Add a field; delete a field with a default', 'Producers first'],
 ['FULL', 'Both directions', 'Add or delete fields that have defaults', 'Either order'],
 ['*_TRANSITIVE', 'The same rule against all earlier versions, not just the last', '—', 'Needed when consumers may replay old data with any version'],
 ['NONE', 'No check', 'Anything', 'Breaking changes go to a new topic instead'],
]

FORMATS = [
 ['Avro', 'Compact binary; schema required to read; strong evolution rules with defaults', 'Kafka-centric data platforms, CDC (Debezium + Avro is common)'],
 ['Protobuf', 'Compact binary; field numbers make evolution safe; good code generation', 'Microservices already using gRPC/Protobuf'],
 ['JSON Schema', 'Human-readable JSON validated against a schema; larger and slower', 'Teams that need readable payloads and validation'],
 ['Plain JSON (no registry)', 'No contract enforcement; every consumer guesses', 'Prototypes only'],
]

WIRE = '''Confluent wire format (schema-ID mode, the default)
byte 0      magic / version byte = 0
bytes 1-4   schema ID, big-endian, as returned by the registry
bytes 5..   Avro / JSON Schema payload (Protobuf adds message indexes first)
Default subject (TopicNameStrategy): "<topic>-value" and "<topic>-key"'''

ENVELOPE = '''{
  "before": {"account_id": "ACC-77310", "balance": 1250.00, "status": "ACTIVE"},
  "after":  {"account_id": "ACC-77310", "balance": 1000.10, "status": "ACTIVE"},
  "source": {
    "connector": "postgresql", "name": "corebank", "db": "corebank",
    "schema": "public", "table": "accounts",
    "txId": 88213, "lsn": 24023128, "ts_ms": 1765357443120, "snapshot": "false"
  },
  "op": "u",
  "ts_ms": 1765357443410
}'''

OPS = [
 ['<code>r</code>', 'Read during a snapshot', 'after only'],
 ['<code>c</code>', 'Insert', 'after only'],
 ['<code>u</code>', 'Update', 'before (content depends on REPLICA IDENTITY / binlog row image) and after'],
 ['<code>d</code>', 'Delete', 'before only; followed by a <strong>tombstone</strong> (same key, null value) when <code>tombstones.on.delete=true</code>, so compaction can remove the key'],
 ['<code>t</code>', 'Truncate (if enabled)', 'no row data'],
]

PG_SETUP = '''-- postgresql.conf (RDS/Aurora: parameter group, rds.logical_replication = 1)
wal_level = logical
max_wal_senders = 10
max_replication_slots = 10

-- a least-privilege user for Debezium
CREATE ROLE debezium WITH LOGIN REPLICATION PASSWORD :'dbz_password';   -- psql variable, not a literal
GRANT CONNECT ON DATABASE corebank TO debezium;
GRANT USAGE ON SCHEMA public TO debezium;
GRANT SELECT ON public.accounts, public.transactions TO debezium;          -- for the initial snapshot
CREATE PUBLICATION dbz_core_banking FOR TABLE public.accounts, public.transactions;
ALTER TABLE public.accounts REPLICA IDENTITY FULL;   -- optional: full "before" images for updates/deletes'''

PG_CONNECTOR = '''{
  "name": "pg-core-banking",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "tasks.max": "1",
    "database.hostname": "${file:/opt/connect/secrets/corebank.properties:host}",
    "database.port": "5432",
    "database.user": "${file:/opt/connect/secrets/corebank.properties:user}",
    "database.password": "${file:/opt/connect/secrets/corebank.properties:password}",
    "database.dbname": "corebank",
    "topic.prefix": "corebank",
    "plugin.name": "pgoutput",
    "slot.name": "dbz_core_banking",
    "publication.name": "dbz_core_banking",
    "publication.autocreate.mode": "disabled",
    "table.include.list": "public.accounts,public.transactions",
    "snapshot.mode": "initial",
    "heartbeat.interval.ms": "10000",
    "tombstones.on.delete": "true",
    "key.converter": "io.confluent.connect.avro.AvroConverter",
    "key.converter.schema.registry.url": "http://schema-registry:8081",
    "value.converter": "io.confluent.connect.avro.AvroConverter",
    "value.converter.schema.registry.url": "http://schema-registry:8081"
  }
}'''

MYSQL_CONNECTOR = '''{
  "name": "mysql-cards",
  "config": {
    "connector.class": "io.debezium.connector.mysql.MySqlConnector",
    "tasks.max": "1",
    "database.hostname": "${file:/opt/connect/secrets/cards.properties:host}",
    "database.port": "3306",
    "database.user": "${file:/opt/connect/secrets/cards.properties:user}",
    "database.password": "${file:/opt/connect/secrets/cards.properties:password}",
    "database.server.id": "184054",
    "topic.prefix": "cards",
    "database.include.list": "cards",
    "table.include.list": "cards.card_authorisations",
    "snapshot.mode": "initial",
    "schema.history.internal.kafka.bootstrap.servers": "kafka-1:9092,kafka-2:9092",
    "schema.history.internal.kafka.topic": "schema-history.cards"
  }
}'''

MYSQL_SETUP = '''# my.cnf (RDS/Aurora MySQL: parameter group; also raise binlog retention)
server-id         = 223344
log_bin           = mysql-bin
binlog_format     = ROW
binlog_row_image  = FULL
binlog_expire_logs_seconds = 864000      # keep binlogs longer than any connector outage
gtid_mode         = ON                   # optional but recommended
enforce_gtid_consistency = ON
# the schema history topic must have exactly ONE partition'''

S3_SINK = '''{
  "name": "s3-payments",
  "config": {
    "connector.class": "io.confluent.connect.s3.S3SinkConnector",
    "tasks.max": "6",
    "topics": "payments.card.v1",
    "s3.bucket.name": "bank-lake-raw",
    "s3.region": "eu-west-1",
    "storage.class": "io.confluent.connect.s3.storage.S3Storage",
    "format.class": "io.confluent.connect.s3.format.parquet.ParquetFormat",
    "flush.size": "50000",
    "rotate.interval.ms": "600000",
    "partitioner.class": "io.confluent.connect.storage.partitioner.TimeBasedPartitioner",
    "path.format": "'dt'=YYYY-MM-dd/'hr'=HH",
    "partition.duration.ms": "3600000",
    "locale": "en-GB",
    "timezone": "UTC",
    "timestamp.extractor": "Record",
    "errors.tolerance": "all",
    "errors.deadletterqueue.topic.name": "payments.card.v1.s3-dlq",
    "errors.deadletterqueue.context.headers.enable": "true"
  }
}'''

MONGO_SINK = '''{
  "name": "mongo-account-balances",
  "config": {
    "connector.class": "com.mongodb.kafka.connect.MongoSinkConnector",
    "tasks.max": "3",
    "topics": "payments.account-balance.v1",
    "connection.uri": "${file:/opt/connect/secrets/mongo.properties:uri}",
    "database": "serving",
    "collection": "account_balances",
    "document.id.strategy": "com.mongodb.kafka.connect.sink.processor.id.strategy.PartialValueStrategy",
    "document.id.strategy.partial.value.projection.list": "account_id",
    "document.id.strategy.partial.value.projection.type": "AllowList",
    "writemodel.strategy": "com.mongodb.kafka.connect.sink.writemodel.strategy.ReplaceOneBusinessKeyStrategy",
    "errors.tolerance": "all",
    "errors.deadletterqueue.topic.name": "payments.account-balance.v1.mongo-dlq"
  }
}'''

JDBC_SINK = '''{
  "name": "jdbc-accounts-replica",
  "config": {
    "connector.class": "io.debezium.connector.jdbc.JdbcSinkConnector",
    "tasks.max": "2",
    "topics": "corebank.public.accounts",
    "connection.url": "jdbc:postgresql://reporting-db:5432/reporting",
    "connection.username": "${file:/opt/connect/secrets/reporting.properties:user}",
    "connection.password": "${file:/opt/connect/secrets/reporting.properties:password}",
    "insert.mode": "upsert",
    "primary.key.mode": "record_key",
    "delete.enabled": "true",
    "schema.evolution": "basic"
  }
}'''

SINKS = [
 ['S3 (Confluent S3 sink)', 'Files per topic-partition, committed after <code>flush.size</code> records or the rotation interval', 'Exactly-once objects with a deterministic partitioner and record-time rotation; <code>rotate.schedule.interval.ms</code> (wall clock) gives up that guarantee', 'Confluent Community License; Parquet needs a schema-aware converter (Avro, Protobuf or JSON Schema)'],
 ['MongoDB (MongoDB connector)', 'Replace or update one document per business key', 'At-least-once delivery; idempotent with a business-key write model', 'Apache 2.0; a Debezium CDC handler (for example <code>…cdc.debezium.rdbms.postgres.PostgresHandler</code>) applies change events directly'],
 ['JDBC (Debezium JDBC sink)', 'INSERT, UPDATE or UPSERT; deletes from delete events and tombstones', 'At-least-once ("processed at least once"); upsert makes replays idempotent', 'Apache 2.0; understands Debezium envelopes natively; Oracle and Db2 drivers are not bundled'],
 ['JDBC (Confluent JDBC sink)', 'insert, upsert or update with <code>pk.mode</code>', 'At-least-once; idempotent writes through upserts', 'Confluent Community License; <code>delete.enabled</code> needs <code>pk.mode=record_key</code>'],
]

CDC_OPS = [
 ['Initial snapshot', 'With <code>snapshot.mode=initial</code> the connector reads every included table (op <code>r</code>), then streams from the log position recorded at the start. A connector that stops during the snapshot starts it again. For very large tables, consider incremental snapshots (signal-driven, chunked, resumable).'],
 ['Transaction logs', 'PostgreSQL: logical decoding (<code>pgoutput</code>) through a replication slot. MySQL: the row-based binlog. The database keeps WAL or binlog until the connector confirms it, so a stopped connector makes WAL grow: monitor slot lag and disk.'],
 ['Ordering', 'Events for one row share a key (the primary key), so they land in one partition in commit order. There is no order across tables or keys. A table without a primary key has no stable key: add one or set <code>message.key.columns</code>.'],
 ['Tombstones', 'After a delete, the tombstone lets log compaction remove the key. Consumers that cannot handle null values should drop them (for example with <code>ExtractNewRecordState</code> and <code>delete.tombstone.handling.mode</code>).'],
 ['Schema evolution', 'DDL changes produce events with a new schema; with a registry, compatibility rules apply. Adding a nullable column is safe; renames and type changes need a migration plan for every consumer.'],
 ['Delivery and duplicates', 'Connectors commit source offsets periodically, so after a crash some events are re-emitted. Sinks must be idempotent: upsert by primary key and ignore events older than the stored version (LSN, binlog position or <code>source.ts_ms</code>).'],
 ['Replay and recovery', 'Reprocess from Kafka by resetting consumer or sink offsets; re-snapshot from the database by a new connector name or a signal-triggered incremental snapshot. If the slot is dropped or the binlog has expired, the only safe recovery is a new snapshot.'],
]

FLATTEN = '''"transforms": "unwrap",
"transforms.unwrap.type": "io.debezium.transforms.ExtractNewRecordState",
"transforms.unwrap.delete.tombstone.handling.mode": "rewrite",
"transforms.unwrap.add.fields": "op,source.ts_ms,source.lsn"
# result: the flat "after" row plus __op, __source_ts_ms, __source_lsn; deletes become a row with __deleted=true'''

PRACTICE = [
 ('Beginner', 'Conceptual', 'What is the difference between a connector and a task in Kafka Connect?',
  'A connector is the configured job (which database or bucket, which topics); it splits the work into tasks, and tasks are what actually copy data, spread across workers. <code>tasks.max</code> caps the parallelism.'),
 ('Beginner', 'Multiple choice', 'Which Debezium op code marks rows read during the initial snapshot? (a) c (b) r (c) s (d) u',
  '<strong>(b) r</strong> for read. c is insert, u update, d delete; there is no s.'),
 ('Beginner', 'Conceptual', 'Why does a database delete produce two records in a Debezium topic?',
  'A delete event (op <code>d</code>) carrying the old row, then a tombstone with the same key and a null value. The tombstone lets log compaction eventually remove every record for that key.'),
 ('Beginner', 'Multiple choice', 'Default compatibility mode in Confluent Schema Registry? (a) NONE (b) FORWARD (c) BACKWARD (d) FULL_TRANSITIVE',
  '<strong>(c) BACKWARD</strong>, which means new schemas must be able to read data written with the previous one, so consumers upgrade first.'),
 ('Intermediate', 'Design', 'You add a field <code>merchant_category</code> to the transaction schema under BACKWARD compatibility. What must the new field have?',
  'A default value (for example <code>null</code> with a union type, or an empty string). Without a default, new consumers cannot read old records that lack the field, so the registry rejects the schema. The tested checker above shows exactly this case.'),
 ('Intermediate', 'Configuration', 'An S3 sink must not stop on the odd malformed record, and the team must be able to replay those records later. Which settings?',
  '<code>errors.tolerance=all</code>, <code>errors.deadletterqueue.topic.name</code>, <code>errors.deadletterqueue.context.headers.enable=true</code> (so each DLQ record carries its source topic, partition, offset and exception), and an alert on DLQ growth. Keep <code>errors.log.include.messages=false</code> if records contain PII.'),
 ('Intermediate', 'Troubleshooting', 'PostgreSQL disk usage keeps rising after the Debezium connector was paused for a weekend. Why, and what do you do?',
  'The replication slot retains WAL until the connector confirms progress, so a paused connector makes WAL grow. Resume the connector (it catches up and the slot advances), monitor slot lag, and set an alert. If the connector is gone for good, drop the slot deliberately, knowing a new snapshot will then be needed.'),
 ('Intermediate', 'Multiple response', 'Which are valid uses of an SMT? (a) mask a card number (b) join two topics (c) route records to a renamed topic (d) drop test records',
  '<strong>(a), (c) and (d).</strong> SMTs work on one record at a time; joins and aggregations need a stream processor.'),
 ('Advanced', 'Coding', 'Your CDC consumer must survive replays and occasional out-of-order duplicates. What does the apply logic need?',
  'Upsert by primary key with a version check: apply an event only if its source position (LSN, binlog position or GTID-derived order, or <code>source.ts_ms</code> as a weaker fallback) is newer than the version stored for the key; keep a version marker after deletes so a late update cannot resurrect the row. The tested applier above implements this.'),
 ('Advanced', 'Troubleshooting', 'After a Debezium restart, the MySQL connector fails with a binlog-position error. What happened and how do you recover?',
  'The binlog file holding the connector\'s last position was purged (retention shorter than the outage). Streaming cannot resume. Recover with a new snapshot (new connector name or snapshot mode that re-snapshots), make the sink idempotent so re-read rows are harmless, and raise <code>binlog_expire_logs_seconds</code> above your worst-case outage.'),
 ('Advanced', 'Design', 'Should a sink connector writing to PostgreSQL use insert or upsert mode, and why?',
  'Upsert keyed by the business primary key. Connect sinks are at-least-once, so records can be re-delivered after a rebalance or crash; plain inserts would either duplicate rows or fail on the key. Upserts make replays idempotent.'),
 ('Advanced', 'Configuration', 'You must move an S3 sink to start from yesterday\'s offsets without changing its name. How?',
  'Stop the connector (<code>PUT …/stop</code>), then <code>PATCH …/offsets</code> with the per-partition offsets (find them with <code>kafka-get-offsets.sh --time</code>), then resume. Offset changes are only allowed while the connector is stopped. Expect duplicate files for the overlapping period unless the partitioner and rotation are deterministic.'),
 ('Architect', 'Architecture', 'Debezium plus Kafka, or AWS DMS straight to S3, for CDC from Aurora PostgreSQL into a lakehouse?',
  'Debezium plus Kafka when several consumers need the change stream in near real time (services, search, cache, lakehouse), when you want a replayable log and schema governance, and when the team can run Connect or MSK Connect. DMS to S3 when the lakehouse is the only consumer, latency of minutes is fine, and fewer moving parts matter more. Both need idempotent MERGE logic downstream.'),
 ('Architect', 'Governance', 'Define a data contract for <code>payments.card-authorised.v1</code>.',
  'Owner team and on-call; schema in the registry with FULL_TRANSITIVE (or BACKWARD_TRANSITIVE) compatibility; key (account_id) and ordering guarantee; semantics of each field including units and currency; PII classification and masking rules; retention and replay policy; SLA for latency and availability; versioning policy (breaking change means v2 topic with a migration window); quality checks producers must pass in CI.'),
 ('Architect', 'Licensing', 'Your company wants to resell a hosted data-integration service built on Confluent\'s S3 sink and Schema Registry. What do you check first?',
  'The Confluent Community License: it permits free use, including production, but restricts offering the software as a competing SaaS. A resale service needs legal review, a commercial agreement, or Apache-licensed alternatives (for example Apicurio Registry and an Apache-licensed S3 sink).'),
]


def connect_section():
    blocks = [
     p('Kafka Connect is Kafka\'s framework for moving data in and out without writing producers or consumers: you deploy connector plugins and give them JSON configuration. Source connectors read external systems into topics; sink connectors write topics to external systems.'),
     figure(CONNECT, 'Tasks are spread over workers; if a worker fails, its tasks move to the others. Progress is stored in Kafka, so the cluster itself is stateless.'),
     table(['Part', 'What it does'], PARTS),
     h3('Managing connectors through the REST API'),
     code(REST, 'illustrative', 'bash'),
     h3('Error tolerance and dead-letter queues (verified Kafka 4.4 defaults)'),
     table(['Setting', 'Default', 'Meaning'], ERRORS),
     h3('Single Message Transforms'),
     code(SMT, 'illustrative', 'json', 'fragment of a connector config'),
     h3('Exactly-once and offsets'),
     p('Sink connectors are at-least-once by default: offsets are committed after records are written, so a crash re-delivers some records, and sink writes should be idempotent. Source connectors can be exactly-once in distributed mode: set the worker property <code>exactly.once.source.support</code> to <code>enabled</code> (on an existing cluster, first <code>preparing</code> on every worker), and the connector must support it. Connect then writes records and source offsets in one Kafka transaction.'),
     h3('Monitoring Connect'),
     ul(['Connector and task states from <code>/connectors/{name}/status</code>: alert on FAILED tasks; the trace field holds the exception.',
         'Source lag: how far the connector is behind the database (Debezium exposes milliseconds behind source and replication slot lag).',
         'Sink lag: the consumer group <code>connect-{name}</code> lag per partition.',
         'DLQ growth, error and retry counts, and rebalance frequency of the Connect cluster.']),
     h3('Licensing and deployment'),
     table(['Component', 'Licence', 'Notes'], LICENCES),
     refs([('Kafka Connect user guide (4.4)', 'https://kafka.apache.org/44/kafka-connect/user-guide/'),
           ('Kafka Connect administration (stop and offsets)', 'https://kafka.apache.org/44/kafka-connect/administration/'),
           ('Kafka Connect configs (4.4)', 'https://kafka.apache.org/44/configuration/kafka-connect-configs/'),
           ('Connect REST API (OpenAPI)', 'https://kafka.apache.org/44/generated/connect_rest.yaml'),
           ('Configuration providers', 'https://kafka.apache.org/44/configuration/configuration-providers/')]),
    ]
    return ('kafka-connect', 'Kafka Connect: Sources, Sinks and Transforms', blocks)


def schema_section():
    src, out_text = run_tested('schema_compat', 'compat.py')
    blocks = [
     p('A topic carries bytes. A <strong>schema registry</strong> turns those bytes into a contract: producers register the schema, every record carries the schema ID, and the registry refuses new versions that would break consumers under the subject\'s compatibility mode.'),
     table(['Format', 'Characteristics', 'Good fit'], FORMATS),
     code(WIRE, 'illustrative', 'text'),
     h3('Compatibility modes'),
     table(['Mode', 'Rule', 'Allowed changes', 'Upgrade order'], COMPAT),
     h3('Tested: which changes are compatible?'),
     p('A simplified checker for flat Avro-style records shows why defaults matter.'),
     code(src, 'tested', 'python', 'tools/streaming_code/schema_compat/compat.py'),
     out(out_text),
     note('The checker handles flat records only. In CI, call the registry\'s own compatibility endpoint against the real subject. Unit tests: <code>test_compat.py</code> (4 tests).'),
     h3('Registries compared'),
     table(['Registry', 'Licence', 'Formats', 'Compatibility modes'], [
      ['Confluent Schema Registry', 'Confluent Community License (core features)', 'Avro, Protobuf, JSON Schema', 'BACKWARD (default), FORWARD, FULL, each with _TRANSITIVE, and NONE'],
      ['Apicurio Registry', 'Apache 2.0', 'Avro, Protobuf, JSON Schema and more', 'BACKWARD, FORWARD, FULL, each with a transitive variant'],
      ['AWS Glue Schema Registry', 'AWS managed service (check current pricing)', 'Avro, JSON Schema, Protobuf', 'NONE, DISABLED, BACKWARD, BACKWARD_ALL, FORWARD, FORWARD_ALL, FULL, FULL_ALL'],
     ]),
     refs([('Confluent: schema evolution and compatibility', 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html'),
           ('Confluent: serializers and wire format', 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/serdes-develop/index.html'),
           ('Apicurio Registry', 'https://www.apicur.io/registry/'),
           ('AWS Glue Schema Registry', 'https://docs.aws.amazon.com/glue/latest/dg/schema-registry.html')]),
    ]
    return ('kafka-schemas', 'Schema Registry and Data Contracts', blocks)


def cdc_section():
    src, out_text = run_tested('cdc_apply', 'cdc_apply.py')
    blocks = [
     p('Change data capture (CDC) reads a database\'s transaction log and publishes every insert, update and delete as an event, without polling queries or touching the application. <strong>Debezium</strong> (Apache 2.0; latest stable 3.7.1.Final) provides CDC source connectors for Kafka Connect.'),
     h3('The change event'),
     code(ENVELOPE, 'illustrative', 'json', 'value of corebank.public.accounts, op = u'),
     table(['op', 'Meaning', 'Payload'], OPS),
     h3('PostgreSQL → Debezium → Kafka'),
     code(PG_SETUP, 'illustrative', 'sql', 'database preparation'),
     code(PG_CONNECTOR, 'static', 'json', 'pg-core-banking.json'),
     note('Topics are named <code>topic.prefix.schema.table</code>, for example <code>corebank.public.accounts</code>. Secrets come from a <code>FileConfigProvider</code> enabled on the worker (<code>config.providers=file</code>). The Avro converter needs a schema registry; JSON converters work without one.'),
     h3('MySQL → Debezium → Kafka'),
     code(MYSQL_SETUP, 'illustrative', 'ini', 'server settings'),
     code(MYSQL_CONNECTOR, 'static', 'json', 'mysql-cards.json'),
     h3('CDC behaviour you must design for'),
     table(['Topic', 'What to know'], CDC_OPS),
     h3('Flattening events for sinks'),
     code(FLATTEN, 'illustrative', 'json', 'ExtractNewRecordState SMT'),
     h3('Tested: applying change events safely'),
     p('This applier processes a snapshot, a change stream with a delete and tombstone, and then a replay with late out-of-order duplicates. The version check makes the result identical whatever is replayed.'),
     code(src, 'tested', 'python', 'tools/streaming_code/cdc_apply/cdc_apply.py'),
     out(out_text),
     note('LSNs are comparable within one PostgreSQL cluster\'s timeline. After a failover to a new primary or a re-snapshot, compare with care, or use a sink-side sequence. Unit tests: <code>test_cdc_apply.py</code> (4 tests).'),
     h3('Sinks: Kafka → S3, MongoDB and JDBC'),
     code(S3_SINK, 'static', 'json', 'Kafka → S3 (Parquet, hourly folders)'),
     code(MONGO_SINK, 'static', 'json', 'Kafka → MongoDB (one document per account)'),
     code(JDBC_SINK, 'static', 'json', 'Kafka → PostgreSQL (Debezium JDBC sink)'),
     table(['Sink', 'How it writes', 'Delivery guarantee', 'Licence and notes'], SINKS),
     callout('Not cloud-tested', 'These connector configurations are checked for valid JSON and against the vendors\' documented property names, but were not deployed: they need a database, a Connect cluster and cloud storage.', 'warn'),
     refs([('Debezium releases', 'https://debezium.io/releases/'),
           ('Debezium PostgreSQL connector', 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html'),
           ('Debezium MySQL connector', 'https://debezium.io/documentation/reference/stable/connectors/mysql.html'),
           ('Debezium New Record State Extraction', 'https://debezium.io/documentation/reference/stable/transformations/event-flattening.html'),
           ('Debezium JDBC sink connector', 'https://debezium.io/documentation/reference/stable/connectors/jdbc.html'),
           ('Confluent S3 sink connector', 'https://docs.confluent.io/kafka-connectors/s3-sink/current/overview.html'),
           ('Confluent JDBC sink connector', 'https://docs.confluent.io/kafka-connectors/jdbc/current/sink-connector/overview.html'),
           ('MongoDB Kafka connector: sink', 'https://www.mongodb.com/docs/kafka-connector/current/sink-connector/'),
           ('MongoDB Kafka connector: CDC handlers', 'https://www.mongodb.com/docs/kafka-connector/current/sink-connector/fundamentals/change-data-capture/')]),
    ]
    return ('kafka-cdc', 'Change Data Capture with Debezium', blocks)


def practice_section():
    blocks = [
     p('Fifteen questions on Kafka Connect, schemas and CDC: four beginner, four intermediate, four advanced and three architect.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
    ]
    return ('kafka-connect-practice', 'Practice: Kafka Connect and CDC', blocks)
