"""Chapter: Streaming joins and monitoring (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Spark 3.5 Structured Streaming guide (stream-stream joins, monitoring streaming queries) and
the Apache Flink documentation on joins; explanations, code, examples and diagrams are original. Lab code:
tools/course_code/spark_joins_stream, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'streaming-joins-monitoring',
    'title': 'Streaming Joins and Monitoring',
    'description': 'Stream-static and stream-stream joins, how watermarks and time ranges bound join state and '
                   'delay outer results, and the progress metrics that show health.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (PySpark 3.5.0, Java 8) for the measured lab. The batch reference is plain Python '
                '3.10.',
    'lab_minutes': 45,
    'prerequisites': [
        'Spark Structured Streaming and Event Time, Windows and Watermarks (earlier in this module).',
    ],
    'objectives': [
        'Choose between stream-static and stream-stream joins.',
        'Explain why a stream-stream join needs watermarks and an event-time range to bound its state.',
        'Predict when a left outer join emits its unmatched (NULL) rows.',
        'Check a streaming join against a batch reference over the same data.',
        'Read the progress report to tell whether a query is keeping up and whether its state is bounded.',
    ],
    'why': '<p>Many real-time questions need two streams together: was this card authorisation captured, did this ad '
           'impression lead to a click, did this order ship. A streaming join has to remember one side while it '
           'waits for the other, so without limits its memory grows forever. With limits, it must decide when to '
           'give up waiting, and that decision sets when "no match" results appear.</p>'
           '<p>The lab joins card authorisations to captures in Spark, batch by batch, prints the watermark, state '
           'size and output of each batch, and compares the result with the same join done in batch. Every number '
           'in this chapter comes from that run.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Platform Engineer'],
    'outcomes': [
        'A batch-by-batch trace of a stream-stream left outer join.',
        'A batch reference that checks the streaming result.',
        'A list of progress fields to alert on.',
    ],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Stream-static join</strong>: each new streaming row is looked up in a table that is not a stream (a
reference table of merchants, say). Nothing is remembered between micro-batches, so no state is kept.</li>
<li><strong>Stream-stream join</strong>: both sides keep arriving. A row from one side may meet its partner in a later
micro-batch, so the engine buffers both sides in state.</li>
<li><strong>Bounding the buffer</strong>: a watermark on each side says how late rows can be, and a time condition in
the join ("capture within 10 minutes of authorisation") says how long a row can still find a partner. Together they
tell the engine when a buffered row can be removed.</li>
<li><strong>Monitoring</strong>: every micro-batch produces a progress report with input rows, rates, durations, the
watermark and state sizes. These are the numbers to chart and alert on.</li>
</ul>''',
        'intermediate': '''
<p><strong>The lab's join.</strong> Authorisations (left) and captures (right), each with a 5-minute watermark,
joined with</p>
<pre><code>auth_id = cap_id AND cap_ts &gt;= auth_ts AND cap_ts &lt;= auth_ts + interval 10 minutes</code></pre>
<p>as a left outer join, so every authorisation appears once: with its capture, or with NULLs if none came within
10 minutes.</p>
<p><strong>Matches are emitted as soon as both sides are present.</strong> A1 and its capture arrive in batch 0 and
are output in batch 0; A2 and A4 in batch 1; A5 in batch 2. Matching does not wait for the watermark.</p>
<p><strong>"No match" waits for the watermark.</strong> A3 (10:02) has a capture at 10:20, 18 minutes later, outside
the range. Spark cannot output A3 with NULLs until it is sure no capture can still arrive in time, that is, until the
watermark passes 10:12. Batch 2's watermark is 10:04, so A3 is held; batch 3's is 10:25, so A3 is output as NO
CAPTURE in batch 3, and state falls from 11 rows to 4.</p>
<p><strong>A capture with no authorisation</strong> (A9) produces nothing in a left outer join; it is removed from
state once no authorisation could still match it.</p>''',
        'advanced': '''
<p><strong>One watermark for the whole query.</strong> Each input has its own watermark, but Spark combines them into
one global watermark, by default the minimum (<code>spark.sql.streaming.multipleWatermarkPolicy=min</code>). In the
lab the watermarks used are none, 09:57, 10:04, 10:25 and 10:28. After batch 3, authorisations have reached 10:50
(watermark 10:45) but captures only 10:33 (watermark 10:28), so the global watermark is 10:28 and A7 (10:50) is still
waiting when the run ends. The batch reference includes <code>A7 10:50 -&gt; NO CAPTURE</code>; the stream has not
emitted it yet. That is correct behaviour, not a lost row: a slow or idle side holds back outer results.</p>
<p><strong>What is required.</strong> From the Spark 3.5 guide: inner joins work without watermarks but then keep all
state forever; for outer joins, watermarks and an event-time range condition are required so Spark knows when a row
can no longer match. Supported stream-stream join types in Spark 3.5 are inner, left outer, right outer, full outer
and left semi.</p>
<p><strong>Checking a stream against batch.</strong> For the same input, a correct streaming join's output must be a
subset of the batch result, and equal to it once both watermarks pass the end of the data. The lab checks both: every
streamed row is in the batch reference, and the only reference row missing is A7, held by the watermark.</p>
<p><strong>Reading the progress report.</strong> <code>query.lastProgress</code> (or a
<code>StreamingQueryListener</code>, available in Python from Spark 3.4) gives per batch: <code>numInputRows</code>,
<code>inputRowsPerSecond</code> and <code>processedRowsPerSecond</code>; <code>durationMs</code> by phase;
<code>eventTime.watermark</code>; and per stateful operator <code>numRowsTotal</code>, <code>numRowsUpdated</code>,
<code>numRowsRemoved</code>, <code>memoryUsedBytes</code> and <code>numRowsDroppedByWatermark</code>. The lab's join
operator reports as <code>symmetricHashJoin</code>. A Kafka source also reports how far it is behind the latest
offsets (<code>minOffsetsBehindLatest</code>, <code>maxOffsetsBehindLatest</code>,
<code>avgOffsetsBehindLatest</code>).</p>''',
        'architect': '''
<p><strong>Pick the cheapest join that is correct.</strong> If one side changes slowly (merchants, rates, product
names), a stream-static join or a lookup against a key-value store avoids join state entirely. Use a stream-stream
join only when both sides are genuinely events and the match window is bounded. For a slowly changing side that must
be looked up "as of" event time, Flink SQL temporal joins (<code>FOR SYSTEM_TIME AS OF</code>) are the dedicated
tool.</p>
<p><strong>State size is a design input.</strong> Join state is roughly the rows arriving on both sides within the
range plus the watermark delay. Doubling the range or the delay roughly doubles state. Agree the range with the
business ("a capture more than 7 days later is a separate process") rather than choosing it for convenience.</p>
<p><strong>Latency of "no match" results.</strong> Outer results arrive at least range plus delay after the event,
and later still if the other input is idle. If the business needs a fast "not captured" signal, a timer-based process
(Flink <code>KeyedProcessFunction</code>, Spark <code>flatMapGroupsWithState</code> in Scala and Java,
<code>applyInPandasWithState</code> in Python) gives explicit control and can emit an alert at the deadline.</p>
<p><strong>What to alert on.</strong> Processing rate below input rate for several batches (falling behind); batch
duration above the trigger interval; Kafka offsets behind latest growing; watermark not advancing (an idle or stuck
input); state rows growing without levelling off (missing watermark or range); dropped-by-watermark rows above
zero (lateness beyond the delay). Send progress to your metrics system through a listener rather than scraping
logs.</p>''',
    },
    'diagrams': [
        {
            'id': 'join-state',
            'title': 'A stream-stream join buffers both sides',
            'caption': 'Each side waits in state for a partner. The watermark and the 10-minute range decide when a '
                       'row can be removed or output as unmatched.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="js-t js-d" class="dg">
<title id="js-t">Stream-stream join state</title>
<desc id="js-d">Authorisations and captures each flow into their own state buffer inside the join. A new row on either side is matched against the other side's buffer. Matches are output at once. When the watermark passes a row's last possible match time it is removed; an unmatched authorisation is then output with NULLs.</desc>
<g class="dg-box"><rect x="10" y="30" width="130" height="40" rx="4"/><rect x="10" y="140" width="130" height="40" rx="4"/></g>
<g class="dg-txt"><text x="22" y="55">authorisations</text><text x="38" y="165">captures</text></g>
<g class="dg-acc"><rect x="200" y="20" width="200" height="60" rx="4"/><rect x="200" y="130" width="200" height="60" rx="4"/></g>
<g class="dg-txt"><text x="212" y="45">left state</text><text x="212" y="155">right state</text></g>
<g class="dg-mut"><text x="212" y="65">waits up to 10 min + delay</text><text x="212" y="175">waits up to 10 min + delay</text></g>
<g class="dg-line"><line x1="140" y1="50" x2="200" y2="50"/><line x1="140" y1="160" x2="200" y2="160"/><line x1="300" y1="80" x2="300" y2="130"/><line x1="400" y1="50" x2="460" y2="50"/><line x1="400" y1="160" x2="460" y2="160"/></g>
<text class="dg-mut" x="308" y="110">probe</text>
<rect class="dg-box" x="460" y="30" width="170" height="40" rx="4"/><text class="dg-txt" x="472" y="55">match: output now</text>
<rect class="dg-warn" x="460" y="140" width="170" height="40" rx="4"/><text class="dg-txt" x="472" y="165">watermark passes:</text>
<text class="dg-mut" x="472" y="200">evict, or output NULLs</text>
</svg>''',
        },
        {
            'id': 'join-trace',
            'title': 'Batch by batch: the lab\'s left outer join',
            'caption': 'From the lab. Matches appear as soon as both sides are present; A3\'s "no capture" waits '
                       'for the watermark to pass 10:12.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="jt-t jt-d" class="dg">
<title id="jt-t">Join trace</title>
<desc id="jt-d">Batch 0: 4 rows in, no watermark, 4 state rows, A1 captured. Batch 1: 5 rows, watermark 09:57, 9 state rows, A2 and A4 captured. Batch 2: 3 rows, watermark 10:04, 11 state rows, A5 captured. Batch 3: 2 rows, watermark 10:25, 4 state rows, A3 no capture and A6 captured. Batch 4: no rows, watermark 10:28, 4 state rows, nothing output.</desc>
<g class="dg-txt"><text x="10" y="30">batch</text><text x="70" y="30">rows in</text><text x="150" y="30">watermark</text><text x="250" y="30">state rows</text><text x="350" y="30">output</text></g>
<g class="dg-mut"><text x="10" y="65">0</text><text x="70" y="65">4</text><text x="150" y="65">none</text><text x="250" y="65">4</text>
<text x="10" y="100">1</text><text x="70" y="100">5</text><text x="150" y="100">09:57</text><text x="250" y="100">9</text>
<text x="10" y="135">2</text><text x="70" y="135">3</text><text x="150" y="135">10:04</text><text x="250" y="135">11</text>
<text x="10" y="170">3</text><text x="70" y="170">2</text><text x="150" y="170">10:25</text><text x="250" y="170">4</text>
<text x="10" y="205">4</text><text x="70" y="205">0</text><text x="150" y="205">10:28</text><text x="250" y="205">4</text><text x="350" y="205">- (A7 still waiting)</text></g>
<g class="dg-acc"><rect x="345" y="50" width="90" height="22" rx="3"/><rect x="345" y="85" width="140" height="22" rx="3"/><rect x="345" y="120" width="90" height="22" rx="3"/><rect x="465" y="155" width="90" height="22" rx="3"/></g>
<g class="dg-txt"><text x="352" y="66">A1 match</text><text x="352" y="101">A2, A4 match</text><text x="352" y="136">A5 match</text><text x="472" y="171">A6 match</text></g>
<rect class="dg-warn" x="345" y="155" width="110" height="22" rx="3"/><text class="dg-txt" x="352" y="171">A3 no capture</text>
</svg>''',
        },
        {
            'id': 'health-signals',
            'title': 'Progress fields and what they tell you',
            'caption': 'Chart these per query; alert on sustained trends rather than single batches.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="hs-t hs-d" class="dg">
<title id="hs-t">Streaming health signals</title>
<desc id="hs-d">processedRowsPerSecond below inputRowsPerSecond means falling behind. Kafka offsets behind latest growing means lag. Watermark not moving means an idle or stuck input. State numRowsTotal growing without levelling off means unbounded state. numRowsDroppedByWatermark above zero means data later than the delay.</desc>
<g class="dg-box"><rect x="10" y="10" width="300" height="34" rx="3"/><rect x="10" y="52" width="300" height="34" rx="3"/><rect x="10" y="94" width="300" height="34" rx="3"/><rect x="10" y="136" width="300" height="34" rx="3"/><rect x="10" y="178" width="300" height="34" rx="3"/></g>
<g class="dg-txt"><text x="20" y="32">processed rate &lt; input rate</text><text x="20" y="74">offsets behind latest rising</text><text x="20" y="116">watermark not advancing</text><text x="20" y="158">state rows keep growing</text><text x="20" y="200">dropped by watermark &gt; 0</text></g>
<g class="dg-warn"><rect x="330" y="10" width="300" height="34" rx="3"/><rect x="330" y="52" width="300" height="34" rx="3"/><rect x="330" y="94" width="300" height="34" rx="3"/><rect x="330" y="136" width="300" height="34" rx="3"/><rect x="330" y="178" width="300" height="34" rx="3"/></g>
<g class="dg-txt"><text x="340" y="32">falling behind</text><text x="340" y="74">consumer lag</text><text x="340" y="116">idle or stuck input</text><text x="340" y="158">missing watermark or range</text><text x="340" y="200">lateness beyond the delay</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run a stream-stream left outer join in Spark batch by batch, explain when each row is emitted, and '
                'check the result against a batch reference.',
        'setup': '<p>PySpark 3.5 and Java 8 or later. Input files and the checkpoint are written to a temporary '
                 'folder and removed afterwards. Expect one to three minutes.</p>',
        'steps': [
            '<strong>Read <code>AUTHS</code> and <code>CAPTURES</code></strong> in <code>join_lab.py</code>. Each '
            'inner list is one file, read as one micro-batch. Predict which authorisations will be captured.',
            '<strong>Predict the watermarks</strong>: for each batch, the minimum over both inputs of the largest '
            'event time so far minus 5 minutes, taken from the previous batch.',
            '<strong>Run</strong> <code>python join_lab.py</code> and compare.',
            '<strong>Explain</strong> why A3 appears in batch 3 and not earlier, and why A7 never appears.',
            '<strong>Run</strong> <code>python -m unittest test_reference.py</code>.',
        ],
        'code': [
            {'title': 'join_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_joins_stream/join_lab.py', 'output': 'spark_joins_stream/join_lab'},
            {'title': 'reference.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_joins_stream/reference.py'},
            {'title': 'test_reference.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_joins_stream/test_reference.py'},
        ],
        'verify': '''<ul>
<li>Watermarks used: none, 09:57, 10:04, 10:25, 10:28.</li>
<li>State rows: 4, 9, 11, 4, 4.</li>
<li>A3 is output as NO CAPTURE in batch 3; A1, A2, A4, A5 and A6 are matched in the batch where both sides
arrive.</li>
<li>The only batch reference row not emitted is <code>A7 10:50 -&gt; NO CAPTURE</code>.</li>
<li>The join operator is reported as <code>symmetricHashJoin</code>.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a fifth captures file with a time after 11:05 and check that A7 is then emitted.</li>
<li>Remove the watermark from the captures stream and read the error Spark gives for the outer join.</li>
<li>Change the range to 20 minutes and see A3 matched instead.</li>
<li>Register a <code>StreamingQueryListener</code> that prints the watermark and state rows for each batch.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-unbounded-join',
            'title': 'Join state that never stopped growing',
            'industry': 'Advertising',
            'kind': 'Incident',
            'context': 'Ad impressions were joined to clicks to compute click-through in near real time.',
            'architecture': 'Spark stream-stream inner join on impression id, no watermarks.',
            'volume': 'Illustrative.',
            'problem': 'Micro-batches slowed every day until the job failed with memory errors.',
            'symptoms': '<ul><li>stateOperators numRowsTotal rising steadily, numRowsRemoved always 0.</li>'
                        '<li>Batch duration rising with state size.</li></ul>',
            'impact': 'Click-through dashboards stopped updating; restarts lasted longer each time.',
            'investigation': '<ol><li>Chart numRowsTotal and memoryUsedBytes per batch.</li><li>Check the query for '
                             'withWatermark and a time condition.</li></ol>',
            'root_cause': 'An inner join without watermarks keeps every row of both sides forever.',
            'mitigation': 'Restart from a new checkpoint (losing in-flight matches) to recover quickly.',
            'solution': 'Watermarks on both sides and a range condition: a click counts if within 30 minutes of '
                        'the impression.',
            'steps': '<ol><li>Agree the 30-minute rule with the business.</li><li>Add watermarks and the range.'
                     '</li><li>Deploy with a new checkpoint.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Bounded join',
                     'src': '''imps = impressions.withWatermark("imp_ts", "10 minutes")
clks = clicks.withWatermark("click_ts", "10 minutes")
joined = imps.join(clks, F.expr("""
    imp_id = click_imp_id AND
    click_ts >= imp_ts AND click_ts <= imp_ts + interval 30 minutes"""))'''},
            'alternatives': '<ul><li>Store impressions in a key-value store and look up from the click stream.</li>'
                            '</ul>',
            'tradeoffs': 'Clicks after 30 minutes are no longer attributed.',
            'validation': 'State rows level off within a day; a daily batch join agrees with streamed totals.',
            'monitoring': 'Alert if state rows grow for 24 hours.',
            'interview': '"An inner join without watermarks is correct but keeps everything. We bounded it with a '
                         'business-agreed range."',
        },
        {
            'id': 'sc-idle-side',
            'title': 'Uncaptured authorisations reported hours late',
            'industry': 'Payments',
            'kind': 'Incident',
            'context': 'A left outer join flagged authorisations with no capture within 2 hours.',
            'architecture': 'Spark stream-stream left outer join; captures came from a nightly-quiet acquirer feed.',
            'volume': 'Illustrative.',
            'problem': 'Overnight, no "not captured" rows appeared until the feed restarted in the morning.',
            'symptoms': '<ul><li>eventTime.watermark stopped moving overnight.</li><li>Authorisations kept '
                        'arriving.</li></ul>',
            'impact': 'Operations saw overnight exceptions only in the morning.',
            'investigation': '<ol><li>Compare each input\'s largest event time.</li><li>Notice the global watermark '
                             'follows the captures stream.</li></ol>',
            'root_cause': 'The global watermark is the minimum of the inputs, so an idle captures stream held all '
                          'outer results.',
            'mitigation': 'Have the acquirer feed send heartbeat records that advance its event time.',
            'solution': 'Heartbeats on the quiet feed, and the "not captured" alert moved to a timer-based process '
                        'with its own deadline.',
            'steps': '<ol><li>Heartbeats.</li><li>Timer-based alert.</li><li>Keep the join for reporting.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'What the lab shows',
                     'src': '''authorisations reach 10:50 -> their watermark 10:45
captures reach 10:33       -> their watermark 10:28
global watermark = min     -> 10:28, so A7 (10:50) waits'''},
            'alternatives': '<ul><li>spark.sql.streaming.multipleWatermarkPolicy=max (risks dropping the slower '
                            'side\'s rows).</li></ul>',
            'tradeoffs': 'Heartbeats add records that every consumer must ignore.',
            'validation': 'Overnight test with the feed idle.',
            'monitoring': 'Alert when the watermark has not moved for longer than the range.',
            'interview': '"An outer join cannot emit a non-match until the slowest input says time has passed."',
        },
        {
            'id': 'sc-falling-behind',
            'title': 'Spotting a query falling behind before users do',
            'industry': 'Logistics',
            'kind': 'Operations',
            'context': 'Parcel scans were enriched with route data and joined to delivery events.',
            'architecture': 'Spark streaming from Kafka with a 1-minute processing-time trigger.',
            'volume': 'Illustrative.',
            'problem': 'Results were sometimes an hour stale before anyone noticed.',
            'symptoms': '<ul><li>processedRowsPerSecond below inputRowsPerSecond for many batches.</li><li>Batch '
                        'duration above 1 minute.</li></ul>',
            'impact': 'Delivery estimates based on stale positions.',
            'investigation': '<ol><li>Chart rates, batch duration and avgOffsetsBehindLatest.</li><li>Look at '
                             'durationMs by phase to find where time goes.</li></ol>',
            'root_cause': 'Peak traffic exceeded the cluster\'s processing rate; nothing alerted on it.',
            'mitigation': 'Scale the cluster during peaks.',
            'solution': 'A listener sends progress to the metrics system; alerts on sustained rate deficit and on '
                        'offsets behind latest.',
            'steps': '<ol><li>Listener.</li><li>Dashboards.</li><li>Alerts with a sustained-for condition.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Listener (PySpark 3.4+)',
                     'src': '''from pyspark.sql.streaming import StreamingQueryListener

class ToMetrics(StreamingQueryListener):
    def onQueryStarted(self, event): pass
    def onQueryIdle(self, event): pass          # required from Spark 3.5
    def onQueryTerminated(self, event): pass
    def onQueryProgress(self, event):
        p = event.progress
        send_metric("input_rps", p.inputRowsPerSecond, query=p.name)
        send_metric("processed_rps", p.processedRowsPerSecond, query=p.name)
        send_metric("batch_ms", p.batchDuration, query=p.name)

spark.streams.addListener(ToMetrics())'''},
            'alternatives': '<ul><li>spark.sql.streaming.metricsEnabled with Spark\'s metrics sinks.</li></ul>',
            'tradeoffs': 'Alert thresholds need tuning to avoid noise.',
            'validation': 'A load test triggers the alert.',
            'monitoring': 'The alerts themselves.',
            'interview': '"We alert on processing rate below input rate, sustained, and on offsets behind latest."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['joins'], 'format': 'Conceptual',
         'q': 'Why does a stream-static join need no state but a stream-stream join does?',
         'hint': 'Who arrives later?', 'solution': 'In a stream-static join the static side is complete when each '
                                                   'micro-batch runs, so each streaming row is matched at once. In a '
                                                   'stream-stream join a partner may arrive in a later batch, so both '
                                                   'sides must be buffered.',
         'why': 'Partners can arrive later.', 'alternatives': 'Key-value lookups.',
         'mistakes': 'Using a stream-stream join for reference data.', 'interview': 'Waiting needs memory.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['outer'], 'format': 'Multiple choice',
         'q': 'In the lab, when is A3 output as NO CAPTURE?',
         'options': ['Batch 0', 'Batch 1', 'Batch 3', 'Never'], 'answer': 2,
         'hint': 'Watermark past 10:12.', 'solution': 'Batch 3, whose watermark is 10:25.',
         'why': 'Batch 2\'s watermark (10:04) is too early.', 'alternatives': 'None.',
         'mistakes': 'Batch 1, when its out-of-range capture arrived.', 'interview': 'Non-matches wait.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['matches'], 'format': 'Conceptual',
         'q': 'Does an inner match wait for the watermark?',
         'hint': 'A1.', 'solution': 'No. It is output in the batch where both sides are present (A1 in batch 0).',
         'why': 'A match is final once found.', 'alternatives': 'None.', 'mistakes': 'Expecting all output to wait.',
         'interview': 'Matches now, non-matches later.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['monitoring'], 'format': 'Conceptual',
         'q': 'Which two progress fields show whether a query is keeping up?',
         'hint': 'Rates.', 'solution': 'inputRowsPerSecond and processedRowsPerSecond: if processing stays below '
                                       'input, the query falls further behind.',
         'why': 'Backlog grows.', 'alternatives': 'Kafka offsets behind latest.', 'mistakes': 'Watching CPU only.',
         'interview': 'Processed versus input rate.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['watermark'], 'format': 'Scenario',
         'q': 'Left input has reached 12:40, right input 12:10, both with a 5-minute delay. What global watermark '
              'does Spark use by default?',
         'hint': 'Minimum.', 'solution': '12:05.',
         'why': 'min(12:35, 12:05).', 'alternatives': 'max policy gives 12:35.',
         'mistakes': 'Using the faster input.', 'interview': 'Slowest input wins.', 'related': ['#concepts']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['requirements'], 'format': 'Conceptual',
         'q': 'What must a Spark stream-stream left outer join define, and why?',
         'hint': 'When can it give up?', 'solution': 'Watermarks and an event-time range condition, so Spark knows '
                                                     'when a left row can no longer match and can be output with '
                                                     'NULLs and removed.',
         'why': 'Otherwise non-matches could never be emitted.', 'alternatives': 'Inner join (still unbounded '
                                                                                 'without them).',
         'mistakes': 'Equality condition only.', 'interview': 'Watermark plus range.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using reference.py, what does left_outer return for authorisations B1 (09:00) and B2 (09:05) with '
              'captures B1 at 09:11 and B2 at 09:15?',
         'hint': 'Range is inclusive of 10 minutes.',
         'solution': "from reference import left_outer\n"
                     "print(left_outer([('B1', 'c9', '09:00'), ('B2', 'c9', '09:05')],\n"
                     "                 [('B1', 5, '09:11'), ('B2', 7, '09:15')]))",
         'output': "['B1 09:00 -> NO CAPTURE', 'B2 09:05 -> captured 7 at 09:15']",
         'why': 'B1 is 11 minutes; B2 exactly 10.', 'alternatives': 'Change within=.',
         'mistakes': 'Treating the bound as exclusive.', 'interview': 'Inclusive range.', 'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['debugging'], 'format': 'Debugging',
         'q': 'A streaming outer join produced fewer rows than the batch job over the same data. Is a row lost?',
         'hint': 'A7.', 'solution': 'Not necessarily. Check whether the missing rows are non-matches whose time is '
                                    'after the current global watermark minus the range; they are still waiting. '
                                    'Streamed rows must be a subset of the batch result.',
         'why': 'Outer results are delayed.', 'alternatives': 'Advance the slow input.',
         'mistakes': 'Assuming loss.', 'interview': 'Subset now, equal later.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['state'], 'format': 'Scenario',
         'q': 'You double the join range from 10 to 20 minutes. What happens to state and to non-match latency?',
         'hint': 'Waiting time.', 'solution': 'Both grow: rows are kept about 10 minutes longer, so state rises in '
                                              'proportion to traffic, and non-matches are emitted about 10 minutes '
                                              'later.',
         'why': 'The range sets how long rows wait.', 'alternatives': 'A timer-based alert.',
         'mistakes': 'Choosing the range for convenience.', 'interview': 'Range is a cost.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['design'], 'format': 'Technology selection',
         'q': 'Payments must be enriched with the merchant\'s risk tier, which changes a few times a day. Which '
              'join?',
         'hint': 'Slowly changing.', 'solution': 'Not a stream-stream join. Use a stream-static join against a '
                                                 'table that is re-read per micro-batch (such as a Delta table), a '
                                                 'key-value lookup, or a Flink SQL temporal join if the tier must '
                                                 'be as of the payment time.',
         'why': 'No join state needed.', 'alternatives': 'Broadcast the table and restart on change.',
         'mistakes': 'Streaming the reference table and buffering it.', 'interview': 'Cheapest correct join.',
         'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['monitoring'], 'format': 'Debugging',
         'q': 'numRowsDroppedByWatermark is above zero on a join. What does it mean and what do you check?',
         'hint': 'Lateness.', 'solution': 'Rows arrived later than the watermark allows and were discarded. Measure '
                                          'their lateness, compare with the delay, and decide whether to raise the '
                                          'delay or route late rows elsewhere.',
         'why': 'Silent loss otherwise.', 'alternatives': 'A late-data path.', 'mistakes': 'Ignoring the metric.',
         'interview': 'Drops are a data-quality signal.',
         'related': ['real-time-cdc/event-time-windows-watermarks']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['alerts'], 'format': 'Configuration',
         'q': 'List four alerts for a production stream-stream join.',
         'hint': 'Diagram.', 'solution': 'Processed rate below input rate (sustained); offsets behind latest rising; '
                                         'watermark not moving for longer than the range; state rows growing '
                                         'without levelling off. Also dropped-by-watermark above zero.',
         'why': 'Each maps to a failure mode.', 'alternatives': 'Batch duration above trigger interval.',
         'mistakes': 'Alerting on single batches.', 'interview': 'Trend-based alerts.',
         'related': ['#diagrams']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design "authorisation not captured within 2 hours" alerts that must fire within 5 minutes of the '
              'deadline, even when the capture feed is quiet.',
         'hint': 'Timers.', 'solution': 'Keyed state per authorisation with a processing-time or event-time timer '
                                        'at auth time plus 2 hours; captures cancel the timer; the timer emits the '
                                        'alert. Add heartbeats or idleness handling so event time advances on '
                                        'quiet feeds; keep the outer join for reporting and reconcile daily.',
         'why': 'The join cannot beat its watermark.', 'alternatives': 'Stream-stream join with heartbeats.',
         'mistakes': 'Relying on the join for alert latency.', 'interview': 'Timers for deadlines.',
         'related': ['real-time-cdc/flink-pyflink']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['policy'], 'format': 'Scenario',
         'q': 'A colleague proposes multipleWatermarkPolicy=max to fix slow outer results. What do you say?',
         'hint': 'The slower side.', 'solution': 'With max, the watermark follows the faster input, so rows from the '
                                                 'slower input can be behind the watermark and dropped, and '
                                                 'non-matches may be emitted before their partner arrives. Fix the '
                                                 'slow input or use heartbeats instead.',
         'why': 'Correctness over speed.', 'alternatives': 'Heartbeats, timers.',
         'mistakes': 'Changing the policy to hide a symptom.', 'interview': 'Max trades correctness for latency.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['testing'], 'format': 'Open-ended',
         'q': 'How would you test a streaming join before production?',
         'hint': 'The lab.', 'solution': 'Feed deterministic files one per micro-batch, record per-batch output, '
                                         'watermark and state rows, and assert them; compute the same join in batch '
                                         'and assert the streamed rows are a subset and become equal once the '
                                         'watermark passes the end; add late, duplicate and unmatched rows on '
                                         'purpose.',
         'why': 'Timing bugs only show batch by batch.', 'alternatives': 'Replay a production sample.',
         'mistakes': 'Testing only the final result.', 'interview': 'Batch reference plus per-batch trace.',
         'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Stream-stream join without watermarks', 'why': 'State grows forever.',
         'detect': 'numRowsRemoved stays 0.', 'instead': 'Watermarks on both sides and a range condition.',
         'caveat': 'Inner joins run without them, which hides the problem at first.'},
        {'title': 'Expecting non-matches immediately', 'why': 'They wait for range plus delay plus the slow input.',
         'detect': 'Outer rows arriving late.', 'instead': 'Timers for deadline alerts.', 'caveat': 'None.'},
        {'title': 'Joining to slowly changing data as a stream', 'why': 'Buffers reference data in state.',
         'detect': 'Large right-side state.', 'instead': 'Stream-static join or lookup.',
         'caveat': 'Know when the static side is re-read.'},
        {'title': 'Monitoring only for failure', 'why': 'A running query can be hours behind.',
         'detect': 'Users report stale data.', 'instead': 'Rate, lag, watermark and state alerts.',
         'caveat': 'Alert on sustained trends.'},
    ],
    'decision': {
        'intro': 'Which join for which data.',
        'rows': [
            ('Events joined to reference data', 'Stream-static join or lookup', 'No join state.'),
            ('Two event streams, bounded gap', 'Stream-stream join with watermarks and range', 'State bounded by '
                                                                                               'range plus delay.'),
            ('Value as of event time', 'Flink SQL temporal join', 'Versioned lookups.'),
            ('Deadline alerts', 'Keyed state with timers', 'Fires at the deadline.'),
            ('Reporting on matches and non-matches', 'Left outer join plus batch reconciliation', 'Delayed but '
                                                                                                    'complete.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'A stream-stream inner join without watermarks:', 'options': ['Keeps all state forever',
                                                                                 'Fails to start',
                                                                                 'Drops all late rows',
                                                                                 'Uses no state'],
             'answer': 0, 'explain': 'Nothing tells Spark a row can be removed.', 'topic': 'State'},
            {'q': 'In a left outer join, unmatched left rows are output:', 'options': ['When the watermark shows no '
                                                                                       'match can still arrive',
                                                                                       'Immediately',
                                                                                       'At query stop',
                                                                                       'Never'],
             'answer': 0, 'explain': 'They wait for the watermark.', 'topic': 'Outer joins'},
            {'q': 'The default global watermark with two inputs is:', 'options': ['The minimum', 'The maximum',
                                                                                  'The left input\'s',
                                                                                  'The average'],
             'answer': 0, 'explain': 'multipleWatermarkPolicy=min.', 'topic': 'Watermarks'},
            {'q': 'In the lab, the operator name of the join is:', 'options': ['symmetricHashJoin',
                                                                               'broadcastHashJoin',
                                                                               'sortMergeJoin', 'stateStoreSave'],
             'answer': 0, 'explain': 'From lastProgress.', 'topic': 'Monitoring'},
            {'q': 'A sustained gap between input and processed rates means:', 'options': ['Falling behind',
                                                                                         'Healthy',
                                                                                         'Late data',
                                                                                         'Duplicates'],
             'answer': 0, 'explain': 'Backlog grows.', 'topic': 'Monitoring'},
            {'q': 'Streamed outer join output compared with batch output over the same data is:',
             'options': ['A subset, equal once the watermark passes the end', 'Always equal', 'A superset',
                         'Unrelated'],
             'answer': 0, 'explain': 'Non-matches can still be waiting.', 'topic': 'Testing'},
        ],
        'assignment': '<p>Extend the lab with a captures file that moves the watermark past 11:00 so A7 is emitted, '
                      'add a listener that records watermark and state rows per batch, and write a short runbook '
                      'listing the alerts you would set for this join and why.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, A7 emitted 2, runbook 5. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Stream-static: no state. Stream-stream: both sides buffered.',
                  'Watermarks plus a range bound join state.', 'Matches are output at once; non-matches wait.',
                  'Global watermark is the minimum of the inputs by default.',
                  'Streamed output is a subset of batch output until watermarks pass the end.',
                  'Alert on rates, lag, watermark progress, state growth and drops.'],
        'terms': [('Stream-static join', 'Stream joined to a table read per micro-batch.'),
                  ('Stream-stream join', 'Two streams joined with buffered state.'),
                  ('Range condition', 'Event-time bound between partners.'),
                  ('Global watermark', 'One watermark combined from all inputs.'),
                  ('Progress report', 'Per-batch metrics of a streaming query.'),
                  ('StreamingQueryListener', 'Callback receiving progress events.')],
        'configs': [('withWatermark(col, delay)', 'none', 'Required on both sides for outer joins'),
                    ('spark.sql.streaming.multipleWatermarkPolicy', 'min (default)', 'Global watermark rule'),
                    ('spark.sql.streaming.metricsEnabled', 'false (default)', 'Report query metrics to Spark '
                                                                              'metrics sinks'),
                    ('query.lastProgress / recentProgress', '-', 'Progress reports in code'),
                    ('spark.streams.addListener', '-', 'Register a listener')],
        'practices': ['Agree the range with the business.', 'Test against a batch reference.',
                      'Use timers for deadline alerts.', 'Send progress to metrics, alert on trends.'],
        'talking': ['Matches now, non-matches when the watermark allows.', 'The slowest input sets the pace.',
                    'A running query can still be failing its users.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Structured Streaming guide - join operations',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html#join-operations',
         'version': 'Spark 3.5.0',
         'note': 'Stream-static and stream-stream joins, watermark and range requirements, supported join types.'},
        {'title': 'Apache Spark 3.5: Structured Streaming guide - monitoring streaming queries',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html'
                '#monitoring-streaming-queries', 'version': 'Spark 3.5.0',
         'note': 'lastProgress, listeners and metrics.'},
        {'title': 'Apache Flink documentation: Joins (Table API and SQL)',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/table/sql/queries/joins/',
         'version': 'stable', 'note': 'Interval, temporal and lookup joins.'},
    ],
}
