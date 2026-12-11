"""Group 2b: producer and consumer internals, with verified Kafka 4.4 defaults (see SOURCES.md)."""
from ui import *

PIPELINE = svg(860, 210, 'Inside the Kafka producer',
               'The application calls send. The record passes through the key and value serialisers and the '
               'partitioner into the record accumulator, which holds one batch queue per partition. A background '
               'sender thread drains ready batches into produce requests per broker and completes callbacks when '
               'acknowledgements arrive.',
               box(10, 70, 110, 60, 'send()', 'app thread') +
               box(140, 70, 120, 60, 'Serialisers', 'key, value') +
               box(280, 70, 120, 60, 'Partitioner', 'key hash / sticky') +
               box(420, 30, 180, 140, '', '', '#f6ede1') + text(510, 52, 'Record accumulator', 13.5, INK, weight='700') +
               ''.join(box(432, 64 + 34 * i, 156, 28, f'p{i}: [batch][batch…]', size=11.5, fill='#fffdf9') for i in range(3)) +
               box(620, 70, 110, 60, 'Sender thread', 'per-broker requests', '#fbe6d4', '#a9471f') +
               box(750, 70, 100, 60, 'Leader', 'broker') +
               arrow(120, 100, 138, 100) + arrow(260, 100, 278, 100) + arrow(400, 100, 418, 100) +
               arrow(600, 100, 618, 100) + arrow(730, 92, 748, 92) +
               arrow(748, 112, 732, 112) + text(800, 155, 'ack / error → callback', 12) +
               text(510, 195, 'A batch is sent when it reaches batch.size or has waited linger.ms; buffer.memory caps the total', 12))

PRODUCER_CONFIG = [
 ['<code>acks</code>', '<code>all</code>', 'How many replicas must have a batch before success. <code>all</code> waits for the full ISR (with <code>min.insync.replicas</code> as the floor); <code>1</code> leader only; <code>0</code> no response.', 'Keep <code>all</code> for business data. <code>1</code> or <code>0</code> only for loss-tolerant telemetry.', '<code>all</code> adds the slowest ISR follower\'s replication time to latency; throughput is barely affected with batching.'],
 ['<code>retries</code>', '<code>2147483647</code>', 'How many times a failed batch is retried.', 'Leave it; bound retrying with <code>delivery.timeout.ms</code> instead.', 'Retries without idempotence can duplicate or, with several in-flight requests, reorder.'],
 ['<code>enable.<wbr>idempotence</code>', '<code>true</code>', 'Broker de-duplicates retried batches using producer id and per-partition sequence numbers.', 'Leave on. It requires <code>acks=all</code>, <code>retries &gt; 0</code> and <code>max.in.flight.requests.per.connection ≤ 5</code>; conflicting explicit settings raise a configuration error.', 'Negligible cost; gives no duplicates and preserved order per partition within one producer session.'],
 ['<code>transactional.<wbr>id</code>', '<code>null</code>', 'Stable identity that enables transactions and fences older instances with the same id.', 'Set for consume-transform-produce exactly-once, one stable id per logical producer (for example per input partition or per instance).', 'Adds commit latency per transaction; consumers must use <code>read_committed</code> to benefit.'],
 ['<code>batch.<wbr>size</code>', '<code>16384</code> bytes', 'Upper bound of a batch per partition.', 'Raise (64–256 KB) for high-throughput topics, especially with compression.', 'Larger batches: fewer requests and better compression; more memory per partition.'],
 ['<code>linger.<wbr>ms</code>', '<code>5</code> (was 0 before Kafka 4.0)', 'How long to wait for more records before sending a batch that is not full.', 'Raise to 10–50 ms for throughput; lower only for latency-critical flows with low volume.', 'Trades a few milliseconds of latency for much larger batches.'],
 ['<code>buffer.<wbr>memory</code>', '<code>33554432</code> bytes (32 MB)', 'Total memory for unsent records. When full, <code>send()</code> blocks up to <code>max.block.ms</code>, then fails.', 'Raise with many partitions or large batches; investigate brokers if it fills.', 'A full buffer is backpressure: the producer cannot keep up with the cluster.'],
 ['<code>compression.<wbr>type</code>', '<code>none</code>', 'Codec applied per batch: <code>gzip</code>, <code>snappy</code>, <code>lz4</code>, <code>zstd</code>.', '<code>lz4</code> or <code>zstd</code> for JSON and text; test with your data.', 'Less network and disk; some producer CPU. Brokers keep the batch compressed if topic compression is <code>producer</code>.'],
 ['<code>max.<wbr>in.<wbr>flight.<wbr>requests.<wbr>per.<wbr>connection</code>', '<code>5</code>', 'Unacknowledged requests allowed per broker connection.', 'Keep ≤ 5 with idempotence (ordering is preserved up to 5). Without idempotence, 1 is needed for strict ordering under retries.', 'More in-flight requests hide network latency.'],
 ['<code>request.<wbr>timeout.<wbr>ms</code>', '<code>30000</code>', 'How long to wait for a response to one request before retrying.', 'Raise only for known slow links; it is not the end-to-end timeout.', 'Too low causes needless retries under load.'],
 ['<code>delivery.<wbr>timeout.<wbr>ms</code>', '<code>120000</code>', 'Upper bound from <code>send()</code> to success or failure, including batching, retries and waiting.', 'Must be ≥ <code>linger.ms + request.timeout.ms</code>. Set to the longest outage you will ride through before failing the record to the application.', 'The real "give up" knob; after it the callback gets an error and the app must decide (DLQ, fail the request).'],
 ['<code>max.<wbr>request.<wbr>size</code>', '<code>1048576</code> bytes', 'Largest request (and therefore record) the producer will send.', 'Raise together with broker <code>message.max.bytes</code> (default 1048588) or topic <code>max.message.bytes</code> and consumer fetch sizes; prefer storing large payloads in S3 and sending a pointer.', 'Large records hurt latency for everything on the partition.'],
]

