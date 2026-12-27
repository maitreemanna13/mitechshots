"""RAG evaluation with the Python standard library: retrieval, groundedness, citations, correctness, abstention,
an imperfect LLM judge, and confidence intervals for comparing two pipeline versions.

Corvane Engineering (fictional) has a knowledge base of equipment facts, three facts per chunk. Answers are lists
of claims, each claim a fact with a cited chunk. Because facts are structured, every metric can be computed exactly
and compared with what a cheaper automatic judge reports.
"""
import random
from statistics import mean

ATTRS = ['max pressure', 'service interval', 'supplier', 'site', 'install year']


def knowledge(seed=1, n_equipment=120):
    rnd = random.Random(seed)
    facts = []
    for i in range(n_equipment):
        e = f'P-{100 + i}'
        vals = [f'{rnd.choice([4, 6, 8, 10, 16])} bar', f'{rnd.choice([1000, 2000, 4000])} h',
                rnd.choice(['Hydra', 'Vortex', 'Kestrel', 'Atlas']), rnd.choice(['North', 'South', 'East', 'West']),
                str(rnd.randrange(2005, 2025))]
        facts += [(e, a, v) for a, v in zip(ATTRS, vals)]
    rnd.shuffle(facts)
    chunks = {f'c{j:03d}': facts[j * 3:j * 3 + 3] for j in range(len(facts) // 3)}
    where = {f: cid for cid, fs in chunks.items() for f in fs}
    return chunks, where


def questions(chunks, where, n=400, unanswerable=0.1, seed=2):
    """Questions ask one attribute of one equipment item. A share ask about equipment that does not exist."""
    rnd = random.Random(seed)
    facts = sorted(where)
    qs = []
    for i in range(n):
        if rnd.random() < unanswerable:
            qs.append(dict(id=i, entity=f'P-{900 + i}', attr=rnd.choice(ATTRS), gold=None, support=set()))
        else:
            f = rnd.choice(facts)
            qs.append(dict(id=i, entity=f[0], attr=f[1], gold=f, support={where[f]}))
    return qs


def system(chunks, where, qs, retrieval_hit=0.85, hallucinate=0.5, wrong_cite=0.08, extra=0.2, seed=3, k=5):
    """Simulated pipeline output per question: retrieved chunk ids (ranked) and claims [(fact, cited chunk)].
    retrieval_hit: chance the gold chunk is retrieved (at a random rank). When it is missed, the generator
    hallucinates a value with probability `hallucinate`, else abstains."""
    rnd = random.Random(seed)
    ids = sorted(chunks)
    out = []
    for q in qs:
        ret = rnd.sample(ids, k)
        if q['gold'] and rnd.random() < retrieval_hit:
            gold_chunk = next(iter(q['support']))
            if gold_chunk not in ret:
                ret[rnd.randrange(k)] = gold_chunk
        claims = []
        if q['gold'] and q['gold'] in [f for c in ret for f in chunks[c]]:
            cite = where[q['gold']] if rnd.random() > wrong_cite else rnd.choice([c for c in ret if c != where[q['gold']]])
            claims.append((q['gold'], cite))
        elif rnd.random() < hallucinate:
            claims.append(((q['entity'], q['attr'], 'made-up value'), rnd.choice(ret)))
        if claims and rnd.random() < extra:                       # an extra supported fact from the context
            c = rnd.choice(ret)
            claims.append((rnd.choice(chunks[c]), c))
        out.append(dict(retrieved=ret, claims=claims))
    return out


def score(chunks, qs, outs):
    """Exact per-question metrics from the structured facts."""
    rows = []
    for q, o in zip(qs, outs):
        context = {f for c in o['retrieved'] for f in chunks[c]}
        r = {}
        if q['gold']:
            ranks = [i for i, c in enumerate(o['retrieved']) if c in q['support']]
            r['recall@5'] = 1.0 if ranks else 0.0
            r['mrr'] = 1 / (ranks[0] + 1) if ranks else 0.0
        if o['claims']:
            r['grounded'] = mean(f in context for f, _ in o['claims'])
            r['citation'] = mean(f in chunks[c] for f, c in o['claims'])
        answered = bool(o['claims'])
        r['correct'] = float((q['gold'] is None and not answered) or
                             (q['gold'] is not None and any(f == q['gold'] for f, _ in o['claims'])))
        r['abstain_ok'] = None if q['gold'] else float(not answered)
        r['grounded_all'] = float(all(f in context for f, _ in o['claims'])) if o['claims'] else None
        rows.append(r)
    return rows


def summary(rows):
    keys = ['recall@5', 'mrr', 'grounded', 'citation', 'correct', 'abstain_ok']
    return {k: mean(r[k] for r in rows if r.get(k) is not None) for k in keys}


def judge(chunks, qs, outs, miss_rate=0.3, false_alarm=0.05, seed=7):
    """A cheaper automatic judge for 'is every claim supported by the context?'. It misses unsupported claims
    that name an entity present in the context 30% of the time, and flags 5% of supported answers by mistake."""
    rnd = random.Random(seed)
    verdicts = []
    for q, o in zip(qs, outs):
        if not o['claims']:
            verdicts.append(None)
            continue
        context = {f for c in o['retrieved'] for f in chunks[c]}
        ok = all(f in context for f, _ in o['claims'])
        if ok:
            verdicts.append(0.0 if rnd.random() < false_alarm else 1.0)
        else:
            near = any(f[0] in {x[0] for x in context} for f, _ in o['claims'] if f not in context)
            verdicts.append(1.0 if near and rnd.random() < miss_rate * 2 or rnd.random() < miss_rate / 3 else 0.0)
    return verdicts


def agreement(a, b):
    """Raw agreement and Cohen's kappa between two binary labelings (None entries skipped)."""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    po = sum(x == y for x, y in pairs) / n
    pa, pb = sum(x for x, _ in pairs) / n, sum(y for _, y in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0, n


def bootstrap_diff(a, b, n=2000, seed=11):
    """95% interval for mean(b) - mean(a) on paired per-question scores."""
    rnd = random.Random(seed)
    m = len(a)
    diffs = []
    for _ in range(n):
        idx = [rnd.randrange(m) for _ in range(m)]
        diffs.append(sum(b[i] - a[i] for i in idx) / m)
    diffs.sort()
    return sum(y - x for x, y in zip(a, b)) / m, diffs[int(0.025 * n)], diffs[int(0.975 * n)]
