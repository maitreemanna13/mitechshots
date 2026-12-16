"""Chapter: Performance benchmarking during migration (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/bench (Python standard library; timings
are simulated deterministically, no engines run). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'benchmarking-performance',
    'title': 'Performance Benchmarking During Migration: Fair Tests, Percentiles and the Real Workload',
    'description': 'Benchmarking old against new fairly: real workload, cold and warm runs, percentiles, '
                   'workload weighting, confidence intervals and SLAs.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Timings are simulated to teach the method; measure your own platforms.',
    'lab_minutes': 35,
    'prerequisites': ['Modernising ETL (this module).', 'Percentiles and basic statistics (basic).'],
    'objectives': [
        'Build a benchmark from the real workload in the query logs.',
        'Separate cold and warm runs and report percentiles, not averages.',
        'Weight results by how often each query runs.',
        'Express uncertainty with a bootstrap interval.',
        'Check interactive SLAs on the 95th percentile.',
    ],
    'why': '<p>Calder Mutual\'s vendor demo showed the new platform running the eight benchmark queries 3.7 times faster on average. The business case was signed on that figure.</p>'
           '<p>The lab simulates one cold and ten warm runs per query on each platform. Six queries are 1.5 to 8.3 times faster. A policy lookup run 20,000 times a day is four times slower, and dashboard tiles are slower too. Weighted by daily runs, the workload falls from 7.43 to 4.06 hours, a 1.83x speed-up with a bootstrap interval of 1.72x to 1.99x, half the headline. The two slower queries make up 64% of the new daily workload. Dashboard tiles miss their one-second p95 SLA. A single cold run would have reported the customer 360 page as slower, when warm it is 1.47 times faster.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['A workload-based benchmark.', 'A fair comparison.', 'SLA checks.'],
    'concepts': {
        'simple': ul(
            '<strong>Benchmark the real workload</strong>: the queries people actually run, taken from query logs, not vendor demo queries.',
            '<strong>Cold and warm</strong>: the first run pays for empty caches and starting compute; report it separately.',
            '<strong>Percentiles</strong>: p50 is the typical run, p95 is what users notice. Averages hide both.',
            '<strong>Weight by frequency</strong>: a query run 20,000 times a day matters more than one run twice.'),
        'intermediate': '''
<p><strong>Choose the workload.</strong> From the query logs, take the queries with the most total time (frequency times duration), the ones with SLAs, and the ones users complain about. Keep the data volumes realistic: a benchmark on 1% of the data tests a different system.</p>
<p><strong>Run fairly.</strong> Same data, same results (check row counts and checksums), comparable cost of hardware or credits, documented settings, at least ten warm runs per query, and cold runs reported separately. Record engine versions, cluster sizes and caching settings with the results so they can be repeated.</p>''',
        'advanced': '''
<p><strong>Weighted, not averaged.</strong> The mean of per-query speed-ups (3.69x in the lab) treats a twice-daily batch like a query run 20,000 times. The workload view sums frequency times median time: 7.43 hours against 4.06, a 1.83x speed-up. Report both, and explain the gap.</p>
<p><strong>Uncertainty.</strong> Run times vary. A bootstrap (resample the warm runs per query many times and recompute the weighted speed-up) gives an interval; the lab\'s 1.72x to 1.99x says the result is solid, and a wide interval would say "run more".</p>
<p><strong>Small fast queries.</strong> Distributed engines carry per-query overhead; point lookups and many small dashboard queries can get slower. Options: serve them from a serving store or SQL warehouse with result caching, pre-aggregate, or keep an operational store for lookups.</p>''',
        'architect': '''
<p><strong>Benchmark for decisions.</strong> State the decision the benchmark informs (platform choice, cluster size, go-live), the acceptance criteria (SLA percentiles, cost per day), and the workload. Without criteria, a benchmark becomes a debate.</p>
<p><strong>Include cost.</strong> Report cost per day for the weighted workload alongside time; a faster platform at triple the cost may not be the better choice.</p>
<p><strong>Concurrency.</strong> Single-query timings do not show queueing. Replay a realistic hour of the log with its concurrency before go-live, and check p95 under load.</p>''',
    },
    'diagrams': [
        {'id': 'avg', 'title': 'Three ways to report one benchmark',
         'caption': 'From the lab: the same runs, three headline numbers.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="av-t av-d" class="dg">
<title id="av-t">Speed-up by method</title>
<desc id="av-d">Mean of per-query speed-ups: 3.69 times. Workload-weighted speed-up: 1.83 times, with a 95% interval of 1.72 to 1.99. Two slower queries are 64% of the new workload.</desc>
<g class="dg-mut"><text x="10" y="44">mean of speed-ups</text><text x="10" y="94">workload-weighted</text><text x="10" y="144">slower queries' share</text></g>
<rect class="dg-warn" x="200" y="28" width="369" height="24"/><rect class="dg-acc" x="200" y="78" width="183" height="24"/><rect class="dg-box" x="200" y="128" width="256" height="24"/>
<g class="dg-txt"><text x="580" y="46">3.69x</text><text x="392" y="96">1.83x (1.72–1.99)</text><text x="466" y="146">64% of new hours</text></g></svg>'''},
        {'id': 'runs', 'title': 'Cold and warm runs',
         'caption': 'Report the first run separately; compare warm percentiles.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="cw-t cw-d" class="dg">
<title id="cw-t">Cold and warm</title>
<desc id="cw-d">Customer 360 page: the cold run on the new platform takes 5.92 seconds against 3.01 legacy median, but warm p50 is 2.04 seconds, 1.47 times faster.</desc>
<g class="dg-mut"><text x="10" y="40">new, cold run</text><text x="10" y="80">legacy, warm p50</text><text x="10" y="120">new, warm p50</text></g>
<rect class="dg-warn" x="170" y="26" width="414" height="20"/><rect class="dg-box" x="170" y="66" width="211" height="20"/><rect class="dg-acc" x="170" y="106" width="143" height="20"/>
<g class="dg-txt"><text x="590" y="42">5.92 s</text><text x="390" y="82">3.01 s</text><text x="322" y="122">2.04 s</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare platforms with warm percentiles, workload weighting, a bootstrap interval and SLA checks.',
        'setup': '<p>Python 3.10 or later; standard library only. Timings are simulated so that everyone gets the same numbers.</p>',
        'steps': [
            '<strong>Run</strong> <code>python bench_lab.py</code>. Which headline number would you put in the business case, and why?',
            '<strong>Cut</strong> <code>WARM_RUNS</code> to 3. What happens to the bootstrap interval?',
            '<strong>Serve</strong> policy lookups from a cache (set its speed-up to 2.0). What is the weighted speed-up now?',
            '<strong>Add</strong> a cost per hour for each platform and report cost per day.',
            '<strong>Add</strong> a concurrency penalty for dashboard tiles at peak and re-check the SLA.',
            '<strong>Write</strong> acceptance criteria for your own go-live benchmark.',
        ],
        'code': [
            tested('bench.py: runs, percentiles, weighting, bootstrap', 'bench/bench.py'),
            tested('bench_lab.py', 'bench/bench_lab.py', 'bench/bench_lab'),
            tested('test_bench.py', 'bench/test_bench.py'),
        ],
        'verify': ul('Mean of speed-ups 3.69x; weighted 1.83x.', 'Bootstrap 1.72x to 1.99x.', 'Dashboard tiles miss the SLA (p95 1.29 s).', 'Cold run wrongly shows customer 360 as slower.'),
        'extend': ul('Replay a log hour with concurrency.', 'Plot run-time distributions per platform.'),
    },
    'scenarios': [
        {'id': 'sc-demo', 'title': 'The demo benchmark', 'industry': 'Insurance', 'kind': 'Method', 'context': 'Vendor queries, unweighted average.', 'architecture': 'Platform selection.', 'volume': 'Illustrative.',
         'problem': 'Business case assumed 3.7x.', 'symptoms': ul('Users report slower lookups.'), 'impact': 'Credibility.',
         'investigation': ol('Re-ran with logged workload.'), 'root_cause': 'Wrong queries, wrong average.', 'mitigation': 'Corrected the case.',
         'solution': 'Benchmark from query logs, weight by frequency, report intervals.',
         'steps': ol('Extract workload.', 'Run warm.', 'Weight.'), 'code': snippet('Weighted', '''sum(freq * p50_legacy) / sum(freq * p50_new)''', 'text'),
         'alternatives': ul('Replay logs.'), 'tradeoffs': 'More work.', 'validation': 'Interval width.', 'monitoring': 'Post go-live timings.',
         'interview': '"Weight by how often it runs."'},
        {'id': 'sc-lookup', 'title': 'Lookups got slower', 'industry': 'Insurance', 'kind': 'Workload fit', 'context': 'Point lookups on a lakehouse.', 'architecture': 'Databricks SQL.', 'volume': '20,000 a day.',
         'problem': 'Call-centre screens slow.', 'symptoms': ul('p95 up fourfold.'), 'impact': 'Agent complaints.',
         'investigation': ol('Profiled per-query overhead.'), 'root_cause': 'Distributed engine for key lookups.', 'mitigation': 'Result caching.',
         'solution': 'Serve lookups from an operational store or cache; keep analytics on the lakehouse.',
         'steps': ol('Identify lookups.', 'Choose serving store.', 'Re-test SLA.'), 'code': snippet('Rule', '''key lookups with SLAs under a second: serve from a store built for them''', 'text'),
         'alternatives': ul('Liquid clustering and caching.'), 'tradeoffs': 'Another store.', 'validation': 'SLA met.', 'monitoring': 'p95.',
         'interview': '"Small fast queries can get slower."'},
        {'id': 'sc-cold', 'title': 'The quick test', 'industry': 'Retail', 'kind': 'Method', 'context': 'One run per query after cluster start.', 'architecture': 'Spark.', 'volume': 'Illustrative.',
         'problem': 'New platform looked slow.', 'symptoms': ul('Migration questioned.'), 'impact': 'Delays.',
         'investigation': ol('Repeated runs.'), 'root_cause': 'Cold runs only.', 'mitigation': 'Re-ran properly.',
         'solution': 'Report cold separately; compare warm percentiles over at least ten runs.',
         'steps': ol('Warm up.', 'Repeat.', 'Report percentiles.'), 'code': snippet('Rule', '''1 cold run reported separately + >= 10 warm runs per query''', 'text'),
         'alternatives': ul('Keep clusters warm.'), 'tradeoffs': 'Time.', 'validation': 'Stable percentiles.', 'monitoring': 'Variance.',
         'interview': '"Never benchmark with one run."'},
    ],
    'questions': [
        Q(1, 'E', 'source', 'Conceptual', 'Where should benchmark queries come from?', 'Reality.', 'The query logs: top total time, SLA queries and known pain points.', 'Relevance.', 'Standard benchmarks for platform shortlisting.', 'Vendor demos.', 'Query logs.'),
        Q(2, 'E', 'pct', 'Multiple choice', 'Which statistic reflects what interactive users notice?', 'Tail.', 'p95.', 'Experience.', 'p99.', 'Mean.', 'p95.', '#concepts',
          options=['p95', 'Mean', 'Minimum', 'First run'], answer=0),
        Q(3, 'E', 'cold', 'Conceptual', 'Why report cold runs separately?', 'Caches.', 'They include cache warm-up and compute start, which warm runs do not.', 'Fairness.', 'Measure both.', 'Mixing them.', 'Different conditions.'),
        Q(4, 'E', 'same', 'Conceptual', 'What must match before timings are compared?', 'Results.', 'Results (row counts, checksums), data volume and documented settings.', 'Validity.', 'Cost parity.', 'Timing wrong answers.', 'Same results and data.'),
        Q(5, 'I', 'coding', 'Coding', 'Compute a workload-weighted speed-up.', 'Frequency.', "def weighted(queries):\n    old = sum(q['freq'] * q['p50_old'] for q in queries)\n    new = sum(q['freq'] * q['p50_new'] for q in queries)\n    return old / new", 'Weighting.', 'Cost weighting.', 'Mean of ratios.', 'Sum then divide.', '#lab',
          output='1.83 for the lab workload.'),
        Q(6, 'I', 'mean', 'Scenario', 'Why is the mean of speed-ups 3.69x while the workload is only 1.83x faster?', 'Weights.', 'The mean treats rare batch jobs and frequent lookups equally; frequent queries that got slower dominate the workload.', 'Interpretation.', 'Geometric mean.', 'Using the mean.', 'Frequency weighting.', '#lab'),
        Q(7, 'I', 'boot', 'Scenario', 'What does a bootstrap interval of 1.72x to 1.99x tell you?', 'Uncertainty.', 'Given run-to-run variation, the weighted speed-up is very likely in that range; the result is stable.', 'Confidence.', 'More runs.', 'Single numbers.', 'Stable result.', '#lab'),
        Q(8, 'I', 'small', 'Scenario', 'Why might point lookups get slower on a lakehouse?', 'Overhead.', 'Per-query overhead of distributed planning and scanning dominates millisecond lookups.', 'Fit.', 'Caching.', 'Blaming the network.', 'Per-query overhead.', '#concepts'),
        Q(9, 'A', 'sla', 'Scenario', 'Dashboard tiles miss a 1 s p95 SLA (1.29 s). Options?', 'Serve.', 'Pre-aggregate, enable result caching, use a serving layer, or renegotiate the SLA with evidence.', 'Fix.', 'Bigger warehouse.', 'Ignoring p95.', 'Pre-aggregate or cache.', '#lab'),
        Q(10, 'A', 'conc', 'Scenario', 'Single-query timings look good. What else before go-live?', 'Load.', 'Replay a realistic log hour with concurrency and check p95 under load.', 'Queueing.', 'Load tools.', 'Skipping load tests.', 'Concurrency replay.', '#concepts'),
        Q(11, 'A', 'cost', 'Scenario', 'New platform is 1.8x faster at 2.5x the daily cost. Decision?', 'Criteria.', 'Depends on acceptance criteria: if SLAs are met on legacy-equivalent cost settings, size down; compare cost per day at equal SLA.', 'Trade-off.', 'Cost-optimised sizing.', 'Speed only.', 'Equal-SLA cost.', '#concepts'),
        Q(12, 'A', 'runs', 'Scenario', 'How many warm runs?', 'Stability.', 'At least ten, more if the bootstrap interval is too wide for the decision.', 'Sample size.', 'Until stable.', 'One.', 'Ten or more.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s go-live benchmark.', 'Complete.', 'Workload from logs, realistic volumes, result checks, cold and ≥10 warm runs, percentiles, frequency weighting, bootstrap, SLA and cost criteria, concurrency replay, documented settings.', 'Plan.', 'Vendor-run.', 'Demo queries.', 'Workload-based, criteria first.', '#lab'),
        Q(14, 'X', 'report', 'Open-ended', 'How do you report results to executives?', 'Honest.', 'Weighted speed-up with interval, SLA pass/fail, cost per day, and the queries that got slower with the plan for them.', 'Communication.', 'Single number.', 'Cherry-picking.', 'Weighted, with caveats.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Where should key lookups with sub-second SLAs live after migration?', 'Fit.', 'In a store built for them (an operational database, a key-value store or a serving layer), synced from the lakehouse.', 'Architecture.', 'Lakehouse with caching.', 'Everything in one engine.', 'Serving store.', '#concepts'),
    ],
    'mistakes': [
        M('Demo queries', 'Available.', 'Irrelevant results.', 'Query logs.', 'Shortlisting.'),
        M('Single cold run', 'Quick.', 'Wrong conclusions.', 'Warm repeats.', 'Measuring start-up itself.'),
        M('Unweighted means', 'Simple.', 'Overstated gains.', 'Weight by frequency.', 'Equal-frequency sets.'),
        M('No criteria', 'Open-minded.', 'Endless debate.', 'Agree upfront.', 'Exploration.')],
    'decision': {'intro': 'What to report?', 'rows': [
        ('Batch jobs', 'Warm p50 and total hours', 'Throughput.'),
        ('Interactive queries', 'p95 against SLA', 'Experience.'),
        ('Business case', 'Weighted speed-up with interval and cost', 'Honesty.'),
        ('Go-live', 'Concurrency replay', 'Load.')]},
    'assessment': {
        'quiz': [
            Z('W', 'Workload-weighted speed-up?', ['1.83x', '3.69x', '8.25x', '0.24x'], 'Weighted.'),
            Z('M', 'Mean of per-query speed-ups?', ['3.69x', '1.83x', '1.47x', '6.17x'], 'Unweighted.'),
            Z('CI', 'Bootstrap interval?', ['1.72x to 1.99x', '3.5x to 3.9x', '0.2x to 8x', 'None'], 'Stable.'),
            Z('SLA', 'Which query misses its SLA?', ['Dashboard tiles', 'Policy lookup', 'Customer 360', 'None'], 'p95 1.29 s.'),
            Z('Share', 'Share of the new workload from slower queries?', ['64%', '10%', '25%', '90%'], 'Frequent queries.'),
            Z('Cold', 'Which query does a cold run wrongly call slower?', ['Customer 360 page', 'Broker report', 'Month-end reserves', 'Fraud features'], '0.69x cold.')],
        'assignment': '<p>Build a benchmark plan for your migration: workload selection from logs, run protocol, statistics (percentiles, weighting, interval), SLA and cost criteria, concurrency test and how results will be reported.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: workload 2, protocol 3, statistics 3, criteria and reporting 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Real workload from logs.', 'Cold separate, warm repeated.', 'Percentiles, not averages.', 'Weight by frequency.', 'Bootstrap for uncertainty.', 'SLAs on p95, under load.'],
        'terms': [('p50', 'Median run.'), ('p95', 'Run slower than 95% of runs.'), ('Weighted speed-up', 'Ratio of daily workload times.'), ('Bootstrap', 'Resampling to estimate uncertainty.'), ('Cold run', 'First run with empty caches.')],
        'configs': [('WARM_RUNS', 'bench.py', 'Repeats'), ('COLD_PENALTY', 'bench.py', 'First-run cost'), ('QUERIES', 'bench.py', 'Workload and SLAs')],
        'practices': ['Check results match.', 'Document settings.', 'Report cost.', 'Replay concurrency.'],
        'talking': ['Weight by how often it runs.', 'Never benchmark with one run.', 'Small fast queries can get slower.']},
    'references': [
        {'title': 'TPC-DS specification', 'url': 'https://www.tpc.org/tpcds/', 'version': '3.2', 'note': 'Standard decision-support benchmark.'},
        {'title': 'Efron, B. and Tibshirani, R. (1993) An Introduction to the Bootstrap', 'url': 'https://doi.org/10.1201/9780429246593', 'version': 'Chapman & Hall', 'note': 'Bootstrap method.'},
        {'title': 'Databricks SQL: query caching', 'url': 'https://docs.databricks.com/aws/en/sql/user/queries/query-caching', 'version': 'current', 'note': 'Result caching.'}],
}