PROFILES = '''# Durable default (business events): the Kafka 4.x defaults already give this
acks=all
enable.idempotence=true
delivery.timeout.ms=120000

# High throughput (logs, clickstream): bigger, compressed batches
linger.ms=20
batch.size=131072
compression.type=zstd
buffer.memory=67108864

# Consume-transform-produce exactly-once
transactional.id=fraud-enricher-0        # stable per logical producer
# consumers downstream: isolation.level=read_committed'''

PRODUCER_PY = '''"""Card-transaction producer with confluent-kafka (librdkafka). Kafka 4.x broker, Python 3.10+."""
import json, logging, os, signal
from confluent_kafka import Producer, KafkaException

log = logging.getLogger("producer")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

conf = {
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],       # e.g. localhost:9092
    "client.id": "card-platform",
    "acks": "all",
    "enable.idempotence": True,
    "linger.ms": 20,
    "compression.type": "zstd",
    "partitioner": "murmur2_random",   # same key -> same partition as Java clients
}
if os.environ.get("KAFKA_SASL_USERNAME"):                       # credentials from the environment only
    conf.update({"security.protocol": "SASL_SSL", "sasl.mechanisms": "SCRAM-SHA-512",
                 "sasl.username": os.environ["KAFKA_SASL_USERNAME"],
                 "sasl.password": os.environ["KAFKA_SASL_PASSWORD"]})

producer = Producer(conf)
failed = []

def on_delivery(err, msg):
    if err is not None:                    # retries are exhausted: the app must act
        log.error("delivery failed key=%s: %s", msg.key(), err)
        failed.append(msg.value())
    else:
        log.debug("delivered %s[%d]@%d", msg.topic(), msg.partition(), msg.offset())

def publish(txn: dict):
    payload = json.dumps(txn, separators=(",", ":")).encode()
    while True:
        try:
            producer.produce("payments.card.v1", key=txn["account_id"], value=payload,
                             headers={"schema": "card-txn-v1", "source": "card-platform"},
                             on_delivery=on_delivery)
            break
        except BufferError:                # local queue full: serve callbacks, then retry
            producer.poll(0.5)
    producer.poll(0)                       # serve delivery callbacks

def shutdown(*_):
    remaining = producer.flush(30)
    if remaining or failed:
        raise KafkaException(f"{remaining} undelivered, {len(failed)} failed")

signal.signal(signal.SIGTERM, shutdown)
'''

