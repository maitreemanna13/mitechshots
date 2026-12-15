"""Chapter: cloud-native and serverless data architecture (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/serverless. Meridale Group is fictional.
Prices in the lab are made-up units; time limits are examples, not any provider's current values.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cloud-native-serverless',
    'title': 'Cloud-Native and Serverless Data Architecture',
    'description': 'Build a file-triggered function that survives repeated and out-of-order events, and work out run limits, concurrency '
                   'and when per-use pricing stops paying.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only). Platform behaviour as documented for object storage events and function services; limits vary by provider and change.',
    'lab_minutes': 40,
    'prerequisites': ['Event-driven architecture (this module). Exactly-once semantics and idempotent sinks (Module 3).'],
    'objectives': [
        'Explain what "cloud-native" and "serverless" mean for a data platform, without the marketing.',
        'Write a function that gives the same result when events repeat or arrive out of order.',
        'Split work that exceeds a run limit, and leave room for slow days.',
        'Match concurrency to the capacity of what the function calls.',
        'Compare per-use and always-on costs, and find the point where they cross.',
    ],
    'why': '<p>Meridale\'s shops send a sales file each night. A data engineer replaced a small server with a function that starts when a file lands. It was cheap, simple and needed no patching. Then one night the sales total was 38% too high, the next week the database refused connections, and at the end of the quarter the bill for the function was larger than the server had been.</p>'
           '<p>None of this means serverless was the wrong choice. It means the platform has rules that a server did not have: events can come twice, runs have a time limit, a thousand copies can start at once, and you pay for every one. The lab shows each rule with small numbers.</p>',
    'roles': ['Data Architect', 'Cloud Architect', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['Functions that are safe to run twice.', 'Concurrency set by the slowest dependency.', 'A cost comparison based on your own volumes.'],
    'concepts': {
        'simple': ul(
            '<strong>Cloud-native</strong>: built to use what the cloud does well: managed services, automation, scaling out and replacing failed parts instead of repairing them.',
            '<strong>Serverless</strong>: you deploy code or queries, and the provider runs, scales and bills them per use. There are still servers, but they are not yours to manage.',
            '<strong>Function</strong>: a small piece of code started by an event, such as a file arriving.',
            '<strong>At-least-once delivery</strong>: each event arrives one or more times, never zero. Your code must cope with repeats.',
            '<strong>Concurrency</strong>: how many copies of a function run at the same time.'),
        'intermediate': '''
<p><strong>Events repeat and overtake each other.</strong> In the lab, five files produce six deliveries. Version 2 of one file arrives before version 1, and version 1 then arrives a second time. A function that appends whatever arrives loads 580 rows from files that hold 420. A function that writes per file, keeps the newest version and remembers what it has seen loads 420, in any order. Object storage services document their event delivery as at least once, so this is the normal case, not a rare one.</p>
<p><strong>Runs have limits.</strong> A function run may last only a limited time, and that limit differs between providers and changes over time. If a job needs 40 minutes and each run may last 15, it must be split. Planning to use only 80% of the limit gives 4 runs instead of 3, and leaves room for a slow day. Each part must save its progress, so that the next can continue.</p>''',
        'advanced': '''
<p><strong>Scaling out meets fixed limits.</strong> When 1,000 files land at once, the platform may start 100 copies. If the database behind them accepts 20 connections, 80 copies fail or wait, retry, and add load exactly when it is highest. Setting concurrency to 20 gives the same 50 waves of work without failures. The useful concurrency is set by the slowest thing the function calls.</p>
<p><strong>Per-use pricing has a crossing point.</strong> With the made-up prices in the lab, 50 runs a day cost 18 units a month against 720 for a cluster that is always on. At 2,000 runs a day they cost the same. At 20,000 runs a day the function costs ten times more. Real prices differ, but the shape is the same: per-use pricing wins for low and irregular load, and steady high load is cheaper on capacity you keep.</p>
<p><strong>Serverless is more than functions.</strong> Serverless query engines, serverless Spark, managed streaming and warehouses that scale to zero follow the same rules: pay per use, limits per job, and scaling that can overwhelm what they call. The questions in this chapter apply to all of them.</p>''',
        'architect': '''
<p><strong>Choose by the shape of the load.</strong> Irregular, event-driven and small units of work suit functions. Long, heavy, steady processing suits clusters or managed engines that keep capacity. Many platforms combine them: functions react to arrivals and start jobs on a managed engine.</p>
<p><strong>Design for repeat and replace.</strong> Cloud-native systems assume that any part can fail and be started again. That only works if every step is idempotent, saves progress outside itself, and does not depend on local disk or memory between runs. This is the same discipline as for restartable pipelines, made compulsory.</p>
<p><strong>Watch the bill as a metric.</strong> Per-use pricing means a code change can double cost without anyone noticing. Put cost per run and per day on the same dashboard as duration and errors, set budgets and alerts, and review them with releases.</p>
<p><strong>Know what you give up.</strong> Less control over versions, networking and limits; dependence on one provider's services; harder local testing. Keep business logic in plain code that does not depend on the platform, so that it can be tested locally and moved if needed.</p>''',
    },
    'diagrams': [
        {'id': 'deliveries', 'title': 'Six deliveries of five files',
         'caption': 'From the lab. Appending loads 580 rows. Writing per file and keeping the newest version loads 420, in any order.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="sv-t sv-d" class="dg">
<title id="sv-t">Repeated and out-of-order events</title>
<desc id="sv-d">Files land in storage and the platform delivers events at least once. The second file's version 2 arrives before version 1, and version 1 arrives twice. A naive function loads 580 rows. An idempotent function writes 01, 02 version 2, 03 and 04, skips the older and repeated events, and loads 420 rows.</desc>
<g class="dg-box"><rect x="10" y="20" width="150" height="170" rx="4"/></g><rect class="dg-warn" x="200" y="20" width="200" height="75" rx="4"/><rect class="dg-acc" x="200" y="115" width="200" height="75" rx="4"/><rect class="dg-warn" x="440" y="20" width="190" height="75" rx="4"/><rect class="dg-acc" x="440" y="115" width="190" height="75" rx="4"/>
<g class="dg-txt"><text x="22" y="44">deliveries</text><text x="212" y="44">naive: append</text><text x="212" y="139">idempotent</text><text x="452" y="62">580 rows</text><text x="452" y="157">420 rows</text></g>
<g class="dg-mut"><text x="22" y="70">01 v1</text><text x="22" y="92">02 v2</text><text x="22" y="114">02 v1 (older)</text><text x="22" y="136">03 v1</text><text x="22" y="158">02 v1 (again)</text><text x="22" y="180">04 v1</text><text x="212" y="68">every event adds rows</text><text x="212" y="163">per file, newest, seen once</text><text x="452" y="80">files hold 420</text><text x="452" y="175">same in any order</text></g>
<g class="dg-line"><line x1="160" y1="60" x2="200" y2="60"/><line x1="160" y1="150" x2="200" y2="150"/><line x1="400" y1="57" x2="440" y2="57"/><line x1="400" y1="152" x2="440" y2="152"/></g></svg>'''},
        {'id': 'cost', 'title': 'Where per-use pricing stops paying',
         'caption': 'From the lab, with made-up prices. The crossing point moves with real prices, the shape does not.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="co-t co-d" class="dg">
<title id="co-t">Per-use cost compared with an always-on cluster</title>
<desc id="co-d">Monthly cost in made-up units. At 50 runs a day, per use costs 18 against 720 for the cluster. At 2,000 runs a day both cost 720. At 20,000 runs a day per use costs 7,200 against 720.</desc>
<g class="dg-line"><line x1="60" y1="170" x2="620" y2="170"/><line x1="60" y1="20" x2="60" y2="170"/></g>
<line class="dg-line" x1="60" y1="120" x2="620" y2="120" stroke-dasharray="6 4"/>
<rect class="dg-acc" x="100" y="168" width="60" height="2"/><rect class="dg-box" x="300" y="120" width="60" height="50"/><rect class="dg-warn" x="500" y="30" width="60" height="140"/>
<g class="dg-txt"><text x="180" y="114">cluster: 720</text><text x="96" y="160">18</text><text x="304" y="112">720</text><text x="500" y="24">7,200</text></g>
<g class="dg-mut"><text x="80" y="190">50 runs a day</text><text x="270" y="190">2,000 runs a day</text><text x="470" y="190">20,000 runs a day</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Make a file-triggered function safe against repeats and reordering, and work out run limits, concurrency and cost.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Prices are made-up units, and the 15-minute limit is an example.</p>',
        'steps': [
            '<strong>Read</strong> <code>functions.py</code>. Which two facts does <code>Idempotent</code> remember, and why both?',
            '<strong>Run</strong> <code>python serverless_lab.py</code>. Which 160 extra rows did the naive function load?',
            '<strong>Change the order</strong> of the events and run again. Does the idempotent total change? The unit test checks the reverse order.',
            '<strong>Part 2</strong>: what must each of the four runs save so that the next can continue?',
            '<strong>Part 3</strong>: what would you see in the database and the function logs with 100 copies and 20 connections?',
            '<strong>Part 4</strong>: put in your own runs per day and duration. Where is your crossing point?',
        ],
        'code': [
            tested('functions.py: handlers, limits, concurrency and cost', 'serverless/functions.py'),
            tested('serverless_lab.py', 'serverless/serverless_lab.py', 'serverless/serverless_lab'),
            tested('test_serverless.py', 'serverless/test_serverless.py'),
        ],
        'verify': ul('Naive 580 rows, idempotent 420, equal to the files.', 'The older version and the repeat are both skipped.', '4 runs at 80% of the limit, 3 at 100%.', '100 copies and 20 connections: 20 useful, 80 without a connection, 50 waves.', 'Costs cross at 2,000 runs a day with these units.'),
        'extend': ul('Store the "seen" set in a table, so that it survives between runs, and add an expiry.', 'Add a queue between the files and the function, and simulate a maximum batch size.'),
    },
    'scenarios': [
        {'id': 'sc-38-percent', 'title': 'Thirty-eight percent too much', 'industry': 'Retail', 'kind': 'Idempotency', 'context': 'A function loaded shop sales files as they arrived.', 'architecture': 'Object storage event, function, insert into a warehouse table.', 'volume': 'Illustrative.',
         'problem': 'One night the sales total was far too high.', 'symptoms': ul('Some files were loaded twice.', 'The function logs showed two runs for the same file.'), 'impact': 'Morning reports were withdrawn.',
         'investigation': ol('Matched loaded rows to files.', 'Found repeated events and a re-sent corrected file.'), 'root_cause': 'The function appended rows and assumed one event per file.', 'mitigation': 'Deleted and reloaded the night.',
         'solution': 'The function now replaces the rows of a file by key, keeps a record of processed file versions, and ignores older versions.',
         'steps': ol('Write per file, not per event.', 'Record key and version.', 'Ignore older versions.', 'Test with repeated and reordered events.'), 'code': tested('Idempotent handler', 'serverless/functions.py'),
         'alternatives': ul('A queue with deduplication in front of the function.'), 'tradeoffs': 'A small table of processed versions to keep.', 'validation': 'Replay the night twice: same totals.', 'monitoring': 'Skipped repeats per day.',
         'interview': '"At least once means sometimes twice."'},
        {'id': 'sc-connections', 'title': 'A thousand copies, twenty connections', 'industry': 'Logistics', 'kind': 'Concurrency', 'context': 'Delivery scans arrived as many small files at the start of each shift.', 'architecture': 'Function per file, writing to a relational database.', 'volume': 'Illustrative.',
         'problem': 'At shift start the database refused connections.', 'symptoms': ul('Hundreds of function errors in a few minutes.', 'Retries made the peak longer.'), 'impact': 'Tracking pages were late.',
         'investigation': ol('Compared running copies with database connection limits.'), 'root_cause': 'The function scaled far beyond what the database could accept.', 'mitigation': 'Set a concurrency limit on the function.',
         'solution': 'Files go into a queue. The function reads batches with a concurrency equal to the connections available, and uses a connection pool or proxy.',
         'steps': ol('Find the smallest limit downstream.', 'Set concurrency to it.', 'Batch small files.', 'Alarm on throttling.'), 'code': tested('Waves and wasted copies', 'serverless/functions.py'),
         'alternatives': ul('Write to object storage and load in bulk.'), 'tradeoffs': 'Peaks are processed more slowly, but without failures.', 'validation': 'Simulate a shift start.', 'monitoring': 'Throttles, queue age, database connections.',
         'interview': '"The platform scaled. The database did not."'},
        {'id': 'sc-bill', 'title': 'The function that cost more than the server', 'industry': 'Media', 'kind': 'Cost', 'context': 'A team moved a steady stream of image metadata processing to functions.', 'architecture': 'One function call per record.', 'volume': 'Illustrative.',
         'problem': 'The quarterly bill was higher than the old servers.', 'symptoms': ul('Millions of very short calls per day.', 'Load was steady around the clock.'), 'impact': 'Budget overrun.',
         'investigation': ol('Calculated cost per record and per day.', 'Compared with a small always-on service.'), 'root_cause': 'Per-use pricing was used for steady high load, with one call per record.', 'mitigation': 'Batched records, 500 per call.',
         'solution': 'The steady stream now runs on a small container service. Functions remain for irregular tasks such as backfills.',
         'steps': ol('Measure runs per day and duration.', 'Find the crossing point.', 'Batch, or move steady load.', 'Track cost per run.'), 'code': tested('Monthly cost comparison', 'serverless/functions.py'),
         'alternatives': ul('Reserved or committed capacity.'), 'tradeoffs': 'A service to keep running.', 'validation': 'Cost per month after the change.', 'monitoring': 'Cost per day with alerts.',
         'interview': '"Pay per use is cheap until you use it all the time."'},
    ],
    'questions': [
        Q(1, 'E', 'serverless', 'Conceptual', 'What does "serverless" mean for a data engineer?', 'Who manages what?', 'The provider runs, scales and bills the compute per use. You deploy code or queries and do not manage machines, but you still design for limits, repeats and cost.', 'The servers exist; their management moves.', 'None needed.', 'Thinking it means no limits.', 'Someone else\'s servers, your design.'),
        Q(2, 'E', 'at-least-once', 'Multiple choice', 'Object storage events are delivered at least once. What must a function do?', 'Repeats.', 'Give the same result if the same event is processed twice.', 'Duplicates are normal, not rare.', 'None needed.', 'Assuming one event per file.', 'Safe to run twice.', '#lab',
          options=['Give the same result if the same event is processed twice', 'Run faster', 'Use more memory', 'Ignore the first event'], answer=0),
        Q(3, 'E', 'cloud-native', 'Conceptual', 'Name three properties of a cloud-native data system.', 'Replace, automate, scale.', 'It uses managed services, is deployed and configured automatically, scales out by adding parts, and replaces failed parts instead of repairing them, so each step must be restartable.', 'The cloud rewards these habits.', 'None needed.', 'Lifting a server into the cloud and calling it cloud-native.', 'Managed, automated, replaceable.'),
        Q(4, 'E', 'limit', 'Conceptual', 'A job takes 40 minutes and a function may run 15. What do you do?', 'Split and save.', 'Split it into parts that each finish well within the limit, about four at 80%, and save progress after each part so that the next run continues. Or run it on a service meant for long jobs.', 'Limits are fixed per run.', 'A managed batch or Spark service.', 'Planning to use the full limit.', 'Split, save, leave room.', '#lab'),
        Q(5, 'I', 'reorder', 'Scenario', 'A corrected file (version 2) arrives before the event for version 1. What should the function do?', 'Newest wins.', 'Write version 2. When version 1 arrives, see that a newer version is already stored and skip it. Compare versions or timestamps from the storage service, not arrival time.', 'Arrival order is not data order.', 'Read the latest version from storage at processing time.', 'Overwriting with whatever arrives last.', 'Compare versions, not arrival.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'processed(file_key, version, loaded_at). Write a query that lists files processed more than once for the same version.', 'Group and count.', 'SELECT file_key, version, count(*) AS times\nFROM processed\nGROUP BY file_key, version\nHAVING count(*) > 1\nORDER BY file_key;', 'Shows where repeats reached the load.', 'Add a unique constraint to prevent it.', 'Grouping by key only, which flags normal new versions.', 'Repeats show up as counts above one.', '#lab',
          output="With ('02', 'v1') loaded twice and the others once: ('02', 'v1', 2)."),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that returns how many runs are needed for a job of total minutes, a limit per run, and a safety share of the limit.', 'Ceiling division.', 'import math\n\ndef runs(total, limit, safety=0.8):\n    return math.ceil(total / (limit * safety))', 'The safety share leaves room for slow days.', 'Plan by rows per run instead of minutes.', 'Using the full limit.', 'Divide by the usable part, round up.', '#lab',
          output='runs(40, 15) returns 4; runs(40, 15, 1.0) returns 3.'),
        Q(8, 'I', 'concurrency', 'Debugging', 'At peak, a function fails with "too many connections" from the database. What do you change?', 'Smallest limit.', 'Set the function concurrency to what the database can accept, use a connection pool or proxy, and put a queue in front so that work waits instead of failing. Batch small files to reduce calls.', 'The platform scales faster than its dependencies.', 'Load in bulk from storage.', 'Raising database connections without limit.', 'Concurrency follows the slowest dependency.', '#lab'),
        Q(9, 'A', 'cost', 'Scenario', 'A function runs 20,000 times a day, one minute each, all day long. Your manager asks if it is cheap. How do you find out?', 'Crossing point.', 'Calculate the monthly cost per use from runs, duration and memory at current prices, and compare it with a service of fixed capacity that could carry the load. Steady high load usually crosses over. Also consider batching to reduce runs.', 'Pricing shape decides.', 'Committed-use discounts.', 'Assuming serverless is always cheaper.', 'Steady load favours fixed capacity.', '#lab'),
        Q(10, 'A', 'choose', 'Technology selection', 'For each, choose functions or a cluster: (a) a file every few hours; (b) a 3-hour nightly join of 2 TB; (c) a steady stream of small records all day.', 'Shape of load.', '(a) Functions: rare and small. (b) A managed engine or cluster: long and heavy, beyond function limits. (c) A small always-on service or streaming engine: steady load is cheaper on kept capacity, or batch the records.', 'Match the tool to the load.', 'Serverless Spark for (b).', 'One tool for everything.', 'Irregular to functions, steady and heavy to capacity.', '#concepts'),
        Q(11, 'A', 'state', 'Architecture design', 'Where should an idempotent function keep the list of processed file versions?', 'Outside itself.', 'In durable storage outside the function, such as a small table with a unique key on file and version, written in the same step as the data or checked before writing. Memory and local disk disappear between runs.', 'Runs are replaceable.', 'Use the target table itself, keyed by file.', 'Keeping it in a global variable.', 'State lives outside the function.', '#concepts'),
        Q(12, 'A', 'testing', 'Scenario', 'How do you test serverless pipelines without deploying every change?', 'Separate logic.', 'Keep business logic in plain functions that take data and return data, and test them locally with repeated, reordered and failing inputs. Keep the platform wrapper thin. Run a smaller set of integration tests in a test account.', 'Most bugs are in logic, not wiring.', 'Local emulators, with care.', 'Testing only in production.', 'Thin wrapper, tested core.', '#concepts'),
        Q(13, 'X', 'lockin', 'Open-ended', 'How do you limit dependence on one cloud provider in a serverless design?', 'Where does the logic live?', 'Keep logic in portable code and open formats, put provider-specific parts in thin adapters, write infrastructure as code, and keep data in open table formats. Accept some dependence where it brings large benefit, and record that decision.', 'Full portability is costly; choose where it matters.', 'Containers on managed Kubernetes.', 'Avoiding every managed service.', 'Portable core, thin adapters.', '#concepts'),
        Q(14, 'X', 'cost-control', 'Architecture design', 'What controls would you put on serverless cost for 50 teams?', 'Visible and limited.', 'Tags per team and pipeline, cost per run and per day on dashboards, budgets with alerts, concurrency limits, reviews of cost with releases, and a rule that steady high load is reviewed for fixed capacity.', 'Per-use cost can change silently with code.', 'Chargeback to teams.', 'Reviewing cost once a year.', 'Measure, limit, review.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design a cloud-native ingestion for files from 500 shops, arriving mostly between 22:00 and 23:00.', 'Peaks and repeats.', 'Files land in object storage, events go to a queue, a function reads batches with concurrency set to the warehouse load capacity, writes per file by key and version, and records processed versions. Larger work, such as daily aggregates, runs on a managed engine after a completeness check. Dashboards show queue age, repeats, cost and missing shops.', 'Each rule of the platform is handled explicitly.', 'Bulk load at 23:30 instead of per file.', 'One function per file writing straight to the database at full concurrency.', 'Queue, batch, idempotent, check completeness.', '#concepts'),
    ],
    'mistakes': [
        M('Appending per event', 'One event per file seems obvious.', 'Totals too high after repeats.', 'Write per file and version.', 'None.'),
        M('Unlimited concurrency', 'Scaling is the selling point.', 'Downstream failures at peak.', 'Limit to the slowest dependency.', 'Downstream that scales too.'),
        M('Planning to the full time limit', 'It fits on a normal day.', 'Failures on slow days.', 'Use part of it and save progress.', 'None.'),
        M('Per-use pricing for steady load', 'It was cheap at the start.', 'The bill grows with use.', 'Find the crossing point.', 'Very irregular load.')],
    'decision': {'intro': 'Functions or capacity?', 'rows': [
        ('Rare, small, event-driven work', 'Functions', 'Pay only when it happens.'),
        ('Long, heavy jobs', 'Managed engine or cluster', 'Beyond run limits.'),
        ('Steady high load', 'Fixed capacity', 'Cheaper past the crossing point.'),
        ('Peaks into a limited database', 'Queue and limited concurrency', 'Protects the database.'),
        ('Unknown load at the start', 'Functions, then review', 'Measure before committing.')]},
    'assessment': {
        'quiz': [
            Z('Repeats', 'How many rows did the naive function load from files holding 420?', ['580', '420', '340', '500'], 'Repeats and an old version were added.'),
            Z('Order', 'What did the idempotent function do with version 1 after version 2?', ['Skipped it as older', 'Wrote it', 'Failed', 'Merged both'], 'Newest version wins.'),
            Z('Limit', 'Why plan 4 runs rather than 3 for 40 minutes with a 15-minute limit?', ['To leave room for slow days', 'Because 3 is not enough on a normal day', 'To save cost', 'Because of memory'], '80% of the limit.'),
            Z('Concurrency', 'With 100 copies and 20 database connections, how many copies did useful work?', ['20', '100', '80', '50'], 'The database decides.'),
            Z('Cost', 'At what load did the two costs meet in the lab?', ['2,000 runs a day', '50 runs a day', '20,000 runs a day', 'Never'], 'With the made-up prices.'),
            Z('Delivery', 'What does at-least-once delivery mean?', ['An event may arrive more than once, but not zero times', 'Exactly once', 'At most once', 'Only in order'], 'Repeats are possible.')],
        'assignment': '<p>Design a serverless ingestion for a feed you know. Write the handler logic as plain code and test it with repeated, reordered and failing events. Choose concurrency from the slowest dependency, split any long work, and calculate the monthly cost per use and with fixed capacity at your volumes. Write half a page on what you would monitor.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: idempotent handler with tests 3, concurrency and limits 2, cost comparison 3, monitoring 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['At least once means sometimes twice.', 'Write per file and version; newest wins.', 'Use part of the time limit.', 'Concurrency follows the slowest dependency.', 'Steady load crosses the cost line.'],
        'terms': [('Serverless', 'Run and billed per use by the provider.'), ('Cloud-native', 'Managed, automated, replaceable.'), ('At-least-once', 'Events may repeat.'), ('Concurrency', 'Copies running at once.'), ('Crossing point', 'Load where per-use and fixed cost meet.')],
        'configs': [('Time limit', 'plan to about 80%', 'Check current provider limits'), ('Concurrency', 'smallest downstream limit', 'With a queue'), ('Processed versions', 'durable table, unique key', 'Outside the function')],
        'practices': ['Test with repeated and reordered events.', 'Put cost next to duration on dashboards.', 'Keep logic out of platform wrappers.'],
        'talking': ['At least once means sometimes twice.', 'The platform scaled. The database did not.', 'Pay per use is cheap until you use it all the time.']},
    'references': [
        {'title': 'Amazon S3 event notifications', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html', 'version': 'current', 'note': 'States that notifications are delivered at least once.'},
        {'title': 'AWS Lambda quotas', 'url': 'https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html', 'version': 'current', 'note': 'Current limits for run time, memory and concurrency. They change, so check before planning.'},
        {'title': 'CNCF cloud native definition', 'url': 'https://github.com/cncf/toc/blob/main/DEFINITION.md', 'version': 'current', 'note': 'A short, vendor-neutral definition.'}],
}
