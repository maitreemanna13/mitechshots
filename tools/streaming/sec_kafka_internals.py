"""Group 2a: Kafka internals: storage, replication, watermarks, KRaft and ZooKeeper migration."""
from ui import *

SEGMENTS = '''/var/kafka-logs/payments.card.v1-3/          # one directory per partition replica
  00000000000000000000.log        # segment: record batches, offsets 0 .. 4,812,330
  00000000000000000000.index      # sparse offset index: offset -> byte position
  00000000000000000000.timeindex  # sparse time index: timestamp -> offset
  00000000000004812331.log        # next segment, named after its first offset
  00000000000004812331.index
  00000000000004812331.timeindex
  00000000000004812331.snapshot   # producer state (ids and sequences) for idempotence
  00000000000004812331.txnindex   # aborted transactions in this segment (if any)
  leader-epoch-checkpoint         # epoch -> start offset, used to truncate safely after failover
  partition.metadata              # topic id'''

LOOKUP = '''Fetch payments.card.v1-3 from offset 4,900,000

1. Pick the segment: largest base offset <= 4,900,000      -> 00000000000004812331.log
2. Binary-search its .index (entries every ~4 KB of log)   -> offset 4,899,987 at byte 51,234,560
3. Scan forward from that byte position to 4,900,000      -> a few KB of sequential read
4. Send from the page cache (zero-copy when not using TLS)'''

WATERMARKS = svg(860, 230, 'Log end offset, high watermark and last stable offset',
                 'A leader log with offsets 0 to 11. Offsets up to 7 are replicated to every in-sync replica, so the '
                 'high watermark is 8. Offsets 8 to 11 exist only on the leader so far. An open transaction starts at '
                 'offset 6, so the last stable offset is 6.',
                 ''.join(box(20 + 68 * i, 60, 60, 46, str(i), fill=('#f6ede1' if i < 6 else '#fbe6d4' if i < 8 else '#ffffff'),
                             stroke=('#e3d3bd' if i < 8 else '#a9471f'), size=14) for i in range(12)) +
                 text(20 + 68 * 6, 40, 'LSO = 6', 13, RUST_DARK, 'start', '700') +
                 arrow(20 + 68 * 6, 44, 20 + 68 * 6, 58) +
                 text(20 + 68 * 8, 140, 'HW = 8', 13, RUST_DARK, 'start', '700') +
                 arrow(20 + 68 * 8, 126, 20 + 68 * 8, 108) +
                 text(20 + 68 * 12 - 6, 140, 'LEO = 12', 13, RUST_DARK, 'end', '700') +
                 text(430, 178, 'read_uncommitted consumers read up to HW (offsets 0-7)', 12.5) +
                 text(430, 198, 'read_committed consumers read up to LSO (0-5) until the open transaction ends', 12.5) +
                 text(430, 218, 'offsets 8-11 are on the leader only and are invisible to every consumer', 12.5))

KRAFT = svg(860, 320, 'KRaft compared with the legacy ZooKeeper architecture',
            'Left: Kafka 4.x KRaft. Three controller nodes form a Raft quorum that stores the cluster metadata log; '
            'one is the active controller. Brokers fetch metadata from the quorum. Right: legacy Kafka 3.x and older with '
            'ZooKeeper: an ensemble stores metadata, and one broker acts as controller.',
            text(210, 22, 'Kafka 4.x: KRaft (current)', 14, INK, weight='700') +
            '<rect x="12" y="34" width="396" height="92" rx="14" fill="none" stroke="#a9471f" stroke-dasharray="6 5"/>' +
            text(210, 118, 'Raft quorum: replicated __cluster_metadata log', 12, RUST_DARK) +
            box(20, 44, 120, 56, 'Controller 1', 'active (leader)', '#fbe6d4', '#a9471f') +
            box(150, 44, 120, 56, 'Controller 2', 'voter') + box(280, 44, 120, 56, 'Controller 3', 'voter') +
            ''.join(box(20 + 130 * i, 214, 120, 56, f'Broker {i + 1}', 'metadata cache') for i in range(3)) +
            ''.join(arrow(80 + 130 * i, 212, 80 + 130 * i, 130) for i in range(3)) +
            text(210, 296, 'brokers fetch metadata changes from the quorum', 12) +
            '<line x1="430" y1="20" x2="430" y2="300" stroke="#e3d3bd" stroke-width="1.5"/>' +
            text(645, 22, 'Kafka 3.x and older: ZooKeeper (legacy)', 14, INK, weight='700') +
            box(470, 44, 350, 56, 'ZooKeeper ensemble', 'separate system: metadata, ACLs, configs', '#f6ede1') +
            ''.join(box(470 + 120 * i, 214, 110, 56, f'Broker {i + 1}', 'controller' if i == 0 else '', '#fbe6d4' if i == 0 else '#efe3d2') for i in range(3)) +
            ''.join(arrow(525 + 120 * i, 212, 525 + 120 * i, 104, '', dash=True) for i in range(3)) +
            text(645, 296, 'the controller broker pushes metadata to the other brokers', 12))