CLIENT_NOTE = ('The configuration table describes the Java client, which defines Kafka\'s reference defaults. '
               'confluent-kafka (Python, Go, .NET) is built on librdkafka, whose names mostly match but some defaults differ, '
               'and whose default partitioner is <code>consistent_random</code> (CRC32) rather than Java\'s murmur2. '
               'Mixed-language producers writing the same keys should set <code>partitioner=murmur2_random</code> in librdkafka '
               'so equal keys land on the same partition.')

TXN_PY = '''"""Exactly-once consume-transform-produce inside Kafka (confluent-kafka). Not for external databases."""
import json, os
from confluent_kafka import Consumer, Producer, KafkaException, TopicPartition, OFFSET_BEGINNING

consumer = Consumer({
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
    "group.id": "fraud-enricher",
    "enable.auto.commit": False,               # offsets are committed inside the transaction
    "isolation.level": "read_committed",
    "auto.offset.reset": "earliest",
})
producer = Producer({
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
    "transactional.id": os.environ.get("TXN_ID", "fraud-enricher-0"),
})
producer.init_transactions()                   # fences any older instance with the same id
consumer.subscribe(["payments.card.v1"])

def score(txn):
    return {**txn, "risk": "HIGH" if txn["transaction_amount"] > 5000 else "LOW"}

while True:
    msgs = consumer.consume(num_messages=500, timeout=1.0)
    if not msgs:
        continue
    producer.begin_transaction()
    try:
        for m in msgs:
            if m.error():
                raise KafkaException(m.error())
            out = score(json.loads(m.value()))
            producer.produce("payments.scored.v1", key=m.key(), value=json.dumps(out).encode())
        positions = consumer.position(consumer.assignment())
        producer.send_offsets_to_transaction(positions, consumer.consumer_group_metadata())
        producer.commit_transaction()           # output records + input offsets, atomically
    except KafkaException as e:
        if e.args[0].txn_requires_abort():
            producer.abort_transaction()        # nothing becomes visible to read_committed readers
            for tp in consumer.assignment():    # rewind to the last committed offsets and retry
                committed = consumer.committed([tp])[0].offset
                start = committed if committed >= 0 else OFFSET_BEGINNING   # no commit yet
                consumer.seek(TopicPartition(tp.topic, tp.partition, start))
        else:
            raise                               # fatal (e.g. fenced): stop this instance
'''

