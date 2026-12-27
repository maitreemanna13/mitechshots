"""Chapter: LLMOps, monitoring and scaling RAG (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/llmops_rag (Python standard library).
OpenTelemetry tracing, a CloudWatch alarm and a gateway routing rule appear as untested snippets.
Corvane Engineering is fictional; latencies, limits and prices in the lab are illustrative inputs.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'llmops-monitoring-scale',
    'title': 'LLMOps for RAG: Latency, Rate Limits, Caching, Drift and Cost',
    'description': 'Run a RAG service in production: stage latency SLOs, provider rate limits, safe caching, drift '
                   'alerts and cost per question.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. OpenTelemetry, CloudWatch and gateway configuration shown as untested snippets.',
    'lab_minutes': 50,
    'prerequisites': ['RAG evaluation (this module).', 'LLM gateways and cost control (Module 16).'],
    'objectives': [
        'Break end-to-end latency into stages and set SLOs that point at the stage to fix.',
        'Plan for provider token-per-minute limits with queues, routing and quota requests.',
        'Use answer caches without serving answers to the wrong question.',
        'Detect retrieval drift with metrics that react to a minority of new questions.',
        'Report cost per 1,000 questions and the effect of routing and caching.',
    ],
    'why': '<p>A RAG assistant that works in a demo can still fail in its first busy morning: slow answers, rate-limit errors from the model provider, a cache that serves one pump\'s torque value for another, and a new plant whose documents were never indexed. These are operational problems, and they need operational measurements.</p>'
           '<p>The lab replays a simulated day of 20,000 questions for Corvane Engineering. The p95 latency is 7.0 s, and 93% of the slowest answers\' time is token generation, not retrieval. At a 60,000 tokens-per-minute limit, 556 of 1,913 peak-hour requests fail; queueing still loses 475; routing simple questions to a small model loses none. A semantic cache at similarity 0.7 lifts the hit rate from 40% to 66% but serves 877 wrong answers out of 2,000. When a new plant\'s questions arrive, the no-answer rate alerts on day 18 and the median retrieval score only on day 21. Routing cuts the day\'s model cost by 62%.</p>',
    'roles': ['ML Platform Engineer', 'AI Application Developer', 'SRE', 'Data Architect'],
    'outcomes': ['Stage-level SLOs and traces.', 'A capacity plan for provider limits.', 'A cache, drift and cost monitoring design.'],
    'concepts': {
        'simple': ul(
            '<strong>LLMOps</strong>: running LLM applications in production: deploy, observe, scale, control cost and quality.',
            '<strong>Stage latency</strong>: time spent in embedding, retrieval, reranking, first token and generation.',
            '<strong>Rate limit</strong>: the provider\'s cap on requests or tokens per minute for your account and model.',
            '<strong>Answer cache</strong>: reuse an earlier answer for a repeated question. Exact caches match text; semantic caches match similar questions.',
            '<strong>Drift</strong>: the questions, documents or model behaviour change, and quality falls without an error.'),
        'intermediate': '''
<p><strong>Trace every request.</strong> Record a span per stage with timings, token counts, model, retrieved chunk ids and scores. With stage data, a p95 of 7 s turns into a decision: here generation is 93% of the slow answers\' time and 97% of them are complex questions, so streaming, output length caps or a faster model help, and retrieval tuning would not.</p>
<p><strong>SLOs.</strong> Define them from the user\'s view (for example 95% of answers start streaming within 2 s and finish within 6 s) and per stage for engineering. Track the error budget: the lab meets "95% under 6 s" for only 91.8% of answers.</p>
<p><strong>Rate limits.</strong> Token-per-minute quotas apply per model and region. Size the busiest minute, not the daily average: peak hours carry several times the average load. Rejected calls need retries with backoff and jitter; a queue smooths short bursts but cannot create capacity.</p>''',
        'advanced': '''
<p><strong>Routing as capacity.</strong> Send simple questions to a smaller, faster, cheaper model and keep the large model for complex ones. In the lab this removes all peak-hour failures and cuts cost by 62%. It needs a classifier and an evaluation per route, because a cheaper model that answers worse is not a saving.</p>
<p><strong>Caching safely.</strong> Exact caches are safe if entries expire when the source documents change. Semantic caches trade correctness for hit rate: questions that differ only in an identifier ("torque for P-101" vs "P-102", similarity 0.60) look alike. Require identical identifiers and intent, keep thresholds strict, key by permission set, and invalidate on document updates. In the lab, requiring the same equipment id at threshold 0.5 still serves 128 wrong answers, because intents differ too.</p>
<p><strong>Drift signals.</strong> Watch the retrieval score distribution, no-answer and no-result rates, citation clicks, feedback and the share of questions by topic. Medians move late when a new minority of questions appears; rates of bad outcomes react sooner. Set thresholds on quiet periods: at 3 standard deviations the lab\'s no-answer alert fires falsely in a month without change, at 4 it does not.</p>''',
        'architect': '''
<p><strong>A gateway in front of models.</strong> Centralise provider keys, quotas, routing, retries, fallbacks, caching, logging and cost attribution in an LLM gateway. Applications call one endpoint; platform teams change models without code changes.</p>
<p><strong>Capacity planning.</strong> Model peak tokens per minute from traffic forecasts (users, questions per user, tokens per question). Compare with quotas per region and model, request increases early, use provisioned throughput where steady load justifies it, and keep a fallback model in another region.</p>
<p><strong>Cost governance.</strong> Report cost per 1,000 questions by team and route, the cache hit rate and the share of traffic on each model. Tie cost to value: a cheaper route that lowers answer quality shows up in the evaluation suite before it reaches the bill.</p>''',
    },
    'diagrams': [
        {'id': 'trace', 'title': 'A traced request',
         'caption': 'Stage spans show where the slowest answers spend their time.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="lo-t lo-d" class="dg">
<title id="lo-t">Stage latency of slow requests</title>
<desc id="lo-d">For the slowest 5% of requests, embedding is 0.3% of the time, retrieval 0.5%, reranking 0.8%, waiting for the first token 5.3% and generating tokens 93.1%.</desc>
<rect class="dg-box" x="10" y="40" width="4" height="40"/><rect class="dg-box" x="14" y="40" width="4" height="40"/><rect class="dg-box" x="18" y="40" width="5" height="40"/>
<rect class="dg-box" x="23" y="40" width="33" height="40"/><rect class="dg-acc" x="56" y="40" width="590" height="40"/>
<text class="dg-mut" x="10" y="30">embed, retrieve, rerank: 1.6%</text><text class="dg-mut" x="30" y="100">first token 5.3%</text>
<text class="dg-txt" x="300" y="65">generate 93.1%</text></svg>'''},
        {'id': 'limits', 'title': 'Busiest hour against a token limit',
         'caption': 'Failed requests out of 1,913 at 60,000 tokens per minute.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="lr-t lr-d" class="dg">
<title id="lr-t">Rate limit handling</title>
<desc id="lr-d">Reject: 556 failed. Queue with a 3-minute limit: 475 failed and 1,381 delayed. Route simple questions to a small model: 0 failed.</desc>
<text class="dg-txt" x="10" y="30">reject</text><rect class="dg-box" x="120" y="18" width="278" height="16"/><text class="dg-mut" x="405" y="31">556 failed</text>
<text class="dg-txt" x="10" y="65">queue</text><rect class="dg-box" x="120" y="53" width="238" height="16"/><text class="dg-mut" x="365" y="66">475 failed, 1,381 delayed</text>
<text class="dg-txt" x="10" y="100">route</text><rect class="dg-acc" x="120" y="88" width="3" height="16"/><text class="dg-mut" x="130" y="101">0 failed</text></svg>'''},
        {'id': 'cache', 'title': 'Cache hit rate against wrong answers',
         'caption': 'Out of 2,000 questions; looser similarity serves other questions\' answers.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="lc-t lc-d" class="dg">
<title id="lc-t">Semantic cache trade-off</title>
<desc id="lc-d">Exact: 39.9% hits, 0 wrong. Semantic 0.7: 66.0% hits, 877 wrong. Semantic 0.5: 99.6% hits, 1,976 wrong. Semantic 0.5 with the same equipment id: 42.7% hits, 128 wrong.</desc>
<text class="dg-txt" x="10" y="30">exact</text><rect class="dg-acc" x="200" y="18" width="160" height="16"/><text class="dg-mut" x="370" y="31">39.9% hits, 0 wrong</text>
<text class="dg-txt" x="10" y="65">semantic 0.7</text><rect class="dg-box" x="200" y="53" width="264" height="16"/><text class="dg-mut" x="470" y="66">66.0%, 877 wrong</text>
<text class="dg-txt" x="10" y="100">semantic 0.5</text><rect class="dg-box" x="200" y="88" width="398" height="16"/><text class="dg-mut" x="420" y="83">99.6%, 1,976 wrong</text>
<text class="dg-txt" x="10" y="135">0.5 + same id</text><rect class="dg-box" x="200" y="123" width="171" height="16"/><text class="dg-mut" x="380" y="136">42.7%, 128 wrong</text></svg>'''},
    ],
    'lab': {
        'goal': 'Replay a day and a month of simulated traffic to measure stage latency, rate-limit failures, cache errors, drift alert timing and cost.',
        'setup': '<p>Python 3.10 or later, standard library only. Latency distributions, token counts, limits and prices are illustrative inputs at the top of <code>ops.py</code>; replace them with your own measurements and price list. The semantic cache uses word-set similarity in place of embeddings, which is enough to show how identifiers make different questions look alike. The lab takes about 15 seconds.</p>',
        'steps': [
            '<strong>Run</strong> <code>python ops_lab.py</code>. Which change would most improve the p95: faster retrieval or capped output length?',
            '<strong>Find</strong> the tokens-per-minute limit at which <code>reject</code> fails no requests in the busiest hour.',
            '<strong>Change</strong> the semantic cache so a hit also needs the same intent. How many wrong answers remain at 0.5?',
            '<strong>Move</strong> the new plant to day 10 and shorten the baseline to 7 days. Do the alerts still work?',
            '<strong>Add</strong> a cost line for reranking at your own price per 1,000 pairs.',
        ],
        'code': [
            tested('ops.py: traffic, stage latency, rate limits, caches, drift and cost', 'llmops_rag/ops.py'),
            tested('ops_lab.py', 'llmops_rag/ops_lab.py', 'llmops_rag/ops_lab'),
            tested('test_ops.py', 'llmops_rag/test_ops.py'),
        ],
        'verify': ul('Latency p50 2,393 ms, p95 7,038 ms; generation 93.1% of the slowest 5%.', 'At 60,000 tokens/min: reject 556 failed, queue 475, route 0.',
                     'Cache: exact 39.9% hits and 0 wrong; semantic 0.7 66.0% and 877 wrong.', 'Alerts: no-answer rate day 18, median score day 21.', 'Cost: $204.25 a day, 62% less with routing.'),
        'extend': ul('Add retries with exponential backoff and jitter to the reject mode and measure added latency.', 'Expire cache entries when a cited document changes and measure the hit rate.'),
    },
    'scenarios': [
        {'id': 'sc-429', 'title': 'Monday 9:00, HTTP 429', 'industry': 'Utilities', 'kind': 'Capacity', 'context': 'Assistant rolled out to all staff.', 'architecture': 'All questions to one large model in one region.', 'volume': '1,900 questions in the peak hour.',
         'problem': 'A third of morning questions fail with rate-limit errors.', 'symptoms': ul('429 responses cluster at 8:30 to 10:00.', 'Daily averages far under quota.'), 'impact': 'Staff decide the assistant is unreliable.',
         'investigation': ol('Plot tokens per minute against quota.', 'Split traffic by question complexity.'), 'root_cause': 'Quota sized on daily averages; peak minute several times the average.', 'mitigation': 'Retries with backoff and a short queue.',
         'solution': 'Route simple questions to a small model, request a quota increase for the large model, add a fallback region, and plan capacity from peak minutes.',
         'steps': ol('Peak analysis.', 'Router.', 'Quota request.', 'Fallback.'),
         'code': snippet('Gateway routing and fallback rule (untested)', '''routes:
  - name: simple-questions
    match: {classifier: simple}
    model: small-model
    fallback: [large-model]
  - name: default
    model: large-model
    fallback: [large-model@second-region]
retry: {max_attempts: 3, backoff: exponential, jitter: true, on: [429, 503]}''', 'yaml', 'untested'),
         'alternatives': ul('Provisioned throughput.'), 'tradeoffs': 'Routing needs evaluation per route.', 'validation': 'Load test at forecast peak.', 'monitoring': 'Tokens per minute against quota; 429 rate.',
         'interview': '"Quotas are per minute, so I size for the busiest minute, not the day."'},
        {'id': 'sc-cache', 'title': 'The cache that mixed up pumps', 'industry': 'Manufacturing', 'kind': 'Caching', 'context': 'A semantic cache was added to cut cost.', 'architecture': 'Embedding similarity threshold 0.85.', 'volume': '30% cache hit rate.',
         'problem': 'An engineer got the torque value for a different pump.', 'symptoms': ul('Cached answer cites another equipment id.', 'Complaints grew with hit rate.'), 'impact': 'Near miss during maintenance.',
         'investigation': ol('Sample cache hits and compare entities.', 'Measure wrong-hit rate by threshold.'), 'root_cause': 'Questions differing only by identifier embed very close together.', 'mitigation': 'Disable the semantic cache.',
         'solution': 'Exact cache with normalisation; semantic hits only when identifiers and intent match; invalidate entries when cited documents change; key by permission set.',
         'steps': ol('Identifier extraction.', 'Strict match rule.', 'Invalidation on update.', 'Wrong-hit sampling.'),
         'code': snippet('Cache key with identifiers and permissions (untested)', '''import hashlib, re

def cache_key(question, groups):
    ids = sorted(set(re.findall(r"\\b[A-Z]{1,3}-\\d{2,5}\\b", question)))
    norm = " ".join(question.lower().split())
    return hashlib.sha256(f"{norm}|{','.join(ids)}|{','.join(sorted(groups))}".encode()).hexdigest()''', 'python', 'untested'),
         'alternatives': ul('Cache retrieval results only.'), 'tradeoffs': 'Lower hit rate.', 'validation': 'Wrong-hit rate on sampled hits.', 'monitoring': 'Hit rate and wrong-hit samples.',
         'interview': '"A semantic cache must never trade correctness for hit rate on identifiers."'},
        {'id': 'sc-drift', 'title': 'The new plant nobody indexed', 'industry': 'Water', 'kind': 'Drift', 'context': 'A new treatment plant joined the company.', 'architecture': 'Dashboards on average retrieval score.', 'volume': '600 questions a day.',
         'problem': 'New plant staff got "I don\'t know" for a week before anyone noticed.', 'symptoms': ul('No-answer rate up tenfold.', 'Average score barely moved.'), 'impact': 'Poor first impression at the new site.',
         'investigation': ol('Break down no-answer rate by site.', 'Check data source coverage.'), 'root_cause': 'Documents not onboarded; dashboards watched averages.', 'mitigation': 'Index the plant\'s documents.',
         'solution': 'Alert on no-answer and no-result rates by site and topic, with thresholds tuned on quiet periods; onboarding checklist includes data sources.',
         'steps': ol('Segmented metrics.', 'Alert thresholds.', 'Onboarding checklist.'),
         'code': snippet('CloudWatch alarm on no-answer rate (untested)', '''aws cloudwatch put-metric-alarm \\
  --alarm-name rag-no-answer-rate \\
  --namespace Corvane/Assistant --metric-name NoAnswerRate \\
  --dimensions Name=Site,Value=all \\
  --statistic Average --period 3600 --evaluation-periods 3 \\
  --threshold 0.02 --comparison-operator GreaterThanThreshold \\
  --alarm-actions arn:aws:sns:eu-west-2:123456789012:assistant-oncall''', 'bash', 'untested'),
         'alternatives': ul('Weekly manual review.'), 'tradeoffs': 'More alerts to tune.', 'validation': 'Replay past incidents against alerts.', 'monitoring': 'False alarm count.',
         'interview': '"Watch rates of bad outcomes by segment; averages hide new minorities."'},
    ],
    'questions': [
        Q(1, 'E', 'stages', 'Conceptual', 'Name the latency stages of a RAG request.', 'Pipeline.', 'Query embedding, retrieval, reranking, waiting for the first token, and token generation (plus any rewriting or tool calls).', 'Latency.', 'One number.', 'No stage data.', 'Trace stages.'),
        Q(2, 'E', 'tpm', 'Conceptual', 'Why size model quotas on the busiest minute?', 'Peaks.', 'Limits apply per minute; a daily average under quota can still exceed it at peak, causing rejections.', 'Capacity.', 'Daily totals.', 'Average-based sizing.', 'Peak minute.'),
        Q(3, 'E', 'cache', 'Multiple choice', 'Which cache never serves an answer to a different question?', 'Exact.', 'An exact-match cache on normalised text (with expiry on document changes).', 'Caching.', 'Semantic at 0.5.', 'Loose thresholds.', 'Exact match.', '#lab',
          options=['Exact match on normalised text', 'Semantic at similarity 0.5', 'Semantic at 0.7', 'Topic-level cache'], answer=0),
        Q(4, 'E', 'drift', 'Conceptual', 'Give three signals of retrieval drift.', 'Signals.', 'Falling retrieval scores, rising no-answer or no-result rates, and changes in topic mix or feedback.', 'Monitoring.', 'Error rate only.', 'Watching averages only.', 'Outcome rates.'),
        Q(5, 'I', 'p95', 'Scenario', 'p95 is 7 s and generation is 93% of slow requests. What do you change?', 'Generation.', 'Stream tokens, cap output length for simple questions, route to a faster model where quality allows, and trim context; retrieval tuning will not move the p95.', 'Latency.', 'Faster vector store.', 'Optimising the wrong stage.', 'Fix the dominant stage.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a nearest-rank percentile function.', 'Sort.', "import math\ndef percentile(xs, p):\n    s = sorted(xs)\n    return s[min(len(s) - 1, int(math.ceil(p / 100 * len(s))) - 1)]", 'Metrics.', 'Mean instead of percentile.', 'Off-by-one index.', 'Nearest rank.', '#lab',
          output='end-to-end latency ms: p50 2,393, p95 7,038, p99 10,545'),
        Q(7, 'I', 'queue', 'Scenario', 'Queueing still failed 475 requests. Why does a queue not fix a quota shortfall?', 'Capacity.', 'A queue only moves work in time; if demand exceeds the limit for the whole peak, the backlog grows until requests time out. Add capacity, reduce tokens or move traffic.', 'Capacity.', 'Longer queue.', 'Queue as capacity.', 'Reduce or move load.', '#lab'),
        Q(8, 'I', 'semantic', 'Debugging', 'Users report answers about the wrong pump after a cache release. What do you check?', 'Identifiers.', 'Whether semantic hits allowed different identifiers; sample hits and compare entities and intents; tighten the rule.', 'Caching.', 'Increase hit rate.', 'Trusting similarity.', 'Same id and intent.', '#lab'),
        Q(9, 'A', 'routing', 'Architecture design', 'Design model routing for simple and complex questions.', 'Classifier.', 'A cheap classifier (rules or a small model) labels complexity; simple questions go to a small model, complex ones to the large model; each route has its own evaluation set and fallback; monitor quality and cost per route.', 'Routing.', 'Route by length only.', 'No per-route evaluation.', 'Evaluated routes.', '#concepts'),
        Q(10, 'A', 'falsealarm', 'Scenario', 'Your no-answer alert fires in a month with no real change. What do you do?', 'Threshold.', 'Tune thresholds on quiet periods (4 sd instead of 3 in the lab), require persistence over several periods, and segment by site so normal variation is smaller.', 'Alerting.', 'Disable the alert.', 'Alert fatigue.', 'Tune on baselines.', '#lab'),
        Q(11, 'A', 'tracing', 'Configuration', 'What attributes should a RAG trace span carry?', 'Fields.', 'Stage timings, model and version, token counts, retrieved chunk ids and scores, cache hit, route, user group (not personal data), and error codes.', 'Observability.', 'Only latency.', 'Logging raw personal data.', 'Diagnosable traces.', '#concepts'),
        Q(12, 'A', 'cost', 'Scenario', 'Routing cut cost by 62%. What must you check before celebrating?', 'Quality.', 'That answer quality on the routed questions holds: run the evaluation suite per route and watch feedback; a cheaper wrong answer is not a saving.', 'Cost.', 'Nothing.', 'Cost without quality.', 'Evaluate routes.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design operations for Corvane\'s assistant across 20 sites.', 'Platform.', 'Gateway with routing, quotas, retries, fallback region and cost attribution; traces per stage; SLOs and error budgets; exact cache with invalidation and permission keys; drift alerts on outcome rates by site; capacity plan from peak minutes; evaluation per route in CI; weekly cost report per 1,000 questions.', 'Synthesis.', 'Dashboards only.', 'No capacity plan.', 'Measured operations.', '#concepts'),
        Q(14, 'X', 'provisioned', 'Technology selection', 'On-demand quota or provisioned throughput?', 'Load shape.', 'Provisioned throughput suits steady, predictable load and guarantees capacity at a fixed cost; on-demand suits spiky or small load. Model the peak and baseline, and combine both where needed.', 'Decision.', 'Always on-demand.', 'Ignoring idle cost.', 'Load-based.', '#concepts'),
        Q(15, 'X', 'slo', 'Open-ended', 'What SLOs would you publish for an internal assistant?', 'User view.', 'Availability (successful answers), time to first token, time to complete answer, and a quality SLO such as groundedness on sampled traffic, each with an error budget and owner.', 'Reliability.', 'Uptime only.', 'No quality SLO.', 'Latency, availability, quality.', '#concepts'),
    ],
    'mistakes': [
        M('One end-to-end latency number', 'Simple dashboard.', 'Optimising the wrong stage.', 'Trace stages.', 'None.'),
        M('Sizing quotas on daily averages', 'Easy maths.', '429s at peak.', 'Size on peak minutes.', 'Flat traffic.'),
        M('Loose semantic cache thresholds', 'Higher hit rate.', 'Wrong answers served.', 'Exact or identifier-aware caching.', 'Generic FAQs.'),
        M('Alerting on averages only', 'Stable signals.', 'Late detection of new segments.', 'Outcome rates by segment.', 'Homogeneous traffic.'),
        M('Counting cost without quality', 'Bills are visible.', 'Cheap but worse answers.', 'Evaluate per route.', 'None.')],
    'decision': {'intro': 'Which operational lever for which problem?', 'rows': [
        ('Slow answers dominated by generation', 'Streaming, output caps, faster model', 'Generation is the slow stage.'),
        ('429s at peak', 'Routing, quota increase, fallback region', 'Create or move capacity.'),
        ('Repeated identical questions', 'Exact cache with invalidation', 'Safe savings.'),
        ('New sites or topics', 'Outcome-rate alerts by segment', 'Averages react late.'),
        ('Rising bill', 'Routing and caching with per-route evaluation', 'Cost with quality.')]},
    'assessment': {
        'quiz': [
            Z('Gen', 'Share of the slowest requests\' time spent generating tokens?', ['93.1%', '5.3%', '0.5%', '50%'], 'Generation dominates.'),
            Z('Reject', 'Peak-hour failures at 60,000 tokens/min with reject?', ['556', '475', '0', '1,913'], 'Over quota.'),
            Z('Route', 'Failures when routing simple questions?', ['0', '556', '475', '11'], 'Quota freed.'),
            Z('Wrong', 'Wrong answers from a semantic cache at 0.7?', ['877', '0', '128', '1,976'], 'Identifiers look alike.'),
            Z('Alert', 'Day the no-answer alert fired?', ['18', '21', '26', '30'], 'Outcome rates react first.'),
            Z('Saving', 'Cost reduction from routing?', ['62%', '10%', '40%', '90%'], 'Small model for simple questions.')],
        'assignment': '<p>For an LLM application you know, write an operations plan: stage SLOs and traces, capacity plan from peak minutes and quotas, cache design with invalidation and permission keys, drift alerts with tuned thresholds, and a monthly cost report. Show the numbers you would collect in the first two weeks.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: SLOs and traces 3, capacity 2, caching 2, drift and cost 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Trace stages; fix the dominant one.', 'Size quotas on the busiest minute.', 'Queues smooth bursts, not shortfalls.', 'Route simple questions to smaller models, with evaluation.', 'Semantic caches must respect identifiers and intent.', 'Alert on outcome rates by segment, tuned on quiet periods.'],
        'terms': [('TPM', 'Tokens per minute quota.'), ('Time to first token', 'Wait before streaming starts.'), ('Semantic cache', 'Reuse answers of similar questions.'), ('Error budget', 'Allowed SLO misses.'), ('Drift', 'Change that lowers quality silently.')],
        'configs': [('PRICES', 'ops.py', 'Per-model token prices'), ('tpm_limit', 'ops.py rate_limited', 'Provider quota'), ('threshold', 'ops.py cache_replay', 'Semantic similarity'), ('k', 'ops.py detect', 'Alert sensitivity')],
        'practices': ['Gateway for models.', 'Per-route evaluation.', 'Cache invalidation on document change.', 'Peak-based capacity plan.'],
        'talking': ['Optimise the stage that dominates.', 'Capacity is per minute.', 'Cheaper is only better if quality holds.']},
    'references': [
        {'title': 'OpenTelemetry: semantic conventions for generative AI', 'url': 'https://opentelemetry.io/docs/specs/semconv/gen-ai/', 'version': 'current', 'note': 'Span attributes for LLM calls.'},
        {'title': 'Google SRE Book: Service Level Objectives', 'url': 'https://sre.google/sre-book/service-level-objectives/', 'version': '2016', 'note': 'SLOs and error budgets.'},
        {'title': 'Amazon Bedrock: quotas', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html', 'version': 'current', 'note': 'Tokens and requests per minute.'},
        {'title': 'AWS Builders\' Library: Timeouts, retries and backoff with jitter', 'url': 'https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/', 'version': 'current', 'note': 'Retry design.'},
        {'title': 'Amazon CloudWatch: using alarms', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html', 'version': 'current', 'note': 'Metric alarms.'}],
}
