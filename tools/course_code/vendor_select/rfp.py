"""RFP evaluation for a data platform: knock-outs, weighted scoring, rater checks, sensitivity and a PoC update.

Standard library only. Vendors are fictional (Vendor A to D); scores and costs are illustrative.
"""
import random
from statistics import mean, median, pstdev

CRITERIA = {   # criterion: (weight %, knock-out minimum or None)
    'functional fit': (25, None),
    'performance': (15, None),
    'security and compliance': (15, 3.0),
    'operability': (10, None),
    'openness and exit': (10, None),
    'vendor viability': (10, 2.5),
    'three-year cost': (15, None),
}
RATERS = ['architect', 'data engineer', 'security', 'operations', 'business analyst']

# scores 1-5 per rater, in RATERS order
SCORES = {
    'Vendor A': {'functional fit': [4, 4, 4, 4, 5], 'performance': [4, 3, 4, 4, 4], 'security and compliance': [4, 4, 3, 4, 4],
                 'operability': [3, 3, 3, 4, 3], 'openness and exit': [4, 4, 4, 3, 4], 'vendor viability': [4, 4, 4, 4, 4]},
    'Vendor B': {'functional fit': [5, 5, 4, 4, 5], 'performance': [5, 5, 4, 4, 5], 'security and compliance': [4, 3, 2, 3, 5],
                 'operability': [4, 4, 3, 3, 4], 'openness and exit': [2, 2, 3, 2, 2], 'vendor viability': [5, 5, 5, 4, 5]},
    'Vendor C': {'functional fit': [3, 4, 3, 3, 3], 'performance': [3, 3, 3, 3, 3], 'security and compliance': [4, 4, 4, 4, 4],
                 'operability': [4, 4, 4, 5, 4], 'openness and exit': [5, 5, 4, 5, 4], 'vendor viability': [3, 3, 3, 3, 3]},
    'Vendor D': {'functional fit': [4, 5, 4, 4, 4], 'performance': [5, 4, 4, 5, 4], 'security and compliance': [3, 3, 2, 2, 3],
                 'operability': [3, 3, 3, 3, 3], 'openness and exit': [3, 3, 3, 3, 3], 'vendor viability': [3, 3, 3, 2, 3]},
}
TCO = {'Vendor A': 2.10, 'Vendor B': 2.90, 'Vendor C': 1.70, 'Vendor D': 2.30}     # millions over three years


def trimmed_mean(xs):
    """Mean after dropping the highest and lowest score: one enthusiastic or hostile rater moves it less."""
    xs = sorted(xs)
    return mean(xs[1:-1]) if len(xs) > 2 else mean(xs)


POC_PERFORMANCE = {'Vendor A': 3.4, 'Vendor B': 4.9, 'Vendor C': 2.7}   # from a timed benchmark on our workload, scaled 1-5


def with_poc(rows, poc=POC_PERFORMANCE):
    out = {v: dict(r) for v, r in rows.items()}
    for v, score in poc.items():
        out[v]['performance'] = score
    return out


def criterion_scores(scores=SCORES, tco=TCO, agg=mean):
    out = {}
    cheapest = min(tco.values())
    for v, by in scores.items():
        row = {c: agg(r) for c, r in by.items()}
        row['three-year cost'] = 5 * cheapest / tco[v]
        out[v] = row
    return out


def knocked_out(rows):
    return {v: [c for c, (_, ko) in CRITERIA.items() if ko is not None and row[c] < ko] for v, row in rows.items()}


def weighted(rows, weights=None):
    weights = weights or {c: w for c, (w, _) in CRITERIA.items()}
    total = sum(weights.values())
    return {v: sum(row[c] * weights[c] for c in weights) / total for v, row in rows.items()}


def ranking(rows, weights=None):
    out = knocked_out(rows)
    scores = weighted(rows, weights)
    return sorted(((s, v) for v, s in scores.items() if not out[v]), reverse=True)


def disagreements(scores=SCORES, limit=0.75):
    return [(v, c, pstdev(r)) for v, by in scores.items() for c, r in by.items() if pstdev(r) > limit]


def sensitivity(rows, trials=2000, spread=0.3, seed=8):
    """Perturb each weight by up to +/- spread and count how often each vendor ranks first."""
    rnd = random.Random(seed)
    wins = {}
    for _ in range(trials):
        w = {c: base * (1 + rnd.uniform(-spread, spread)) for c, (base, _) in CRITERIA.items()}
        top = ranking(rows, w)[0][1]
        wins[top] = wins.get(top, 0) + 1
    return {v: n / trials for v, n in sorted(wins.items(), key=lambda kv: -kv[1])}


def with_bias(scores, rater, vendor, bump):
    """Return scores where one rater inflates one vendor on every criterion (capped at 5)."""
    i = RATERS.index(rater)
    out = {v: {c: list(r) for c, r in by.items()} for v, by in scores.items()}
    for c in out[vendor]:
        out[vendor][c][i] = min(5, out[vendor][c][i] + bump)
    return out
