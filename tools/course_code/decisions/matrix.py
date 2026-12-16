"""Cloud decision matrices: must-have gates, weighted scores, sensitivity to weights, cost crossovers and a decision
record. Scores (1 to 5) and prices are illustrative assumptions for Calder Mutual's BI workload, not vendor ratings.
"""

CRITERIA = {'cost at our workload': 0.30, 'dashboard latency': 0.20, 'concurrency': 0.20,
            'operations effort': 0.15, 'governance fit': 0.15}

OPTIONS = {
    'Athena': {'scores': {'cost at our workload': 4, 'dashboard latency': 2, 'concurrency': 3,
                          'operations effort': 5, 'governance fit': 5},
               'gates': {'reads Iceberg in S3': True, 'Lake Formation enforced': True, 'data stays in eu-west-2': True}},
    'Redshift Serverless': {'scores': {'cost at our workload': 3, 'dashboard latency': 4, 'concurrency': 5,
                                       'operations effort': 4, 'governance fit': 4},
                            'gates': {'reads Iceberg in S3': True, 'Lake Formation enforced': True,
                                      'data stays in eu-west-2': True}},
    'Redshift provisioned': {'scores': {'cost at our workload': 2, 'dashboard latency': 5, 'concurrency': 5,
                                        'operations effort': 2, 'governance fit': 4},
                             'gates': {'reads Iceberg in S3': True, 'Lake Formation enforced': True,
                                       'data stays in eu-west-2': True}},
    'Self-managed Trino on EC2': {'scores': {'cost at our workload': 4, 'dashboard latency': 4, 'concurrency': 3,
                                             'operations effort': 1, 'governance fit': 2},
                                  'gates': {'reads Iceberg in S3': True, 'Lake Formation enforced': False,
                                            'data stays in eu-west-2': True}},
}


def gate(options):
    """Remove options failing any must-have before scoring. Returns (passed, rejected with reasons)."""
    passed, rejected = {}, {}
    for name, o in options.items():
        fails = [g for g, ok in o['gates'].items() if not ok]
        (rejected if fails else passed)[name] = fails or o
    return passed, rejected


def score(options, weights=CRITERIA):
    total = sum(weights.values())
    rows = [(round(sum(o['scores'][c] * w for c, w in weights.items()) / total, 6), name)
            for name, o in options.items()]
    return sorted(rows, key=lambda r: (-r[0], r[1]))  # ties broken by name, and reported by the caller


def flip_point(options, criterion, weights=CRITERIA, step=0.01, limit=1.0):
    """Smallest change in one criterion's weight (others unchanged, then rescaled) that makes another option score
    strictly higher than the current winner, or None. Integer steps avoid floating-point drift."""
    base = score(options, weights)[0][1]
    for n in range(1, int(round(limit / step)) + 1):
        for direction in (1, -1):
            w = dict(weights)
            w[criterion] = max(0.0, weights[criterion] + direction * n * step)
            if sum(w.values()) == 0:
                continue
            scores = {name: v for v, name in score(options, w)}
            best = max(scores, key=scores.get)
            if scores[best] > scores[base] + 1e-9:
                return round(direction * n * step, 2), best
    return None


def athena_month(queries_per_day, gb_scanned, usd_per_tb=5.0, days=30):
    """On-demand: billed per data scanned, minimum 10 MB per query."""
    per_query_tb = max(gb_scanned, 0.01) / 1024
    return queries_per_day * days * per_query_tb * usd_per_tb


def serverless_month(active_hours_per_day, rpus=8, usd_per_rpu_hour=0.375, days=30):
    return active_hours_per_day * rpus * usd_per_rpu_hour * days


def crossover(gb_scanned, active_hours_per_day):
    """Queries a day at which Athena costs more than a serverless warehouse active for the given hours."""
    per_query = athena_month(1, gb_scanned)
    return serverless_month(active_hours_per_day) / per_query


def record(title, context, passed, rejected, ranking, flips, cost_check):
    lines = [f'# Decision: {title}', '', f'Context: {context}', '',
             'Rejected at the gates: ' + '; '.join(f'{n} ({", ".join(r)})' for n, r in rejected.items()),
             'Ranking: ' + ', '.join(f'{n} {s:.2f}' for s, n in ranking),
             f'Cost check: {cost_check}',
             f'Decision: {ranking[0][1]}.',
             'Robustness: ' + '; '.join(f'{c}: {f[0]:+.2f} flips to {f[1]}' if f else f'{c}: no flip'
                                         for c, f in flips.items()),
             'Review: when query volume or concurrency doubles, or in 12 months.']
    return '\n'.join(lines)


def _opt(scores, gates):
    return {'scores': scores, 'gates': gates}


SPARK_W = {'cost at our workload': 0.30, 'team skills fit': 0.20, 'operations effort': 0.20,
           'performance': 0.15, 'governance fit': 0.15}
WAREHOUSE_W = {'cost at our workload': 0.30, 'concurrency': 0.20, 'operations effort': 0.20,
               'ecosystem fit': 0.15, 'governance fit': 0.15}
LIBRARY = {  # illustrative scores for Calder Mutual's context; gates are Calder's must-haves
    'Spark platform for 10 TB a day of batch': (SPARK_W, {
        'AWS Glue': _opt(dict(zip(SPARK_W, (3, 4, 5, 3, 5))), {'Iceberg read and write': True, 'runs in eu-west-2': True}),
        'Amazon EMR on EC2': _opt(dict(zip(SPARK_W, (5, 3, 2, 4, 4))), {'Iceberg read and write': True, 'runs in eu-west-2': True}),
        'EMR Serverless': _opt(dict(zip(SPARK_W, (4, 3, 4, 4, 4))), {'Iceberg read and write': True, 'runs in eu-west-2': True}),
        'Databricks on AWS': _opt(dict(zip(SPARK_W, (3, 5, 4, 5, 3))), {'Iceberg read and write': True, 'runs in eu-west-2': True}),
    }),
    'Cloud warehouse for group BI': (WAREHOUSE_W, {
        'Amazon Redshift': _opt(dict(zip(WAREHOUSE_W, (3, 4, 3, 5, 5))), {'no cross-cloud egress for daily loads': True}),
        'Snowflake on AWS': _opt(dict(zip(WAREHOUSE_W, (3, 5, 5, 4, 3))), {'no cross-cloud egress for daily loads': True}),
        'BigQuery': _opt(dict(zip(WAREHOUSE_W, (4, 5, 5, 3, 3))), {'no cross-cloud egress for daily loads': False}),
    }),
}


def run_library(library=LIBRARY, close=0.10):
    """Gate and score each decision; returns (decision, rejected, ranking, verdict)."""
    out = []
    for decision, (weights, options) in library.items():
        passed, rejected = gate(options)
        ranking = score(passed, weights)
        margin = ranking[0][0] - ranking[1][0]
        verdict = 'too close: decide by measurement or pilot' if margin < close else f'lead {margin:.2f}'
        out.append((decision, rejected, ranking, verdict))
    return out
