"""Chapter: Deploying agents and controlling cost (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/agent_cost (Python standard library).
Prices in the lab are illustrative units, not vendor list prices. Deployment examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'agent-deployment-cost',
    'title': 'Deploying Agents: Cost, Capacity and Runtime Controls',
    'description': 'Model an agent service\'s monthly cost and peak capacity, then cut cost 79% with caching, '
                   'routing, budgets and batch.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Illustrative prices; substitute your provider\'s current rates.',
    'lab_minutes': 35,
    'prerequisites': ['Agent evaluation (previous chapter).', 'FinOps basics (Module 19 goes deeper).'],
    'objectives': [
        'Build a cost model for an agent from calls per task, tokens per call and prices.',
        'Quantify prompt caching, model routing with escalation, run budgets and batch processing.',
        'Size concurrency from arrival rate and run time, watching tail latency.',
        'Choose a deployment shape: synchronous API, queue workers, scheduled batch or managed agent runtime.',
        'Set runtime controls: budgets, timeouts, rate limits, kill switches and cost attribution.',
    ],
    'why': '<p>An agent that costs a few cents in a demo can cost thousands a month in production. Each task makes several model calls, each call re-sends the system prompt, tool definitions and growing conversation, and a small share of runaway runs can dominate the bill. Cost and capacity are design properties, set by how the agent is built and deployed.</p>'
           '<p>The lab models 10,000 tasks a month for Corvane Engineering\'s data agent at illustrative prices. Running everything on a large model without caching costs 2,712 units a month. Runaway loops are 2% of tasks but 27% of the bill. Caching the 6,000-token prefix saves 39%. Routing easy tasks to a small model, with 844 escalations back to the large one, reaches 65% savings. A 16-call budget and batch for non-urgent tasks reach 79%, with success unchanged at 98.1%. At peak, two workers let the queue grow without bound, three leave a 111-second p95 wait, and four bring it to 29 seconds.</p>',
    'roles': ['Platform Engineer', 'Data Architect', 'AI Application Developer', 'FinOps Practitioner'],
    'outcomes': ['A per-task cost model.', 'A savings plan with measured levers.', 'A capacity estimate.'],
    'concepts': {
        'simple': ul(
            '<strong>Cost per task</strong>: sum over model calls of input tokens times input price plus output tokens times output price.',
            '<strong>Prompt caching</strong>: re-using a stable prefix (system prompt, tool definitions) across calls at a reduced price.',
            '<strong>Model routing</strong>: sending easy tasks to a smaller, cheaper model and escalating when it fails.',
            '<strong>Run budget</strong>: a cap on calls, tokens, time or money per run.',
            '<strong>Concurrency</strong>: how many runs execute at once; too few and queues grow.'),
        'intermediate': '''
<p><strong>Where tokens go.</strong> Every call pays for the prefix and the conversation so far. With a 6,000-token prefix and 4 to 8 calls per task, the prefix is most of the input. Caching it is the first lever: 39% saved in the lab with no change in behaviour. Keep the prefix byte-identical across calls (no timestamps, stable tool order) or the cache misses.</p>
<p><strong>Tail cost.</strong> Runaway loops (an agent calling tools 40 times) were 2% of tasks and 27% of cost. A budget of 16 calls cut them without affecting success, because those runs failed anyway. Budgets also protect against bugs and adversarial inputs.</p>
<p><strong>Routing economics.</strong> Routing pays when the small model usually succeeds. In the lab, a 12% failure rate on easy tasks gave 945 units; at 80%, escalations made routing barely cheaper than no routing (1,580 versus 1,660). Measure the small model on your easy tasks before routing.</p>''',
        'advanced': '''
<p><strong>Deployment shapes.</strong> Interactive assistants need synchronous APIs with streaming and tight latency. Background agents (triage, backfills, reports) fit queue workers with retries and dead-letter queues. Nightly or non-urgent work fits batch interfaces, often discounted. Long-running agents need durable state (checkpoints) so restarts resume.</p>
<p><strong>Capacity.</strong> Required workers ≈ arrival rate × average run time, plus headroom for variance. At 3.2 tasks a minute and about 48 seconds each, 2.6 workers are busy on average; 2 cannot keep up, 3 work with a long tail, 4 give a short tail. Provider rate limits (requests and tokens per minute) are part of capacity too.</p>
<p><strong>Attribution.</strong> Tag every call with agent, version, task type, team and user group, so cost per task, per success and per team can be reported and charged back.</p>''',
        'architect': '''
<p><strong>Unit economics.</strong> Report cost per successful task, not per call. Compare with the human or batch alternative. Set budgets per task type from measured distributions, and alert on cost per success, not just total spend.</p>
<p><strong>Runtime controls.</strong> Per-run budgets and timeouts, per-tenant rate limits, global spend caps with alerts, a kill switch per agent, and graceful degradation (fall back to smaller models or queue work) when limits are reached.</p>
<p><strong>Change management.</strong> Model upgrades, prompt changes and new tools change cost. Run the evaluation suite with cost metrics before release, and canary cost as well as quality.</p>''',
    },
    'diagrams': [
        {'id': 'levers', 'title': 'Monthly cost by lever',
         'caption': '10,000 tasks, illustrative prices.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="dc-t dc-d" class="dg">
<title id="dc-t">Cost levers</title>
<desc id="dc-d">Monthly cost: baseline 2,712; with prompt caching 1,660; plus routing 945; plus a 16-call budget 709; plus batch for non-urgent tasks 563, a 79% reduction.</desc>
<text class="dg-txt" x="10" y="28">baseline</text><rect class="dg-box" x="190" y="16" width="380" height="16"/><text class="dg-mut" x="580" y="28">2,712</text>
<text class="dg-txt" x="10" y="60">+ caching</text><rect class="dg-box" x="190" y="48" width="232" height="16"/><text class="dg-mut" x="432" y="60">1,660</text>
<text class="dg-txt" x="10" y="92">+ routing</text><rect class="dg-box" x="190" y="80" width="132" height="16"/><text class="dg-mut" x="332" y="92">945</text>
<text class="dg-txt" x="10" y="124">+ budget</text><rect class="dg-box" x="190" y="112" width="99" height="16"/><text class="dg-mut" x="299" y="124">709</text>
<text class="dg-txt" x="10" y="156">+ batch</text><rect class="dg-acc" x="190" y="144" width="79" height="16"/><text class="dg-mut" x="279" y="156">563 (-79%)</text></svg>'''},
        {'id': 'deploy', 'title': 'Deployment shapes',
         'caption': 'Match the runtime to latency needs.',
         'svg': '''<svg viewBox="0 0 680 140" role="img" aria-labelledby="ds-t ds-d" class="dg">
<title id="ds-t">Agent deployment shapes</title>
<desc id="ds-d">Three shapes behind a shared gateway for budgets, rate limits and cost tags: a synchronous API for interactive use, queue workers for background tasks with checkpoints, and scheduled batch for non-urgent work at lower prices.</desc>
<rect class="dg-acc" x="10" y="10" width="660" height="34"/><text class="dg-txt" x="20" y="32">gateway: budgets, rate limits, cost tags, kill switch</text>
<rect class="dg-box" x="10" y="65" width="210" height="60"/><text class="dg-txt" x="20" y="88">sync API</text><text class="dg-mut" x="20" y="108">interactive, streaming</text>
<rect class="dg-box" x="235" y="65" width="210" height="60"/><text class="dg-txt" x="245" y="88">queue workers</text><text class="dg-mut" x="245" y="108">background, checkpoints</text>
<rect class="dg-box" x="460" y="65" width="210" height="60"/><text class="dg-txt" x="470" y="88">scheduled batch</text><text class="dg-mut" x="470" y="108">non-urgent, discounted</text></svg>'''},
    ],
    'lab': {
        'goal': 'Model the monthly cost of an agent service, apply caching, routing, budgets and batch, test routing sensitivity, and size peak concurrency.',
        'setup': '<p>Python 3.10 or later, standard library only. Prices are illustrative units per million tokens. Each task has a number of calls (more for hard tasks, 40 for runaway loops); each call sends a 6,000-token prefix, 900 tokens per prior step and returns 250 tokens. The first call writes the cache at full price. The queue simulation uses random arrivals and run times.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cost_lab.py</code>. Which lever would you deploy first, and what must be true for it to work?',
            '<strong>Put</strong> a timestamp in the prefix (no caching after the first call of each task) and re-run.',
            '<strong>Set</strong> the budget to 8 calls. What happens to success for hard tasks?',
            '<strong>Double</strong> the peak arrival rate and find the smallest worker count with p95 under 60 seconds.',
        ],
        'code': [
            tested('agentcost.py: cost and capacity model', 'agent_cost/agentcost.py'),
            tested('cost_lab.py', 'agent_cost/cost_lab.py', 'agent_cost/cost_lab'),
            tested('test_agentcost.py', 'agent_cost/test_agentcost.py'),
            snippet('Run budget and cost tags in an agent loop (untested)', '''budget = Budget(max_calls=16, max_tokens=150_000, max_seconds=300)
for step in range(budget.max_calls):
    reply = model.call(messages, tools=TOOLS,
                       metadata={"agent": "dq-agent", "version": VERSION, "task_type": task.kind, "team": task.team})
    budget.charge(reply.usage)
    if budget.exceeded():
        return stop_with_partial(messages, reason=budget.reason())
    if reply.is_final:
        return reply''', 'python', 'untested'),
        ],
        'verify': ul('Baseline 2,712; loops 2% of tasks and 27% of cost.', 'Caching -39%; routing -65% with 844 escalations.',
                     'Budget and batch: 563, -79%, success 98.1%.', 'Workers: 3 give p95 111 s, 4 give 29 s.'),
        'extend': ul('Add cost per successful task by task type.', 'Model a provider rate limit in tokens per minute and find the binding constraint.'),
    },
    'scenarios': [
        {'id': 'sc-bill', 'title': 'The bill that tripled', 'industry': 'Retail', 'kind': 'Runaway cost', 'context': 'An analytics agent launched to 2,000 users.', 'architecture': 'Synchronous agent, no budgets.', 'volume': '50,000 tasks a month.',
         'problem': 'Spend tripled in two weeks.', 'symptoms': ul('A few users with 50-step runs.', 'Long tool outputs pasted into context.'), 'impact': 'Budget exceeded.',
         'investigation': ol('Cost by task and user.', 'Step distribution.'), 'root_cause': 'No run budgets; tail runs dominated.', 'mitigation': 'Per-user limits.',
         'solution': 'Run budgets from measured distributions, trimmed tool outputs, prompt caching, cost tags and alerts on cost per success.',
         'steps': ol('Measure distribution.', 'Budgets.', 'Trim outputs.', 'Alerts.'),
         'code': snippet('Cost per success by agent version (untested)', '''SELECT agent_version, task_type,
       SUM(cost) / NULLIF(SUM(CASE WHEN success THEN 1 ELSE 0 END), 0) AS cost_per_success,
       PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY calls) AS p99_calls
FROM agent_runs WHERE started_at > current_date - 7
GROUP BY agent_version, task_type''', 'sql', 'untested'),
         'alternatives': ul('Hard spend cap only.'), 'tradeoffs': 'Some long legit runs stop.', 'validation': 'Success unchanged.', 'monitoring': 'Cost per success.',
         'interview': '"The tail sets the bill; budget the tail."'},
        {'id': 'sc-cache', 'title': 'Caching that never hit', 'industry': 'Media', 'kind': 'Caching', 'context': 'Prompt caching was enabled but savings were near zero.', 'architecture': 'System prompt with current time.', 'volume': 'High.',
         'problem': 'Cache reads near zero.', 'symptoms': ul('Every call writes cache.', 'Prefix differs per call.'), 'impact': 'Missed savings.',
         'investigation': ol('Diff prefixes.', 'Check usage fields.'), 'root_cause': 'Timestamp and unsorted tool list in the prefix.', 'mitigation': 'None.',
         'solution': 'Stable prefix: fixed tool order, no timestamps; volatile data after the cached part; verify with cache read counters.',
         'steps': ol('Stabilise.', 'Verify.', 'Monitor.'),
         'code': snippet('Stable prefix ordering (untested)', '''prefix = SYSTEM_PROMPT + render_tools(sorted(TOOLS, key=lambda t: t.name))
messages = [{"role": "user", "content": f"Now: {now_iso()}\\n{task.text}"}]   # volatile content after the prefix''', 'python', 'untested'),
         'alternatives': ul('Smaller prefix.'), 'tradeoffs': 'None.', 'validation': 'Cache read share.', 'monitoring': 'Cache hit rate.',
         'interview': '"One byte of change invalidates the cache."'},
        {'id': 'sc-peak', 'title': 'Monday morning queue', 'industry': 'Utilities', 'kind': 'Capacity', 'context': 'Incident triage agent with fixed workers.', 'architecture': 'Two queue workers.', 'volume': 'Peaks of 3 to 4 tasks a minute.',
         'problem': 'Triage results arrived an hour late at peak.', 'symptoms': ul('Queue length grows all morning.', 'Workers always busy.'), 'impact': 'Slow incident response.',
         'investigation': ol('Arrival rate and run time.', 'Utilisation.'), 'root_cause': 'Capacity below peak load.', 'mitigation': 'Manual triage.',
         'solution': 'Autoscale workers on queue depth with a minimum for peak hours; priority queue for incidents; budget to cap run time.',
         'steps': ol('Measure.', 'Autoscale.', 'Priorities.'),
         'code': snippet('Autoscaling rule (untested)', '''scaling:
  metric: queue_depth
  target_per_worker: 2
  min_workers: 4          # peak hours 07:00-10:00
  max_workers: 12''', 'yaml', 'untested'),
         'alternatives': ul('Shed low-priority work.'), 'tradeoffs': 'Higher idle cost.', 'validation': 'p95 wait under target.', 'monitoring': 'Queue depth and wait.',
         'interview': '"Capacity is arrival rate times run time, plus room for the tail."'},
    ],
    'questions': [
        Q(1, 'E', 'cost', 'Conceptual', 'How is the cost of one agent task computed?', 'Sum.', 'Sum over calls of input tokens × input price plus output tokens × output price, with cached tokens at the cached price.', 'Foundations.', 'Per task flat fee.', 'Ignoring repeated prefixes.', 'Per call sum.'),
        Q(2, 'E', 'cache', 'Conceptual', 'Why does prompt caching help agents in particular?', 'Repeats.', 'Every call re-sends the same system prompt and tool definitions; caching makes the repeats cheap.', 'Levers.', 'It speeds tools.', 'Volatile prefixes.', 'Stable prefix.'),
        Q(3, 'E', 'tail', 'Multiple choice', 'Runaway loops were 2% of tasks. What share of cost?', 'Tail.', 'About 27%.', 'Cost.', '2%.', 'Ignoring the tail.', 'Budget it.', '#lab',
          options=['About 27%', '2%', '50%', '79%'], answer=0),
        Q(4, 'E', 'shapes', 'Conceptual', 'Name three deployment shapes for agents.', 'Latency.', 'Synchronous API, queue workers, scheduled batch.', 'Deployment.', 'Only APIs.', 'One shape for all.', 'Match latency.'),
        Q(5, 'I', 'route', 'Scenario', 'When does routing to a small model stop paying?', 'Failure rate.', 'When it fails often enough that escalation costs approach running the large model directly (80% failure in the lab nearly erased savings).', 'Routing.', 'Never.', 'Routing without measurement.', 'Measure first.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the cost of one call with a cached prefix.', 'Prices.', "def call_cost(prefix, convo, out, p, cached):\n    prefix_price = p['cached_in'] if cached else p['in']\n    return (prefix * prefix_price + convo * p['in'] + out * p['out']) / 1e6", 'Cost model.', 'Ignore output price.', 'Same price for cached tokens.', 'Three parts.', '#lab',
          output='+ prompt caching of the 6,000-token prefix: 1,660 a month (-39%)'),
        Q(7, 'I', 'capacity', 'Scenario', '3.2 tasks a minute, 48 seconds each. How many workers?', 'Utilisation.', 'About 2.6 busy on average; 3 is the minimum with a long tail, 4 for a short p95.', 'Capacity.', '2.', 'Average only.', 'Headroom.', '#lab'),
        Q(8, 'I', 'budget', 'Conceptual', 'How should run budgets be set?', 'Distribution.', 'From measured calls per task type, above the normal tail, with partial results returned when hit.', 'Controls.', 'Round numbers.', 'Too-low budgets.', 'Measured.'),
        Q(9, 'A', 'attrib', 'Architecture design', 'How do you attribute agent cost to teams?', 'Tags.', 'Tag every call with agent, version, task type, team and user group; aggregate in a cost table; report cost per success.', 'FinOps.', 'Split evenly.', 'Untagged calls.', 'Tags.', '#concepts'),
        Q(10, 'A', 'batch', 'Technology selection', 'Which agent tasks suit batch processing?', 'Urgency.', 'Non-urgent tasks with no user waiting: nightly reports, backfill planning, bulk classification.', 'Deployment.', 'Incidents.', 'Batching urgent work.', 'Non-urgent.', '#concepts'),
        Q(11, 'A', 'killswitch', 'Configuration', 'What runtime controls should every production agent have?', 'Controls.', 'Per-run budgets and timeouts, per-tenant rate limits, spend alerts and caps, a kill switch, and graceful degradation.', 'Operations.', 'None.', 'Unlimited runs.', 'Control set.', '#concepts'),
        Q(12, 'A', 'upgrade', 'Scenario', 'A model upgrade improves quality but raises cost 40%. How do you decide?', 'Per success.', 'Compare cost per successful task and business value; try caching, routing or budgets with the new model; canary on cost and quality.', 'Trade-offs.', 'Always upgrade.', 'Cost per call only.', 'Unit economics.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the runtime platform for 15 production agents.', 'Platform.', 'Gateway with budgets, rate limits, cost tags and kill switch; deployment shapes per agent; caching standards; routing with measured escalation; autoscaling queues; cost dashboards per success; release gates with cost metrics.', 'Synthesis.', 'Each team runs its own.', 'No controls.', 'Shared runtime.', '#concepts'),
        Q(14, 'X', 'exec', 'Scenario', 'Finance asks for the agent\'s monthly cost next year at 5x volume.', 'Model.', 'Use the per-task model with measured call distributions, cache and routing rates, and planned levers; give a range and the assumptions; track actuals monthly.', 'Communication.', 'Multiply today by 5.', 'No assumptions.', 'Modelled forecast.', '#lab'),
        Q(15, 'X', 'quality', 'Open-ended', 'How do you cut cost without cutting quality?', 'Order.', 'Free levers first (caching, trimming, budgets on failing tails), then routing and batch measured against the eval suite, with cost per success as the metric.', 'Strategy.', 'Smaller model everywhere.', 'Cutting blindly.', 'Measured levers.', '#concepts'),
    ],
    'mistakes': [
        M('No run budgets', 'Runs usually finish.', 'Tail cost dominates.', 'Budgets from distributions.', 'Tiny volumes.'),
        M('Volatile content in the prefix', 'Convenient.', 'Cache never hits.', 'Stable prefix, volatile last.', 'None.'),
        M('Routing without measurement', 'Cheaper on paper.', 'Escalations erase savings.', 'Measure small-model success.', 'Clearly trivial tasks.'),
        M('Sizing for average load', 'Average looks fine.', 'Long peak waits.', 'Headroom for peaks.', 'Batch work.'),
        M('Cost per call metrics', 'Easy to see.', 'Misleading.', 'Cost per success.', 'None.')],
    'decision': {'intro': 'Which cost lever when?', 'rows': [
        ('Repeated system prompt and tools', 'Prompt caching', 'Large saving, no behaviour change.'),
        ('Many easy tasks', 'Routing with escalation', 'If the small model mostly succeeds.'),
        ('Long-tail runs', 'Run budgets', 'Caps runaway cost.'),
        ('Non-urgent work', 'Batch', 'Lower prices.'),
        ('Peak latency targets', 'Autoscaled workers with headroom', 'Short tail waits.')]},
    'assessment': {
        'quiz': [
            Z('Base', 'Baseline monthly cost?', ['2,712', '1,660', '945', '563'], 'Large model, no cache.'),
            Z('Cache', 'Saving from caching?', ['39%', '65%', '79%', '10%'], 'Prefix.'),
            Z('Esc', 'Escalations to the large model?', ['844', '187', '0', '7,038'], 'Small failures.'),
            Z('All', 'Cost with all levers?', ['563', '709', '945', '2,712'], '-79%.'),
            Z('Succ', 'Success rate after budgets?', ['98.1%', '90%', '79%', '100%'], 'Loops failed anyway.'),
            Z('Work', 'p95 wait with 4 workers?', ['29 s', '111 s', '0 s', '7,044 s'], 'Headroom.')],
        'assignment': '<p>Build a cost model for an agent you run or plan: tasks per month by type, calls per task, tokens per call, prices, and the effect of caching, routing, budgets and batch. Add a peak capacity estimate and the runtime controls you will deploy.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model 3, levers 3, capacity 2, controls 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Every call re-sends the prefix.', 'Cache the stable prefix.', 'Budget the tail.', 'Route only with measured success.', 'Batch the non-urgent.', 'Capacity = arrival × run time + headroom.'],
        'terms': [('Prefix', 'Stable system and tool tokens.'), ('Escalation', 'Retry on a larger model.'), ('Run budget', 'Cap per run.'), ('Cost per success', 'Spend over successful tasks.'), ('p95 wait', 'Tail queue time.')],
        'configs': [('PRICES', 'agentcost.py', 'Illustrative prices'), ('PREFIX', 'agentcost.py', 'Cached tokens'), ('budget', 'scenario', 'Calls per run'), ('small_fail', 'scenario', 'Routing failure rate')],
        'practices': ['Cost tags on every call.', 'Cache hit monitoring.', 'Cost metrics in release gates.', 'Kill switch per agent.'],
        'talking': ['The tail sets the bill.', 'One byte breaks the cache.', 'Report cost per success.']},
    'references': [
        {'title': 'Anthropic documentation: prompt caching', 'url': 'https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching', 'version': 'current', 'note': 'Cached prefixes and pricing behaviour.'},
        {'title': 'Anthropic documentation: Message Batches', 'url': 'https://docs.anthropic.com/en/docs/build-with-claude/batch-processing', 'version': 'current', 'note': 'Asynchronous batch processing.'},
        {'title': 'FinOps Foundation: FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Cost allocation and unit economics.'},
        {'title': 'Chen et al.: FrugalGPT', 'url': 'https://arxiv.org/abs/2305.05176', 'version': '2023', 'note': 'Model cascades and routing for cost.'}],
}
