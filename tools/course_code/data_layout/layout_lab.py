"""Physical layout lab: partition pruning, over-partitioning, bucketed joins, partial indexes and an incrementally
refreshed summary table.

    python layout_lab.py

Everything is measured in deterministic counts (files opened, bytes read, rows moved), never in time. Files are
written to a temporary folder in Hive-style layout (txn_month=2026-03/region=North/part-0.csv), as Spark, Hive,
Trino and most lakehouse tools do, and deleted at the end. All data is synthetic.
"""
import csv
import io
import os
import random
import shutil
import sqlite3
import tempfile
import zlib
from collections import defaultdict

REGIONS = ['North', 'South', 'East', 'West']
N_ACCOUNTS, N_TXNS = 400, 24000


def make_data():
    rnd = random.Random(7)
    accounts = [(a, REGIONS[a % 4], rnd.choice(['retail', 'business'])) for a in range(1, N_ACCOUNTS + 1)]
    txns = []
    for t in range(1, N_TXNS + 1):
        a = rnd.randint(1, N_ACCOUNTS)
        m = rnd.randint(1, 12)
        txns.append((t, a, f'2026-{m:02d}-{rnd.randint(1, 28):02d}', REGIONS[a % 4], round(rnd.uniform(-300, 300), 2)))
    return accounts, txns


def csv_bytes(rows):
    buf = io.StringIO()
    csv.writer(buf, lineterminator='\n').writerows(rows)
    return buf.getvalue().encode('utf-8')


def write_partitioned(root, txns, keys):
    """keys: list of (name, function(row)) defining the partition path. Returns number of files written."""
    groups = defaultdict(list)
    for r in txns:
        groups[tuple(f'{k}={f(r)}' for k, f in keys)].append(r)
    for parts, rows in groups.items():
        d = os.path.join(root, *parts)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'part-0.csv'), 'wb') as fh:
            fh.write(csv_bytes(rows))
    return len(groups)


def scan(root, predicate=None):
    """Reads files under root. predicate(path_parts) -> bool prunes whole folders by their key=value names.
    Returns (files opened, bytes read, rows read)."""
    files = nbytes = rows = 0
    for d, _, names in sorted(os.walk(root)):
        parts = dict(p.split('=', 1) for p in os.path.relpath(d, root).split(os.sep) if '=' in p)
        for n in sorted(names):
            if predicate and not predicate(parts):
                continue
            data = open(os.path.join(d, n), 'rb').read()
            files += 1
            nbytes += len(data)
            rows += data.count(b'\n')
    return files, nbytes, rows


def bucket(key, n):
    return zlib.crc32(str(key).encode()) % n


def partitioning(tmp, txns):
    print('1. Partition pruning: March, North region')
    flat = os.path.join(tmp, 'flat')
    os.makedirs(flat)
    with open(os.path.join(flat, 'part-0.csv'), 'wb') as fh:
        fh.write(csv_bytes(txns))
    by_month = os.path.join(tmp, 'by_month')
    n_month = write_partitioned(by_month, txns, [('txn_month', lambda r: r[2][:7])])
    by_mr = os.path.join(tmp, 'by_month_region')
    n_mr = write_partitioned(by_mr, txns, [('txn_month', lambda r: r[2][:7]), ('region', lambda r: r[3])])
    want = sum(1 for r in txns if r[2][:7] == '2026-03' and r[3] == 'North')
    for label, root, pred in [
        ('unpartitioned (1 file)', flat, None),
        (f'by txn_month ({n_month} folders), prune on month', by_month, lambda p: p['txn_month'] == '2026-03'),
        (f'by txn_month/region ({n_mr} folders), prune on both', by_mr,
         lambda p: p['txn_month'] == '2026-03' and p['region'] == 'North'),
        ('by txn_month/region, predicate not mapped to partition columns', by_mr, None),
    ]:
        f, b, r = scan(root, pred)
        print(f'  {label}: {f} files, {b} bytes, {r} rows read')
    print(f'  rows the query needs: {want}\n')


def over_partitioning(tmp, txns):
    print('2. Over-partitioning: partition by month and account')
    root = os.path.join(tmp, 'by_month_account')
    n = write_partitioned(root, txns, [('txn_month', lambda r: r[2][:7]), ('account_id', lambda r: r[1])])
    f, b, r = scan(root)
    print(f'  {n} files for {r} rows: {r / n:.1f} rows and {b / n:.0f} bytes per file on average')
    f2, b2, _ = scan(root, lambda p: p['txn_month'] == '2026-03')
    print(f'  a one-month query now opens {f2} files ({b2} bytes)\n')


