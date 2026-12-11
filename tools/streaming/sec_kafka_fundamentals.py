"""Group 1: Kafka fundamentals, concept by concept, with the banking sample dataset."""
from ui import *

SAMPLE_EVENT = '''{
  "transaction_id": "TXN-000184",
  "customer_id": "CUST-1042",
  "account_id": "ACC-77310",
  "transaction_amount": 249.90,
  "currency": "GBP",
  "transaction_type": "CARD_PAYMENT",
  "merchant_id": "MER-5521",
  "transaction_status": "APPROVED",
  "event_time": "2026-12-10T09:14:03.120Z",
  "ingestion_time": "2026-12-10T09:14:03.410Z"
}'''

ARCH = svg(860, 350, 'Kafka event streaming architecture',
           'Three producer applications write to a Kafka cluster of three brokers. The topic payments has six '
           'partitions spread over the brokers. Two consumer groups, fraud scoring and lakehouse ingest, each read '
           'every partition independently.',
           box(20, 40, 170, 54, 'Card platform', 'producer') +
           box(20, 138, 170, 54, 'Mobile app', 'producer') +
           box(20, 236, 170, 54, 'Core banking CDC', 'producer') +
           '<rect x="250" y="20" width="350" height="320" rx="16" fill="#fffdf9" stroke="#e3d3bd" stroke-width="1.5"/>' +
           text(425, 44, 'Kafka cluster: topic "payments", 6 partitions, RF 3', 13, INK, weight='700') +
           box(270, 60, 100, 230, 'Broker 1', '', '#f6ede1') +
           box(375, 60, 100, 230, 'Broker 2', '', '#f6ede1') +
           box(480, 60, 100, 230, 'Broker 3', '', '#f6ede1') +
           ''.join(box(280 + 105 * b, 110 + 60 * i, 80, 44, f'P{b + 3 * i}', 'leader', '#fbe6d4', '#a9471f', size=13)
                   for b in range(3) for i in range(2)) +
           text(425, 318, 'each broker also holds followers of the other partitions', 11.5) +
           arrow(190, 67, 268, 120) + arrow(190, 165, 268, 165) + arrow(190, 263, 268, 210) +
           box(660, 60, 180, 90, 'Fraud scoring', 'group A: 3 consumers') +
           box(660, 190, 180, 90, 'Lakehouse ingest', 'group B: 6 consumers') +
           arrow(600, 120, 658, 105, 'pull') + arrow(600, 220, 658, 235, 'pull'))

