"""Why Athena (and Redshift Spectrum) costs depend on format, partitioning and the columns a query reads.

Athena bills by bytes scanned, with a 10 MB minimum per query. This model measures real compressed sizes with the
standard library: row-oriented CSV compressed as a whole (like .csv.gz), and a columnar layout where each column of
each day is compressed on its own (a stand-in for Parquet column chunks). Real Parquet uses encodings that usually
compress better still; the shape of the result, not the exact ratio, is the lesson.
"""
import gzip
import zlib

COLUMNS = ['claim_id', 'policy_id', 'customer_id', 'claim_date', 'region', 'status', 'amount', 'notes']
MIN_BILLED = 10 * 1024 * 1024


def claims(days=30, per_day=4000):
    rows, x = [], 99
    regions, statuses = ['north', 'south', 'east', 'west'], ['open', 'paid', 'rejected']
    for d in range(days):
        for i in range(per_day):
            x = (x * 1103515245 + 12345) % 2**31
            rows.append({'claim_id': f'C{d:02d}{i:05d}', 'policy_id': f'P{x % 50000:05d}',
                         'customer_id': f'U{x % 20000:05d}', 'claim_date': f'2026-11-{d + 1:02d}',
                         'region': regions[x % 4], 'status': statuses[(x >> 3) % 3],
                         'amount': f'{(x % 900000) / 100:.2f}',
                         'notes': f'claim submitted via {["app", "web", "broker"][x % 3]} channel ref {x % 99991}'})
    return rows


def csv_bytes(rows):
    """Bytes per day of gzip CSV, keyed by day."""
    by_day = {}
    for r in rows:
        by_day.setdefault(r['claim_date'], []).append(','.join(r[c] for c in COLUMNS))
    return {d: len(gzip.compress('\n'.join(lines).encode(), mtime=0)) for d, lines in by_day.items()}


def columnar_bytes(rows):
    """Bytes per (day, column), each column compressed separately."""
    by_day = {}
    for r in rows:
        by_day.setdefault(r['claim_date'], []).append(r)
    return {(d, c): len(zlib.compress('\n'.join(r[c] for r in rs).encode(), 6))
            for d, rs in by_day.items() for c in COLUMNS}


def scanned(rows, fmt, days=None, columns=None):
    """Bytes a query would scan. days=None: no partition filter. columns=None: all columns (SELECT *)."""
    if fmt == 'csv':
        sizes = csv_bytes(rows)
        return sum(v for d, v in sizes.items() if days is None or d in days)   # rows: all columns read
    sizes = columnar_bytes(rows)
    return sum(v for (d, c), v in sizes.items()
               if (days is None or d in days) and (columns is None or c in columns))


def billed(nbytes):
    return max(nbytes, MIN_BILLED)
