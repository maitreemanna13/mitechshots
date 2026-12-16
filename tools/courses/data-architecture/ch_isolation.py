"""Chapter: Separating batch and streaming; workload isolation and multi-tenancy (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/isolation. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'workload-separation-isolation',
    'title': 'Separating Batch and Streaming: Workload Isolation',
    'description': 'Keeping a streaming objective safe from batch backfills: priority, preemption, caps and separate pools, '
                   'compared in a tested scheduler.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Core counts, task sizes and the latency objective are labelled assumptions.',
    'lab_minutes': 40,
    'prerequisites': ['SLAs, SLOs and SLIs (this module).', 'Centralised, decentralised and multi-tenant platforms (Module 4).'],
    'objectives': [
        'Explain why a batch backfill can break a streaming latency objective on shared compute.',
        'Compare first come first served, priority, preemption, caps and separate pools by latency, throughput and waste.',
        'Show why task length decides whether priority without preemption is enough.',
        'Isolate the other shared layers: storage, event log, catalog and serving.',
        'Choose an isolation design and justify its cost.',
    ],
    'why': '<p>Calder Mutual\'s claims stream and its nightly batch shared one 16-core cluster. When an engineer started a two-year backfill, half the stream\'s micro-batches took minutes instead of seconds, and fraud alerts went out late. The quick fix, a second cluster for streaming, left cores idle most of the day.</p>'
           '<p>The lab schedules both workloads on 16 cores, one second at a time. Shared first come first served misses the 15-second objective 31 times. Putting streaming first works while batch tasks are short, but misses 17 times when the same work comes as 60- to 140-second tasks. Preemption keeps streaming at 5 seconds but throws away 6,320 core-seconds and delays the backfill from 445 to 925 seconds. A cap of 12 cores on batch meets the objective and finishes the backfill as fast as priority.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Data Engineer'],
    'outcomes': ['A way to compare isolation policies with numbers.', 'A checklist of shared layers.', 'A cap or pool sizing method.'],
    'concepts': {
        'simple': ul(
            '<strong>Workload</strong>: a kind of work with its own needs, such as a stream that must be fast or a backfill that must be cheap.',
            '<strong>Noisy neighbour</strong>: one workload slowing another by using a shared resource.',
            '<strong>Isolation</strong>: keeping one workload\'s use of resources from hurting another.',
            '<strong>Priority</strong>: important work goes first when resources free up.',
            '<strong>Preemption</strong>: stopping running work to make room for more important work.'),
        'intermediate': '''
<p><strong>Why sharing hurts streaming.</strong> A stream needs a few cores often; a backfill wants every core for a long time. Under first come first served the backfill\'s 400 queued tasks sit ahead of every later micro-batch: in the lab the worst micro-batch waits 246 seconds, against an objective of 15.</p>
<p><strong>Priority without preemption.</strong> Streaming tasks jump the queue, but they still wait for a running batch task to finish. With 6- to 14-second batch tasks that wait is short and no micro-batch misses. With the same work in 60- to 140-second tasks, the wait is long and 17 micro-batches miss. Task length, not just priority, decides latency.</p>
<p><strong>Five policies.</strong> First come first served, priority, preemption, a cap on batch cores, and separate pools. In the lab with long tasks: priority misses 17; preemption misses none but wastes 6,320 core-seconds; a cap of 10 misses none and leaves 730 core-seconds idle while batch waits; separate 8 and 8 pools miss none and leave 1,760 idle.</p>''',
        'advanced': '''
<p><strong>Sizing a cap.</strong> Reserve what the stream needs at its peak, not on average. Eight 5-second tasks every 10 seconds need at least 4 cores to finish in 10 seconds. A cap of 12 leaves 4: no misses and the backfill finishes at 445 seconds, the same as priority. A cap of 14 leaves 2, and 8 micro-batches miss. Caps of 10 or 8 are safer and slower for batch.</p>
<p><strong>Preemption\'s cost.</strong> Killing a task discards its work unless the engine can checkpoint it. Preemption suits short or restartable tasks; with long tasks it can double batch run time. YARN and Kubernetes both support preemption by queue or priority class; use it with limits.</p>
<p><strong>Splitting long tasks.</strong> Smaller tasks make every policy fairer. Repartitioning a backfill into more, shorter tasks (and fixing skew) can make priority alone sufficient, as the short-task run shows.</p>
<p><strong>Engine mechanisms.</strong> Spark has fair scheduler pools inside one application; YARN has capacity scheduler queues with guaranteed and maximum capacity; Kubernetes has resource quotas and priority classes; Trino has resource groups; cloud warehouses offer separate compute clusters or workload management queues. They are all versions of the five policies.</p>''',
        'architect': '''
<p><strong>Isolate every shared layer.</strong> Compute is the obvious one. Also: object storage request rates (a backfill can hit per-prefix request limits), the event log (a replaying consumer saturating broker network; use quotas), the catalog or metastore (thousands of partition lookups), and serving stores (analytical scans on the operational replica).</p>
<p><strong>Separate when objectives differ.</strong> Give a workload its own compute when its objective is strict, its failure is expensive, or its owner pays separately. Share with caps when objectives are loose and utilisation matters. Separate clusters per job (job clusters, serverless pools) give isolation without idle standing capacity, at the cost of start-up time.</p>
<p><strong>Read and write separation.</strong> Serve dashboards and APIs from replicas, materialised outputs or a separate warehouse so heavy pipeline writes and scans do not collide with interactive reads.</p>
<p><strong>Make it visible.</strong> Report each workload\'s latency or completion against its objective, and its share of resources. Without that, isolation decisions are made by whoever complains loudest.</p>''',
    },
    'diagrams': [
        {'id': 'policies', 'title': 'Five policies with long batch tasks',
         'caption': 'From the lab. Micro-batches over the 15-second objective, and the cost each policy pays instead.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="is-t is-d" class="dg">
<title id="is-t">Isolation policies compared</title>
<desc id="is-d">With long batch tasks: first come first served misses 31 micro-batches; priority misses 17; preemption misses none but wastes 6,320 core-seconds; a cap of 10 misses none and leaves 730 core-seconds idle; separate pools miss none and leave 1,760 core-seconds idle.</desc>
<g class="dg-mut"><text x="10" y="34">first come first served</text><text x="10" y="74">priority</text><text x="10" y="114">preemption</text><text x="10" y="154">cap batch at 10</text><text x="10" y="194">separate pools</text></g>
<rect class="dg-warn" x="190" y="20" width="310" height="20" rx="2"/><rect class="dg-warn" x="190" y="60" width="170" height="20" rx="2"/>
<rect class="dg-acc" x="190" y="100" width="4" height="20" rx="2"/><rect class="dg-acc" x="190" y="140" width="4" height="20" rx="2"/><rect class="dg-acc" x="190" y="180" width="4" height="20" rx="2"/>
<g class="dg-txt"><text x="510" y="35">31 over</text><text x="370" y="75">17 over</text><text x="204" y="115">0 over · 6,320 core-s wasted</text><text x="204" y="155">0 over · 730 core-s idle</text><text x="204" y="195">0 over · 1,760 core-s idle</text></g></svg>'''},
        {'id': 'layers', 'title': 'Shared layers that need isolation',
         'caption': 'Compute is only one of them. Each has its own mechanism.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="sl-t sl-d" class="dg">
<title id="sl-t">Layers to isolate</title>
<desc id="sl-d">Streaming and batch workloads share five layers: compute, isolated by pools, caps and priorities; object storage, by request rates and prefixes; event log, by quotas; catalog, by caching and limits; serving, by replicas or separate warehouses.</desc>
<rect class="dg-acc" x="20" y="20" width="130" height="40" rx="6"/><rect class="dg-acc" x="20" y="130" width="130" height="40" rx="6"/>
<rect class="dg-box" x="220" y="10" width="160" height="30" rx="4"/><rect class="dg-box" x="220" y="46" width="160" height="30" rx="4"/><rect class="dg-box" x="220" y="82" width="160" height="30" rx="4"/><rect class="dg-box" x="220" y="118" width="160" height="30" rx="4"/><rect class="dg-box" x="220" y="154" width="160" height="30" rx="4"/>
<g class="dg-line"><line x1="150" y1="40" x2="220" y2="97"/><line x1="150" y1="150" x2="220" y2="97"/></g>
<g class="dg-txt"><text x="40" y="45">streaming</text><text x="40" y="155">batch backfill</text><text x="230" y="30">compute</text><text x="230" y="66">object storage</text><text x="230" y="102">event log</text><text x="230" y="138">catalog</text><text x="230" y="174">serving</text></g>
<g class="dg-mut"><text x="395" y="30">pools, caps, priority</text><text x="395" y="66">request rates, prefixes</text><text x="395" y="102">client quotas</text><text x="395" y="138">caching, limits</text><text x="395" y="174">replicas, separate warehouse</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Schedule a streaming job and a batch backfill on 16 shared cores under five policies, and find a cap that protects the stream without slowing the backfill more than necessary.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The simulation is deliberately simple: one second per tick, one core per task, no start-up cost.</p>',
        'steps': [
            '<strong>Read</strong> <code>cluster.py</code>. How does a policy decide which queued task gets a free core?',
            '<strong>Run</strong> <code>python isolation_lab.py</code>. Why does priority fail only in table 2?',
            '<strong>Change</strong> the streaming micro-batch to 12 tasks. What cap now keeps the objective?',
            '<strong>Add</strong> a policy: priority with preemption only for batch tasks that have run less than 20 seconds. Compare wasted work.',
            '<strong>Split</strong> the long backfill into twice as many half-length tasks and rerun priority.',
            '<strong>Write</strong> an isolation decision for a platform you know: workloads, objectives, policy, sizing, and the cost accepted.',
        ],
        'code': [
            tested('cluster.py: the scheduler and five policies', 'isolation/cluster.py'),
            tested('isolation_lab.py', 'isolation/isolation_lab.py', 'isolation/isolation_lab'),
            tested('test_isolation.py', 'isolation/test_isolation.py'),
        ],
        'verify': ul('First come first served: 31 micro-batches over the objective in both tables.', 'Priority: none over with short tasks, 17 over with long tasks.', 'Preemption with long tasks wastes 6,320 core-seconds; backfill ends at 925 s.', 'A cap of 12: none over, backfill at 445 s.'),
        'extend': ul('Add a start-up delay for a separate streaming cluster that scales from zero.', 'Model a second resource, such as storage requests per second, shared by both workloads.'),
    },
    'scenarios': [
        {'id': 'sc-backfill', 'title': 'The backfill that delayed fraud alerts', 'industry': 'Insurance', 'kind': 'Compute contention', 'context': 'Streaming and batch shared one cluster with default scheduling.', 'architecture': 'One Spark cluster; a streaming job and ad hoc batch jobs.', 'volume': 'Illustrative.',
         'problem': 'A two-year backfill pushed micro-batch latency from seconds to minutes.', 'symptoms': ul('Streaming batch duration rising only while the backfill ran.', 'All cores busy with backfill tasks.'), 'impact': 'Late fraud alerts for three hours.',
         'investigation': ol('Lined up micro-batch durations with batch job start times.', 'Measured backfill task lengths.'), 'root_cause': 'No isolation; long backfill tasks held every core.', 'mitigation': 'Stopped the backfill and resubmitted it with fewer executors.',
         'solution': 'Backfills run in a capped queue sized to leave the stream its peak need; long tasks are split.',
         'steps': ol('Measure the stream\'s peak need.', 'Cap batch.', 'Split long tasks.'), 'code': snippet('Spark fair scheduler pools (illustrative)', '''<allocations>
  <pool name="streaming"><schedulingMode>FAIR</schedulingMode><weight>4</weight><minShare>4</minShare></pool>
  <pool name="backfill"><schedulingMode>FIFO</schedulingMode><weight>1</weight><minShare>0</minShare></pool>
</allocations>''', 'text'),
         'alternatives': ul('Separate job cluster for backfills.'), 'tradeoffs': 'Backfills take longer.', 'validation': 'Run a backfill during peak; check stream latency.', 'monitoring': 'Micro-batch duration against objective.',
         'interview': '"Isolation is sized from the protected workload\'s peak, not its average."'},
        {'id': 'sc-bi', 'title': 'Dashboards slow during loads', 'industry': 'Retail', 'kind': 'Read and write contention', 'context': 'Business users queried the same warehouse compute that ran hourly loads.', 'architecture': 'Cloud warehouse with one compute cluster.', 'volume': 'Illustrative.',
         'problem': 'Dashboards timed out at the top of each hour.', 'symptoms': ul('Query queueing during load windows.'), 'impact': 'Complaints and manual refreshes.',
         'investigation': ol('Compared queue time with load schedules.'), 'root_cause': 'Loads and interactive queries shared compute and concurrency slots.', 'mitigation': 'Moved loads off the hour.',
         'solution': 'Separate compute for loading and for interactive reads over the same storage.',
         'steps': ol('Split compute by workload.', 'Set concurrency limits.', 'Bill each separately.'), 'code': snippet('Workload routing (illustrative)', '''loads      -> compute "etl"     (scheduled, scales to zero)
dashboards -> compute "bi"      (always on in business hours)
data science -> compute "adhoc" (capped, auto-suspend)''', 'text'),
         'alternatives': ul('Workload management queues on one cluster.'), 'tradeoffs': 'More compute to manage.', 'validation': 'Dashboard latency during loads.', 'monitoring': 'Queue time per workload.',
         'interview': '"Separate compute over shared storage is the cheapest strong isolation a warehouse offers."'},
        {'id': 'sc-replay', 'title': 'A replay that throttled producers', 'industry': 'Telematics', 'kind': 'Event-log contention', 'context': 'A team replayed seven days of a topic to rebuild a table.', 'architecture': 'Shared event log cluster.', 'volume': 'Illustrative.',
         'problem': 'Producers slowed and real-time consumers lagged.', 'symptoms': ul('Broker network saturated by one consumer group.'), 'impact': 'Late telemetry for all consumers.',
         'investigation': ol('Measured bytes out per client.'), 'root_cause': 'No consumer quotas; the replay read as fast as it could.', 'mitigation': 'Paused the replay.',
         'solution': 'Consumer byte-rate quotas for batch clients; bulk replays read from the lakehouse copy instead.',
         'steps': ol('Set quotas.', 'Route bulk reads to the lake.', 'Alert on per-client bytes.'), 'code': snippet('Kafka client quota (illustrative)', '''kafka-configs --bootstrap-server broker:9092 --alter \\
  --add-config 'consumer_byte_rate=20971520' \\
  --entity-type clients --entity-name replay-job''', 'bash'),
         'alternatives': ul('A separate cluster for replays.'), 'tradeoffs': 'Replays take longer.', 'validation': 'Replay during peak without lag.', 'monitoring': 'Bytes out per client.',
         'interview': '"Every shared layer needs its own isolation, not just compute."'},
    ],
    'questions': [
        Q(1, 'E', 'noisy', 'Conceptual', 'What is a noisy neighbour?', 'Sharing.', 'A workload whose use of a shared resource slows other workloads.', 'Isolation exists to prevent it.', 'Dedicated resources.', 'Blaming the victim workload.', 'Shared resource, harmed neighbour.'),
        Q(2, 'E', 'fifo', 'Multiple choice', 'Why does first come first served hurt streaming when a backfill starts?', 'Queue order.', 'The backfill\'s many tasks queue ahead of every later micro-batch.', 'Order decides wait.', 'Priority or pools.', 'Adding cores without changing order.', 'Queued behind the backfill.', '#lab',
          options=['Backfill tasks queue ahead of later micro-batches', 'Streaming tasks are larger', 'The scheduler is broken', 'Batch uses less memory'], answer=0),
        Q(3, 'E', 'preempt', 'Conceptual', 'What does preemption cost?', 'Lost work.', 'The work done by killed tasks is discarded unless checkpointed, so batch takes longer and uses more compute: 6,320 wasted core-seconds in the lab.', 'Protection is not free.', 'Caps.', 'Preempting long tasks.', 'Killed work is lost.'),
        Q(4, 'E', 'pools', 'Conceptual', 'What is the main cost of separate pools?', 'Idle time.', 'Cores reserved for one workload sit idle when it is quiet, even if another workload is waiting: 1,760 core-seconds in the lab.', 'Isolation against utilisation.', 'Caps or elastic pools.', 'Sizing pools for the average.', 'Idle reserved capacity.'),
        Q(5, 'I', 'tasklen', 'Scenario', 'Priority scheduling works with short batch tasks but fails with long ones. Why?', 'Waiting for a core.', 'Without preemption, streaming tasks still wait for a running batch task to end; long tasks make that wait longer than the objective.', 'Task length bounds latency.', 'Split tasks or preempt.', 'Trusting priority alone.', 'Wait equals remaining task time.', '#lab'),
        Q(6, 'I', 'cap', 'Coding', 'Write min_stream_cores(tasks, task_s, target_s) giving the fewest cores that finish a micro-batch of equal tasks within target_s.', 'Waves.', 'import math\n\ndef min_stream_cores(tasks, task_s, target_s):\n    waves = target_s // task_s\n    return math.ceil(tasks / waves)', 'Cap = cores − stream need.', 'Simulate instead.', 'Sizing from the average rate.', 'Tasks per wave.', '#lab',
          output='(8, 5, 10) gives 4, so on 16 cores batch can be capped at 12.'),
        Q(7, 'I', 'sql', 'SQL', 'Table microbatch(id, started_at, duration_s) and backfill_runs(start_at, end_at). Compare average micro-batch duration during and outside backfills.', 'Join on overlap.', "SELECT CASE WHEN b.start_at IS NULL THEN 'outside' ELSE 'during' END AS period,\n       AVG(m.duration_s) AS avg_s\nFROM microbatch m\nLEFT JOIN backfill_runs b\n  ON m.started_at BETWEEN b.start_at AND b.end_at\nGROUP BY 1;", 'Find the noisy neighbour with data.', 'Percentiles instead of averages.', 'Guessing the cause.', 'Overlap join.', '#scenarios',
          output='Two rows: during and outside, with average durations.'),
        Q(8, 'I', 'layers', 'Conceptual', 'Name shared layers besides compute that need isolation.', 'Below and around.', 'Object storage request rates, the event log (network and quotas), the catalog or metastore, and serving stores.', 'Contention moves to the next shared thing.', 'Separate everything.', 'Isolating compute only.', 'Storage, log, catalog, serving.', '#concepts'),
        Q(9, 'A', 'sizing', 'Architecture design', 'How do you size a cap on batch cores?', 'Protect the peak.', 'Reserve the protected workload\'s peak need (cores to finish its largest unit in time) plus margin; cap batch at the rest. Validate by running a backfill at peak.', 'Peak, not average.', 'Priority with preemption.', 'Leaving too little.', 'Cores minus peak need.', '#lab'),
        Q(10, 'A', 'separate', 'Scenario', 'When should a workload get its own compute rather than a capped share?', 'Strictness and cost.', 'When its objective is strict, failures are costly, ownership and billing are separate, or its behaviour is unpredictable; per-job clusters avoid idle cost at the price of start-up time.', 'Match isolation to risk.', 'Caps.', 'Separate everything by default.', 'Strict objective, own compute.', '#concepts'),
        Q(11, 'A', 'split', 'Scenario', 'How can splitting batch tasks help streaming?', 'Shorter waits.', 'Shorter tasks free cores more often, so priority scheduling reaches the stream sooner; it also reduces wasted work if preemption is used.', 'Granularity matters.', 'Preemption.', 'Very many tiny tasks with high overhead.', 'Smaller tasks, shorter waits.', '#lab'),
        Q(12, 'A', 'readwrite', 'Architecture design', 'How do you stop pipeline loads slowing dashboards?', 'Separate reads.', 'Serve dashboards from separate compute, replicas or materialised outputs over shared storage, and schedule loads with their own capped resources.', 'Interactive needs predictable latency.', 'Workload management queues.', 'One cluster for all.', 'Split read and write compute.', '#scenarios'),
        Q(13, 'X', 'fair', 'Open-ended', 'Is fair sharing the same as meeting objectives?', 'No.', 'Fair sharing divides resources evenly; meeting an objective needs the protected workload\'s peak reserved. Weights, minimum shares and caps turn fairness into guarantees.', 'Objectives need guarantees.', 'Strict priority.', 'Equating fairness with safety.', 'Reserve, then share.', '#concepts'),
        Q(14, 'X', 'cost', 'Open-ended', 'How do you justify the cost of isolation to a budget owner?', 'Compare.', 'Show the cost of misses (late alerts, failed dashboards) against idle or wasted capacity from the lab or production measurements, and the cheapest policy that meets the objective.', 'Decisions with numbers.', 'Charge back per workload.', 'Isolation by habit.', 'Misses against idle cost.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Design workload isolation for the 10 TB-a-day platform.', 'Per layer.', 'List workloads and objectives; streaming on reserved or capped-share compute sized from peak; backfills in capped queues with split tasks; BI on separate compute; event-log quotas for bulk readers; storage prefixes spread; per-workload monitoring against objectives.', 'Isolation by objective.', 'One big shared cluster.', 'Ignoring non-compute layers.', 'Objective, policy, size, monitor.', '#concepts'),
    ],
    'mistakes': [
        M('Default shared scheduling', 'It is the default.', 'Latency spikes during backfills.', 'Priority, caps or pools.', 'Loose objectives.'),
        M('Priority without looking at task length', 'Priority sounds enough.', 'Misses with long tasks.', 'Split tasks or preempt.', 'Short tasks.'),
        M('Preempting long tasks freely', 'Protects the stream.', 'Batch runs much longer.', 'Caps; preempt only young tasks.', 'Restartable short tasks.'),
        M('Isolating compute only', 'It is visible.', 'Contention in storage, log or catalog.', 'Isolate every shared layer.', 'None.')],
    'decision': {'intro': 'Which policy when? (lab results with long tasks)', 'rows': [
        ('Loose objectives, short tasks', 'Priority', 'No waste, no idle cores.'),
        ('Strict objective, long tasks, utilisation matters', 'Cap sized from peak', 'No misses, small idle cost.'),
        ('Strict objective, restartable short tasks', 'Preemption', 'Lowest latency; wasted work.'),
        ('Strict objective, separate owners or billing', 'Separate pools or clusters', 'Strongest isolation; idle cost.'),
        ('Nothing strict', 'Shared, first come first served', 'Simplest.')]},
    'assessment': {
        'quiz': [
            Z('FIFO', 'Micro-batches over the objective under first come first served?', ['31', '17', '0', '8'], 'Queued behind the backfill.'),
            Z('Prio', 'Priority with long tasks: micro-batches over?', ['17', '0', '31', '8'], 'Waiting for long tasks.'),
            Z('Waste', 'Core-seconds wasted by preemption with long tasks?', ['6,320', '2,364', '730', '0'], 'Killed work.'),
            Z('Cap', 'Smallest safe cap in the lab with long tasks?', ['Cap of 12', 'Cap of 14', 'Cap of 16', 'Cap of 4'], '4 cores left for streaming.'),
            Z('Pool', 'Idle core-seconds with separate pools, long tasks?', ['1,760', '730', '0', '6,320'], 'Reserved but unused.'),
            Z('Need', 'Cores to finish eight 5-second tasks within 10 seconds?', ['4', '8', '2', '16'], 'Two waves of four.')],
        'assignment': '<p>For a platform you know, list the workloads that share each layer, state each workload\'s objective, choose an isolation policy per layer, size any cap or pool from peak needs, and estimate the idle or wasted capacity you accept. Adapt the lab to one of your workloads to support the choice.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: workloads and layers 3, policy and sizing 4, cost reasoning 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Sharing without rules breaks strict objectives.', 'Priority needs short tasks or preemption.', 'Preemption wastes work.', 'Pools waste idle capacity.', 'Size caps from the protected peak.', 'Isolate every shared layer.'],
        'terms': [('Noisy neighbour', 'A workload harming others through a shared resource.'), ('Preemption', 'Stopping running work for more important work.'), ('Minimum share', 'Resources a pool is guaranteed.'), ('Quota', 'A limit on a client\'s rate or usage.'), ('Workload management', 'Rules that queue and route queries by class.')],
        'configs': [('spark.scheduler.mode=FAIR', 'Spark', 'Pools inside an application'), ('capacity / maximum-capacity', 'YARN capacity scheduler', 'Queue guarantees and caps'), ('PriorityClass, ResourceQuota', 'Kubernetes', 'Priority, preemption and limits'), ('consumer_byte_rate', 'Kafka quotas', 'Throttle bulk readers')],
        'practices': ['Run a backfill at peak as a test.', 'Split long tasks.', 'Report each workload against its objective.'],
        'talking': ['Isolation is sized from the protected peak.', 'Task length decides whether priority is enough.', 'Every shared layer needs its own isolation.']},
    'references': [
        {'title': 'Apache Spark: job scheduling (fair scheduler pools)', 'url': 'https://spark.apache.org/docs/latest/job-scheduling.html', 'version': 'latest', 'note': 'Pools, weights and minimum shares.'},
        {'title': 'Apache Hadoop YARN: capacity scheduler', 'url': 'https://hadoop.apache.org/docs/current/hadoop-yarn/hadoop-yarn-site/CapacityScheduler.html', 'version': 'current', 'note': 'Queues, capacities and preemption.'},
        {'title': 'Kubernetes: pod priority and preemption', 'url': 'https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/', 'version': 'current', 'note': 'Priority classes.'},
        {'title': 'Kubernetes: resource quotas', 'url': 'https://kubernetes.io/docs/concepts/policy/resource-quotas/', 'version': 'current', 'note': 'Per-namespace limits.'},
        {'title': 'Apache Kafka: quotas', 'url': 'https://kafka.apache.org/documentation/#design_quotas', 'version': 'current', 'note': 'Client byte-rate quotas.'},
        {'title': 'Trino: resource groups', 'url': 'https://trino.io/docs/current/admin/resource-groups.html', 'version': 'current', 'note': 'Query admission and limits.'}],
}
