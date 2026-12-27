"""LLMOps for a RAG service with the Python standard library: stage latencies and SLOs, provider rate limits,
answer caching, drift monitoring and cost per question, on a simulated day and month of traffic.

Corvane Engineering (fictional) serves its knowledge assistant to 2,000 staff. Numbers (latencies, prices, limits)
are illustrative inputs, not quotes for any provider; the lab is about the methods, which work with your own numbers.
"""
import math
import random
import re
from statistics import median

PRICES = {'large': (3.00, 15.00), 'small': (0.25, 1.25)}           # $ per million input / output tokens (illustrative)
EMBED_PRICE = 0.02                                                  # $ per million tokens
PUMPS = [f'P-{100 + i}' for i in range(400)]
TEMPLATES = {                                                       # intent -> phrasings
    'torque': ['what is the coupling bolt torque for pump {e}', 'coupling bolt torque {e}', 'torque value for the coupling bolts on {e}'],
    'interval': ['what is the service interval for pump {e}', 'how often is {e} serviced', 'service interval {e}'],
    'isolate': ['how do I isolate pump {e} for maintenance', 'isolation steps for pump {e}', 'isolate {e} before work'],
}


def percentile(xs, p):
    s = sorted(xs)
    return s[min(len(s) - 1, int(math.ceil(p / 100 * len(s))) - 1)]


def day_traffic(seed=1, n=20000):
    """Requests with an hour of day (office-hours peak), a question and simple/complex type."""
    rnd = random.Random(seed)
    weights = [1, 1, 1, 1, 1, 2, 4, 9, 14, 16, 15, 12, 10, 13, 15, 14, 11, 7, 4, 3, 2, 2, 1, 1]
    hours = rnd.choices(range(24), weights, k=n)
    reqs = []
    for h in sorted(hours):
        intent = rnd.choice(list(TEMPLATES))
        e = rnd.choice(PUMPS[:30]) if rnd.random() < 0.4 else rnd.choice(PUMPS)   # popular pumps get asked more
        reqs.append(dict(hour=h, intent=intent, entity=e, text=rnd.choice(TEMPLATES[intent]).format(e=e),
                         complex=rnd.random() < 0.25))
    return reqs


def serve(req, rnd, model='large'):
    """Stage latencies in ms and token counts for one request."""
    out_tokens = int(rnd.lognormvariate(math.log(350 if req['complex'] else 120), 0.5))
    in_tokens = 1800 + int(rnd.random() * 1200)
    per_token = 0.012 if model == 'large' else 0.005                # seconds per output token (illustrative)
    stages = {'embed': rnd.lognormvariate(math.log(25), 0.3), 'retrieve': rnd.lognormvariate(math.log(45), 0.4),
              'rerank': rnd.lognormvariate(math.log(70), 0.3),
              'first token': rnd.lognormvariate(math.log(450 if model == 'large' else 200), 0.4),
              'generate': out_tokens * per_token * 1000}
    return stages, in_tokens, out_tokens


def cost(in_tokens, out_tokens, model):
    pin, pout = PRICES[model]
    return in_tokens / 1e6 * pin + out_tokens / 1e6 * pout + 30 / 1e6 * EMBED_PRICE


def rate_limited(reqs, tpm_limit, mode, max_wait_min=3, seed=3):
    """Replay the busiest hour minute by minute against the large model's tokens-per-minute limit.
    mode 'reject': requests over the limit fail at once. 'queue': they wait for capacity in later minutes and fail
    after max_wait_min. 'route': simple questions go to a small model with its own limit; complex ones queue."""
    rnd = random.Random(seed)
    peak = max(range(24), key=lambda h: sum(r['hour'] == h for r in reqs))
    hour = [r for r in reqs if r['hour'] == peak]
    minutes = [[] for _ in range(60)]
    for r in hour:
        _, tin, tout = serve(r, rnd)
        minutes[rnd.randrange(60)].append(dict(tokens=tin + tout, complex=r['complex'], arrived=None))
    failed, waits, queue = 0, [], []
    for m in range(60 + max_wait_min):
        for job in (minutes[m] if m < 60 else []):
            job['arrived'] = m
            if mode == 'route' and not job['complex']:
                waits.append(0)                                      # small model, separate limit
            else:
                queue.append(job)
        used, keep = 0, []
        for job in queue:
            if used + job['tokens'] <= tpm_limit:
                used += job['tokens']
                waits.append(m - job['arrived'])
            elif mode == 'reject' or m - job['arrived'] >= max_wait_min:
                failed += 1
            else:
                keep.append(job)
        queue = keep
    failed += len(queue)
    delayed = [w for w in waits if w > 0]
    return dict(peak_hour=peak, requests=len(hour), failed=failed, delayed=len(delayed),
                max_wait_min=max(waits) if waits else 0)


def words(text):
    return set(re.findall(r'[a-z0-9-]+', text.lower()))


def similarity(a, b):
    """Jaccard similarity of word sets: a stand-in for embedding similarity in a semantic cache."""
    wa, wb = words(a), words(b)
    return len(wa & wb) / len(wa | wb)


def cache_replay(reqs, mode, threshold=0.9):
    """'exact': hit only on the same text. 'semantic': hit when similarity >= threshold to a cached question.
    'semantic+entity': as semantic, but the equipment id must also match. A hit is wrong when the cached answer
    was for a different intent or entity. Entries never expire here (answers assumed unchanged for the day)."""
    cache, hits, wrong, sets = [], 0, 0, {}
    for r in reqs:
        ws = sets.setdefault(r['text'], words(r['text']))
        best = None
        for c, cws in cache:
            if mode == 'exact':
                ok = c['text'] == r['text']
            else:
                ok = len(ws & cws) / len(ws | cws) >= threshold and (mode == 'semantic' or c['entity'] == r['entity'])
            if ok:
                best = c
                break
        if best:
            hits += 1
            wrong += (best['intent'], best['entity']) != (r['intent'], r['entity'])
        else:
            cache.append((r, ws))
    return hits, wrong


def month_monitoring(seed=5, days=30, change_day=18):
    """Daily retrieval top-score median and no-answer rate. From change_day a new plant's questions arrive whose
    documents are not indexed yet: their top scores are low and the assistant abstains."""
    rnd = random.Random(seed)
    rows = []
    for d in range(1, days + 1):
        new_share = 0.0 if d < change_day else min(0.35, 0.05 * (d - change_day + 1))
        scores, no_answer = [], 0
        for _ in range(600):
            new = rnd.random() < new_share
            s = rnd.gauss(0.42 if new else 0.71, 0.08)
            scores.append(s)
            no_answer += s < 0.5
        rows.append(dict(day=d, median_score=median(scores), no_answer=no_answer / 600, new_share=new_share))
    return rows


def detect(rows, metric='median_score', baseline_days=14, k=3.0, direction=-1):
    """Alert on the first day the metric moves more than k standard deviations from its baseline mean
    (direction -1: alert on a drop, +1: alert on a rise)."""
    base = [r[metric] for r in rows[:baseline_days]]
    mu = sum(base) / len(base)
    sd = math.sqrt(sum((x - mu) ** 2 for x in base) / (len(base) - 1))
    for r in rows[baseline_days:]:
        if direction * (r[metric] - mu) > k * sd:
            return r['day'], mu, sd
    return None, mu, sd
