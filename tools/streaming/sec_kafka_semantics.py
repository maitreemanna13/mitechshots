"""Group 2c: delivery semantics with failure timelines, partitioning and sizing, and advanced practice."""
from ui import *

TIMELINES = [
 ('1. Producer sends, acknowledgement is lost',
  ['t0 producer sends batch with T2 to the leader', 't1 leader appends T2 and replicates it to the ISR',
   't2 the response is lost (network blip); request.timeout.ms expires', 't3 producer retries the same batch'],
  'With idempotence (default since 3.0): the broker sees the same producer id and sequence, acknowledges without '
  'writing again. Without it: T2 is in the log twice. After delivery.timeout.ms with no success, the callback gets an '
  'error and the application must decide; the record may or may not be in Kafka.'),
 ('2. Consumer processes, crashes before committing',
  ['t0 poll returns offsets 100-199', 't1 rows written to the sink', 't2 process killed before commit',
   't3 partition reassigned; new owner starts at committed offset 100'],
  'Offsets 100-199 are processed twice: at-least-once. Make the sink idempotent (upsert by transaction_id) so the '
  'second write changes nothing.'),
 ('3. Consumer commits before processing completes',
  ['t0 poll returns 100-199', 't1 commit offset 200', 't2 crash while writing row 150', 't3 new owner starts at 200'],
  'Rows 150-199 are never processed: at-most-once. Auto-commit on a timer behaves this way if records are handed to '
  'another thread and polling continues.'),
 ('4. Transactional producer fails mid-transaction',
  ['t0 begin_transaction', 't1 produce 300 scored records to two partitions', 't2 instance dies before commit',
   't3 replacement calls init_transactions with the same transactional.id'],
  'The coordinator bumps the epoch, fencing the dead instance, and aborts its open transaction (or it times out after '
  'transaction.timeout.ms, default 60 s). Abort markers are written; read_committed consumers never see the 300 '
  'records. Input offsets were part of the transaction, so the batch is re-read and re-produced once. '
  'read_uncommitted consumers would have seen the aborted records.'),
 ('5. Database write succeeds, streaming checkpoint fails',
  ['t0 micro-batch 42 reads offsets 5,000-5,999', 't1 MERGE into the database commits', 't2 job dies before the checkpoint or offset commit for batch 42',
   't3 restart replays batch 42 from offset 5,000'],
  'The database receives batch 42 twice. Neither Kafka transactions nor Spark checkpoints span the database. Make the '
  'write idempotent: MERGE/upsert on a business key, or record (batch_id or source offsets) in a table updated in the '
  'same database transaction and skip batches already applied.'),
]

GUARANTEES = [
 ['At-most-once', 'Commit, then process (or acks=0)', 'Lost on failure', 'Never', 'Metrics where gaps are acceptable'],
 ['At-least-once', 'Process, then commit; acks=all; retries', 'Never lost', 'Possible on retries and restarts', 'Default target for most pipelines'],
 ['Exactly-once inside Kafka', 'Idempotent producer + transactions + read_committed + offsets in the transaction', 'Never lost', 'None visible to read_committed readers', 'Kafka-to-Kafka processing (Kafka Streams, Flink with transactional sink, custom loops)'],
 ['Effectively-once end to end', 'At-least-once delivery + idempotent or transactional sink keyed by a business id', 'Never lost', 'Writes repeat but the final state is the same', 'Databases, lakehouse tables, APIs'],
]

DEDUP_SQL = '''-- PostgreSQL: idempotent insert keyed by the business id (replays are no-ops)
INSERT INTO ledger (transaction_id, account_id, amount, currency, event_time, kafka_partition, kafka_offset)
VALUES (%(transaction_id)s, %(account_id)s, %(amount)s, %(currency)s, %(event_time)s, %(p)s, %(o)s)
ON CONFLICT (transaction_id) DO NOTHING;

-- Delta Lake / lakehouse: MERGE keyed by the business id; newest event wins for updates
MERGE INTO silver.transactions t
USING batch_dedup s                -- one row per transaction_id within the batch (see the CDC section)
ON t.transaction_id = s.transaction_id
WHEN MATCHED AND s.event_time > t.event_time THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;'''

KEYS = [
 ['<code>account_id</code>', 'Per-account order (balances, overdraft checks)', 'Good spread for retail banks; a few corporate accounts can be hot', 'Usual choice for payments'],
 ['<code>customer_id</code>', 'Order across all of a customer\'s accounts', 'Skew from large customers', 'Customer-level fraud features'],
 ['<code>transaction_id</code>', 'None useful (each id appears once)', 'Excellent spread', 'Stateless enrichment where order does not matter'],
 ['<code>merchant_id</code>', 'Per-merchant order', 'Severe skew: one large retailer dominates', 'Avoid as a partition key'],
 ['No key', 'None', 'Even, large batches (sticky)', 'Logs, clickstream'],
]

