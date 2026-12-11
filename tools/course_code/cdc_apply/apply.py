"""Applying change events to a target table in SQLite (Python's built-in database).

naive:   upsert whatever arrives; delete on 'd'.
guarded: keep the source position (LSN) of the last change applied to each key, and ignore any event at or below
         it. Deletes become soft deletes so the key keeps its position, which stops an older replayed event from
         bringing a deleted row back.
"""
import sqlite3

COLS = ('id', 'name', 'tier', 'limit_gbp')


def connect():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, tier TEXT, limit_gbp INTEGER, '
               'src_lsn INTEGER, deleted INTEGER DEFAULT 0)')
    db.execute('CREATE TABLE customers_history (id INTEGER, name TEXT, tier TEXT, limit_gbp INTEGER, '
               'valid_from INTEGER, valid_to INTEGER, src_lsn INTEGER UNIQUE)')
    return db


def apply_naive(db, events):
    for _, v in events:
        if v is None:
            continue                                              # tombstone: nothing to do in a table
        if v['op'] == 'd':
            db.execute('DELETE FROM customers WHERE id = ?', (v['before']['id'],))
        else:
            a = v['after']
            db.execute('INSERT INTO customers (id, name, tier, limit_gbp, src_lsn) VALUES (?, ?, ?, ?, ?) '
                       'ON CONFLICT(id) DO UPDATE SET name = excluded.name, tier = excluded.tier, '
                       'limit_gbp = excluded.limit_gbp, src_lsn = excluded.src_lsn',
                       tuple(a[c] for c in COLS) + (v['source']['lsn'],))


def apply_guarded(db, events):
    applied = skipped = 0
    for _, v in events:
        if v is None:
            continue
        row = v['after'] or v['before']
        lsn = v['source']['lsn']
        cur = db.execute('INSERT INTO customers (id, name, tier, limit_gbp, src_lsn, deleted) '
                         'VALUES (?, ?, ?, ?, ?, ?) '
                         'ON CONFLICT(id) DO UPDATE SET name = excluded.name, tier = excluded.tier, '
                         'limit_gbp = excluded.limit_gbp, src_lsn = excluded.src_lsn, deleted = excluded.deleted '
                         'WHERE excluded.src_lsn > customers.src_lsn',
                         tuple(row[c] for c in COLS) + (lsn, 1 if v['op'] == 'd' else 0))
        if cur.rowcount:
            applied += 1
        else:
            skipped += 1
    return applied, skipped


def apply_history(db, events):
    """SCD type 2 from change events: close the open version, open a new one. Idempotent through the unique LSN."""
    for _, v in events:
        if v is None:
            continue
        row, lsn, ts = v['after'] or v['before'], v['source']['lsn'], v['source']['ts_ms']
        if db.execute('SELECT 1 FROM customers_history WHERE src_lsn = ?', (lsn,)).fetchone():
            continue                                              # already applied
        db.execute('UPDATE customers_history SET valid_to = ? WHERE id = ? AND valid_to IS NULL', (ts, row['id']))
        if v['op'] != 'd':
            db.execute('INSERT INTO customers_history VALUES (?, ?, ?, ?, ?, NULL, ?)',
                       tuple(row[c] for c in COLS) + (ts, lsn))


def current(db, guarded=False):
    where = ' WHERE deleted = 0' if guarded else ''
    return {r[0]: dict(zip(COLS, r)) for r in db.execute(f'SELECT {", ".join(COLS)} FROM customers{where} '
                                                          'ORDER BY id')}
