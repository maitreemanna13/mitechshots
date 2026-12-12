"""A scan pipeline over four simulated days, with two loader designs. Minutes count from midnight on day 0."""
import math
import sqlite3

DAY = 1440
END = 4 * DAY
OUTAGE = (2 * DAY + 600, 2 * DAY + 750)          # day 2, 10:00 to 12:30: the loader cannot run
LOAD_EVERY, LOAD_TAKES = 15, 4


def source_events():
    """One scan every 5 minutes. Every 40th comes from a handheld that was offline for 6 hours.
    Every 50th is delivered twice by the gateway."""
    for i, at in enumerate(range(0, END - DAY // 2, 5)):
        arrived = at + (360 if i % 40 == 39 else 1)
        yield f'S{i:04d}', at, arrived
        if i % 50 == 49:
            yield f'S{i:04d}', at, arrived + 2


def run(design):
    """design 'event-time': reads scans newer than the newest scan already loaded.
    design 'arrival-time': reads scans that arrived since the last load, and ignores ids it already has."""
    con = sqlite3.connect(':memory:')
    con.executescript("""CREATE TABLE landing (scan_id TEXT, event_min INT, arrived_min INT);
                         CREATE TABLE silver (scan_id TEXT, event_min INT, visible_min INT);
                         CREATE TABLE run_log (started INT, finished INT, status TEXT, rows_loaded INT);""")
    con.executemany('INSERT INTO landing VALUES (?, ?, ?)', source_events())
    event_mark, arrival_mark = -1, -1
    for start in range(LOAD_EVERY, END + 1, LOAD_EVERY):
        if OUTAGE[0] <= start < OUTAGE[1]:
            con.execute("INSERT INTO run_log VALUES (?, NULL, 'failed', 0)", (start,))
            continue
        done = start + LOAD_TAKES
        if design == 'event-time':
            cur = con.execute('INSERT INTO silver SELECT scan_id, event_min, ? FROM landing '
                              'WHERE arrived_min <= ? AND event_min > ?', (done, start, event_mark))
            event_mark = max(event_mark, con.execute('SELECT coalesce(max(event_min), -1) FROM silver').fetchone()[0])
        else:
            cur = con.execute('INSERT INTO silver SELECT scan_id, min(event_min), ? FROM landing '
                              'WHERE arrived_min <= ? AND arrived_min > ? '
                              'AND scan_id NOT IN (SELECT scan_id FROM silver) GROUP BY scan_id',
                              (done, start, arrival_mark))
            arrival_mark = start
        con.execute("INSERT INTO run_log VALUES (?, ?, 'ok', ?)", (start, done, cur.rowcount))
    return con


def percentile(values, p):
    """Nearest-rank percentile: the smallest value that at least p% of the values do not exceed."""
    v = sorted(values)
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)]