HOT = '''Partition hashing with 6 partitions; account ACC-1 (a payroll account) sends 40% of traffic
  -> one partition receives ~40% of bytes; one consumer is saturated while five idle.

Options (each with a cost):
  1. Better key: if order is only needed per card, key by card_id instead of account_id.
  2. Split only the hot key: key = "ACC-1#" + (hash(txn_id) % 4); downstream re-orders by event_time
     for that account only (order across sub-keys is lost).
  3. Separate topic for the few very large accounts, with more partitions.
  4. Do not "fix" it by adding partitions: the hot key still maps to one partition.'''

RESIZE = '''Key "ACC-77310" murmur2 hash mod 6 = 4   ->  after increasing to 8 partitions: mod 8 = 2 (example)
Records for this account before the change sit in partition 4, new ones go to partition 2.
A consumer of partition 2 can process a new debit before the consumer of partition 4 has
finished an older credit: per-key order is broken during the transition.

Safer options: create a new topic with the target count and migrate (dual-write or replay, then
switch consumers), or pause producers, drain consumers to zero lag, then add partitions.'''

REASSIGN = '''# move partitions to new brokers with a replication throttle (bytes/s)
kafka-reassign-partitions.sh --bootstrap-server localhost:9092 \\
  --reassignment-json-file plan.json --execute --throttle 50000000
kafka-reassign-partitions.sh --bootstrap-server localhost:9092 \\
  --reassignment-json-file plan.json --verify     # also removes the throttle when complete

# measure instead of guessing: producer and consumer load tests
kafka-producer-perf-test.sh --topic perf --num-records 5000000 --record-size 1000 \\
  --throughput -1 --producer-props bootstrap.servers=localhost:9092 acks=all linger.ms=20 compression.type=zstd
kafka-consumer-perf-test.sh --bootstrap-server localhost:9092 --topic perf --messages 5000000'''

FORMULAS = [
 ['Average ingress', 'events/s × average event bytes', '10,000 × 1,000 B = 10 MB/s'],
 ['Peak ingress', 'average × peak factor', '10 × 3 = 30 MB/s'],
 ['On the wire and disk', 'peak × compression ratio (producer-side compression)', '30 × 0.5 = 15 MB/s'],
 ['Partitions', 'peak × growth ÷ min(per-partition write rate, per-consumer read rate), rounded up to a multiple of brokers', '30 × 2 ÷ 5 = 12'],
 ['Disk used', 'daily volume × compression × RF × retention days', '0.864 TB × 0.5 × 3 × 7 = 9.1 TB'],
 ['Disk to provision', 'disk used ÷ fill target × growth', '9.1 ÷ 0.7 × 2 = 25.9 TB'],
 ['Cluster network in', 'compressed peak × RF (producers + follower fetch)', '15 × 3 = 45 MB/s'],
 ['Cluster network out', 'compressed peak × (RF − 1 + consumer groups)', '15 × (2 + 3) = 75 MB/s'],
 ['Brokers', 'max of storage, network, disk-write and RF minimums', '4 (storage-bound)'],
]

