"""A reference ingest pipeline: one tested implementation, configured per source. It satisfies P2 and P3 by construction."""
import json
import sqlite3

SOURCES = {
    'scans': dict(table='silver_scans', key='scan_id', order='at', columns=['scan_id', 'parcel_id', 'event', 'at'],
                  required=['scan_id', 'parcel_id']),
    'claims': dict(table='silver_claims', key='claim_id', order='updated', columns=['claim_id', 'parcel_id', 'pence', 'updated'],
                   required=['claim_id', 'pence']),
}


def connect():
    con = sqlite3.connect(':memory:')
    con.executescript("""CREATE TABLE raw (source TEXT, batch TEXT, line INT, body TEXT, PRIMARY KEY (source, batch, line));
                         CREATE TABLE quarantine (source TEXT, batch TEXT, line INT, reason TEXT, PRIMARY KEY (source, batch, line));""")
    for s in SOURCES.values():
        cols = ', '.join(c + (' PRIMARY KEY' if c == s['key'] else '') for c in s['columns'])
        con.execute(f"CREATE TABLE {s['table']} ({cols})")
    return con


def load(con, source, batch, lines):
    """Keeps raw, quarantines bad lines with a reason, upserts the rest by key and order. Safe to run again."""
    s = SOURCES[source]
    con.executemany('INSERT OR IGNORE INTO raw VALUES (?, ?, ?, ?)', [(source, batch, i, b) for i, b in enumerate(lines)])
    good, bad = 0, 0
    for i, body in con.execute('SELECT line, body FROM raw WHERE source = ? AND batch = ? ORDER BY line', (source, batch)).fetchall():
        try:
            row, reason = json.loads(body), None
            empty = [c for c in s['required'] if row.get(c) in (None, '')]
            if empty:
                reason = 'missing ' + ', '.join(empty)
        except ValueError:
            reason = 'not JSON'
        if reason:
            con.execute('INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)', (source, batch, i, reason))
            bad += 1
            continue
        sets = ', '.join(f'{c} = excluded.{c}' for c in s['columns'] if c != s['key'])
        con.execute(f"INSERT INTO {s['table']} VALUES ({', '.join('?' * len(s['columns']))}) ON CONFLICT({s['key']}) DO UPDATE "
                    f"SET {sets} WHERE excluded.{s['order']} > {s['table']}.{s['order']}", [row.get(c) for c in s['columns']])
        good += 1
    return good, bad


def rows(con, source):
    s = SOURCES[source]
    return con.execute(f"SELECT * FROM {s['table']} ORDER BY {s['key']}").fetchall()


def rebuild(con, source):
    """Empties silver and replays every raw batch: the proof that raw is enough."""
    con.execute(f"DELETE FROM {SOURCES[source]['table']}")
    for batch, in con.execute('SELECT DISTINCT batch FROM raw WHERE source = ? ORDER BY batch', (source,)).fetchall():
        load(con, source, batch, [])
    return rows(con, source)
