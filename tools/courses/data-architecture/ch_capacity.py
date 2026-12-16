"""Chapter: Capacity planning (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/capacity. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capacity-planning-method',
    'title': 'Capacity Planning: Throughput, Storage, Compute and Network',
    'description': 'A capacity planning method with every assumption, formula and unit shown, worked for a 10 TB-a-day '
                   'platform in a unit-checked calculator.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). All inputs are labelled assumptions.',
    'lab_minutes': 40,
    'prerequisites': ['From requirements to a system design (this module).'],
    'objectives': [
        'Convert daily volumes into average and peak rates with correct units.',
        'Estimate storage from retention, compression and replication.',
        'Estimate compute from a measured per-core rate, target utilisation and failure headroom.',
        'Estimate network traffic for ingest, replication and consumers.',
        'Find which assumptions matter most with a sensitivity check.',
    ],
    'why': '<p>Calder Mutual\'s parent group plans a 10 TB-a-day event platform. An early estimate said "10 TB a day is about 10 GB a second", which is wrong by a factor of more than 80, and the cluster was sized from it. Capacity mistakes are rarely hard maths; they are dropped units and unstated assumptions.</p>'
           '<p>The lab is a calculator that carries units and refuses to add a rate to a size. From twelve named assumptions it derives 115.7 MB/s average and 347.2 MB/s peak ingest, 105 TB of event-log storage, 1,825 TB of lakehouse storage over two years, and 38 cores that survive a zone loss. A sensitivity check then shows the per-core rate and peak factor matter far more than event size.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['A capacity method you can show your working for.', 'A reusable calculator.', 'Sensitivity habits.'],
    'concepts': {
        'simple': ul(
            '<strong>Average rate</strong>: daily volume divided by 86,400 seconds.',
            '<strong>Peak factor</strong>: how much busier the busiest period is than the average.',
            '<strong>Headroom</strong>: spare capacity kept for spikes, failures and growth.',
            '<strong>Retention</strong>: how long data is kept; storage grows with it.',
            '<strong>Units</strong>: always write them. 1 TB/day is about 11.6 MB/s.'),
        'intermediate': '''
<p><strong>Rates.</strong> 10 TB/day ÷ 86,400 s/day = 115.7 MB/s on average. With 1 KB events that is 115,741 events/s. Systems are sized for the peak, not the average: with an assumed peak factor of 3, 347.2 MB/s and 347,222 events/s. Measure the peak factor from history (busiest hour or minute over average) rather than guessing when you can.</p>
<p><strong>Storage.</strong> Event log: daily bytes × retention days ÷ wire compression × replication = 10 TB × 7 ÷ 2 × 3 = 105 TB. Lakehouse: daily bytes × retention ÷ columnar compression = 10 TB × 730 ÷ 4 = 1,825 TB (object storage keeps its own redundant copies, which you do not size). Add growth: if volume rises 50% a year, size for the volume at the end of the planning horizon.</p>
<p><strong>Compute.</strong> Peak bytes ÷ measured bytes per core per second gives cores at 100% busy: 347.2 ÷ 20 = 17.4. Divide by target utilisation (0.7) for 24.8, then add failure headroom: to survive losing one of three zones, multiply by 3 ÷ 2, giving 38 cores. The per-core rate must come from a benchmark of your own job; it varies enormously with the work done.</p>''',
        'advanced': '''
<p><strong>Network.</strong> Event-log ingress at peak is 347.2 ÷ 2 = 173.6 MB/s compressed. Replication to two more copies adds 347.2 MB/s between brokers. Three consumer groups each read everything: 520.8 MB/s of egress. Network often limits event logs before disks do, and cross-zone or cross-region traffic may be charged, so count it.</p>
<p><strong>Little\'s law.</strong> Items in a system = arrival rate × time each spends there. At 347,222 events/s and 2 seconds of processing latency, about 694,000 events are in flight. It sizes buffers, memory and concurrency, and explains why latency rises sharply as utilisation approaches 100%: queues grow.</p>
<p><strong>Sensitivity.</strong> Change one assumption at a time and see what moves. In the lab, halving the per-core rate doubles cores (38 to 75); a peak factor of 5 instead of 3 gives 63; halving event size changes events per second but not byte-bound cores. Spend measurement effort on the assumptions that move the answer most.</p>''',
        'architect': '''
<p><strong>Present a plan, not a number.</strong> A capacity plan lists assumptions with sources (measured, contracted, guessed), formulas with units, results, headroom policy, and the top sensitivities. Reviewers can then challenge an input instead of the whole answer.</p>
<p><strong>Plan for the horizon and review it.</strong> Size for the expected volume at the end of a horizon (say 12 to 18 months) where scaling is slow, and rely on elasticity where it is fast. Compare actual usage with the plan monthly; update assumptions when reality differs.</p>
<p><strong>Do not quote provider limits from memory.</strong> Instance sizes, partition limits and throughput quotas change. Read the current documentation for the service and region when the plan is made, and record the date.</p>
<p><strong>Cost follows capacity.</strong> Multiply each resource by its current price to compare designs, and record that prices are a dated snapshot. The largest costs are often storage over long retention and data transfer, not compute.</p>''',
    },
    'diagrams': [
        {'id': 'chain', 'title': 'From daily volume to resources',
         'caption': 'From the lab. Each arrow is a formula with units; each grey label is an assumption.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Capacity derivation</title>
<desc id="cp-d">10 TB per day becomes 115.7 MB per second average, times peak factor 3 gives 347.2 MB per second peak. Peak divided by 20 MB per second per core, utilisation 0.7 and zone headroom 3 over 2 gives 38 cores. Daily volume times 7 days, divided by compression 2, times 3 replicas gives 105 TB of event log. Daily volume times 2 years divided by 4 gives 1,825 TB of lakehouse storage.</desc>
<rect class="dg-acc" x="10" y="90" width="110" height="44" rx="6"/>
<rect class="dg-box" x="160" y="20" width="130" height="44" rx="6"/><rect class="dg-box" x="160" y="90" width="130" height="44" rx="6"/><rect class="dg-box" x="160" y="160" width="130" height="44" rx="6"/>
<rect class="dg-box" x="340" y="20" width="130" height="44" rx="6"/><rect class="dg-warn" x="500" y="20" width="130" height="44" rx="6"/>
<rect class="dg-warn" x="340" y="90" width="130" height="44" rx="6"/><rect class="dg-warn" x="340" y="160" width="130" height="44" rx="6"/>
<g class="dg-line"><line x1="120" y1="112" x2="160" y2="42"/><line x1="120" y1="112" x2="160" y2="112"/><line x1="120" y1="112" x2="160" y2="182"/><line x1="290" y1="42" x2="340" y2="42"/><line x1="470" y1="42" x2="500" y2="42"/><line x1="290" y1="112" x2="340" y2="112"/><line x1="290" y1="182" x2="340" y2="182"/></g>
<g class="dg-txt"><text x="20" y="110">10 TB/day</text><text x="170" y="40">115.7 MB/s avg</text><text x="350" y="40">347.2 MB/s peak</text><text x="512" y="40">38 cores</text><text x="350" y="110">105 TB log</text><text x="350" y="180">1,825 TB lake</text><text x="170" y="110">× 7 days</text><text x="170" y="180">× 2 years</text></g>
<g class="dg-mut"><text x="20" y="126">assumed</text><text x="170" y="56">÷ 86,400 s</text><text x="350" y="56">× peak 3</text><text x="505" y="56">÷20 ÷0.7 ×3/2</text><text x="170" y="126">log retention</text><text x="350" y="126">÷ 2 × 3 copies</text><text x="170" y="196">lake retention</text><text x="350" y="196">÷ compression 4</text></g></svg>'''},
        {'id': 'sens', 'title': 'Sensitivity of cores to assumptions',
         'caption': 'From the lab. Cores surviving a zone loss when one assumption changes; the base plan is 38.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="se-t se-d" class="dg">
<title id="se-t">Core count sensitivity</title>
<desc id="se-d">Base 38 cores. Peak factor 2 gives 25; peak factor 5 gives 63; 10 MB/s per core gives 75; event size 0.5 KB gives 38; target utilisation 0.5 gives 53.</desc>
<g class="dg-mut"><text x="10" y="32">peak factor 2</text><text x="10" y="64">peak factor 5</text><text x="10" y="96">10 MB/s per core</text><text x="10" y="128">event size 0.5 KB</text><text x="10" y="160">utilisation 0.5</text></g>
<rect class="dg-acc" x="160" y="20" width="150" height="18" rx="2"/><rect class="dg-warn" x="160" y="52" width="378" height="18" rx="2"/><rect class="dg-warn" x="160" y="84" width="450" height="18" rx="2"/><rect class="dg-box" x="160" y="116" width="228" height="18" rx="2"/><rect class="dg-warn" x="160" y="148" width="318" height="18" rx="2"/>
<line class="dg-line" x1="388" y1="12" x2="388" y2="176"/>
<g class="dg-txt"><text x="318" y="34">25</text><text x="546" y="66">63</text><text x="566" y="98">75</text><text x="396" y="130">38</text><text x="486" y="162">53</text><text x="350" y="194">base 38</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build a capacity plan for 10 TB a day from named assumptions, with units checked, and test its sensitivity.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Every input is an assumption for illustration; replace the per-core rate with a benchmark of your own job before using the numbers.</p>',
        'steps': [
            '<strong>Read</strong> <code>units.py</code>. How does it stop you adding MB/s to TB?',
            '<strong>Run</strong> <code>python capacity_lab.py</code>. Recompute peak ingest and lakehouse storage by hand.',
            '<strong>Add growth</strong>: volume grows 40% a year; size storage and cores for the end of year two.',
            '<strong>Add</strong> a compaction job that rewrites each day\'s data once. What does it add to compute and storage traffic?',
            '<strong>Use Little\'s law</strong>: with 2 seconds of processing latency at peak, how many events are in flight?',
            '<strong>Write</strong> a one-page capacity note: assumptions with sources, results, headroom policy, top three sensitivities.',
        ],
        'code': [
            tested('units.py: unit-checked quantities', 'capacity/units.py'),
            tested('plan.py: named assumptions and formulas', 'capacity/plan.py'),
            tested('capacity_lab.py', 'capacity/capacity_lab.py', 'capacity/capacity_lab'),
            tested('test_capacity.py', 'capacity/test_capacity.py'),
        ],
        'verify': ul('Average 115.7 MB/s, peak 347.2 MB/s; 115,741 and 347,222 events/s.', 'Event log 105 TB; lakehouse 1,825 TB; 38 cores through a zone loss.', 'Adding a rate to a size raises an error.'),
        'extend': ul('Add a cost column using current prices you look up, with the date.', 'Read assumptions from a YAML or CSV file kept with the design.'),
    },
    'scenarios': [
        {'id': 'sc-units', 'title': 'Ten gigabytes a second', 'industry': 'Insurance', 'kind': 'Unit error', 'context': 'An early sizing converted 10 TB/day as if it were 10 GB/s.', 'architecture': 'Event log and stream processing.', 'volume': '10 TB/day (assumed target).',
         'problem': 'A cluster sized roughly 80 times too large was proposed.', 'symptoms': ul('Cost estimate far above comparable platforms.'), 'impact': 'Wasted review cycles; nearly approved.',
         'investigation': ol('Rewrote the sizing with units.'), 'root_cause': 'Dropped "per day".', 'mitigation': 'Re-estimate.',
         'solution': 'All sizing done in a unit-checked calculator; reviews check units first.',
         'steps': ol('Write units everywhere.', 'Use a checked calculator.', 'Review assumptions.'), 'code': snippet('The conversion', '''10 TB/day = 10 × 10^12 B ÷ 86,400 s ≈ 115.7 MB/s (average)''', 'text'),
         'alternatives': ul('Spreadsheet with unit columns.'), 'tradeoffs': 'None worth mentioning.', 'validation': 'Independent recalculation.', 'monitoring': 'Plan against actual.',
         'interview': '"Write the units and most capacity mistakes disappear."'},
        {'id': 'sc-peak', 'title': 'Sized for the average', 'industry': 'Retail', 'kind': 'Peak factor', 'context': 'An order stream was sized from daily totals.', 'architecture': 'Stream processor with fixed workers.', 'volume': 'Illustrative.',
         'problem': 'Lag grew every evening and on sale days.', 'symptoms': ul('Consumer lag peaking at the same hours.'), 'impact': 'Late inventory updates.',
         'investigation': ol('Measured busiest-minute against average rate.'), 'root_cause': 'No peak factor in the plan.', 'mitigation': 'Manual scale-up for sales.',
         'solution': 'Sizing uses the measured peak factor plus headroom; autoscaling handles sale days.',
         'steps': ol('Measure peaks.', 'Size for peak.', 'Autoscale for events.'), 'code': snippet('Measured peak factor', '''SELECT MAX(n) * 1.0 / AVG(n) AS peak_factor
FROM (SELECT date_trunc('minute', event_time) AS m, COUNT(*) AS n
      FROM orders GROUP BY 1) AS per_minute;'''),
         'alternatives': ul('Buffer and accept lag.'), 'tradeoffs': 'Idle capacity off-peak.', 'validation': 'Lag during peaks.', 'monitoring': 'Consumer lag.',
         'interview': '"Size for the peak, pay for the average where you can."'},
        {'id': 'sc-network', 'title': 'Disks fine, network full', 'industry': 'Telematics', 'kind': 'Network bound', 'context': 'An event log served many consumer groups.', 'architecture': 'Replicated event log.', 'volume': 'Illustrative.',
         'problem': 'Producers slowed although disks were half empty.', 'symptoms': ul('Network interfaces saturated.'), 'impact': 'Throttled ingest.',
         'investigation': ol('Added replication and consumer traffic to the plan.'), 'root_cause': 'Egress to many consumers and replication not counted.', 'mitigation': 'Moved two consumers to read from the lakehouse.',
         'solution': 'Network is planned explicitly; bulk consumers read from the lake, not the log.',
         'steps': ol('Count all traffic.', 'Move bulk readers.', 'Monitor network.'), 'code': snippet('Traffic formula', '''ingress     = peak / wire_compression
replication = ingress × (replicas − 1)
egress      = ingress × consumer_groups''', 'text'),
         'alternatives': ul('Larger network capacity per broker.'), 'tradeoffs': 'Bulk readers see older data.', 'validation': 'Network headroom at peak.', 'monitoring': 'Bytes in and out per broker.',
         'interview': '"Every consumer group reads the whole stream again."'},
    ],
    'questions': [
        Q(1, 'E', 'rate', 'Conceptual', 'What average rate is 10 TB a day?', 'Divide by 86,400.', 'About 115.7 MB/s (10 × 10¹² B ÷ 86,400 s).', 'Basic conversion.', 'Use a calculator with units.', 'Dropping "per day".', 'Divide by seconds in a day.'),
        Q(2, 'E', 'peak', 'Multiple choice', 'Why size for the peak rather than the average?', 'Queues.', 'Because at peak the system must keep up or lag and queues grow; the average hides the busiest periods.', 'Peaks drive capacity.', 'Buffer and accept lag.', 'Sizing from daily totals.', 'Peak decides.', '#lab',
          options=['The system must keep up at the busiest times', 'Averages are hard to compute', 'Peaks are cheaper', 'Providers require it'], answer=0),
        Q(3, 'E', 'storage', 'Conceptual', 'How do you estimate event-log storage?', 'Multiply.', 'Daily bytes × retention days ÷ compression × replicas: 10 TB × 7 ÷ 2 × 3 = 105 TB in the lab.', 'Retention and replication multiply.', 'Tiered storage.', 'Forgetting replicas.', 'Bytes, days, compression, copies.'),
        Q(4, 'E', 'headroom', 'Conceptual', 'Why plan for less than 100% utilisation?', 'Spikes and queues.', 'To absorb spikes, failures and growth, and because latency rises sharply as utilisation approaches 100%.', 'Queues grow near saturation.', 'Autoscaling.', 'Planning to run hot.', 'Leave headroom.'),
        Q(5, 'I', 'sql', 'SQL', 'Table hourly(hour, events). Compute the peak factor: busiest hour over average hour.', 'MAX over AVG.', 'SELECT MAX(events) * 1.0 / AVG(events) AS peak_factor\nFROM hourly;', 'Measure, do not guess.', 'Per-minute peaks.', 'Using daily totals.', 'Max over average.', '#lab',
          output='With hours of 100, 200, 300 and 400 events: 1.6.'),
        Q(6, 'I', 'coding', 'Coding', 'Write cores_needed(peak_mb_s, mb_s_per_core, util, zones) that returns whole cores which still meet peak at the target utilisation after losing one zone.', 'Divide, then headroom.', 'import math\n\ndef cores_needed(peak_mb_s, mb_s_per_core, util, zones):\n    busy = peak_mb_s / mb_s_per_core\n    return math.ceil(busy / util * zones / (zones - 1))', 'The lab\'s compute formula.', 'Benchmarks per job.', 'Forgetting zone headroom.', 'Peak, rate, utilisation, zones.', '#lab',
          output='(347.2, 20, 0.7, 3) gives 38.'),
        Q(7, 'I', 'network', 'Scenario', 'Why can network limit an event log before disks do?', 'Multiply traffic.', 'Each byte arrives once, is replicated to other brokers, and is read once per consumer group; with three replicas and three groups, traffic is several times ingest.', 'Count every flow.', 'Move bulk readers elsewhere.', 'Counting ingest only.', 'Replication and consumers multiply.', '#scenarios'),
        Q(8, 'I', 'little', 'Conceptual', 'State Little\'s law and use it.', 'L = λW.', 'Items in a system equal arrival rate times time in system: 347,222 events/s × 2 s ≈ 694,000 in flight.', 'Sizes buffers and concurrency.', 'Queue simulation.', 'Ignoring latency in sizing.', 'Rate times time.', '#concepts'),
        Q(9, 'A', 'sensitivity', 'Scenario', 'Which assumptions should you measure first?', 'What moves the answer.', 'Those the result is most sensitive to: in the lab the per-core rate and peak factor; event size barely affects byte-bound compute.', 'Spend effort where it matters.', 'Ranges instead of points.', 'Measuring everything equally.', 'Sensitivity first.', '#lab'),
        Q(10, 'A', 'growth', 'Architecture design', 'Volume grows 40% a year. How do you size storage for two years?', 'Compound and accumulate.', 'Daily volume in year two is 1.4× and then 1.96× by the end; storage accumulates each day\'s data until retention removes it, so sum daily volume over the retention window at the horizon\'s rates.', 'Growth compounds.', 'Review quarterly.', 'Sizing for today only.', 'Size for the horizon.', '#lab'),
        Q(11, 'A', 'limits', 'Scenario', 'Why should you not quote provider limits from memory in a plan?', 'They change.', 'Limits and instance types change; read current documentation for the service and region when planning and record the date.', 'Plans must stay true.', 'Ask the provider.', 'Copying old numbers.', 'Check and date.', '#concepts'),
        Q(12, 'A', 'cost', 'Scenario', 'Where does cost usually hide in a 10 TB-a-day platform?', 'Long tails.', 'Storage over long retention, data transfer (cross-zone, cross-region, egress), and repeated reads by many consumers, often more than compute.', 'Count every byte stored and moved.', 'Lifecycle tiers.', 'Costing compute only.', 'Storage and transfer.', '#concepts'),
        Q(13, 'X', 'ranges', 'Open-ended', 'How would you present uncertainty in a capacity plan?', 'Ranges.', 'Give low, expected and high values for uncertain assumptions, show results for each, and state which measurement would narrow the range.', 'Honest plans.', 'Monte Carlo.', 'Single precise numbers.', 'Ranges and next measurements.', '#concepts'),
        Q(14, 'X', 'queue', 'Open-ended', 'Why does latency rise sharply near full utilisation?', 'Queueing.', 'Arrivals are bursty; as utilisation nears 100%, bursts cannot be absorbed and queues grow without bound; waiting time rises steeply.', 'Why headroom matters.', 'Queue models.', 'Running at 95% to save cost.', 'Bursts need slack.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Produce a capacity plan outline for the 10 TB-a-day platform.', 'Sections.', 'Assumptions with sources; rates; storage per tier; compute per workload with measured rates; network flows; headroom policy; growth horizon; sensitivities; costs as a dated snapshot; review schedule.', 'Reviewable plan.', 'Vendor sizing tools.', 'One number without working.', 'Show the working.', '#lab'),
    ],
    'mistakes': [
        M('Dropping units', 'Mental arithmetic.', 'Wrong by orders of magnitude.', 'Unit-checked calculator.', 'None.'),
        M('Sizing for the average', 'Daily totals are at hand.', 'Lag at peaks.', 'Measured peak factor.', 'Lag is acceptable.'),
        M('Guessing per-core rates', 'No benchmark.', 'Plans off by multiples.', 'Benchmark your job.', 'Early rough estimates, labelled.'),
        M('Ignoring network', 'Disks seem the limit.', 'Throttled ingest.', 'Count replication and consumers.', 'None.')],
    'decision': {'intro': 'Which input drives which resource?', 'rows': [
        ('Peak rate', 'Compute and network', 'Must keep up.'),
        ('Retention × compression × copies', 'Storage', 'Accumulates.'),
        ('Consumer groups and replicas', 'Network', 'Multiplies traffic.'),
        ('Zone count', 'Headroom', 'Survive a loss.'),
        ('Growth rate', 'Horizon sizing', 'Avoid early redesign.')]},
    'assessment': {
        'quiz': [
            Z('Avg', '10 TB/day as an average rate?', ['115.7 MB/s', '10 GB/s', '1.2 MB/s', '347.2 MB/s'], '÷ 86,400.'),
            Z('Log', 'Event-log storage in the lab plan?', ['105 TB', '70 TB', '35 TB', '1,825 TB'], '10 × 7 ÷ 2 × 3.'),
            Z('Lake', 'Lakehouse storage over two years?', ['1,825 TB', '7,300 TB', '105 TB', '730 TB'], '10 × 730 ÷ 4.'),
            Z('Cores', 'Cores surviving a zone loss?', ['38', '18', '25', '75'], 'With headroom.'),
            Z('Sens', 'Which change doubled cores?', ['Halving the per-core rate', 'Halving event size', 'Peak factor 2', 'Nothing'], '38 to 75.'),
            Z('Egress', 'Consumer egress at peak with three groups?', ['520.8 MB/s', '173.6 MB/s', '347.2 MB/s', '115.7 MB/s'], '173.6 × 3.')],
        'assignment': '<p>Produce a capacity plan for a pipeline you know, using the lab calculator: assumptions with sources, results with units, headroom, growth horizon and three sensitivities. Then compare one result with real usage and explain any difference.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: assumptions 3, calculations 3, sensitivity and comparison 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Write units everywhere.', 'Size for peak with headroom.', 'Storage = bytes × retention ÷ compression × copies.', 'Network = ingress + replication + consumers.', 'Measure what the answer is sensitive to.'],
        'terms': [('Peak factor', 'Peak rate over average rate.'), ('Headroom', 'Spare capacity kept on purpose.'), ('Little\'s law', 'In flight = rate × time.'), ('Sensitivity', 'How results move with inputs.'), ('Planning horizon', 'The period a plan must cover.')],
        'configs': [('target utilisation', 'policy', 'Often well below 100%'), ('zones', 'design', 'Survive the loss of one'), ('review cadence', 'process', 'Plan against actual')],
        'practices': ['Benchmark per-core rates.', 'Date provider facts and prices.', 'Review the plan monthly.'],
        'talking': ['Write the units and most capacity mistakes disappear.', 'Size for the peak, pay for the average where you can.', 'Every consumer group reads the whole stream again.']},
    'references': [
        {'title': 'Apache Kafka: hardware and operating system', 'url': 'https://kafka.apache.org/documentation/#hwandos', 'version': 'current', 'note': 'Disk, network and memory considerations.'},
        {'title': 'Confluent: running Kafka in production', 'url': 'https://docs.confluent.io/platform/current/kafka/deployment.html', 'version': 'current', 'note': 'Sizing guidance.'},
        {'title': 'Google SRE book: handling overload', 'url': 'https://sre.google/sre-book/handling-overload/', 'version': 'online edition', 'note': 'Capacity and load.'},
        {'title': 'AWS Well-Architected: performance efficiency', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/performance-efficiency-pillar/welcome.html', 'version': 'current', 'note': 'Selecting and sizing resources.'},
        {'title': 'Little\'s law', 'url': 'https://en.wikipedia.org/wiki/Little%27s_law', 'version': 'current', 'note': 'Rate, time and items in a system.'}],
}