PRACTICE = [
 ('Beginner', 'Conceptual', 'What does <code>acks=all</code> wait for, exactly?',
  'For every replica currently in the ISR to have the batch. <code>min.insync.replicas</code> sets the smallest ISR size for which the write is accepted at all. With RF 3, min ISR 2, a write succeeds when 2 or 3 in-sync replicas have it.'),
 ('Beginner', 'Multiple choice', 'Which offset marks the limit of what a <code>read_uncommitted</code> consumer can read? (a) LEO (b) HW (c) LSO (d) committed offset',
  '<strong>(b) the high watermark.</strong> (a) includes records not yet replicated; (c) is the limit for read_committed; (d) is the group\'s position, unrelated to visibility.'),
 ('Beginner', 'Conceptual', 'What replaced ZooKeeper in Kafka 4.x?',
  'KRaft: a quorum of Kafka controller nodes using the Raft protocol over the <code>__cluster_metadata</code> log. ZooKeeper mode is no longer supported in 4.x.'),
 ('Beginner', 'Configuration', 'What is the default <code>linger.ms</code> in Kafka 4.x and what did it change from?',
  '5 ms, changed from 0 in Kafka 4.0, so producers batch a little by default.'),
 ('Intermediate', 'Troubleshooting', 'Consumers in a group keep rebalancing every few minutes, and each batch writes to a slow API. What is the likely cause and two fixes?',
  'Processing a poll\'s records takes longer than <code>max.poll.interval.ms</code>, so the member is evicted. Fix: smaller batches (<code>max.poll.records</code> or the consume batch size), faster or asynchronous sink writes, or a longer interval. Also consider cooperative or KIP-848 rebalancing to reduce the impact.'),
 ('Intermediate', 'Multiple response', 'Which settings must hold for idempotence to stay enabled? (a) acks=all (b) retries &gt; 0 (c) max.in.flight ≤ 5 (d) a transactional.id',
  '<strong>(a), (b) and (c).</strong> A transactional.id is needed for transactions, not for idempotence.'),
 ('Intermediate', 'Coding', 'A consumer sets <code>enable.auto.commit=true</code> and hands records to a thread pool, then polls again immediately. What guarantee does it have?',
  'None reliable. The next auto-commit can commit offsets for records still being processed in the pool, so a crash loses them (at-most-once for those), while others may be re-read. Commit manually after the pool finishes each batch.'),
 ('Intermediate', 'Conceptual', 'Why does increasing a topic\'s partition count break per-key ordering?',
  'The partition for a key is hash(key) mod partition count. Changing the count moves many keys to new partitions, so newer records for a key can be consumed before older ones still waiting in the old partition.'),
 ('Advanced', 'Troubleshooting', 'read_committed consumers show growing lag on one partition while read_uncommitted consumers are current. Explain.',
  'A long-open (or hung) transaction holds the last stable offset back. read_committed consumers cannot pass the LSO until the transaction commits, aborts or times out (<code>transaction.timeout.ms</code>). Find the producer (describe transactions with <code>kafka-transactions.sh</code>) and fix or abort it.'),
 ('Advanced', 'Design', 'Your Spark job writes to PostgreSQL and checkpoints offsets afterwards. How do you make replays safe?',
  'Make the write idempotent: upsert on <code>transaction_id</code> (ON CONFLICT), or store the micro-batch id and source offsets in a control table in the same database transaction and skip batches already applied. Checkpoints alone cannot prevent the duplicate write after a crash between write and checkpoint.'),
 ('Advanced', 'Calculation', '5 TB/day of 1 KB events, peak factor 3, compression 0.5, RF 3, 3 consumer groups. What is cluster egress at peak?',
  'Average 57.9 MB/s; peak 173.6 MB/s; compressed 86.8 MB/s. Egress = 86.8 × (RF − 1 + 3 groups) = 86.8 × 5 ≈ <strong>434 MB/s</strong>, matching the calculator above.'),
 ('Advanced', 'Configuration', 'Why can <code>delivery.timeout.ms=20000</code> with <code>request.timeout.ms=30000</code> not work?',
  'The producer requires <code>delivery.timeout.ms ≥ linger.ms + request.timeout.ms</code>; a smaller value fails client configuration. A record must have time for at least one full request attempt.'),
 ('Architect', 'Architecture', 'A payments platform needs no loss, no duplicates in the ledger, and a fraud score topic consumed by three teams. Describe the delivery design.',
  'Producers: acks=all, idempotence, RF 3, min ISR 2, rack-aware placement. Fraud scoring: Kafka-to-Kafka with transactions and read_committed downstream, so scores are exactly-once in Kafka. Ledger: at-least-once consumer with an idempotent upsert keyed by transaction_id and a reconciliation job comparing counts and totals per day. DLQs with alerting for poison records. Kafka transactions are not relied on for the database.'),
 ('Architect', 'Capacity planning', 'Sizing shows 81 brokers for 5 TB/day with 30-day retention. What would you challenge before buying them?',
  'Whether 30 days must be on broker disks: tiered storage with 1 day local retention gives 3 brokers in the same model (object storage holds the rest). Also check the compression ratio with real data, the peak factor from metrics, whether all three consumer groups need full replays, and larger broker disks. Confirm with a load test.'),
 ('Architect', 'Migration', 'Plan a ZooKeeper-to-KRaft migration for a 3.6 cluster that must reach Kafka 4.4.',
  'Upgrade to 3.9.x first (the migration requires 3.9.1 and inter.broker.protocol.version=3.9 per the 3.9 docs); provision a dedicated controller quorum; run the migration in a rehearsal environment; migrate production in phases (controllers, brokers in migration mode, KRaft brokers); verify metadata, ACLs and client behaviour; finalise (irreversible); then upgrade to 4.x. Update tooling that used --zookeeper flags beforehand.'),
]