def bucketing(accounts, txns, n_buckets=8):
    print(f'3. Bucketed join: transactions to accounts on account_id, {n_buckets} buckets')
    tb, ab = defaultdict(list), defaultdict(list)
    for r in txns:
        tb[bucket(r[1], n_buckets)].append(r)
    for a in accounts:
        ab[bucket(a[0], n_buckets)].append(a)
    # unbucketed: both sides are shuffled (repartitioned) by the join key before joining
    print(f'  not bucketed: shuffle {len(txns)} transaction rows + {len(accounts)} account rows')
    # bucketed the same way on the same key: bucket i joins bucket i, nothing moves
    joined = 0
    for i in range(n_buckets):
        idx = {a[0]: a for a in ab[i]}
        joined += sum(1 for r in tb[i] if r[1] in idx)
    print(f'  both bucketed by account_id into {n_buckets}: shuffle 0 rows; {joined} joined rows')
    sizes = sorted(len(tb[i]) for i in range(n_buckets))
    print(f'  transaction rows per bucket: smallest {sizes[0]}, largest {sizes[-1]}')
    print()


def summary_tables(txns):
    print('4. Materialised summary with incremental refresh (SQLite)')
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE txn (txn_id INTEGER PRIMARY KEY, account_id INT, txn_date TEXT, region TEXT, '
                'amount NUMERIC, status TEXT)')
    con.execute('CREATE TABLE daily_region (txn_date TEXT, region TEXT, n INT, total NUMERIC, '
                'PRIMARY KEY (txn_date, region))')
    con.execute('CREATE TABLE refresh_log (high_water INT)')
    rows = [r + ('open' if r[0] % 50 == 0 else 'settled',) for r in txns]
    first, rest = rows[:20000], rows[20000:]
    con.executemany('INSERT INTO txn VALUES (?, ?, ?, ?, ?, ?)', first)

    def refresh():
        hw = con.execute('SELECT COALESCE(MAX(high_water), 0) FROM refresh_log').fetchone()[0]
        new = con.execute('SELECT COUNT(*), COALESCE(MAX(txn_id), ?) FROM txn WHERE txn_id > ?', (hw, hw)).fetchone()
        con.execute('''INSERT INTO daily_region (txn_date, region, n, total)
                       SELECT txn_date, region, COUNT(*), SUM(amount) FROM txn WHERE txn_id > ?
                       GROUP BY txn_date, region
                       ON CONFLICT (txn_date, region) DO UPDATE SET n = n + excluded.n,
                                                                  total = total + excluded.total''', (hw,))
        con.execute('INSERT INTO refresh_log VALUES (?)', (new[1],))
        return new[0]

    print(f'  initial refresh processed {refresh()} rows')
    con.executemany('INSERT INTO txn VALUES (?, ?, ?, ?, ?, ?)', rest)
    print(f'  incremental refresh processed {refresh()} rows (only rows above the high-water mark)')
    full = con.execute('SELECT txn_date, region, COUNT(*), ROUND(SUM(amount), 2) FROM txn GROUP BY 1, 2 '
                       'ORDER BY 1, 2').fetchall()
    inc = con.execute('SELECT txn_date, region, n, ROUND(total, 2) FROM daily_region ORDER BY 1, 2').fetchall()
    print(f'  summary rows: {len(inc)}; identical to a full recompute: {full == inc}')
    con.execute("UPDATE txn SET amount = amount + 100 WHERE txn_id = 5")
    full2 = con.execute('SELECT ROUND(SUM(amount), 2) FROM txn').fetchone()[0]
    inc2 = con.execute('SELECT ROUND(SUM(total), 2) FROM daily_region').fetchone()[0]
    print(f'  after an UPDATE to an old row: summary total differs from source by {round(full2 - inc2, 2)} '
          '(append-only refresh cannot see updates)\n')

    print('5. Partial index: only open transactions')
    con.execute("CREATE INDEX ix_open ON txn(account_id) WHERE status = 'open'")
    n_open = con.execute("SELECT COUNT(*) FROM txn WHERE status = 'open'").fetchone()[0]
    print(f'  index holds {n_open} of {len(rows)} rows')
    for sql in ["SELECT txn_id FROM txn WHERE status = 'open' AND account_id = 12",
                "SELECT txn_id FROM txn WHERE status = 'settled' AND account_id = 12"]:
        detail = ' | '.join(r[3] for r in con.execute('EXPLAIN QUERY PLAN ' + sql))
        print(f"  {sql.split('WHERE ')[1]}: {detail}")


def main():
    accounts, txns = make_data()
    print(f'Synthetic data: {len(accounts)} accounts, {len(txns)} transactions in 2026.\n')
    tmp = tempfile.mkdtemp(prefix='layout_lab_')
    try:
        partitioning(tmp, txns)
        over_partitioning(tmp, txns)
    finally:
        shutil.rmtree(tmp)
    bucketing(accounts, txns)
    summary_tables(txns)


if __name__ == '__main__':
    main()
