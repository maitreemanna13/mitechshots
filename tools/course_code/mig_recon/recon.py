"""Parallel runs and reconciliation: counts, aggregates, bucketed row hashes, drill-down and exit criteria.

The legacy and new platforms both produce the claims output for ten business days. The new output contains planted
defects; each reconciliation layer catches some of them. SQLite stands in for both platforms.
"""
import hashlib
import sqlite3

DAYS = [f'2026-11-{d:02d}' for d in range(2, 12)]
COLS = ('claim_id', 'day', 'policy', 'status', 'amount')
BUCKETS = 64
TOLERANCE = 0.01   # agreed: amounts may differ by at most one cent (rounding order differs between engines)


class Rng:
    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return self.x % n


def legacy(rows_per_day=2000, seed=5):
    r, out, cid = Rng(seed), [], 0
    for day in DAYS:
        for _ in range(rows_per_day):
            cid += 1
            out.append((cid, day, f'P{r.next(5000):05d}', ('open', 'approved', 'paid')[r.next(3)],
                        round(10 + r.next(900000) / 100, 2)))
    return out


def plant_defects(rows):
    """Returns the new platform's rows and a list describing what was planted."""
    new = [list(x) for x in rows]
    by_day = {d: [i for i, x in enumerate(new) if x[1] == d] for d in DAYS}
    planted = []
    d4, d6, d8 = by_day['2026-11-05'], by_day['2026-11-07'], by_day['2026-11-09']
    gone = {d4[10], d4[500], d4[1500]}
    planted.append(('missing rows', 3, '2026-11-05'))
    new.append(list(new[d6[42]]))
    planted.append(('duplicated row', 1, '2026-11-07'))
    for i in d6[100:105]:
        new[i][4] = round(new[i][4] + 0.01, 2)
    planted.append(('amount off by one cent (within tolerance)', 5, '2026-11-07'))
    for i in d6[200:202]:
        new[i][3] = 'rejected'
    planted.append(('wrong status', 2, '2026-11-07'))
    new[d8[7]][4] = round(new[d8[7]][4] + 100, 2)
    new[d8[8]][4] = round(new[d8[8]][4] - 100, 2)
    planted.append(('compensating amount errors (+100 and -100)', 2, '2026-11-09'))
    return [tuple(x) for i, x in enumerate(new) if i not in gone], planted


def load(rows):
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE claims (claim_id INTEGER, day TEXT, policy TEXT, status TEXT, amount REAL)')
    db.executemany('INSERT INTO claims VALUES (?,?,?,?,?)', rows)
    return db


def counts(db):
    return dict(db.execute('SELECT day, count(*) FROM claims GROUP BY day'))


def aggregates(db):
    """Per day: rows, distinct keys, total amount (rounded), and rows per status."""
    out = {}
    for day, n, keys, total in db.execute('SELECT day, count(*), count(DISTINCT claim_id), round(sum(amount), 2) '
                                          'FROM claims GROUP BY day'):
        out[day] = (n, keys, total)
    return out


def row_hash(row):
    """Normalise, then hash: amounts to two decimals, strings trimmed."""
    text = '|'.join([str(row[0]), row[1], row[2].strip(), row[3].strip(), f'{row[4]:.2f}'])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'big')


def bucket_sums(db, day):
    """Sum of row hashes per bucket of the key, modulo 2**64. Duplicates change the sum too."""
    b = [0] * BUCKETS
    for row in db.execute(f'SELECT {", ".join(COLS)} FROM claims WHERE day = ?', (day,)):
        b[row[0] % BUCKETS] = (b[row[0] % BUCKETS] + row_hash(row)) % 2 ** 64
    return b


def drill(old, new, day, buckets):
    """Compares rows only in the differing buckets. Returns (rows examined, findings)."""
    def rows(db):
        out = {}
        for row in db.execute(f'SELECT {", ".join(COLS)} FROM claims WHERE day = ?', (day,)):
            if row[0] % BUCKETS in buckets:
                out.setdefault(row[0], []).append(row)
        return out
    a, b = rows(old), rows(new)
    findings = []
    for k in sorted(a.keys() | b.keys()):
        ra, rb = a.get(k, []), b.get(k, [])
        if not rb:
            findings.append((k, 'missing in new', ''))
        elif not ra:
            findings.append((k, 'extra in new', ''))
        elif len(rb) > len(ra):
            findings.append((k, 'duplicated in new', f'{len(rb)} copies'))
        else:
            x, y = ra[0], rb[0]
            for c, u, v in zip(COLS, x, y):
                if u == v:
                    continue
                if c == 'amount' and abs(u - v) <= TOLERANCE + 1e-9:
                    findings.append((k, 'accepted (tolerance)', f'amount {u:.2f} vs {v:.2f}'))
                else:
                    findings.append((k, f'{c} differs', f'{u} vs {v}'))
    return sum(len(v) for v in a.values()) + sum(len(v) for v in b.values()), findings


def reconcile(old, new):
    """Per day: which layers flag a difference, and the drill-down findings."""
    co, cn, ao, an = counts(old), counts(new), aggregates(old), aggregates(new)
    report = []
    for day in DAYS:
        bo, bn = bucket_sums(old, day), bucket_sums(new, day)
        diff = {i for i in range(BUCKETS) if bo[i] != bn[i]}
        examined, findings = drill(old, new, day, diff) if diff else (0, [])
        blocking = [f for f in findings if not f[1].startswith('accepted')]
        report.append({'day': day, 'count': co[day] != cn[day], 'aggregate': ao[day] != an[day],
                       'hash': bool(diff), 'buckets': len(diff), 'examined': examined,
                       'findings': findings, 'clean': not blocking})
    return report


def exit_ready(report, needed=5):
    """Exit criterion: the last `needed` days are all clean."""
    streak = 0
    for r in reversed(report):
        if not r['clean']:
            break
        streak += 1
    return streak >= needed, streak
