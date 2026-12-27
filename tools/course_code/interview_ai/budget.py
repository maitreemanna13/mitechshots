"""AI system design interview maths: tokens, cost, latency and quality for RAG and agent designs.

Model tiers, prices, speeds and quality factors are illustrative round numbers for practice, not any
vendor's real figures. Quality is a simple model: the model's skill times the chance the context holds
the answer, with a small penalty for very long contexts.
"""
import itertools

MODELS = {
    # price per million input / output tokens, time to first token (s), output tokens per second, skill
    'large':  dict(p_in=3.00, p_out=15.00, ttft=0.8, tps=90, skill=0.95),
    'medium': dict(p_in=0.80, p_out=4.00, ttft=0.5, tps=200, skill=0.89),
    'small':  dict(p_in=0.15, p_out=0.60, ttft=0.3, tps=400, skill=0.80),
}
SYSTEM_TOKENS, QUESTION_TOKENS, CHUNK_TOKENS, OUTPUT_TOKENS = 600, 60, 350, 150
RETRIEVAL_S, RERANK_S, RERANK_COST = 0.15, 0.12, 0.0004
P95_FACTOR = 1.6           # p95 latency as a multiple of the average, from past measurements
LIMITS = dict(quality=0.85, p95_s=3.0, cost=0.01)


def recall(k, rerank):
    """Chance the answer is somewhere in the k chunks given to the model."""
    return min(0.98, 1 - 0.6 ** (k + 3 if rerank else k))


def design(model, k, rerank, steps=1):
    m = MODELS[model]
    tokens_in = SYSTEM_TOKENS + QUESTION_TOKENS + k * CHUNK_TOKENS
    per_call = tokens_in * m['p_in'] / 1e6 + OUTPUT_TOKENS * m['p_out'] / 1e6
    cost = steps * per_call + (RERANK_COST if rerank else 0)
    latency = RETRIEVAL_S + (RERANK_S if rerank else 0) + steps * (m['ttft'] + OUTPUT_TOKENS / m['tps'])
    quality = m['skill'] * recall(k, rerank) - 0.004 * max(0, k - 8)
    return dict(model=model, k=k, rerank=rerank, steps=steps, tokens_in=tokens_in, cost=cost,
                p95_s=latency * P95_FACTOR, quality=quality)


def feasible(d, limits=LIMITS):
    return d['quality'] >= limits['quality'] and d['p95_s'] <= limits['p95_s'] and d['cost'] <= limits['cost']


def search(steps=1, limits=LIMITS):
    """All designs, and the cheapest that meets every limit."""
    designs = [design(m, k, r, steps) for m, k, r in itertools.product(MODELS, (3, 5, 8, 12), (False, True))]
    ok = [d for d in designs if feasible(d, limits)]
    return designs, (min(ok, key=lambda d: (d['cost'], -d['quality'])) if ok else None)


def why_not(d, limits=LIMITS):
    out = []
    if d['quality'] < limits['quality']:
        out.append(f"quality {d['quality']:.3f} < {limits['quality']}")
    if d['p95_s'] > limits['p95_s']:
        out.append(f"p95 {d['p95_s']:.1f}s > {limits['p95_s']}s")
    if d['cost'] > limits['cost']:
        out.append(f"cost ${d['cost']:.4f} > ${limits['cost']}")
    return '; '.join(out) or 'meets all limits'
