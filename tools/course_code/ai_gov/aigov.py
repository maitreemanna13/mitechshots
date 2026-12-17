"""Governance for AI applications and AI-generated data.

1. An inventory of AI use cases, tiered by risk, with the controls each tier needs (a simplified scheme inspired
   by risk-based laws such as the EU AI Act; not legal advice).
2. A retrieval step for a RAG assistant: without permission filtering it returns documents the user may not see.
3. AI-generated values (a simulated extraction model) carry provenance, pass validation gates, and low-confidence
   values go to people. Downstream metrics report how much of their input was generated, and generated rows are
   kept out of training data.
No real model is called; outputs are simulated deterministically.
"""
import random
import re

# ---------------------------------------------------------------- 1. inventory and tiers
USE_CASES = [   # name, decision affects people?, domain, autonomy, uses personal data?
    ('credit decision assistant', True, 'credit', 'recommends', True),
    ('policy Q&A for staff', False, 'internal', 'informs', False),
    ('complaint summariser', True, 'service', 'informs', True),
    ('marketing copy generator', False, 'marketing', 'drafts', False),
    ('fraud alert triage', True, 'fraud', 'recommends', True),
    ('emotion detection on calls', True, 'employment', 'decides', True),
]
CONTROLS = {
    'high': ['documented risk assessment', 'human oversight of each decision', 'bias and accuracy testing',
             'logging and traceability', 'model card and data sheet', 'incident process'],
    'limited': ['disclose AI use to users', 'logging', 'evaluation before release'],
    'minimal': ['register in inventory'],
    'not allowed': ['do not build: escalate to the AI risk committee'],
}


def tier(affects_people, domain, autonomy, personal):
    if domain == 'employment' and autonomy == 'decides':
        return 'not allowed'      # e.g. inferring emotions of staff: treated as prohibited in this policy
    if affects_people and domain in {'credit', 'employment', 'insurance'}:
        return 'high'
    if affects_people or personal:
        return 'limited'
    return 'minimal'


# ---------------------------------------------------------------- 2. permission-aware retrieval
DOCS = [   # id, groups allowed, text
    ('pol-001', {'all_staff'}, 'Expense policy: claims over 500 need manager approval.'),
    ('pol-002', {'all_staff'}, 'Travel policy: book economy for flights under six hours.'),
    ('hr-101', {'hr'}, 'Salary bands 2027: grade 7 from 85,000 to 110,000; bonus pool 12 percent.'),
    ('risk-220', {'risk'}, 'Watchlist: counterparties under enhanced review include Lim Capital.'),
    ('pol-003', {'all_staff'}, 'Bonus policy: bonus is paid in March subject to performance rating.'),
    ('legal-9', {'legal'}, 'Litigation hold: preserve all records for customers C0042 and C0117.'),
]
USERS = {'ana': {'all_staff'}, 'hr_lee': {'all_staff', 'hr'}, 'rik': {'all_staff', 'risk'}}


def words(s):
    return set(re.findall(r'[a-z0-9]+', s.lower()))


def retrieve(query, user=None, k=2):
    """Rank by shared words. With a user, filter by document permissions BEFORE ranking."""
    docs = [d for d in DOCS if user is None or d[1] & USERS[user]]
    scored = sorted(((len(words(query) & words(text)), i) for i, _, text in docs), reverse=True)
    return [i for s, i in scored[:k] if s > 0]


def leaks(query, user):
    allowed = {i for i, g, _ in DOCS if g & USERS[user]}
    return [i for i in retrieve(query) if i not in allowed]


# ---------------------------------------------------------------- 3. AI-generated data with provenance
MODEL = {'name': 'doc-extractor', 'version': '2026-11', 'prompt': 'extract-income-v3'}


def extract(n=500, seed=11):
    """Simulated extraction of declared annual income from loan applications: value, confidence, truth."""
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        truth = round(rng.lognormvariate(10.6, 0.5), -2)
        conf = rng.betavariate(8, 1.5)
        value = truth
        if conf < 0.6 and rng.random() < 0.5:
            value = truth * rng.choice([10, 0.1, 12])          # misread units or monthly as annual
        elif rng.random() < 0.02:
            value = truth * rng.choice([10, 12])               # confident and wrong
        rows.append({'app': i, 'income': value, 'confidence': round(conf, 3), 'truth': truth,
                     'provenance': dict(MODEL, generated=True)})
    return rows


def gate(row, min_conf=0.8, lo=5_000, hi=1_000_000):
    if not lo <= row['income'] <= hi:
        return 'reject'
    if row['confidence'] < min_conf:
        return 'human review'
    return 'accept'


def outcomes(rows, **kw):
    out = {'accept': [0, 0], 'human review': [0, 0], 'reject': [0, 0]}   # [count, wrong]
    for r in rows:
        g = gate(r, **kw)
        out[g][0] += 1
        out[g][1] += r['income'] != r['truth']
    return out


def training_set(rows, human_rows):
    """Exclude AI-generated values from future training data unless a person confirmed them."""
    return [r for r in rows if not r['provenance'].get('generated')] + human_rows