INTERNALS_TABLE = [
 ['Append-only commit log', 'Producers only append; nothing is updated in place. Recovery and replication are copying a log suffix.', 'Simple durability model; replay is reading from an older offset.'],
 ['Segment files', 'A partition is a series of <code>.log</code> segments. Retention and compaction work on whole closed segments.', 'Deletion is a file delete, not row-by-row; the active segment is never deleted or compacted.'],
 ['Offset index', 'Sparse map from offset to byte position, one entry about every <code>index.interval.bytes</code> of log.', 'Seeking to any offset is a binary search plus a short scan.'],
 ['Time index', 'Sparse map from timestamp to offset.', 'Powers <code>offsetsForTimes</code>, Spark <code>startingTimestamp</code> and time-based retention decisions.'],
 ['Sequential disk I/O', 'Appends and catch-up reads are sequential.', 'Spinning disks and cloud volumes deliver far higher throughput sequentially than randomly.'],
 ['OS page cache', 'Kafka writes to the file system and relies on the page cache; it does not maintain a large on-heap cache.', 'Consumers near the head read from memory. Leave RAM for the page cache; keep the JVM heap modest.'],
 ['Zero-copy transfer', 'Plaintext fetches use <code>sendfile</code>: bytes go from page cache to socket without entering the JVM.', 'With TLS the broker must encrypt in user space, so zero-copy does not apply. Budget CPU for TLS.'],
 ['Durability by replication', 'Kafka acknowledges after replicas have the data (acks=all), not after fsync, by default.', 'Durability comes from copies on different brokers and racks, not from each disk.'],
]

REQUEST = '''client ──TCP──► network (processor) threads ──► request queue ──► I/O (request handler) threads
                                                                         │
                         ┌───────────────────────────────────────────────┘
                         ▼
     produce acks=all: append to leader log, park in "purgatory" until the ISR has the batch
     fetch: wait in purgatory until fetch.min.bytes are available or fetch.max.wait.ms passes
                         │
     response queue ◄────┘ ──► network thread ──► client'''

ELECTION = '''Broker 1 (leader of payments-0) stops heartbeating to the active controller
 1. The controller fences broker 1 and picks a new leader from the ISR (say broker 2).
 2. It writes the change to the metadata log; brokers apply it from their metadata cache.
 3. The new leader starts a new leader epoch. Followers truncate any suffix that the old leader
    wrote but never committed (beyond the high watermark), using the leader-epoch checkpoint.
 4. Clients get NOT_LEADER_OR_FOLLOWER, refresh metadata and retry against broker 2.
 If no ISR member is alive: with unclean.leader.election.enable=false (default) the partition stays
 offline rather than electing a stale replica and losing acknowledged writes.'''

MIGRATION = [
 ['Order of work', 'The 4.4 upgrade notes state that clusters in ZooKeeper mode have to be migrated to KRaft before they can be upgraded to 4.x. The 3.9 migration guide requires brokers on 3.9.1 with <code>inter.broker.protocol.version=3.9</code> before starting.'],
 ['Controllers', 'Provision a dedicated KRaft controller quorum (3 for most clusters, 5 to tolerate two failures).'],
 ['Phases', 'Controllers copy metadata from ZooKeeper; brokers are restarted in migration mode, then as KRaft brokers; finally the migration is finalised and ZooKeeper is removed.'],
 ['No way back after finalising', 'Once finalised, reverting to ZooKeeper is impossible. Rehearse in a non-production environment first.'],
 ['Tooling and config', 'Remove <code>zookeeper.connect</code>; scripts that used <code>--zookeeper</code> must use <code>--bootstrap-server</code> (or <code>--bootstrap-controller</code> for controller operations). ZooKeeper-based ACL storage moves to the metadata log.'],
 ['Managed services', 'On Amazon MSK and Confluent Cloud the provider owns this; check which metadata mode your cluster version uses.'],
]

PRACTICE_INTRO = ''