CONSUMER_CONFIG = [
 ['<code>group.<wbr>id</code>', '<code>null</code>', 'Both', 'Group name; required for subscribe and committed offsets.', 'One group per application, not per instance.'],
 ['<code>group.<wbr>protocol</code>', '<code>classic</code>', 'Both', '<code>classic</code> (client-side assignment) or <code>consumer</code> (KIP-848, broker-side incremental assignment).', 'Use <code>consumer</code> on Kafka 4.x brokers for faster, non-blocking rebalances once your client library supports it.'],
 ['<code>group.<wbr>remote.<wbr>assignor</code>', '<code>null</code>', 'consumer only', 'Server-side assignor name (for example <code>uniform</code> or <code>range</code>).', 'Leave null to use the broker default.'],
 ['<code>group.<wbr>instance.<wbr>id</code>', '<code>null</code>', 'Both', 'Static membership: a restart with the same id within the session timeout gets its partitions back without a rebalance.', 'Set to a stable per-pod value (StatefulSet name) to make rolling restarts cheap.'],
 ['<code>auto.<wbr>offset.<wbr>reset</code>', '<code>latest</code>', 'Both', 'What to do with no committed offset or an out-of-range one: <code>earliest</code>, <code>latest</code>, <code>none</code> (throw) or <code>by_duration:P1D</code> style.', '<code>earliest</code> for pipelines that must not miss data; <code>none</code> where silent skipping is dangerous.'],
 ['<code>enable.<wbr>auto.<wbr>commit</code>', '<code>true</code>', 'Both', 'Commits the positions returned by previous polls on a timer.', 'Turn off and commit after processing for at-least-once with control.'],
 ['<code>auto.<wbr>commit.<wbr>interval.<wbr>ms</code>', '<code>5000</code>', 'Both', 'Auto-commit interval.', 'Shorter means fewer replays after a crash, more commit traffic.'],
 ['<code>max.<wbr>poll.<wbr>records</code>', '<code>500</code>', 'Both', 'Records returned per <code>poll()</code> (Java client).', 'Lower it if processing a batch risks exceeding <code>max.poll.interval.ms</code>.'],
 ['<code>max.<wbr>poll.<wbr>interval.<wbr>ms</code>', '<code>300000</code>', 'Both', 'Maximum gap between polls before the member is considered failed and its partitions reassigned.', 'Raise for slow per-batch work, or make processing faster; exceeding it causes repeated rebalances and duplicates.'],
 ['<code>session.<wbr>timeout.<wbr>ms</code>', '<code>45000</code>', 'classic only', 'Heartbeat silence after which the member is removed. With <code>consumer</code> the broker uses <code>group.consumer.session.timeout.ms</code> (default 45000).', 'Lower detects crashes sooner; too low causes false failures during GC pauses.'],
 ['<code>heartbeat.<wbr>interval.<wbr>ms</code>', '<code>3000</code>', 'classic only', 'Heartbeat frequency, about a third of the session timeout. With <code>consumer</code> the broker sets it (<code>group.consumer.heartbeat.interval.ms</code>, default 5000).', 'Rarely changed.'],
 ['<code>fetch.<wbr>min.<wbr>bytes</code>', '<code>1</code>', 'Both', 'Minimum data the broker waits for before answering a fetch.', 'Raise (for example 64 KB) for throughput consumers to reduce fetch requests.'],
 ['<code>fetch.<wbr>max.<wbr>wait.<wbr>ms</code>', '<code>500</code>', 'Both', 'Longest the broker waits to satisfy <code>fetch.min.bytes</code>.', 'Bounds the latency added by a high <code>fetch.min.bytes</code>.'],
 ['<code>fetch.<wbr>max.<wbr>bytes</code>', '<code>52428800</code>', 'Both', 'Maximum data per fetch response across partitions.', 'Not an absolute limit: one oversized batch is still returned so the consumer can progress.'],
 ['<code>max.<wbr>partition.<wbr>fetch.<wbr>bytes</code>', '<code>1048576</code>', 'Both', 'Maximum data per partition per fetch.', 'Raise with large records; memory ≈ partitions assigned × this value.'],
 ['<code>isolation.<wbr>level</code>', '<code>read_uncommitted</code>', 'Both', '<code>read_committed</code> hides aborted transactional records and reads only up to the LSO.', 'Required downstream of transactional producers.'],
 ['<code>partition.<wbr>assignment.<wbr>strategy</code>', 'RangeAssignor, CooperativeStickyAssignor', 'classic only', 'Client-side assignors. Eager: <code>range</code>, <code>roundrobin</code>, <code>sticky</code>; cooperative: <code>CooperativeStickyAssignor</code>.', 'On classic, move to <code>CooperativeStickyAssignor</code> alone (two rolling restarts when changing from eager).'],
]

