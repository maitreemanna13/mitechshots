"""Chapter: Cost and latency optimisation for LLM features (Module 16).

Original explanations, examples and diagrams. Tested code: tools/course_code/llm_cost (Python standard library).
Prices and multipliers are illustrative; latency uses a simple model. Fenwick Advisory is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cost-latency',
    'title': 'Cost and Latency of LLM Features: Where the Tokens and Seconds Go',
    'description': 'Break LLM cost and latency into tokens, then apply context trimming, shorter outputs, prompt '
                   'caching, answer caches, batch jobs, streaming and budgets.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Claude prompt caching with streaming shown as an untested snippet.',
    'lab_minutes': 40,
    'prerequisites': ['Transformers, attention and tokens (this module).', 'Model selection and routing (this module).'],
    'objectives': [
        'Break the cost of an LLM workload into prefix, context, user text and output tokens.',
        'Apply levers in order of value: context size, output length, prompt caching, answer caching, batch.',
        'Explain why caching depends on traffic and cache lifetime.',
        'Model time to first token and total time, and use streaming for perceived latency.',
        'Set budgets with alerts and limits per team or feature.',
    ],
    'why': '<p>Fenwick Advisory\'s assistant handled 3,610 questions on a typical day. Every request sent a 4,000-token system prompt and tool list, 20 retrieved passages and the user\'s question, and the model wrote long answers. The monthly bill would pass a 2,000-unit budget on day 15.</p>'
           '<p>The lab breaks the cost into its parts: passages 41%, the fixed prefix 32%, output 25%, the user\'s own text 2%. Sending the top 4 passages instead of 20 cuts cost to 68% of baseline; concise answers to 52%; caching the fixed prefix to 23%; an exact-match answer cache to 20%. The same changes cut the p95 time to a full answer from 15.6 to 5.9 seconds. Prompt caching only pays when traffic keeps the cache warm: a quiet feature with 91 requests a day hits the cache 25% of the time and saves 2.5%.</p>',
    'roles': ['AI Application Developer', 'Data Architect', 'FinOps Practitioner', 'Platform Engineer'],
    'outcomes': ['A token cost breakdown.', 'An ordered list of cost and latency levers.', 'Budget and alert design.'],
    'concepts': {
        'simple': ul(
            '<strong>Input and output tokens</strong>: providers charge per token, and output tokens usually cost several times more.',
            '<strong>Time to first token</strong>: how long before the answer starts; grows with the input that must be processed.',
            '<strong>Prompt caching</strong>: reusing the processed form of an identical prompt prefix for a lower price and faster start.',
            '<strong>Batch API</strong>: submitting non-urgent requests for processing within hours at a discount.'),
        'intermediate': '''
<p><strong>Measure before optimising.</strong> Log input, cached and output tokens per request, by feature and team, from the usage fields the API returns. Break cost into its parts. In the lab, the user\'s own question is 2% of cost; everything else is what the application adds.</p>
<p><strong>Context first.</strong> Sending more passages rarely helps answers past a point and always costs. Better retrieval and ranking (Module 17) let you send fewer, better passages. Count tokens for your real formats (chapter 2): JSON costs more than CSV for the same rows.</p>
<p><strong>Output length.</strong> Output tokens cost more and dominate latency, since they are generated one at a time. Ask for concise answers, use structured outputs, and set a sensible maximum. In the lab, concise answers more than halve the full-answer time.</p>''',
        'advanced': '''
<p><strong>Prompt caching.</strong> Put stable content first (instructions, tool definitions, shared documents) and variable content last, so the prefix is identical across requests. Cache reads are much cheaper than normal input, but writes cost more, and caches expire after a few minutes without use. Busy features gain a lot; quiet ones may gain nothing. Longer cache lifetimes exist at a higher write price: measure the hit rate before choosing.</p>
<p><strong>Answer caching.</strong> Repeated questions can be served without a model call. Key the cache by normalised question and permission group, give answers a lifetime tied to their sources, and never share cached answers across users who see different documents. Exact-match caches are safe; similarity-based caches can return the answer to a different question.</p>
<p><strong>Batch and scheduling.</strong> Classification, tagging and summarisation of backlogs rarely need answers in seconds. Batch APIs offer a discount for results within hours.</p>''',
        'architect': '''
<p><strong>Latency budget.</strong> Split the target into retrieval, time to first token and generation. Stream answers in user-facing features so users read while the model writes. Smaller or faster models (chapter 6), lower reasoning effort and shorter outputs reduce generation time; less uncached input reduces time to first token.</p>
<p><strong>Budgets and guards.</strong> Give each feature and team a monthly budget, alert at a threshold, and degrade gracefully at the limit: shorter answers, a cheaper model, or queueing non-essential work. Rate limits protect against runaway loops (chapter 5).</p>
<p><strong>Unit economics.</strong> Report cost per resolved question or per document processed, not just total spend (Module 15). A feature that costs more but saves an hour of consultant time may be cheap.</p>''',
    },
    'diagrams': [
        {'id': 'waterfall', 'title': 'Cost levers in order',
         'caption': 'Daily cost in illustrative units after each lever (3,610 requests).',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="wf-t wf-d" class="dg">
<title id="wf-t">Cost waterfall</title>
<desc id="wf-d">Baseline 133.62 units per day; top 4 passages 90.30; concise answers 69.79; prompt caching 30.89; answer cache 26.89.</desc>
<rect class="dg-box" x="30" y="30" width="80" height="150"/><text class="dg-mut" x="35" y="25">133.6</text><text class="dg-txt" x="30" y="200">baseline</text>
<rect class="dg-box" x="150" y="79" width="80" height="101"/><text class="dg-mut" x="160" y="74">90.3</text><text class="dg-txt" x="150" y="200">top 4</text>
<rect class="dg-box" x="270" y="102" width="80" height="78"/><text class="dg-mut" x="280" y="97">69.8</text><text class="dg-txt" x="270" y="200">concise</text>
<rect class="dg-acc" x="390" y="145" width="80" height="35"/><text class="dg-mut" x="400" y="140">30.9</text><text class="dg-txt" x="390" y="200">cache</text>
<rect class="dg-acc" x="510" y="150" width="80" height="30"/><text class="dg-mut" x="520" y="145">26.9</text><text class="dg-txt" x="505" y="200">answers</text>
<line class="dg-line" x1="20" y1="180" x2="620" y2="180"/></svg>'''},
        {'id': 'latency', 'title': 'Where the seconds go',
         'caption': 'Time to first token depends on uncached input; generation time on output length.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="lt-t lt-d" class="dg">
<title id="lt-t">Latency parts</title>
<desc id="lt-d">Baseline: first token at 1.34 seconds, full answer at 10.57 seconds (p50). Optimised: first token 0.54, full answer 4.07.</desc>
<text class="dg-txt" x="20" y="45">baseline</text>
<rect class="dg-acc" x="120" y="30" width="40" height="22"/><rect class="dg-box" x="160" y="30" width="430" height="22"/>
<text class="dg-mut" x="125" y="70">first token 1.34 s; full answer 10.57 s</text>
<text class="dg-txt" x="20" y="105">optimised</text>
<rect class="dg-acc" x="120" y="90" width="16" height="22"/><rect class="dg-box" x="136" y="90" width="150" height="22"/>
<text class="dg-mut" x="300" y="106">0.54 s; 4.07 s</text></svg>'''},
    ],
    'lab': {
        'goal': 'Break down the cost and latency of a simulated assistant workload and apply levers one at a time.',
        'setup': '<p>Python 3.10 or later; standard library only. Prices and multipliers are illustrative; check your provider\'s current price list. Latency uses a simple model. Fenwick Advisory is fictional.</p>',
        'steps': [
            '<strong>Run</strong> <code>python llmcost_lab.py</code>. Which single lever saves most, and why?',
            '<strong>Change</strong> <code>PREFIX</code> to 800 tokens. How much is prompt caching worth now?',
            '<strong>Set</strong> the quiet feature\'s cache lifetime to one hour with a write multiplier of 2.0. Does it pay?',
            '<strong>Change</strong> <code>skew</code> to 0.9. How does the answer-cache hit rate move, and what risks grow with it?',
            '<strong>Add</strong> a rule to the budget guard that switches to concise answers at 80% of budget.',
        ],
        'code': [
            tested('llmcost.py: workload, cost, caches, batch, latency, budget', 'llm_cost/llmcost.py'),
            tested('llmcost_lab.py', 'llm_cost/llmcost_lab.py', 'llm_cost/llmcost_lab'),
            tested('test_llmcost.py', 'llm_cost/test_llmcost.py'),
        ],
        'verify': ul('Daily cost 133.62 -> 26.89 units.', 'Busy hit rate 99.8%; quiet feature 25.3%.', 'Batch halves the tagging job: 262.50 -> 131.25.', 'Baseline budget stops on day 15.'),
        'extend': ul('Add a cheaper model for short questions (chapter 6).', 'Model rate limits with a token bucket.'),
    },
    'scenarios': [
        {'id': 'sc-bill', 'title': 'Budget gone by mid-month', 'industry': 'Consulting', 'kind': 'Cost', 'context': 'Assistant rolled out firm-wide.', 'architecture': '20 passages, long answers, no caching.', 'volume': '3,600 requests a day.',
         'problem': 'Spend passes budget on day 15.', 'symptoms': ul('Finance alert.', 'No per-feature breakdown.'), 'impact': 'Feature paused.',
         'investigation': ol('Log tokens by part.', 'Rank levers.'), 'root_cause': 'Oversized context and outputs; repeated prefix paid in full.', 'mitigation': 'Daily cap.',
         'solution': 'Top 4 passages, concise answers, prefix caching, answer cache; budget alerts per feature.',
         'steps': ol('Measure.', 'Apply levers in order.', 'Guard.'),
         'code': snippet('Claude prompt caching with streaming (untested)', '''import anthropic

client = anthropic.Anthropic()

def answer(question, passages):
    with client.messages.stream(
        model="claude-opus-5-5",
        max_tokens=1000,
        system=[{"type": "text", "text": SYSTEM_AND_STANDARDS,          # stable prefix first
                 "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": f"{passages}\\n\\n{question}"}],   # variable content last
    ) as stream:
        for text in stream.text_stream:
            send_to_user(text)                                           # user reads while the model writes
        final = stream.get_final_message()
    log_usage(final.usage.input_tokens, final.usage.cache_read_input_tokens, final.usage.output_tokens)''', 'python', 'untested'),
         'alternatives': ul('Cheaper model for simple questions.'), 'tradeoffs': 'Engineering time.', 'validation': 'Evaluation set unchanged (chapter 8).', 'monitoring': 'Cost per request by part.',
         'interview': '"The user\'s question was 2% of the bill; the rest was what we added."'},
        {'id': 'sc-slow', 'title': 'Fifteen seconds of nothing', 'industry': 'Consulting', 'kind': 'Latency', 'context': 'Answers appear all at once.', 'architecture': 'No streaming, long outputs.', 'volume': 'Interactive.',
         'problem': 'Users think it is broken.', 'symptoms': ul('p95 15.6 s.', 'Repeat clicks.'), 'impact': 'Low adoption.',
         'investigation': ol('Split time to first token and generation.'), 'root_cause': 'Long outputs; large uncached input; no streaming.', 'mitigation': 'Spinner.',
         'solution': 'Stream; shorter answers; cache the prefix; fewer passages.',
         'steps': ol('Stream.', 'Shorten.', 'Cache.'), 'code': snippet('Latency budget', '''retrieval 0.3 s + first token 0.6 s + generation 3.5 s  ->  p95 target 5 s''', 'text', 'illustrative'),
         'alternatives': ul('Faster model for short answers.'), 'tradeoffs': 'Less detail.', 'validation': 'p95 measured.', 'monitoring': 'First token and total p95.',
         'interview': '"Perceived latency is time to first token when you stream."'},
        {'id': 'sc-batch', 'title': 'Nightly tagging on the real-time API', 'industry': 'Consulting', 'kind': 'Cost', 'context': '50,000 documents tagged nightly.', 'architecture': 'Synchronous calls.', 'volume': '50,000 a night.',
         'problem': 'Paying real-time prices for overnight work.', 'symptoms': ul('Rate-limit errors at night.'), 'impact': 'Cost and retries.',
         'investigation': ol('Check urgency.'), 'root_cause': 'Wrong API mode.', 'mitigation': 'Throttle.',
         'solution': 'Submit through a batch API; collect results by morning.',
         'steps': ol('Batch submit.', 'Poll.', 'Load results.'), 'code': snippet('Batch shape', '''requests = [{"custom_id": doc.id, "params": {...}} for doc in docs]   # submit once, collect results later''', 'python', 'illustrative'),
         'alternatives': ul('Smaller model.'), 'tradeoffs': 'Hours of delay.', 'validation': 'Same outputs.', 'monitoring': 'Batch completion time.',
         'interview': '"If nobody waits for it, batch it."'},
    ],
    'questions': [
        Q(1, 'E', 'tokens', 'Conceptual', 'Why do output tokens matter so much?', 'Price and time.', 'They usually cost several times more than input tokens and are generated one at a time, so they drive both cost and latency.', 'Foundations.', 'They are free.', 'Ignoring output.', 'Shorter outputs.'),
        Q(2, 'E', 'ttft', 'Conceptual', 'What is time to first token?', 'Start.', 'The delay before the answer starts; it grows with uncached input.', 'Latency.', 'Total time.', 'Confusing with total.', 'Two parts.'),
        Q(3, 'E', 'cache', 'Multiple choice', 'What must stay identical for prompt caching to work?', 'Prefix.', 'The prompt prefix: put stable content first and variable content last.', 'Caching.', 'The whole prompt.', 'Timestamps in the system prompt.', 'Stable prefix.', '#lab',
          options=['The prefix of the prompt', 'The user question', 'The output', 'The model temperature'], answer=0),
        Q(4, 'E', 'batch', 'Conceptual', 'When should you use a batch API?', 'Not urgent.', 'For work that can wait hours, such as nightly tagging, at a discount.', 'Cost.', 'Interactive chat.', 'Real-time for backlogs.', 'Batch it.', '#lab'),
        Q(5, 'I', 'quiet', 'Scenario', 'Why did prompt caching save only 2.5% for the quiet feature?', 'Expiry.', 'Requests are often more than five minutes apart, so the cache expires and each write costs more than normal input.', 'Caching.', 'Bug.', 'Assuming hits.', 'Measure hit rate.', '#lab'),
        Q(6, 'I', 'answercache', 'Scenario', 'What are the risks of an answer cache?', 'Staleness.', 'Stale answers after sources change, and leaks across permission groups; key by group and expire with sources.', 'Caching.', 'None.', 'Global cache.', 'Scoped and expiring.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Compute the cost of one request with a cached prefix.', 'Multipliers.', "def cost(inp, out, cached_read=0, cached_write=0, price_in=3.0, price_out=15.0):\n    plain = inp - cached_read - cached_write\n    return ((plain + cached_write * 1.25 + cached_read * 0.10) * price_in + out * price_out) / 1e6", 'Cost.', 'Ignore cache price.', 'Forgetting writes.', 'Multipliers.', '#lab',
          output='1M cached-read tokens: 0.30 units; 1M cache-write tokens: 3.75'),
        Q(8, 'I', 'coding2', 'Coding', 'Compute the prefix cache hit rate from request times and a lifetime.', 'Gaps.', "def hit_rate(times, ttl=300):\n    hits = sum(1 for a, b in zip(times, times[1:]) if b - a <= ttl)\n    return hits / len(times)", 'Caching.', 'Assume 100%.', 'Ignoring gaps.', 'Gaps.', '#lab',
          output='busy: 99.8%; quiet feature: 25.3%'),
        Q(9, 'A', 'order', 'Scenario', 'In what order would you apply cost levers?', 'Value.', 'Measure; cut context; shorten outputs; cache the prefix; cache repeated answers; batch non-urgent work; then consider cheaper models, always checking quality on the evaluation set.', 'Optimisation.', 'Cheaper model first.', 'Quality regressions.', 'Measured order.', '#lab'),
        Q(10, 'A', 'stream', 'Scenario', 'p95 full answer is 15 seconds. What do you change?', 'Parts.', 'Stream for perceived latency; shorten outputs; reduce uncached input; consider a faster model for simple questions.', 'Latency.', 'Bigger servers.', 'One fix.', 'Split the time.', '#lab'),
        Q(11, 'A', 'budget', 'Scenario', 'What should happen when a feature hits its budget?', 'Degrade.', 'Alert at a threshold; at the limit, degrade gracefully: shorter answers, cheaper model, or queue non-essential work; never fail silently.', 'Governance.', 'Hard stop for all.', 'Surprise outages.', 'Graceful.', '#lab'),
        Q(12, 'A', 'quality', 'Scenario', 'How do you make sure cost cuts do not hurt quality?', 'Evaluate.', 'Run the evaluation set (chapter 8) on each lever and gate on quality as well as cost.', 'Quality.', 'Trust it.', 'Cutting blind.', 'Gate both.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design cost and latency controls for Fenwick\'s assistant.', 'Components.', 'Token logging by part; top-k context; concise structured outputs; cached prefix; scoped answer cache; streaming; batch for back-office; per-feature budgets and alerts; evaluation gate.', 'Synthesis.', 'Bigger budget.', 'No measurement.', 'End to end.', '#concepts'),
        Q(14, 'X', 'unit', 'Open-ended', 'How would you report LLM cost to leadership?', 'Units.', 'Cost per resolved question or document, trend by feature, against value delivered, with forecasts and budgets.', 'FinOps.', 'Total only.', 'No context.', 'Unit economics.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Self-host or API for a high-volume workload?', 'Utilisation.', 'Self-hosting pays with steady high utilisation, data constraints and skills; APIs suit variable load and top quality. Compare cost per correct answer (chapter 6).', 'Decision.', 'Always self-host.', 'Ignoring operations.', 'Measured.', '#concepts'),
    ],
    'mistakes': [
        M('Stuffing context', 'Feels safer.', 'Cost and latency without better answers.', 'Top-k with good ranking.', 'Very hard questions.'),
        M('Variable content at the start of the prompt', 'Natural order.', 'Cache never hits.', 'Stable first, variable last.', 'None.'),
        M('No streaming', 'Simpler.', 'Long waits.', 'Stream user-facing answers.', 'Batch jobs.'),
        M('No per-feature budgets', 'Shared account.', 'Surprise bills.', 'Budgets and alerts.', 'Prototypes.')],
    'decision': {'intro': 'Which lever for which symptom?', 'rows': [
        ('Large input cost', 'Fewer passages, prefix caching', 'Input tokens.'),
        ('Large output cost, slow answers', 'Concise outputs, streaming', 'Output tokens.'),
        ('Overnight backlog', 'Batch API', 'Discount.'),
        ('Repeated questions', 'Scoped answer cache', 'No model call.')]},
    'assessment': {
        'quiz': [
            Z('Mix', 'Largest share of baseline cost?', ['Passages', 'User text', 'Output', 'Prefix'], '41%.'),
            Z('All', 'Cost after all levers (% of baseline)?', ['20%', '52%', '68%', '23%'], '26.89 of 133.62.'),
            Z('Quiet', 'Quiet feature hit rate at 300 s?', ['25.3%', '99.8%', '0%', '96.7%'], 'Sparse traffic.'),
            Z('Batch', 'Batch cost of the tagging job?', ['131.25', '262.50', '26.89', '65.6'], 'Half.'),
            Z('p95', 'p95 full answer after levers?', ['5.94 s', '15.57 s', '0.63 s', '10.14 s'], 'Concise and cached.'),
            Z('Budget', 'Baseline stops on which day?', ['15', '12', '22', 'Never'], '2,000 units.')],
        'assignment': '<p>For an LLM feature you know, estimate its token mix, list the levers in the order you would apply them, set a latency budget and design budget alerts.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: token mix 3, levers 3, latency 2, budgets 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Measure tokens by part.', 'Cut context first.', 'Output tokens cost and wait most.', 'Caching needs a stable prefix and traffic.', 'Scope answer caches by permission.', 'Batch what can wait.', 'Stream user-facing answers.'],
        'terms': [('Time to first token', 'Delay before output starts.'), ('Prompt caching', 'Reuse of a processed prefix.'), ('Cache write', 'First use, priced higher.'), ('Batch API', 'Discounted asynchronous processing.'), ('Budget guard', 'Alerts and limits on spend.')],
        'configs': [('PRICE', 'llmcost.py', 'Illustrative prices'), ('CACHE_TTL_S', 'llmcost.py', 'Cache lifetime'), ('PREFIX', 'llmcost.py', 'Stable prefix size'), ('budget_guard', 'llmcost.py', 'Alerts and stop')],
        'practices': ['Log usage fields per request.', 'Report cost per outcome.', 'Gate cost changes on quality.', 'Review cache hit rates.'],
        'talking': ['The question is 2% of the bill.', 'Cache hits need traffic.', 'Stream, then shorten.']},
    'references': [
        {'title': 'Claude API: prompt caching', 'url': 'https://platform.claude.com/docs/en/build-with-claude/prompt-caching', 'version': 'current', 'note': 'Prefix order, lifetimes, pricing.'},
        {'title': 'Claude API: batch processing', 'url': 'https://platform.claude.com/docs/en/build-with-claude/batch-processing', 'version': 'current', 'note': 'Asynchronous discounted requests.'},
        {'title': 'Claude API: streaming messages', 'url': 'https://platform.claude.com/docs/en/build-with-claude/streaming', 'version': 'current', 'note': 'Streaming responses.'},
        {'title': 'Claude API: token counting', 'url': 'https://platform.claude.com/docs/en/build-with-claude/token-counting', 'version': 'current', 'note': 'Counting before sending.'},
        {'title': 'Claude API: pricing', 'url': 'https://platform.claude.com/docs/en/about-claude/pricing', 'version': 'current', 'note': 'Current prices and multipliers.'}],
}
