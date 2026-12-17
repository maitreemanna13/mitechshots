"""Data quality dimensions and profiling.

Generates a day of card and payment transactions with realistic defects, profiles every column (nulls, distinct
values, patterns, ranges, outliers), scores the six common quality dimensions, and turns the profile into
suggested rules for a person to confirm. All data is generated with a fixed seed.
"""
import random
import re
import statistics
from collections import Counter
from datetime import date, datetime, timedelta

DAY = datetime(2026, 12, 16)
CURRENCIES = {'GBP', 'EUR', 'USD'}


def generate(n=10_000, seed=14):
    rng = random.Random(seed)
    rows, ledger = [], {}
    for i in range(n):
        kind = rng.choices(['PAYMENT', 'REFUND', 'FEE'], weights=[90, 7, 3])[0]
        amount = round(rng.lognormvariate(3.4, 1.1), 2) * (-1 if kind == 'REFUND' else 1)
        booked = DAY + timedelta(seconds=rng.randrange(86_400))
        r = {'txn_id': f'T{i:07d}', 'account_id': f'AC{rng.randrange(10**7, 10**8)}', 'type': kind, 'amount': amount,
             'currency': rng.choices(['GBP', 'EUR', 'USD'], weights=[80, 15, 5])[0], 'booked_at': booked,
             'value_date': booked.date() + timedelta(days=rng.choice([0, 0, 0, 1, 2])),
             'channel': rng.choice(['card', 'online', 'branch', 'mobile']), 'arrived_at': booked + timedelta(minutes=rng.expovariate(1 / 20))}
        ledger[r['txn_id']] = amount                             # the system of record keeps the true amount
        u = rng.random()
        if u < 0.04:
            r['channel'] = None                                  # completeness
        elif u < 0.05:
            r['currency'] = rng.choice(['gbp', 'GBP ', 'XXX'])    # validity
        elif u < 0.056:
            r['account_id'] = r['account_id'].lower()            # validity (pattern)
        elif u < 0.060:
            r['amount'] = -abs(r['amount']) if kind == 'PAYMENT' else r['amount']   # consistency: sign vs type
        elif u < 0.063:
            r['value_date'] = r['booked_at'].date() - timedelta(days=3)               # consistency: dates
        elif u < 0.066:
            r['arrived_at'] = r['booked_at'] + timedelta(hours=rng.randrange(7, 30))  # timeliness
        elif u < 0.067:
            r['amount'] = round(r['amount'] * 1000, 2)           # accuracy: a misplaced decimal
        rows.append(r)
        if rng.random() < 0.004:
            rows.append(dict(r))                                 # uniqueness: replayed record
    return rows, ledger


def pattern(v):
    """Shape of a string: letters to A or a, digits to 9, everything else kept."""
    return re.sub(r'[A-Z]', 'A', re.sub(r'[a-z]', 'a', re.sub(r'\d', '9', v)))


def profile(rows):
    out = {}
    for col in rows[0]:
        vals = [r[col] for r in rows]
        present = [v for v in vals if v is not None]
        p = {'nulls': len(vals) - len(present), 'distinct': len(set(present))}
        if present and isinstance(present[0], str):
            pats = Counter(pattern(v) for v in present)
            p['patterns'] = pats.most_common(3)
            if p['distinct'] <= 10:
                p['values'] = Counter(present).most_common(6)
        if present and isinstance(present[0], (int, float)):
            q1, _, q3 = statistics.quantiles(present, n=4)
            iqr = q3 - q1
            cuts = statistics.quantiles(present, n=1000)
            p.update(min=min(present), max=max(present), median=statistics.median(present),
                     outliers=sum(1 for v in present if v > q3 + 3 * iqr or v < q1 - 3 * iqr), p001=cuts[0], p999=cuts[-1])
        if present and isinstance(present[0], (date, datetime)):
            p.update(min=min(present), max=max(present))
        out[col] = p
    return out


def dimensions(rows, ledger):
    """Score each dimension as the share of rows (or keys) that pass. Accuracy compares each amount with the
    system of record; the total difference shows how much the inaccurate rows matter."""
    n = len(rows)
    ids = Counter(r['txn_id'] for r in rows)
    acc_re = re.compile(r'AC\d{8}$')
    unique = {r['txn_id']: r for r in rows}.values()
    checks = {
        'completeness': sum(r['channel'] is not None for r in rows) / n,
        'validity': sum(r['currency'] in CURRENCIES and bool(acc_re.match(r['account_id'])) for r in rows) / n,
        'uniqueness': len(ids) / n,
        'consistency': sum((r['amount'] < 0) == (r['type'] == 'REFUND') and r['value_date'] >= r['booked_at'].date()
                           for r in rows) / n,
        'timeliness': sum((r['arrived_at'] - r['booked_at']) <= timedelta(hours=6) for r in rows) / n,
        'accuracy': sum(r['amount'] == ledger[r['txn_id']] for r in unique) / len(ledger),
    }
    totals = (sum(r['amount'] for r in rows), sum(r['amount'] for r in unique), sum(ledger.values()))
    return checks, totals


def suggest(prof):
    """Rules a person should confirm: inferred from what the profile shows is normal."""
    rules = []
    for col, p in prof.items():
        if p['nulls'] == 0:
            rules.append(f'{col} is not null')
        if 'patterns' in p and p['patterns'][0][1] / sum(c for _, c in p['patterns']) > 0.9 and 'values' not in p:
            rules.append(f'{col} matches pattern {p["patterns"][0][0]}')
        if 'values' in p:
            top = [v for v, c in p['values'] if c > 50]
            rules.append(f'{col} in {sorted(top)}')
        if 'p999' in p:
            rules.append(f'{col} between {p["p001"]:,.2f} and {p["p999"]:,.2f} (0.1st to 99.9th percentile; warn, do not fail)')
    return rules