def semantics_section():
    src, out_text = run_tested('kafka_semantics', 'delivery_sim.py')
    blocks = [
     p('Delivery semantics are decided by three things together: how the producer retries, when the consumer commits, and whether the sink tolerates repeats. Kafka on its own cannot give exactly-once into a system it does not control.'),
     table(['Guarantee', 'How to get it', 'Loss', 'Duplicates', 'Use for'], GUARANTEES),
     h3('Five failure timelines'),
     *[blk for title, steps, result in TIMELINES for blk in (
       f'<div style="border: 1px solid {BORDER}; border-radius: 14px; padding: 14px 18px; margin: 12px 0;">'
       f'<strong style="color: {RUST_DARK};">{title}</strong>'
       f'<ol style="margin: 8px 0; padding-left: 22px; font-size: 14.5px; line-height: 1.7;">' + ''.join(f'<li><code>{s}</code></li>' for s in steps) + '</ol>'
       f'<div style="font-size: 15px; line-height: 1.65;">{result}</div></div>',)],
     h3('See it happen: a tested simulation'),
     p('This model has one partition, one consumer and a sink, and replays timelines 1-3 plus the idempotent-sink fix. It needs no broker.'),
     code(src, 'tested', 'python', 'tools/streaming_code/kafka_semantics/delivery_sim.py'),
     out(out_text),
     note('The model simplifies the broker: real idempotence checks sequences per batch and per partition. Unit tests: <code>test_delivery_sim.py</code> (5 tests).'),
     h3('Application-level idempotency with business keys'),
     code(DEDUP_SQL, 'illustrative', 'sql'),
     callout('Do not over-claim', 'Kafka transactions give exactly-once between Kafka topics. Spark and Flink checkpoints give exactly-once state inside the engine. Neither makes an external database write exactly-once by itself: that needs an idempotent or transactional sink.', 'warn'),
     refs([('Kafka design: message delivery semantics', 'https://kafka.apache.org/44/design/design/'),
           ('Producer configuration (idempotence, transactions)', 'https://kafka.apache.org/44/configuration/producer-configs/'),
           ('Consumer configuration (isolation.level)', 'https://kafka.apache.org/44/configuration/consumer-configs/')]),
    ]
    return ('kafka-semantics', 'Delivery Semantics and Failure Timelines', blocks)


def partitioning_section():
    src, out_text = run_tested('kafka_sizing', 'sizing.py')
    blocks = [
     h3('Choosing a partition key (banking events)'),
     table(['Key', 'Ordering it gives', 'Load spread', 'Typical use'], KEYS),
     h3('Hot partitions and data skew'),
     code(HOT, 'illustrative', 'text'),
     h3('Increasing partitions'),
     code(RESIZE, 'illustrative', 'text'),
     h3('Reassignment, broker scaling and load tests'),
     p('Adding brokers does not move existing partitions. Reassignment copies replicas to new brokers, which competes with client traffic for network and disk, so throttle it. Replication multiplies write traffic by RF; each consumer group adds a full copy of egress.'),
     code(REASSIGN, 'illustrative', 'bash'),
     h3('Sizing formulas'),
     table(['Quantity', 'Formula', '10k events/s example'], FORMULAS),
     h3('Tested sizing calculator'),
     p('Defaults: 1 KB events, peak factor 3, compression ratio 0.5, RF 3, 3 consumer groups, growth ×2, 10 MB/s write and 5 MB/s read per partition, 500 MB/s network, 300 MB/s disk write and 8 TB per broker, disks at most 70% full. <strong>All of these are assumptions</strong>: replace them with your own measurements.'),
     code(src, 'tested', 'python', 'tools/streaming_code/kafka_sizing/sizing.py'),
     out(out_text),
     callout('Reading the results', 'Retention, not throughput, drives broker count in most scenarios: storage needs grow with RF × retention. Tiered storage changes the answer most: 5 TB/day for 30 days falls from 81 brokers to 3 when only 1 day stays on broker disks. At 1 million events/s, network becomes the limit. These figures are a starting point for a load test, not a guarantee of production performance.', 'key'),
     note('Unit tests: <code>test_sizing.py</code> (4 tests). Monthly cost estimates need verified regional pricing; they are covered in the capacity planning group.'),
     refs([('Kafka operations: adding and removing brokers, reassignment', 'https://kafka.apache.org/44/operations/basic-kafka-operations/'),
           ('Kafka broker configuration (tiered storage settings)', 'https://kafka.apache.org/44/configuration/broker-configs/')]),
    ]
    return ('kafka-partitioning', 'Partitioning, Scaling and Sizing', blocks)


def practice_section():
    blocks = [
     p('Fifteen questions covering internals, producers, consumers, delivery semantics and sizing: four beginner, four intermediate, four advanced and three architect.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
    ]
    return ('kafka-advanced-practice', 'Practice: Advanced Kafka', blocks)
