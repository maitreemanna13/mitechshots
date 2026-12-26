"""Cost and latency of an LLM workload, simulated with the standard library.

Prices are illustrative units per million tokens and the multipliers for cache writes, cache reads and batch jobs
are of the kind some providers publish; check your provider's current price list before using any number.
Latency uses a simple model: time to first token grows with uncached input, then output streams at a fixed rate.
Fenwick Advisory is fictional.
"""
import math
import random
import re
from collections import Counter

PRICE = {'input': 3.0, 'output': 15.0}             # units per million tokens (illustrative)
CACHE_WRITE, CACHE_READ, BATCH = 1.25, 0.10, 0.50   # multipliers on the input price; batch on everything
CACHE_TTL_S = 300                                   # cached prefix expires 5 minutes after its last use


# ---------------------------------------------------------------- workload

def assistant_requests(seed=5, busy_rate=0.12, quiet_rate=0.012, distinct=50_000, skew=0.7):
    """One working day (08:00-20:00) of Fenwick's interactive assistant: arrival time, question, token counts."""
    r = random.Random(seed)
    weights = [1 / (i + 1) ** skew for i in range(distinct)]   # a few questions are asked often, most once
    out, t = [], 8 * 3600.0
    while True:
        hour = t / 3600
        t += r.expovariate(busy_rate if 9 <= hour < 17 else quiet_rate)   # requests per second
        if t >= 20 * 3600:
            break
        out.append({
            't': t,
            'question': f'question {r.choices(range(distinct), weights)[0]}',
            'user_tokens': r.randint(80, 400),
            'verbose_output': max(80, int(r.gauss(620, 180))),
            'concise_output': max(40, int(r.gauss(240, 60))),
            'group': r.choice(['consultants', 'partners']),
        })
    return out


PREFIX = 4000                   # system prompt and tool definitions, identical on every request
PASSAGES_ALL, PASSAGE_TOKENS = 20, 250
PASSAGES_TOP = 4


def cost(input_tokens, output_tokens, cached_read=0, cached_write=0, batch=False):
    plain = input_tokens - cached_read - cached_write
    c = (plain + cached_write * CACHE_WRITE + cached_read * CACHE_READ) * PRICE['input'] + output_tokens * PRICE['output']
    return c / 1e6 * (BATCH if batch else 1.0)


def cache_hits(requests, ttl=CACHE_TTL_S):
    """Each request reads the cached prefix if the previous use was within the TTL; otherwise it writes it again."""
    hits, last = [], None
    for q in requests:
        hit = last is not None and q['t'] - last <= ttl
        hits.append(hit)
        last = q['t']
    return hits


def normalise(text):
    return re.sub(r'\s+', ' ', text.lower()).strip()


def response_cache_hits(requests):
    """Exact-match answer cache keyed by normalised question and permission group, cleared daily."""
    seen, hits = set(), []
    for q in requests:
        key = (normalise(q['question']), q['group'])
        hits.append(key in seen)
        seen.add(key)
    return hits


def day_cost(requests, *, top_passages=False, concise=False, prompt_cache=False, answer_cache=False):
    passages = (PASSAGES_TOP if top_passages else PASSAGES_ALL) * PASSAGE_TOKENS
    prefix_hits = cache_hits(requests) if prompt_cache else [False] * len(requests)
    answer_hits = response_cache_hits(requests) if answer_cache else [False] * len(requests)
    total, calls = 0.0, 0
    for q, ph, ah in zip(requests, prefix_hits, answer_hits):
        if ah:
            continue                                            # served from the answer cache: no model call
        calls += 1
        inp = PREFIX + passages + q['user_tokens']
        out = q['concise_output'] if concise else q['verbose_output']
        if prompt_cache:
            total += cost(inp, out, cached_read=PREFIX if ph else 0, cached_write=0 if ph else PREFIX)
        else:
            total += cost(inp, out)
    return total, calls


def waterfall(requests):
    steps = [
        ('baseline: 20 passages, verbose answers', {}),
        ('+ top 4 passages instead of 20', {'top_passages': True}),
        ('+ concise answers (instruction and max tokens)', {'top_passages': True, 'concise': True}),
        ('+ prompt caching of the 4,000-token prefix', {'top_passages': True, 'concise': True, 'prompt_cache': True}),
        ('+ answer cache for repeated questions', {'top_passages': True, 'concise': True, 'prompt_cache': True, 'answer_cache': True}),
    ]
    return [(label, *day_cost(requests, **kw)) for label, kw in steps]


def tagging_job(docs=50_000, input_tokens=1500, output_tokens=50):
    """A nightly document tagging job: same work, real-time API against a batch API."""
    realtime = docs * cost(input_tokens, output_tokens)
    batch = docs * cost(input_tokens, output_tokens, batch=True)
    return realtime, batch


# ---------------------------------------------------------------- latency

def latency(input_tokens, output_tokens, cached_tokens=0, r=None, prefill_tps=10_000, output_tps=70):
    """Return (time to first token, total time) in seconds for one request."""
    jitter = r.uniform(0.85, 1.25) if r else 1.0
    ttft = (0.35 + (input_tokens - cached_tokens) / prefill_tps + cached_tokens / (prefill_tps * 10)) * jitter
    return ttft, ttft + output_tokens / (output_tps / jitter)


def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, math.ceil(p / 100 * len(s)) - 1)]


def latency_profile(requests, *, top_passages=False, concise=False, prompt_cache=False, seed=2):
    r = random.Random(seed)
    passages = (PASSAGES_TOP if top_passages else PASSAGES_ALL) * PASSAGE_TOKENS
    hits = cache_hits(requests) if prompt_cache else [False] * len(requests)
    ttfts, totals = [], []
    for q, hit in zip(requests, hits):
        inp = PREFIX + passages + q['user_tokens']
        out = q['concise_output'] if concise else q['verbose_output']
        a, b = latency(inp, out, cached_tokens=PREFIX if hit else 0, r=r)
        ttfts.append(a)
        totals.append(b)
    return {'p50 first token': pct(ttfts, 50), 'p95 first token': pct(ttfts, 95),
            'p50 full answer': pct(totals, 50), 'p95 full answer': pct(totals, 95)}


# ---------------------------------------------------------------- budget guard

def budget_guard(daily_costs, monthly_budget, alert_at=0.8):
    """Walk through the month: alert at 80% of budget, stop non-essential use at 100%."""
    spent, events = 0.0, []
    for day, c in enumerate(daily_costs, start=1):
        spent += c
        if spent >= monthly_budget and not any(e[1] == 'stop' for e in events):
            events.append((day, 'stop', round(spent, 2)))
        elif spent >= alert_at * monthly_budget and not events:
            events.append((day, 'alert', round(spent, 2)))
    return spent, events


def token_mix(requests):
    """Share of baseline cost from the prefix, passages, the user's text and the output."""
    parts = Counter()
    for q in requests:
        parts['prefix'] += PREFIX * PRICE['input']
        parts['passages'] += PASSAGES_ALL * PASSAGE_TOKENS * PRICE['input']
        parts['user text'] += q['user_tokens'] * PRICE['input']
        parts['output'] += q['verbose_output'] * PRICE['output']
    total = sum(parts.values())
    return {k: v / total for k, v in parts.items()}
