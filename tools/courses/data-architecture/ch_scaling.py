"""Chapter: Scalability, elasticity and high availability (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/scaling. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'scalability-elasticity-ha',
    'title': 'Scalability, Elasticity and High Availability',
    'description': 'Why adding nodes stops helping, how autoscaling policies trade delay against cost, and how much '
                   'headroom survives losing a zone.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Scaling coefficients and worker rates are labelled assumptions.',
    'lab_minutes': 40,
    'prerequisites': ['Capacity planning (this module).'],
    'objectives': [
        'Explain linear, Amdahl and Universal Scalability Law curves and what limits each.',
        'Distinguish scalability (handling more with more resources) from elasticity (adjusting resources to load).',
        'Compare fixed, reactive and scheduled autoscaling by delay and cost.',
        'Size headroom across zones to survive a zone loss.',
        'Recognise designs that cannot scale out: hot partitions, central coordinators, shared locks.',
    ],
    'why': '<p>Calder Mutual\'s claims stream ran on 12 fixed workers. When a television advert at 19:00 tripled traffic, events queued for nearly an hour. The obvious fix, 30 workers all day, would have cost two and a half times as much. Adding even more workers to one job had also stopped helping beyond a point.</p>'
           '<p>The lab models all three. With assumed coefficients, the Universal Scalability Law peaks at 44 nodes and falls after that. Over a simulated day, 12 fixed workers fall up to 3,319 seconds behind; 30 fixed workers never lag but use 43,140 worker-minutes; a reactive autoscaler uses 13,359 but lags up to 120 seconds during the advert because new workers take three minutes to start; adding a scheduled floor for the known advert slot removes the lag for 13,923. Surviving a zone loss at peak needs 45 workers across three zones, or 58 across two.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A model of scaling limits.', 'An autoscaling policy choice.', 'A headroom rule for zones.'],
    'concepts': {
        'simple': ul(
            '<strong>Scale up</strong>: a bigger machine. <strong>Scale out</strong>: more machines.',
            '<strong>Scalability</strong>: more resources give proportionally more throughput.',
            '<strong>Elasticity</strong>: resources follow load up and down automatically.',
            '<strong>High availability</strong>: the service continues when parts fail.',
            '<strong>Headroom</strong>: spare capacity for spikes and failures.'),
        'intermediate': '''
<p><strong>Why scaling flattens.</strong> Amdahl\'s law: if 5% of the work is serial, throughput can never exceed 20 times one node however many you add. The Universal Scalability Law adds a second term for coordination between nodes (κ), which grows with the square of the node count, so throughput can actually fall. With the lab\'s assumed σ = 0.03 and κ = 0.0005, 32 nodes give 13,190 events/s, 64 give 13,045 and 128 only 9,893. Fit σ and κ to your own measurements at a few sizes; the shape tells you where to stop.</p>
<p><strong>What causes σ and κ in data systems.</strong> Contention (σ): a single coordinator, a metadata store, a hot partition, a shared lock or one sink table. Coherency (κ): all-to-all shuffles, cache invalidation across nodes, consensus over many members. Designs scale further when work is partitioned by key and nodes rarely need to talk.</p>
<p><strong>Elasticity.</strong> Autoscalers watch a signal (CPU, consumer lag, queue depth) and change the worker count. Two delays matter: how long a new worker takes to become useful (start-up) and how often the scaler may act (cooldown). In the lab, start-up of three minutes is why the reactive policy falls up to 120 seconds behind at the advert.</p>''',
        'advanced': '''
<p><strong>Policies compared.</strong> Fixed at average load: cheap, lags at peaks (12 workers: 67 minutes over 30 seconds of delay). Fixed at peak: no lag, highest cost (43,140 worker-minutes). Reactive: close to the cost of the load itself (13,359) but late for sudden spikes. Scheduled plus reactive: pre-scale for known events (the advert slot) and react to the rest, giving no lag for 13,923. Predictive scaling generalises scheduling with forecasts.</p>
<p><strong>Scale on the right signal.</strong> For stream consumers, lag or delay (seconds of queued work) is closer to what users feel than CPU. Scale out on lag rising, scale in slowly, and cap the maximum so a bug cannot create hundreds of workers. Partition counts cap consumer parallelism in many event logs: plan partitions for the maximum worker count you expect.</p>
<p><strong>Headroom for zones.</strong> To survive losing one of z zones at peak, each zone needs peak ÷ (z − 1) of capacity. Two zones means 100% spare (each must carry everything); three zones means 50% extra over the bare need; four zones, 33%. In the lab at the advert peak: 58 workers across two zones, 45 across three, 40 across four. Autoscaling can refill a lost zone, but only if the other zones have capacity and the scaler reacts in time.</p>''',
        'architect': '''
<p><strong>Design for scale-out.</strong> Partition data and work by a key with many values and even load; keep state local to partitions; avoid global locks and single coordinators on the hot path; make operations idempotent so retries during scaling are safe; and separate stateless compute (easy to scale) from stateful stores (scale by partitioning and replication).</p>
<p><strong>Stateful systems scale slowly.</strong> Adding brokers or database shards means moving data, which takes time and bandwidth. Plan their capacity ahead (capacity planning chapter) and use elasticity for stateless compute in front of them.</p>
<p><strong>Availability needs more than redundancy.</strong> Redundant copies help only if they are in separate failure domains, health checks remove failed copies quickly, clients retry with back-off, and enough capacity remains. Test by removing a zone in staging and measuring delay and errors.</p>
<p><strong>Cost and limits.</strong> Autoscaling ranges should respect quotas and budgets; check current provider quotas rather than assuming them. Record scaling events and their cost so policies can be tuned.</p>''',
    },
    'diagrams': [
        {'id': 'curves', 'title': 'Linear, Amdahl and USL throughput',
         'caption': 'From the lab, with assumed coefficients. USL peaks at 44 nodes and then falls.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="sc-t sc-d" class="dg">
<title id="sc-t">Scaling curves</title>
<desc id="sc-d">Throughput against nodes. Linear rises without limit. Amdahl with 5 percent serial work flattens towards 20 thousand events per second. USL with contention and coherency peaks near 13.6 thousand at 44 nodes and falls to 9.9 thousand at 128 nodes.</desc>
<line class="dg-line" x1="50" y1="190" x2="620" y2="190"/><line class="dg-line" x1="50" y1="190" x2="50" y2="15"/>
<g class="dg-mut"><text x="56" y="210">1</text><text x="190" y="210">32</text><text x="330" y="210">64</text><text x="600" y="210">128</text><text x="4" y="24">events/s</text></g>
<g class="dg-line"><polyline fill="none" points="50,190 110,140 190,20"/></g>
<polyline class="dg-warn" fill="none" stroke-width="3" points="50,188 84,166 110,148 160,126 190,110 260,95 330,84 470,77 610,72"/>
<polyline class="dg-acc" fill="none" stroke-width="3" points="50,188 84,166 110,145 160,124 190,103 240,99 330,104 470,125 610,131"/>
<g class="dg-txt"><text x="196" y="28">linear</text><text x="520" y="66">Amdahl: ceiling 20,000</text><text x="470" y="145">USL: falls after 44 nodes</text></g></svg>'''},
        {'id': 'policies', 'title': 'Autoscaling policies over one day',
         'caption': 'From the lab. Worst delay and worker-minutes for each policy.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ap-t ap-d" class="dg">
<title id="ap-t">Delay against cost</title>
<desc id="ap-d">Fixed 12 workers: 17,274 worker-minutes and 3,319 seconds worst delay. Fixed 30: 43,140 and 0. Reactive: 13,359 and 120 seconds. Scheduled plus reactive: 13,923 and 0.</desc>
<g class="dg-mut"><text x="10" y="32">fixed 12</text><text x="10" y="72">fixed 30</text><text x="10" y="112">reactive</text><text x="10" y="152">scheduled + reactive</text></g>
<rect class="dg-warn" x="170" y="20" width="182" height="18" rx="2"/><rect class="dg-box" x="170" y="60" width="455" height="18" rx="2"/><rect class="dg-acc" x="170" y="100" width="141" height="18" rx="2"/><rect class="dg-acc" x="170" y="140" width="147" height="18" rx="2"/>
<g class="dg-txt"><text x="360" y="34">17,274 worker-min, delay 3,319 s</text><text x="410" y="96">43,140, no delay</text><text x="320" y="114">13,359, delay 120 s</text><text x="326" y="154">13,923, no delay</text>
<text x="170" y="190">bar length: worker-minutes (cost)</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare scaling models, simulate autoscaling policies over a day, and size zone headroom.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Coefficients (serial share, σ, κ), worker rate, start-up time and the arrival pattern are assumptions for illustration.</p>',
        'steps': [
            '<strong>Read</strong> <code>laws.py</code>. Which term in the USL makes throughput fall?',
            '<strong>Run</strong> <code>python scaling_lab.py</code>. Where would you stop adding nodes?',
            '<strong>Set κ to 0</strong>. What happens to the USL curve? Which real design changes reduce κ?',
            '<strong>Change start-up</strong> from 3 to 1 and to 8 minutes. How does the reactive policy\'s delay change?',
            '<strong>Write</strong> a policy that scales in only after 15 minutes below target. What does it cost and save?',
            '<strong>Recompute headroom</strong> for a peak of 30,000 events/s across three zones.',
        ],
        'code': [
            tested('laws.py: linear, Amdahl, USL', 'scaling/laws.py'),
            tested('autoscale.py: arrivals and policies', 'scaling/autoscale.py'),
            tested('scaling_lab.py', 'scaling/scaling_lab.py', 'scaling/scaling_lab'),
            tested('test_scaling.py', 'scaling/test_scaling.py'),
            snippet('Lag-based scaling for a stream consumer (KEDA, untested here)', '''apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: claims-consumer
spec:
  scaleTargetRef:
    name: claims-consumer
  minReplicaCount: 2
  maxReplicaCount: 40
  triggers:
    - type: kafka
      metadata:
        bootstrapServers: broker:9092
        consumerGroup: claims-consumer
        topic: claims
        lagThreshold: "50000"''', 'text', 'untested'),
        ],
        'verify': ul('USL peaks at 44 nodes; 128 nodes give 9,893 events/s.', 'Fixed 12: 3,319 s worst delay; reactive: 120 s; scheduled + reactive: none.', 'Three zones need 45 workers at the advert peak.'),
        'extend': ul('Fit σ and κ to throughput measured at four cluster sizes.', 'Add a predictive policy using yesterday\'s pattern.'),
    },
    'scenarios': [
        {'id': 'sc-advert', 'title': 'The advert spike', 'industry': 'Insurance', 'kind': 'Elasticity', 'context': 'Quote and claim events spiked when adverts aired.', 'architecture': 'Stream consumers with reactive autoscaling.', 'volume': 'Illustrative.',
         'problem': 'Lag at each advert slot.', 'symptoms': ul('Delay rising for minutes after each spike.'), 'impact': 'Late quotes.',
         'investigation': ol('Compared start-up time with spike rise time.'), 'root_cause': 'Reactive scaling too slow for sudden, known spikes.', 'mitigation': 'Manual pre-scaling.',
         'solution': 'Scheduled minimum before known slots from the media plan, plus lag-based scaling.',
         'steps': ol('Import the schedule.', 'Set floors.', 'Keep reactive scaling.'), 'code': snippet('Scheduled floor', '''18:50-19:50  min workers = 30
other times  min workers = 2  (reactive above that)''', 'text'),
         'alternatives': ul('Faster-starting workers.'), 'tradeoffs': 'Some idle cost before spikes.', 'validation': 'Delay during adverts.', 'monitoring': 'Delay and worker count.',
         'interview': '"Schedule what you know; react to what you do not."'},
        {'id': 'sc-hotpart', 'title': 'More workers, no faster', 'industry': 'Retail', 'kind': 'Contention', 'context': 'A pipeline wrote all events to one sink table with a lock per batch.', 'architecture': 'Parallel workers, single sink.', 'volume': 'Illustrative.',
         'problem': 'Throughput stopped rising beyond a few workers.', 'symptoms': ul('Workers waiting on the sink lock.'), 'impact': 'Backlogs during sales.',
         'investigation': ol('Measured throughput at 4, 8, 16 and 32 workers.'), 'root_cause': 'A serial step (high σ).', 'mitigation': 'Larger batches.',
         'solution': 'Partitioned sink writes by date and region, so workers commit independently.',
         'steps': ol('Measure at sizes.', 'Find the shared step.', 'Partition it.'), 'code': snippet('Throughput by size', '''workers  events/s
4        3,600
8        4,900
16       5,200   <- flat: a shared step limits scaling''', 'text'),
         'alternatives': ul('Queue in front of the sink.'), 'tradeoffs': 'More files or partitions.', 'validation': 'Throughput rises with workers.', 'monitoring': 'Lock wait time.',
         'interview': '"When adding nodes stops helping, find the shared thing."'},
        {'id': 'sc-twozones', 'title': 'Two zones, half the capacity', 'industry': 'Banking', 'kind': 'Headroom', 'context': 'A service ran in two zones at 70% utilisation each.', 'architecture': 'Active-active across two zones.', 'volume': 'Illustrative.',
         'problem': 'Losing a zone overloaded the survivor.', 'symptoms': ul('Errors and timeouts after a zone failure.'), 'impact': 'Outage despite redundancy.',
         'investigation': ol('Computed load on one zone.'), 'root_cause': 'No headroom for a zone loss.', 'mitigation': 'Emergency scale-up.',
         'solution': 'Three zones, each sized for half of peak, with load shedding for non-critical traffic.',
         'steps': ol('Size per zone = peak ÷ (zones − 1).', 'Add a zone.', 'Shed low-priority work.'), 'code': snippet('Per-zone sizing', '''per_zone = ceil(peak / per_worker / target_util / (zones - 1))''', 'python'),
         'alternatives': ul('Autoscale on zone loss with spare quota.'), 'tradeoffs': 'Spare capacity cost.', 'validation': 'Zone removal test.', 'monitoring': 'Per-zone utilisation.',
         'interview': '"Redundancy without headroom is decoration."'},
    ],
    'questions': [
        Q(1, 'E', 'updown', 'Conceptual', 'What is the difference between scaling up and scaling out?', 'Bigger or more.', 'Scaling up uses a bigger machine; scaling out adds machines. Scaling out goes further but needs partitioned work.', 'Limits of one machine.', 'Both together.', 'Assuming every system scales out.', 'Bigger versus more.'),
        Q(2, 'E', 'amdahl', 'Multiple choice', 'With 5% serial work, what is the most speed-up any number of nodes can give?', '1 ÷ serial.', '20 times.', 'Amdahl\'s law.', 'Reduce the serial part.', 'Expecting linear speed-up.', 'Serial work sets a ceiling.', '#lab',
          options=['20 times', '95 times', 'Unlimited', '5 times'], answer=0),
        Q(3, 'E', 'elastic', 'Conceptual', 'What is elasticity?', 'Follow load.', 'Automatically adding and removing resources as load changes, so capacity tracks demand.', 'Pay for what you use.', 'Fixed peak sizing.', 'Confusing it with scalability.', 'Resources follow load.'),
        Q(4, 'E', 'ha', 'Conceptual', 'What does high availability need besides redundant copies?', 'More than copies.', 'Separate failure domains, health checks that remove failed copies, client retries, and enough spare capacity on survivors.', 'Redundancy alone fails.', 'Disaster recovery for larger events.', 'Copies in one zone.', 'Domains, detection, headroom.'),
        Q(5, 'I', 'sql', 'SQL', 'Table lag(minute, backlog_events, rate_per_s). Count minutes where queued work exceeds 30 seconds.', 'Delay = backlog ÷ rate.', 'SELECT COUNT(*) AS minutes_over_30s\nFROM lag\nWHERE backlog_events * 1.0 / rate_per_s > 30;', 'The lab\'s delay measure.', 'Track consumer lag in seconds.', 'Counting backlog events without the rate.', 'Delay in seconds.', '#lab',
          output='With (1, 0, 1000), (2, 50000, 1000), (3, 20000, 1000): 1.'),
        Q(6, 'I', 'coding', 'Coding', 'Write desired_workers(rate, backlog, per_worker, util) that clears the backlog over 300 seconds at the target utilisation, rounded up.', 'Rate plus drain.', 'import math\n\ndef desired_workers(rate, backlog, per_worker, util):\n    return math.ceil((rate + backlog / 300) / per_worker / util)', 'The lab\'s reactive rule.', 'Lag-based scalers.', 'Ignoring the backlog.', 'Keep up and drain.', '#lab',
          output='(10000, 0, 1000, 0.7) gives 15; (10000, 600000, 1000, 0.7) gives 18.'),
        Q(7, 'I', 'startup', 'Debugging', 'A reactive autoscaler still lags at sudden spikes. Why, and what helps?', 'Delays.', 'New workers take minutes to start and cooldowns space actions; spikes rise faster. Pre-scale for known events, reduce start-up time, keep a higher minimum, or scale on a leading signal.', 'Reaction time matters.', 'Predictive scaling.', 'Lowering the threshold only.', 'Schedule known spikes.', '#lab'),
        Q(8, 'I', 'signal', 'Technology selection', 'CPU or consumer lag as the scaling signal for a stream consumer?', 'User-facing.', 'Lag or delay in seconds: it measures what users feel and rises when consumers fall behind even if CPU is moderate (for example when waiting on a sink).', 'Closer to the SLO.', 'Combine signals.', 'CPU only.', 'Scale on delay.', '#concepts'),
        Q(9, 'A', 'usl', 'Scenario', 'Throughput falls when you add nodes beyond 44. What does that tell you?', 'Coherency.', 'Coordination costs between nodes (κ) dominate: all-to-all exchange, cache invalidation or consensus. Reduce cross-node communication, partition more cleanly, or stop at the peak.', 'Retrograde scaling.', 'Bigger nodes instead.', 'Adding more nodes.', 'Find the coordination.', '#lab'),
        Q(10, 'A', 'zones', 'Architecture design', 'Peak needs 30 workers at target utilisation. How many per zone with three zones to survive a zone loss?', 'Divide by z − 1.', '15 per zone (30 ÷ 2), 45 total.', 'Survivors carry the peak.', 'Autoscale after loss.', 'Dividing by 3.', 'Peak ÷ (zones − 1).', '#lab'),
        Q(11, 'A', 'partitions', 'Scenario', 'Why can partition count limit consumer scaling?', 'One consumer per partition.', 'In many event logs each partition is read by one consumer in a group, so consumers beyond the partition count sit idle. Plan partitions for the maximum parallelism you expect.', 'Parallelism unit.', 'Repartition topics.', 'Adding consumers beyond partitions.', 'Partitions cap parallelism.', '#concepts'),
        Q(12, 'A', 'stateful', 'Scenario', 'Why should stateful stores be planned ahead rather than autoscaled?', 'Data moves.', 'Adding shards or brokers moves data, which takes time and bandwidth and adds load during the move; elastic scaling suits stateless compute in front of them.', 'Different scaling speeds.', 'Managed services that hide it.', 'Expecting instant shard scaling.', 'Plan state, scale compute.', '#concepts'),
        Q(13, 'X', 'fit', 'Open-ended', 'How would you fit USL coefficients for a Spark job?', 'Measure.', 'Run the job at several cluster sizes (for example 4, 8, 16, 32 executors) with the same data, record throughput, and fit σ and κ by least squares; use the curve to choose a size and to spot coordination costs.', 'Evidence-based sizing.', 'Rules of thumb.', 'Extrapolating from one size.', 'Measure at sizes, fit, choose.', '#lab'),
        Q(14, 'X', 'scalein', 'Open-ended', 'What can go wrong when scaling in?', 'Too fast.', 'Removing workers too soon causes flapping, lost in-flight work if shutdown is not graceful, rebalances that pause consumption, and cold caches. Scale in slowly, drain gracefully, and use cooldowns.', 'Asymmetric policies.', 'Fixed floors.', 'Same speed up and down.', 'Up fast, down slow.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design scaling and availability for the claims stream: steady 4,000 to 11,000 events/s with advert spikes near 20,000.', 'Full design.', 'Stateless consumers partitioned by claim id; partitions sized for 40 consumers; lag-based scaling 2 to 40 with fast scale-out and slow scale-in; scheduled floors from the media plan; three zones sized per zone for peak ÷ 2; graceful shutdown; zone-loss tests.', 'Elastic and resilient.', 'Fixed peak capacity.', 'One zone.', 'Partition, scale on lag, schedule, spread.', '#lab'),
    ],
    'mistakes': [
        M('Adding nodes past the peak', 'More should be faster.', 'Lower throughput.', 'Measure and fit the curve.', 'None.'),
        M('Scaling on CPU only', 'Default metric.', 'Lag while CPU looks fine.', 'Scale on delay or lag.', 'CPU-bound work.'),
        M('Reactive only for known spikes', 'Automatic.', 'Lag at every spike.', 'Scheduled floors.', 'Unpredictable load.'),
        M('Redundancy without headroom', 'Copies exist.', 'Survivors overloaded.', 'Peak ÷ (zones − 1) per zone.', 'None.')],
    'decision': {'intro': 'Which approach for which load pattern?', 'rows': [
        ('Steady load', 'Fixed size with headroom', 'Simple.'),
        ('Gradual daily cycle', 'Reactive autoscaling', 'Cost follows load.'),
        ('Known spikes', 'Scheduled plus reactive', 'Ready in time.'),
        ('Unknown sudden spikes', 'Higher minimum, fast start-up', 'Absorb the jump.'),
        ('Zone loss', 'Per-zone headroom', 'Survivors carry peak.')]},
    'assessment': {
        'quiz': [
            Z('Peak', 'Where did the USL curve peak in the lab?', ['44 nodes', '128 nodes', '8 nodes', '20 nodes'], 'Assumed coefficients.'),
            Z('F12', 'Worst delay with 12 fixed workers?', ['3,319 seconds', '120 seconds', '0', '30 seconds'], 'Advert spike.'),
            Z('React', 'Why did the reactive policy lag at the advert?', ['Workers take minutes to start', 'It scaled the wrong way', 'Too many workers', 'Wrong signal'], 'Start-up delay.'),
            Z('Sched', 'Worker-minutes for scheduled plus reactive?', ['13,923', '43,140', '13,359', '17,274'], 'Close to reactive, no lag.'),
            Z('Zones', 'Total workers for three zones at the advert peak?', ['45', '58', '40', '30'], '15 per zone.'),
            Z('Amd', 'Amdahl ceiling with 5% serial work?', ['20 times', 'Unlimited', '5 times', '95 times'], '1 ÷ 0.05.')],
        'assignment': '<p>For a pipeline you run, measure throughput at three sizes and fit or sketch its scaling curve; choose a scaling signal and policy and justify it with the lab simulation adapted to your load; and size headroom for losing one zone.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: scaling curve 3, policy 4, headroom 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Serial work caps speed-up; coordination can reverse it.', 'Elasticity follows load; start-up and cooldown limit it.', 'Scale streams on delay or lag.', 'Schedule known spikes.', 'Per zone: peak ÷ (zones − 1).'],
        'terms': [('Amdahl\'s law', 'Speed-up limited by serial work.'), ('USL', 'Adds coordination cost; throughput can fall.'), ('Cooldown', 'Minimum time between scaling actions.'), ('Scale in', 'Removing capacity.'), ('Failure domain', 'A set of parts that fail together.')],
        'configs': [('minReplicaCount / maxReplicaCount', 'autoscaler', 'Bounds'), ('lagThreshold', 'lag-based scaler', 'Scale-out trigger'), ('scheduled minimum', 'policy', 'Known spikes')],
        'practices': ['Measure at several sizes.', 'Scale out fast, in slowly.', 'Test zone loss.'],
        'talking': ['Schedule what you know; react to what you do not.', 'When adding nodes stops helping, find the shared thing.', 'Redundancy without headroom is decoration.']},
    'references': [
        {'title': 'Amdahl\'s law', 'url': 'https://en.wikipedia.org/wiki/Amdahl%27s_law', 'version': 'current', 'note': 'Serial fraction and speed-up.'},
        {'title': 'Universal Scalability Law', 'url': 'https://www.perfdynamics.com/Manifesto/USLscalability.html', 'version': 'current', 'note': 'Contention and coherency terms.'},
        {'title': 'Kubernetes: horizontal pod autoscaling', 'url': 'https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/', 'version': 'current', 'note': 'Metrics-based scaling.'},
        {'title': 'KEDA concepts', 'url': 'https://keda.sh/docs/latest/concepts/', 'version': 'latest', 'note': 'Event-driven scaling, including on consumer lag.'},
        {'title': 'Amazon EC2 Auto Scaling: scheduled scaling', 'url': 'https://docs.aws.amazon.com/autoscaling/ec2/userguide/ec2-auto-scaling-scheduled-scaling.html', 'version': 'current', 'note': 'Scaling for known events.'},
        {'title': 'AWS Well-Architected: reliability pillar', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html', 'version': 'current', 'note': 'Fault isolation and capacity.'}],
}