REBALANCE = [
 ['Eager (classic, range/roundrobin/sticky)', 'Every member revokes all partitions, then the group is reassigned.', 'Stop-the-world pause for the whole group on every membership change.'],
 ['Cooperative (classic, CooperativeStickyAssignor)', 'Only partitions that move are revoked, over two short rounds.', 'Unaffected partitions keep processing; still client-coordinated.'],
 ['Static membership (<code>group.instance.id</code>)', 'A restarting member keeps its assignment if back within the session timeout.', 'Rolling deploys without rebalances.'],
 ['Consumer protocol (KIP-848, <code>group.protocol=consumer</code>)', 'The group coordinator on the broker computes assignments and reconciles each member incrementally through heartbeats; no group-wide synchronisation barrier.', 'Members that are not affected never pause; slow members cannot block others. Generally available in Kafka 4.0+.'],
]

CONSUMER_PY = '''"""At-least-once consumer: process a batch, write idempotently, then commit. confluent-kafka."""
import json, logging, os, signal
from confluent_kafka import Consumer, Producer, KafkaError, KafkaException

log = logging.getLogger("consumer")
logging.basicConfig(level=logging.INFO)
running = True

conf = {
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
    "group.id": "ledger-writer",
    "enable.auto.commit": False,
    "auto.offset.reset": "earliest",
    "isolation.level": "read_committed",
}
if os.environ.get("POD_NAME"):
    conf["group.instance.id"] = os.environ["POD_NAME"]      # static membership
consumer = Consumer(conf)
dlq = Producer({"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"]})

def upsert_ledger(rows):
    """Idempotent sink write keyed by transaction_id (e.g. INSERT ... ON CONFLICT DO NOTHING)."""
    ...

def stop(*_):
    global running
    running = False

signal.signal(signal.SIGTERM, stop)
consumer.subscribe(["payments.card.v1"])
try:
    while running:
        msgs = consumer.consume(num_messages=500, timeout=1.0)
        good = []
        for m in msgs:
            if m.error():
                if m.error().code() == KafkaError._PARTITION_EOF:
                    continue
                raise KafkaException(m.error())
            try:
                good.append(json.loads(m.value()))
            except (ValueError, UnicodeDecodeError) as e:      # poison message: park it, keep going
                log.warning("bad record %s[%d]@%d: %s", m.topic(), m.partition(), m.offset(), e)
                dlq.produce("payments.card.v1.dlq", key=m.key(), value=m.value(),
                            headers={"error": str(e)[:200], "src-offset": str(m.offset())})
        if good:
            upsert_ledger(good)            # if this raises, nothing is committed and the batch is re-read
        if msgs:
            dlq.flush(10)
            consumer.commit(asynchronous=False)   # commit only after the sink write succeeded
finally:
    consumer.close()                       # leaves the group cleanly (fast reassignment)
'''

LAG_FAIL = [
 ['Process crashes', 'Heartbeats stop; after the session timeout the coordinator reassigns its partitions. The new owner resumes from the last committed offset: everything processed but not committed is reprocessed.'],
 ['Processing too slow (no poll within <code>max.poll.interval.ms</code>)', 'The member is removed although alive; its next commit fails (CommitFailed / fenced). Result: rebalance loops and duplicates. Fix the slowness, lower batch size, or raise the interval.'],
 ['Poison message', 'A record that always fails deserialisation or processing blocks its partition forever if the code retries endlessly. Catch, send to a DLQ with the error and source offset, and move on.'],
 ['Slow consumer and backpressure', 'Kafka is pull-based, so a slow consumer only grows lag; it never slows producers. Inside the app, use <code>pause()</code>/<code>resume()</code> on partitions when a downstream buffer is full, while continuing to poll.'],
 ['Replay', 'Stop the group, then <code>kafka-consumer-groups.sh --reset-offsets --to-datetime …</code> (or <code>--to-earliest</code>, <code>--shift-by</code>) with <code>--execute</code>. Make sinks idempotent first.'],
 ['Offset out of range', 'The committed offset was deleted by retention. <code>auto.offset.reset</code> decides: <code>earliest</code> resumes at the oldest retained record (gap = data loss for this group), <code>latest</code> skips to now. Alert on it.'],
]

