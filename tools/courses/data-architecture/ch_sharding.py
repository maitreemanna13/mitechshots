"""Chapter: replication, partitioning and sharding (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/sharding. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'replication-partitioning-sharding',
    'title': 'Replication, Partitioning and Sharding',
    'description': 'How data is split across machines and copied for safety: hash, consistent hashing and ranges, hot '
                   'spots, rebalancing and what node failures cost.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Concepts as used by Kafka, Cassandra, MongoDB and PostgreSQL partitioning.',
    'lab_minutes': 40,
    'prerequisites': ['Distributed system fundamentals and Consistency models (this module).'],
    'objectives': [
        'Distinguish replication (copies) from partitioning or sharding (splitting).',
        'Compare hash modulo N, consistent hashing and range partitioning on movement and balance.',
        'Recognise hot partitions caused by time-ordered keys.',
        'Place replicas and reason about how many node failures a layout survives.',
        'Choose a partition key from access patterns.',
    ],
    'why': '<p>Calder Mutual\'s claims store outgrew one machine. The first design gave every claim to node <code>hash(id) mod 4</code>. When a fifth node was added, almost four in five claims had to move. A second design split claims by date, and every new claim landed on the same machine while the others sat idle.</p>'
           '<p>Partitioning decides where each row lives; replication decides how many copies exist and where. The lab places 10,000 policy keys. Adding a node moves 7,908 keys with modulo hashing and 2,172 with a consistent-hash ring. Virtual nodes cut the gap between the busiest and quietest node from 3.94 times to 1.29. Range partitions by date send all 1,000 of today\'s claims to one partition. With three replicas on five nodes, losing two nodes loses no data, but 2,489 keys can no longer reach a majority.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A partitioning scheme chosen from access patterns.', 'An estimate of rebalancing cost.', 'A replica layout with known failure limits.'],
    'concepts': {
        'simple': ul(
            '<strong>Replication</strong>: keeping several copies of the same data on different machines.',
            '<strong>Partitioning (sharding)</strong>: splitting data so each machine holds part of it.',
            '<strong>Partition key</strong>: the column whose value decides where a row lives.',
            '<strong>Hot partition</strong>: one partition receiving far more work than the others.',
            '<strong>Rebalancing</strong>: moving data when machines are added or removed.'),
        'intermediate': '''
<p><strong>Hash modulo N is balanced but brittle.</strong> Assigning <code>hash(key) mod N</code> spreads keys evenly: 1,913 to 2,073 per node in the lab. But changing N changes almost every result; 7,908 of 10,000 keys move when going from four to five nodes, where ideally about 2,000 would.</p>
<p><strong>Consistent hashing moves only what it must.</strong> Nodes and keys are placed on a ring by hash; each key belongs to the next node clockwise. Adding a node takes over only the arcs just before its positions, so only keys moving <em>to</em> the new node move: 2,172 in the lab, all to n5. With one position per node the arcs are uneven (834 to 3,282 keys). With 100 virtual nodes per machine they even out (1,687 to 2,173).</p>
<p><strong>Ranges keep order, and so concentrate work.</strong> Partitioning claims by quarter makes "last seven days" read one partition, which is efficient. But every claim filed today goes to the same partition, so 1,000 of 1,000 writes hit one place. Hashing the claim id spreads writes (239 to 256 per partition) but a date-range query must read all four.</p>''',
        'advanced': '''
<p><strong>Replica placement.</strong> On a ring, a key\'s replicas are the next three distinct nodes clockwise. Losing one of five nodes leaves every key at least two copies. Losing two leaves at least one copy of every key, but 2,489 keys drop below two, so majority reads and writes fail for them. Losing three loses all copies of 1,173 keys. Replication factor and quorum size together set how many failures you survive without errors and without loss.</p>
<p><strong>Place replicas across failure domains.</strong> Three copies on three servers in one rack share a power supply. Systems allow placement by rack, zone or region (for example Kafka\'s rack awareness and Cassandra\'s network topology strategy). The lab\'s ring ignores domains; real layouts must not.</p>
<p><strong>Choosing a partition key.</strong> Pick a key that spreads writes, keeps the rows you read together in one place, and does not grow hot over time. Common answers: hash of an entity id for transactional stores; time-based ranges plus a hash sub-partition for event tables; a compound key (customer, month) when queries are per customer and recent.</p>''',
        'architect': '''
<p><strong>Data platforms partition at several levels.</strong> Kafka partitions a topic by message key, and order is kept only within a partition. Spark partitions data in memory and shuffles to repartition. Lakehouse tables partition or cluster files on disk. Operational databases shard rows. The same questions apply at each level: what spreads the load, what keeps related data together, and what happens when the number of partitions changes.</p>
<p><strong>Plan for rebalancing.</strong> Moving data competes with normal traffic and takes time. Consistent hashing, fixed numbers of logical partitions mapped to machines (many systems create far more partitions than nodes and move whole partitions), and throttled background moves keep it manageable. Kafka cannot change a key\'s partition without changing the partition count, which also changes key-to-partition mapping and therefore ordering. Choose the partition count with growth in mind.</p>
<p><strong>Watch for skew.</strong> Even good hashing fails when one key is huge: one broker with millions of policies, one customer with most events. Detect skew from partition sizes and request counts, and split hot keys by adding a suffix (salting) where the access pattern allows.</p>
<p><strong>Copies are not backups.</strong> Replication protects against machine loss, not against a bad write, which is replicated faithfully. Keep point-in-time backups or table history as well.</p>''',
    },
    'diagrams': [
        {'id': 'moves', 'title': 'Adding a fifth node',
         'caption': 'From the lab: keys of 10,000 that change node. About 2,000 would move with perfect balance.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">Keys moved when adding a node</title>
<desc id="sm-d">Hash modulo N moves 7,908 keys. A consistent-hash ring with one virtual node per machine moves 2,564; with 100 virtual nodes, 2,172. On the ring every moved key goes to the new node.</desc>
<g class="dg-mut"><text x="10" y="40">hash modulo N</text><text x="10" y="80">ring, 1 virtual node</text><text x="10" y="120">ring, 100 virtual nodes</text></g>
<rect class="dg-warn" x="200" y="25" width="380" height="22" rx="3"/><rect class="dg-box" x="200" y="65" width="123" height="22" rx="3"/><rect class="dg-acc" x="200" y="105" width="104" height="22" rx="3"/>
<g class="dg-txt"><text x="585" y="41">7,908</text><text x="330" y="81">2,564</text><text x="312" y="121">2,172, all to n5</text></g></svg>'''},
        {'id': 'replicas', 'title': 'Three copies on five nodes',
         'caption': 'From the lab: 10,000 keys, replicas on the next three distinct nodes of the ring.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sr-t sr-d" class="dg">
<title id="sr-t">Node loss with three replicas</title>
<desc id="sr-d">One node down: all 10,000 keys keep a majority. Two down: none lost, but 2,489 keys have fewer than two copies. Three down: 1,173 keys have no copy and 6,755 have fewer than two.</desc>
<g class="dg-txt"><text x="10" y="26">nodes down</text><text x="200" y="26">majority available</text><text x="400" y="26">fewer than 2 copies</text><text x="560" y="26">no copy</text></g>
<g class="dg-mut"><text x="10" y="64">1 (n2)</text><text x="10" y="104">2 (n2, n4)</text><text x="10" y="144">3 (n2, n4, n5)</text></g>
<rect class="dg-acc" x="200" y="48" width="100" height="24" rx="3"/><rect class="dg-acc" x="200" y="88" width="100" height="24" rx="3"/><rect class="dg-warn" x="200" y="128" width="100" height="24" rx="3"/>
<rect class="dg-box" x="400" y="48" width="100" height="24" rx="3"/><rect class="dg-warn" x="400" y="88" width="100" height="24" rx="3"/><rect class="dg-warn" x="400" y="128" width="100" height="24" rx="3"/>
<rect class="dg-box" x="555" y="48" width="70" height="24" rx="3"/><rect class="dg-box" x="555" y="88" width="70" height="24" rx="3"/><rect class="dg-warn" x="555" y="128" width="70" height="24" rx="3"/>
<g class="dg-txt"><text x="226" y="65">10,000</text><text x="230" y="105">7,511</text><text x="230" y="145">3,245</text><text x="445" y="65">0</text><text x="430" y="105">2,489</text><text x="430" y="145">6,755</text><text x="585" y="65">0</text><text x="585" y="105">0</text><text x="572" y="145">1,173</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Place 10,000 keys with three schemes, add a node, partition claims by date and by hash, and lose replicas.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>ring.py</code>. Why does the ring use MD5 rather than Python\'s <code>hash()</code>?',
            '<strong>Run</strong> <code>python sharding_lab.py</code>. Why do all moved ring keys go to n5?',
            '<strong>Try 10 and 1,000 virtual nodes</strong>. How do balance and movement change?',
            '<strong>Remove a node</strong> instead of adding one. Where do its keys go on the ring?',
            '<strong>Partition claims</strong> by (hash of id mod 4, quarter). What do today\'s writes and a 7-day query touch now?',
            '<strong>Make replica placement rack-aware</strong>: give each node a rack and require three different racks.',
        ],
        'code': [
            tested('ring.py: modulo, ring, ranges', 'sharding/ring.py'),
            tested('sharding_lab.py', 'sharding/sharding_lab.py', 'sharding/sharding_lab'),
            tested('test_sharding.py', 'sharding/test_sharding.py'),
        ],
        'verify': ul('Moved keys: 7,908 modulo, 2,564 ring with 1 virtual node, 2,172 with 100.', 'Range by quarter: all 1,000 of today\'s writes in q4.', 'Two nodes down: 0 lost, 2,489 below two copies.'),
        'extend': ul('Detect a hot key: give one broker 30% of policies and measure node load.', 'Salt the hot key into 8 sub-keys and measure again.'),
    },
    'scenarios': [
        {'id': 'sc-reshard', 'title': 'The weekend reshard', 'industry': 'Insurance', 'kind': 'Rebalancing', 'context': 'Claims were sharded by hash modulo 4.', 'architecture': 'Application-side sharding.', 'volume': 'Illustrative.',
         'problem': 'Adding a fifth shard required moving most data.', 'symptoms': ul('Migration estimate of days.'), 'impact': 'A planned outage.',
         'investigation': ol('Computed keys that change shard.'), 'root_cause': 'Modulo placement depends on the node count.', 'mitigation': 'Weekend migration.',
         'solution': 'A fixed number of logical partitions (for example 256) mapped to physical nodes; adding a node moves whole logical partitions, a fraction of the data.',
         'steps': ol('Choose logical partitions.', 'Map to nodes.', 'Move partitions gradually.'), 'code': tested('Ring versus modulo', 'sharding/ring.py'),
         'alternatives': ul('Consistent hashing with virtual nodes.'), 'tradeoffs': 'A mapping table to maintain.', 'validation': 'Simulate the move count.', 'monitoring': 'Partition sizes per node.',
         'interview': '"Never let the node count appear in your placement formula."'},
        {'id': 'sc-hot-date', 'title': 'Today\'s partition was on fire', 'industry': 'Insurance', 'kind': 'Hot partition', 'context': 'Claim events were range-partitioned by date.', 'architecture': 'Partitioned table across nodes.', 'volume': 'Illustrative.',
         'problem': 'One node saturated at peak while others idled.', 'symptoms': ul('All writes to the newest range.'), 'impact': 'Slow claim intake.',
         'investigation': ol('Counted writes per partition.'), 'root_cause': 'Time-ordered partition key.', 'mitigation': 'Bigger node for the current range.',
         'solution': 'Composite partitioning: hash of claim id for spreading, with date as a secondary partition or clustering column for range queries.',
         'steps': ol('Hash then date.', 'Rewrite queries to prune by date within each hash partition.'), 'code': snippet('Hash then range (PostgreSQL declarative partitioning)', '''CREATE TABLE claim_event (claim_id text, event_date date, payload jsonb)
  PARTITION BY HASH (claim_id);
CREATE TABLE claim_event_h0 PARTITION OF claim_event
  FOR VALUES WITH (MODULUS 4, REMAINDER 0) PARTITION BY RANGE (event_date);
-- repeat for remainders 1 to 3, then add date ranges under each'''),
         'alternatives': ul('Write buffer in a log, batch into ranges.'), 'tradeoffs': 'Range queries touch all hash partitions.', 'validation': 'Even writes per partition.', 'monitoring': 'Writes per partition.',
         'interview': '"Time is a great filter and a terrible spreader."'},
        {'id': 'sc-rack', 'title': 'Three copies, one rack', 'industry': 'Banking', 'kind': 'Failure domains', 'context': 'Replicas were placed by node only.', 'architecture': 'Replication factor 3.', 'volume': 'Illustrative.',
         'problem': 'A rack power failure made some data unavailable.', 'symptoms': ul('All three copies of some partitions in one rack.'), 'impact': 'An outage for affected accounts.',
         'investigation': ol('Mapped replicas to racks.'), 'root_cause': 'Placement ignored failure domains.', 'mitigation': 'Restored power.',
         'solution': 'Rack-aware placement: copies of each partition must be in different racks (or zones).',
         'steps': ol('Label nodes with racks.', 'Enable rack-aware placement.', 'Reassign existing partitions.'), 'code': snippet('Rack labels in Kafka', '''# server.properties on each broker
broker.rack=rack-a
# new topics then spread replicas across racks''', 'text'),
         'alternatives': ul('Zones across sites.'), 'tradeoffs': 'Cross-rack traffic.', 'validation': 'Rack failure test.', 'monitoring': 'Partitions with replicas in one domain.',
         'interview': '"Three copies that fail together are one copy."'},
    ],
    'questions': [
        Q(1, 'E', 'repl-part', 'Conceptual', 'What is the difference between replication and partitioning?', 'Copies versus splits.', 'Replication keeps several copies of the same data for safety and read capacity; partitioning splits data so each machine holds part of it for scale. Systems usually do both.', 'Different goals.', 'None.', 'Using the words interchangeably.', 'Copy for safety, split for scale.'),
        Q(2, 'E', 'modn', 'Multiple choice', 'What happens to hash modulo N placement when N changes?', 'Most keys move.', 'Most keys change node: 7,908 of 10,000 in the lab going from 4 to 5.', 'The formula depends on N.', 'None.', 'Expecting only new-node keys to move.', 'Changing N moves almost everything.', '#lab',
          options=['Most keys change node', 'Only one fifth move', 'No keys move', 'Only keys on the busiest node move'], answer=0),
        Q(3, 'E', 'hot', 'Conceptual', 'Why do date-range partitions create hot spots for inserts?', 'Newest range.', 'New rows all have today\'s date, so all inserts go to the newest partition while older ones receive none.', 'Time-ordered keys concentrate writes.', 'Hash sub-partitions.', 'Using date alone as the partition key for writes.', 'Now is one partition.'),
        Q(4, 'E', 'backup', 'Conceptual', 'Why is replication not a backup?', 'Bad writes copy too.', 'A mistaken delete or corrupt write is replicated to every copy. Backups or table history let you return to an earlier state.', 'Different failures.', 'Point-in-time recovery.', 'Relying on replicas for recovery.', 'Copies copy mistakes.'),
        Q(5, 'I', 'sql', 'SQL', 'Given partition_stats(partition_id, rows, writes_last_hour), find partitions receiving more than twice the average writes.', 'Window average.', 'SELECT partition_id, writes_last_hour\nFROM (\n  SELECT partition_id, writes_last_hour,\n         avg(writes_last_hour) OVER () AS avg_writes\n  FROM partition_stats) t\nWHERE writes_last_hour > 2 * avg_writes;', 'Skew detection.', 'Compare max to median.', 'Looking only at total rows.', 'Compare with the average.', '#lab',
          output="With (p0, 100), (p1, 90), (p2, 110), (p3, 900): p3 (average 300)."),
        Q(6, 'I', 'coding', 'Coding', 'Write a function returning the first rf distinct nodes clockwise on a ring, given sorted (position, node) points and a key position.', 'bisect and skip duplicates.', "import bisect\n\ndef owners(points, key_pos, rf):\n    hashes = [p for p, _ in points]\n    i = bisect.bisect(hashes, key_pos) % len(points)\n    out = []\n    while len(out) < rf:\n        node = points[i][1]\n        if node not in out:\n            out.append(node)\n        i = (i + 1) % len(points)\n    return out", 'Distinct nodes, wrapping round.', 'Skip nodes in the same rack too.', 'Returning virtual nodes of the same machine twice.', 'Clockwise, distinct.', '#lab',
          output="owners([(10, 'a'), (20, 'b'), (30, 'a'), (40, 'c')], 25, 2) returns ['a', 'c']; owners(..., 45, 2) wraps and returns ['a', 'b']."),
        Q(7, 'I', 'vnodes', 'Debugging', 'With one ring position per node, one node holds four times as many keys as another. Why, and how do you fix it?', 'Uneven arcs.', 'Random positions give uneven arcs. Many virtual positions per node average out the arcs: in the lab the largest/smallest ratio drops from 3.94 to 1.29 with 100 virtual nodes.', 'Law of large numbers.', 'Fixed logical partitions.', 'Adding nodes to fix balance.', 'More positions, more balance.', '#lab'),
        Q(8, 'I', 'kafka-key', 'Scenario', 'Why does increasing a Kafka topic\'s partition count affect ordering by key?', 'Mapping changes.', 'The default partitioner maps a key using the partition count; changing it sends some keys to different partitions, so their new messages are no longer ordered after their old ones.', 'Order is per partition.', 'Create a new topic and migrate consumers.', 'Adding partitions casually to keyed topics.', 'Choose counts for growth up front.', '#concepts'),
        Q(9, 'A', 'key-choice', 'Architecture design', 'Choose a partition key for a claim events table queried by claim and by recent dates, with heavy daily inserts.', 'Composite.', 'Hash of claim id as the main partition to spread inserts and keep each claim together, with event date as a sub-partition or clustering key so recent-date queries prune within each hash partition.', 'Spread writes, keep reads together.', 'Date ranges with write buffering.', 'Date alone.', 'Hash for spread, date for pruning.', '#lab'),
        Q(10, 'A', 'quorum-loss', 'Scenario', 'With replication factor 3, how many node failures can you survive without errors, and without loss?', 'Majority versus any copy.', 'Majority operations survive one failure for every key; data survives two failures for every key. With more failures some keys lose majority or all copies, as the lab shows with 2,489 and 1,173 keys.', 'Two different thresholds.', 'Replication factor 5 for critical data.', 'Equating "no loss" with "no errors".', 'RF 3: one for service, two for data.', '#lab'),
        Q(11, 'A', 'domains', 'Technology selection', 'How do you make replication survive a rack or zone failure?', 'Placement.', 'Label nodes with their failure domain and use rack- or zone-aware placement so copies of a partition sit in different domains; verify with a failure test.', 'Independent failures only.', 'Cross-region replicas for disasters.', 'Placing by node only.', 'Copies in different domains.', '#concepts'),
        Q(12, 'A', 'salting', 'Scenario', 'One broker owns 30% of all policies and its partition is overloaded. What can you do?', 'Split the key.', 'Salt the hot key into several sub-keys (broker id plus a suffix) spread across partitions, and combine them on read; or give that key its own partition. Check that queries can tolerate the split.', 'Skew needs special handling.', 'A separate table for the large broker.', 'Adding nodes, which does not split one key.', 'Split hot keys.', '#lab'),
        Q(13, 'X', 'rebalance-plan', 'Architecture design', 'Plan a rebalance of a live 40-node cluster without hurting latency.', 'Throttle and stage.', 'Use logical partitions or consistent hashing so few keys move, move in small batches with throttled bandwidth, keep the old owner serving until the copy is complete, verify, then switch; monitor latency and pause if it rises.', 'Moves compete with traffic.', 'Off-peak migrations.', 'Moving everything at once.', 'Few moves, throttled, verified.', '#concepts'),
        Q(14, 'X', 'levels', 'Open-ended', 'Where does partitioning appear in a typical streaming-to-lakehouse pipeline?', 'Every layer.', 'Kafka topic partitions by key, Spark partitions and shuffles, sink files partitioned or clustered in tables, and serving databases sharded. Mismatches between layers cause shuffles, small files and skew.', 'Align keys across layers where possible.', 'Repartition explicitly at boundaries.', 'Treating each layer independently.', 'Partitioning is everywhere.', '#concepts'),
        Q(15, 'X', 'count', 'Scenario', 'How many partitions should a new Kafka topic get?', 'Growth and consumers.', 'Enough for the maximum consumer parallelism and throughput you expect in its lifetime, since changing it later remaps keys; not so many that overhead and recovery time grow. Base it on measured per-partition throughput in your environment.', 'Hard to change later.', 'Start larger than today\'s needs.', 'Copying a number from a blog.', 'Plan for lifetime peak.', '#concepts'),
    ],
    'mistakes': [
        M('Node count in the placement formula', 'Simple.', 'Most data moves on resize.', 'Ring or logical partitions.', 'Fixed-size clusters.'),
        M('Time as the only partition key', 'Range queries are fast.', 'Hot newest partition.', 'Hash first, time second.', 'Append-only logs with buffering.'),
        M('Replicas in one failure domain', 'Placement by node.', 'Outage on rack loss.', 'Rack or zone awareness.', 'None.'),
        M('Replicas as backups', 'Three copies feel safe.', 'Mistakes replicated.', 'Backups and history.', 'None.')],
    'decision': {'intro': 'How to place data?', 'rows': [
        ('Point lookups by id, growing cluster', 'Consistent hashing or logical partitions', 'Few moves on resize.'),
        ('Time-range analytics', 'Range by date, clustered', 'Pruning.'),
        ('Heavy inserts with date queries', 'Hash then date', 'Spread and prune.'),
        ('Kafka keyed ordering', 'Fixed partition count chosen for lifetime', 'Key mapping depends on count.'),
        ('Critical data', 'RF 3 across zones', 'Survive one zone loss with majority.')]},
    'assessment': {
        'quiz': [
            Z('Mod', 'Keys moved by hash modulo N from 4 to 5 nodes?', ['7,908', '2,172', '2,000', '10,000'], 'Most keys.'),
            Z('Ring', 'Where did every moved ring key go?', ['To the new node n5', 'To n1', 'Anywhere', 'Nowhere'], 'Only arcs taken by n5.'),
            Z('Vnodes', 'Largest/smallest ratio with 100 virtual nodes?', ['1.29', '3.94', '1.08', '2.00'], 'Arcs even out.'),
            Z('Range', 'How many partitions received today\'s writes with quarterly ranges?', ['1', '4', '2', '0'], 'Hot spot.'),
            Z('Two', 'With two nodes down, how many keys had no copy?', ['0', '2,489', '1,173', '7,511'], 'RF 3 survives two.'),
            Z('Three', 'With three nodes down, how many keys had no copy?', ['1,173', '0', '6,755', '3,245'], 'Data lost.')],
        'assignment': '<p>For a dataset you know, describe its access patterns, choose a partition key and replication layout, and use the lab to estimate keys moved on growth, balance, hot spots and failure tolerance. Justify one trade-off you accepted.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: access patterns 2, choices 3, lab evidence 3, trade-off 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Replicate for safety, partition for scale.', 'Modulo N moves most keys on resize.', 'Rings with virtual nodes move little and balance well.', 'Time keys concentrate writes.', 'RF 3: survive one failure with majority, two without loss.'],
        'terms': [('Partition key', 'Decides where a row lives.'), ('Consistent hashing', 'Ring placement; few moves.'), ('Virtual node', 'Many ring positions per machine.'), ('Hot partition', 'Overloaded partition.'), ('Failure domain', 'Things that fail together.')],
        'configs': [('replication.factor', '3', 'Kafka topics'), ('broker.rack', 'rack label', 'Rack-aware placement'), ('PARTITION BY HASH', 'PostgreSQL', 'Declarative partitioning')],
        'practices': ['Choose partition counts for lifetime.', 'Monitor per-partition load.', 'Test failure domains.'],
        'talking': ['Never let the node count appear in your placement formula.', 'Time is a great filter and a terrible spreader.', 'Three copies that fail together are one copy.']},
    'references': [
        {'title': 'Apache Kafka documentation: replication', 'url': 'https://kafka.apache.org/documentation/#replication', 'version': 'current', 'note': 'Leaders, followers and in-sync replicas.'},
        {'title': 'Apache Cassandra: Dynamo architecture', 'url': 'https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html', 'version': 'latest', 'note': 'Consistent hashing, virtual nodes and replication.'},
        {'title': 'MongoDB: sharding', 'url': 'https://www.mongodb.com/docs/manual/sharding/', 'version': 'current', 'note': 'Shard keys, ranges and hashing.'},
        {'title': 'PostgreSQL: table partitioning', 'url': 'https://www.postgresql.org/docs/current/ddl-partitioning.html', 'version': 'current', 'note': 'Range, list and hash partitioning.'}],
}
