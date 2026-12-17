"""Schema drift, data drift and freshness checked against a data contract.

The card processor sends Larkspur Bank hourly JSON files. The contract says which fields arrive, their types,
whether they may be null, and how fresh the data must be. One morning the producer ships a release: it adds a
'device' field (harmless), renames 'merchant_id' to 'merchant_ref' (breaking) and sends amounts as integer pence
instead of decimal pounds (breaking, and a huge data drift). The mobile app also launches a promotion, so the
channel mix shifts: real-world drift, not a defect. Later that day the files stop, and one re-sent file carries
two-day-old transactions: on-time arrival, stale content. All data is generated.
"""
import math
import random
import re
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timedelta

CONTRACT = {
    'name': 'card_transactions', 'version': '2.1', 'owner': 'card-processing-team',
    'fields': {
        'txn_id': {'type': 'string', 'required': True},
        'booked': {'type': 'timestamp', 'required': True},
        'amount': {'type': 'decimal', 'required': True},
        'currency': {'type': 'string', 'required': True},
        'channel': {'type': 'string', 'required': False},
        'merchant_id': {'type': 'string', 'required': True},
    },
    'freshness': {'arrival_max_gap_min': 120, 'content_max_lag_min': 180},
}
DECIMAL = re.compile(r'^-?\d+\.\d{2}$')
TS = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$')
DAY = datetime(2026, 12, 16)


def infer(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'boolean'
    if isinstance(v, int):
        return 'integer'
    if isinstance(v, float):
        return 'number'
    if TS.match(v):
        return 'timestamp'
    if DECIMAL.match(v):
        return 'decimal'
    return 'string'


def observed_schema(rows):
    """Field -> (types seen, null rate)."""
    types, nulls, n = {}, Counter(), len(rows)
    for r in rows:
        for k, v in r.items():
            t = infer(v)
            if t == 'null':
                nulls[k] += 1
            else:
                types.setdefault(k, Counter())[t] += 1
    return {k: (set(types.get(k, ())), nulls[k] / n) for k in set(types) | set(nulls)}


def schema_drift(contract, rows, baseline=None):
    """List of (severity, field, message). Breaking changes stop the load; additive ones are reported."""
    obs, out = observed_schema(rows), []
    fields = contract['fields']
    for f, spec in fields.items():
        if f not in obs:
            out.append(('breaking' if spec['required'] else 'warning', f, 'field missing'))
            continue
        types, null_rate = obs[f]
        if types and types != {spec['type']}:
            out.append(('breaking', f, f'type {spec["type"]} -> {"/".join(sorted(types))}'))
        if spec['required'] and null_rate > 0:
            out.append(('breaking', f, f'required field null in {null_rate:.1%} of rows'))
    added = sorted(set(obs) - set(fields))
    removed = [f for f in fields if f not in obs]
    for f in added:
        hint = ''
        if baseline:
            for r in removed:
                old = {x[r] for x in baseline}
                new = {x[f] for x in rows}
                overlap = len(old & new) / len(new)
                if overlap > 0.9:
                    hint = f' (probably {r} renamed: {overlap:.0%} of values seen before as {r})'
        out.append(('additive', f, 'new field' + hint))
    return out


def psi(expected, actual, eps=1e-4):
    """Population stability index between two distributions given as {bucket: share}."""
    keys = set(expected) | set(actual)
    return sum((actual.get(k, 0) + eps - expected.get(k, 0) - eps) *
               math.log((actual.get(k, 0) + eps) / (expected.get(k, 0) + eps)) for k in keys)


def shares(values):
    c = Counter(values)
    return {k: v / len(values) for k, v in c.items()}


def bins(baseline_values, k=10):
    s = sorted(baseline_values)
    return [s[len(s) * i // k] for i in range(1, k)]


def bucketise(values, edges):
    return shares([bisect_right(edges, v) for v in values])


def band(p):
    return 'stable' if p < 0.1 else 'moderate shift' if p < 0.25 else 'major shift'


def data_drift(baseline, today, amount_of=lambda r: float(r['amount'])):
    edges = bins([float(r['amount']) for r in baseline])
    out = {}
    out['channel'] = psi(shares([r['channel'] for r in baseline]), shares([r.get('channel') for r in today]))
    out['currency'] = psi(shares([r['currency'] for r in baseline]), shares([r['currency'] for r in today]))
    out['amount'] = psi(bucketise([float(r['amount']) for r in baseline], edges),
                        bucketise([amount_of(r) for r in today], edges))
    return out


def freshness(arrivals, now, contract=CONTRACT):
    """arrivals: list of (arrived_at, max_booked_in_file). Checks arrival gap and content lag separately."""
    f = contract['freshness']
    last_arrival = max(a for a, _ in arrivals)
    gap = (now - last_arrival).total_seconds() / 60
    issues = []
    if gap > f['arrival_max_gap_min']:
        issues.append(f'no file for {gap:.0f} min (limit {f["arrival_max_gap_min"]})')
    for a, booked in arrivals:
        lag = (a - booked).total_seconds() / 60
        if lag > f['content_max_lag_min']:
            issues.append(f'file at {a:%H:%M} holds data {lag / 60:.0f} h old (limit {f["content_max_lag_min"] // 60} h)')
    return issues


# ---------------- generated feed ----------------

def _row(rng, t, v2=False, promo=False):
    ch = rng.choices(['card', 'online', 'mobile', None], [45, 25, 50, 4] if promo else [50, 26, 20, 4])[0]
    amt = round(rng.lognormvariate(3.3, 1.0), 2)
    r = {'txn_id': f'T{rng.randrange(10**9):09d}', 'booked': t.strftime('%Y-%m-%dT%H:%M:%S'),
         'currency': rng.choices(['GBP', 'EUR', 'USD'], [78, 16, 6])[0], 'channel': ch}
    merchant = f'M{rng.randrange(400):04d}'
    if v2:
        r['amount'] = int(round(amt * 100))
        r['merchant_ref'] = merchant
        r['device'] = rng.choice(['ios', 'android', 'web'])
    else:
        r['amount'] = f'{amt:.2f}'
        r['merchant_id'] = merchant
    return r


def feed(seed=14):
    rng = random.Random(seed)
    baseline = [_row(rng, DAY - timedelta(days=1, minutes=rng.randrange(1440))) for _ in range(12000)]
    morning = [_row(rng, DAY + timedelta(minutes=rng.randrange(6 * 60))) for _ in range(3000)]
    promo = [_row(rng, DAY + timedelta(minutes=rng.randrange(6 * 60)), promo=True) for _ in range(3000)]
    release = [_row(rng, DAY + timedelta(minutes=rng.randrange(6 * 60)), v2=True, promo=True) for _ in range(3000)]
    arrivals = [(DAY + timedelta(hours=h, minutes=7), DAY + timedelta(hours=h - 1, minutes=59)) for h in range(1, 10)]
    arrivals.append((DAY + timedelta(hours=10, minutes=5), DAY - timedelta(days=2) + timedelta(hours=9, minutes=59)))
    return baseline, morning, promo, release, arrivals