RESET = '''# inspect lag per partition
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group ledger-writer

# replay the last 6 hours (group must have no active members)
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group ledger-writer \\
  --topic payments.card.v1 --reset-offsets --by-duration PT6H --dry-run
# ...check the plan, then repeat with --execute instead of --dry-run'''


def producer_section():
    blocks = [
     p('A producer call returns immediately: <code>send()</code> serialises the record, chooses a partition and appends it to an in-memory batch. A background thread sends batches and later completes a callback or future. Understanding that pipeline explains every producer setting.'),
     figure(PIPELINE, 'Batching happens per partition. linger.ms and batch.size decide when a batch is sent; buffer.memory decides when send() blocks.'),
     h3('Choosing a partition'),
     table(['Record', 'Java client behaviour (Kafka 4.x)'], [
      ['Has a key', 'murmur2 hash of the serialised key, modulo the partition count. Same key, same partition, as long as the partition count does not change.'],
      ['No key', 'Built-in "uniform sticky" behaviour: the producer fills a batch for one partition, then switches, spreading load with large batches. Adaptive partitioning favours faster brokers.'],
      ['Explicit partition', 'Used as given. <code>partitioner.class</code> plugs in custom logic; <code>partitioner.ignore.keys=true</code> spreads keyed records like keyless ones.'],
     ]),
     callout('librdkafka is different', CLIENT_NOTE, 'warn'),
     h3('Acknowledgements, retries and idempotence'),
     p('Each batch is retried until it succeeds or <code>delivery.timeout.ms</code> expires. Retries are only safe because of idempotence: the broker gives every producer session an id and checks a per-partition sequence number on each batch. A retried batch it already has is acknowledged again but not written twice, and order is kept with up to five requests in flight. Idempotence covers one producer session; a restarted producer gets a new id, so it does not de-duplicate application-level resends.'),
     h3('Transactions and fencing'),
     p('A transactional producer registers its <code>transactional.id</code> with a <strong>transaction coordinator</strong> (state lives in the internal <code>__transaction_state</code> topic). <code>init_transactions()</code> bumps the producer epoch, which <strong>fences</strong> any older instance with the same id: its later writes fail. Records written in a transaction, plus consumer offsets added with <code>send_offsets_to_transaction</code>, become visible together when commit markers are written to every partition involved; on abort, <code>read_committed</code> consumers skip them.'),
     h3('Configuration reference (verified Kafka 4.4 defaults)'),
     table(['Setting', 'Default', 'Purpose', 'When to change', 'Performance and production impact'], PRODUCER_CONFIG),
     note('Dependencies: idempotence needs <code>acks=all</code> and in-flight ≤ 5; <code>delivery.timeout.ms ≥ linger.ms + request.timeout.ms</code>; <code>max.request.size</code> must fit within broker or topic message limits and consumer fetch sizes; larger <code>batch.size</code> × active partitions must fit in <code>buffer.memory</code>.'),
     code(PROFILES, 'illustrative', 'properties', 'three starting profiles'),
     h3('A production-shaped Python producer'),
     code(PRODUCER_PY, 'static', 'python', 'pip install confluent-kafka==2.15.1'),
     h3('Exactly-once consume-transform-produce'),
     code(TXN_PY, 'static', 'python', 'Kafka to Kafka only'),
     callout('Scope of Kafka transactions', 'Transactions make Kafka-to-Kafka processing exactly-once: output records and input offsets commit atomically. They do <strong>not</strong> extend to a database, S3 or an API called inside the loop; those writes can happen twice if the transaction aborts and the batch is retried. Use idempotent or transactional sink writes for external systems (see "Delivery Semantics").', 'warn'),
     refs([('Producer configuration (4.4)', 'https://kafka.apache.org/44/configuration/producer-configs/'),
           ('Kafka design: message delivery semantics', 'https://kafka.apache.org/44/design/design/'),
           ('confluent-kafka Python client', 'https://docs.confluent.io/kafka-clients/python/current/overview.html'),
           ('librdkafka configuration', 'https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md')]),
    ]
    return ('kafka-producer', 'Producer Internals and Configuration', blocks)


