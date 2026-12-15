"""Chapter: Storage engines and write-ahead logging (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/storage. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'storage-engines-wal',
    'title': 'Storage Engines: WAL, B-trees and LSM Trees',
    'description': 'How databases survive crashes with a write-ahead log, and how B-trees and LSM trees trade read, '
                   'write and space costs, in small models.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Behaviour of named databases as described in their documentation.',
    'lab_minutes': 40,
    'prerequisites': ['MVCC and isolation levels (this module). Basic file I/O.'],
    'objectives': [
        'Explain why a write-ahead log makes committed changes survive a crash.',
        'Describe redo recovery and why uncommitted changes are not replayed.',
        'Explain how a B-tree finds a row in a few page reads.',
        'Explain how an LSM tree turns random writes into sequential ones, and what compaction costs.',
        'Choose between B-tree and LSM engines for a workload.',
    ],
    'why': '<p>A Calder Mutual policy service acknowledged five updates, then its server lost power. Only three of the changed pages had reached the data file. Whether the other two survive depends on one design decision: was each change written to a log, and forced to disk, before the client heard "committed"?</p>'
           '<p>The lab answers that with a small model. Without a log, two acknowledged updates are lost. With a write-ahead log, recovery replays them and all five survive, while a change that never committed is not applied. The lab then builds a log-structured merge (LSM) tree, measures how many runs a read probes before and after compaction, and works out B-tree heights from a page-size model.</p>',
    'roles': ['Data Engineer', 'Database Engineer', 'Data Architect'],
    'outcomes': ['A clear model of crash recovery.', 'A way to compare B-tree and LSM engines.', 'Questions to ask about any storage system.'],
    'concepts': {
        'simple': ul(
            '<strong>Page</strong>: the fixed-size block a database reads and writes, often a few kilobytes.',
            '<strong>Buffer pool</strong>: pages cached in memory; changes are made there first.',
            '<strong>Write-ahead log (WAL)</strong>: an append-only file of changes, forced to disk before a commit is acknowledged.',
            '<strong>B-tree</strong>: a sorted tree of pages, updated in place.',
            '<strong>LSM tree</strong>: writes go to memory, then to sorted immutable files that are merged later.'),
        'intermediate': '''
<p><strong>Why log first.</strong> Writing every changed page to disk at commit would mean many random writes. Instead the database appends a small record to the log and forces the log to disk, then acknowledges the commit. Changed pages are written later, in the background. After a crash, recovery reads the log and <em>redoes</em> committed changes that had not reached the data files. In the lab, three of five pages were flushed before the crash; redo restores the other two.</p>
<p><strong>Only commits are replayed.</strong> The lab logs a change for policy_6 but crashes before its commit record. Recovery skips it. Real databases also handle the opposite case (an uncommitted change whose page was already flushed) with undo information or, in MVCC systems, by marking the transaction aborted so its versions are invisible.</p>
<p><strong>Checkpoints.</strong> The log cannot grow for ever. A checkpoint writes dirty pages and records a point from which recovery must start; older log can then be recycled or archived. The same log feeds replication and point-in-time recovery, and is what log-based CDC reads.</p>''',
        'advanced': '''
<p><strong>B-trees: few reads, rewritten pages.</strong> Each inner page holds hundreds of keys, so the tree is shallow. With the lab\'s model (4 KB pages, 100-byte rows, 400 keys per inner page) 100 million rows need a height of 4: about four page reads per lookup, and the upper levels usually sit in memory. The cost is on writes: changing one 100-byte row rewrites a 4,096-byte page (and logs the change), and random keys mean random page writes.</p>
<p><strong>LSM trees: sequential writes, more places to look.</strong> Writes go to an in-memory table; when full it is written as a sorted, immutable run. In the lab, 1,000 writes to 400 keys produce 10 runs holding 1,000 entries; a read probes 2.5 runs on average and up to 4. Compaction merges runs into one with 400 entries, so a read probes one run, but those 400 entries are written again: 1,400 entries written for 1,000 writes, a write amplification of 1.4 in this small case. Real engines compact repeatedly across levels, so the factor is larger.</p>
<p><strong>Three costs, pick two.</strong> Read amplification (places probed per read), write amplification (bytes written per byte changed) and space amplification (old versions kept until compaction) trade against each other. Bloom filters per run (next chapters) cut read cost by skipping runs that cannot hold a key.</p>''',
        'architect': '''
<p><strong>Which engine for which workload.</strong> B-tree engines (PostgreSQL, MySQL InnoDB, SQLite) suit read-heavy, mixed workloads with range scans and in-place updates. LSM engines (RocksDB, Cassandra, many time-series and key-value stores) suit write-heavy ingestion and append-mostly data, at the cost of compaction work and more variable read latency.</p>
<p><strong>Durability is a setting.</strong> Many systems let you relax when the log is forced: asynchronous commit, group commit or periodic sync. Each trades a window of acknowledged-but-lost writes for throughput. Know the setting before promising "no data loss", and match it to the replication settings from earlier chapters.</p>
<p><strong>Data engineering links.</strong> The WAL is the source for log-based CDC and for replicas. Lakehouse tables borrow the same ideas: an append-only commit log, immutable data files and compaction of small files. Bulk loads into a B-tree database are faster with indexes built after the load; bulk loads into an LSM store can often bypass the memory table with pre-sorted files.</p>
<p><strong>Watch for:</strong> log disks filling up when archiving or a replication slot stalls; compaction falling behind under sustained writes; checkpoints causing bursts of I/O.</p>''',
    },
    'diagrams': [
        {'id': 'wal', 'title': 'Write-ahead log and recovery',
         'caption': 'From the lab. The log is forced before the commit is acknowledged; pages follow later.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="wal-t wal-d" class="dg">
<title id="wal-t">Write-ahead logging</title>
<desc id="wal-d">A client update goes to the log on disk, which is forced, and to a page in memory. The commit is acknowledged after the log write. Pages reach the data file later. After a crash, recovery replays committed log records into the data file; uncommitted records are skipped.</desc>
<rect class="dg-box" x="10" y="80" width="110" height="50" rx="6"/>
<rect class="dg-acc" x="180" y="20" width="180" height="60" rx="6"/>
<rect class="dg-box" x="180" y="130" width="170" height="60" rx="6"/>
<rect class="dg-box" x="440" y="75" width="190" height="60" rx="6"/>
<g class="dg-line"><line x1="120" y1="95" x2="180" y2="55"/><line x1="120" y1="115" x2="180" y2="160"/><line x1="350" y1="160" x2="440" y2="120"/><line x1="360" y1="45" x2="440" y2="90"/></g>
<g class="dg-txt"><text x="22" y="110">update</text><text x="192" y="44">1. log forced to disk</text><text x="192" y="154">2. page in memory</text><text x="452" y="99">data file</text></g>
<g class="dg-mut"><text x="192" y="66">then "committed"</text><text x="192" y="176">written later</text><text x="452" y="121">redo after a crash</text>
<text x="392" y="50">recovery</text><text x="365" y="195">background</text></g></svg>'''},
        {'id': 'engines', 'title': 'B-tree and LSM tree',
         'caption': 'From the lab. B-trees update pages in place; LSM trees write new sorted runs and merge them.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="en-t en-d" class="dg">
<title id="en-t">B-tree compared with LSM tree</title>
<desc id="en-d">Left: a B-tree with a root, inner pages and leaf pages; a lookup reads one page per level, height 4 for 100 million rows in the model. Right: an LSM tree with a memory table flushed to sorted runs; 10 runs before compaction, 1 after; 1,400 entries written for 1,000 writes.</desc>
<rect class="dg-box" x="120" y="20" width="80" height="30" rx="4"/>
<rect class="dg-box" x="40" y="80" width="80" height="30" rx="4"/><rect class="dg-box" x="200" y="80" width="80" height="30" rx="4"/>
<rect class="dg-box" x="10" y="140" width="60" height="30" rx="4"/><rect class="dg-box" x="90" y="140" width="60" height="30" rx="4"/><rect class="dg-box" x="170" y="140" width="60" height="30" rx="4"/><rect class="dg-box" x="250" y="140" width="60" height="30" rx="4"/>
<g class="dg-line"><line x1="160" y1="50" x2="80" y2="80"/><line x1="160" y1="50" x2="240" y2="80"/><line x1="80" y1="110" x2="40" y2="140"/><line x1="80" y1="110" x2="120" y2="140"/><line x1="240" y1="110" x2="200" y2="140"/><line x1="240" y1="110" x2="280" y2="140"/></g>
<g class="dg-txt"><text x="146" y="40">root</text><text x="20" y="200">B-tree: update pages in place</text></g>
<rect class="dg-acc" x="360" y="20" width="120" height="34" rx="4"/>
<rect class="dg-box" x="360" y="80" width="70" height="26" rx="4"/><rect class="dg-box" x="440" y="80" width="70" height="26" rx="4"/><rect class="dg-box" x="520" y="80" width="70" height="26" rx="4"/>
<rect class="dg-warn" x="360" y="140" width="230" height="30" rx="4"/>
<g class="dg-line"><line x1="420" y1="54" x2="395" y2="80"/><line x1="475" y1="106" x2="475" y2="140"/></g>
<g class="dg-txt"><text x="372" y="42">memory table</text><text x="372" y="160">compaction: one merged run</text><text x="360" y="200">LSM: write runs, merge later</text></g>
<g class="dg-mut"><text x="370" y="98">run 3</text><text x="450" y="98">run 2</text><text x="530" y="98">run 1</text><text x="495" y="42">flush when full</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Crash a small database with and without a write-ahead log, then compare LSM and B-tree costs.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The models are for teaching: no real disk sync, and the B-tree numbers come from a stated page-size model.</p>',
        'steps': [
            '<strong>Read</strong> <code>wal.py</code>. Find where the commit record is written and where recovery decides what to redo.',
            '<strong>Run</strong> <code>python storage_lab.py</code>. Which updates are lost without the log, and why is policy_6 not applied with it?',
            '<strong>Change the crash point</strong> to 0 and to 5 flushed pages. What changes, with and without the log?',
            '<strong>Read</strong> <code>lsm.py</code>. Change the memory table limit to 50 and 200. How do runs, probes and write amplification change?',
            '<strong>Compact every 3 flushes</strong> instead of once at the end. Count total entries written.',
            '<strong>Recompute</strong> the B-tree heights with 8 KB pages and 200-byte rows.',
        ],
        'code': [
            tested('wal.py: log, crash and redo', 'storage/wal.py'),
            tested('lsm.py: memory table, runs and compaction', 'storage/lsm.py'),
            tested('storage_lab.py', 'storage/storage_lab.py', 'storage/storage_lab'),
            tested('test_storage.py', 'storage/test_storage.py'),
        ],
        'verify': ul('No WAL: policy_4 and policy_5 lost. With WAL: none lost; policy_6 not applied.', 'LSM: 10 runs, average 2.50 probes; after compaction 1 run, 400 entries; write amplification 1.4.', 'B-tree: heights 2, 3 and 4 for 10 thousand, 1 million and 100 million rows.'),
        'extend': ul('Add a checkpoint record and start recovery from it.', 'Add levelled compaction and measure write amplification across levels.'),
    },
    'scenarios': [
        {'id': 'sc-async', 'title': 'The commits that vanished after a power cut', 'industry': 'Insurance', 'kind': 'Durability setting', 'context': 'A policy database had been tuned for throughput.', 'architecture': 'PostgreSQL with synchronous_commit turned off.', 'volume': 'Illustrative.',
         'problem': 'After a power cut, the last few acknowledged updates were missing.', 'symptoms': ul('Clients held confirmations for changes not in the database.'), 'impact': 'Customer complaints and manual repair.',
         'investigation': ol('Checked durability settings.', 'Compared client logs with the database.'), 'root_cause': 'Asynchronous commit acknowledges before the log is flushed.', 'mitigation': 'Replayed changes from client logs.',
         'solution': 'Synchronous commit for policy changes; asynchronous only for a low-value telemetry table, set per transaction.',
         'steps': ol('Inventory durability settings.', 'Set per workload.', 'Document the loss window.'), 'code': snippet('Per-transaction durability (PostgreSQL)', '''-- policy changes: wait for the log flush
SET synchronous_commit = on;
-- telemetry session only: accept a small loss window
SET synchronous_commit = off;'''),
         'alternatives': ul('Group commit for throughput without loss.'), 'tradeoffs': 'Some latency on important writes.', 'validation': 'Crash test in staging.', 'monitoring': 'Setting drift checks.',
         'interview': '"Durability is a setting; read it before promising it."'},
        {'id': 'sc-compaction', 'title': 'Reads slowing during ingestion', 'industry': 'Telematics', 'kind': 'Compaction backlog', 'context': 'Vehicle events were written to an LSM-based store.', 'architecture': 'Cassandra-style wide-column store.', 'volume': 'Illustrative.',
         'problem': 'Read latency climbed during heavy ingestion.', 'symptoms': ul('Many files per partition.', 'Pending compactions growing.'), 'impact': 'Slow dashboards.',
         'investigation': ol('Read compaction metrics.'), 'root_cause': 'Compaction could not keep up, so reads probed many runs.', 'mitigation': 'Throttled a backfill.',
         'solution': 'A compaction strategy suited to time-series data, more compaction throughput, and backfills scheduled off-peak.',
         'steps': ol('Match compaction strategy to data shape.', 'Budget I/O for compaction.', 'Schedule backfills.'), 'code': snippet('Run count as a health metric', '''alert when files_per_read_p99 > target
  or pending_compactions rising for 30 minutes''', 'text'),
         'alternatives': ul('Larger memory tables.'), 'tradeoffs': 'Compaction uses disk bandwidth.', 'validation': 'Read latency stable during load.', 'monitoring': 'Pending compactions, files per read.',
         'interview': '"LSM writes are cheap now and paid for later."'},
        {'id': 'sc-walfull', 'title': 'The disk filled with log', 'industry': 'Retail', 'kind': 'Log retention', 'context': 'A CDC connector read from a database replication slot.', 'architecture': 'PostgreSQL logical replication to a CDC pipeline.', 'volume': 'Illustrative.',
         'problem': 'The database disk filled and writes stopped.', 'symptoms': ul('Log directory growing.', 'CDC connector stopped days ago.'), 'impact': 'Checkout outage.',
         'investigation': ol('Found an inactive replication slot holding old log.'), 'root_cause': 'The slot kept log for a consumer that had stopped.', 'mitigation': 'Restarted the connector.',
         'solution': 'Alerts on retained log per slot, a cap on retained log, and a runbook for stalled consumers.',
         'steps': ol('Monitor slots.', 'Cap retention.', 'Runbook.'), 'code': snippet('Retained log per slot (PostgreSQL)', '''SELECT slot_name, active,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;'''),
         'alternatives': ul('Query-based extraction.'), 'tradeoffs': 'A capped slot may need re-snapshotting.', 'validation': 'Stopped-consumer drill.', 'monitoring': 'Retained log size.',
         'interview': '"A stalled CDC reader can fill the primary\'s disk."'},
    ],
    'questions': [
        Q(1, 'E', 'wal', 'Conceptual', 'What is a write-ahead log?', 'Log first.', 'An append-only file where each change is recorded and forced to disk before the commit is acknowledged, so committed changes can be redone after a crash.', 'Durability without writing every page at commit.', 'Shadow paging.', 'Thinking data pages are written at commit.', 'Log first, pages later.'),
        Q(2, 'E', 'redo', 'Multiple choice', 'After a crash, which log records does redo apply?', 'Committed.', 'Changes from transactions whose commit record is in the log.', 'Uncommitted changes must not appear.', 'None.', 'Replaying everything.', 'Commits only.', '#lab',
          options=['Changes from committed transactions', 'All changes in the log', 'Only the last change', 'Changes already in data pages'], answer=0),
        Q(3, 'E', 'btree', 'Conceptual', 'Why does a B-tree need only a few page reads per lookup?', 'Fan-out.', 'Each inner page holds hundreds of keys, so the tree is shallow: in the lab\'s model 100 million rows need height 4.', 'High fan-out.', 'Hash indexes.', 'Thinking a lookup scans the table.', 'Wide pages, shallow tree.'),
        Q(4, 'E', 'lsm', 'Conceptual', 'How does an LSM tree handle writes?', 'Memory first.', 'Writes go to an in-memory table; when full it is flushed as a sorted immutable run; runs are merged later by compaction.', 'Sequential writes.', 'In-place updates.', 'Forgetting compaction.', 'Buffer, flush, merge.'),
        Q(5, 'I', 'sql', 'SQL', 'Table runs(run_no, k, v), where a higher run_no is newer. Return the current value of each key, as an LSM read would.', 'Newest wins.', 'SELECT k, v\nFROM (\n  SELECT k, v, ROW_NUMBER() OVER (PARTITION BY k ORDER BY run_no DESC) AS rn\n  FROM runs\n) AS t\nWHERE rn = 1\nORDER BY k;', 'Same rule as compaction.', 'GROUP BY with MAX(run_no) and a join.', 'Taking any value.', 'Newest run wins.', '#lab',
          output='With rows (1,a,old), (2,a,new), (1,b,only): a=new, b=only.'),
        Q(6, 'I', 'coding', 'Coding', 'Write redo(log) returning a dict of key to value. log is a list of tuples (\'update\', txn, key, value) or (\'commit\', txn). Apply only committed transactions, in log order.', 'Two passes.', "def redo(log):\n    done = {r[1] for r in log if r[0] == 'commit'}\n    pages = {}\n    for r in log:\n        if r[0] == 'update' and r[1] in done:\n            pages[r[2]] = r[3]\n    return pages", 'Find commits, then replay.', 'Undo pass for flushed uncommitted pages.', 'Applying uncommitted updates.', 'Commits first, then replay.', '#lab',
          output="Log: update 1 a=1, commit 1, update 2 b=2 (no commit), update 3 a=3, commit 3 gives {'a': 3}."),
        Q(7, 'I', 'checkpoint', 'Conceptual', 'What does a checkpoint do?', 'Bound recovery.', 'Writes dirty pages to disk and records a point in the log from which recovery must start, so older log can be recycled or archived and recovery is shorter.', 'Limits replay time and log size.', 'Continuous background writing.', 'Thinking checkpoints are backups.', 'Bounds recovery.', '#concepts'),
        Q(8, 'I', 'amp', 'Conceptual', 'Define read, write and space amplification.', 'Three costs.', 'Read: places probed per read. Write: bytes written to disk per byte changed. Space: bytes stored per byte of live data. Engines trade them against each other.', 'Framework for comparing engines.', 'Benchmarks on your workload.', 'Comparing engines on one number.', 'Three costs, pick two.', '#concepts'),
        Q(9, 'A', 'choose', 'Technology selection', 'Choose an engine type for: a claims system with mixed reads and updates; a telemetry store ingesting events all day.', 'Workload.', 'Claims: a B-tree relational database for range scans, updates and constraints. Telemetry: an LSM store for sequential, write-heavy ingestion, with compaction tuned for time-series data.', 'Engine suits workload.', 'One engine for both.', 'Choosing by popularity.', 'Write-heavy leans LSM.', '#concepts'),
        Q(10, 'A', 'async', 'Scenario', 'Is asynchronous commit ever acceptable?', 'Loss window.', 'Yes, for data where losing the last moments of acknowledged writes after a crash is acceptable (telemetry, caches), if documented. Not for money or policies.', 'Throughput for a small loss window.', 'Group commit.', 'Turning it off globally for speed.', 'Per workload, documented.', '#scenarios'),
        Q(11, 'A', 'cdc', 'Scenario', 'Why can a stopped CDC consumer fill the database disk?', 'Retention.', 'The replication slot keeps log until the consumer confirms it; if the consumer stops, log accumulates until the disk fills.', 'Log retained for readers.', 'Cap retention and re-snapshot.', 'Not monitoring slots.', 'Watch retained log.', '#scenarios'),
        Q(12, 'A', 'bulk', 'Scenario', 'How should you bulk load 500 million rows into a B-tree database?', 'Indexes after.', 'Load into a table without secondary indexes (or with them dropped), using the bulk path, then build indexes once; analyse statistics afterwards.', 'Building indexes once is cheaper than maintaining them row by row.', 'Partition and load in parallel.', 'Row-by-row inserts with all indexes.', 'Load, then index.', '#concepts'),
        Q(13, 'X', 'lakehouse', 'Open-ended', 'Map WAL, LSM and compaction ideas onto a lakehouse table format.', 'Same shapes.', 'The transaction log is the commit log; each commit adds immutable data files (like runs); reads merge files using the log; small-file compaction and clustering rewrite files (like compaction, with write amplification); vacuum removes old files (space amplification).', 'Same trade-offs at file scale.', 'Merge-on-read and copy-on-write.', 'Ignoring compaction cost.', 'Log, immutable files, compaction.', '#concepts'),
        Q(14, 'X', 'torn', 'Open-ended', 'What is a torn page, and how do databases protect against it?', 'Partial write.', 'A crash mid-way through writing a page can leave part old, part new. Databases protect with full page images in the log after a checkpoint, doublewrite buffers, or page checksums that detect the damage.', 'Pages are larger than atomic disk writes.', 'Copy-on-write storage.', 'Assuming page writes are atomic.', 'Log full pages or double-write.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design durability for a claims ingestion service: what must happen before you acknowledge a claim?', 'Log and replicas.', 'The claim is written in a transaction whose log is flushed locally and acknowledged by at least one synchronous replica (or a majority), then the client is told. Document the remaining loss window (none for single failures) and test with crash drills.', 'Acknowledge only what survives a failure.', 'Write to a durable log service first.', 'Acknowledging from memory.', 'Durable before acknowledged.', '#concepts'),
    ],
    'mistakes': [
        M('Promising no data loss without checking settings', 'Defaults assumed.', 'Lost acknowledged writes.', 'Read and set durability per workload.', 'None.'),
        M('Ignoring compaction', 'Writes look fast.', 'Rising read latency.', 'Monitor and budget compaction.', 'Small datasets.'),
        M('Unmonitored replication slots', 'CDC set and forgotten.', 'Full disks.', 'Alert on retained log.', 'None.'),
        M('Loading with all indexes in place', 'Simple.', 'Slow loads.', 'Index after bulk load.', 'Small loads.')],
    'decision': {'intro': 'Which storage choice for which need?', 'rows': [
        ('Mixed reads and updates, range scans', 'B-tree engine', 'Few reads per lookup.'),
        ('Write-heavy ingestion', 'LSM engine', 'Sequential writes.'),
        ('Money and policies', 'Synchronous commit', 'No acknowledged loss.'),
        ('Low-value telemetry', 'Asynchronous commit, documented', 'Throughput.'),
        ('Large one-off load', 'Bulk path, index after', 'Faster load.')]},
    'assessment': {
        'quiz': [
            Z('NoWAL', 'Without a log, how many acknowledged updates were lost in the lab?', ['2', '0', '3', '5'], 'policy_4 and policy_5.'),
            Z('P6', 'Why was policy_6 not applied after recovery?', ['It had no commit record', 'Its page was flushed', 'It was too large', 'The log was full'], 'Only commits are redone.'),
            Z('Runs', 'Average runs probed per read before compaction?', ['2.50', '1.00', '4.00', '10.00'], 'From the lab.'),
            Z('WA', 'Write amplification in the lab after one compaction?', ['1.4', '1.0', '2.5', '4.0'], '1,400 entries for 1,000 writes.'),
            Z('Height', 'Model B-tree height for 100 million rows?', ['4', '2', '8', '27'], 'Shallow tree.'),
            Z('Slot', 'What can a stopped CDC consumer cause?', ['A full disk from retained log', 'Dirty reads', 'Lost commits', 'Faster checkpoints'], 'Log is kept for it.')],
        'assignment': '<p>For a database you use, find its durability settings (log flush, synchronous replication), its storage engine type and its checkpoint settings. Write a one-page note: what a crash can lose, how recovery works, and one change you would make, with the lab model extended to demonstrate it.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: settings 3, loss analysis 4, change and demonstration 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Log first, pages later; redo commits after a crash.', 'Checkpoints bound recovery and log size.', 'B-trees: shallow, in-place updates.', 'LSM: sequential writes, compaction later.', 'Read, write and space amplification trade off.'],
        'terms': [('WAL', 'Write-ahead log.'), ('Redo', 'Reapplying committed changes from the log.'), ('Checkpoint', 'A recovery start point after flushing pages.'), ('Memtable', 'The in-memory table of an LSM tree.'), ('Compaction', 'Merging runs into fewer runs.')],
        'configs': [('synchronous_commit', 'PostgreSQL', 'When commit waits for the log'), ('checkpoint_timeout', 'PostgreSQL', 'How often checkpoints run'), ('max_slot_wal_keep_size', 'PostgreSQL', 'Cap log kept for slots')],
        'practices': ['Know your durability settings.', 'Monitor compaction and slots.', 'Index after bulk loads.'],
        'talking': ['Durability is a setting; read it before promising it.', 'LSM writes are cheap now and paid for later.', 'A stalled CDC reader can fill the primary\'s disk.']},
    'references': [
        {'title': 'PostgreSQL: write-ahead logging', 'url': 'https://www.postgresql.org/docs/current/wal-intro.html', 'version': 'current', 'note': 'Why the log is written first.'},
        {'title': 'PostgreSQL: B-tree indexes', 'url': 'https://www.postgresql.org/docs/current/btree.html', 'version': 'current', 'note': 'B-tree implementation notes.'},
        {'title': 'SQLite: write-ahead logging', 'url': 'https://www.sqlite.org/wal.html', 'version': 'current', 'note': 'WAL mode and checkpoints.'},
        {'title': 'RocksDB overview', 'url': 'https://github.com/facebook/rocksdb/wiki/RocksDB-Overview', 'version': 'current', 'note': 'An LSM engine: memtables, files and compaction.'},
        {'title': 'Apache Cassandra: storage engine', 'url': 'https://cassandra.apache.org/doc/latest/cassandra/architecture/storage-engine.html', 'version': 'current', 'note': 'Commit log, memtables and SSTables.'}],
}
