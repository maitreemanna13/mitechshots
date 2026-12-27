"""Capstone 1 core: credit-risk exposures, data quality, GL reconciliation, expected credit loss,
and a bitemporal store so a submitted regulatory report can be reproduced after late corrections.

Fictional data and simplified formulas (ECL = PD x LGD x EAD, lifetime factor for stage 2).
Not a regulatory calculation.
"""
import random

SEGMENTS = ['mortgage', 'sme', 'card', 'corporate']
PD_BY_RATING = {1: 0.0005, 2: 0.001, 3: 0.003, 4: 0.008, 5: 0.02, 6: 0.05, 7: 0.12, 8: 0.30}
LGD_BASE = {'mortgage': 0.20, 'sme': 0.45, 'card': 0.75, 'corporate': 0.40}
CCF = {'mortgage': 0.0, 'sme': 0.5, 'card': 0.75, 'corporate': 0.5}
LIFETIME = {'mortgage': 8.0, 'sme': 3.0, 'card': 2.0, 'corporate': 4.0}
BALANCE_RANGE = {'mortgage': (80_000, 600_000), 'sme': (20_000, 400_000), 'card': (500, 12_000),
                 'corporate': (500_000, 8_000_000)}
RECON_TOLERANCE = 0.001  # 0.1% of the ledger balance


def generate(n=2000, seed=11):
    """Return (exposures, ledger). Ledger holds true balances by segment; the risk feed has defects."""
    rnd = random.Random(seed)
    loans = []
    for i in range(n):
        seg = rnd.choices(SEGMENTS, weights=[40, 25, 30, 5])[0]
        lo, hi = BALANCE_RANGE[seg]
        bal = round(rnd.uniform(lo, hi), 2)
        limit = bal if seg == 'mortgage' else round(bal * rnd.uniform(1.0, 1.6), 2)
        orig = rnd.choices(range(1, 7), weights=[5, 15, 30, 30, 15, 5])[0]
        drift = rnd.choices([-1, 0, 1, 2, 3], weights=[10, 60, 15, 10, 5])[0]
        cur = max(1, min(8, orig + drift))
        loans.append(dict(loan_id=f'L{i:05d}', segment=seg, balance=bal, limit=limit,
                          rating_orig=orig, rating=cur, collateral=round(rnd.uniform(0.0, 0.9), 2)))
    ledger = {s: round(sum(l['balance'] for l in loans if l['segment'] == s), 2) for s in SEGMENTS}
    # defects in the risk feed: 4 SME loans missing, a duplicate, a missing rating, a negative balance
    sme = [l for l in loans if l['segment'] == 'sme']
    missing = {l['loan_id'] for l in sme[:4]}
    feed = [dict(l) for l in loans if l['loan_id'] not in missing]
    feed.append(dict(feed[10]))
    feed[20]['rating'] = None
    feed[30]['balance'] = -feed[30]['balance']
    held_back = [dict(l) for l in loans if l['loan_id'] in missing]
    return feed, ledger, held_back, {feed[20]['loan_id']: loans_by_id(loans)[feed[20]['loan_id']]['rating'],
                                     feed[30]['loan_id']: loans_by_id(loans)[feed[30]['loan_id']]['balance']}


def loans_by_id(loans):
    return {l['loan_id']: l for l in loans}


def quality(feed):
    """Split the feed into clean rows and quarantined rows with reasons."""
    seen, clean, quarantine = set(), [], []
    for row in feed:
        reasons = []
        if row['loan_id'] in seen:
            reasons.append('duplicate')
        if row['rating'] is None:
            reasons.append('missing rating')
        if row['balance'] < 0:
            reasons.append('negative balance')
        if reasons:
            quarantine.append((row['loan_id'], reasons))
        else:
            clean.append(row)
        seen.add(row['loan_id'])
    return clean, quarantine


def reconcile(rows, ledger):
    """Per segment: (risk balance, ledger balance, difference, within tolerance)."""
    out = {}
    for s in SEGMENTS:
        risk = round(sum(r['balance'] for r in rows if r['segment'] == s), 2)
        diff = round(risk - ledger[s], 2)
        out[s] = (risk, ledger[s], diff, abs(diff) <= RECON_TOLERANCE * ledger[s])
    return out


def stage(row):
    if row['rating'] >= 7:
        return 3
    return 2 if row['rating'] - row['rating_orig'] >= 2 else 1


def ecl(row):
    seg = row['segment']
    ead = row['balance'] + CCF[seg] * max(0.0, row['limit'] - row['balance'])
    lgd = LGD_BASE[seg] * (1 - 0.5 * row['collateral'])
    pd = PD_BY_RATING[row['rating']]
    st = stage(row)
    if st == 3:
        return ead * lgd
    factor = LIFETIME[seg] if st == 2 else 1.0
    return ead * lgd * min(1.0, pd * factor)


def report(rows):
    """ECL by segment and stage, in thousands."""
    table = {s: {1: 0.0, 2: 0.0, 3: 0.0} for s in SEGMENTS}
    for r in rows:
        table[r['segment']][stage(r)] += ecl(r)
    return {s: {k: round(v / 1000, 1) for k, v in st.items()} for s, st in table.items()}


def total(rep):
    return round(sum(sum(v.values()) for v in rep.values()), 1)


class Bitemporal:
    """Each version of a loan row has a business date (as_of) and the time it was recorded."""

    def __init__(self):
        self.versions = []

    def record(self, rows, as_of, recorded_at):
        for r in rows:
            self.versions.append((r['loan_id'], as_of, recorded_at, dict(r)))

    def snapshot(self, as_of, known_at):
        latest = {}
        for loan_id, a, rec, row in self.versions:
            if a <= as_of and rec <= known_at:
                key = latest.get(loan_id)
                if key is None or (a, rec) >= key[0]:
                    latest[loan_id] = ((a, rec), row)
        return [row for _, row in sorted(latest.values(), key=lambda x: x[1]['loan_id'])]
