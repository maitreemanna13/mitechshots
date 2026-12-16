"""Backfill, incremental loads and change data capture (CDC), with SQLite standing in for source and target.

The source keeps changing while the backfill runs. Triggers write every change to a log, as log-based CDC tools
(AWS DMS, Debezium, Oracle GoldenGate) do from the redo or binary log. The question is where the log must start.
"""
import sqlite3

COLS = ('id', 'policy', 'amount_cents', 'status', 'updated_at')
STATUSES = ('open', 'approved', 'paid', 'rejected')


class Rng:
    """A small linear congruential generator, so every run is identical."""
    def __init__(self, seed):
        self.x = seed

    def next(self, n):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return self.x % n


def source(rows=5000, seed=11):
    """Source database: claims rows, then triggers that log every later change."""
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE claims (id INTEGER PRIMARY KEY, policy TEXT, amount_cents INTEGER, status TEXT, updated_at INTEGER)')
    db.execute('CREATE TABLE clock (t INTEGER)')
    db.execute('INSERT INTO clock VALUES (0)')
    r = Rng(seed)
    db.executemany('INSERT INTO claims VALUES (?,?,?,?,0)',
                   [(i, f'P{r.next(900):04d}', 1000 + r.next(500000), STATUSES[r.next(2)]) for i in range(1, rows + 1)])
    db.execute('CREATE TABLE cdc_log (seq INTEGER PRIMARY KEY AUTOINCREMENT, op TEXT, id INTEGER, policy TEXT, '
               'amount_cents INTEGER, status TEXT, updated_at INTEGER)')
    new = 'NEW.id, NEW.policy, NEW.amount_cents, NEW.status, NEW.updated_at'
    db.executescript(f'''
        CREATE TRIGGER log_i AFTER INSERT ON claims BEGIN INSERT INTO cdc_log VALUES (NULL, 'I', {new}); END;
        CREATE TRIGGER log_u AFTER UPDATE ON claims BEGIN INSERT INTO cdc_log VALUES (NULL, 'U', {new}); END;
        CREATE TRIGGER log_d AFTER DELETE ON claims BEGIN
            INSERT INTO cdc_log VALUES (NULL, 'D', OLD.id, NULL, NULL, NULL, NULL); END;''')
    return db


def tick(db):
    db.execute('UPDATE clock SET t = t + 1')
    return db.execute('SELECT t FROM clock').fetchone()[0]


def churn(db, r, n):
    """n application changes: 60% updates, 25% inserts, 15% deletes."""
    for _ in range(n):
        t, k = tick(db), r.next(100)
        top = db.execute('SELECT max(id) FROM claims').fetchone()[0]
        victim = db.execute('SELECT id FROM claims WHERE id >= ? ORDER BY id LIMIT 1', (1 + r.next(top),)).fetchone()[0]
        if k < 60:
            db.execute('UPDATE claims SET status = ?, amount_cents = amount_cents + ?, updated_at = ? WHERE id = ?',
                       (STATUSES[r.next(4)], r.next(10000), t, victim))
        elif k < 85:
            db.execute('INSERT INTO claims VALUES (?,?,?,?,?)', (top + 1, f'P{r.next(900):04d}', 1000 + r.next(500000), 'open', t))
        else:
            db.execute('DELETE FROM claims WHERE id = ?', (victim,))


def target():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE claims (id INTEGER PRIMARY KEY, policy TEXT, amount_cents INTEGER, status TEXT, updated_at INTEGER)')
    return db


def last_seq(db):
    return db.execute('SELECT coalesce(max(seq), 0) FROM cdc_log').fetchone()[0]


def backfill(src, tgts, chunk, r, changes_per_chunk):
    """Copies in primary-key chunks into every target; the application keeps changing the source between chunks.
    The upper key is fixed when the backfill starts: rows inserted later are CDC's job, otherwise the backfill can
    chase new inserts for ever. Returns the number of chunks."""
    hi = src.execute('SELECT max(id) FROM claims').fetchone()[0]
    lo, chunks = 0, 0
    while True:
        rows = src.execute(f'SELECT {", ".join(COLS)} FROM claims WHERE id > ? AND id <= ? ORDER BY id LIMIT ?',
                           (lo, hi, chunk)).fetchall()
        if not rows:
            return chunks
        for t in tgts:
            t.executemany('INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?)', rows)
        lo, chunks = rows[-1][0], chunks + 1
        churn(src, r, changes_per_chunk)


def apply_log(src, tgt, after_seq):
    """Replays changes after a position. Upsert of the after-image and delete by key are idempotent, so replaying
    changes the target already has is harmless. Returns (changes applied, last position)."""
    rows = src.execute('SELECT seq, op, id, policy, amount_cents, status, updated_at FROM cdc_log WHERE seq > ? '
                       'ORDER BY seq', (after_seq,)).fetchall()
    for seq, op, *image in rows:
        if op == 'D':
            tgt.execute('DELETE FROM claims WHERE id = ?', (image[0],))
        else:
            tgt.execute('INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?)', image)
    return len(rows), (rows[-1][0] if rows else after_seq)


def pull_since(src, tgt, watermark):
    """Timestamp-watermark incremental load: rows with updated_at after the watermark. Deletes are invisible."""
    rows = src.execute(f'SELECT {", ".join(COLS)} FROM claims WHERE updated_at > ?', (watermark,)).fetchall()
    tgt.executemany('INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?)', rows)
    return len(rows)


def diff(src, tgt):
    """(missing in target, extra in target, different values)."""
    a = {row[0]: row for row in src.execute(f'SELECT {", ".join(COLS)} FROM claims')}
    b = {row[0]: row for row in tgt.execute(f'SELECT {", ".join(COLS)} FROM claims')}
    return (len(a.keys() - b.keys()), len(b.keys() - a.keys()),
            sum(1 for k in a.keys() & b.keys() if a[k] != b[k]))


def run(rows=5000, chunk=500, changes_per_chunk=40, after=300, seed=11):
    """Backfills three targets at once, then catches each up a different way. Returns a dict of results."""
    src, r = source(rows, seed), Rng(seed + 1)
    start_seq = last_seq(src)                       # CDC position taken BEFORE the backfill starts
    start_clock = src.execute('SELECT t FROM clock').fetchone()[0]
    a, b, c = target(), target(), target()
    chunks = backfill(src, [a, b, c], chunk, r, changes_per_chunk)
    end_seq = last_seq(src)                         # where a CDC task started only after the backfill would begin
    churn(src, r, after)                            # the application carries on until cutover
    applied_a, pos = apply_log(src, a, start_seq)
    applied_b, _ = apply_log(src, b, end_seq)
    pulled_c = pull_since(src, c, start_clock)
    again, _ = apply_log(src, a, start_seq)         # replaying everything again must change nothing
    return {
        'rows': rows, 'chunks': chunks, 'during': end_seq - start_seq, 'after': after,
        'source_rows': src.execute('SELECT count(*) FROM claims').fetchone()[0],
        'cdc_from_start': (applied_a, diff(src, a)), 'cdc_from_end': (applied_b, diff(src, b)),
        'watermark': (pulled_c, diff(src, c)), 'replayed': (again, diff(src, a)), 'position': pos,
    }
