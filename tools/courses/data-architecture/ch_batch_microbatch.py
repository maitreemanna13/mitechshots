"""Chapter: Batch, micro-batch or continuous (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Spark 3.5 Structured Streaming guide (triggers, continuous processing) and the Apache Flink
documentation (execution mode, network buffers, checkpointing); explanations, code, examples and diagrams are
original. Lab code: tools/course_code/processing_models, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'batch-microbatch-continuous',
    'title': 'Batch, Micro-batch or Continuous: Choosing a Processing Model',
    'description': 'How scheduled batch, micro-batch and per-record processing differ in latency, cost and '
                   'guarantees, and how to choose from the freshness the business needs.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (PySpark 3.5.0, Java 8) for the Spark lab; the latency model is plain Python 3.10. '
                'Flink settings refer to the stable documentation.',
    'lab_minutes': 50,
    'prerequisites': [
        'Spark Structured Streaming, Apache Flink and PyFlink, and Exactly-Once Semantics (earlier in this module).',
    ],
    'objectives': [
        'Show that batch, micro-batch and incremental scheduled runs give the same answer on the same data.',
        'Explain Spark\'s triggers and what its continuous mode supports.',
        'Model when results appear under each processing model, from stated costs.',
        'Explain why a trigger shorter than the run time does not reduce latency.',
        'Choose a processing model from the freshness requirement, cost and operational load.',
    ],
    'why': '<p>"Real time" is often asked for when "every 15 minutes" would do, and the difference is a cluster that '
           'runs all day versus one that runs for minutes. The opposite mistake also happens: a nightly batch for a '
           'decision that needs seconds. The choice of processing model should come from how fresh the result must '
           'be, what it costs, and who runs it at 3 a.m.</p>'
           '<p>The lab first proves in Spark that one aggregation gives identical totals as a batch job, as four '
           'micro-batches, and as two scheduled incremental runs. It then models one day of events under five '
           'processing models, from costs you set, so the trade-offs can be seen and argued about with numbers you '
           'control.</p>',
    'roles': ['Data Architect', 'Streaming Engineer', 'Data Engineer'],
    'outcomes': [
        'A Spark proof that the processing model changes timing, not results.',
        'A latency and compute model you can rerun with your own costs.',
        'A decision method for choosing a processing model.',
    ],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Scheduled batch</strong>: a job runs at fixed times (nightly, hourly) over the data that has arrived.
Simple to run and cheap, but results are as old as the schedule.</li>
<li><strong>Micro-batch</strong>: a query runs continuously but processes data in small batches, every few seconds or
minutes. Spark Structured Streaming works this way by default.</li>
<li><strong>Per-record (continuous)</strong>: each event flows through the pipeline as soon as it arrives. Flink and
Kafka Streams work this way; Spark has an experimental continuous mode.</li>
<li><strong>Freshness</strong>: how old the newest result is allowed to be. It is the requirement; the processing model
is the means.</li>
</ul>''',
        'intermediate': '''
<p><strong>Same data, same answer.</strong> In the lab, four files totalled per account give
<code>acct-1 20, acct-2 50, acct-3 42, acct-4 61</code> whether read by <code>spark.read</code> in one job, by an
<code>availableNow</code> query in one micro-batch (10 rows), or by one in four micro-batches (3, 2, 3 and 2 rows).
The processing model changes when results appear and what each run costs, not what they are.</p>
<p><strong>Spark's triggers</strong> (Spark 3.5):</p>
<ul>
<li>No trigger: the next micro-batch starts as soon as the previous one finishes.</li>
<li><code>processingTime="1 minute"</code>: a micro-batch every minute; if a batch overruns, the next starts as soon
as it finishes.</li>
<li><code>availableNow=True</code> (Spark 3.3+): process everything available now, in as many micro-batches as rate
limits such as <code>maxFilesPerTrigger</code> allow, then stop. <code>once=True</code> is deprecated in its favour.</li>
<li><code>continuous="1 second"</code>: experimental per-record processing, where the interval is how often
progress is checkpointed.</li>
</ul>
<p><strong>Incremental scheduled runs.</strong> An <code>availableNow</code> query started by a scheduler keeps its
checkpoint between runs. In the lab, run 1 reads files 0 and 1 (5 rows); after files 2 and 3 arrive, run 2 reads only
those 5 new rows and its totals equal the full batch job. This gives batch-style cost with streaming-style
bookkeeping: no "which files have I processed" table to maintain.</p>''',
        'advanced': '''
<p><strong>What Spark's continuous mode accepts.</strong> The lab starts three continuous queries: a filter and
projection on the rate source is accepted; an aggregation is refused ("Continuous processing does not support
Aggregate operations"), and so is the file source. The Spark 3.5 guide lists map-like operations only, Kafka and
rate sources, Kafka, memory and console sinks, and at-least-once guarantees. It is a niche tool for low-latency
stateless routing; Flink is the usual choice when per-record processing with state is needed.</p>
<p><strong>The model's results</strong> (assumed costs: 0.05 s work per event, 3 s per micro-batch, 240 s per
scheduled job, 0.03 s extra per event when every event is committed on its own; 136,800 events, 1 per second with 15
per second from 10:00 to 11:00):</p>
<ul>
<li>Daily batch: 1 run, worst wait 26.0 h, 2.0 h of compute.</li>
<li>Hourly batch: 24 runs, worst wait 109.0 min, 3.5 h of compute, and the cluster only exists for those 3.5 h.</li>
<li>60 s micro-batch: worst wait 108.0 s, 3.1 h of compute, but the cluster is up for 24 h.</li>
<li>5 s micro-batch: p50 8.2 s, worst 23.2 s, but 16.0 h of compute, because 16,861 runs each pay the 3 s
overhead.</li>
<li>Per-record: p50 0.1 s, but at peak each second needs 1.20 s of work, so a backlog builds and the event arriving
at 10:59:59 waits 12.0 min.</li>
</ul>
<p>Two lessons generalise even though the numbers are assumptions. A trigger shorter than the run time does not
reduce latency: at peak the 5 s trigger settles at an 11.9 s cycle. And per-record processing only stays fast while
capacity exceeds the peak rate; batching amortises per-run costs, so it absorbs peaks more cheaply.</p>''',
        'architect': '''
<p><strong>Start from the decision, not the technology.</strong> Ask what action the result drives and how stale it
can be before that action is wrong: blocking a fraudulent card (sub-second to seconds), updating stock on a website
(seconds to a minute), refreshing a sales dashboard (15 minutes to an hour), finance close (daily). Each step down that
list removes an always-on service.</p>
<p><strong>End-to-end freshness is a chain.</strong> Source capture delay (CDC lag, producer batching), transport (Kafka
consumer lag), processing (trigger and run time, or Flink's network buffer timeout, set with <code>setBufferTimeout</code>,
default 100 ms), and visibility at the sink. With transactional exactly-once sinks, results become visible only when
the transaction commits: in Flink that is on checkpoint completion, so readers using <code>read_committed</code> see
data at most once per checkpoint interval. A 50 ms operator behind a 1-minute checkpoint gives minute-level
freshness.</p>
<p><strong>Cost and operations.</strong> Streaming jobs need on-call ownership, upgrade procedures with state
(savepoints), and monitoring for lag and state. Scheduled incremental jobs (Spark <code>availableNow</code>, or Flink's
batch execution mode over bounded inputs) reuse streaming code with batch operations. A common pattern is one codebase
run two ways: continuously for the few outputs that need it, on a schedule for the rest.</p>
<p><strong>Lambda versus Kappa.</strong> Running separate batch and streaming code paths (Lambda) doubles logic that
must agree. Kappa keeps one streaming path and reprocesses by replaying the log. With engines that run the same code in
batch and streaming, the practical goal is one definition of the logic, executed in whichever mode each output needs,
with a batch reference to check the stream.</p>''',
    },
    'diagrams': [
        {
            'id': 'models-timeline',
            'title': 'When results appear under each model',
            'caption': 'The same events (dots) processed three ways. Bars are runs; results appear at the end of a '
                       'run.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Processing model timeline</title>
<desc id="mt-d">Scheduled batch: one long run after the period, so results arrive late. Micro-batch: short runs at regular intervals, each processing the events since the last run. Per-record: each event processed on arrival, with results almost immediately while capacity lasts.</desc>
<g class="dg-txt"><text x="10" y="45">scheduled batch</text><text x="10" y="105">micro-batch</text><text x="10" y="165">per-record</text></g>
<g class="dg-line"><line x1="150" y1="50" x2="630" y2="50"/><line x1="150" y1="110" x2="630" y2="110"/><line x1="150" y1="170" x2="630" y2="170"/></g>
<g class="dg-mut"><circle cx="170" cy="50" r="4"/><circle cx="230" cy="50" r="4"/><circle cx="300" cy="50" r="4"/><circle cx="380" cy="50" r="4"/>
<circle cx="170" cy="110" r="4"/><circle cx="230" cy="110" r="4"/><circle cx="300" cy="110" r="4"/><circle cx="380" cy="110" r="4"/>
<circle cx="170" cy="170" r="4"/><circle cx="230" cy="170" r="4"/><circle cx="300" cy="170" r="4"/><circle cx="380" cy="170" r="4"/></g>
<rect class="dg-warn" x="450" y="36" width="170" height="28" rx="3"/><text class="dg-txt" x="460" y="55">one run, late results</text>
<g class="dg-acc"><rect x="250" y="98" width="30" height="24" rx="3"/><rect x="330" y="98" width="30" height="24" rx="3"/><rect x="410" y="98" width="30" height="24" rx="3"/>
<rect x="172" y="160" width="10" height="20" rx="2"/><rect x="232" y="160" width="10" height="20" rx="2"/><rect x="302" y="160" width="10" height="20" rx="2"/><rect x="382" y="160" width="10" height="20" rx="2"/></g>
<text class="dg-mut" x="460" y="115">each run pays overhead</text><text class="dg-mut" x="460" y="175">fast while capacity lasts</text>
</svg>''',
        },
        {
            'id': 'model-results',
            'title': 'The lab\'s model: worst wait against compute and cluster time',
            'caption': 'From the lab, under its stated assumptions. Change the assumptions and rerun before using '
                       'any figure.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="mr-t mr-d" class="dg">
<title id="mr-t">Model results</title>
<desc id="mr-d">Daily batch: worst wait 26.0 hours, compute 2.0 hours, cluster up 2.0 hours. Hourly batch: 109.0 minutes, 3.5 hours, 3.5 hours. Micro-batch 60 seconds: 108.0 seconds, 3.1 hours, 24 hours. Micro-batch 5 seconds: 23.2 seconds, 16.0 hours, 24 hours. Per-record: 12.0 minutes at peak, 3.0 hours, 24 hours.</desc>
<g class="dg-txt"><text x="10" y="28">model</text><text x="230" y="28">worst wait</text><text x="370" y="28">compute</text><text x="490" y="28">cluster up</text></g>
<g class="dg-mut"><text x="10" y="62">daily batch</text><text x="230" y="62">26.0 h</text><text x="370" y="62">2.0 h</text><text x="490" y="62">2.0 h</text>
<text x="10" y="97">hourly batch</text><text x="230" y="97">109.0 min</text><text x="370" y="97">3.5 h</text><text x="490" y="97">3.5 h</text>
<text x="10" y="132">micro-batch, 60 s</text><text x="230" y="132">108.0 s</text><text x="370" y="132">3.1 h</text><text x="490" y="132">24.0 h</text>
<text x="10" y="167">micro-batch, 5 s</text><text x="230" y="167">23.2 s</text><text x="490" y="167">24.0 h</text>
<text x="10" y="202">per-record</text><text x="370" y="202">3.0 h</text><text x="490" y="202">24.0 h</text></g>
<rect class="dg-warn" x="365" y="150" width="70" height="24" rx="3"/><text class="dg-txt" x="372" y="167">16.0 h</text>
<rect class="dg-warn" x="225" y="185" width="120" height="24" rx="3"/><text class="dg-txt" x="232" y="202">12.0 min (peak)</text>
</svg>''',
        },
        {
            'id': 'freshness-chain',
            'title': 'End-to-end freshness is a chain',
            'caption': 'The slowest link sets the freshness users see. A fast operator cannot hide a slow commit.',
            'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="fc-t fc-d" class="dg">
<title id="fc-t">Freshness chain</title>
<desc id="fc-d">Source capture, then transport and consumer lag, then processing trigger or buffer timeout, then sink commit and visibility, then the reader. Each adds delay.</desc>
<g class="dg-box"><rect x="10" y="40" width="110" height="50" rx="4"/><rect x="140" y="40" width="110" height="50" rx="4"/><rect x="270" y="40" width="110" height="50" rx="4"/><rect x="530" y="40" width="100" height="50" rx="4"/></g>
<rect class="dg-warn" x="400" y="40" width="110" height="50" rx="4"/>
<g class="dg-txt"><text x="20" y="62">source</text><text x="150" y="62">transport</text><text x="280" y="62">processing</text><text x="410" y="62">sink commit</text><text x="540" y="62">reader</text></g>
<g class="dg-mut"><text x="20" y="80">CDC lag</text><text x="150" y="80">consumer lag</text><text x="280" y="80">trigger, run</text><text x="410" y="80">checkpoint</text><text x="540" y="80">refresh</text></g>
<g class="dg-line"><line x1="120" y1="65" x2="140" y2="65"/><line x1="250" y1="65" x2="270" y2="65"/><line x1="380" y1="65" x2="400" y2="65"/><line x1="510" y1="65" x2="530" y2="65"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Prove in Spark that the processing model changes timing but not results, then model latency and '
                'compute under assumptions you control.',
        'setup': '<p>PySpark 3.5 and Java 8 or later for <code>spark_modes.py</code> (a few minutes). '
                 '<code>models_lab.py</code> and the tests need only Python.</p>',
        'steps': [
            '<strong>Run</strong> <code>python spark_modes.py</code>. Check that all three totals match and that run 2 '
            'reads only the new files.',
            '<strong>Read</strong> the assumptions at the top of <code>models_lab.py</code>. Before running, predict '
            'which model has the lowest worst-case wait.',
            '<strong>Run</strong> <code>python models_lab.py</code> and explain why the per-record model is not the '
            'answer to your prediction.',
            '<strong>Change</strong> <code>PER_RECORD_EXTRA</code> to 0.01 and rerun. What changes at the peak?',
            '<strong>Run</strong> <code>python -m unittest test_models.py</code>.',
        ],
        'code': [
            {'title': 'spark_modes.py', 'lang': 'python', 'status': 'tested',
             'file': 'processing_models/spark_modes.py', 'output': 'processing_models/spark_modes'},
            {'title': 'models.py', 'lang': 'python', 'status': 'tested', 'file': 'processing_models/models.py'},
            {'title': 'models_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'processing_models/models_lab.py', 'output': 'processing_models/models_lab'},
            {'title': 'test_models.py', 'lang': 'python', 'status': 'tested',
             'file': 'processing_models/test_models.py'},
        ],
        'verify': '''<ul>
<li>All three Spark totals are <code>acct-1 20, acct-2 50, acct-3 42, acct-4 61</code>; input rows per batch [10]
and [3, 2, 3, 2].</li>
<li>Scheduled run 2 reads 5 rows and its totals equal the batch job.</li>
<li>Continuous mode accepts the map and filter query and refuses the aggregation and the file source.</li>
<li>Model: 60 s micro-batch worst wait 108.0 s; 5 s micro-batch 16.0 h of compute; per-record worst wait 12.0 min,
for the event arriving at 10:59:59.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a 15-minute scheduled incremental model with a 60 s job start and compare it with the 60 s micro-batch.</li>
<li>Give the per-record model two workers and find the smallest per-event cost that clears the peak.</li>
<li>Add a third scheduled run to <code>spark_modes.py</code> with no new files and check how many batches it
runs.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-overbuilt',
            'title': 'A streaming platform for a dashboard read twice a day',
            'industry': 'Retail',
            'kind': 'Design review',
            'context': 'A team built always-on streaming jobs to feed a regional sales dashboard.',
            'architecture': 'Kafka, Spark Structured Streaming with a 30 s trigger, a warehouse sink.',
            'volume': 'Illustrative.',
            'problem': 'Compute cost and on-call load were high; users opened the dashboard in the morning and '
                       'afternoon.',
            'symptoms': '<ul><li>Cluster up 24 hours a day.</li><li>Pages at night for a dashboard nobody was '
                        'reading.</li></ul>',
            'impact': 'Cost and fatigue with no business benefit.',
            'investigation': '<ol><li>Asked users how stale the figures could be: one hour was fine.</li><li>Checked '
                             'dashboard access times.</li></ol>',
            'root_cause': 'Processing model chosen from technology preference, not the freshness requirement.',
            'mitigation': 'Increased the trigger interval.',
            'solution': 'The same query run hourly with availableNow from a scheduler, keeping its checkpoint.',
            'steps': '<ol><li>Change the trigger.</li><li>Schedule hourly.</li><li>Alert on missed runs rather than '
                     'on lag.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Same query, scheduled',
                     'src': '''(sales_totals.writeStream
    .outputMode("complete")
    .option("checkpointLocation", "s3://bucket/checkpoints/sales_totals")
    .trigger(availableNow=True)      # was processingTime="30 seconds"
    .toTable("gold.sales_totals"))'''},
            'alternatives': '<ul><li>A plain batch job with a high-water-mark table.</li></ul>',
            'tradeoffs': 'Results up to an hour plus run time old.',
            'validation': 'Totals match the streaming version over a week.',
            'monitoring': 'Run success and duration.',
            'interview': '"We kept the streaming code and changed the trigger; freshness came from the requirement."',
        },
        {
            'id': 'sc-short-trigger',
            'title': 'A shorter trigger that made things slower',
            'industry': 'Telecoms',
            'kind': 'Incident',
            'context': 'To reduce latency, a team cut the trigger from 30 s to 2 s.',
            'architecture': 'Spark Structured Streaming from Kafka to a Delta table.',
            'volume': 'Illustrative.',
            'problem': 'Latency did not fall; the table filled with small files and reads slowed.',
            'symptoms': '<ul><li>Batch duration above 2 s; batches ran back to back.</li><li>Thousands of small '
                        'files per hour.</li></ul>',
            'impact': 'Higher cost and slower downstream queries.',
            'investigation': '<ol><li>Compared batch duration with the trigger.</li><li>Looked at durationMs by '
                             'phase: fixed overhead dominated.</li></ol>',
            'root_cause': 'Each micro-batch pays fixed costs; a trigger shorter than the run time only removes '
                          'idle time.',
            'mitigation': 'Restored a 30 s trigger.',
            'solution': 'Trigger set just above the peak run time; compaction scheduled; the one output needing '
                        'seconds moved to a stateless per-record path.',
            'steps': '<ol><li>Measure run time at peak.</li><li>Set trigger.</li><li>Compact.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s version of this',
                     'src': '''5 s trigger at peak: 303 runs in the hour, average cycle 11.9 s
16,861 runs in the day, each paying 3 s overhead: 16.0 h of compute'''},
            'alternatives': '<ul><li>Flink for the low-latency output.</li></ul>',
            'tradeoffs': 'Two engines to operate if Flink is added.',
            'validation': 'Latency percentiles before and after.',
            'monitoring': 'Batch duration against trigger interval.',
            'interview': '"The trigger is a minimum interval, not a latency target."',
        },
        {
            'id': 'sc-fraud-split',
            'title': 'Different freshness for different outputs',
            'industry': 'Banking',
            'kind': 'Design',
            'context': 'Card transactions fed a fraud decision, customer notifications and finance reports.',
            'architecture': 'Kafka topics from the card platform.',
            'volume': 'Illustrative.',
            'problem': 'One processing model was proposed for all three outputs.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Either too slow for fraud or too costly for finance.',
            'investigation': '<ol><li>Freshness per output: fraud under a second, notifications under a minute, '
                             'finance daily.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Fraud scoring per record in Flink with keyed state; notifications in a 30 s micro-batch; '
                        'finance as a nightly incremental batch reading the same topics, reconciled against the '
                        'ledger.',
            'steps': '<ol><li>Freshness per output.</li><li>Model per output.</li><li>Shared event contracts.</li>'
                     '</ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Decision record',
                     'src': '''output          freshness   model
fraud decision  < 1 s       per-record, keyed state
notification    < 1 min     micro-batch, 30 s trigger
finance report  daily       scheduled incremental batch'''},
            'alternatives': '<ul><li>One Flink job for everything (higher operational load for finance).</li></ul>',
            'tradeoffs': 'Several jobs to keep consistent.',
            'validation': 'Daily reconciliation between outputs.',
            'monitoring': 'Freshness per output against its target.',
            'interview': '"Freshness is set per output, and each output gets the cheapest model that meets it."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['models'], 'format': 'Conceptual',
         'q': 'What is the difference between micro-batch and per-record processing?',
         'hint': 'Grouping.', 'solution': 'Micro-batch processes the events that arrived since the last run as a '
                                          'small batch; per-record processes each event as it arrives.',
         'why': 'Different latency and overhead.', 'alternatives': 'Scheduled batch.',
         'mistakes': 'Thinking micro-batch is not streaming.', 'interview': 'Batches versus records.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['spark'], 'format': 'Multiple choice',
         'q': 'Which Spark trigger processes everything available and then stops?',
         'options': ['processingTime', 'availableNow', 'continuous', 'No trigger'], 'answer': 1,
         'hint': 'Spark 3.3.', 'solution': 'availableNow.', 'why': 'For scheduled incremental runs.',
         'alternatives': 'once (deprecated).', 'mistakes': 'Using processingTime with a scheduler.',
         'interview': 'availableNow for scheduled streaming.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['results'], 'format': 'Conceptual',
         'q': 'Does the processing model change the result of an aggregation over the same data?',
         'hint': 'Lab section 1.', 'solution': 'No. In the lab, one batch job, one micro-batch and four micro-batches '
                                              'give identical totals; only timing and cost differ.',
         'why': 'Same logic, same input.', 'alternatives': 'Late data handling can differ.',
         'mistakes': 'Assuming streaming is approximate.', 'interview': 'Timing, not results.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['freshness'], 'format': 'Conceptual',
         'q': 'What should decide the processing model?',
         'hint': 'Requirement.', 'solution': 'How fresh the result must be for the decision it drives, then cost and '
                                             'operational load.',
         'why': 'Freshness is the requirement.', 'alternatives': 'None.', 'mistakes': 'Technology preference.',
         'interview': 'Start from the decision.', 'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using models.py, what are the latencies and run count for events at 0, 1 and 10 s with a 10 s '
              'trigger, 2 s overhead and 0.5 s per event?',
         'hint': 'Arrivals strictly before the start.',
         'solution': "from models import run_batches\n"
                     "r = run_batches([0, 1, 10], 10, 2, 0.5)\n"
                     "print(r['latencies'], r['runs'])",
         'output': '[13.0, 12.0, 12.5] 2',
         'why': 'The event at 10 s misses the run starting at 10 s.', 'alternatives': 'None.',
         'mistakes': 'Including the event at the boundary.', 'interview': 'Wait plus run time.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['trigger'], 'format': 'Scenario',
         'q': 'Runs take 12 s at peak. Will a 5 s trigger give lower latency than a 15 s trigger at peak?',
         'hint': 'Overrun.', 'solution': 'Not much: with 5 s the runs go back to back, so the cycle is set by run '
                                         'time, and each extra run adds overhead. In the lab the 5 s trigger settles '
                                         'at 11.9 s at peak.',
         'why': 'The trigger is a minimum interval.', 'alternatives': 'Reduce run time.',
         'mistakes': 'Treating the trigger as a latency target.', 'interview': 'Run time sets the floor.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['continuous'], 'format': 'Debugging',
         'q': 'A Spark query with trigger(continuous="1 second") fails to start with "does not support Aggregate '
              'operations". Why?',
         'hint': 'Supported operations.', 'solution': 'Spark\'s continuous mode supports only map-like operations '
                                                      '(select, filter and similar), Kafka and rate sources, and '
                                                      'Kafka, memory and console sinks.',
         'why': 'It is experimental and stateless.', 'alternatives': 'Micro-batch, or Flink.',
         'mistakes': 'Expecting full API support.', 'interview': 'Continuous is map-only.', 'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using models.py, what latencies does run_per_record give for arrivals 0, 0, 0 and 1 at 0.4 s per '
              'event?',
         'hint': 'Queue.', 'solution': "from models import run_per_record\n"
                                       "print(run_per_record([0, 0, 0, 1], 0.4)['latencies'])",
         'output': '[0.4, 0.8, 1.2000000000000002, 0.6000000000000001]',
         'why': 'Events at the same second queue; floating-point sums show in the output.',
         'alternatives': 'Round for display.', 'mistakes': 'Ignoring queueing.', 'interview': 'Bursts queue.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['sink'], 'format': 'Scenario',
         'q': 'A Flink job processes each event in milliseconds and writes to Kafka with exactly-once. Readers use '
              'read_committed. Checkpoints run every 60 s. How fresh are results for readers?',
         'hint': 'Commit.', 'solution': 'Up to about one checkpoint interval plus checkpoint duration, because the '
                                        'transaction commits on checkpoint completion and read_committed readers do '
                                        'not see uncommitted records.',
         'why': 'Visibility is at commit.', 'alternatives': 'Shorter checkpoints, or at-least-once with '
                                                             'idempotent readers.',
         'mistakes': 'Quoting operator latency as end-to-end.', 'interview': 'Freshness is a chain.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['cost'], 'format': 'Architecture design',
         'q': 'Hourly results are acceptable. Compare an always-on 60 s micro-batch with an hourly availableNow run.',
         'hint': 'Cluster time.', 'solution': 'Similar compute (3.1 h against 3.5 h in the lab\'s model, which '
                                              'assumes a 240 s job start), but the always-on query keeps a cluster '
                                              'for 24 h and needs on-call ownership; the hourly run exists only '
                                              'while it works. Same code and checkpoint either way.',
         'why': 'Cluster time and operations dominate.', 'alternatives': 'Serverless or shared clusters.',
         'mistakes': 'Comparing only compute.', 'interview': 'Same code, different trigger.',
         'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['peak'], 'format': 'Scenario',
         'q': 'Why did the per-record model have the worst wait of all streaming models in the lab?',
         'hint': 'Capacity.', 'solution': 'Its per-event cost (0.08 s) times the peak rate (15 per second) needs '
                                          '1.20 s of work per second, so a backlog grew all through the peak hour; '
                                          'micro-batches pay overhead per run, not per event, so they kept up.',
         'why': 'Batching amortises fixed costs.', 'alternatives': 'More parallelism.',
         'mistakes': 'Assuming per-record is always fastest.', 'interview': 'Fast only while capacity lasts.',
         'related': ['real-time-cdc/backpressure-dlq-replay']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['incremental'], 'format': 'Conceptual',
         'q': 'What does a scheduled availableNow query give you that a plain batch job does not?',
         'hint': 'Bookkeeping.', 'solution': 'The checkpoint records which input has been processed, so each run '
                                             'reads only new data and stateful logic continues from saved state, '
                                             'without a hand-built high-water-mark table.',
         'why': 'Exactly-once input tracking.', 'alternatives': 'Change data feeds, Auto Loader.',
         'mistakes': 'Deleting checkpoints between runs.', 'interview': 'Streaming bookkeeping, batch cost.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design processing for card fraud decisions, customer notifications and daily finance reports from '
              'the same events.',
         'hint': 'Per output.', 'solution': 'Set freshness per output; per-record keyed processing for fraud (Flink), '
                                            'micro-batch for notifications, scheduled incremental batch for finance; '
                                            'shared event contracts and a reconciliation between outputs.',
         'why': 'Each output gets the cheapest model that meets it.', 'alternatives': 'One engine for all.',
         'mistakes': 'One model for every output.', 'interview': 'Freshness per output.',
         'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['lambda'], 'format': 'Technology selection',
         'q': 'Lambda or Kappa for a new platform in 2026?',
         'hint': 'One logic definition.', 'solution': 'Prefer one definition of the logic, run in streaming or batch '
                                                      'mode per output (Kappa-style, with replay for reprocessing), '
                                                      'plus a batch reference check. Separate batch and streaming '
                                                      'code paths double the logic that must agree.',
         'why': 'Engines now run the same code both ways.', 'alternatives': 'Lambda where batch logic is '
                                                                           'fundamentally different.',
         'mistakes': 'Two codebases drifting apart.', 'interview': 'One logic, two modes.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['stakeholders'], 'format': 'Open-ended',
         'q': 'A product owner asks for "real time". How do you respond?',
         'hint': 'Questions.', 'solution': 'Ask what action uses the result and how stale it can be before that '
                                           'action is wrong; what happens if it is late; and how much it is worth. '
                                           'Then present the cheapest model that meets the answer, with its cost and '
                                           'operating load.',
         'why': '"Real time" means different things.', 'alternatives': 'None.',
         'mistakes': 'Building the fastest option by default.', 'interview': 'Translate into a freshness target.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Real time by default', 'why': 'Always-on cost and on-call load.', 'detect': 'Users read results '
                                                                                                'rarely.',
         'instead': 'Freshness per output.', 'caveat': 'Some outputs do need seconds.'},
        {'title': 'Trigger shorter than run time', 'why': 'More runs, same latency, more overhead.',
         'detect': 'Batch duration above trigger.', 'instead': 'Trigger above peak run time.', 'caveat': 'None.'},
        {'title': 'Quoting operator latency as end-to-end', 'why': 'Commit and consumer lag dominate.',
         'detect': 'Users see staler data than promised.', 'instead': 'Measure the whole chain.',
         'caveat': 'None.'},
        {'title': 'Using Spark continuous mode for stateful logic', 'why': 'Not supported.',
         'detect': 'Query refuses to start.', 'instead': 'Micro-batch or Flink.', 'caveat': 'Experimental mode.'},
    ],
    'decision': {
        'intro': 'Choose by freshness, then cost and operations.',
        'rows': [
            ('Daily or hourly freshness', 'Scheduled incremental batch (availableNow)', 'No always-on cluster.'),
            ('Minutes', 'Micro-batch with a trigger above peak run time', 'Simple, amortised overhead.'),
            ('Seconds with state', 'Flink per-record, or short micro-batches', 'On-call and state operations.'),
            ('Sub-second, stateless routing', 'Flink, Kafka Streams, or Spark continuous mode', 'Limited operations '
                                                                                                 'in Spark.'),
            ('Mixed needs', 'One logic, several modes', 'Reconcile outputs.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'availableNow:', 'options': ['Processes available data then stops', 'Runs every second',
                                               'Is per-record', 'Ignores the checkpoint'],
             'answer': 0, 'explain': 'Spark 3.3+.', 'topic': 'Triggers'},
            {'q': 'A trigger shorter than run time:', 'options': ['Runs batches back to back',
                                                                  'Halves latency', 'Fails the query',
                                                                  'Skips data'],
             'answer': 0, 'explain': 'Minimum interval.', 'topic': 'Triggers'},
            {'q': 'Spark continuous mode supports:', 'options': ['Map-like operations', 'Aggregations',
                                                                 'Stream-stream joins', 'File sources'],
             'answer': 0, 'explain': 'From the guide and the lab.', 'topic': 'Continuous'},
            {'q': 'With a transactional sink, freshness for read_committed readers is bounded by:',
             'options': ['The commit interval', 'Operator latency', 'CPU speed', 'Partition count'],
             'answer': 0, 'explain': 'Visibility at commit.', 'topic': 'Freshness'},
            {'q': 'Per-record processing falls behind when:', 'options': ['Work per second exceeds capacity',
                                                                          'Events are small',
                                                                          'Triggers are long',
                                                                          'Checkpoints are frequent'],
             'answer': 0, 'explain': 'Queueing.', 'topic': 'Capacity'},
            {'q': 'The processing model should be chosen from:', 'options': ['Required freshness', 'Team preference',
                                                                             'Newest engine', 'Data size only'],
             'answer': 0, 'explain': 'Requirement first.', 'topic': 'Design'},
        ],
        'assignment': '<p>For three outputs in a system you know, record the freshness each needs, the model you '
                      'would choose, and its cost and on-call implications. Use <code>models_lab.py</code> with your '
                      'own assumed costs to support one of the choices.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: requirements 3, choices 4, model use 3. Pass: 4 of 6 and '
                   '7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Same data, same answer; the model changes timing and cost.',
                  'availableNow + checkpoint = incremental scheduled runs.',
                  'Trigger is a minimum interval, not a latency target.',
                  'Spark continuous: map-like only, at-least-once, experimental.',
                  'Per-record is fast only while capacity exceeds the peak.',
                  'Freshness is a chain ending at sink visibility.'],
        'terms': [('Freshness', 'Age of the newest result.'), ('Micro-batch', 'Small batches of recent events.'),
                  ('Trigger', 'When Spark starts a micro-batch.'), ('availableNow', 'Process available data, '
                                                                                    'then stop.'),
                  ('Buffer timeout', 'Flink\'s maximum wait before sending a network buffer.'),
                  ('Kappa', 'One streaming path with replay for reprocessing.')],
        'configs': [('trigger(processingTime="1 minute")', '-', 'Micro-batch interval'),
                    ('trigger(availableNow=True)', '-', 'Scheduled incremental runs (Spark 3.3+)'),
                    ('trigger(continuous="1 second")', '-', 'Experimental continuous mode'),
                    ('env.set_buffer_timeout(ms)', '100 ms (Flink)', 'Latency versus throughput'),
                    ('execution.runtime-mode', 'STREAMING (Flink)', 'BATCH for bounded inputs')],
        'practices': ['Set freshness per output.', 'Trigger above peak run time.', 'Measure end-to-end freshness.',
                      'Keep one logic definition.'],
        'talking': ['"Real time" is a requirement to quantify.', 'Batching amortises fixed costs.',
                    'Visibility, not processing, sets freshness.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Structured Streaming guide - triggers',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html#triggers',
         'version': 'Spark 3.5.0', 'note': 'Processing-time, availableNow, once and continuous triggers.'},
        {'title': 'Apache Spark 3.5: Structured Streaming guide - continuous processing',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html'
                '#continuous-processing', 'version': 'Spark 3.5.0',
         'note': 'Supported queries, sources and sinks, and guarantees.'},
        {'title': 'Apache Flink documentation: Execution mode (batch and streaming)',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/execution_mode/',
         'version': 'stable', 'note': 'Running the same DataStream program in batch or streaming mode.'},
        {'title': 'Apache Flink documentation: Execution configuration',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/execution/execution_configuration/',
         'version': 'stable', 'note': 'Execution settings for DataStream programs.'},
    ],
}
