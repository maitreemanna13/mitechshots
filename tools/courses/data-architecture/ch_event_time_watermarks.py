"""Chapter: Event time, windows and watermarks (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Spark 3.5 Structured Streaming guide and the Apache Flink documentation on event time and
windows; explanations, code, examples and diagrams are original. Lab code: tools/course_code/spark_watermarks, run
by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'event-time-windows-watermarks',
    'title': 'Event Time, Windows and Watermarks',
    'description': 'Event time versus processing time, tumbling, sliding and session windows, and how watermarks '
                   'decide when results are final and which late events are dropped.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (PySpark 3.5.0, Java 8) for the measured lab; window definitions also match '
                'Flink\'s assigners. Window assignment code tested with Python 3.10.',
    'lab_minutes': 50,
    'prerequisites': [
        'Spark Structured Streaming and Apache Flink and PyFlink (earlier in this module).',
    ],
    'objectives': [
        'Explain event time, processing time and why results must use event time.',
        'Assign events to tumbling, sliding and session windows.',
        'Explain how Spark computes and uses the watermark, batch by batch.',
        'Predict when append and update modes emit window results.',
        'Choose a watermark delay from measured lateness, and handle data later than it.',
    ],
    'why': '<p>Events arrive late and out of order: phones go offline, partitions lag, producers retry. A count of '
           '"payments between 10:00 and 10:05" must count payments that happened then, not payments that arrived '
           'then. Watermarks are how a streaming engine decides when it has waited long enough.</p>'
           '<p>The lab feeds five micro-batches with late events into Spark and prints, for every batch, the '
           'watermark used, the rows dropped, and the windows emitted in append and update modes. Every number in '
           'this chapter comes from that run.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Analytics Engineer'],
    'outcomes': [
        'A batch-by-batch trace of watermarks, emissions and drops.',
        'Tested window assignment functions.',
        'A method for choosing a watermark delay.',
    ],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Event time</strong>: when something happened, carried in the record (a payment timestamp).</li>
<li><strong>Processing time</strong>: when the engine sees it. Replaying yesterday's data gives different processing
times but the same event times.</li>
<li><strong>Window</strong>: a time range used to group events. <strong>Tumbling</strong> windows are fixed and do
not overlap (10:00 to 10:05, 10:05 to 10:10). <strong>Sliding</strong> (hopping) windows have a size and a slide and
overlap, so one event belongs to several. <strong>Session</strong> windows group events separated by less than a gap
and have no fixed length.</li>
<li><strong>Watermark</strong>: the engine's estimate of how far event time has progressed: "I do not expect events
older than this any more". It lets the engine finish windows and discard their state.</li>
</ul>''',
        'intermediate': '''
<p><strong>Window assignment</strong> (from the lab, times in seconds after 10:00, windows are [start, end)):
an event at 290 s is in tumbling window [0, 300); with a 300 s size and 60 s slide it is in five sliding windows;
events at 10, 90, 180, 290, 330, 360, 660 and 720 with a 120 s gap form two sessions, [10, 480) and [660, 840).</p>
<p><strong>Spark's watermark</strong> is the largest event time seen so far minus the delay you set with
<code>withWatermark("ts", "2 minutes")</code>. It is computed at the end of each micro-batch and used by the
<em>next</em> batch. In the lab, batch 0's largest time is 10:04:50, so batch 1 uses 10:02:50; batch 1's is 10:06:00,
so batch 2 uses 10:04:00, and so on.</p>
<p><strong>Append mode</strong> emits a window once, when the watermark passes its end: windows 10:00-10:05 and
10:05-10:10 come out together in batch 3 (watermark 10:10); 10:10-10:15 comes out in batch 4. Append output is final
but arrives at least one delay late.</p>
<p><strong>Update mode</strong> emits a window every time it changes: 10:00-10:05 appears with 3, then 4, 5 and 6
events as batches arrive. The sink must overwrite (upsert) by window. Results are early but provisional.</p>''',
        'advanced': '''
<p><strong>What "late" means in Spark.</strong> Spark guarantees that data later than the watermark delay
<em>can</em> still be dropped, and that data within it is never dropped. In between, it keeps whatever window state
still exists. The lab shows all three cases:</p>
<ul>
<li>10:03:00 in batch 1 (watermark 10:02:50): within the delay, counted.</li>
<li>10:02:00 in batch 2 (watermark 10:04:00): behind the watermark, but its window (ending 10:05) is still open, so it
is counted.</li>
<li>10:04:00 in batch 3 (watermark 10:10:00): its window is finalised <em>in this batch</em>, after this batch's input
is aggregated, so it is still counted (the window emits 6).</li>
<li>10:01:00 in batch 4 (watermark 10:18:00): its window's state was removed in batch 3, so the row is dropped and
<code>numRowsDroppedByWatermark</code> reports 1.</li>
</ul>
<p>So the delay is a lower bound on what is accepted, not an exact cut-off. Design for "within the delay: always
counted; beyond it: possibly dropped".</p>
<p><strong>No-data batches.</strong> When the watermark moves, Spark runs a batch even without new input so that
append mode can emit finished windows and state can be cleaned: batch 5 in the lab. With
<code>availableNow</code>, the query emits what the final watermark allows, then stops; windows still open stay in
state until the next run.</p>
<p><strong>Watermarks with several inputs.</strong> In joins and unions Spark uses the minimum of the inputs'
watermarks by default (<code>spark.sql.streaming.multipleWatermarkPolicy=min</code>), so a slow input holds all
results back. Flink does the same across parallel source partitions; an idle partition can stop the watermark unless
idleness is configured (<code>withIdleness</code>).</p>''',
        'architect': '''
<p><strong>Choosing the delay.</strong> Measure lateness (processing time minus event time, or better, how far behind
the running maximum event time each record arrives) over weeks, including incidents. Choose the delay to cover the
percentile you need, and decide explicitly what happens to the rest. A longer delay means later final results and more
state; a shorter delay means more dropped or corrected data.</p>
<p><strong>Handling data beyond the delay.</strong> Options: send it to a side output or late table (Flink side
outputs for late data; in Spark, compare event time with the current watermark before aggregating and route late rows
to another sink); recompute affected windows in a scheduled batch job; or use update mode with an upsert sink and a
long state retention when corrections are expected.</p>
<p><strong>Event time end to end.</strong> Producers must set event time at the source, not at ingestion. Clock skew
between devices adds apparent lateness; sanitise timestamps that are in the future. Store both event and ingestion
time so lateness can be measured later.</p>
<p><strong>Per-key versus global progress.</strong> Spark and Flink watermarks are global per operator, not per key. A
device that sends data hours late will be dropped while others are on time. If per-device delays differ widely,
consider processing per device with timers, or a batch correction path.</p>''',
    },
    'diagrams': [
        {
            'id': 'window-types',
            'title': 'Tumbling, sliding and session windows',
            'caption': 'The same events grouped three ways. Sliding windows overlap; sessions end after a gap.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="wt-t wt-d" class="dg">
<title id="wt-t">Window types</title>
<desc id="wt-d">Tumbling: back-to-back windows 10:00 to 10:05 and 10:05 to 10:10. Sliding: windows of 5 minutes starting every minute, overlapping. Session: events close together form one session; a gap of at least 2 minutes starts a new one.</desc>
<g class="dg-txt"><text x="10" y="45">tumbling</text><text x="10" y="110">sliding</text><text x="10" y="175">session</text></g>
<g class="dg-acc"><rect x="110" y="28" width="250" height="26" rx="2"/><rect x="360" y="28" width="250" height="26" rx="2"/></g>
<g class="dg-mut"><text x="116" y="46">10:00-10:05</text><text x="366" y="46">10:05-10:10</text></g>
<g class="dg-box"><rect x="110" y="80" width="250" height="14" rx="2"/><rect x="160" y="96" width="250" height="14" rx="2"/><rect x="210" y="112" width="250" height="14" rx="2"/></g>
<text class="dg-mut" x="470" y="110">5 min, every 1 min</text>
<g class="dg-warn"><rect x="115" y="160" width="230" height="26" rx="2"/><rect x="440" y="160" width="140" height="26" rx="2"/></g>
<g class="dg-mut"><text x="121" y="178">session 1</text><text x="446" y="178">session 2</text><text x="355" y="178">gap</text></g>
</svg>''',
        },
        {
            'id': 'watermark-trace',
            'title': 'Batch by batch: watermark and emissions (append mode)',
            'caption': 'From the lab. The watermark used in a batch comes from the previous batch\'s largest event '
                       'time minus 2 minutes.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="wm-t wm-d" class="dg">
<title id="wm-t">Watermark trace</title>
<desc id="wm-d">Batch 0: no watermark, nothing emitted. Batch 1: watermark 10:02:50. Batch 2: watermark 10:04:00. Batch 3: watermark 10:10:00, windows 10:00 to 10:05 with 6 events and 10:05 to 10:10 with 2 events emitted. Batch 4: watermark 10:18:00, one row dropped, window 10:10 to 10:15 with 2 events emitted. Batch 5: no input, watermark 10:19:00.</desc>
<g class="dg-txt"><text x="10" y="30">batch</text><text x="80" y="30">watermark</text><text x="200" y="30">emitted</text><text x="520" y="30">dropped</text></g>
<g class="dg-mut"><text x="10" y="60">0</text><text x="80" y="60">none</text><text x="200" y="60">-</text><text x="520" y="60">0</text>
<text x="10" y="90">1</text><text x="80" y="90">10:02:50</text><text x="200" y="90">-</text><text x="520" y="90">0</text>
<text x="10" y="120">2</text><text x="80" y="120">10:04:00</text><text x="200" y="120">-</text><text x="520" y="120">0</text>
<text x="10" y="150">3</text><text x="80" y="150">10:10:00</text><text x="520" y="150">0</text>
<text x="10" y="180">4</text><text x="80" y="180">10:18:00</text>
<text x="10" y="210">5</text><text x="80" y="210">10:19:00</text><text x="200" y="210">- (no-data batch)</text><text x="520" y="210">0</text></g>
<rect class="dg-acc" x="195" y="136" width="300" height="22" rx="3"/><text class="dg-txt" x="202" y="152">10:00-10:05: 6, 10:05-10:10: 2</text>
<rect class="dg-acc" x="195" y="166" width="140" height="22" rx="3"/><text class="dg-txt" x="202" y="182">10:10-10:15: 2</text>
<rect class="dg-warn" x="515" y="166" width="40" height="22" rx="3"/><text class="dg-txt" x="530" y="182">1</text>
</svg>''',
        },
        {
            'id': 'late-cases',
            'title': 'Four late events, four outcomes',
            'caption': 'The delay is a guarantee for data within it, not an exact cut-off for data beyond it.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="lc-t lc-d" class="dg">
<title id="lc-t">Late event outcomes</title>
<desc id="lc-d">10:03 in batch 1 is within the delay and counted. 10:02 in batch 2 is behind the watermark but its window is open: counted. 10:04 in batch 3 arrives as its window is finalised in that batch: counted. 10:01 in batch 4 arrives after its window state was removed: dropped.</desc>
<g class="dg-acc"><rect x="10" y="20" width="620" height="34" rx="3"/><rect x="10" y="62" width="620" height="34" rx="3"/><rect x="10" y="104" width="620" height="34" rx="3"/></g>
<rect class="dg-warn" x="10" y="146" width="620" height="34" rx="3"/>
<g class="dg-txt"><text x="20" y="42">10:03 in batch 1 (watermark 10:02:50): within the delay - counted</text>
<text x="20" y="84">10:02 in batch 2 (watermark 10:04): window still open - counted</text>
<text x="20" y="126">10:04 in batch 3 (watermark 10:10): window closes this batch - counted</text>
<text x="20" y="168">10:01 in batch 4 (watermark 10:18): window state gone - dropped</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Trace Spark\'s watermark, window emissions and late-row drops batch by batch in append and update '
                'modes, and test window assignment in Python.',
        'setup': '<p>PySpark 3.5 and Java 8 or later. Input files and checkpoints are written to a temporary folder. '
                 'Expect a few minutes: two queries of six micro-batches each.</p>',
        'steps': [
            '<strong>Read <code>FILES</code></strong> in <code>watermark_lab.py</code> and predict, for each batch, '
            'the watermark it will use.',
            '<strong>Run</strong> <code>python watermark_lab.py</code>.',
            '<strong>Check</strong> your predicted watermarks against the table.',
            '<strong>Explain</strong> each of the four late events\' outcomes.',
            '<strong>Note</strong> the comment in <code>capture</code>: a second action inside foreachBatch re-runs the '
            'batch. Then run <code>python -m unittest test_windows.py</code>.',
        ],
        'code': [
            {'title': 'windows.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_watermarks/windows.py'},
            {'title': 'watermark_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_watermarks/watermark_lab.py', 'output': 'spark_watermarks/watermark_lab'},
            {'title': 'test_windows.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_watermarks/test_windows.py'},
        ],
        'verify': '''<ul>
<li>Watermarks used: none, 10:02:50, 10:04:00, 10:10:00, 10:18:00, 10:19:00.</li>
<li>Append: 10:00-10:05 (6) and 10:05-10:10 (2) in batch 3; 10:10-10:15 (2) in batch 4.</li>
<li>Update: 10:00-10:05 emitted four times, with 3, 4, 5 and 6 events.</li>
<li>One row dropped, in batch 4.</li>
<li>Sessions with a 120 s gap: [10, 480) and [660, 840).</li>
</ul>''',
        'extend': '''<ul>
<li>Change the delay to 30 seconds and to 10 minutes; record what changes.</li>
<li>Route rows older than the current watermark to a separate late-data sink in foreachBatch.</li>
<li>Replace the tumbling window with <code>session_window("ts", "2 minutes")</code>.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-offline-devices',
            'title': 'Mobile payments missing from minute totals',
            'industry': 'Payments',
            'kind': 'Data quality',
            'context': 'Payments made in areas with poor signal were uploaded minutes later.',
            'architecture': 'Spark streaming windows with a 1-minute watermark, append mode.',
            'volume': 'Illustrative.',
            'problem': 'Totals were lower than the ledger.',
            'symptoms': '<ul><li>numRowsDroppedByWatermark above zero every batch.</li></ul>',
            'impact': 'Reconciliation breaks.',
            'investigation': '<ol><li>Plot lateness distribution from event and ingestion times.</li></ol>',
            'root_cause': 'The delay was shorter than real lateness.',
            'mitigation': 'Raise the delay.',
            'solution': 'Delay set to the 99.9th percentile of lateness; later rows to a late table merged by a '
                        'daily correction job.',
            'steps': '<ol><li>Measure.</li><li>Set delay.</li><li>Late path.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Measure lateness',
                     'src': '''lateness = (events
    .withColumn("late_s", F.col("ingest_ts").cast("long") - F.col("event_ts").cast("long"))
    .agg(F.percentile_approx("late_s", [0.5, 0.99, 0.999]).alias("p")))'''},
            'alternatives': '<ul><li>Update mode with upserts.</li></ul>',
            'tradeoffs': 'Later final results.',
            'validation': 'Totals match the ledger.',
            'monitoring': 'Dropped rows per batch.',
            'interview': '"We sized the watermark from measured lateness and kept a correction path for the rest."',
        },
        {
            'id': 'sc-idle-partition',
            'title': 'Dashboards frozen overnight',
            'industry': 'Retail',
            'kind': 'Incident',
            'context': 'One Kafka partition carried a store region that closed at night.',
            'architecture': 'Flink job with per-partition watermarks.',
            'volume': 'Illustrative.',
            'problem': 'No window results emitted until the region reopened.',
            'symptoms': '<ul><li>Watermark stuck at the idle partition\'s last event.</li></ul>',
            'impact': 'Stale dashboards.',
            'investigation': '<ol><li>Watermark per source subtask in the Flink UI.</li></ol>',
            'root_cause': 'The operator watermark is the minimum across inputs.',
            'mitigation': 'Restart did not help.',
            'solution': 'Configure source idleness so idle partitions are excluded from the minimum.',
            'steps': '<ol><li>Add withIdleness.</li></ol>',
            'code': {'lang': 'python', 'status': 'untested', 'title': 'PyFlink watermark strategy with idleness',
                     'src': '''from pyflink.common import Duration, WatermarkStrategy

strategy = (WatermarkStrategy
            .for_bounded_out_of_orderness(Duration.of_minutes(2))
            .with_idleness(Duration.of_minutes(5)))'''},
            'alternatives': '<ul><li>Heartbeat events per partition.</li></ul>',
            'tradeoffs': 'Data from a partition that wakes up may be late.',
            'validation': 'Overnight test.',
            'monitoring': 'Watermark lag per source.',
            'interview': '"The watermark is a minimum; idle inputs need idleness or heartbeats."',
        },
        {
            'id': 'sc-provisional',
            'title': 'Early results that changed',
            'industry': 'Media',
            'kind': 'Design',
            'context': 'Viewers per programme had to be shown live and also reported finally.',
            'architecture': 'Spark streaming windows.',
            'volume': 'Illustrative.',
            'problem': 'Live figures needed quickly; final figures needed to be exact.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>Who reads which figure and when.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Update mode into an upsert table for live views, labelled provisional; append mode into a '
                        'final table for reports.',
            'steps': '<ol><li>Two queries.</li><li>Clear labelling.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Two outputs',
                     'src': '''live = counts.writeStream.outputMode("update").foreachBatch(upsert_live)
final = counts.writeStream.outputMode("append").toTable("gold.viewers_final")'''},
            'alternatives': '<ul><li>Lambda-style batch recompute.</li></ul>',
            'tradeoffs': 'Two outputs to explain.',
            'validation': 'Final equals last provisional value.',
            'monitoring': 'Difference between live and final.',
            'interview': '"Update mode for provisional, append mode for final."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['time'], 'format': 'Conceptual',
         'q': 'Why aggregate by event time rather than processing time?',
         'hint': 'Replays.', 'solution': 'Event time reflects when things happened, so results are correct regardless '
                                         'of delays, outages or replays.',
         'why': 'Processing time changes on replay.', 'alternatives': 'Processing time for operational metrics.',
         'mistakes': 'Using ingestion time.', 'interview': 'Same input, same answer.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['windows'], 'format': 'Multiple choice',
         'q': 'How many 10-minute sliding windows with a 2-minute slide contain one event?',
         'options': ['1', '2', '5', '10'], 'answer': 2, 'hint': 'Size / slide.', 'solution': '5.',
         'why': '10 / 2.', 'alternatives': 'Tumbling: 1.', 'mistakes': 'Counting 1.', 'interview': 'Size over slide.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['watermark'], 'format': 'Conceptual',
         'q': 'What does a watermark tell the engine?',
         'hint': 'Expectation.', 'solution': 'That events older than it are no longer expected, so windows ending '
                                             'before it can be finalised and their state removed.',
         'why': 'Bounded state and final results.', 'alternatives': 'None.',
         'mistakes': 'Treating it as a hard filter.', 'interview': 'Event-time progress.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['sessions'], 'format': 'Conceptual',
         'q': 'How do session windows differ from tumbling windows?',
         'hint': 'Gap.', 'solution': 'Their length depends on the data: a session continues while events are closer '
                                     'than the gap, and is per key.',
         'why': 'Activity-based grouping.', 'alternatives': 'Fixed windows.', 'mistakes': 'Expecting fixed '
                                                                                          'boundaries.',
         'interview': 'Gap-based, data-driven.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['spark'], 'format': 'Scenario',
         'q': 'Batch 6\'s largest event time is 11:20:00 and the delay is 5 minutes. Which watermark does batch 7 use?',
         'hint': 'Next batch.', 'solution': '11:15:00 (assuming no earlier batch had a later event time).',
         'why': 'Computed at the end of a batch, used in the next.', 'alternatives': 'None.',
         'mistakes': 'Applying it to the same batch.', 'interview': 'Max minus delay, next batch.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['modes'], 'format': 'Conceptual',
         'q': 'When does append mode emit a window?',
         'hint': 'Final.', 'solution': 'When the watermark passes the window\'s end, once.',
         'why': 'Append emits final rows only.', 'alternatives': 'Update mode emits on change.',
         'mistakes': 'Expecting immediate output.', 'interview': 'Once, when final.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['late'], 'format': 'Debugging',
         'q': 'An event 10 minutes behind the watermark was still counted. Is the watermark broken?',
         'hint': 'Guarantee direction.', 'solution': 'No. Spark guarantees data within the delay is kept; data beyond '
                                                     'it may still be counted if its window state exists.',
         'why': 'State is kept until windows close.', 'alternatives': 'Filter explicitly if needed.',
         'mistakes': 'Treating the delay as a strict cut-off.', 'interview': 'Lower bound, not exact cut-off.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using windows.py, list the sessions for events at 0, 100, 250 and 300 seconds with a 120-second gap.',
         'hint': 'sessions().', 'solution': 'from windows import sessions; print(sessions([0, 100, 250, 300], 120))',
         'output': '[(0, 220), (250, 420)]', 'why': '100 to 250 is a 150 s gap.',
         'alternatives': 'Spark session_window.', 'mistakes': 'Forgetting the session end adds the gap.',
         'interview': 'Gap splits sessions.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['delay'], 'format': 'Architecture design',
         'q': 'How do you choose a watermark delay?',
         'hint': 'Measure.', 'solution': 'Measure how far behind the running maximum event time records arrive, over '
                                         'normal days and incidents; choose a percentile that meets accuracy needs; '
                                         'weigh against result latency and state size; define a path for the rest.',
         'why': 'Data decides.', 'alternatives': 'Update mode with corrections.',
         'mistakes': 'Guessing.', 'interview': 'From measured lateness.', 'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['multiple'], 'format': 'Conceptual',
         'q': 'In a stream-stream join, one input is idle. What happens to results?',
         'hint': 'Minimum.', 'solution': 'With the default min policy, the global watermark stays at the idle input\'s '
                                         'watermark, so outer join results and state cleanup wait.',
         'why': 'Safety for the slow input.', 'alternatives': 'max policy (risks dropping the slow input\'s data).',
         'mistakes': 'Switching to max without understanding.', 'interview': 'Slowest input holds results.',
         'related': ['real-time-cdc/streaming-joins-monitoring']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['foreachbatch'], 'format': 'Debugging',
         'q': 'Stateful metrics in a foreachBatch query are double what you expect. Why?',
         'hint': 'Actions.', 'solution': 'The function ran more than one action on the batch DataFrame (for example a '
                                         'sort that samples, or two writes), re-executing the batch\'s plan. Persist '
                                         'the DataFrame or use one action.',
         'why': 'Each action recomputes.', 'alternatives': 'df.persist() then unpersist.',
         'mistakes': 'Multiple writes without persist.', 'interview': 'One action or persist.',
         'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['state'], 'format': 'Scenario',
         'q': 'A windowed aggregation without a watermark has run for months. What goes wrong?',
         'hint': 'State.', 'solution': 'Window state is never removed, so state grows without bound, slowing batches '
                                       'and checkpoints until the job fails.',
         'why': 'No signal that windows are final.', 'alternatives': 'Add withWatermark.',
         'mistakes': 'Ignoring state size metrics.', 'interview': 'Watermarks bound state.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design per-minute fraud features where 0.5% of events arrive up to an hour late.',
         'hint': 'Two paths.', 'solution': 'Streaming windows with a delay covering most data (for example 2 minutes) '
                                           'for live features; late events routed to a late table; an hourly batch '
                                           'recompute of affected windows that corrects the feature store; features '
                                           'versioned so models know which values were available when.',
         'why': 'Latency and completeness both matter.', 'alternatives': 'One-hour delay (too slow).',
         'mistakes': 'One path for both needs.', 'interview': 'Fast path plus correction path.',
         'related': ['real-time-cdc/transaction-monitoring-case-study']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['skew'], 'format': 'Scenario',
         'q': 'One device sends data six hours late every day. What do you do?',
         'hint': 'Global watermark.', 'solution': 'Do not raise the global delay for one device; route its data '
                                                  'through a batch path or process per device with its own timers; '
                                                  'fix its clock or buffering if possible.',
         'why': 'Watermarks are global.', 'alternatives': 'Per-key processing in Flink.',
         'mistakes': 'Six-hour delay for everyone.', 'interview': 'Do not let one source set the delay.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['semantics'], 'format': 'Open-ended',
         'q': 'Explain to a finance stakeholder why a live total can change after it is shown.',
         'hint': 'Provisional.', 'solution': 'Live totals are computed before all late events have arrived; they are '
                                             'provisional until the watermark passes the period end, when the final '
                                             'figure is fixed. Late corrections beyond that follow a documented '
                                             'process.',
         'why': 'Trust needs clear labels.', 'alternatives': 'Show only final figures.',
         'mistakes': 'Unlabelled provisional numbers.', 'interview': 'Provisional versus final.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Delay chosen by guess', 'why': 'Drops or delays results.', 'detect': 'Dropped-row metrics.',
         'instead': 'Measure lateness.', 'caveat': 'Re-measure after changes.'},
        {'title': 'No watermark on windowed state', 'why': 'Unbounded state.', 'detect': 'Growing state metrics.',
         'instead': 'withWatermark.', 'caveat': 'Complete mode keeps all state anyway.'},
        {'title': 'Treating the delay as an exact cut-off', 'why': 'Spark may still count later rows.',
         'detect': 'Counts include very late events.', 'instead': 'Filter explicitly if a hard cut-off is needed.',
         'caveat': 'None.'},
        {'title': 'Ingestion time as event time', 'why': 'Replays change results.', 'detect': 'Different totals on '
                                                                                               'reruns.',
         'instead': 'Event time from the source.', 'caveat': 'Sanitise future timestamps.'},
    ],
    'decision': {
        'intro': 'Window and watermark choices.',
        'rows': [
            ('Final numbers only', 'Append mode with a measured delay', 'Emitted once.'),
            ('Live, provisional numbers', 'Update mode into an upsert sink', 'Early and changing.'),
            ('Activity periods', 'Session windows', 'Data-driven length.'),
            ('Very late minority', 'Late path plus batch correction', 'Do not stretch the delay.'),
            ('Idle sources (Flink)', 'withIdleness', 'Watermark keeps moving.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Spark\'s watermark in a batch comes from:', 'options': ['The previous batch\'s max event time '
                                                                           'minus delay', 'The wall clock',
                                                                           'The current batch\'s min time',
                                                                           'The sink'],
             'answer': 0, 'explain': 'Computed at batch end.', 'topic': 'Watermark'},
            {'q': 'Update mode emits:', 'options': ['Changed windows each batch', 'Final windows only',
                                                    'All windows', 'Nothing'],
             'answer': 0, 'explain': 'Provisional values.', 'topic': 'Modes'},
            {'q': 'Data within the watermark delay is:', 'options': ['Never dropped', 'Always dropped',
                                                                     'Randomly dropped', 'Sent to a DLQ'],
             'answer': 0, 'explain': 'The guarantee.', 'topic': 'Late data'},
            {'q': 'Tumbling windows:', 'options': ['Do not overlap', 'Overlap', 'Depend on gaps', 'Have no end'],
             'answer': 0, 'explain': 'Fixed, back to back.', 'topic': 'Windows'},
            {'q': 'A no-data batch runs to:', 'options': ['Emit finished windows and clean state', 'Read files',
                                                          'Compact the checkpoint', 'Restart'],
             'answer': 0, 'explain': 'The watermark moved.', 'topic': 'Spark'},
            {'q': 'With two inputs, Spark\'s default watermark is:', 'options': ['The minimum', 'The maximum',
                                                                                 'The average', 'The first input\'s'],
             'answer': 0, 'explain': 'multipleWatermarkPolicy=min.', 'topic': 'Joins'},
        ],
        'assignment': '<p>Add a late-data sink to the lab that captures rows older than the current watermark, run it '
                      'with delays of 30 seconds, 2 minutes and 10 minutes, and write a recommendation for a delay '
                      'with its trade-offs.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, runs 3, recommendation 4. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Event time for results; processing time for operations.', 'Windows are [start, end).',
                  'Spark watermark = max event time - delay, used next batch.', 'Append: once, when final.',
                  'Update: on every change.', 'Within delay: never dropped; beyond: maybe.',
                  'Watermark is a minimum across inputs.'],
        'terms': [('Event time', 'When it happened.'), ('Watermark', 'Event-time progress estimate.'),
                  ('Tumbling window', 'Fixed, non-overlapping.'), ('Sliding window', 'Fixed size, overlapping.'),
                  ('Session window', 'Gap-based.'), ('Lateness', 'How far behind event-time progress a record '
                                                                 'arrives.')],
        'configs': [('withWatermark(col, delay)', 'none', 'Enable event-time state cleanup'),
                    ('spark.sql.streaming.multipleWatermarkPolicy', 'min (default)', 'Global watermark rule'),
                    ('spark.sql.streaming.noDataMicroBatches.enabled', 'true (default)', 'Batches without input'),
                    ('window(col, size, slide)', '-', 'Tumbling or sliding'),
                    ('session_window(col, gap)', '-', 'Session windows (Spark 3.2+)')],
        'practices': ['Measure lateness.', 'Label provisional results.', 'Late path for outliers.',
                      'Monitor dropped rows.'],
        'talking': ['Watermarks trade latency for completeness.', 'The delay is a guarantee, not a cut-off.',
                    'One slow input holds everyone back.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Structured Streaming guide - window operations on event time',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html'
                '#window-operations-on-event-time', 'version': 'Spark 3.5.0',
         'note': 'Watermarks, late data guarantees, output modes and session windows.'},
        {'title': 'Apache Flink documentation: Timely stream processing',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/', 'version': 'stable',
         'note': 'Event time, watermarks and lateness.'},
        {'title': 'Apache Flink documentation: Windows',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/windows/',
         'version': 'stable', 'note': 'Window assigners, allowed lateness and side outputs.'},
        {'title': 'The Dataflow Model (Akidau et al., VLDB 2015)',
         'url': 'https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-'
                'latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/',
         'version': '2015', 'note': 'Windows, watermarks and triggers as a model.'},
    ],
}
