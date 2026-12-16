"""Chapter: Design problems: petabyte scale and high-throughput streaming (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/pb_stream. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'design-petabyte-streaming',
    'title': 'Design Problems: Petabyte Scale and High-Throughput Streaming',
    'description': 'Sizing 100 TB a day of events and a 5 PB lake: partitions, tiered storage, hot keys, stream state '
                   'and storage lifecycle, each worked with numbers.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Per-partition rates, compression, state sizes and prices are labelled assumptions.',
    'lab_minutes': 45,
    'prerequisites': ['Design problems: 5 TB and 10 TB a day (this module).', 'Kafka internals and stream state (Module 6).'],
    'objectives': [
        'Size event-log partitions from write and read throughput with headroom.',
        'Compare broker storage with and without tiered storage.',
        'Measure and fix hot-key skew across partitions, and say what salting costs.',
        'Estimate keyed state and checkpoint time, and explain incremental checkpoints.',
        'Cut petabyte storage cost with lifecycle tiers while respecting their constraints.',
    ],
    'why': '<p>Calder Mutual\'s telematics division grew to 100 TB of device events a day and planned to keep five years: about 5 PB in the lake. Its event log kept 30 days on broker disks, needing 4,500 TB of replicated disk. One fleet customer\'s devices sent 10% of all events, and their partition ran over seven times hotter than average. Checkpoints of 100 GB of state took 100 seconds and slowed the stream every time.</p>'
           '<p>The lab sizes each problem. 100 TB a day at a peak factor of 3 is 3,472 MB/s, needing 348 partitions for writes and 521 with headroom. Tiered storage keeps one day on brokers (150 TB) and 30 days in object storage (1,500 TB, one copy). Salting the hot key into 16 brings the busiest partition from 7.30 to 1.31 times average. Incremental checkpoints write 5 GB instead of 100. Lifecycle tiers cut monthly storage for 5 PB from 5,000 to 941 placeholder units.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Streaming Engineer'],
    'outcomes': ['Partition and storage sizing.', 'A hot-key plan.', 'A state and lifecycle plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Partition</strong> (in an event log): an ordered sequence of events; the unit of parallelism for writers and readers.',
            '<strong>Tiered storage</strong>: keeping recent events on broker disks and older ones in cheaper object storage.',
            '<strong>Hot key</strong>: a key with far more events than others; all its events go to one partition.',
            '<strong>Keyed state</strong>: data a stream processor keeps per key, such as running totals.',
            '<strong>Lifecycle policy</strong>: rules that move data to cheaper storage classes as it ages.'),
        'intermediate': '''
<p><strong>Partitions from throughput.</strong> 100 TB a day is 1,157 MB/s on average and 3,472 MB/s at a peak factor of 3. If one partition can take about 10 MB/s of writes and serve 20 MB/s per consumer group (assumptions; measure your cluster), writes need 348 partitions and reads 174. With 1.5× headroom: 521. Three consumer groups read 10,417 MB/s in total. More partitions help parallelism but add open files, leader elections and recovery time, so do not over-provision by orders of magnitude.</p>
<p><strong>Tiered storage.</strong> Thirty days on brokers with three replicas at 2× compression is 4,500 TB of broker disk. Keeping one day locally needs 150 TB; the other 29 days live in object storage as a single copy, 1,500 TB for the full 30 days. Brokers become smaller and faster to replace. Apache Kafka supports tiered storage in recent versions (KIP-405), and several managed services offer it; check your version and provider.</p>
<p><strong>Hot keys.</strong> Events are assigned to partitions by hashing the key, so one key always lands on one partition. Without a hot key the busiest of 64 partitions is 1.01× average; a key with 1% of events makes it 1.63×; with 10%, 7.30×. That partition\'s consumer falls behind while others idle.</p>''',
        'advanced': '''
<p><strong>Salting and its cost.</strong> Appending a salt (0 to N−1) to the hot key spreads it: 16 salts give 1.31×, 64 give 1.21×. But events for that key are no longer in one partition, so per-key ordering is lost and per-key aggregates must be combined downstream (aggregate per salted key, then merge). Salt only known hot keys, and only when ordering per key is not required or can be restored by event time.</p>
<p><strong>State and checkpoints.</strong> 500 million keys at 200 bytes is 100 GB of state. Writing it all at 1 GB/s takes 100 seconds per checkpoint. Incremental checkpoints write only what changed: with 5% of keys changing, 5 seconds. Flink with the RocksDB state backend and Spark Structured Streaming with the RocksDB state store both support incremental or changelog checkpointing. Keep state bounded with time-to-live and watermarks.</p>
<p><strong>Lifecycle at petabyte scale.</strong> 5 PB kept five years adds about 2.7 TB a day. Keeping 30 days hot, up to a year in an infrequent-access class and the rest in archive costs 941 units against 5,000 all hot (placeholder prices). Check each class\'s minimum storage duration, retrieval fees and retrieval time; archive data cannot be queried interactively, and object storage requests are billed per call, so small files cost more at this scale.</p>''',
        'architect': '''
<p><strong>Design for the hot spots, not the average.</strong> At this scale averages are always fine; the busiest partition, the largest key, the slowest checkpoint and the most-read day decide the outcome. Measure distributions and plan for the top.</p>
<p><strong>Separate hot paths from bulk paths.</strong> Real-time consumers read the event log; bulk and historical readers read the lake. Replays come from object storage or the remote tier, not from busy brokers.</p>
<p><strong>Control cost structurally.</strong> Tiered storage, lifecycle policies, compaction to large files, and query pruning are design decisions that set cost for years. Record them with dated prices and review them when access patterns change.</p>
<p><strong>Plan recovery at scale.</strong> Rebuilding a broker, restoring state or replaying a day takes hours at these volumes. Estimate each, test it, and include it in disaster recovery objectives.</p>''',
    },
    'diagrams': [
        {'id': 'hot', 'title': 'Busiest partition load over average (64 partitions)',
         'caption': 'From the lab. A single hot key dominates its partition; salting spreads it at the cost of per-key ordering.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="hk-t hk-d" class="dg">
<title id="hk-t">Hot key skew</title>
<desc id="hk-d">No hot key: 1.01 times average. Hot key with 1 percent of events: 1.63. With 10 percent: 7.30. Salted into 16: 1.31. Salted into 64: 1.21.</desc>
<g class="dg-mut"><text x="10" y="32">no hot key</text><text x="10" y="66">hot key 1%</text><text x="10" y="100">hot key 10%</text><text x="10" y="134">10%, salted × 16</text><text x="10" y="168">10%, salted × 64</text></g>
<rect class="dg-acc" x="150" y="20" width="60" height="16" rx="2"/><rect class="dg-box" x="150" y="54" width="98" height="16" rx="2"/><rect class="dg-warn" x="150" y="88" width="438" height="16" rx="2"/><rect class="dg-acc" x="150" y="122" width="79" height="16" rx="2"/><rect class="dg-acc" x="150" y="156" width="73" height="16" rx="2"/>
<g class="dg-txt"><text x="218" y="33">1.01×</text><text x="256" y="67">1.63×</text><text x="596" y="101">7.30×</text><text x="237" y="135">1.31×</text><text x="231" y="169">1.21×</text></g></svg>'''},
        {'id': 'tiers', 'title': 'Where the data lives',
         'caption': 'From the lab. Event log with tiered storage, and a 5 PB lake under a lifecycle policy (placeholder prices).',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="tr-t tr-d" class="dg">
<title id="tr-t">Storage tiers</title>
<desc id="tr-d">Event log: 1 day on broker disks, 150 TB with three replicas; 30 days in object storage, 1,500 TB. Lake: 82 TB hot for 30 days, 918 TB infrequent access up to a year, 4,000 TB archive up to five years. Monthly cost 941 units against 5,000 all hot.</desc>
<rect class="dg-acc" x="20" y="30" width="170" height="50" rx="6"/><rect class="dg-box" x="210" y="30" width="170" height="50" rx="6"/>
<rect class="dg-acc" x="20" y="120" width="120" height="50" rx="6"/><rect class="dg-box" x="160" y="120" width="160" height="50" rx="6"/><rect class="dg-warn" x="340" y="120" width="280" height="50" rx="6"/>
<g class="dg-txt"><text x="30" y="52">brokers: 1 day</text><text x="220" y="52">object storage: 30 days</text><text x="30" y="142">hot: 30 days</text><text x="170" y="142">infrequent: 1 year</text><text x="350" y="142">archive: up to 5 years</text></g>
<g class="dg-mut"><text x="30" y="70">150 TB (3 replicas)</text><text x="220" y="70">1,500 TB (one copy)</text><text x="30" y="160">82 TB</text><text x="170" y="160">918 TB</text><text x="350" y="160">4,000 TB · total 941 against 5,000</text><text x="400" y="60">event log</text><text x="400" y="100">lake, 5 PB</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Size partitions, broker storage, hot-key fixes, stream state and lake lifecycle for 100 TB a day and 5 PB.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Rates, compression, state sizes and prices are assumptions; measure your platform and use current prices.</p>',
        'steps': [
            '<strong>Read</strong> <code>stream_scale.py</code>. Which assumption would change the partition count most?',
            '<strong>Run</strong> <code>python pb_lab.py</code>. Recompute peak MB/s and partitions for writes by hand.',
            '<strong>Change</strong> per-partition write throughput to 5 MB/s. What else grows when partitions double?',
            '<strong>Find</strong> the smallest salt count that keeps the busiest partition under 1.5× with a 10% hot key.',
            '<strong>Change</strong> the changed share of state to 50%. Are incremental checkpoints still worth it?',
            '<strong>Write</strong> a sizing note for 100 TB a day: partitions, retention and tiers, hot-key policy, state and checkpoint plan, lake lifecycle with the constraints of each class.',
        ],
        'code': [
            tested('stream_scale.py: sizing functions', 'pb_stream/stream_scale.py'),
            tested('pb_lab.py', 'pb_stream/pb_lab.py', 'pb_stream/pb_lab'),
            tested('test_pb.py', 'pb_stream/test_pb.py'),
        ],
        'verify': ul('3,472 MB/s peak; 348 partitions for writes; 521 with headroom.', 'Broker disk 4,500 TB all local; 150 TB tiered.', 'Hot key 10%: 7.30×; salted into 16: 1.31×.', 'State 100 GB; checkpoints 100 s full, 5 s incremental.', '5 PB: 941 units with lifecycle against 5,000.'),
        'extend': ul('Add request costs for small files in the lake.', 'Model recovery time for one broker at these volumes.'),
    },
    'scenarios': [
        {'id': 'sc-hot', 'title': 'One fleet, one hot partition', 'industry': 'Telematics', 'kind': 'Hot key', 'context': 'Events keyed by customer id; one customer had 10% of devices.', 'architecture': 'Event log with 64 partitions; stream processor per partition.', 'volume': '100 TB/day (assumed).',
         'problem': 'One consumer lagged by hours while others were idle.', 'symptoms': ul('Lag on one partition only.', 'Uneven bytes per partition.'), 'impact': 'Late alerts for the largest customer.',
         'investigation': ol('Counted events per key per partition.'), 'root_cause': 'Customer id as key; one very large customer.', 'mitigation': 'Moved that customer to a dedicated topic.',
         'solution': 'Key by device id; per-customer aggregation downstream; salting for any remaining hot keys where order allows.',
         'steps': ol('Measure key distribution.', 'Choose a finer key.', 'Aggregate downstream.'), 'code': snippet('Per-partition bytes check (illustrative)', '''kafka-log-dirs --bootstrap-server broker:9092 --describe --topic-list telemetry
# compare partition sizes; flag any above 2x the median''', 'bash'),
         'alternatives': ul('Dedicated topic for the hot customer.'), 'tradeoffs': 'Downstream aggregation per customer.', 'validation': 'Busiest partition under 1.5× average.', 'monitoring': 'Lag and bytes per partition.',
         'interview': '"The partition key decides your skew before any code runs."'},
        {'id': 'sc-checkpoint', 'title': 'Checkpoints that paused the stream', 'industry': 'Gaming', 'kind': 'State', 'context': 'A sessionisation job with 100 GB of keyed state.', 'architecture': 'Stream processor with full checkpoints.', 'volume': 'Illustrative.',
         'problem': 'Latency spiked every checkpoint.', 'symptoms': ul('Checkpoint duration around 100 s.', 'Back-pressure during checkpoints.'), 'impact': 'Missed latency objective.',
         'investigation': ol('Measured state size and changed keys per interval.'), 'root_cause': 'Full checkpoints of large state.', 'mitigation': 'Longer checkpoint interval.',
         'solution': 'RocksDB state with incremental checkpoints; state time-to-live to bound size.',
         'steps': ol('Measure state.', 'Incremental checkpoints.', 'Bound state with TTL.'), 'code': snippet('Flink configuration (illustrative)', '''state.backend.type: rocksdb
execution.checkpointing.incremental: true
execution.checkpointing.interval: 60s''', 'yaml', 'untested'),
         'alternatives': ul('Smaller state via pre-aggregation.'), 'tradeoffs': 'Recovery reads more files.', 'validation': 'Checkpoint duration and latency.', 'monitoring': 'Checkpoint size and duration.',
         'interview': '"Checkpoint what changed, and keep state bounded."'},
        {'id': 'sc-archive', 'title': 'The archive nobody could query', 'industry': 'Insurance', 'kind': 'Lifecycle', 'context': 'A lifecycle policy moved data older than 90 days to archive.', 'architecture': 'Lake on object storage with lifecycle rules.', 'volume': 'Petabytes.',
         'problem': 'A regulator asked for two-year-old claims within a day.', 'symptoms': ul('Queries failing on archived objects.'), 'impact': 'Retrieval delays and fees.',
         'investigation': ol('Mapped access patterns by age.'), 'root_cause': 'Lifecycle based on cost only, not on access needs.', 'mitigation': 'Bulk retrieval.',
         'solution': 'Lifecycle tiers set from measured access by age and regulatory retrieval times; summary tables kept hot.',
         'steps': ol('Measure access by age.', 'Set tiers by need.', 'Keep summaries hot.'), 'code': snippet('Lifecycle rule (illustrative)', '''{"Rules": [{"ID": "events", "Status": "Enabled", "Filter": {"Prefix": "events/"},
  "Transitions": [{"Days": 30, "StorageClass": "STANDARD_IA"},
                  {"Days": 365, "StorageClass": "GLACIER"}]}]}''', 'json'),
         'alternatives': ul('Intelligent tiering classes.'), 'tradeoffs': 'Higher cost for faster access.', 'validation': 'Retrieval drill for old data.', 'monitoring': 'Access by age.',
         'interview': '"Tier by who reads the data, not only by its age."'},
    ],
    'questions': [
        Q(1, 'E', 'partition', 'Conceptual', 'What does a partition in an event log give you?', 'Order and parallelism.', 'An ordered sequence of events and the unit of parallelism for producers and consumers.', 'Scale and order.', 'More topics.', 'Too few partitions.', 'Order plus parallelism.'),
        Q(2, 'E', 'tiered', 'Multiple choice', 'What does tiered storage change?', 'Where old events live.', 'Older events move from broker disks to object storage, shrinking brokers.', 'Cheaper retention.', 'Shorter retention.', 'Keeping everything on brokers.', 'Recent local, old remote.', '#concepts',
          options=['Older events move to object storage', 'Events are deleted sooner', 'Replication factor increases', 'Producers write to object storage directly'], answer=0),
        Q(3, 'E', 'hot', 'Conceptual', 'Why does a hot key overload one partition?', 'Hashing.', 'Partitions are chosen by hashing the key, so all events for a key land on the same partition.', 'Order per key.', 'Finer keys.', 'Random keys losing order.', 'Same key, same partition.'),
        Q(4, 'E', 'state', 'Conceptual', 'What is an incremental checkpoint?', 'Changes only.', 'Writing only state changed since the last checkpoint rather than all of it: 5 GB instead of 100 in the lab.', 'Faster checkpoints.', 'Longer intervals.', 'Full checkpoints of large state.', 'Write what changed.'),
        Q(5, 'I', 'sql', 'SQL', 'events(partition_id, bytes). Find partitions over twice the median size.', 'Median.', 'WITH p AS (SELECT partition_id, SUM(bytes) AS b FROM events GROUP BY partition_id),\n     m AS (SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY b) AS med FROM p)\nSELECT p.partition_id, p.b\nFROM p, m\nWHERE p.b > 2 * m.med;', 'Detect skew.', 'Approximate percentiles.', 'Looking at averages.', 'Compare to median.', '#scenarios',
          output='The hot partitions, if any.'),
        Q(6, 'I', 'coding', 'Coding', 'Write partitions_needed(daily_tb, peak, write_mb_s, headroom).', 'Peak rate.', 'import math\n\ndef partitions_needed(daily_tb, peak, write_mb_s, headroom):\n    peak_mb_s = daily_tb * 1e6 / 86_400 * peak\n    return math.ceil(peak_mb_s / write_mb_s * headroom)', 'The lab\'s write sizing.', 'Include read limits.', 'Sizing on average.', 'Peak ÷ per-partition rate.', '#lab',
          output='(100, 3, 10, 1.5) gives 521.'),
        Q(7, 'I', 'salt', 'Scenario', 'What does salting a hot key cost?', 'Order.', 'Per-key ordering across the salted partitions and simple per-key aggregation; results must be combined downstream.', 'Spread versus order.', 'Finer natural keys.', 'Salting every key.', 'Lose per-key order.', '#concepts'),
        Q(8, 'I', 'lifecycle', 'Scenario', 'What constraints do cheaper storage classes add?', 'Read the fine print.', 'Minimum storage durations, retrieval fees, retrieval delays (archive is not interactive), and per-request costs.', 'Cost is more than price per TB.', 'Intelligent tiering.', 'Tiering by age only.', 'Duration, fees, delay.', '#concepts'),
        Q(9, 'A', 'readpath', 'Architecture design', 'Where should bulk replays read from at this scale?', 'Not the hot path.', 'From object storage (the lake or the remote tier), not from brokers serving real-time consumers.', 'Protect the hot path.', 'Separate replay cluster.', 'Replaying from busy brokers.', 'Bulk from object storage.', '#concepts'),
        Q(10, 'A', 'many', 'Scenario', 'Why not create 10,000 partitions to be safe?', 'Overhead.', 'Each partition adds open files, metadata, leader elections and recovery time; over-provisioning by orders of magnitude slows the cluster and failover.', 'Right-size with headroom.', 'Add partitions later where supported.', 'Unbounded partitions.', 'Headroom, not excess.', '#concepts'),
        Q(11, 'A', 'ttl', 'Scenario', 'How do you keep stream state bounded?', 'Expire.', 'State time-to-live, watermarks that drop old windows, and pre-aggregation to reduce keys.', 'Bounded checkpoints and recovery.', 'External state stores.', 'Unbounded keyed state.', 'TTL and watermarks.', '#concepts'),
        Q(12, 'A', 'tiersize', 'Scenario', 'With tiered storage, how many days should stay on brokers?', 'Consumers.', 'Enough for normal consumer lag and short replays plus margin; older reads go to the remote tier at higher latency.', 'Size by need.', 'All local.', 'Too little local data.', 'Lag plus margin.', '#lab'),
        Q(13, 'X', 'tails', 'Open-ended', 'Why design for the hottest partition rather than the average?', 'Tails.', 'Averages hide the partition, key or checkpoint that falls behind; the slowest part sets latency and lag for its consumers.', 'Tails decide outcomes.', 'Over-provision everything.', 'Average-based sizing.', 'Plan for the top.', '#concepts'),
        Q(14, 'X', 'recovery', 'Open-ended', 'Why does recovery need its own plan at petabyte scale?', 'Hours.', 'Rebuilding a broker, restoring state or replaying a day moves terabytes and takes hours; it must be estimated, tested and included in recovery objectives.', 'Time is volume ÷ rate.', 'Faster hardware.', 'Assuming quick recovery.', 'Estimate and test.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the event log and lake for 100 TB a day kept five years.', 'All five sizings.', 'About 521 partitions keyed by device id; tiered storage with one day local; hot-key monitoring and salting where order allows; RocksDB state with incremental checkpoints and TTL; lake with large files, date partitions and lifecycle tiers set from access patterns; bulk reads from object storage; recovery estimates tested.', 'Complete sizing.', 'All on brokers.', 'Average-based design.', 'Partitions, tiers, keys, state, lifecycle.', '#lab'),
    ],
    'mistakes': [
        M('Keying by a coarse entity', 'Natural business key.', 'Hot partitions.', 'Finer keys; aggregate downstream.', 'When per-entity order is essential.'),
        M('All retention on brokers', 'Default setup.', 'Huge replicated disks.', 'Tiered storage.', 'Short retention.'),
        M('Full checkpoints of large state', 'Default.', 'Latency spikes.', 'Incremental checkpoints and TTL.', 'Small state.'),
        M('Lifecycle by age only', 'Cheapest.', 'Slow or costly old reads.', 'Tier by access need.', 'Data never read.')],
    'decision': {'intro': 'Problem and lever at petabyte scale', 'rows': [
        ('Ingest throughput', 'Partitions from peak with headroom', 'Parallelism.'),
        ('Long retention on brokers', 'Tiered storage', 'Smaller brokers.'),
        ('Hot keys', 'Finer key, salting, dedicated path', 'Even load.'),
        ('Large state', 'Incremental checkpoints, TTL', 'Short checkpoints.'),
        ('Petabyte storage cost', 'Lifecycle tiers by access', 'Lower monthly cost.')]},
    'assessment': {
        'quiz': [
            Z('Peak', 'Peak MB/s for 100 TB/day at factor 3?', ['3,472', '1,157', '10,417', '348'], '1,157 × 3.'),
            Z('Parts', 'Partitions with headroom?', ['521', '348', '174', '64'], '348 × 1.5, rounded up.'),
            Z('Disk', 'Broker disk for 30 days all local?', ['4,500 TB', '150 TB', '1,500 TB', '3,000 TB'], '100 × 30 × 3 ÷ 2.'),
            Z('Hot', 'Busiest partition with a 10% hot key?', ['7.30×', '1.63×', '1.31×', '10×'], 'From the lab.'),
            Z('Ckpt', 'Incremental checkpoint seconds?', ['5', '100', '50', '1'], '5% of 100 GB at 1 GB/s.'),
            Z('Life', 'Monthly cost for 5 PB with lifecycle?', ['941', '5,000', '500', '2,500'], 'Placeholder prices.')],
        'assignment': '<p>For a high-volume stream you know (or the 100 TB-a-day telemetry), measure or assume rates, key distribution, state size and access by age; size partitions, tiers, hot-key handling, checkpoints and lake lifecycle with the lab; and list the constraints and recovery times your design accepts.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: partitions and tiers 3, keys and state 3, lifecycle and recovery 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Partitions from peak throughput with headroom.', 'Tiered storage shrinks brokers.', 'Hot keys follow the hash; salting loses per-key order.', 'Incremental checkpoints; bounded state.', 'Lifecycle by access need.'],
        'terms': [('Partition', 'Ordered, parallel unit of an event log.'), ('Tiered storage', 'Old log segments in object storage.'), ('Salting', 'Adding a suffix to spread a key.'), ('Incremental checkpoint', 'Writing only changed state.'), ('Lifecycle policy', 'Moving data between storage classes by age.')],
        'configs': [('remote.log.storage.system.enable', 'Kafka tiered storage', 'Enable remote tier'), ('execution.checkpointing.incremental', 'Flink (older versions: state.backend.incremental)', 'Incremental checkpoints'), ('Transitions', 'S3 lifecycle', 'Storage class by age')],
        'practices': ['Measure key distribution before choosing keys.', 'Bulk reads from object storage.', 'Test recovery times at volume.'],
        'talking': ['The partition key decides your skew.', 'Checkpoint what changed.', 'Tier by who reads the data.']},
    'references': [
        {'title': 'KIP-405: Kafka tiered storage', 'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-405%3A+Kafka+Tiered+Storage', 'version': 'KIP', 'note': 'Design of the remote log tier.'},
        {'title': 'Apache Flink: checkpointing and state backends', 'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/ops/state/state_backends/', 'version': 'stable', 'note': 'RocksDB and incremental checkpoints.'},
        {'title': 'Spark Structured Streaming: RocksDB state store', 'url': 'https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html#rocksdb-state-store-implementation', 'version': 'latest', 'note': 'State store and changelog checkpointing.'},
        {'title': 'Amazon S3: lifecycle management', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html', 'version': 'current', 'note': 'Transitions and minimum durations.'},
        {'title': 'Apache Kafka: design', 'url': 'https://kafka.apache.org/documentation/#design', 'version': 'current', 'note': 'Partitions, replication and consumers.'}],
}