def consumer_section():
    blocks = [
     p('A consumer joins a group, receives partitions, and loops: <code>poll()</code> fetches records, the application processes them, and offsets are committed to the internal <code>__consumer_offsets</code> topic. The <strong>group coordinator</strong> (a broker) tracks membership and offsets for the group.'),
     h3('Offsets and commits'),
     table(['Approach', 'How', 'Guarantee and trade-off'], [
      ['Auto commit', '<code>enable.auto.commit=true</code>: positions from earlier polls are committed every 5 s during <code>poll()</code>.', 'At-least-once if you finish processing before polling again; unsafe if you hand records to other threads.'],
      ['Manual synchronous', '<code>commit(asynchronous=False)</code> after the batch is written.', 'At-least-once with clear error handling; adds a round trip per batch.'],
      ['Manual asynchronous', '<code>commit(asynchronous=True)</code> with a callback; a final synchronous commit on shutdown.', 'Higher throughput. A failed async commit is not retried, because a later commit supersedes it.'],
      ['Store offsets elsewhere', 'Write offsets in the same database transaction as the results; seek on assignment.', 'Exactly-once into that database, at the cost of custom code.'],
     ]),
     h3('Rebalancing protocols'),
     table(['Protocol', 'What happens on a membership change', 'Effect'], REBALANCE),
     callout('Share groups (Queues for Kafka)', 'Consumer groups give each partition to one member. <strong>Share groups</strong> (KIP-932) let many consumers read the same partition with per-record acknowledgement and redelivery, which suits work-queue processing where order does not matter. The 4.4 upgrade notes state they are production-ready from Kafka 4.2; client support varies by library.', 'info'),
     h3('Configuration reference (verified Kafka 4.4 defaults)'),
     p('The <em>Protocol</em> column shows whether the setting applies to the <code>classic</code> protocol, the KIP-848 <code>consumer</code> protocol, or both.'),
     table(['Setting', 'Default', 'Protocol', 'Purpose', 'Production guidance'], CONSUMER_CONFIG),
     h3('Failure, lag and recovery'),
     p('<strong>Consumer lag</strong> = log end offset − committed offset, per partition. Rising lag means consumers are slower than producers; lag that stays flat but high means a backlog that is not shrinking.'),
     table(['Situation', 'What happens and what to do'], LAG_FAIL),
     code(RESET, 'illustrative', 'bash', 'lag and replay'),
     h3('A production-shaped Python consumer'),
     code(CONSUMER_PY, 'static', 'python', 'at-least-once with a DLQ'),
     note('librdkafka-based clients have no <code>max.poll.records</code>: the batch size is the <code>num_messages</code> argument to <code>consume()</code>. <code>max.poll.interval.ms</code> applies to both clients.'),
     refs([('Consumer configuration (4.4)', 'https://kafka.apache.org/44/configuration/consumer-configs/'),
           ('Broker configuration: group.consumer.* settings', 'https://kafka.apache.org/44/configuration/broker-configs/'),
           ('Consumer rebalance protocol (KIP-848 GA status)', 'https://kafka.apache.org/44/operations/consumer-rebalance-protocol/'),
           ('Upgrading notes (share groups status)', 'https://kafka.apache.org/44/getting-started/upgrade/'),
           ('KIP-848: the next-generation consumer rebalance protocol', 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-848%3A+The+Next+Generation+of+the+Consumer+Rebalance+Protocol')]),
    ]
    return ('kafka-consumer', 'Consumer Internals and Configuration', blocks)
