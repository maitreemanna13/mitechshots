"""Critical data elements: choose them by impact, then hold them to stricter quality thresholds.

Candidate elements are scored on regulatory use, number of downstream consumers and financial materiality.
The top scorers become CDEs with owners and thresholds. Quality is measured on generated loan records, and each
report is rated by its weakest CDE. All names, figures and errors are illustrative.
"""
import random

REPORTS = {   # report: (regulatory, elements used)
    'capital (RWA)': (True, ['exposure_amount', 'risk_rating', 'collateral_value', 'counterparty_id']),
    'large exposures': (True, ['exposure_amount', 'counterparty_id', 'group_id']),
    'liquidity coverage': (True, ['maturity_date', 'exposure_amount', 'product_code']),
    'board KPIs': (False, ['exposure_amount', 'product_code', 'branch_code']),
    'marketing list': (False, ['email', 'branch_code', 'segment']),
}
ELEMENTS = {   # element: (downstream consumers, materiality 0-5)
    'exposure_amount': (64, 5), 'risk_rating': (22, 5), 'collateral_value': (15, 4), 'counterparty_id': (48, 4),
    'group_id': (9, 4), 'maturity_date': (18, 3), 'product_code': (40, 2), 'branch_code': (35, 1),
    'email': (6, 0), 'segment': (12, 1), 'phone': (3, 0), 'free_text_notes': (1, 0),
}
CDE_SCORE = 10


def score(element):
    reg = sum(1 for r, (is_reg, els) in REPORTS.items() if is_reg and element in els)
    other = sum(1 for r, (is_reg, els) in REPORTS.items() if not is_reg and element in els)
    consumers, materiality = ELEMENTS[element]
    return 3 * reg + other + consumers / 10 + materiality


def select_cdes(threshold=CDE_SCORE):
    ranked = sorted(ELEMENTS, key=score, reverse=True)
    return ranked, [e for e in ranked if score(e) >= threshold]


THRESHOLD_CDE, THRESHOLD_OTHER = 0.995, 0.95
VALID_RATINGS = {'1', '2', '3', '4', '5', '6', '7', 'D'}


def generate(n=5000, seed=13):
    """Loan records with realistic defects in a few fields."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        r = {'counterparty_id': f'C{rng.randrange(1, 1800):05d}', 'group_id': f'G{rng.randrange(1, 400):04d}',
             'exposure_amount': round(rng.lognormvariate(11, 1.2), 2), 'risk_rating': rng.choice('1234567'),
             'collateral_value': round(rng.lognormvariate(10.5, 1.3), 2),
             'maturity_date': f'20{rng.randrange(27, 45)}-{rng.randrange(1, 13):02d}-28',
             'product_code': rng.choice(['TL', 'RCF', 'MORT', 'CARD']), 'branch_code': f'B{rng.randrange(1, 90):03d}'}
        u = rng.random()
        if u < 0.012:
            r['risk_rating'] = rng.choice(['', 'NR', '9'])           # unrated or invalid after a source change
        elif u < 0.016:
            r['collateral_value'] = None
        elif u < 0.0175:
            r['exposure_amount'] = -r['exposure_amount']             # sign flipped by a bad mapping
        if rng.random() < 0.03:
            r['branch_code'] = ''
        rows.append(r)
    return rows


CHECKS = {
    'exposure_amount': lambda v: v is not None and v >= 0,
    'risk_rating': lambda v: v in VALID_RATINGS,
    'collateral_value': lambda v: v is not None and v >= 0,
    'counterparty_id': lambda v: bool(v) and v.startswith('C'),
    'group_id': lambda v: bool(v),
    'maturity_date': lambda v: bool(v) and v[:4] >= '2026',
    'product_code': lambda v: v in {'TL', 'RCF', 'MORT', 'CARD'},
    'branch_code': lambda v: bool(v),
}


def quality(rows):
    return {e: sum(1 for r in rows if f(r.get(e))) / len(rows) for e, f in CHECKS.items()}


def report_status(q, cdes):
    """A report is only as good as its weakest element; CDEs must meet the stricter threshold."""
    out = {}
    for rep, (_, els) in REPORTS.items():
        fails = [e for e in els if e in q and q[e] < (THRESHOLD_CDE if e in cdes else THRESHOLD_OTHER)]
        weakest = min((q[e], e) for e in els if e in q) if any(e in q for e in els) else None
        out[rep] = (fails, weakest)
    return out
