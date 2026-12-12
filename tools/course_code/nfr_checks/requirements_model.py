"""Requirements as data: a check that each one can be tested, and a runner that tests it."""
import re

from scans import percentile

VAGUE = re.compile(r'\b(fast|quick(ly)?|real[- ]time|scalable|robust|user[- ]friendly|always|24/7|as needed|etc)\b', re.I)

DRAFT = [
    dict(id='N1', kind='NFR', owner='Operations', text='Scan data must be available in real time', measure=None, limit=None),
    dict(id='N2', kind='NFR', owner='Finance', text='No scan may be lost', measure='missing', limit=0),
    dict(id='N3', kind='NFR', owner=None, text='The platform must be scalable and robust', measure=None, limit=None),
    dict(id='F1', kind='FR', owner='Customer service', text='Show the latest scan of a parcel', measure='parcel_lookup', limit=None),
]

AGREED = [
    dict(id='N1a', kind='NFR', owner='Operations', measure='visible_p95', limit=30,
         text='95% of scans are queryable within 30 minutes of reaching the gateway'),
    dict(id='N1b', kind='NFR', owner='Operations', measure='longest_gap', limit=120,
         text='Successful loads are never more than 120 minutes apart'),
    dict(id='N2a', kind='NFR', owner='Finance', measure='missing', limit=0,
         text='Every scan received up to the last successful load is in silver'),
    dict(id='N2b', kind='NFR', owner='Finance', measure='duplicates', limit=0,
         text='Each scan id appears once in silver'),
]


def lint(req):
    """Reasons why a requirement cannot be tested yet."""
    problems = []
    vague = sorted({m.group(0).lower() for m in VAGUE.finditer(req['text'])})
    if vague:
        problems.append('vague: ' + ', '.join(vague))
    if not req['owner']:
        problems.append('no owner')
    if not req['measure']:
        problems.append('no measure')
    elif req['kind'] == 'NFR' and req['limit'] is None:
        problems.append('no limit')
    return problems


def visible_p95(con):
    """Arrival to visibility, for every scan received. A scan that never becomes visible counts as infinite."""
    rows = con.execute("""SELECT min(s.visible_min) - min(l.arrived_min) FROM landing l LEFT JOIN silver s USING (scan_id)
                          GROUP BY l.scan_id""")
    return percentile([float('inf') if d is None else d for d, in rows], 95)


def longest_gap(con):
    done = [f for f, in con.execute("SELECT finished FROM run_log WHERE status = 'ok' ORDER BY finished")]
    return max(b - a for a, b in zip(done, done[1:]))


def missing(con):
    return con.execute("""SELECT count(DISTINCT scan_id) FROM landing
                          WHERE arrived_min <= (SELECT max(started) FROM run_log WHERE status = 'ok')
                          AND scan_id NOT IN (SELECT scan_id FROM silver)""").fetchone()[0]


def duplicates(con):
    return con.execute('SELECT count(*) - count(DISTINCT scan_id) FROM silver').fetchone()[0]


MEASURES = {f.__name__: f for f in (visible_p95, longest_gap, missing, duplicates)}


def evaluate(con, reqs):
    """[(id, measured value, limit, met?)]"""
    out = []
    for r in reqs:
        value = MEASURES[r['measure']](con)
        out.append((r['id'], value, r['limit'], value <= r['limit']))
    return out


def capacity(per_day, peak_share, peak_hours, bytes_each, keep_days):
    """Turns business volumes into engineering numbers. peak_share of a day's events arrive within peak_hours."""
    return {'average events/s': round(per_day / 86400, 1),
            'peak events/s': round(per_day * peak_share / (peak_hours * 3600), 1),
            'raw GB per day': round(per_day * bytes_each / 1e9, 2),
            'raw TB kept': round(per_day * bytes_each * keep_days / 1e12, 2)}
