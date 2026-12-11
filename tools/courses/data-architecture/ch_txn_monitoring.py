"""Chapter: Case study - real-time financial transaction monitoring (Module 3, Real-Time Data Engineering and CDC).

The module's capstone. Written from the Apache Flink documentation (event-time temporal joins, timers), the Debezium
documentation (heartbeats) and the earlier chapters of this module; the case, explanations, code, examples and
diagrams are original and fictional. Lab code: tools/course_code/txn_monitoring, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'transaction-monitoring-case-study',
    'title': 'Case Study: Real-Time Financial Transaction Monitoring',
    'description': 'An end-to-end monitoring pipeline with CDC controls, event-time ordering, rules, idempotent '
                   'alerts, late data, crash recovery and reconciliation.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Pipeline model tested with Python 3.10. Production mapping refers to Apache Flink (stable '
                'documentation), Debezium 2.x and Apache Kafka 3.x; Flink SQL in this chapter is untested here.',
    'lab_minutes': 75,
    'prerequisites': [
        'All earlier chapters of this module, in particular CDC with Debezium, Event Time, Windows and Watermarks, '
        'Exactly-Once Semantics and Streaming Joins and Monitoring.',
    ],
    'objectives': [
        'Design a monitoring pipeline that joins transactions with card controls as of event time.',
        'Explain why rules must see records in event-time order, and what that costs in latency.',
        'Keep alerts correct through duplicates, out-of-order data, late data and crashes.',
        'Reconcile streaming alerts against a batch reference and correct them.',
        'Map the design onto Kafka, Debezium and Flink, and defend its trade-offs.',
    ],
    'why': '<p>Every idea in this module meets in one system: a bank must flag card transactions that break rules '
           'within seconds, using card controls that change in an operational database, on data that arrives '
           'duplicated, out of order and sometimes late, on infrastructure that fails. Getting any one part wrong '
           'produces false alerts that annoy customers or missed alerts that cost money.</p>'
           '<p>The lab runs the whole pipeline on 21 arrivals designed to hit every problem at once, compares it '
           'with a batch reference, corrects it, and then crashes it after every arrival in turn. The case is '
           'fictional; every number in this chapter comes from the lab.</p>',
    'roles': ['Data Architect', 'Streaming Engineer', 'Risk Data Engineer'],
    'outcomes': [
        'A tested model of an end-to-end monitoring pipeline.',
        'A reconciliation procedure for streaming alerts.',
        'A production design you can present and defend.',
    ],
    'concepts': {
        'simple': '''
<p><strong>The case.</strong> A card issuer wants an alert, within a minute or two, when a transaction:</p>
<ul>
<li>is on a blocked card (<code>BLOCKED</code>);</li>
<li>exceeds the card's limit (<code>OVER_LIMIT</code>);</li>
<li>is the third on a card within 60 seconds (<code>VELOCITY</code>);</li>
<li>is in a different country from the card's previous transaction within 10 minutes (<code>TRAVEL</code>).</li>
</ul>
<p>Transactions arrive on a Kafka topic. Card limits and blocks live in the card database and reach Kafka through
CDC. Alerts go to a case-management store read by analysts.</p>
<p><strong>The difficulties</strong>, all present in the lab's data: a transaction delivered twice (T05); one that
arrives before an earlier one (T06 before T05); one that arrives before the limit change it depends on (T09 before
the limit rise); one that arrives too late (T13); and crashes at any point.</p>''',
        'intermediate': '''
<p><strong>Rules need event-time order.</strong> Applied in arrival order, the rules produce two wrong alerts and
miss two right ones:</p>
<ul>
<li><code>OVER_LIMIT:T09</code> is false: card A's limit was raised to 800 at 10:06:40, before T09 at 10:07:30, but
the CDC change arrived after T09.</li>
<li><code>VELOCITY:T06</code> is missed: T06 was checked before T05 arrived.</li>
<li>Card C's late T13 makes <code>TRAVEL:T10</code> wrong and <code>TRAVEL:T13</code> missing (next section).</li>
</ul>
<p><strong>The fix is a watermark buffer.</strong> Both inputs are held until the watermark, the minimum over both
inputs of the largest event time seen minus 60 seconds, passes their time; then they are applied in event-time order,
control changes before transactions at the same time. This is the event-time temporal join from the streaming joins
chapter, done by hand: each transaction sees the card's controls as of its own time.</p>
<p><strong>The cost is latency.</strong> Alerts are emitted when the watermark allows: <code>OVER_LIMIT:T03</code>
(event time 10:01:00) appears at arrival 12, and four records are still buffered when the input ends. Because the
controls stream is sparse, its heartbeat records (Debezium can emit them with <code>heartbeat.interval.ms</code>)
are what let the watermark move.</p>''',
        'advanced': '''
<p><strong>Late data and reconciliation.</strong> T13 (card C, DE, 10:08:00) arrives when the watermark is 10:08:20,
so it goes to the late table instead of the rules. Without it, the stream compared T10 (DE, 10:08:20) with T04 (GB)
and raised <code>TRAVEL:T10</code>; with it, T10 follows T13 in the same country and is fine, while T13 itself
(GB at 10:01:30 to DE at 10:08:00) should raise <code>TRAVEL:T13</code>. A late record can therefore cause both a
missing and an extra alert. The correction job recomputes the batch reference with the late table included, adds
<code>TRAVEL:T13</code> and withdraws <code>TRAVEL:T10</code>, after which open alerts equal the reference.</p>
<p><strong>Alerts must be withdrawable.</strong> An alert store that can only append cannot express "this alert was
wrong". Give alerts a status (open, withdrawn, closed) and an audit trail of who or what changed it.</p>
<p><strong>Crash recovery.</strong> The job's state (offsets, watermark inputs, buffer, dedup ids, rule state) is
checkpointed every 5 arrivals; the alert store is external and not rolled back. Crashing after each of the 21
arrivals in turn gives 1 distinct final alert store, identical to the run without a crash. The replays wrote 9 alerts
a second time, all absorbed because alerts are upserted by a deterministic id (<code>rule:txn_id</code>). An
append-only log would hold 9 duplicates across those runs. The tests repeat this for checkpoint intervals of 1, 3, 5
and 7.</p>''',
        'architect': '''
<p><strong>Production mapping.</strong></p>
<ul>
<li><strong>Kafka</strong>: <code>txns</code> keyed by card so a card's transactions stay ordered within a partition;
<code>card-controls</code> from Debezium, keyed by card, compacted so a new consumer can rebuild current state.</li>
<li><strong>Debezium</strong>: CDC from the card database with heartbeats so quiet tables still advance event
time.</li>
<li><strong>Flink</strong>: an event-time temporal join of transactions to the controls changelog
(<code>FOR SYSTEM_TIME AS OF</code>), then keyed state per card with event-time timers for velocity and travel, or
the whole pipeline in a <code>KeyedProcessFunction</code>. Exactly-once checkpoints for state.</li>
<li><strong>Alert store</strong>: upsert by <code>rule:txn_id</code>; status and audit columns; analysts read from
it.</li>
<li><strong>Late path</strong>: late records to a side output and a late table; an hourly correction job recomputes
affected cards and upserts or withdraws alerts.</li>
<li><strong>Monitoring</strong>: consumer lag, watermark lag per input, checkpoint duration, late records per hour,
alerts per rule per hour, and the correction job's added and withdrawn counts, which measure how wrong the stream
was.</li>
</ul>
<p><strong>Choosing the delay.</strong> The delay trades alert latency against corrections. Measure how late
transactions and CDC changes really are; set the delay to cover most of them; let the correction job handle the
rest; and report corrections as a quality metric. For the rules that must be instant regardless of order (a blocked
card), a separate stateless check against the latest controls can run alongside, accepting that it may be wrong when
CDC lags.</p>''',
    },
    'diagrams': [
        {
            'id': 'architecture',
            'title': 'The monitoring pipeline',
            'caption': 'Transactions and CDC controls meet in event-time order; alerts are upserted; late records go '
                       'to a correction path.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="ar-t ar-d" class="dg">
<title id="ar-t">Transaction monitoring architecture</title>
<desc id="ar-d">Card transactions and Debezium CDC of card controls, with heartbeats, flow into Kafka. A stream job deduplicates, buffers until the watermark, applies records in event-time order and evaluates rules. Alerts are upserted into an alert store. Late records go to a late table; a correction job recomputes with them and adds or withdraws alerts.</desc>
<g class="dg-box"><rect x="10" y="30" width="120" height="44" rx="4"/><rect x="10" y="104" width="120" height="58" rx="4"/></g>
<g class="dg-txt"><text x="20" y="57">transactions</text><text x="20" y="122">card DB</text></g>
<g class="dg-mut"><text x="20" y="139">Debezium CDC</text><text x="20" y="155">+ heartbeats</text></g>
<rect class="dg-acc" x="170" y="30" width="110" height="124" rx="4"/><text class="dg-txt" x="182" y="57">Kafka</text>
<g class="dg-mut"><text x="182" y="80">txns</text><text x="182" y="128">card-controls</text></g>
<rect class="dg-acc" x="320" y="30" width="160" height="124" rx="4"/><text class="dg-txt" x="332" y="57">stream job</text>
<g class="dg-mut"><text x="332" y="78">dedup</text><text x="332" y="98">buffer to watermark</text><text x="332" y="118">event-time order</text><text x="332" y="138">rules</text></g>
<rect class="dg-box" x="520" y="30" width="110" height="60" rx="4"/><text class="dg-txt" x="530" y="57">alert store</text><text class="dg-mut" x="530" y="77">upsert by id</text>
<g class="dg-warn"><rect x="320" y="180" width="160" height="44" rx="4"/><rect x="520" y="180" width="110" height="44" rx="4"/></g>
<g class="dg-txt"><text x="332" y="207">late table</text><text x="530" y="200">correction</text></g><text class="dg-mut" x="530" y="216">add / withdraw</text>
<g class="dg-line"><line x1="130" y1="52" x2="170" y2="52"/><line x1="130" y1="132" x2="170" y2="132"/><line x1="280" y1="92" x2="320" y2="92"/><line x1="480" y1="60" x2="520" y2="60"/><line x1="400" y1="154" x2="400" y2="180"/><line x1="480" y1="202" x2="520" y2="202"/><line x1="575" y1="180" x2="575" y2="90"/></g>
</svg>''',
        },
        {
            'id': 'order-matters',
            'title': 'Arrival order against event-time order',
            'caption': 'From the lab. Applying rules in arrival order gives two false alerts and misses two.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="om-t om-d" class="dg">
<title id="om-t">Why order matters</title>
<desc id="om-d">Arrival order: OVER_LIMIT T09 raised because the limit change had not arrived; VELOCITY T06 missed because T05 had not arrived; TRAVEL T10 raised and TRAVEL T13 missed because T13 was late. Event-time order with the watermark buffer gets the first two right; the correction job fixes the last two.</desc>
<g class="dg-txt"><text x="10" y="25">alert</text><text x="200" y="25">arrival order</text><text x="360" y="25">buffered stream</text><text x="510" y="25">after correction</text></g>
<g class="dg-mut"><text x="10" y="60">OVER_LIMIT:T09</text><text x="10" y="95">VELOCITY:T06</text><text x="10" y="130">TRAVEL:T10</text><text x="10" y="165">TRAVEL:T13</text></g>
<g class="dg-warn"><rect x="195" y="42" width="110" height="26" rx="3"/><rect x="195" y="77" width="110" height="26" rx="3"/><rect x="195" y="112" width="110" height="26" rx="3"/><rect x="195" y="147" width="110" height="26" rx="3"/><rect x="355" y="112" width="110" height="26" rx="3"/><rect x="355" y="147" width="110" height="26" rx="3"/></g>
<g class="dg-acc"><rect x="355" y="42" width="110" height="26" rx="3"/><rect x="355" y="77" width="110" height="26" rx="3"/><rect x="505" y="42" width="120" height="26" rx="3"/><rect x="505" y="77" width="120" height="26" rx="3"/><rect x="505" y="112" width="120" height="26" rx="3"/><rect x="505" y="147" width="120" height="26" rx="3"/></g>
<g class="dg-txt"><text x="203" y="60">false alert</text><text x="203" y="95">missed</text><text x="203" y="130">false alert</text><text x="203" y="165">missed</text>
<text x="363" y="60">correct</text><text x="363" y="95">correct</text><text x="363" y="130">false (late)</text><text x="363" y="165">missed (late)</text>
<text x="513" y="60">correct</text><text x="513" y="95">correct</text><text x="513" y="130">withdrawn</text><text x="513" y="165">added</text></g>
</svg>''',
        },
        {
            'id': 'recovery',
            'title': 'Crash after every arrival',
            'caption': 'From the lab: 21 crash points, checkpoint every 5 arrivals, one final alert store.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="rc-t rc-d" class="dg">
<title id="rc-t">Crash recovery results</title>
<desc id="rc-d">21 crash points, each restarting from the last checkpoint. All 21 end with the same alert store as the run without a crash. Replays rewrote 9 alerts in total, absorbed by upserts; an append-only log would hold 9 duplicates.</desc>
<g class="dg-acc"><rect x="10" y="20" width="190" height="60" rx="4"/><rect x="225" y="20" width="190" height="60" rx="4"/></g>
<rect class="dg-warn" x="440" y="20" width="190" height="60" rx="4"/>
<g class="dg-txt"><text x="22" y="46">21 crash points</text><text x="237" y="46">1 final alert store</text><text x="452" y="46">9 repeated writes</text></g>
<g class="dg-mut"><text x="22" y="66">checkpoint every 5</text><text x="237" y="66">same as no crash</text><text x="452" y="66">absorbed by upsert</text>
<text x="10" y="120">An append-only alert log would have held 9 duplicate alerts across those runs.</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run the monitoring pipeline through duplicates, disorder, CDC lag, late data and crashes, and '
                'reconcile it with a batch reference.',
        'setup': '<p>Python 3.10 or later; no other dependencies. Runs in under a second.</p>',
        'steps': [
            '<strong>Read <code>ARRIVALS</code></strong> in <code>monitor.py</code>. Before running, list the alerts '
            'you expect from the four rules.',
            '<strong>Run</strong> <code>python monitor_lab.py</code>. Compare section 3\'s reference with your list.',
            '<strong>Explain</strong> each difference in section 2 and why the buffer fixes some but not all.',
            '<strong>Trace</strong> the watermark by hand up to arrival 12, and check that it is 10:01:30 (90 s).',
            '<strong>Run</strong> <code>python -m unittest test_monitor.py</code>.',
        ],
        'code': [
            {'title': 'monitor.py', 'lang': 'python', 'status': 'tested', 'file': 'txn_monitoring/monitor.py'},
            {'title': 'monitor_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'txn_monitoring/monitor_lab.py',
             'output': 'txn_monitoring/monitor_lab'},
            {'title': 'test_monitor.py', 'lang': 'python', 'status': 'tested',
             'file': 'txn_monitoring/test_monitor.py'},
            {'title': 'The same join in Flink SQL (event-time temporal join)', 'lang': 'sql', 'status': 'untested',
             'src': '''-- card_controls: a versioned table from the Debezium topic, with a primary key and a watermark
CREATE TABLE card_controls (
  card STRING, card_limit DECIMAL(12, 2), blocked BOOLEAN, changed_at TIMESTAMP(3),
  PRIMARY KEY (card) NOT ENFORCED,
  WATERMARK FOR changed_at AS changed_at - INTERVAL '60' SECOND
) WITH ('connector' = 'kafka', 'topic' = 'card-controls', 'format' = 'debezium-json' /* , ... */);

SELECT t.txn_id, t.card, t.amount,
       t.amount > c.card_limit AS over_limit,
       c.blocked
FROM txns AS t
JOIN card_controls FOR SYSTEM_TIME AS OF t.event_time AS c
  ON t.card = c.card;'''},
        ],
        'verify': '''<ul>
<li>Streaming alerts: OVER_LIMIT:T03, VELOCITY:T06, TRAVEL:T07, BLOCKED:T08, OVER_LIMIT:T10, TRAVEL:T10; late table
['T13']; 4 records buffered before the end-of-input flush.</li>
<li>Arrival order without the buffer: extra OVER_LIMIT:T09 and TRAVEL:T10; missed TRAVEL:T13 and VELOCITY:T06.</li>
<li>Correction adds TRAVEL:T13 and withdraws TRAVEL:T10; open alerts then equal the reference.</li>
<li>21 crash points, 1 distinct final alert store, 9 repeated writes.</li>
</ul>''',
        'extend': '''<ul>
<li>Remove the heartbeats from <code>ARRIVALS</code>. What happens to the watermark and to T13?</li>
<li>Change <code>DELAY</code> to 120 s. Is T13 still late? What happens to alert latency?</li>
<li>Add a rule: more than 1,000 in total on a card within 10 minutes. Add tests for it.</li>
<li>Make the correction job touch only cards that appear in the late table, and prove it gives the same result.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-false-limit',
            'title': 'Customers declined after a limit increase',
            'industry': 'Banking',
            'kind': 'Incident',
            'context': 'Customers raised their limits in the app and were flagged minutes later for exceeding the old '
                       'limit.',
            'architecture': 'Stream job looking up the latest card controls in a cache fed by CDC.',
            'volume': 'Illustrative.',
            'problem': 'False OVER_LIMIT alerts right after limit changes.',
            'symptoms': '<ul><li>Alerts clustered within a minute of limit changes.</li><li>CDC lag spikes at the '
                        'same times.</li></ul>',
            'impact': 'Complaints and analyst time.',
            'investigation': '<ol><li>Compared alert time, transaction time and limit change time.</li><li>Found '
                             'CDC events arriving after transactions with later event times.</li></ol>',
            'root_cause': 'Lookups used the latest controls received, not the controls as of the transaction time.',
            'mitigation': 'Suppressed OVER_LIMIT alerts within 2 minutes of a limit change.',
            'solution': 'An event-time temporal join with a watermark covering CDC lag; heartbeats on the CDC '
                        'connector.',
            'steps': '<ol><li>Versioned controls table.</li><li>Temporal join.</li><li>Heartbeats.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s version',
                     'src': '''arrival order: OVER_LIMIT:T09 raised (limit 500 seen; rise to 800 not yet arrived)
event-time order: limit change at 10:06:40 applied before T09 at 10:07:30 -> no alert'''},
            'alternatives': '<ul><li>Synchronous lookup to the card database (load and latency).</li></ul>',
            'tradeoffs': 'Alerts wait for the watermark.',
            'validation': 'Replay of the incident day without false alerts.',
            'monitoring': 'CDC lag and watermark lag.',
            'interview': '"Enrichment must be as of event time; latest-value lookups are wrong when CDC lags."',
        },
        {
            'id': 'sc-duplicate-cases',
            'title': 'Analysts working the same case twice',
            'industry': 'Banking',
            'kind': 'Incident',
            'context': 'After a job restart, analysts found duplicate cases for the same transaction.',
            'architecture': 'Stream job inserting alerts into a case table with generated ids.',
            'volume': 'Illustrative.',
            'problem': 'Replays after restarts created duplicate cases.',
            'symptoms': '<ul><li>Duplicate cases always followed restarts.</li></ul>',
            'impact': 'Wasted analyst time; customers contacted twice.',
            'investigation': '<ol><li>Matched duplicates to restart times.</li><li>Reviewed checkpoint and sink '
                             'semantics.</li></ol>',
            'root_cause': 'At-least-once replay into an insert-only sink.',
            'mitigation': 'A nightly duplicate clean-up.',
            'solution': 'Deterministic alert ids (rule and transaction id) and upserts.',
            'steps': '<ol><li>Alert id.</li><li>Unique key in the case table.</li><li>Upsert.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Upsert by alert id',
                     'src': '''INSERT INTO alerts (alert_id, rule, txn_id, card, status)
VALUES (:alert_id, :rule, :txn_id, :card, 'open')
ON CONFLICT (alert_id) DO NOTHING;   -- PostgreSQL; keeps analyst changes to status'''},
            'alternatives': '<ul><li>Transactional sink with two-phase commit.</li></ul>',
            'tradeoffs': 'Needs a stable id for every alert.',
            'validation': 'Crash tests at every point, as in the lab.',
            'monitoring': 'Alerts per transaction above 1 per rule.',
            'interview': '"Replays are normal; the sink must make them harmless."',
        },
        {
            'id': 'sc-corrections',
            'title': 'Measuring how wrong the stream is',
            'industry': 'Banking',
            'kind': 'Operations',
            'context': 'Risk managers asked how far they could trust real-time alerts.',
            'architecture': 'The lab\'s design with an hourly correction job.',
            'volume': 'Illustrative.',
            'problem': 'No measure of streaming accuracy.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Trust decided by anecdote.',
            'investigation': '<ol><li>Counted corrections per hour by rule.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Report added and withdrawn alerts per rule as a quality metric, and tune the delay against '
                        'it.',
            'steps': '<ol><li>Record corrections.</li><li>Dashboard.</li><li>Review monthly.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s correction',
                     'src': '''added     ['TRAVEL:T13']
withdrawn ['TRAVEL:T10']'''},
            'alternatives': '<ul><li>Longer delay (fewer corrections, later alerts).</li></ul>',
            'tradeoffs': 'Correction job cost.',
            'validation': 'Corrections fall after delay tuning.',
            'monitoring': 'Corrections per rule per hour.',
            'interview': '"Corrections are the accuracy metric of a streaming system."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['rules'], 'format': 'Conceptual',
         'q': 'Why does the pipeline deduplicate transactions before the rules?',
         'hint': 'T05.', 'solution': 'A duplicate would count twice in VELOCITY and could change TRAVEL; deduplicating '
                                     'by transaction id first keeps rule state correct.',
         'why': 'Rules are stateful.', 'alternatives': 'Idempotent producers (cover only producer retries).',
         'mistakes': 'Deduplicating only the alerts.', 'interview': 'Dedup before state.', 'related': ['#lab']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['cdc'], 'format': 'Conceptual',
         'q': 'Why are card controls read through CDC instead of queried per transaction?',
         'hint': 'Load and time.', 'solution': 'CDC gives every change with its time, so controls can be applied as of '
                                               'each transaction\'s time without loading the card database.',
         'why': 'History and scale.', 'alternatives': 'Cached lookups (latest value only).',
         'mistakes': 'Querying the OLTP database per event.', 'interview': 'CDC as a versioned table.',
         'related': ['real-time-cdc/cdc-debezium']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['alerts'], 'format': 'Multiple choice',
         'q': 'Which alert id makes replays harmless?',
         'options': ['A random UUID', 'rule:txn_id', 'The current time', 'An auto-increment number'], 'answer': 1,
         'hint': 'Deterministic.', 'solution': 'rule:txn_id.', 'why': 'Same input, same id.',
         'alternatives': 'A hash of the same fields.', 'mistakes': 'Generated ids.',
         'interview': 'Deterministic ids.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['late'], 'format': 'Conceptual',
         'q': 'What happens to T13 in the stream, and why?',
         'hint': 'Watermark.', 'solution': 'It goes to the late table, because it arrived when the watermark (10:08:20) '
                                           'had passed its time (10:08:00).',
         'why': 'Records behind the watermark cannot be applied in order.', 'alternatives': 'Longer delay.',
         'mistakes': 'Dropping late records silently.', 'interview': 'Late path, then correct.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using monitor.py, a card X has limit 100. Apply transactions Z1 (40, GB, 5 s), Z2 (30, GB, 20 s) and Z3 '
              '(150, FR, 50 s). Which alerts does each raise?',
         'hint': 'Three rules on Z3.',
         'solution': "from monitor import Rules\n"
                     "r = Rules()\n"
                     "r.apply('controls', (1, 'X', 100, False, 0))\n"
                     "for t in [('Z1', 'X', 40, 'GB', 5), ('Z2', 'X', 30, 'GB', 20), ('Z3', 'X', 150, 'FR', 50)]:\n"
                     "    print([a['alert_id'] for a in r.apply('txns', t)])",
         'output': "[]\n[]\n['OVER_LIMIT:Z3', 'VELOCITY:Z3', 'TRAVEL:Z3']",
         'why': 'Over 100, third within 60 s, GB to FR within 10 minutes.', 'alternatives': 'None.',
         'mistakes': 'Forgetting the current transaction counts toward velocity.', 'interview': 'Rules compose.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using monitor.py, what are the watermark and the number of buffered records after the first 12 '
              'arrivals?',
         'hint': 'Minimum of the two inputs.',
         'solution': "from monitor import ARRIVALS, Monitor\n"
                     "m = Monitor()\n"
                     "for item in ARRIVALS[:12]:\n"
                     "    m.process(item, {}, {})\n"
                     "print(m.watermark, len(m.state['pending']))",
         'output': '90 4',
         'why': 'Transactions have reached 150 s and controls 200 s: min 150 minus 60.',
         'alternatives': 'None.', 'mistakes': 'Using the controls maximum.', 'interview': 'Slowest input sets it.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['heartbeats'], 'format': 'Debugging',
         'q': 'Without CDC heartbeats, alerts stop for hours overnight. Why?',
         'hint': 'Quiet table.', 'solution': 'The controls input has no new events, so its largest event time stops; '
                                             'the watermark is the minimum of both inputs, so nothing is released.',
         'why': 'Sparse inputs stall watermarks.', 'alternatives': 'Idle handling, with care.',
         'mistakes': 'Blaming the rules.', 'interview': 'Heartbeats move event time.',
         'related': ['real-time-cdc/streaming-joins-monitoring']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['order'], 'format': 'Scenario',
         'q': 'Why is OVER_LIMIT:T09 raised in arrival order but not in event-time order?',
         'hint': 'CDC lag.', 'solution': 'T09 (10:07:30) arrived before the limit rise (10:06:40). In arrival order it '
                                         'is checked against the old limit of 500; in event-time order the rise is '
                                         'applied first and 700 is within 800.',
         'why': 'As-of-event-time enrichment.', 'alternatives': 'Temporal join.',
         'mistakes': 'Latest-value lookups.', 'interview': 'Enrich as of event time.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['reconcile'], 'format': 'Conceptual',
         'q': 'Why can one late record cause both a missing and an extra alert?',
         'hint': 'TRAVEL compares with the previous transaction.', 'solution': 'Without T13, T10 is compared with an '
                                                                               'older transaction in another country '
                                                                               '(extra TRAVEL:T10), and T13 is never '
                                                                               'evaluated (missing TRAVEL:T13).',
         'why': 'Stateful rules depend on sequence.', 'alternatives': 'None.',
         'mistakes': 'Only adding missing alerts.', 'interview': 'Corrections add and withdraw.',
         'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['recovery'], 'format': 'Scenario',
         'q': 'The lab crashes after every arrival and always ends with the same alert store. Which two design '
              'choices make that true?',
         'hint': 'State and sink.', 'solution': 'All rule state, buffers and offsets are checkpointed together, so '
                                                'a restart recomputes exactly the same alerts; and alerts are '
                                                'upserted by deterministic id, so repeated writes change nothing.',
         'why': 'Consistent state plus idempotent output.', 'alternatives': 'Transactional sinks.',
         'mistakes': 'Keeping some state outside the checkpoint.', 'interview': 'Replay to the same answer.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['latency'], 'format': 'Architecture design',
         'q': 'The business wants blocked-card alerts instantly, but the pipeline waits for the watermark. Design '
              'for both.',
         'hint': 'Two paths.', 'solution': 'A stateless fast path checks each transaction against the latest known '
                                           'controls and raises provisional BLOCKED alerts immediately; the ordered '
                                           'path confirms or withdraws them when the watermark passes.',
         'why': 'Different rules need different freshness.', 'alternatives': 'Shorter delay for everything.',
         'mistakes': 'One delay for every rule.', 'interview': 'Provisional then confirmed.',
         'related': ['real-time-cdc/batch-microbatch-continuous']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['state'], 'format': 'Configuration',
         'q': 'What keyed state does this pipeline keep, and how is each part bounded?',
         'hint': 'Four kinds.', 'solution': 'Dedup ids (TTL longer than the delay plus resend window); per-card '
                                            'history (only the last 10 minutes for TRAVEL and 60 s for VELOCITY); '
                                            'card controls (one row per card, compacted); the watermark buffer '
                                            '(bounded by the delay).',
         'why': 'Unbounded state fails eventually.', 'alternatives': 'None.',
         'mistakes': 'Keeping all history.', 'interview': 'Every state needs a bound.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Present the production design for this pipeline in five minutes.',
         'hint': 'Architect concepts.', 'solution': 'Kafka topics keyed by card; Debezium CDC with heartbeats into a '
                                                    'compacted topic; Flink event-time temporal join and keyed '
                                                    'state with exactly-once checkpoints; alerts upserted by '
                                                    'rule and transaction id with status and audit; late side '
                                                    'output and hourly correction; monitoring of lags, watermarks, '
                                                    'checkpoints and corrections.',
         'why': 'Each part answers a failure mode.', 'alternatives': 'Spark Structured Streaming for the stateful '
                                                                    'part.',
         'mistakes': 'Listing technologies without the failures they handle.',
         'interview': 'Failure modes first, components second.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['delay'], 'format': 'Scenario',
         'q': 'Corrections run at 2% of alerts and analysts complain about withdrawn alerts. What do you change?',
         'hint': 'Measure first.', 'solution': 'Measure lateness of each input; if most corrections come from records '
                                               'just beyond the delay, raise it and accept slower alerts; if from '
                                               'one source, fix that source or give it a separate path; show '
                                               'provisional status clearly to analysts.',
         'why': 'The delay is a tunable trade-off.', 'alternatives': 'Rule-specific delays.',
         'mistakes': 'Raising the delay blindly.', 'interview': 'Tune from measurements.',
         'related': ['real-time-cdc/event-time-windows-watermarks']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['governance'], 'format': 'Open-ended',
         'q': 'A regulator asks how you know the monitoring system did not miss alerts last quarter. What evidence do '
              'you provide?',
         'hint': 'Reference.', 'solution': 'The correction job\'s reconciliation of every period against a batch '
                                           'reference over all data, with counts of added and withdrawn alerts; the '
                                           'alert audit trail; crash and replay tests; and lineage from transaction '
                                           'to alert by deterministic ids.',
         'why': 'Completeness must be demonstrable.', 'alternatives': 'Sampling audits.',
         'mistakes': 'Relying on uptime as evidence.', 'interview': 'Reconciliation is the evidence.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Latest-value enrichment', 'why': 'Wrong when CDC lags.', 'detect': 'False alerts near control '
                                                                                       'changes.',
         'instead': 'As-of-event-time temporal join.', 'caveat': 'Adds watermark latency.'},
        {'title': 'Insert-only alert sink', 'why': 'Replays duplicate cases.', 'detect': 'Duplicates after '
                                                                                         'restarts.',
         'instead': 'Upsert by deterministic id.', 'caveat': 'Preserve analyst status on conflict.'},
        {'title': 'Dropping late records', 'why': 'Missed and false alerts never corrected.',
         'detect': 'Reference and stream disagree.', 'instead': 'Late table and correction job.',
         'caveat': 'Corrections must be visible to analysts.'},
        {'title': 'No heartbeats on sparse CDC', 'why': 'The watermark stalls.', 'detect': 'Alerts stop in quiet '
                                                                                            'periods.',
         'instead': 'Debezium heartbeats.', 'caveat': 'Consumers must ignore heartbeat records.'},
    ],
    'decision': {
        'intro': 'Design choices in the case study.',
        'rows': [
            ('Enrich with controls', 'Event-time temporal join over CDC', 'Correct as of the transaction.'),
            ('Stateful rules', 'Event-time order via watermark', 'Latency of the delay.'),
            ('Alert output', 'Upsert by rule:txn_id with status', 'Replays harmless.'),
            ('Late data', 'Late table plus correction job', 'Add and withdraw.'),
            ('Instant rules', 'Stateless provisional path', 'Confirmed later.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'The watermark in the lab is:', 'options': ['Min of both inputs\' max event time minus 60 s',
                                                              'The latest transaction time',
                                                              'The wall clock', 'The CDC time only'],
             'answer': 0, 'explain': 'Minimum over inputs.', 'topic': 'Watermarks'},
            {'q': 'OVER_LIMIT:T09 in arrival order is:', 'options': ['A false alert', 'Correct', 'Late',
                                                                     'A duplicate'],
             'answer': 0, 'explain': 'The limit rise had not arrived.', 'topic': 'Order'},
            {'q': 'The correction job:', 'options': ['Adds and withdraws alerts', 'Only adds', 'Only deletes',
                                                     'Restarts the stream'],
             'answer': 0, 'explain': 'Late data can do both.', 'topic': 'Reconciliation'},
            {'q': 'Crashing after every arrival gave:', 'options': ['One final alert store', '21 stores',
                                                                    'Duplicates', 'Missing alerts'],
             'answer': 0, 'explain': 'Checkpointed state plus upserts.', 'topic': 'Recovery'},
            {'q': 'Heartbeats in CDC exist to:', 'options': ['Move event time on quiet tables', 'Carry data',
                                                             'Replace snapshots', 'Compress topics'],
             'answer': 0, 'explain': 'Watermark progress.', 'topic': 'CDC'},
            {'q': 'Alerts need a status because:', 'options': ['Some must be withdrawn', 'Mongo requires it',
                                                               'Kafka requires it', 'It speeds queries'],
             'answer': 0, 'explain': 'Corrections.', 'topic': 'Alerts'},
        ],
        'assignment': '<p>Write a two-page design document for this pipeline in your organisation\'s terms: inputs, '
                      'rules, delays, sinks, late handling, recovery and monitoring, with evidence from the lab. Add '
                      'one new rule to the lab with tests, and report its effect on the reconciliation.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: design 5, rule and tests 3, reconciliation 2. Pass: 4 of '
                   '6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Dedup before stateful rules.', 'Enrich as of event time, not latest value.',
                  'Watermark = min over inputs, minus delay; heartbeats keep it moving.',
                  'Late records: late table, then correction that adds and withdraws.',
                  'Checkpoint all state together; upsert alerts by deterministic id.',
                  'Corrections per rule measure streaming accuracy.'],
        'terms': [('Temporal join', 'Join to a table as of a row\'s time.'), ('Heartbeat', 'Record that advances '
                                                                                            'event time.'),
                  ('Late table', 'Where records behind the watermark go.'),
                  ('Correction job', 'Batch recompute that fixes stream output.'),
                  ('Alert id', 'Deterministic key for an alert.'), ('Provisional alert', 'Raised early, confirmed '
                                                                                         'later.')],
        'configs': [('DELAY', '60 s in the lab', 'Alert latency against corrections'),
                    ('heartbeat.interval.ms', 'Debezium connector', 'Emit heartbeats'),
                    ('FOR SYSTEM_TIME AS OF', 'Flink SQL', 'Event-time temporal join'),
                    ('checkpoint interval', '5 arrivals in the lab', 'Replay length after a crash'),
                    ('alert key', 'rule:txn_id', 'Idempotent alerts')],
        'practices': ['Test crash at every point.', 'Reconcile every period.', 'Expose alert status to analysts.',
                      'Monitor watermark lag per input.'],
        'talking': ['Every failure mode has a component that answers it.', 'Corrections are an accuracy metric.',
                    'Replays are normal; make them harmless.'],
    },
    'references': [
        {'title': 'Apache Flink documentation: Joins - event-time temporal join',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/table/sql/queries/joins/',
         'version': 'stable', 'note': 'Versioned tables and FOR SYSTEM_TIME AS OF.'},
        {'title': 'Apache Flink documentation: Process function and timers',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/'
                'process_function/', 'version': 'stable', 'note': 'Keyed state and event-time timers.'},
        {'title': 'Debezium documentation: MySQL connector - heartbeat.interval.ms',
         'url': 'https://debezium.io/documentation/reference/stable/connectors/mysql.html', 'version': 'stable',
         'note': 'Heartbeat messages and why they matter.'},
    ],
}
