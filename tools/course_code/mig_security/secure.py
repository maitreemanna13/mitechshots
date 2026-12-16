"""Security and compliance during migration: find personal data, tokenise it so joins still work, and check
residency and encryption before anything moves.

All data is synthetic: example.com addresses, UK drama-range phone numbers (07700 900xxx) and generated card
numbers that pass the Luhn check but belong to no one. The key below is a demo value; real keys live in a key
management service and never in code.
"""
import hashlib
import hmac
import re

DEMO_KEY = b'demo-key-not-for-real-use'


class Rng:
    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return (self.x >> 16) % n


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def luhn_complete(prefix):
    return next(prefix + str(c) for c in range(10) if luhn_ok(prefix + str(c)))


def customers(n=500, seed=8):
    r, out = Rng(seed), []
    for i in range(n):
        ref = str(10000 + (i * 7919 + 4111) % 90000)   # unique: 7919 and 90,000 share no factor
        out.append({'customer_ref': ref, 'email': f'user{i}@example.com', 'phone': f'07700 900{r.next(1000):03d}',
                    'card': luhn_complete('4000' + ''.join(str(r.next(10)) for _ in range(11))),
                    'birth_year': str(1940 + r.next(65)), 'segment': ('retail', 'sme', 'corporate')[r.next(3)],
                    'notes': 'call back' if r.next(5) == 0 else ''})
    return out


def claims(custs, n=1500, seed=9):
    r = Rng(seed)
    return [{'claim_id': str(i + 1), 'customer_ref': custs[r.next(len(custs))]['customer_ref'],
             'amount': f'{r.next(500000) / 100:.2f}'} for i in range(n)]


PATTERNS = {
    'email': re.compile(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', re.I),
    'uk phone': re.compile(r'^0\d{4} ?\d{6}$'),
    'card number': re.compile(r'^\d{13,19}$'),
}


def scan(rows, threshold=0.8):
    """Classifies columns by the share of non-empty values matching a pattern (cards must also pass Luhn).
    Returns {column: (kind, share)} for columns at or above the threshold."""
    found = {}
    for col in rows[0]:
        values = [row[col] for row in rows if row[col]]
        for kind, pat in PATTERNS.items():
            hits = sum(1 for v in values if pat.match(v) and (kind != 'card number' or luhn_ok(v)))
            if values and hits / len(values) >= threshold:
                found[col] = (kind, hits / len(values))
    return found


def token(value, key=DEMO_KEY):
    """Deterministic keyed token: the same input gives the same token, so joins still work; without the key
    nobody can rebuild the mapping."""
    return 'tok_' + hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:16]


def plain_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def protect(rows, columns, fn):
    return [{c: (fn(v) if c in columns else v) for c, v in row.items()} for row in rows]


def join_count(custs, clms):
    refs = {c['customer_ref'] for c in custs}
    return sum(1 for c in clms if c['customer_ref'] in refs)


def dictionary_attack(hashes, space, fn):
    """Hashes every candidate in a small space (here every 5-digit reference) and looks the targets up."""
    table = {fn(str(c)): str(c) for c in space}
    return sum(1 for h in hashes if h in table)


DATASETS = [
    # name, contains personal data, target region, encrypted at rest with customer key, TLS in transit
    ('claims', True, 'eu-west-2', True, True),
    ('customers', True, 'eu-west-2', True, True),
    ('marketing events', True, 'us-east-1', True, True),
    ('reference rates', False, 'us-east-1', False, True),
    ('call recordings', True, 'eu-west-2', False, True),
    ('broker extract', True, 'eu-west-2', True, False),
]
ALLOWED_REGIONS_FOR_PERSONAL_DATA = {'eu-west-2', 'eu-west-1'}


def controls(datasets=DATASETS):
    """Pre-migration control checks. Returns [(dataset, failed checks)]."""
    out = []
    for name, personal, region, cmk, tls in datasets:
        fails = []
        if personal and region not in ALLOWED_REGIONS_FOR_PERSONAL_DATA:
            fails.append(f'residency: personal data to {region}')
        if personal and not cmk:
            fails.append('encryption at rest: no customer-managed key')
        if not tls:
            fails.append('encryption in transit: TLS off')
        out.append((name, fails))
    return out
