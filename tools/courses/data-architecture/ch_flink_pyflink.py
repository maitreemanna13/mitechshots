"""Chapter: Apache Flink and PyFlink (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Flink documentation and source (KeyGroupRangeAssignment, watermark strategies, process
functions); explanations, code, examples and diagrams are original. Lab code: tools/course_code/flink_model, run by
tools/test_course_code.py. PyFlink code in this chapter is marked untested: the lab environment does not install
PyFlink.
"""

CHAPTER = {
    'slug': 'flink-pyflink',
    'title': 'Apache Flink and PyFlink',
    'description': 'How Flink runs stateful streams: tasks and slots, keyed state and key groups, event-time timers '
                   'and watermarks, and the PyFlink Table and DataStream APIs.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Flink 1.20 and 2.x concepts. The lab is a pure-Python model (Python 3.10) of Flink\'s key '
                'group assignment and timer rules; PyFlink examples are untested here and should be run against '
                'your Flink version.',
    'lab_minutes': 45,
    'prerequisites': [
        'Spark Structured Streaming (previous chapter).',
        'Kafka partitions and consumer groups.',
    ],
    'objectives': [
        'Describe Flink\'s runtime: JobManager, TaskManagers, slots, parallelism and operator chaining.',
        'Explain keyed state, key groups and why max parallelism is fixed once state exists.',
        'Use event-time timers and watermarks in a keyed process function, and predict when timers fire.',
        'Write PyFlink jobs with the Table API (SQL) and the DataStream API.',
        'Choose between Flink and Spark Structured Streaming for a workload.',
    ],
    'why': '<p>Flink is the usual choice when a stream job needs per-event latency, large keyed state, or timers: '
           'fraud rules, session tracking, alerting when something did not happen. Its core ideas are few: keyed '
           'state partitioned into key groups, event time driven by watermarks, and timers that fire when the '
           'watermark passes them. Getting them right decides whether alerts are correct and whether the job can '
           'scale later.</p>'
           '<p>The lab models those rules in plain Python so you can test them without a cluster, including a key '
           'hash ported from Flink\'s source and a timer runtime that follows Flink\'s watermark rule.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Data Architect'],
    'outcomes': [
        'A tested model of key groups and rescaling.',
        'A tested "did not happen" alert using event-time timers.',
        'PyFlink starting points for SQL and DataStream jobs.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Apache Flink</strong> is a stream processor: it handles each event as it arrives, keeps state between
events, and can process unbounded streams and bounded (batch) data with the same engine.</p>
<ul>
<li>A <strong>job</strong> is a graph of operators (sources, transformations, sinks).</li>
<li>The <strong>JobManager</strong> schedules the job and coordinates checkpoints; <strong>TaskManagers</strong> run
the work in <strong>task slots</strong>.</li>
<li>Each operator runs as several parallel <strong>subtasks</strong>. Operators that pass records one-to-one are
<strong>chained</strong> into one task to avoid serialisation.</li>
<li><strong>keyBy</strong> sends all events with the same key to the same subtask, where <strong>keyed state</strong>
(values, lists, maps) is kept per key.</li>
</ul>
<p><strong>PyFlink</strong> is Flink's Python API. It offers the Table API (with SQL) and the DataStream API; Python
functions run in Python worker processes or threads alongside the Java runtime.</p>''',
        'intermediate': '''
<p><strong>Key groups.</strong> Keyed state is not divided by key directly. Each key hashes into one of
<code>maxParallelism</code> <strong>key groups</strong>, and each subtask owns a contiguous range of them. With max
parallelism 128 and 4 subtasks, subtask 0 owns groups 0 to 31; in the lab, 10,000 keys spread 2,475 to 2,542 per
subtask.</p>
<p><strong>Rescaling.</strong> Restarting from a savepoint with 6 subtasks moves 95 of 128 key groups, carrying 7,403
of 10,000 keys. A plain <code>hash % parallelism</code> would move a similar number (6,665), so key groups do not
reduce movement. What they give is cheap movement: each new subtask reads a few contiguous ranges of state instead of
scanning every old subtask's state for its keys.</p>
<p><strong>Max parallelism is fixed.</strong> Because key groups are baked into state, you cannot change
<code>maxParallelism</code> without losing keyed state. Flink's default is 1.5 x parallelism rounded up to a power of
two, at least 128 and at most 32,768 (128 for parallelism 4, 256 for 100). Set it explicitly, with room to grow, for
any long-lived stateful job.</p>
<p><strong>Event time.</strong> Each record has a timestamp. A <strong>watermark</strong> says "no more records with
timestamps at or below this are expected". The bounded-out-of-orderness strategy emits the largest timestamp seen,
minus the allowed delay, minus 1 ms.</p>''',
        'advanced': '''
<p><strong>Timers.</strong> In a <code>KeyedProcessFunction</code>, an event-time timer registered for time T fires
when the watermark reaches T. Timers are per key and per timestamp, kept in state and checkpointed. They are how Flink
detects things that did not happen: no confirmation within five minutes, no heartbeat, a session gap.</p>
<p><strong>In the lab</strong> a card authorisation registers a timer five minutes later; a confirmation cancels it
only if the confirmation's own event time is before the deadline. With no watermark delay and in-order data, alerts
fire as soon as the watermark passes the deadline. With a two-minute delay, the same three alerts fire later in
processing (card 3's at watermark 599 s instead of 539 s). The results agree; only latency differs.</p>
<p><strong>Out-of-order data.</strong> When a confirmation at 4 minutes arrives after an event at 6 minutes, a
zero-delay watermark has already passed the 5-minute deadline: a false alert. A 2-minute delay absorbs it. The delay
trades alert latency for tolerance of disorder; choose it from measured lateness.</p>
<p><strong>Late data in process functions.</strong> Unlike windows, a process function still receives events older
than the watermark. Its logic must decide what they mean, which is why the lab compares the confirmation's event time
with the deadline instead of assuming arrival order.</p>
<p><strong>State backends.</strong> The heap-based backend keeps state as objects in memory (fast, limited by heap);
the RocksDB backend keeps it on local disk (large state, incremental checkpoints, slower per access). Flink 2.0 adds
disaggregated state, storing state remotely for faster rescaling and recovery.</p>''',
        'architect': '''
<p><strong>Flink or Spark Structured Streaming?</strong> Flink: per-event latency, large keyed state, timers and
complex event logic, long-running stateful jobs with savepoint-based upgrades. Spark: teams already on Spark, micro-
batch latency is enough, unified batch and streaming code on a lakehouse, scheduled incremental jobs. Both offer SQL;
Flink SQL covers windows, joins and pattern matching (<code>MATCH_RECOGNIZE</code>).</p>
<p><strong>PyFlink in production.</strong> Table API and SQL jobs written in Python run mostly in the JVM, so Python
mainly builds the plan. DataStream jobs with Python functions move records between the JVM and Python: plan for that
cost, prefer SQL and built-in functions for heavy paths, and use Python for logic that needs it. Package
dependencies with the job and pin the Python version supported by your Flink release.</p>
<p><strong>Design rules for stateful jobs.</strong> Set max parallelism explicitly; give operators stable UIDs so state
maps to operators across versions; set state TTL for keys that go quiet; choose the RocksDB backend when state
outgrows memory; and size the watermark delay from measured disorder. The next chapters cover watermarks, state and
checkpoints in depth.</p>
<p><strong>Deployment.</strong> Flink runs standalone, on Kubernetes (often through the Flink Kubernetes Operator) or
on YARN, in application mode (one cluster per job, the common production choice) or session mode (shared cluster).
Managed services exist on all major clouds.</p>''',
    },
    'diagrams': [
        {
            'id': 'flink-runtime',
            'title': 'A Flink job at runtime',
            'caption': 'Source and map are chained; keyBy redistributes records so each key reaches one subtask, which '
                       'holds that key\'s state.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="fr-t fr-d" class="dg">
<title id="fr-t">Flink runtime</title>
<desc id="fr-d">The JobManager coordinates two TaskManagers. Each runs subtasks of a chained source and map, followed by a keyBy exchange to keyed process subtasks, each holding keyed state for its key groups, then sinks.</desc>
<rect class="dg-warn" x="10" y="10" width="620" height="34" rx="4"/>
<text class="dg-txt" x="22" y="32">JobManager: scheduling, checkpoint coordination</text>
<g class="dg-box"><rect x="10" y="60" width="150" height="56" rx="4"/><rect x="10" y="140" width="150" height="56" rx="4"/>
<rect x="250" y="60" width="200" height="56" rx="4"/><rect x="250" y="140" width="200" height="56" rx="4"/>
<rect x="530" y="60" width="100" height="56" rx="4"/><rect x="530" y="140" width="100" height="56" rx="4"/></g>
<g class="dg-txt"><text x="20" y="84">source -> map</text><text x="20" y="164">source -> map</text>
<text x="260" y="84">keyed process [0]</text><text x="260" y="164">keyed process [1]</text>
<text x="540" y="92">sink</text><text x="540" y="172">sink</text></g>
<g class="dg-mut"><text x="20" y="104">chained</text><text x="20" y="184">chained</text>
<text x="260" y="104">state: key groups 0-63</text><text x="260" y="184">state: key groups 64-127</text></g>
<g class="dg-line"><line x1="160" y1="88" x2="250" y2="88"/><line x1="160" y1="88" x2="250" y2="168"/><line x1="160" y1="168" x2="250" y2="88"/><line x1="160" y1="168" x2="250" y2="168"/>
<line x1="450" y1="88" x2="530" y2="88"/><line x1="450" y1="168" x2="530" y2="168"/></g>
<text class="dg-mut" x="180" y="132">keyBy</text>
</svg>''',
        },
        {
            'id': 'key-groups',
            'title': 'Rescaling moves key-group ranges',
            'caption': 'From the lab: 128 key groups over 4 subtasks, then 6. Each new subtask reads contiguous '
                       'ranges of the old state.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="kg-t kg-d" class="dg">
<title id="kg-t">Key groups before and after rescaling</title>
<desc id="kg-d">With 4 subtasks, ranges 0 to 31, 32 to 63, 64 to 95 and 96 to 127. With 6 subtasks, ranges 0 to 21, 22 to 42, 43 to 63, 64 to 85, 86 to 106 and 107 to 127.</desc>
<text class="dg-txt" x="10" y="40">4 subtasks</text>
<g class="dg-acc"><rect x="110" y="24" width="128" height="26" rx="2"/><rect x="238" y="24" width="128" height="26" rx="2"/><rect x="366" y="24" width="128" height="26" rx="2"/><rect x="494" y="24" width="128" height="26" rx="2"/></g>
<g class="dg-mut"><text x="116" y="42">0-31</text><text x="244" y="42">32-63</text><text x="372" y="42">64-95</text><text x="500" y="42">96-127</text></g>
<text class="dg-txt" x="10" y="110">6 subtasks</text>
<g class="dg-box"><rect x="110" y="94" width="88" height="26" rx="2"/><rect x="198" y="94" width="84" height="26" rx="2"/><rect x="282" y="94" width="84" height="26" rx="2"/>
<rect x="366" y="94" width="88" height="26" rx="2"/><rect x="454" y="94" width="84" height="26" rx="2"/><rect x="538" y="94" width="84" height="26" rx="2"/></g>
<g class="dg-mut"><text x="114" y="112">0-21</text><text x="202" y="112">22-42</text><text x="286" y="112">43-63</text><text x="370" y="112">64-85</text><text x="458" y="112">86-106</text><text x="542" y="112">107-127</text></g>
<text class="dg-mut" x="110" y="150">max parallelism 128 stays fixed: it defines the key groups</text>
</svg>''',
        },
        {
            'id': 'timer',
            'title': 'An event-time timer',
            'caption': 'A timer at the deadline fires when the watermark reaches it. A larger delay fires later but '
                       'tolerates disorder.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tm-t tm-d" class="dg">
<title id="tm-t">Timer and watermark</title>
<desc id="tm-d">Authorisation at 0 minutes registers a timer at 5 minutes. A confirmation with event time 4 minutes arrives after an event at 6 minutes. With zero delay the watermark passes 5 minutes first and a false alert fires. With a 2-minute delay the watermark is at about 4 minutes, so the confirmation cancels the timer in time.</desc>
<g class="dg-line"><line x1="20" y1="60" x2="620" y2="60"/></g>
<g class="dg-mut"><text x="20" y="80">0</text><text x="180" y="80">4 min</text><text x="240" y="80">5 min</text><text x="300" y="80">6 min</text></g>
<rect class="dg-acc" x="16" y="40" width="10" height="20"/><text class="dg-txt" x="30" y="36">auth: timer at 5 min</text>
<rect class="dg-warn" x="236" y="40" width="10" height="20"/>
<text class="dg-txt" x="20" y="120">delay 0: event at 6 min moves watermark past 5 min -> false alert</text>
<text class="dg-txt" x="20" y="150">delay 2 min: watermark at 4 min, confirmation at 4 min cancels the timer</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Compute key groups and rescaling with Flink\'s assignment rules, and run a keyed process function '
                'with event-time timers under two watermark delays.',
        'setup': '<p>Python 3.9 or later; PyFlink is not needed for the lab. To run the PyFlink examples in the '
                 'scenarios, install the PyFlink version that matches your Flink cluster in a separate virtual '
                 'environment.</p>',
        'steps': [
            '<strong>Read <code>keygroups.py</code>:</strong> key to hash, hash to key group, key group to subtask.',
            '<strong>Read <code>process.py</code>:</strong> find the watermark formula and the timer check.',
            '<strong>Run</strong> <code>python flink_lab.py</code>.',
            '<strong>Compare 3a and 3b:</strong> same alerts, different points in processing.',
            '<strong>Section 4:</strong> explain the false alert. Then run '
            '<code>python -m unittest test_flink_model.py</code>.',
        ],
        'code': [
            {'title': 'keygroups.py', 'lang': 'python', 'status': 'tested', 'file': 'flink_model/keygroups.py'},
            {'title': 'process.py', 'lang': 'python', 'status': 'tested', 'file': 'flink_model/process.py'},
            {'title': 'flink_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'flink_model/flink_lab.py',
             'output': 'flink_model/flink_lab'},
            {'title': 'test_flink_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'flink_model/test_flink_model.py'},
        ],
        'verify': '''<ul>
<li>Default max parallelism: 128, 256 and 512 for parallelism 4, 100 and 200.</li>
<li>Rescaling 4 to 6: 95 of 128 key groups and 7,403 of 10,000 keys move.</li>
<li>Both watermark delays alert for cards 2, 3 and 5; card 3's alert comes at watermark 539 s or 599 s.</li>
<li>The out-of-order confirmation gives 1 false alert with no delay and none with 2 minutes.</li>
</ul>''',
        'extend': '''<ul>
<li>Add state TTL: drop a pending authorisation after an hour without events for the key.</li>
<li>Add a processing-time timer and compare its behaviour when replaying a day of data.</li>
<li>Run the PyFlink DataStream example against a local Flink and compare its alerts with the model.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-max-parallelism',
            'title': 'A job that could not scale past 128',
            'industry': 'Gaming',
            'kind': 'Capacity',
            'context': 'A player-session job started with parallelism 8 and grew to need 200 subtasks.',
            'architecture': 'Flink with RocksDB state, default max parallelism.',
            'volume': 'Illustrative: tens of millions of active keys.',
            'problem': 'Restoring with parallelism 200 failed: the savepoint\'s max parallelism was 128.',
            'symptoms': '<ul><li>Restore error about max parallelism.</li></ul>',
            'impact': 'A rebuild of state from Kafka history was needed.',
            'investigation': '<ol><li>Read the savepoint\'s max parallelism.</li></ol>',
            'root_cause': 'The default max parallelism was derived from the initial parallelism and is fixed in '
                          'state.',
            'mitigation': 'Run at 128 while rebuilding.',
            'solution': 'Set max parallelism explicitly (for example 4,096) on every stateful job from the start.',
            'steps': '<ol><li>Set the option.</li><li>Rebuild state from source history.</li></ol>',
            'code': {'lang': 'python', 'status': 'untested', 'title': 'PyFlink: set max parallelism',
                     'src': '''from pyflink.datastream import StreamExecutionEnvironment

env = StreamExecutionEnvironment.get_execution_environment()
env.set_parallelism(8)
env.set_max_parallelism(4096)   # fixed once state exists: choose it for future scale'''},
            'alternatives': '<ul><li>State Processor API to rewrite state (Java).</li></ul>',
            'tradeoffs': 'Very high values add a little overhead per key group.',
            'validation': 'Restore a savepoint at a higher parallelism in staging.',
            'monitoring': 'Busy time per subtask.',
            'interview': '"Max parallelism defines key groups; we set it explicitly on day one."',
        },
        {
            'id': 'sc-missing-confirmation',
            'title': 'Alerting on payments that were never confirmed',
            'industry': 'Payments',
            'kind': 'Design',
            'context': 'Authorisations must be confirmed within five minutes; otherwise operations must investigate.',
            'architecture': 'Kafka topics for authorisations and confirmations; Flink job.',
            'volume': 'Illustrative.',
            'problem': 'Detect absence of an event in event time, tolerant of disorder.',
            'symptoms': '<ul><li>Not applicable (design).</li></ul>',
            'impact': 'Unconfirmed payments stuck.',
            'investigation': '<ol><li>Measure lateness distribution of confirmations.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Keyed process function with an event-time timer per authorisation, a watermark delay from '
                        'measured lateness, and confirmation compared with the deadline by event time.',
            'steps': '<ol><li>Union the two streams keyed by payment ID.</li><li>Register timers.</li>'
                     '<li>Emit alerts.</li></ol>',
            'code': {'lang': 'python', 'status': 'untested', 'title': 'PyFlink KeyedProcessFunction',
                     'src': '''from pyflink.common import Types
from pyflink.datastream import KeyedProcessFunction, RuntimeContext
from pyflink.datastream.state import ValueStateDescriptor

class NoConfirmation(KeyedProcessFunction):
    def open(self, ctx: RuntimeContext):
        self.deadline = ctx.get_state(ValueStateDescriptor("deadline", Types.LONG()))

    def process_element(self, value, ctx):
        if value["kind"] == "auth":
            t = ctx.timestamp() + 5 * 60 * 1000
            self.deadline.update(t)
            ctx.timer_service().register_event_time_timer(t)
        elif value["kind"] == "confirm" and self.deadline.value() is not None \\
                and ctx.timestamp() < self.deadline.value():
            self.deadline.clear()

    def on_timer(self, timestamp, ctx):
        if self.deadline.value() == timestamp:
            self.deadline.clear()
            yield {"payment": ctx.get_current_key(), "alert": "not confirmed", "deadline": timestamp}'''},
            'alternatives': '<ul><li>Flink SQL MATCH_RECOGNIZE with a time constraint.</li></ul>',
            'tradeoffs': 'Delay versus false alerts.',
            'validation': 'Replay a day of events; compare alerts with a batch query.',
            'monitoring': 'Alert rate, watermark lag.',
            'interview': '"Timers fire on watermarks; the confirmation is judged by its event time."',
        },
        {
            'id': 'sc-sql-first',
            'title': 'Python UDFs slowing a high-volume job',
            'industry': 'Telecoms',
            'kind': 'Performance',
            'context': 'A PyFlink job parsed and filtered call records with Python functions.',
            'architecture': 'PyFlink DataStream with Python map and filter.',
            'volume': 'Illustrative: high event rates.',
            'problem': 'Throughput far below the Java equivalent.',
            'symptoms': '<ul><li>Backpressure at the Python operators.</li></ul>',
            'impact': 'Growing lag.',
            'investigation': '<ol><li>Flink UI: busy and backpressured operators.</li></ol>',
            'root_cause': 'Every record crossed between the JVM and Python.',
            'mitigation': 'Increase parallelism.',
            'solution': 'Move parsing and filtering to Flink SQL with built-in functions; keep Python only for '
                        'logic that needs it.',
            'steps': '<ol><li>Rewrite in SQL.</li><li>Measure.</li></ol>',
            'code': {'lang': 'python', 'status': 'untested', 'title': 'PyFlink Table API with SQL',
                     'src': '''from pyflink.table import EnvironmentSettings, TableEnvironment

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.execute_sql("""
CREATE TABLE calls (
  caller STRING, seconds INT, ts TIMESTAMP(3),
  WATERMARK FOR ts AS ts - INTERVAL '30' SECOND
) WITH ('connector' = 'kafka', 'topic' = 'calls',
        'properties.bootstrap.servers' = 'localhost:9092',
        'scan.startup.mode' = 'earliest-offset', 'format' = 'json')""")
t_env.execute_sql("""
SELECT window_start, caller, SUM(seconds) AS seconds
FROM TABLE(TUMBLE(TABLE calls, DESCRIPTOR(ts), INTERVAL '10' MINUTES))
GROUP BY window_start, window_end, caller""").print()'''},
            'alternatives': '<ul><li>Java or Scala for hot paths.</li></ul>',
            'tradeoffs': 'SQL is less flexible.',
            'validation': 'Throughput test.',
            'monitoring': 'Backpressure per operator.',
            'interview': '"In PyFlink, SQL runs in the JVM; Python functions cost a boundary crossing."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['runtime'], 'format': 'Conceptual',
         'q': 'What do the JobManager and TaskManagers do?',
         'hint': 'Coordinate versus run.', 'solution': 'The JobManager schedules tasks and coordinates checkpoints; '
                                                      'TaskManagers run subtasks in task slots.',
         'why': 'Separation of control and work.', 'alternatives': 'None.', 'mistakes': 'Running work on the '
                                                                                        'JobManager.',
         'interview': 'Coordinator and workers.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['keyby'], 'format': 'Conceptual',
         'q': 'What does keyBy guarantee?',
         'hint': 'Same key.', 'solution': 'All records with the same key go to the same subtask, where that key\'s '
                                          'state lives.',
         'why': 'Keyed state needs locality.', 'alternatives': 'Broadcast state for shared data.',
         'mistakes': 'Keying by a skewed field.', 'interview': 'Same key, same subtask.', 'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['watermark'], 'format': 'Multiple choice',
         'q': 'With bounded out-of-orderness of 2 minutes and a largest timestamp of 10:00:00, the watermark is:',
         'options': ['10:00:00', '09:58:00', '09:57:59.999', '10:02:00'], 'answer': 2,
         'hint': 'Minus 1 ms.', 'solution': '09:57:59.999.', 'why': 'Largest timestamp minus delay minus 1 ms.',
         'alternatives': 'Custom generators.', 'mistakes': 'Forgetting the delay.', 'interview': 'Max - delay - 1.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['pyflink'], 'format': 'Conceptual',
         'q': 'Which PyFlink API runs mostly in the JVM?',
         'hint': 'Declarative.', 'solution': 'The Table API and SQL, unless they call Python UDFs.',
         'why': 'Python builds the plan.', 'alternatives': 'DataStream with Python functions.',
         'mistakes': 'Assuming all PyFlink is slow.', 'interview': 'SQL runs in the JVM.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['keygroups'], 'format': 'Scenario',
         'q': 'Why can you not change max parallelism on a running stateful job?',
         'hint': 'State layout.', 'solution': 'Keyed state is stored by key group, and the number of key groups is '
                                              'max parallelism; changing it would require rehashing all state.',
         'why': 'Key groups are the unit of state.', 'alternatives': 'Rewrite state with the State Processor API.',
         'mistakes': 'Relying on the default.', 'interview': 'Key groups are baked into state.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['timers'], 'format': 'Conceptual',
         'q': 'When does an event-time timer fire?',
         'hint': 'Watermark.', 'solution': 'When the watermark reaches the timer\'s timestamp.',
         'why': 'Event time progress.', 'alternatives': 'Processing-time timers fire on the wall clock.',
         'mistakes': 'Expecting firing on wall-clock time.', 'interview': 'On the watermark.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['chaining'], 'format': 'Conceptual',
         'q': 'What is operator chaining and when is it broken?',
         'hint': 'One task.', 'solution': 'Operators with one-to-one connections and the same parallelism run in one '
                                          'task, avoiding serialisation; keyBy, rebalance or different parallelism '
                                          'break chains.',
         'why': 'Efficiency.', 'alternatives': 'disableChaining for debugging.', 'mistakes': 'Unnecessary '
                                                                                             'rebalances.',
         'interview': 'Fused operators.', 'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using keygroups.py, which subtask owns key group 100 with max parallelism 128 and parallelism 6?',
         'hint': 'operator_index.', 'solution': 'from keygroups import operator_index; '
                                                'print(operator_index(100, 128, 6))',
         'output': '4', 'why': '100 x 6 // 128 = 4.', 'alternatives': 'Look up key_group_ranges.',
         'mistakes': 'Using modulo.', 'interview': 'Group x parallelism / max parallelism.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['late'], 'format': 'Debugging',
         'q': 'A no-confirmation alert fired although the confirmation exists. What do you check?',
         'hint': 'Disorder.', 'solution': 'Whether the confirmation arrived after the watermark passed the deadline '
                                          '(watermark delay too small), and whether the logic compares event times '
                                          'rather than arrival order.',
         'why': 'Event time versus arrival.', 'alternatives': 'Retract alerts on late confirmation.',
         'mistakes': 'Using processing-time timers for event logic.', 'interview': 'Measure lateness; size the '
                                                                                   'delay.',
         'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['state'], 'format': 'Technology selection',
         'q': 'Heap state backend or RocksDB?',
         'hint': 'Size.', 'solution': 'Heap for state that fits comfortably in memory and needs the fastest access; '
                                      'RocksDB for large state, incremental checkpoints and predictable memory.',
         'why': 'Trade-off of speed and capacity.', 'alternatives': 'Disaggregated state in Flink 2.x.',
         'mistakes': 'Heap with growing state.', 'interview': 'RocksDB for large state.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['uids'], 'format': 'Configuration',
         'q': 'Why set uid() on stateful operators?',
         'hint': 'Upgrades.', 'solution': 'State in a savepoint is mapped to operators by ID; stable UIDs let you '
                                          'change the job graph and still restore state.',
         'why': 'Generated IDs change with the graph.', 'alternatives': 'None.',
         'mistakes': 'Relying on generated IDs.', 'interview': 'Stable UIDs for state mapping.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['sql'], 'format': 'SQL',
         'q': 'Write Flink SQL for 10-minute tumbling totals per caller.',
         'hint': 'Window TVF.', 'solution': 'SELECT window_start, caller, SUM(seconds) FROM TABLE(TUMBLE(TABLE calls, '
                                            'DESCRIPTOR(ts), INTERVAL \'10\' MINUTES)) GROUP BY window_start, '
                                            'window_end, caller',
         'output': 'One row per caller per 10-minute window, emitted when the watermark passes window_end.',
         'why': 'Windowing table-valued functions.', 'alternatives': 'Legacy GROUP BY TUMBLE syntax.',
         'mistakes': 'Omitting window_end from GROUP BY.', 'interview': 'TUMBLE TVF.', 'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'A team runs Spark everywhere and needs 2-second fraud alerts with large per-card state. Flink or '
              'Spark?',
         'hint': 'Latency and state.', 'solution': 'Flink suits per-event latency, timers and large keyed state; '
                                                   'Spark can work with short triggers and stateful operators but '
                                                   'micro-batch latency and state handling are weaker for this. '
                                                   'Weigh the cost of a second engine.',
         'why': 'Workload fit versus platform simplicity.', 'alternatives': 'Spark real-time mode where available.',
         'mistakes': 'Choosing by fashion.', 'interview': 'Fit the engine to latency and state.',
         'related': ['real-time-cdc/batch-microbatch-continuous']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['pyflink'], 'format': 'Architecture design',
         'q': 'How do you structure a PyFlink job for throughput?',
         'hint': 'Boundaries.', 'solution': 'Do parsing, filtering, joins and windows in SQL or built-ins; use Python '
                                            'UDFs only where needed, vectorised (Pandas UDFs) where possible; set '
                                            'parallelism for Python operators; package and pin dependencies.',
         'why': 'Each Python crossing costs.', 'alternatives': 'Java for hot paths.',
         'mistakes': 'Python for every step.', 'interview': 'SQL first, Python where needed.',
         'related': ['#scenarios']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['design'], 'format': 'Open-ended',
         'q': 'List the decisions you make before the first deployment of a long-lived stateful Flink job.',
         'hint': 'Things hard to change later.', 'solution': 'Max parallelism, operator UIDs, state backend, state '
                                                            'TTL, watermark strategy and delay, checkpoint interval '
                                                            'and storage, delivery guarantee of sinks, and the '
                                                            'savepoint-based upgrade procedure.',
         'why': 'Some are fixed in state.', 'alternatives': 'None.', 'mistakes': 'Defaults everywhere.',
         'interview': 'Decide what state locks in.', 'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Default max parallelism', 'why': 'Caps future scale.', 'detect': 'Restore errors when scaling.',
         'instead': 'Set it explicitly.', 'caveat': 'Very high values have small overhead.'},
        {'title': 'Processing-time timers for event logic', 'why': 'Replays and delays give wrong results.',
         'detect': 'Different alerts on replay.', 'instead': 'Event-time timers.', 'caveat': 'Fine for timeouts on '
                                                                                             'live systems.'},
        {'title': 'Missing operator UIDs', 'why': 'State cannot be mapped after changes.',
         'detect': 'Restore failures.', 'instead': 'uid() on stateful operators.', 'caveat': 'None.'},
        {'title': 'Python for every step', 'why': 'JVM-Python crossings.', 'detect': 'Backpressure at Python '
                                                                                    'operators.',
         'instead': 'SQL and built-ins.', 'caveat': 'Python for logic that needs it.'},
    ],
    'decision': {
        'intro': 'Flink design choices.',
        'rows': [
            ('Per-event latency, timers', 'Flink DataStream or SQL', 'Event-driven.'),
            ('Large keyed state', 'RocksDB backend, explicit max parallelism', 'Capacity and scaling.'),
            ('Mostly SQL logic', 'Flink SQL / PyFlink Table API', 'Runs in the JVM.'),
            ('Detect absence', 'Event-time timers', 'Fire on watermarks.'),
            ('Spark team, minute latency', 'Spark Structured Streaming', 'One engine.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Keyed state is divided into:', 'options': ['Key groups', 'Partitions', 'Files', 'Threads'],
             'answer': 0, 'explain': 'max parallelism key groups.', 'topic': 'State'},
            {'q': 'Default max parallelism for parallelism 4 is:', 'options': ['4', '6', '128', '32768'],
             'answer': 2, 'explain': 'At least 128.', 'topic': 'Key groups'},
            {'q': 'An event-time timer fires when:', 'options': ['The watermark reaches it', 'The wall clock reaches '
                                                                 'it', 'A checkpoint completes', 'The key changes'],
             'answer': 0, 'explain': 'Event time.', 'topic': 'Timers'},
            {'q': 'A larger watermark delay:', 'options': ['Tolerates more disorder, fires later', 'Fires sooner',
                                                           'Drops more data', 'Has no effect'],
             'answer': 0, 'explain': 'Latency versus completeness.', 'topic': 'Watermarks'},
            {'q': 'Operator chaining avoids:', 'options': ['Serialisation between operators', 'State',
                                                           'Checkpoints', 'Watermarks'],
             'answer': 0, 'explain': 'Fused in one task.', 'topic': 'Runtime'},
            {'q': 'PyFlink SQL jobs run mainly in:', 'options': ['The JVM', 'Python', 'The database', 'The browser'],
             'answer': 0, 'explain': 'Python builds the plan.', 'topic': 'PyFlink'},
        ],
        'assignment': '<p>Add state TTL and a processing-time timer variant to the model with tests, and write the '
                      'pre-deployment decision record (max parallelism, UIDs, backend, watermark delay, checkpointing, '
                      'sinks) for a stateful job you know.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, tests 2, decision record 5. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['JobManager coordinates; TaskManagers run slots.', 'keyBy: same key, same subtask.',
                  'State divided into key groups; ranges per subtask.', 'Max parallelism fixed once state exists.',
                  'Watermark = max ts - delay - 1 ms.', 'Event-time timers fire on watermarks.',
                  'PyFlink: SQL in the JVM; Python functions cross a boundary.'],
        'terms': [('Key group', 'Unit of keyed state; max parallelism of them.'),
                  ('Task slot', 'A share of a TaskManager\'s resources.'),
                  ('Operator chaining', 'Fusing operators into one task.'),
                  ('Watermark', 'Event-time progress marker.'),
                  ('KeyedProcessFunction', 'Low-level function with state and timers.')],
        'configs': [('parallelism.default', '1', 'Default operator parallelism'),
                    ('pipeline.max-parallelism', 'derived', 'Key groups; set explicitly'),
                    ('state.backend.type', 'hashmap (default)', 'hashmap or rocksdb'),
                    ('execution.checkpointing.interval', 'off', 'Enable checkpoints'),
                    ('python.execution-mode', 'process (default)', 'process or thread for Python UDFs')],
        'practices': ['Explicit max parallelism.', 'Stable UIDs.', 'Event-time timers.', 'SQL first in PyFlink.'],
        'talking': ['Key groups make rescaling cheap, not small.', 'Timers detect absence.',
                    'Delay trades latency for disorder tolerance.'],
    },
    'references': [
        {'title': 'Apache Flink documentation: Flink architecture',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/flink-architecture/',
         'version': 'stable', 'note': 'JobManager, TaskManagers, slots and chaining.'},
        {'title': 'Apache Flink documentation: Stateful stream processing',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/stateful-stream-processing/',
         'version': 'stable', 'note': 'Keyed state and key groups.'},
        {'title': 'Apache Flink documentation: Process function (timers)',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/'
                'process_function/', 'version': 'stable', 'note': 'KeyedProcessFunction and timers.'},
        {'title': 'Apache Flink documentation: Generating watermarks',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/'
                'generating_watermarks/', 'version': 'stable', 'note': 'Bounded out-of-orderness strategy.'},
        {'title': 'Apache Flink documentation: PyFlink',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/python/overview/', 'version': 'stable',
         'note': 'Table API, DataStream API and Python execution modes.'},
        {'title': 'Apache Flink source: KeyGroupRangeAssignment',
         'url': 'https://github.com/apache/flink/blob/master/flink-runtime/src/main/java/org/apache/flink/runtime/'
                'state/KeyGroupRangeAssignment.java', 'version': 'master', 'note': 'Key group assignment ported in '
                                                                                   'the lab.'},
    ],
}
