"""Dual writes against the outbox pattern, with crashes at fixed points. SQLite stands in for the claims database;
a list stands in for the message broker."""
import sqlite3

N = 100
CRASH_BETWEEN = {17, 34, 51, 68, 85}          # crash after the database commit, before publishing
CRASH_AFTER_PUBLISH = {20, 40, 60, 80}        # relay crashes after publishing, before marking sent


def db():
    con = sqlite3.connect(':memory:', isolation_level=None)
    con.execute('CREATE TABLE claim (id INTEGER PRIMARY KEY, status TEXT)')
    con.execute('CREATE TABLE outbox (event_id INTEGER PRIMARY KEY, claim_id INTEGER, status TEXT, sent INTEGER DEFAULT 0)')
    return con


def dual_write():
    con, broker = db(), []
    for i in range(1, N + 1):
        con.execute('INSERT INTO claim VALUES (?, ?)', (i, 'approved'))
        if i in CRASH_BETWEEN:
            continue                                  # the process died; the event is never sent
        broker.append((i, i, 'approved'))
    return con.execute('SELECT count(*) FROM claim').fetchone()[0], broker


def with_outbox():
    con, broker = db(), []
    for i in range(1, N + 1):
        con.execute('BEGIN')
        con.execute('INSERT INTO claim VALUES (?, ?)', (i, 'approved'))
        con.execute('INSERT INTO outbox (event_id, claim_id, status) VALUES (?, ?, ?)', (i, i, 'approved'))
        con.execute('COMMIT')                         # both rows or neither
    crashed = set(CRASH_AFTER_PUBLISH)
    while True:                                       # the relay polls unsent rows
        rows = con.execute('SELECT event_id, claim_id, status FROM outbox WHERE sent = 0 ORDER BY event_id').fetchall()
        if not rows:
            break
        for event_id, claim_id, status in rows:
            broker.append((event_id, claim_id, status))
            if event_id in crashed:
                crashed.discard(event_id)             # crash before marking: the row is sent again next poll
                break
            con.execute('UPDATE outbox SET sent = 1 WHERE event_id = ?', (event_id,))
    return con.execute('SELECT count(*) FROM claim').fetchone()[0], broker


def consume(broker):
    seen, applied = set(), 0
    for event_id, _, _ in broker:
        if event_id in seen:
            continue                                  # duplicate: already processed
        seen.add(event_id)
        applied += 1
    return applied
