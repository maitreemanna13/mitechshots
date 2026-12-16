"""A teaching model of row and columnar layouts. Values are encoded as text so byte counts are easy to follow.
Real formats (Parquet, ORC) add encodings, compression, nested types and richer metadata."""

COLUMNS = ['claim_id', 'policy_id', 'claim_date', 'region', 'status', 'amount', 'adjuster', 'notes']


def make_claims(n, seed=7):
    import random
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        rows.append({
            'claim_id': f'C{i:07d}', 'policy_id': f'P{rnd.randrange(50_000):06d}',
            'claim_date': f'2026-{1 + i * 12 // n:02d}-{1 + rnd.randrange(28):02d}',
            'region': rnd.choice(['north', 'south', 'east', 'west']),
            'status': rnd.choice(['open', 'paid', 'closed', 'rejected']),
            'amount': str(rnd.randrange(100, 50_000)),
            'adjuster': f'adj{rnd.randrange(40):02d}',
            'notes': 'x' * rnd.randrange(20, 120)})
    return rows


def size(value):
    return len(value.encode()) + 1          # one separator byte per value


class RowFile:
    def __init__(self, rows):
        self.rows = rows

    def bytes_read(self, columns):
        return sum(size(r[c]) for r in self.rows for c in COLUMNS)   # every row is read whole


class ColumnFile:
    """Rows split into row groups; each group stores each column separately with min/max statistics."""

    def __init__(self, rows, group_rows):
        self.groups = []
        for start in range(0, len(rows), group_rows):
            chunk = rows[start:start + group_rows]
            cols = {c: [r[c] for r in chunk] for c in COLUMNS}
            stats = {c: (min(v), max(v)) for c, v in cols.items()}
            self.groups.append((cols, stats))

    def scan(self, columns, where=None):
        """where = (column, low, high), inclusive. Returns (matching rows, bytes read, groups read, groups skipped)."""
        read = skipped = nbytes = 0
        out = []
        for cols, stats in self.groups:
            if where:
                c, lo, hi = where
                mn, mx = stats[c]
                if mx < lo or mn > hi:
                    skipped += 1
                    continue
            read += 1
            need = set(columns) | ({where[0]} if where else set())
            nbytes += sum(size(v) for c in need for v in cols[c])
            for i in range(len(cols[COLUMNS[0]])):
                if not where or where[1] <= cols[where[0]][i] <= where[2]:
                    out.append({c: cols[c][i] for c in columns})
        return out, nbytes, read, skipped
