"""Chapter: Design problems: 5 TB and 10 TB a day (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/design_10tb. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'design-5tb-10tb',
    'title': 'Design Problems: 5 TB and 10 TB a Day',
    'description': 'What changes at 5 to 10 TB a day: file layout and pruning, incremental processing with late data, '
                   'shuffle joins and skew, and backfill time.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Compression, late arrival, key skew and throughput are labelled assumptions.',
    'lab_minutes': 45,
    'prerequisites': ['Design problems: 100 GB and 1 TB a day (this module).', 'Spark joins, shuffle and skew (Module 8).'],
    'objectives': [
        'Plan files and partitions at 5 to 10 TB a day and estimate what a typical query scans.',
        'Replace full recomputation with incremental processing that handles late data.',
        'Choose broadcast or shuffle joins and size the fix for a hot key.',
        'Estimate backfill time and design so backfills are rare and bounded.',
        'Present a 10 TB-a-day design with its scale-specific decisions.',
    ],
    'why': '<p>At 1 TB a day most designs work if the engine is sized right. At 10 TB a day the same design fails in new ways: a gold job that rebuilt two years of history every night would read 1,825,000 GB a day; a join with a 50 GB dimension put one customer\'s 125 GB in a single task; and a two-year backfill on the regular cluster would take 456 hours.</p>'
           '<p>The lab works through these numbers for 5 and 10 TB a day. Layout: 5,000 files a day at 512 MB, and a query for one day of one region scans 2,500 GB if partitioned by date alone, 156 GB with clustering by region, and 125 GB with region in the partition (at 250 files per partition). Processing: new rows merged into gold read 730 times less than full recomputation. Joins: broadcast under a practical 1 GB limit, otherwise a 10,200-partition shuffle where a key with 5% of rows needs about 500 salt buckets. Backfill: 456, 114 or 46 hours on 50, 200 or 500 nodes.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['Scale-specific design checks.', 'An incremental processing pattern.', 'Backfill and skew plans.'],
    'concepts': {
        'simple': ul(
            '<strong>Partition pruning</strong>: skipping whole folders of files that a query\'s filter rules out.',
            '<strong>Clustering</strong>: arranging rows within files so a filter can skip most files, without more partitions.',
            '<strong>Incremental processing</strong>: processing only what changed since the last run.',
            '<strong>Shuffle</strong>: moving rows across the network so rows with the same key meet; the expensive part of large joins.',
            '<strong>Skew</strong>: a few keys with far more rows than the rest.'),
        'intermediate': '''
<p><strong>Layout.</strong> At 10 TB a day and 4× compression, 2,500 GB of files land daily: 5,000 files at 512 MB, 3.65 million over two years. Partition by date so most queries read a day, not the whole table. For a second filter such as region, clustering (Z-order, liquid clustering, sort order) cuts a day\'s 2,500 GB to about 156 GB in the lab, close to the 125 GB of a date and region partition, without multiplying partitions. Add region to the partition only when partitions stay large: at 10 TB a day each date and region partition still has 250 files.</p>
<p><strong>Incremental, not full.</strong> Recomputing gold from all history reads 1,825,000 GB a day. Reprocessing the partitions that can still receive late rows (today plus seven days back) reads 20,000 GB. Processing only the day\'s new rows and merging their effects into gold reads 2,500 GB, 730 times less. The last needs aggregates that can be updated (sums, counts) or recomputed per affected key, and a record of applied batches so a rerun does not add the same rows twice.</p>
<p><strong>Late data drives the design.</strong> In the lab 90% of events arrive on time, 9% up to a day late and 1% up to seven days late. The lateness window decides which partitions stay open, how long state is kept, and when a day is declared final.</p>''',
        'advanced': '''
<p><strong>Joins.</strong> A dimension under a practical broadcast limit is copied to every executor and the fact table is never shuffled. Spark refuses to broadcast above 8 GB, but the practical limit is set by executor memory and is usually much lower; the lab assumes 1 GB. A 50 GB dimension forces a shuffle of 2,550 GB into about 10,200 partitions of 256 MB.</p>
<p><strong>Skew.</strong> If one key holds 5% of 2,500 GB, its task gets 125 GB while others get 256 MB: one task runs for hours while the stage waits. Fixes: adaptive skew join handling (Spark AQE splits skewed partitions), salting the hot key into many buckets (about 500 in the lab to reach the typical task size) with the dimension row replicated to each, or handling hot keys in a separate path.</p>
<p><strong>Backfills.</strong> Reprocessing two years at 10 TB a day from compressed bronze takes 456 hours on 50 nodes at 80 GB per node-hour, 114 on 200 and 46 on 500. Design so backfills are rare (versioned logic, incremental corrections), bounded (by date range and by table), and run on separate capped compute so daily work keeps its objectives.</p>''',
        'architect': '''
<p><strong>Scale-specific decisions to record.</strong> Partition and clustering keys with expected scan sizes; target file size and compaction schedule; lateness window and when days are final; incremental strategy per gold table; join strategies for the largest joins with skew handling; backfill method and capacity; metadata growth (millions of files) and table maintenance.</p>
<p><strong>Metadata is load.</strong> Millions of files mean large table logs and manifests, longer planning and more storage requests. Schedule checkpointing, manifest rewrites and file cleanup as first-class jobs, and watch planning time.</p>
<p><strong>Cost of reading is the cost of the platform.</strong> At this scale, every unpruned query and every full recompute is expensive. Report bytes scanned per query and per job, and make it a review item.</p>
<p><strong>Test at scale before launch.</strong> Generate or replay a few days at full volume with realistic skew and lateness. Small tests hide skew and file-count problems.</p>''',
    },
    'diagrams': [
        {'id': 'scan', 'title': 'GB scanned for one day of one region at 10 TB a day',
         'caption': 'From the lab. Partitioning by date gives most of the gain; clustering gets close to a second partition key without multiplying partitions.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="sc-t sc-d" class="dg">
<title id="sc-t">Scan size by layout</title>
<desc id="sc-d">Partitioned by date: 2,500 GB. By date and clustered by region: about 156 GB. By date and region: 125 GB. Without partitioning: 1,825,000 GB, off the scale.</desc>
<g class="dg-mut"><text x="10" y="32">no partitioning</text><text x="10" y="72">by date</text><text x="10" y="112">date + clustered region</text><text x="10" y="152">date + region partitions</text></g>
<rect class="dg-warn" x="190" y="20" width="440" height="18" rx="2"/><rect class="dg-box" x="190" y="60" width="300" height="18" rx="2"/><rect class="dg-acc" x="190" y="100" width="19" height="18" rx="2"/><rect class="dg-acc" x="190" y="140" width="15" height="18" rx="2"/>
<g class="dg-txt"><text x="420" y="34">1,825,000 GB (off scale)</text><text x="500" y="74">2,500 GB</text><text x="218" y="114">156 GB</text><text x="214" y="154">125 GB</text></g></svg>'''},
        {'id': 'incr', 'title': 'Daily gold job: GB read at 10 TB a day',
         'caption': 'From the lab, with 90% on time, 9% up to a day late and 1% up to seven days late.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ic-t ic-d" class="dg">
<title id="ic-t">Full against incremental</title>
<desc id="ic-d">Full recomputation reads 1,825,000 GB a day. Reprocessing the eight partitions that can receive late rows reads 20,000 GB. Processing only new rows and merging into gold reads 2,500 GB.</desc>
<g class="dg-mut"><text x="10" y="32">full recompute</text><text x="10" y="72">touched partitions</text><text x="10" y="112">new rows, merged</text></g>
<rect class="dg-warn" x="170" y="20" width="450" height="18" rx="2"/><rect class="dg-box" x="170" y="60" width="40" height="18" rx="2"/><rect class="dg-acc" x="170" y="100" width="6" height="18" rx="2"/>
<g class="dg-txt"><text x="450" y="34">1,825,000 GB</text><text x="218" y="74">20,000 GB (91× less)</text><text x="184" y="114">2,500 GB (730× less)</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Calculate layout, incremental processing, join and backfill numbers for 5 and 10 TB a day, and use them to make design decisions.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Compression, lateness, skew, broadcast limit and throughput are assumptions; measure yours.</p>',
        'steps': [
            '<strong>Read</strong> <code>scale.py</code>. Which inputs would you measure first on a real platform?',
            '<strong>Run</strong> <code>python scale_lab.py</code>. Recompute files per day at 10 TB by hand.',
            '<strong>Change</strong> the file size to 128 MB. What happens to files over retention, and why does it matter?',
            '<strong>Change</strong> the lateness window to 30 days. How does the touched-partition strategy compare now?',
            '<strong>Change</strong> the top key share to 20%. How many salt buckets, and what else would you consider?',
            '<strong>Write</strong> the scale-specific decisions for a 10 TB-a-day table: partitioning, clustering, file size, lateness, incremental strategy, join plan, backfill plan.',
        ],
        'code': [
            tested('scale.py: layout, recompute, joins, backfill', 'design_10tb/scale.py'),
            tested('scale_lab.py', 'design_10tb/scale_lab.py', 'design_10tb/scale_lab'),
            tested('test_scale.py', 'design_10tb/test_scale.py'),
        ],
        'verify': ul('10 TB/day: 5,000 files a day; 125 GB for one date and region.', 'Full 1,825,000 GB; touched partitions 20,000 GB; new rows 2,500 GB.', '50 GB dimension: shuffle of 2,550 GB in 10,200 partitions; hot key 125 GB; 500 salt buckets.', 'Backfill 456.2, 114.1 and 45.6 hours.'),
        'extend': ul('Add storage request counts per query from file counts.', 'Model compaction cost per day.'),
    },
    'scenarios': [
        {'id': 'sc-recompute', 'title': 'The nightly job that grew every night', 'industry': 'Telematics', 'kind': 'Full recomputation', 'context': 'A gold table was rebuilt from all history nightly.', 'architecture': 'Batch job over a growing silver table.', 'volume': '10 TB/day (assumed).',
         'problem': 'Run time and cost grew daily and the job missed its window.', 'symptoms': ul('Bytes read rising linearly.', 'Job duration past the SLA.'), 'impact': 'Late reports.',
         'investigation': ol('Measured bytes read per run.', 'Measured lateness distribution.'), 'root_cause': 'Full recomputation over all history.', 'mitigation': 'Rebuilt only the last 30 days.',
         'solution': 'New rows processed and merged into gold by key; days closed after a seven-day lateness window; full rebuilds only for logic changes, as bounded backfills.',
         'steps': ol('Measure lateness.', 'Merge new rows.', 'Close days.'), 'code': snippet('Merge a day of arrivals into gold (illustrative)', '''MERGE INTO gold.daily_vehicle AS g
USING (SELECT event_date, vehicle_id, SUM(km) AS km, COUNT(*) AS trips
       FROM silver.trips WHERE ingest_date = :today
       GROUP BY event_date, vehicle_id) AS n
ON g.event_date = n.event_date AND g.vehicle_id = n.vehicle_id
WHEN MATCHED THEN UPDATE SET km = g.km + n.km, trips = g.trips + n.trips
WHEN NOT MATCHED THEN INSERT *;'''),
         'alternatives': ul('Reprocess touched partitions only.'), 'tradeoffs': 'Additive merges double-count if a day is rerun, so each ingest batch is recorded in a control table and skipped once applied; corrections and deletes need their own handling.', 'validation': 'Reconcile gold against a full recompute weekly on a sample.', 'monitoring': 'Bytes read per run.',
         'interview': '"At 10 TB a day, every full recompute is a design bug."'},
        {'id': 'sc-skew', 'title': 'One customer, one task, four hours', 'industry': 'Payments', 'kind': 'Skew', 'context': 'A daily join of transactions to merchants.', 'architecture': 'Spark shuffle join.', 'volume': '2.5 TB compressed facts a day.',
         'problem': 'One task ran four hours while thousands finished in minutes.', 'symptoms': ul('One straggler task.', 'Spill to disk.'), 'impact': 'Missed SLA.',
         'investigation': ol('Counted rows per join key.'), 'root_cause': 'A marketplace merchant had 5% of rows.', 'mitigation': 'Enabled adaptive skew join handling.',
         'solution': 'Adaptive skew handling plus salting for known hot keys; hot-key report in monitoring.',
         'steps': ol('Find hot keys.', 'Split them.', 'Monitor task sizes.'), 'code': snippet('Salting a hot key (illustrative PySpark)', '''from pyspark.sql import functions as F
N = 500
facts = facts.withColumn("salt", F.when(F.col("merchant_id") == HOT, F.floor(F.rand() * N)).otherwise(0))
dim = dim.withColumn("salt", F.explode(F.when(F.col("merchant_id") == HOT, F.sequence(F.lit(0), F.lit(N - 1)))
                                       .otherwise(F.array(F.lit(0)))))
joined = facts.join(dim, ["merchant_id", "salt"])''', 'python', 'untested'),
         'alternatives': ul('Separate path for hot keys.'), 'tradeoffs': 'Salting replicates dimension rows.', 'validation': 'Max task time near median.', 'monitoring': 'Task size distribution.',
         'interview': '"Skew is a data property; find hot keys before they find you."'},
        {'id': 'sc-backfill', 'title': 'A backfill that took three weeks', 'industry': 'Insurance', 'kind': 'Backfill', 'context': 'A logic change required two years of reprocessing.', 'architecture': 'Shared production cluster.', 'volume': '10 TB/day (assumed).',
         'problem': 'The backfill ran for weeks and slowed daily jobs.', 'symptoms': ul('Daily SLAs missed during the backfill.'), 'impact': 'Three weeks of degraded service.',
         'investigation': ol('Estimated hours from bytes and throughput.'), 'root_cause': 'No backfill capacity plan; shared compute.', 'mitigation': 'Paused and rescheduled.',
         'solution': 'Backfills run on separate capped compute, by date ranges newest first, with versioned outputs swapped in when complete.',
         'steps': ol('Estimate hours.', 'Separate compute.', 'Swap versions.'), 'code': snippet('Estimate', '''hours = daily_tb * 1000 / compression * days / (gb_per_node_h * nodes)
# 10 TB/day, 730 days, 4x, 80 GB/node-h: 456 h on 50 nodes, 46 h on 500''', 'python'),
         'alternatives': ul('Only backfill what consumers need.'), 'tradeoffs': 'Separate compute cost.', 'validation': 'Daily objectives during backfill.', 'monitoring': 'Backfill progress per date range.',
         'interview': '"Know your backfill hours before you need them."'},
    ],
    'questions': [
        Q(1, 'E', 'prune', 'Conceptual', 'What is partition pruning?', 'Skipping.', 'Skipping partitions a query\'s filter rules out, so only matching folders are read.', 'Scan less.', 'Clustering and statistics.', 'Partitioning on unused columns.', 'Filter skips folders.'),
        Q(2, 'E', 'files', 'Multiple choice', 'How many 512 MB files a day at 10 TB/day with 4× compression?', 'Divide.', 'About 5,000.', '2,500 GB ÷ 0.5 GB.', 'Larger files.', 'Forgetting compression.', 'Compressed ÷ size.', '#lab',
          options=['About 5,000', 'About 20,000', 'About 500', 'About 2,500'], answer=0),
        Q(3, 'E', 'incr', 'Conceptual', 'Why is full recomputation a problem at 10 TB a day?', 'Growth.', 'It reads all history every run: 1,825,000 GB a day for two years, growing daily.', 'Cost and time.', 'Incremental merge.', 'Rebuilding gold nightly.', 'Read what changed.', '#lab'),
        Q(4, 'E', 'skew', 'Conceptual', 'What does skew do to a shuffle join?', 'One big task.', 'Rows for a hot key go to one task, which runs far longer than the rest while the stage waits.', 'Stragglers.', 'AQE and salting.', 'Adding nodes.', 'Hot key, one task.'),
        Q(5, 'I', 'sql', 'SQL', 'trips(ingest_date, event_date). Show the lateness distribution: share of rows by days late.', 'Difference.', 'SELECT DATEDIFF(ingest_date, event_date) AS days_late,\n       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER () AS share\nFROM trips\nGROUP BY 1\nORDER BY 1;', 'Lateness drives the design.', 'Percentiles of lateness.', 'Guessing the window.', 'Measure lateness.', '#concepts',
          output='Rows like (0, 0.90), (1, 0.09), ...; DATEDIFF syntax varies by engine.'),
        Q(6, 'I', 'coding', 'Coding', 'Write salt_buckets(fact_gb, top_key_share, partition_mb) returning buckets needed to bring the hot key to the typical task size.', 'Divide.', 'import math\n\ndef salt_buckets(fact_gb, top_key_share, partition_mb):\n    return math.ceil(fact_gb * top_key_share * 1024 / partition_mb)', 'The lab\'s skew sizing.', 'AQE skew handling.', 'Guessing bucket counts.', 'Hot GB ÷ task size.', '#lab',
          output='(2500, 0.05, 256) gives 500.'),
        Q(7, 'I', 'cluster', 'Scenario', 'When should region be clustered rather than partitioned?', 'Partition size.', 'When adding it to the partition would make partitions small or numerous; clustering gets most of the pruning (156 against 125 GB in the lab) without more partitions.', 'Avoid small files.', 'Partition when large.', 'Partitioning every filter.', 'Cluster second filters.', '#lab'),
        Q(8, 'I', 'broadcast', 'Scenario', 'When is a broadcast join right?', 'Small side.', 'When the smaller side fits comfortably in executor memory, under a practical limit well below Spark\'s 8 GB ceiling; then the large side is not shuffled.', 'Avoid shuffles.', 'Shuffle hash or sort-merge.', 'Broadcasting large tables.', 'Small side, no shuffle.', '#concepts'),
        Q(9, 'A', 'close', 'Architecture design', 'How do you decide when a day is final?', 'Lateness.', 'From the measured lateness distribution and consumer needs: for example close after seven days, route later rows to a corrections process, and publish a final flag.', 'Bounded state and reprocessing.', 'Never close.', 'Closing at midnight.', 'Measured window.', '#concepts'),
        Q(10, 'A', 'backfill', 'Scenario', 'A logic change needs two years reprocessed. How do you plan it?', 'Hours first.', 'Estimate hours from bytes and throughput, run on separate capped compute, process newest first in date ranges, write a new version and swap it in when validated.', 'Bounded impact.', 'Only backfill what is needed.', 'Running on shared compute.', 'Estimate, isolate, swap.', '#scenarios'),
        Q(11, 'A', 'metadata', 'Scenario', 'Why does metadata need maintenance at this scale?', 'Millions of files.', 'Table logs and manifests grow with files and commits, slowing planning and increasing requests; checkpointing, manifest rewrites and cleanup keep them small.', 'Metadata is load.', 'Fewer, larger commits.', 'Ignoring planning time.', 'Maintain metadata.', '#concepts'),
        Q(12, 'A', 'merge', 'Scenario', 'When can new rows be merged into gold rather than recomputing partitions?', 'Aggregates.', 'When gold aggregates can be updated by adding the new rows\' contributions (sums, counts) or recomputed per affected key; distinct counts need sketches or key-level recomputation.', 'Additivity again.', 'Reprocess touched partitions.', 'Merging non-additive metrics.', 'Additive merges.', '#scenarios'),
        Q(13, 'X', 'test', 'Open-ended', 'How do you test a 10 TB-a-day design before launch?', 'At scale.', 'Replay or generate several days at full volume with realistic skew and lateness, measure bytes, task sizes, file counts and run times against objectives.', 'Small tests hide scale problems.', 'Gradual traffic shift.', 'Testing on samples only.', 'Full-volume rehearsal.', '#concepts'),
        Q(14, 'X', 'bytes', 'Open-ended', 'Why make bytes scanned a review item?', 'Cost.', 'At this scale cost and time follow bytes read; reviewing scans per query and job catches missing filters, bad layout and full recomputes.', 'Visible cost.', 'Query quotas.', 'Reviewing compute only.', 'Bytes are cost.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'List the scale-specific decisions for a 10 TB-a-day event table.', 'Layout to backfill.', 'Partition by event date; cluster by region or customer; 512 MB files with compaction; seven-day lateness window and final flag; new-row merges into gold; broadcast small dimensions, salt or AQE for hot keys; metadata maintenance; backfill plan on separate capped compute; bytes-scanned monitoring.', 'Complete scale design.', 'Copying the 1 TB design.', 'Leaving skew and backfill to chance.', 'Layout, increments, joins, backfill.', '#lab'),
    ],
    'mistakes': [
        M('Full recomputation', 'Simple and correct at small scale.', 'Grows daily.', 'Incremental merges with a lateness window.', 'Logic changes, as bounded backfills.'),
        M('Partitioning on every filter', 'More pruning.', 'Tiny files, slow planning.', 'Date partitions plus clustering.', 'Very large partitions.'),
        M('Ignoring key skew', 'Average task sizes look fine.', 'Stragglers.', 'Hot-key report, AQE, salting.', 'Uniform keys.'),
        M('Backfills on shared compute', 'Cluster exists.', 'Daily SLAs missed.', 'Separate capped compute.', 'Small backfills.')],
    'decision': {'intro': 'Scale decisions at 5 to 10 TB a day', 'rows': [
        ('Second filter column', 'Cluster; partition only if partitions stay large', 'Pruning without small files.'),
        ('Gold aggregates', 'Merge new rows; close days after lateness window', 'Read a day, not history.'),
        ('Small dimension', 'Broadcast under a practical limit', 'No shuffle of facts.'),
        ('Hot keys', 'AQE skew handling, salting or separate path', 'Even tasks.'),
        ('Logic change over history', 'Bounded backfill on separate compute, version swap', 'Protect daily work.')]},
    'assessment': {
        'quiz': [
            Z('Files', 'Files per day at 10 TB/day, 512 MB, 4×?', ['5,000', '2,500', '20,000', '10,000'], '2,500 GB ÷ 0.5.'),
            Z('Scan', 'Scan for one date and region with clustering?', ['About 156 GB', '2,500 GB', '125 GB', '1,825,000 GB'], 'Lab assumption: 25% overlap.'),
            Z('Inc', 'GB read by merging new rows only?', ['2,500', '20,000', '1,825,000', '250'], 'One day of arrivals.'),
            Z('Hot', 'Hot key task size with 5% of 2,500 GB?', ['125 GB', '256 MB', '2.5 GB', '50 GB'], '2,500 × 0.05.'),
            Z('Salt', 'Salt buckets to reach 256 MB tasks?', ['500', '50', '10,200', '5'], '125 GB ÷ 256 MB.'),
            Z('BF', 'Backfill hours on 200 nodes?', ['114.1', '456.2', '45.6', '730'], '456.25 ÷ 4.')],
        'assignment': '<p>For a large table you know (or the 10 TB-a-day event table), measure or assume compression, lateness and key skew; compute layout, scan sizes, incremental read volumes, join plans and backfill hours with the lab; and write the scale decisions with their numbers.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: inputs 2, layout and increments 4, joins and backfill 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Partition by date; cluster second filters.', 'Merge new rows once per batch; close days after a measured window.', 'Broadcast small, shuffle large, split hot keys.', 'Estimate backfill hours early.', 'Maintain metadata.'],
        'terms': [('Partition pruning', 'Skipping partitions by filter.'), ('Clustering', 'Ordering data so filters skip files.'), ('Lateness window', 'How long a day accepts late rows.'), ('Salting', 'Splitting a hot key across buckets.'), ('Backfill', 'Reprocessing history.')],
        'configs': [('spark.sql.adaptive.skewJoin.enabled', 'Spark AQE', 'Split skewed partitions'), ('spark.sql.autoBroadcastJoinThreshold', 'Spark', 'Automatic broadcast size'), ('target file size', 'table format', 'Compaction goal')],
        'practices': ['Measure lateness and skew.', 'Report bytes scanned.', 'Rehearse at full volume.'],
        'talking': ['At 10 TB a day, every full recompute is a design bug.', 'Skew is a data property.', 'Know your backfill hours before you need them.']},
    'references': [
        {'title': 'Apache Spark: adaptive query execution', 'url': 'https://spark.apache.org/docs/latest/sql-performance-tuning.html#adaptive-query-execution', 'version': 'latest', 'note': 'Skew join handling and partition coalescing.'},
        {'title': 'Apache Spark: join strategy hints', 'url': 'https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html', 'version': 'latest', 'note': 'Broadcast and shuffle hints.'},
        {'title': 'Delta Lake: optimizations (Z-order, compaction)', 'url': 'https://docs.delta.io/latest/optimizations-oss.html', 'version': 'latest', 'note': 'Clustering and file sizes.'},
        {'title': 'Apache Iceberg: maintenance', 'url': 'https://iceberg.apache.org/docs/latest/maintenance/', 'version': 'latest', 'note': 'Expire snapshots, rewrite manifests, compaction.'},
        {'title': 'Delta Lake: table deletes, updates and merges', 'url': 'https://docs.delta.io/latest/delta-update.html', 'version': 'latest', 'note': 'Upserts for incremental processing.'}],
}