def section():
    blocks = [
     p('This section explains what happens inside a broker. It is the knowledge behind most performance and recovery decisions in later sections.'),
     h3('Storage: an append-only log in segment files'),
     code(SEGMENTS, 'illustrative', 'text', 'one partition directory on a broker'),
     table(['Mechanism', 'How it works', 'Why it matters'], INTERNALS_TABLE),
     h3('How a fetch finds an offset'),
     code(LOOKUP, 'illustrative', 'text'),
     h3('Broker request handling'),
     code(REQUEST, 'illustrative', 'text'),
     note('Request purgatory is why <code>acks=all</code> latency depends on the slowest in-sync follower, and why consumers with a high <code>fetch.min.bytes</code> see waits up to <code>fetch.max.wait.ms</code>.'),
     h3('Replication, high watermark and last stable offset'),
     p('Followers fetch from the leader exactly like consumers. The leader tracks how far each follower has fetched. A follower that has not caught up to the leader\'s log end within <code>replica.lag.time.max.ms</code> (default 30 s) is removed from the ISR.'),
     table(['Term', 'Meaning'], [
      ['<strong>Log end offset (LEO)</strong>', 'The offset the next appended record will receive, per replica.'],
      ['<strong>High watermark (HW)</strong>', 'The highest offset replicated to every ISR member (exclusive). Only records below it are "committed" and visible to consumers. It never moves backwards for consumers.'],
      ['<strong>Last stable offset (LSO)</strong>', 'The first offset of the earliest open transaction (or the HW if none). <code>read_committed</code> consumers read only below the LSO, so a long-open transaction stalls them.'],
      ['<strong>Leader epoch</strong>', 'A counter that increases with every leader change. Replicas use it to find where their log diverges from the new leader and truncate safely.'],
     ]),
     figure(WATERMARKS, 'Consumers never see offsets at or beyond the high watermark, so a record that might still be lost in a failover is never exposed.'),
     h3('Leader election after a broker failure'),
     code(ELECTION, 'illustrative', 'text'),
     h3('KRaft: metadata without ZooKeeper'),
     p('In KRaft mode a small set of <strong>controller</strong> nodes run the Raft consensus protocol over an internal metadata log (<code>__cluster_metadata</code>). One controller is active; the others are hot standbys holding the same log. Brokers fetch metadata changes from the quorum and keep a local cache, so a controller failover takes seconds rather than reloading all metadata from ZooKeeper.'),
     table(['Role (process.roles)', 'Responsibilities'], [
      ['<code>controller</code>', 'Raft voter; the active controller handles topic creation, partition leadership, ISR changes, broker registration and fencing, configs and ACL metadata.'],
      ['<code>broker</code>', 'Stores partitions and serves clients; registers with and heartbeats to the controller; applies metadata from the log.'],
      ['<code>broker,controller</code> (combined)', 'Both in one process. Suitable for development and small test clusters; separate controllers are the recommended production layout because broker load cannot then delay metadata operations.'],
     ]),
     figure(KRAFT, 'KRaft removes the separate ZooKeeper system: metadata is a replicated Kafka log, and controller failover does not need a full metadata reload.'),
     table(['', 'KRaft (Kafka 4.x and late 3.x)', 'ZooKeeper (legacy, removed in 4.x)'], [
      ['Metadata store', 'Kafka\'s own replicated log', 'Separate ZooKeeper ensemble'],
      ['Systems to operate', 'One (Kafka)', 'Two, with separate security and monitoring'],
      ['Controller', 'Raft quorum of dedicated nodes', 'One broker elected through ZooKeeper'],
      ['Failover', 'Standby controllers already have the metadata', 'New controller reloads state from ZooKeeper'],
      ['Partition scale', 'Designed for far more partitions per cluster', 'Metadata propagation limited large clusters'],
      ['Admin tools', '<code>--bootstrap-server</code>, <code>kafka-metadata-quorum.sh</code>', '<code>--zookeeper</code> flags (removed)'],
     ]),
     h3('Migrating from ZooKeeper to KRaft'),
     table(['Consideration', 'Detail'], MIGRATION),
     callout('Tiered storage', 'Since Kafka 3.9, tiered storage (KIP-405) is production-ready: closed segments are copied to object storage and broker disks keep only a local retention window (<code>local.retention.ms</code>). It changes capacity planning: see the sizing calculator in "Partitioning, Scaling and Sizing".', 'info'),
     refs([('Kafka design (storage, replication, efficiency)', 'https://kafka.apache.org/44/design/design/'),
           ('Upgrading to 4.x (ZooKeeper removal)', 'https://kafka.apache.org/44/getting-started/upgrade/'),
           ('Tiered storage operations', 'https://kafka.apache.org/44/operations/tiered-storage/'),
           ('Kafka 3.9.0 release announcement (tiered storage production-ready)', 'https://kafka.apache.org/blog/2024/11/06/apache-kafka-3.9.0-release-announcement/'),
           ('Kafka operations: KRaft', 'https://kafka.apache.org/44/operations/kraft/'),
           ('ZooKeeper to KRaft: removed features (4.4)', 'https://kafka.apache.org/44/getting-started/zk2kraft/'),
           ('ZooKeeper to KRaft migration (3.9 docs)', 'https://kafka.apache.org/39/operations/kraft/'),
           ('Broker configuration (4.4)', 'https://kafka.apache.org/44/configuration/broker-configs/')]),
    ]
    return ('kafka-internals', 'Kafka Internals: Storage, Replication and KRaft', blocks)
