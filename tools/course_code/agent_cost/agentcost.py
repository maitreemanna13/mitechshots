"""Cost and capacity model for a deployed agent service, standard library only.

Prices are illustrative units per million tokens, not any vendor's list prices; substitute your own.
A task makes several model calls; each call re-sends a stable prefix (system prompt and tool definitions) plus a
growing conversation. Levers: prompt caching of the stable prefix, routing easy tasks to a small model with
escalation, per-run call budgets, batch processing for non-urgent work, and concurrency for latency.
"""
import random

PRICES = {'large': {'in': 4.00, 'out': 20.00, 'cached_in': 0.40},
          'small': {'in': 0.40, 'out': 2.00, 'cached_in': 0.04}}
PREFIX = 6000            # system prompt + tool definitions, identical on every call
TURN_IN = 900            # tokens added to the conversation per step (tool results)
OUT = 250                # output tokens per call
BATCH_DISCOUNT = 0.5


def tasks(seed=71, n=10_000):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        hard = rnd.random() < 0.3
        loop = rnd.random() < 0.02                       # runaway: the agent keeps calling tools
        calls = 40 if loop else max(2, round(rnd.gauss(8 if hard else 4, 1.5)))
        out.append({'hard': hard, 'calls': calls, 'loop': loop, 'urgent': rnd.random() < 0.6})
    return out


def call_cost(model, step, cached):
    p = PRICES[model]
    convo = TURN_IN * step
    prefix_price = p['cached_in'] if cached and step > 0 else p['in']    # first call writes the cache
    return (PREFIX * prefix_price + convo * p['in'] + OUT * p['out']) / 1e6


def run_cost(model, calls, cached):
    return sum(call_cost(model, s, cached) for s in range(calls))


def scenario(ts, cache=False, route=False, budget=None, batch=False, small_fail=0.12, seed=5):
    rnd = random.Random(seed)
    cost = ok = escalations = capped = 0
    for t in ts:
        calls = min(t['calls'], budget) if budget else t['calls']
        if budget and t['calls'] > budget:
            capped += 1
        c = 0.0
        if route and not t['hard']:
            c += run_cost('small', calls, cache)
            if rnd.random() < small_fail:                 # small model fails its check; redo on large
                escalations += 1
                c += run_cost('large', calls, cache)
        else:
            c += run_cost('large', calls, cache)
        if batch and not t['urgent']:
            c *= BATCH_DISCOUNT
        cost += c
        ok += not t['loop']
    return {'monthly': cost, 'per_task': cost / len(ts), 'escalations': escalations, 'capped': capped,
            'success': ok / len(ts)}


def queue_wait(concurrency, seed=9, minutes=480, arrivals_per_min=3.2, service_s=(20, 75)):
    """Peak-hours simulation: tasks arrive at random, each holds one worker for its run time."""
    rnd = random.Random(seed)
    t, free_at, waits = 0.0, [0.0] * concurrency, []
    while t < minutes * 60:
        t += rnd.expovariate(arrivals_per_min / 60)
        i = min(range(concurrency), key=lambda k: free_at[k])
        start = max(t, free_at[i])
        waits.append(start - t)
        free_at[i] = start + rnd.uniform(*service_s)
    waits.sort()
    return {'p50': waits[len(waits) // 2], 'p95': waits[int(len(waits) * 0.95)], 'n': len(waits)}
