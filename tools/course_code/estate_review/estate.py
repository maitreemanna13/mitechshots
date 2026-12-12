"""A small data estate: three teams publish "on-time delivery" from the same parcel scans.

Larkfield Parcels is fictional. Times are stored in UTC; in July the depots are on UTC+1.
"""
import sqlite3

PARCELS = [  # parcel, originally promised day, promised day now (differs if the customer rescheduled)
    *[(f'P{i:02d}', '2026-07-01', '2026-07-01') for i in range(1, 8)],
    ('P08', '2026-07-01', '2026-07-03'),                       # the customer asked for a later day
    *[(f'P{i:02d}', '2026-07-01', '2026-07-01') for i in range(9, 13)],
]
SCANS = [
    *[(f'P{i:02d}', 'delivered', f'2026-07-01 1{i}:05:00') for i in range(1, 7)],
    ('P07', 'delivered', '2026-07-02 09:30:00'),
    ('P08', 'delivered', '2026-07-03 11:00:00'),
    ('P09', 'attempted', '2026-07-01 14:00:00'),               # nobody at home
    ('P09', 'delivered', '2026-07-02 10:00:00'),
    ('P10', 'delivered', '2026-07-01 23:20:00'),               # 00:20 on 2 July at the depot
    ('P12', 'delivered', '2026-07-04 16:45:00'),               # P11 has no scan at all
]

# Each team's rule: which parcels count, and which of them are on time.
TEAM_SQL = {
    'operations': """SELECT p.parcel, coalesce(date(min(CASE WHEN s.event = 'delivered' THEN s.at_utc END), '+1 hour')
                                               <= p.promised_now, 0) AS on_time
                     FROM parcels p LEFT JOIN scans s USING (parcel)
                     WHERE p.promised_now = p.promised_first GROUP BY p.parcel""",
    'customer_service': """SELECT p.parcel, coalesce(date(min(s.at_utc), '+1 hour') <= p.promised_now, 0) AS on_time
                           FROM parcels p LEFT JOIN scans s USING (parcel) GROUP BY p.parcel""",
    'finance': """SELECT p.parcel, date(s.at_utc) <= p.promised_now AS on_time
                  FROM parcels p JOIN scans s USING (parcel) WHERE s.event = 'delivered'""",
}

# The agreed definition. Every choice the three teams made silently is now written down.
AGREED_SQL = """SELECT p.parcel, coalesce(date(min(CASE WHEN s.event = 'delivered' THEN s.at_utc END), '+1 hour')
                                          <= p.promised_now, 0) AS on_time
                FROM parcels p LEFT JOIN scans s USING (parcel) GROUP BY p.parcel"""

LINEAGE = [  # (input, output)
    ('scanner_feed', 'raw.scans'), ('booking_db', 'raw.parcels'),
    ('raw.scans', 'ops.on_time'), ('raw.parcels', 'ops.on_time'),
    ('raw.scans', 'cs.on_time'), ('raw.parcels', 'cs.on_time'),
    ('raw.scans', 'fin.on_time'), ('raw.parcels', 'fin.on_time'),
    ('ops.on_time', 'depot dashboard'), ('cs.on_time', 'customer web page'),
    ('fin.on_time', 'fin.penalties'), ('fin.penalties', 'customer invoices'),
]


def build():
    con = sqlite3.connect(':memory:')
    con.executescript("""CREATE TABLE parcels (parcel TEXT PRIMARY KEY, promised_first TEXT, promised_now TEXT);
                         CREATE TABLE scans (parcel TEXT, event TEXT, at_utc TEXT);""")
    con.executemany('INSERT INTO parcels VALUES (?, ?, ?)', PARCELS)
    con.executemany('INSERT INTO scans VALUES (?, ?, ?)', SCANS)
    return con


def flags(con, sql):
    """{parcel: True or False}; a parcel the rule leaves out is absent."""
    return {p: bool(f) for p, f in con.execute(sql)}


def rate(f):
    return sum(f.values()), len(f), round(100 * sum(f.values()) / len(f), 1)


def disagreements(results):
    """{parcel: {team: 'on time' | 'late' | 'left out'}} for parcels the teams do not treat alike."""
    word = {True: 'on time', False: 'late', None: 'left out'}
    out = {}
    for parcel in sorted({p for f in results.values() for p in f}):
        views = {team: word[f.get(parcel)] for team, f in results.items()}
        if len(set(views.values())) > 1:
            out[parcel] = views
    return out


def downstream(node, edges=LINEAGE):
    """Everything that could change if this node changes, in breadth-first order."""
    seen, queue = [], [node]
    while queue:
        n = queue.pop(0)
        for a, b in edges:
            if a == n and b not in seen:
                seen.append(b)
                queue.append(b)
    return seen


def who_decides(teams, weeks_to_reverse, breaks_a_principle=False):
    """Larkfield's routing rule. The thresholds are this company's choice, not a standard."""
    if breaks_a_principle or (teams > 3 and weeks_to_reverse > 12):
        return 'architecture board'
    if teams > 1 or weeks_to_reverse > 4:
        return 'data architect, with the teams'
    return 'the team itself'
