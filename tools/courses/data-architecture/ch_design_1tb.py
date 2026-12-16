"""Chapter: Design problems: 100 GB and 1 TB a day (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/design_1tb. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'design-100gb-1tb',
    'title': 'Design Problems: 100 GB and 1 TB a Day',
    'description': 'Two worked design problems with a tested evaluator: which engine fits each freshness target, how big, '
                   'at what daily cost, and why simpler often wins.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Engine throughput, start-up times and prices are labelled assumptions.',
    'lab_minutes': 45,
    'prerequisites': ['From requirements to a system design (this module).', 'Capacity planning (this module).'],
    'objectives': [
        'Apply a repeatable design method: clarify, estimate, choose, lay out, fail, cost.',
        'Show how the freshness target, more than volume, decides between batch, micro-batch and streaming.',
        'Explain why start-up time rules some engines out of short intervals.',
        'Prefer the simplest design within a stated cost margin.',
        'Produce a layered design for 100 GB and 1 TB a day with ingestion, layout, quality and operations.',
    ],
    'why': '<p>Calder Mutual\'s retail arm asked for "a big data platform" for 100 GB a day of orders. The first proposal was a streaming cluster running all day. The workload needed a daily report and a 15-minute operations view, which one node handles at a fraction of the cost. A year later the clickstream team had the opposite problem: 1 TB a day with a 1-minute target, which no scheduled batch can meet.</p>'
           '<p>The lab fits four engine options to five problems from assumed throughputs, start-up times and prices. 100 GB a day, daily or every 15 minutes: a single node, 2.0 and 5.2 units a day. 1 TB a day hourly or every 5 minutes: serverless SQL with 3 or 4 nodes. 1 TB a day within 1 minute: only always-on streaming, 108 units a day, because every batch option\'s start-up fills the window. Spark is cheapest for the daily 100 GB job by under 1%, but the simplicity rule picks the single node.</p>',
    'roles': ['Data Architect', 'Data Engineer'],
    'outcomes': ['A design method you can present.', 'Two reference designs.', 'An evaluator for engine choice.'],
    'concepts': {
        'simple': ul(
            '<strong>Design problem</strong>: requirements in, a justified architecture out.',
            '<strong>Freshness target</strong>: how soon data must be usable after it arrives.',
            '<strong>Start-up time</strong>: how long an engine takes before it can work; paid on every run.',
            '<strong>Single node</strong>: one machine; at 100 GB a day it is often enough.',
            '<strong>Simplicity rule</strong>: among options with similar cost, choose the one that is easiest to run.'),
        'intermediate': '''
<p><strong>The method.</strong> (1) Clarify: sources, volume, freshness, consumers, retention, compliance. (2) Estimate: rates, storage, compute with units (previous chapter). (3) Choose engines by fit. (4) Lay out the layers: ingestion, bronze, silver, gold, serving. (5) Walk through failures: late data, reruns, schema change, outage. (6) Cost it and state the margin for simplicity.</p>
<p><strong>Freshness decides more than volume.</strong> In the lab\'s ladder for 100 GB a day: daily, hourly and 15 minutes stay on a single node (2.0, 2.8, 5.2 units); 5 minutes moves to serverless SQL (10.2); 1 minute needs always-on streaming (36.0). Volume sets the size of the engine; freshness sets its kind.</p>
<p><strong>Start-up time.</strong> Each scheduled run pays start-up. A job cluster with a 6-minute start cannot run every 5 minutes, and even a 30-second start leaves no time in a 30-second window. When freshness approaches start-up time, keep something running.</p>''',
        'advanced': '''
<p><strong>Problem A: 100 GB a day of orders.</strong> Sources: an operational database via change data capture and daily partner files. Daily report plus a 15-minute operations view. Design: CDC into bronze tables, a scheduled single-node job (for example DuckDB or Polars on one VM, or a single-node Spark) merging changes into silver every 15 minutes with idempotent MERGE keyed by order id and version, daily gold aggregates, partitioned by order date. Storage over two years at 4× compression is about 18 TB. Files: about 25 GB compressed a day, so tens of files of 256 MB to 1 GB, compacted daily.</p>
<p><strong>Problem B: 1 TB a day of clickstream.</strong> Hourly analytics and a 5-minute traffic view. Design: events into an event log; a micro-batch job every 5 minutes on serverless SQL or a small cluster writes bronze; hourly silver with deduplication by event id within a watermark; gold hourly aggregates. About 250 GB compressed a day, so roughly 1,000 files of 256 MB; partition by event date (and hour only if queries filter by hour), cluster or sort by a common filter column. Storage over two years: 182.5 TB.</p>
<p><strong>When volume grows.</strong> The single node\'s ceiling appears in the lab: 1 TB hourly needs the equivalent of 6 nodes. Design so the transformation logic can move to a distributed engine without rewriting: SQL or DataFrame code, tables in an open format, orchestration independent of engine.</p>''',
        'architect': '''
<p><strong>State the margin.</strong> "We chose the simplest option within 10% of the cheapest" is a decision a review can check. In the lab Spark beats the single node by under 1% for the daily job; the margin picks the single node, which has fewer parts to fail.</p>
<p><strong>Present alternatives with numbers.</strong> Show the table: each option\'s fit, size and daily cost, and why the losers lost (ceiling, start-up, cost). Reviewers then argue with assumptions, which you can measure, rather than with preferences.</p>
<p><strong>Design for the next size.</strong> Note what changes at 10× volume (next chapter): engines, partitioning, file counts, shuffle-heavy joins, operations. A design that is right at 100 GB and impossible to move at 1 TB is a future migration.</p>
<p><strong>Assumptions expire.</strong> Engine throughput and prices change; date them, and rerun the evaluator when they do.</p>''',
    },
    'diagrams': [
        {'id': 'ladder', 'title': 'The freshness ladder for 100 GB a day',
         'caption': 'From the lab. Daily cost in units for the chosen option as the freshness target tightens.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="fl-t fl-d" class="dg">
<title id="fl-t">Freshness ladder</title>
<desc id="fl-d">Daily: single node, 2.0 units. Hourly: single node, 2.8. Every 15 minutes: single node, 5.2. Every 5 minutes: serverless SQL, 10.2. Within 1 minute: always-on stream, 36.0.</desc>
<g class="dg-mut"><text x="10" y="32">daily</text><text x="10" y="66">hourly</text><text x="10" y="100">15 minutes</text><text x="10" y="134">5 minutes</text><text x="10" y="168">1 minute</text></g>
<rect class="dg-acc" x="110" y="20" width="20" height="16" rx="2"/><rect class="dg-acc" x="110" y="54" width="28" height="16" rx="2"/><rect class="dg-acc" x="110" y="88" width="52" height="16" rx="2"/><rect class="dg-box" x="110" y="122" width="102" height="16" rx="2"/><rect class="dg-warn" x="110" y="156" width="360" height="16" rx="2"/>
<g class="dg-txt"><text x="140" y="33">single node · 2.0</text><text x="148" y="67">single node · 2.8</text><text x="172" y="101">single node · 5.2</text><text x="222" y="135">serverless SQL · 10.2</text><text x="480" y="169">stream · 36.0</text></g></svg>'''},
        {'id': 'designs', 'title': 'Two reference designs',
         'caption': 'Problem A (100 GB a day) and problem B (1 TB a day). Same layers, different engines and layout.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="rd-t rd-d" class="dg">
<title id="rd-t">Reference designs</title>
<desc id="rd-d">Problem A: CDC and partner files into bronze, a single-node job every 15 minutes merges into silver, daily gold aggregates, partitioned by order date. Problem B: events into an event log, 5-minute micro-batches on serverless SQL into bronze, hourly silver with deduplication, hourly gold aggregates, about 1,000 files a day.</desc>
<g class="dg-mut"><text x="10" y="24">A · 100 GB/day</text><text x="10" y="134">B · 1 TB/day</text></g>
<rect class="dg-box" x="10" y="34" width="120" height="44" rx="6"/><rect class="dg-box" x="160" y="34" width="120" height="44" rx="6"/><rect class="dg-acc" x="310" y="34" width="150" height="44" rx="6"/><rect class="dg-box" x="490" y="34" width="140" height="44" rx="6"/>
<rect class="dg-box" x="10" y="144" width="120" height="44" rx="6"/><rect class="dg-box" x="160" y="144" width="120" height="44" rx="6"/><rect class="dg-acc" x="310" y="144" width="150" height="44" rx="6"/><rect class="dg-box" x="490" y="144" width="140" height="44" rx="6"/>
<g class="dg-line"><line x1="130" y1="56" x2="160" y2="56"/><line x1="280" y1="56" x2="310" y2="56"/><line x1="460" y1="56" x2="490" y2="56"/><line x1="130" y1="166" x2="160" y2="166"/><line x1="280" y1="166" x2="310" y2="166"/><line x1="460" y1="166" x2="490" y2="166"/></g>
<g class="dg-txt"><text x="20" y="60">CDC + files</text><text x="170" y="60">bronze</text><text x="320" y="54">single node</text><text x="500" y="60">gold daily</text>
<text x="20" y="170">event log</text><text x="170" y="170">bronze</text><text x="320" y="164">serverless SQL</text><text x="500" y="170">gold hourly</text></g>
<g class="dg-mut"><text x="320" y="70">MERGE every 15 min</text><text x="320" y="180">5-min micro-batch</text><text x="490" y="96">~25 GB/day compressed</text><text x="490" y="206">~250 GB/day, ~1,000 files</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Fit four engine options to five design problems, choose with a stated simplicity margin, and see how freshness changes the answer.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Every option number is an assumption; benchmark your own jobs and use current prices before relying on the results.</p>',
        'steps': [
            '<strong>Read</strong> <code>designer.py</code>. How does <code>fit</code> size a scheduled job, and how does it size a stream?',
            '<strong>Run</strong> <code>python design_lab.py</code>. Recompute the single-node cost for 100 GB daily by hand.',
            '<strong>Halve</strong> the Spark start-up time. Which problems change their choice?',
            '<strong>Add</strong> an option: a small always-on cluster that runs micro-batches with no start-up but bills all day. Where does it win?',
            '<strong>Change</strong> the margin to 0% and 25%. Which choices move, and which would you defend?',
            '<strong>Write</strong> a one-page design for problem A or B: requirements, estimate, engine table, layers, layout, failure walk-through, cost.',
        ],
        'code': [
            tested('designer.py: workloads, options and fit', 'design_1tb/designer.py'),
            tested('design_lab.py', 'design_1tb/design_lab.py', 'design_1tb/design_lab'),
            tested('test_designer.py', 'design_1tb/test_designer.py'),
        ],
        'verify': ul('Choices: single node, single node, serverless SQL, serverless SQL, always-on stream.', 'Spark job cluster cannot meet 5 minutes: start-up fills the window.', 'Freshness ladder: 2.0, 2.8, 5.2, 10.2, 36.0 units.', 'With no margin, the daily 100 GB job picks Spark.'),
        'extend': ul('Add peak-hour sizing for the daily job when the source delivers late in the day.', 'Add storage and egress costs per design.'),
    },
    'scenarios': [
        {'id': 'sc-overbuilt', 'title': 'A cluster for 100 GB', 'industry': 'Retail', 'kind': 'Over-design', 'context': 'A team proposed an always-on streaming cluster for daily order reporting.', 'architecture': 'Proposed: event log, streaming engine, cluster all day.', 'volume': '100 GB/day.',
         'problem': 'Cost and operational load far above need.', 'symptoms': ul('Design review could not link components to requirements.'), 'impact': 'Delayed approval.',
         'investigation': ol('Rewrote requirements: daily report, 15-minute operations view.', 'Ran the evaluator.'), 'root_cause': 'Design started from tools, not requirements.', 'mitigation': 'Paused the proposal.',
         'solution': 'A single-node scheduled job every 15 minutes with daily gold; a documented path to a distributed engine if volume grows.',
         'steps': ol('Requirements first.', 'Evaluate options.', 'Pick the simplest within margin.'), 'code': snippet('Idempotent 15-minute merge (illustrative)', '''MERGE INTO silver.orders AS t
USING (SELECT * FROM bronze.order_changes WHERE batch_id = :batch) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.version > t.version THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;'''),
         'alternatives': ul('Serverless SQL on a schedule.'), 'tradeoffs': 'Single-node ceiling.', 'validation': 'Run time well within 15 minutes at peak.', 'monitoring': 'Run duration trend against the window.',
         'interview': '"Volume sets the size; freshness sets the kind."'},
        {'id': 'sc-startup', 'title': 'Five-minute jobs that never caught up', 'industry': 'Media', 'kind': 'Start-up overhead', 'context': 'A job cluster was scheduled every 5 minutes for clickstream.', 'architecture': 'Scheduled job clusters.', 'volume': '1 TB/day.',
         'problem': 'Runs overlapped and freshness slipped to 20 minutes.', 'symptoms': ul('Most of each run spent starting the cluster.'), 'impact': 'Stale traffic dashboard.',
         'investigation': ol('Split run time into start-up and work.'), 'root_cause': 'Start-up longer than the window.', 'mitigation': 'Ran every 15 minutes.',
         'solution': 'Serverless SQL micro-batches with short start-up; a stream for the 1-minute view if ever needed.',
         'steps': ol('Measure start-up.', 'Compare with window.', 'Keep compute warm when needed.'), 'code': snippet('Window check', '''usable_minutes = freshness_minutes / 2 - startup_minutes
assert usable_minutes > 0, "keep something running"''', 'python'),
         'alternatives': ul('A small always-on cluster for micro-batches.'), 'tradeoffs': 'Paying for idle time.', 'validation': 'Freshness at peak.', 'monitoring': 'Start-up share of run time.',
         'interview': '"When freshness nears start-up time, keep something running."'},
        {'id': 'sc-files', 'title': 'A million small files', 'industry': 'Telecommunications', 'kind': 'Layout', 'context': '1 TB a day written by 5-minute micro-batches into hourly partitions.', 'architecture': 'Lakehouse tables.', 'volume': '1 TB/day.',
         'problem': 'Queries slowed week by week.', 'symptoms': ul('Hundreds of small files per hour.', 'Planning time dominating queries.'), 'impact': 'Analyst complaints.',
         'investigation': ol('Counted files and sizes per partition.'), 'root_cause': 'Many writers, small batches, no compaction.', 'mitigation': 'One-off compaction.',
         'solution': 'Daily partitions with clustering on hour, scheduled compaction to 256 MB to 1 GB files.',
         'steps': ol('Measure file sizes.', 'Coarser partitions.', 'Schedule compaction.'), 'code': snippet('Files per day (estimate)', '''compressed_gb_per_day = 1000 / 4        # 250
files_per_day = 250 * 1024 / 256         # about 1,000 at 256 MB''', 'python'),
         'alternatives': ul('Write larger batches.'), 'tradeoffs': 'Compaction compute.', 'validation': 'Median file size.', 'monitoring': 'Files per partition.',
         'interview': '"Freshness creates small files; layout and compaction remove them."'},
    ],
    'questions': [
        Q(1, 'E', 'method', 'Conceptual', 'List the steps of the design method.', 'Six.', 'Clarify requirements, estimate, choose engines, lay out layers, walk through failures, cost and state the simplicity margin.', 'Repeatable designs.', 'Start from a reference architecture.', 'Starting with tools.', 'Clarify to cost.'),
        Q(2, 'E', 'freshness', 'Multiple choice', 'What mostly decides between batch, micro-batch and streaming?', 'Ladder.', 'The freshness target.', 'Volume sets size; freshness sets kind.', 'Team preference.', 'Choosing by volume alone.', 'Freshness.', '#lab',
          options=['The freshness target', 'The daily volume', 'The number of sources', 'The file format'], answer=0),
        Q(3, 'E', 'startup', 'Conceptual', 'Why can a job cluster not run every 5 minutes in the lab?', 'Start-up.', 'Its 6-minute start-up exceeds the 2.5-minute window available in each interval.', 'Overhead per run.', 'Serverless or always-on.', 'Ignoring start-up.', 'Start-up fills the window.', '#lab'),
        Q(4, 'E', 'single', 'Conceptual', 'Why is a single node often right at 100 GB a day?', 'Size.', 'It processes the day comfortably inside the window, costs least and has fewest parts to fail.', 'Simplicity.', 'Serverless SQL.', 'Distributed by default.', 'Enough is enough.'),
        Q(5, 'I', 'sql', 'SQL', 'runs(job, started_at, startup_s, work_s). Find jobs where start-up is more than half of run time.', 'Ratio.', 'SELECT job, AVG(startup_s * 1.0 / (startup_s + work_s)) AS startup_share\nFROM runs\nGROUP BY job\nHAVING AVG(startup_s * 1.0 / (startup_s + work_s)) > 0.5;', 'Find jobs that should stay warm.', 'Per-run percentiles.', 'Looking at total time only.', 'Start-up share.', '#scenarios',
          output='Jobs whose runs are mostly start-up.'),
        Q(6, 'I', 'coding', 'Coding', 'Write nodes_needed(run_gb, gb_per_node_h, window_h, startup_h) returning nodes or None when start-up fills the window.', 'Usable time.', 'import math\n\ndef nodes_needed(run_gb, gb_per_node_h, window_h, startup_h):\n    work_h = window_h - startup_h\n    if work_h <= 0:\n        return None\n    return math.ceil(run_gb / (gb_per_node_h * work_h))', 'The lab\'s sizing.', 'Simulate runs.', 'Forgetting start-up.', 'Divide by usable time.', '#lab',
          output='(125, 100, 0.5, 0.5/60) gives 3.'),
        Q(7, 'I', 'files', 'Scenario', 'Estimate files per day for 1 TB a day at 4× compression and 256 MB files.', 'Divide.', '250 GB ÷ 256 MB ≈ 1,000 files a day.', 'Layout planning.', 'Larger files.', 'Ignoring file counts.', 'Compressed bytes ÷ file size.', '#concepts'),
        Q(8, 'I', 'merge', 'Scenario', 'How do you make the 15-minute merge in problem A safe to rerun?', 'Idempotency.', 'MERGE keyed by order id, updating only when the incoming version is newer, reading one identified batch.', 'Reruns without duplicates.', 'Overwrite partitions.', 'Plain INSERT.', 'Key plus version.', '#scenarios'),
        Q(9, 'A', 'margin', 'Architecture design', 'Why state a simplicity margin?', 'Decision rule.', 'It makes the trade-off between cost and operational complexity explicit and reviewable; in the lab it picks a single node over Spark that is under 1% cheaper.', 'Simpler systems fail less.', 'Cost only.', 'Picking by habit.', 'Explicit rule.', '#lab'),
        Q(10, 'A', 'grow', 'Architecture design', 'How do you keep problem A\'s design movable to 1 TB?', 'Portability.', 'SQL or DataFrame logic, open table formats, engine-independent orchestration and contracts; only the engine changes.', 'Avoid rewrites.', 'Build for 1 TB now.', 'Engine-specific code everywhere.', 'Portable logic and storage.', '#concepts'),
        Q(11, 'A', 'dedup', 'Scenario', 'How should problem B handle duplicate events?', 'Event id.', 'Deduplicate by event id within a watermark in silver; keep bronze raw for replay.', 'At-least-once sources.', 'Exactly-once end to end.', 'Dedup across all history every hour.', 'Id within a window.', '#concepts'),
        Q(12, 'A', 'partition', 'Scenario', 'Should problem B partition by hour?', 'Query filters and file counts.', 'Only if queries usually filter by hour and partitions stay large; otherwise partition by date and cluster or sort by hour.', 'Avoid small files.', 'Clustering only.', 'Partitioning by every filter.', 'Date, then cluster.', '#scenarios'),
        Q(13, 'X', 'present', 'Open-ended', 'How do you present an engine choice to a review board?', 'Table.', 'Requirements, assumptions with sources, each option\'s fit, size and cost, why each loser lost, the margin rule, and what would change the decision.', 'Arguable with data.', 'Vendor comparisons.', 'Single recommendation without alternatives.', 'Options with numbers.', '#concepts'),
        Q(14, 'X', 'expire', 'Open-ended', 'What happens when engine prices or throughput change?', 'Rerun.', 'Update the dated assumptions and rerun the evaluator; decisions near the margin may flip, so note them.', 'Living design.', 'Annual review.', 'Frozen decisions.', 'Assumptions expire.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design problem B end to end.', 'Layers.', 'Event log ingest; 5-minute micro-batches into bronze; hourly silver with dedup by event id and watermark; gold hourly aggregates; daily partitions clustered by hour; compaction; quality checks and run logs; serverless SQL sized from the evaluator; streaming path only if a 1-minute view is required; storage 182.5 TB over two years.', 'Complete design.', 'Always-on cluster.', 'Hourly partitions with tiny files.', 'Fit, layout, operations.', '#lab'),
    ],
    'mistakes': [
        M('Starting from tools', 'Familiar stack.', 'Over-built designs.', 'Requirements and evaluator first.', 'Platform standards may constrain.'),
        M('Ignoring start-up time', 'Compute per GB looks fine.', 'Missed freshness.', 'Check window minus start-up.', 'Daily jobs.'),
        M('Partitioning too finely', 'Matches a filter.', 'Small files.', 'Coarser partitions plus clustering.', 'Very large partitions.'),
        M('No simplicity rule', 'Cost seems objective.', 'Complex systems for tiny savings.', 'State a margin.', 'Large cost gaps.')],
    'decision': {'intro': 'Engine choice from the lab (assumptions)', 'rows': [
        ('100 GB/day, daily to 15 minutes', 'Single node', 'Cheapest and simplest.'),
        ('100 GB/day, 5 minutes', 'Serverless SQL', 'Short start-up.'),
        ('1 TB/day, hourly or 5 minutes', 'Serverless SQL or small cluster', 'Beyond one node.'),
        ('Any volume, about 1 minute', 'Always-on streaming', 'Start-up fills the window.'),
        ('Near ties', 'Simplest within margin', 'Fewer parts.')]},
    'assessment': {
        'quiz': [
            Z('A', 'Choice for 100 GB/day every 15 minutes?', ['Single node', 'Spark job cluster', 'Always-on stream', 'Serverless SQL'], '5.2 units.'),
            Z('B', 'Why is Spark ruled out at 5 minutes?', ['Start-up fills the window', 'Too expensive', 'Too few nodes', 'No SQL'], '6 min > 2.5 min.'),
            Z('1m', 'Only option for 1 TB/day within 1 minute?', ['Always-on stream', 'Serverless SQL', 'Single node', 'Spark job cluster'], 'No start-up.'),
            Z('Lad', 'Cost at 5 minutes for 100 GB/day?', ['10.2', '5.2', '36.0', '2.0'], 'Serverless SQL.'),
            Z('Stor', 'Storage for 1 TB/day over two years at 4×?', ['182.5 TB', '730 TB', '18.25 TB', '250 TB'], '1 × 730 ÷ 4.'),
            Z('Marg', 'With no margin, the daily 100 GB choice?', ['Spark job cluster', 'Single node', 'Serverless SQL', 'Stream'], 'Cheapest by under 1%.')],
        'assignment': '<p>Take a pipeline you know or one of the two problems. Write requirements, an estimate with units, an evaluator table adapted to your engines with dated assumptions, a layered design with layout, a failure walk-through (late data, rerun, schema change, outage) and a cost with your margin rule.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: requirements and estimate 2, engine evaluation 3, design and layout 3, failures and cost 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Requirements before tools.', 'Volume sets size; freshness sets kind.', 'Start-up is paid every run.', 'Simplest within a stated margin.', 'Plan files: compressed bytes ÷ target size.'],
        'terms': [('Freshness target', 'Time from arrival to usable.'), ('Start-up time', 'Delay before an engine works.'), ('Micro-batch', 'Small scheduled batches at short intervals.'), ('Simplicity margin', 'Cost difference accepted for a simpler design.'), ('Compaction', 'Rewriting small files into larger ones.')],
        'configs': [('schedule interval', 'orchestrator', 'From freshness'), ('target file size', 'table format', '256 MB to 1 GB typical'), ('partition column', 'table', 'Date first')],
        'practices': ['Date every assumption.', 'Show losers and why.', 'Measure start-up share.'],
        'talking': ['Volume sets the size; freshness sets the kind.', 'When freshness nears start-up time, keep something running.', 'Freshness creates small files; compaction removes them.']},
    'references': [
        {'title': 'DuckDB documentation', 'url': 'https://duckdb.org/docs/', 'version': 'current', 'note': 'Single-node analytical engine.'},
        {'title': 'Apache Spark: Structured Streaming programming guide', 'url': 'https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html', 'version': 'latest', 'note': 'Micro-batch and triggers.'},
        {'title': 'Delta Lake: optimizations (compaction)', 'url': 'https://docs.delta.io/latest/optimizations-oss.html', 'version': 'latest', 'note': 'File compaction and layout.'},
        {'title': 'AWS Well-Architected: data analytics lens', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html', 'version': 'current', 'note': 'Design principles for analytics workloads.'},
        {'title': 'Designing Data-Intensive Applications (Kleppmann)', 'url': 'https://dataintensive.net/', 'version': '1st edition', 'note': 'Batch and stream processing foundations.'}],
}
