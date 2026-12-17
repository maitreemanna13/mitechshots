"""Master and reference data: probabilistic matching with review thresholds, and effective-dated reference data.

Part 1 generates customer records from three source systems with known true identities and realistic noise,
blocks them, scores pairs with Fellegi-Sunter weights, and measures precision, recall and the clerical review
queue for different thresholds. Part 2 holds reference data with effective dates so past reports can be rerun
with the codes that applied at the time. All people and codes are invented.
"""
import math
import random
from collections import defaultdict

FIRST = ['Asha', 'Ben', 'Chloe', 'Dev', 'Elena', 'Femi', 'Grace', 'Hugo', 'Ines', 'Jon', 'Kira', 'Liam', 'Maya',
         'Noor', 'Omar', 'Priya', 'Quinn', 'Rosa', 'Sami', 'Tara']
LAST = ['Rao', 'Hale', 'Okafor', 'Novak', 'Silva', 'Khan', 'Moreau', 'Weber', 'Costa', 'Brennan', 'Ito', 'Larsen',
        'Mensah', 'Petrov', 'Reyes', 'Shah', 'Varga', 'Young']
NICK = {'Elena': 'Lena', 'Jon': 'Jonathan', 'Sami': 'Samuel', 'Priya': 'Pri', 'Ben': 'Benjamin'}


def typo(s, rng):
    i = rng.randrange(len(s) - 1)
    return s[:i] + s[i + 1] + s[i] + s[i + 2:]


def generate(people=600, seed=7):
    rng = random.Random(seed)
    truth = []
    for pid in range(people):
        truth.append({'pid': pid, 'first': rng.choice(FIRST), 'last': rng.choice(LAST),
                      'dob': f'{rng.randrange(1950, 2004)}-{rng.randrange(1, 13):02d}-{rng.randrange(1, 29):02d}',
                      'postcode': f'{rng.choice("ABCDEFGH")}{rng.randrange(1, 30)} {rng.randrange(1, 10)}{rng.choice("ABCDEFGHJK")}{rng.choice("LMNPQRSTUW")}',
                      'email': None})
        p = truth[-1]
        if pid and rng.random() < 0.04:            # a twin of the previous person: same surname, birth date, address
            prev = truth[pid - 1]
            p.update(last=prev['last'], dob=prev['dob'], postcode=prev['postcode'],
                     first=rng.choice([f for f in FIRST if f != prev['first']]))
        p['email'] = f'{p["first"].lower()}.{p["last"].lower()}{rng.randrange(1, 99)}@example.com'
    records = []
    for src, share in [('core', 1.0), ('cards', 0.55), ('web', 0.45)]:
        for p in truth:
            if rng.random() > share:
                continue
            r = dict(p, source=src)
            u = rng.random()
            if u < 0.10:
                r['last'] = typo(r['last'], rng)
            elif u < 0.16 and r['first'] in NICK:
                r['first'] = NICK[r['first']]
            elif u < 0.22:
                r['postcode'] = f'{rng.choice("ABCDEFGH")}{rng.randrange(1, 30)} {rng.randrange(1, 10)}XY'   # moved house
            if rng.random() < (0.5 if src == 'core' else 0.1):
                r['email'] = None
            v = rng.random()
            if v < 0.02:
                d = r['dob']
                r['dob'] = d[:5] + d[8:10] + '-' + d[5:7] if int(d[8:10]) <= 12 else d   # day and month swapped
            elif v < 0.03:
                d = r['dob']
                r['dob'] = d[:2] + d[3] + d[2] + d[4:]                                   # year digits swapped
            records.append(r)
    return records


FIELDS = {   # field: (m = P(agree | same person), u = P(agree | different people in the block))
    'first': (0.92, 0.06), 'last': (0.88, 0.07), 'dob': (0.97, 0.02), 'postcode': (0.85, 0.01), 'email': (0.98, 0.001),
}


def weight(a, b):
    """Sum of log2 agreement or disagreement weights; missing values contribute nothing."""
    w = 0.0
    for f, (m, u) in FIELDS.items():
        if a[f] is None or b[f] is None:
            continue
        w += math.log2(m / u) if a[f] == b[f] else math.log2((1 - m) / (1 - u))
    return w


BLOCK_KEYS = {'birth year': lambda r: r['dob'][:4], 'surname and postcode': lambda r: (r['last'], r['postcode'])}


def pairs(records, keys=('birth year',)):
    """Only records that share a blocking key are compared. Several keys are unioned (each pair once)."""
    seen = set()
    for key in keys:
        blocks = defaultdict(list)
        for i, r in enumerate(records):
            blocks[BLOCK_KEYS[key](r)].append(i)
        for idx in blocks.values():
            for x in range(len(idx)):
                for y in range(x + 1, len(idx)):
                    if (idx[x], idx[y]) not in seen:
                        seen.add((idx[x], idx[y]))
                        yield idx[x], idx[y]


def evaluate(records, scored, upper, lower):
    """Pairs >= upper merge automatically, between lower and upper go to clerical review, below are non-matches.
    Review is assumed to be correct. Recall counts every true pair, including those blocking never compared."""
    per_person = defaultdict(int)
    for r in records:
        per_person[r['pid']] += 1
    true_pairs = sum(k * (k - 1) // 2 for k in per_person.values())   # including pairs blocking never compared
    auto = [(i, j) for i, j, w in scored if w >= upper]
    review = [(i, j) for i, j, w in scored if lower <= w < upper]
    auto_ok = sum(1 for i, j in auto if records[i]['pid'] == records[j]['pid'])
    review_true = sum(1 for i, j in review if records[i]['pid'] == records[j]['pid'])
    found = auto_ok + review_true
    return {'auto': len(auto), 'false_merges': len(auto) - auto_ok, 'review': len(review),
            'missed': true_pairs - found, 'precision': auto_ok / len(auto) if auto else 1.0,
            'recall': found / true_pairs, 'true_pairs': true_pairs}


# Part 2: effective-dated reference data (industry codes)
INDUSTRY = [   # code, label, valid from, valid to (exclusive), replaced by
    ('K64', 'Financial services', '2008-01-01', '2025-01-01', 'K64.1'),
    ('K64.1', 'Banking', '2025-01-01', '9999-12-31', None),
    ('K64.2', 'Holding companies and funds', '2025-01-01', '9999-12-31', None),
    ('J62', 'Computer programming', '2008-01-01', '9999-12-31', None),
    ('C10', 'Food manufacturing', '2008-01-01', '9999-12-31', None),
]


def label(code, as_of):
    for c, lab, start, end, _ in INDUSTRY:
        if c == code and start <= as_of < end:
            return lab
    return None


def current_code(code, as_of):
    """Follow replacements until the code is valid at as_of (None if it never becomes valid)."""
    seen = set()
    while code and code not in seen:
        seen.add(code)
        if label(code, as_of):
            return code
        code = next((r for c, _, _, _, r in INDUSTRY if c == code), None)
    return None
