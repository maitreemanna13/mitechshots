"""Chapter: Change data capture with Debezium (Module 3, Real-Time Data Engineering and CDC).

Written from the Debezium and PostgreSQL documentation and the DBLog paper; explanations, code, examples and
diagrams are original. Lab code: tools/course_code/cdc_apply, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'cdc-debezium',
    'title': 'Change Data Capture with Debezium',
    'description': 'Log-based CDC with Debezium: snapshots, change event envelopes, deletes and tombstones, and '
                   'applying changes idempotently with source positions.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Debezium 2.x and 3.x event format and connector behaviour; PostgreSQL logical decoding. Lab tested '
                'with Python 3.10 and its built-in SQLite; it does not need a database server, Kafka or Debezium.',
    'lab_minutes': 50,
    'prerequisites': [
        'Kafka Connect and Schema Registry (previous chapter).',
        'SQL upserts and slowly changing dimensions (Module 1).',
    ],
    'objectives': [
        'Explain log-based CDC and how it differs from query-based extraction.',
        'Read a Debezium change event: before, after, source, op and ts_ms.',
        'Handle snapshots, deletes and tombstones correctly downstream.',
        'Apply change events idempotently using the source position, so re-sent and replayed events cannot '
        'corrupt the target.',
        'Build SCD type 2 history from a change stream.',
    ],
    'why': '<p>CDC is how most organisations get operational data into analytics and other services in near real '
           'time. The capture side is mostly configuration. The hard part is downstream: change streams are delivered '
           'at least once, deletes arrive as two records, and a repair job that replays older events can quietly '
           'roll rows back.</p>'
           '<p>The lab applies the same change stream to a real SQL table with a naive upsert and with a guarded '
           'one, then replays events. You will see the naive table bring back a deleted customer and lose an update; '
           'the guarded table stays identical to the source.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Data Platform Engineer', 'Data Architect'],
    'outcomes': [
        'A tested, idempotent CDC apply with SQL upserts.',
        'SCD type 2 history built from change events.',
        'A checklist for running Debezium against a production database.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Change data capture (CDC)</strong> turns every insert, update and delete in a database into an event.</p>
<ul>
<li><strong>Query-based CDC</strong> polls tables for rows changed since the last run (using an
<code>updated_at</code> column). It misses deletes and intermediate changes between polls, and loads the database.</li>
<li><strong>Log-based CDC</strong> reads the database's transaction log (PostgreSQL's write-ahead log, MySQL's binlog),
the same record the database uses for recovery and replication. It sees every committed change, including deletes,
in commit order, with little load on tables.</li>
</ul>
<p><strong>Debezium</strong> is an open-source set of log-based CDC connectors, usually run on Kafka Connect. It writes
one Kafka topic per table, keyed by primary key, so all changes for a row are in one partition, in order.</p>''',
        'intermediate': '''
<p><strong>The change event.</strong> Each record's value is an envelope:</p>
<ul>
<li><code>op</code>: <code>r</code> (read during a snapshot), <code>c</code> (create), <code>u</code> (update),
<code>d</code> (delete); <code>t</code> for truncate where supported.</li>
<li><code>before</code> and <code>after</code>: the row before and after the change (null for inserts and deletes
respectively). In PostgreSQL, a full <code>before</code> needs <code>REPLICA IDENTITY FULL</code> on the table;
otherwise it contains only the key columns.</li>
<li><code>source</code>: where the change came from, including the log position (<code>lsn</code> in PostgreSQL,
binlog file and position in MySQL) and the commit timestamp.</li>
<li><code>ts_ms</code>: when Debezium processed the event.</li>
</ul>
<p><strong>Snapshots.</strong> A new connector first reads existing rows (<code>op=r</code>) and then streams changes
from the log position recorded at the start, so nothing is missed. Incremental snapshots, triggered by a signal, read
tables in chunks while streaming continues, using the watermark approach from Netflix's DBLog design.</p>
<p><strong>Deletes.</strong> A delete produces a <code>d</code> event and then, by default
(<code>tombstones.on.delete=true</code>), a <strong>tombstone</strong>: same key, null value, so log compaction can
remove the key. Consumers must skip null values. In the lab, 13 records contain 2 deletes and 2 tombstones.</p>
<p><strong>Flattening.</strong> Many sinks want plain rows. Debezium's <code>ExtractNewRecordState</code> SMT
keeps <code>after</code>, and can add metadata such as <code>__op</code> and rewrite deletes into rows marked
<code>__deleted=true</code>.</p>''',
        'advanced': '''
<p><strong>Delivery is at least once.</strong> If a connector restarts, it resumes from the last committed source
offset and re-sends changes after it. Separately, people replay ranges on purpose: to repair a sink, rebuild a table
or backfill a new consumer. The apply logic must make both harmless.</p>
<p><strong>Guard by source position.</strong> Store the log position of the last change applied to each row, and
apply an event only if its position is greater. In SQL, a conditional upsert does it in one statement:</p>
<pre>INSERT ... ON CONFLICT (id) DO UPDATE SET ... WHERE excluded.src_lsn &gt; customers.src_lsn</pre>
<p>In the lab, a stream with a re-sent tail and a replayed older range (23 records) leaves the naive table wrong in two
ways: customer 1's limit rolls back from 6,000 to 4,000, and deleted customer 2 returns. The guarded apply applies
11 events, ignores 8 as old, and matches the source exactly. A randomised test replays random ranges 20 times and
always converges.</p>
<p><strong>Why soft deletes.</strong> If a delete removes the row, the row's position is lost too, and an older
replayed update can re-insert it. Keeping a deleted marker with the position (and purging later, once no replay can
reach that far back) closes that gap.</p>
<p><strong>History.</strong> The same events build SCD type 2: close the open version at the change's commit time and
open a new one; a delete closes without opening. Making the log position unique in the history table makes
re-application a no-op: applying the stream twice in the lab still gives 9 rows and 3 open versions, one per live
source row.</p>
<p><strong>Ordering scope.</strong> Order is guaranteed per key (one partition), not across tables or keys. A
transaction touching two tables produces events in two topics; if you need transaction boundaries, Debezium can emit
transaction metadata events, and consumers can buffer by transaction ID.</p>''',
        'architect': '''
<p><strong>Source impact.</strong> Log-based CDC holds a position on the source: in PostgreSQL, a replication slot.
If the connector stops, the database keeps write-ahead log for the slot and disk use grows until the connector
resumes or the slot is dropped. Monitor slot lag, cap it where your version allows
(<code>max_slot_wal_keep_size</code> in PostgreSQL 13 and later), and configure heartbeats so slots on quiet databases
still advance.</p>
<p><strong>Schema changes.</strong> DDL changes the event schema. Coordinate migrations with the registry rules from
the previous chapter: additive, nullable or defaulted columns first; drops after consumers stop using the column.</p>
<p><strong>Outbox pattern.</strong> For publishing domain events (not table rows), services write events to an outbox
table in the same transaction as their business change; Debezium captures the outbox and its event router SMT routes
each event to a topic. This gives atomic "update and publish" without distributed transactions.</p>
<p><strong>Target design.</strong> Each CDC-fed table should carry the source position and a deleted flag, and every
apply path (streaming, backfill, repair) should use the same guarded upsert. Reconcile row counts and checksums
between source and target on a schedule; CDC pipelines drift silently when someone bypasses the guard.</p>
<p><strong>Where Debezium runs.</strong> Kafka Connect is the common choice. Debezium Server sends changes to other
messaging systems, and the embedded engine runs inside a Java application; Flink CDC builds on Debezium's capture
code for Flink pipelines.</p>''',
    },
    'diagrams': [
        {
            'id': 'cdc-flow',
            'title': 'Log-based CDC end to end',
            'caption': 'Debezium reads the transaction log and writes one topic per table, keyed by primary key. The '
                       'apply step is where correctness is won or lost.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="cf-t cf-d" class="dg">
<title id="cf-t">CDC pipeline</title>
<desc id="cf-d">Application writes to the database. The database's write-ahead log is read by the Debezium connector through a replication slot. Debezium writes change events to a Kafka topic per table, keyed by primary key. A guarded apply writes to the target table, storing the source position per row.</desc>
<g class="dg-box"><rect x="10" y="50" width="100" height="56" rx="4"/><rect x="130" y="50" width="110" height="56" rx="4"/><rect x="260" y="50" width="110" height="56" rx="4"/><rect x="390" y="50" width="110" height="56" rx="4"/></g>
<rect class="dg-acc" x="520" y="50" width="110" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="74">database</text><text x="140" y="74">WAL / binlog</text><text x="270" y="74">Debezium</text><text x="400" y="74">Kafka topics</text><text x="530" y="74">guarded apply</text></g>
<g class="dg-mut"><text x="20" y="94">commits</text><text x="140" y="94">replication slot</text><text x="270" y="94">Kafka Connect</text><text x="400" y="94">keyed by PK</text><text x="530" y="94">src_lsn per row</text></g>
<g class="dg-line"><line x1="110" y1="78" x2="130" y2="78"/><line x1="240" y1="78" x2="260" y2="78"/><line x1="370" y1="78" x2="390" y2="78"/><line x1="500" y1="78" x2="520" y2="78"/></g>
<text class="dg-mut" x="10" y="150">If Debezium stops, the slot keeps the database's log: monitor slot lag on the source.</text>
</svg>''',
        },
        {
            'id': 'envelope',
            'title': 'A change event',
            'caption': 'The first update in the lab: customer 1 moves from silver to gold.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ev-t ev-d" class="dg">
<title id="ev-t">Debezium envelope</title>
<desc id="ev-d">Key: id 1. Value: before has tier silver and limit 1000; after has tier gold and limit 4000; op is u; source lsn is 1032; plus ts_ms.</desc>
<rect class="dg-box" x="10" y="20" width="140" height="40" rx="4"/>
<text class="dg-txt" x="20" y="45">key {"id": 1}</text>
<rect class="dg-box" x="170" y="20" width="460" height="160" rx="4"/>
<g class="dg-txt"><text x="185" y="45">before</text><text x="185" y="80">after</text><text x="185" y="115">op</text><text x="185" y="150">source</text></g>
<g class="dg-mut"><text x="260" y="45">tier silver, limit_gbp 1000</text><text x="260" y="115">u   (r, c, u, d)</text><text x="260" y="150">connector, db, table, lsn 1032, ts_ms</text></g>
<rect class="dg-acc" x="255" y="64" width="210" height="24" rx="3"/><text class="dg-txt" x="262" y="81">tier gold, limit_gbp 4000</text>
</svg>''',
        },
        {
            'id': 'replay',
            'title': 'Naive and guarded apply after a replay',
            'caption': 'From the lab: 23 records, including a re-sent tail and a replayed older range.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Replay results</title>
<desc id="rp-d">Naive upsert: customer 1 rolls back to limit 4000 instead of 6000, and deleted customer 2 reappears. Guarded upsert: applied 11 events, ignored 8 as old, target matches source.</desc>
<text class="dg-txt" x="10" y="35">naive upsert</text>
<rect class="dg-warn" x="140" y="18" width="490" height="54" rx="4"/>
<g class="dg-txt"><text x="152" y="40">id 1: limit 4000 (source 6000), an update rolled back</text><text x="152" y="62">id 2: present (deleted in source), the delete undone</text></g>
<text class="dg-txt" x="10" y="115">guarded upsert</text>
<rect class="dg-acc" x="140" y="98" width="490" height="34" rx="4"/>
<text class="dg-txt" x="152" y="120">11 applied, 8 ignored as old: matches the source</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Generate Debezium-style change events, apply them to a SQL table naively and with a source-position '
                'guard, replay events, and build SCD type 2 history.',
        'setup': '<p>Python 3.9 or later. SQLite is built into Python. No database server, Kafka or Debezium '
                 'needed.</p>',
        'steps': [
            '<strong>Read <code>events.py</code></strong> and find where the tombstone is added.',
            '<strong>Read <code>apply.py</code>:</strong> compare the two upserts; the guard is one <code>WHERE</code> '
            'clause.',
            '<strong>Run</strong> <code>python cdc_lab.py</code>.',
            '<strong>Section 3:</strong> trace which replayed event rolled customer 1 back and which brought customer '
            '2 back.',
            '<strong>Run the tests</strong>, including the randomised replay test: '
            '<code>python -m unittest test_cdc.py</code>.',
        ],
        'code': [
            {'title': 'events.py', 'lang': 'python', 'status': 'tested', 'file': 'cdc_apply/events.py'},
            {'title': 'apply.py', 'lang': 'python', 'status': 'tested', 'file': 'cdc_apply/apply.py'},
            {'title': 'cdc_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'cdc_apply/cdc_lab.py',
             'output': 'cdc_apply/cdc_lab'},
            {'title': 'test_cdc.py', 'lang': 'python', 'status': 'tested', 'file': 'cdc_apply/test_cdc.py'},
        ],
        'verify': '''<ul>
<li>13 records: 3 snapshot reads, 2 creates, 4 updates, 2 deletes, 2 tombstones.</li>
<li>Applied once, in order, both methods match the source (rows 1, 4, 5).</li>
<li>After the replay, naive: customer 1 at 4,000 instead of 6,000 and customer 2 present; guarded: matches, 11 applied
and 8 ignored.</li>
<li>History applied twice: 9 rows, 3 open versions.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a purge of soft-deleted rows older than a cut-off, and a test showing when it is safe.</li>
<li>Add a <code>t</code> (truncate) event.</li>
<li>Emit transaction metadata and apply two tables' changes per transaction.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-zombie-rows',
            'title': 'Deleted accounts reappear after a repair job',
            'industry': 'Banking',
            'kind': 'Data quality',
            'context': 'A CDC-fed account table in the lakehouse was repaired by replaying two days of change events.',
            'architecture': 'Debezium on PostgreSQL; sink applies upserts and hard deletes.',
            'volume': 'Illustrative: millions of change events per day.',
            'problem': 'Closed accounts reappeared and some balances were older than in the source.',
            'symptoms': '<ul><li>Reconciliation mismatches after the replay.</li></ul>',
            'impact': 'Incorrect regulatory report draft.',
            'investigation': '<ol><li>Compare mismatched rows\' last applied positions with the source.</li></ol>',
            'root_cause': 'The apply had no position guard, and hard deletes removed the information that would have '
                          'rejected older events.',
            'mitigation': 'Rebuild affected keys from a fresh snapshot.',
            'solution': 'Store the source position per row, guard upserts, use soft deletes with delayed purge, and '
                        'use the same apply for streaming and repair.',
            'steps': '<ol><li>Add columns.</li><li>Change the merge.</li><li>Replay tests in CI.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Guarded merge (lakehouse SQL)',
                     'src': '''MERGE INTO accounts t
USING changes s ON t.id = s.id
WHEN MATCHED AND s.src_lsn > t.src_lsn THEN
  UPDATE SET t.balance = s.balance, t.deleted = (s.op = 'd'), t.src_lsn = s.src_lsn
WHEN NOT MATCHED THEN
  INSERT (id, balance, deleted, src_lsn) VALUES (s.id, s.balance, s.op = 'd', s.src_lsn)'''},
            'alternatives': '<ul><li>Rebuild from snapshot plus stream for each repair.</li></ul>',
            'tradeoffs': 'Extra columns; deleted rows stored until purge.',
            'validation': 'Randomised replay tests converge.',
            'monitoring': 'Daily count and checksum reconciliation.',
            'interview': '"Every apply path compares source positions, so replays are harmless."',
        },
        {
            'id': 'sc-slot-growth',
            'title': 'A stopped connector fills the database disk',
            'industry': 'Retail',
            'kind': 'Incident',
            'context': 'A Debezium connector failed on a Friday and nobody noticed.',
            'architecture': 'PostgreSQL with a logical replication slot.',
            'volume': 'Illustrative.',
            'problem': 'The primary database\'s disk filled with retained WAL.',
            'symptoms': '<ul><li>Disk usage climbing; replication slot lag growing.</li></ul>',
            'impact': 'Risk of a production database outage.',
            'investigation': '<ol><li>Query pg_replication_slots for retained WAL.</li></ol>',
            'root_cause': 'The slot holds WAL until its consumer confirms progress.',
            'mitigation': 'Restart the connector; drop the slot as a last resort and re-snapshot.',
            'solution': 'Alert on connector task status and slot lag; set max_slot_wal_keep_size; heartbeats.',
            'steps': '<ol><li>Monitoring.</li><li>Limits.</li><li>Runbook.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Retained WAL per slot (PostgreSQL)',
                     'src': '''SELECT slot_name, active,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;'''},
            'alternatives': '<ul><li>Query-based extraction for low-value tables.</li></ul>',
            'tradeoffs': 'A WAL cap can invalidate the slot, needing a new snapshot.',
            'validation': 'Stop the connector in staging and watch alerts fire.',
            'monitoring': 'Slot lag, task status.',
            'interview': '"CDC has a footprint on the source; we monitor slot lag and cap it."',
        },
        {
            'id': 'sc-outbox',
            'title': 'Publishing order events reliably',
            'industry': 'E-commerce',
            'kind': 'Design',
            'context': 'An order service updated its database and then published to Kafka; some events were lost when '
                       'the service crashed between the two.',
            'architecture': 'Dual writes from application code.',
            'volume': 'Illustrative.',
            'problem': 'Database and topic disagreed.',
            'symptoms': '<ul><li>Orders without events, occasionally events without orders.</li></ul>',
            'impact': 'Downstream fulfilment missed orders.',
            'investigation': '<ol><li>Compare order IDs with event IDs.</li></ol>',
            'root_cause': 'Two writes with no shared transaction.',
            'mitigation': 'Reconciliation job.',
            'solution': 'Outbox: write the event to an outbox table in the same transaction; capture it with '
                        'Debezium and route it with the outbox event router.',
            'steps': '<ol><li>Create the outbox table.</li><li>Configure the router.</li><li>Remove dual writes.</li>'
                     '</ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Same transaction',
                     'src': '''BEGIN;
UPDATE orders SET status = 'PAID' WHERE id = 42;
INSERT INTO outbox (id, aggregate_type, aggregate_id, type, payload)
VALUES (gen_random_uuid(), 'order', '42', 'OrderPaid', '{"order_id": 42}');
COMMIT;'''},
            'alternatives': '<ul><li>Transactional messaging in a single system.</li></ul>',
            'tradeoffs': 'An extra table and connector.',
            'validation': 'Crash tests between steps.',
            'monitoring': 'Outbox lag.',
            'interview': '"The outbox makes update-and-publish one database transaction."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['cdc'], 'format': 'Conceptual',
         'q': 'Why does query-based CDC miss deletes?',
         'hint': 'What a query sees.', 'solution': 'A deleted row is gone, so a query for changed rows cannot return '
                                                   'it; log-based CDC sees the delete in the log.',
         'why': 'Deletes leave no row.', 'alternatives': 'Soft deletes in the source.',
         'mistakes': 'Relying on updated_at alone.', 'interview': 'Logs record deletes; tables do not.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['envelope'], 'format': 'Multiple choice',
         'q': 'What does op=r mean in a Debezium event?',
         'options': ['Replace', 'A read during a snapshot', 'Rollback', 'Retry'], 'answer': 1,
         'hint': 'Snapshot.', 'solution': 'A row read during the initial or incremental snapshot.',
         'why': 'Distinguishes existing rows from new inserts.', 'alternatives': 'None.',
         'mistakes': 'Treating r as an update.', 'interview': 'Snapshot read.', 'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['tombstone'], 'format': 'Conceptual',
         'q': 'Why does Debezium send a tombstone after a delete?',
         'hint': 'Compaction.', 'solution': 'A null-value record with the key lets log compaction remove that key '
                                            'from the topic.',
         'why': 'Compacted topics would otherwise keep the last value forever.', 'alternatives': 'Disable with '
                                                                                                 'tombstones.on.delete.',
         'mistakes': 'Consumers crashing on null values.', 'interview': 'For compaction.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['ordering'], 'format': 'Conceptual',
         'q': 'Why are CDC topics keyed by primary key?',
         'hint': 'Partitions.', 'solution': 'So every change to a row goes to the same partition and is consumed in '
                                            'order.',
         'why': 'Per-key order.', 'alternatives': 'None for correctness.', 'mistakes': 'Re-keying downstream.',
         'interview': 'Order per row.', 'related': ['real-time-cdc/kafka-architecture-internals']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['idempotency'], 'format': 'Scenario',
         'q': 'A connector restarts and re-sends 1,000 events. What makes the target safe?',
         'hint': 'Positions.', 'solution': 'Apply each event only if its source position is greater than the one '
                                           'stored for that row.',
         'why': 'At-least-once delivery.', 'alternatives': 'Rebuild from snapshot.', 'mistakes': 'Assuming '
                                                                                                'exactly-once.',
         'interview': 'Guard by source position.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['postgres'], 'format': 'Configuration',
         'q': 'Update events from PostgreSQL have only the key in before. How do you get the full row?',
         'hint': 'Replica identity.', 'solution': 'ALTER TABLE ... REPLICA IDENTITY FULL, which logs the whole old '
                                                  'row (more WAL).',
         'why': 'Default identity logs key columns only.', 'alternatives': 'Do without before.',
         'mistakes': 'Expecting before by default.', 'interview': 'REPLICA IDENTITY FULL.',
         'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['snapshot'], 'format': 'Conceptual',
         'q': 'How does a new connector avoid missing changes made during its snapshot?',
         'hint': 'Log position.', 'solution': 'It records the log position at the start, snapshots, then streams '
                                              'from that position; incremental snapshots interleave chunks with '
                                              'watermarks.',
         'why': 'Snapshot and stream must join without gaps.', 'alternatives': 'Lock tables (avoided).',
         'mistakes': 'Starting the stream after the snapshot finishes.', 'interview': 'Position first, then '
                                                                                     'snapshot.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['sql'], 'format': 'SQL',
         'q': 'Write a SQLite upsert that only applies newer source positions.',
         'hint': 'ON CONFLICT ... WHERE.',
         'solution': 'INSERT INTO customers (id, tier, src_lsn) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET '
                     'tier = excluded.tier, src_lsn = excluded.src_lsn WHERE excluded.src_lsn > customers.src_lsn',
         'output': 'Applying lsn 1040 then 1032 for the same id leaves the lsn 1040 values.',
         'why': 'One statement, atomic.', 'alternatives': 'MERGE with a matched condition.',
         'mistakes': 'Comparing ts_ms (processing time) instead of the source position.',
         'interview': 'Conditional upsert.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['deletes'], 'format': 'Debugging',
         'q': 'With a guarded upsert and hard deletes, a replay still brought back a deleted row. Why?',
         'hint': 'What the delete removed.', 'solution': 'The hard delete removed the row and its stored position, so '
                                                         'an older replayed update had nothing to compare against '
                                                         'and inserted it.',
         'why': 'The guard needs state.', 'alternatives': 'Soft delete, purge later.',
         'mistakes': 'Purging immediately.', 'interview': 'Keep the position after delete.', 'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['history'], 'format': 'Architecture design',
         'q': 'How do you build SCD type 2 from CDC events idempotently?',
         'hint': 'Unique position.', 'solution': 'For each new position: close the open version at the commit time, '
                                                 'open a new one unless it is a delete; a unique constraint on the '
                                                 'source position makes re-application a no-op.',
         'why': 'Replays must not duplicate history.', 'alternatives': 'Rebuild history from the full log.',
         'mistakes': 'Using processing time for validity.', 'interview': 'Commit time and unique position.',
         'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['transactions'], 'format': 'Scenario',
         'q': 'An order and its lines change in one transaction, but consumers see the order before its lines. '
              'How do you handle it?',
         'hint': 'Topics are independent.', 'solution': 'Use Debezium transaction metadata and buffer by transaction '
                                                         'ID until all events arrive, or design consumers to tolerate '
                                                         'temporary partial state.',
         'why': 'Order is per key, not per transaction.', 'alternatives': 'Outbox with an aggregate event.',
         'mistakes': 'Assuming cross-topic order.', 'interview': 'Transaction metadata or aggregates.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['ops'], 'format': 'Configuration',
         'q': 'How do you protect a PostgreSQL primary from a stalled CDC connector?',
         'hint': 'Slot.', 'solution': 'Monitor slot lag and connector status, set max_slot_wal_keep_size, use '
                                      'heartbeats, and have a runbook for re-snapshot if the slot is invalidated.',
         'why': 'Retained WAL fills disks.', 'alternatives': 'Read from a replica where supported.',
         'mistakes': 'No slot monitoring.', 'interview': 'Slot lag is a source-side risk.',
         'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design CDC from 40 PostgreSQL tables into a lakehouse with daily reconciliation.',
         'hint': 'Capture, apply, verify.', 'solution': 'Debezium per database with topic per table, registry with '
                                                        'BACKWARD_TRANSITIVE, guarded merges with soft deletes into '
                                                        'tables carrying src_lsn, history tables from the same '
                                                        'stream, daily counts and checksums against the source, slot '
                                                        'and lag monitoring, documented replay procedure.',
         'why': 'Capture is easy; correctness is in apply and verification.', 'alternatives': 'Managed CDC '
                                                                                             'services.',
         'mistakes': 'No reconciliation.', 'interview': 'Guarded apply plus reconciliation.',
         'related': ['real-time-cdc/kafka-connect-schema-registry']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'Log-based CDC or nightly extracts for a reporting table?',
         'hint': 'Freshness and deletes.', 'solution': 'Log-based CDC when freshness, deletes or intermediate changes '
                                                       'matter, or source load must be low; nightly extracts when a '
                                                       'daily snapshot is enough and operating CDC is not justified.',
         'why': 'CDC has operating costs.', 'alternatives': 'Database-native replication.',
         'mistakes': 'CDC for everything.', 'interview': 'Match freshness to need.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['outbox'], 'format': 'Open-ended',
         'q': 'When would you publish domain events through an outbox instead of exposing table-level CDC?',
         'hint': 'Contracts.', 'solution': 'When consumers need business events with a stable contract rather than '
                                           'the service\'s internal table structure; table CDC couples consumers to '
                                           'the schema, while an outbox lets the service own the event shape.',
         'why': 'Encapsulation.', 'alternatives': 'Table CDC for analytics replicas.',
         'mistakes': 'Letting many teams depend on internal tables.', 'interview': 'Outbox for contracts, table CDC '
                                                                                  'for replicas.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Applying without a position guard', 'why': 'Replays roll rows back.',
         'detect': 'Reconciliation mismatches after restarts.', 'instead': 'Guarded upsert.', 'caveat': 'None.'},
        {'title': 'Hard deletes in CDC targets', 'why': 'The guard loses its state.',
         'detect': 'Deleted rows reappear.', 'instead': 'Soft delete, purge later.',
         'caveat': 'Purge once replays cannot reach back.'},
        {'title': 'Ignoring tombstones', 'why': 'Null values crash consumers.', 'detect': 'Null pointer errors.',
         'instead': 'Skip null values explicitly.', 'caveat': 'None.'},
        {'title': 'Unmonitored replication slots', 'why': 'Source disk fills.', 'detect': 'Slot lag growth.',
         'instead': 'Alerts and caps.', 'caveat': 'Caps can force a re-snapshot.'},
    ],
    'decision': {
        'intro': 'CDC choices.',
        'rows': [
            ('Need deletes and every change', 'Log-based CDC', 'Reads the transaction log.'),
            ('Daily snapshot is enough', 'Batch extract', 'Simpler to operate.'),
            ('Replays and restarts', 'Guarded upsert with src_lsn', 'Idempotent.'),
            ('History needed', 'SCD2 from the same events', 'One source of truth.'),
            ('Publishing business events', 'Outbox pattern', 'Stable contracts, atomic.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Log-based CDC reads:', 'options': ['The transaction log', 'Tables every minute', 'Triggers only',
                                                      'Backups'],
             'answer': 0, 'explain': 'WAL or binlog.', 'topic': 'CDC'},
            {'q': 'A Debezium delete event has:', 'options': ['after = null', 'before = null', 'No key',
                                                              'op = u'],
             'answer': 0, 'explain': 'The row no longer exists.', 'topic': 'Envelope'},
            {'q': 'The guard compares:', 'options': ['Source log positions', 'Processing times', 'Row sizes',
                                                     'Partition numbers'],
             'answer': 0, 'explain': 'Commit order.', 'topic': 'Apply'},
            {'q': 'Soft deletes help because:', 'options': ['The row keeps its position for the guard',
                                                            'They are faster', 'They save space', 'They are required'],
             'answer': 0, 'explain': 'Older events are rejected.', 'topic': 'Deletes'},
            {'q': 'A stopped connector on PostgreSQL can:', 'options': ['Fill the source disk with WAL',
                                                                        'Drop tables', 'Lock tables', 'Nothing'],
             'answer': 0, 'explain': 'The slot retains WAL.', 'topic': 'Operations'},
            {'q': 'The outbox pattern gives:', 'options': ['Atomic update and publish', 'Faster queries',
                                                           'Schema-free events', 'No Kafka'],
             'answer': 0, 'explain': 'One transaction.', 'topic': 'Outbox'},
        ],
        'assignment': '<p>Add a purge of soft-deleted rows with a safety cut-off, and a truncate event, with tests. '
                      'Then write a runbook for replaying one day of CDC events into a target safely.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, tests 3, runbook 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Log-based CDC sees deletes and every change.', 'Envelope: before, after, source, op, ts_ms.',
                  'Delete = d event + tombstone.', 'At least once: guard by source position.',
                  'Soft deletes keep the guard working.', 'SCD2 from events, unique on position.',
                  'Monitor replication slots.'],
        'terms': [('CDC', 'Change data capture.'), ('LSN', 'PostgreSQL log sequence number.'),
                  ('Tombstone', 'Null-value record for compaction.'), ('Snapshot', 'Initial read of existing rows.'),
                  ('Outbox', 'Table of events written with business changes.')],
        'configs': [('snapshot.mode', 'initial (default)', 'Snapshot then stream'),
                    ('tombstones.on.delete', 'true (default)', 'Emit tombstones'),
                    ('topic.prefix', 'required', 'Topic name prefix (Debezium 2.x)'),
                    ('heartbeat.interval.ms', '0 (off)', 'Advance offsets on quiet databases'),
                    ('max_slot_wal_keep_size', '-1 (PostgreSQL default)', 'Cap retained WAL')],
        'practices': ['Guarded upserts everywhere.', 'Soft deletes.', 'Reconcile daily.', 'Monitor slots.'],
        'talking': ['Capture is configuration; apply is engineering.', 'Replays must be harmless.',
                    'CDC has a footprint on the source.'],
    },
    'references': [
        {'title': 'Debezium documentation: PostgreSQL connector',
         'url': 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html', 'version': 'stable',
         'note': 'Event format, snapshots, replica identity and slots.'},
        {'title': 'Debezium documentation: New record state extraction (ExtractNewRecordState)',
         'url': 'https://debezium.io/documentation/reference/stable/transformations/event-flattening.html',
         'version': 'stable', 'note': 'Flattening events and delete handling.'},
        {'title': 'Debezium documentation: Outbox event router',
         'url': 'https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html',
         'version': 'stable', 'note': 'The outbox pattern with Debezium.'},
        {'title': 'PostgreSQL documentation: Logical decoding',
         'url': 'https://www.postgresql.org/docs/current/logicaldecoding.html', 'version': 'current',
         'note': 'Replication slots and output plugins.'},
        {'title': 'DBLog: A watermark based change-data-capture framework (Andreakis, Papapanagiotou)',
         'url': 'https://arxiv.org/abs/2010.12597', 'version': '2020',
         'note': 'The chunked snapshot approach behind incremental snapshots.'},
        {'title': 'SQLite documentation: UPSERT',
         'url': 'https://www.sqlite.org/lang_upsert.html', 'version': 'current',
         'note': 'ON CONFLICT DO UPDATE with a WHERE clause, as used in the lab.'},
    ],
}