GROUPS = svg(860, 270, 'Partitions shared out inside one consumer group',
             'Six partitions. Group A has three consumers, each reading two partitions. Group B has six consumers, '
             'one partition each. Adding a seventh consumer to group B would leave it idle.',
             ''.join(box(20 + 140 * i, 20, 120, 40, f'partition {i}', fill='#f6ede1', size=13) for i in range(6)) +
             text(430, 100, 'Group A: three consumers, two partitions each', 12.5) +
             ''.join(box(20 + 280 * c, 110, 260, 44, f'A-consumer-{c + 1}', f'partitions {2 * c}, {2 * c + 1}') for c in range(3)) +
             ''.join(arrow(80 + 140 * i, 62, 150 + 280 * (i // 2), 108) for i in range(6)) +
             ''.join(box(20 + 140 * i, 216, 120, 40, f'B-consumer-{i + 1}', size=12.5, fill='#fbe6d4') for i in range(6)) +
             text(430, 204, 'Group B: one consumer per partition (maximum useful parallelism = 6)', 12.5))

CONCEPTS = [
 ('Cluster', 'A set of brokers that together store topics and serve clients, plus a KRaft controller quorum that manages metadata.', 'A three-broker cluster in each of two Regions, one for payments, one for analytics.'),
 ('Broker', 'A Kafka server process. It stores partition replicas on disk and answers produce and fetch requests.', 'Broker 2 leads payments-0 and follows payments-1.'),
 ('Topic', 'A named, append-only stream of records, split into partitions. Topics are not queues: reading does not delete.', '<code>payments.card.v1</code>, <code>payments.dlq.v1</code>.'),
 ('Partition', 'An ordered log; the unit of parallelism, ordering and replication. Each record gets the next offset in its partition.', '6 partitions let up to 6 consumers in one group work in parallel.'),
 ('Offset', 'A record\'s position in its partition (0, 1, 2 …). Offsets are per partition, not per topic.', 'payments-3 offset 1,004 is a different record from payments-4 offset 1,004.'),
 ('Producer', 'A client that serialises records, chooses a partition and sends batches to the partition leader.', 'The card platform publishes each authorisation.'),
 ('Consumer', 'A client that fetches records from partitions and tracks its position. Kafka is pull-based.', 'The fraud service polls up to 500 records at a time.'),
 ('Consumer group', 'Consumers sharing a <code>group.id</code>. Each partition is read by exactly one member; every group gets every record.', 'Fraud scoring and lakehouse ingest each see every payment.'),
 ('Committed offset', 'The offset the group will resume from: the next record to read, not the last one read.', 'Committing 1,005 on payments-3 means 1,004 is done.'),
 ('Message key', 'Optional bytes used to pick the partition; equal keys go to the same partition, which gives per-key ordering.', 'Key = <code>account_id</code> keeps one account\'s transactions in order.'),
 ('Message value', 'The payload bytes. Kafka does not interpret them; the format is a contract between producers and consumers.', 'The JSON or Avro transaction above.'),
 ('Headers', 'Key-value metadata beside the value, readable without deserialising the payload.', '<code>schema-version: 3</code>, <code>trace-id: 9f2c…</code>, <code>source: card-platform</code>.'),
 ('Serialisation', 'Turning objects into bytes (and back) on the client. Kafka stores bytes only.', 'Avro with a Schema Registry ID in the first 5 bytes, or UTF-8 JSON.'),
 ('Replication factor', 'How many brokers hold a copy of each partition (leader plus followers).', 'RF 3 survives one broker loss while still having two copies.'),
 ('Leader and followers', 'All writes and, by default, reads go to the leader; followers fetch from it to stay in sync.', 'If broker 1 fails, a follower of payments-0 becomes leader.'),
 ('In-sync replicas (ISR)', 'Replicas caught up with the leader within <code>replica.lag.time.max.ms</code> (default 30 s). With <code>acks=all</code>, a write is acknowledged once every ISR member has it.', 'ISR {1,2,3} shrinks to {1,2} when broker 3 lags.'),
 ('min.insync.replicas', 'The minimum ISR size for an <code>acks=all</code> write to succeed. Broker default is 1; RF 3 with 2 is the common production pairing.', 'With ISR {1} and min.insync 2, producers get NotEnoughReplicas instead of silently writing one copy.'),
 ('Bootstrap servers', 'A few broker addresses the client uses only to discover the full cluster metadata.', '<code>b-1:9092,b-2:9092,b-3:9092</code>; listing all brokers is not required.'),
 ('Log segment', 'Each partition is stored as a sequence of segment files; only the newest (active) segment is written.', 'Default segment size is 1 GB (<code>log.segment.bytes</code>) or 7 days (<code>log.roll.hours</code>).'),
 ('Retention', 'Whole closed segments are deleted when older than <code>retention.ms</code> or when the partition exceeds <code>retention.bytes</code>. Broker default: 168 hours, no size limit.', 'Seven days of payments to allow replay after a bad deploy.'),
 ('Log compaction', 'With <code>cleanup.policy=compact</code>, Kafka keeps at least the latest record per key; a null value (tombstone) deletes the key after a delay.', 'A <code>customer-profile</code> topic that always holds each customer\'s latest address.'),
 ('Event ordering', 'Guaranteed only within a partition. There is no order across partitions of a topic.', 'Debit then credit on the same account arrive in order if keyed by account.'),
 ('Consumer parallelism', 'Maximum active consumers in a group = number of partitions. Extra members sit idle as standbys.', '6 partitions, 8 consumers: 2 idle.'),
]

COMPACTION = '''Before compaction (key = customer_id, value = address)
offset 0  CUST-1  "1 High St"
offset 1  CUST-2  "9 Mill Lane"
offset 2  CUST-1  "4 Park Rd"        <- newer value for CUST-1
offset 3  CUST-3  "2 Bridge St"
offset 4  CUST-2  null               <- tombstone: delete CUST-2
offset 5  CUST-1  "7 Quay Side"

After the cleaner runs (and after delete.retention.ms for the tombstone)
offset 3  CUST-3  "2 Bridge St"
offset 5  CUST-1  "7 Quay Side"
Offsets never change; compaction removes records, leaving gaps.'''

PRACTICE = [
 ('Beginner', 'Conceptual', 'A topic has 4 partitions and a consumer group has 6 consumers. How many consumers receive records?',
  '<strong>Four.</strong> Each partition is assigned to one member of a group, so two consumers stay idle. They are useful only as hot standbys that take over during a rebalance.'),
 ('Beginner', 'Multiple choice', 'Where is ordering guaranteed? (a) across the whole topic (b) within a partition (c) within a consumer group (d) within a broker',
  '<strong>(b).</strong> Each partition is one ordered log. (a) is wrong because partitions are written independently. (c) and (d) are wrong: a group or broker spans many partitions.'),
 ('Beginner', 'Conceptual', 'Does reading a record delete it from Kafka?',
  '<strong>No.</strong> Records stay until retention deletes the segment (time or size) or compaction removes an older value for the same key. That is what allows several groups to read the same data and replays.'),
 ('Beginner', 'Multiple choice', 'What does a committed offset of 120 on partition 2 mean? (a) record 120 was processed (b) the group resumes at record 120 (c) 120 records are left (d) the broker deleted records below 120',
  '<strong>(b).</strong> A committed offset is the <em>next</em> record to read, so 0–119 are done. (d) confuses consumer offsets with retention.'),
 ('Intermediate', 'Design', 'You need every transaction for an account processed in order, and you need throughput. Which key do you use: transaction_id, account_id or none?',
  '<strong>account_id.</strong> Equal keys hash to one partition, so each account\'s events stay in order while different accounts spread over all partitions. transaction_id spreads load but gives no per-account order; no key gives neither.'),
 ('Intermediate', 'Multiple response', 'Which are true of log compaction? (a) offsets are renumbered (b) the latest value per key is kept (c) a null value deletes the key eventually (d) it replaces time-based retention entirely',
  '<strong>(b) and (c).</strong> Offsets never change (a is false). Compaction and deletion can be combined with <code>cleanup.policy=compact,delete</code>, so (d) is false.'),
 ('Intermediate', 'Configuration', 'RF is 3 and <code>min.insync.replicas</code> is 2. Two brokers fail. What happens to an <code>acks=all</code> producer, and to consumers?',
  'The ISR has one member, below the minimum, so <code>acks=all</code> writes fail with NotEnoughReplicas (retried until <code>delivery.timeout.ms</code>). Consumers can still read committed data from the remaining leader. Availability is traded for durability, as intended.'),
 ('Intermediate', 'Conceptual', 'Why should bootstrap.servers list more than one broker, even though the client discovers the rest?',
  'If the only listed broker is down when the client starts, it cannot fetch metadata at all. Listing two or three brokers (or a DNS name that resolves to several) removes that single point of failure. After startup the client uses the metadata, not the list.'),
 ('Advanced', 'Troubleshooting', 'A compacted <code>customer-profile</code> topic still shows several values for the same key a day later. Is compaction broken?',
  'Probably not. The active segment is never compacted, and the cleaner only runs on a partition when the dirty ratio exceeds <code>min.cleanable.dirty.ratio</code>. Compaction guarantees <em>at least</em> the latest value per key, not only the latest. Check segment roll settings and cleaner metrics before changing anything.'),
 ('Advanced', 'Design', 'A team wants to put both payments and account-closure events on one topic so a consumer sees them in order. What must be true for that to work?',
  'Both event types must use the same key (account_id) so they land on the same partition, and the consumer must handle several schemas on one topic (a union schema or a type header). Separate topics would lose relative order, because ordering exists only within a partition.'),
 ('Advanced', 'Conceptual', 'Why are headers a better place for a trace ID than a field in the JSON value?',
  'Headers can be read and routed without deserialising the value, they do not change the data contract, and infrastructure (interceptors, Connect SMTs) can add them for every topic. A trace ID inside the value forces every producer schema to carry it.'),
 ('Advanced', 'Calculation', '20,000 events/s of 800 bytes, 7 days retention, RF 3, compression ratio 0.4. How much broker disk is used (no headroom)?',
  '20,000 × 800 B = 16 MB/s → 1,382.4 GB/day raw → × 0.4 = 553 GB/day compressed → × 3 replicas × 7 days ≈ <strong>11.6 TB</strong>. Add headroom so disks stay below about 70% full, and growth on top.'),
 ('Architect', 'Architecture', 'When would you choose a compacted topic as a system of record for reference data, and when not?',
  'Good fit: small-to-medium keyed state that many stream processors join against (customer tier, FX rates), rebuilt by replaying from offset 0. Poor fit: data that needs ad-hoc queries, history (compaction discards old values), or strict deletion deadlines, because tombstones are removed only after compaction runs and <code>delete.retention.ms</code> passes. In those cases keep the database or lakehouse as the record and use the topic as a cache-feed.'),
 ('Architect', 'Architecture', 'Your organisation is choosing a topic naming convention and partition key standard. What do you put in the standard?',
  'Domain, entity, event type and version in the name (<code>payments.card-authorised.v1</code>); the business key used for partitioning; ordering scope; retention class; schema format and compatibility mode; owner; PII classification; DLQ naming. Versioned names allow breaking changes through a new topic rather than in place.'),
 ('Architect', 'Design', 'Explain to a product owner why "Kafka guarantees order" is incomplete, using the banking example.',
  'Kafka guarantees order per partition. Keyed by account_id, every account\'s debits and credits arrive in order, which is what balance logic needs. Two different accounts, or a customer with two accounts, have no ordering guarantee between them. If a process needs order across accounts, it needs a different key (customer_id) or an event-time reorder step downstream, each with throughput or latency costs.'),
]


def section():
    blocks = [
     p('Apache Kafka is a distributed, replicated, append-only log. Applications publish events to <strong>topics</strong>; Kafka stores them durably for a retention period; any number of independent applications read them at their own pace and can rewind to replay. That combination (a durable log that many readers share) is why Kafka sits between operational systems and analytics: one write feeds fraud scoring, a lakehouse, search and notifications without those systems knowing about each other.'),
     callout('Version note', 'Values on this page are for Apache Kafka 4.4 (released 22 October 2026). Kafka 4.x runs only in KRaft mode; ZooKeeper mode was removed. Where a default changed recently, the old value is mentioned.', 'key'),
     figure(ARCH, 'Producers write to partition leaders; followers on other brokers copy each partition. Each consumer group reads every partition independently and keeps its own offsets.'),
     h3('The sample dataset used on this page'),
     p('Every example uses the same banking card-transaction event, keyed by <code>account_id</code> unless stated otherwise:'),
     code(SAMPLE_EVENT, 'illustrative', 'json', 'payments.card.v1 value'),
     h3('Every core concept, with an example'),
     table(['Concept', 'What it is', 'Banking example'], [[f'<strong>{a}</strong>', b, c] for a, b, c in CONCEPTS]),
     figure(GROUPS, 'Partitions are the ceiling on parallelism within one group. Different groups do not share partitions; each reads everything.'),
     h3('Log compaction, step by step'),
     code(COMPACTION, 'illustrative', 'text', 'customer-profile topic'),
     note('Use compaction for "latest state per key" topics (profiles, reference data, Kafka Connect offsets). Use time retention for event histories.'),
     h3('Practice: Kafka fundamentals'),
     p('Fifteen questions: four beginner, four intermediate, four advanced and three architect. Try each before opening the answer.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
     refs([('Apache Kafka 4.4 documentation', 'https://kafka.apache.org/44/'),
           ('Kafka design: the log, replication and compaction', 'https://kafka.apache.org/44/design/design/'),
           ('Kafka broker configuration', 'https://kafka.apache.org/44/configuration/broker-configs/'),
           ('Kafka downloads and release dates', 'https://kafka.apache.org/community/downloads/')]),
    ]
    return ('kafka-fundamentals', 'Kafka Fundamentals: Every Concept with an Example', blocks)
