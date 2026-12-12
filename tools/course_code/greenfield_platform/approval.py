"""The approval pack: every requirement points to evidence produced by the running platform, not to a slide."""
import json

from platform_model import DAYS, OWNERS, SILVER, Platform

BUDGET = 4.0                                     # thousand pounds a month; all costs are invented
COSTS = {'storage': 0.1, 'warehouse compute': 1.6, 'queue and gateway': 0.7, 'monitoring': 0.3}
RISKS = [('claims knowledge sits with one engineer', 'Finance data lead'), ('replay shorter than a long outage', 'Platform lead')]
REHEARSALS = {'region loss': False}


def state(p):
    return {t: p.all(f'SELECT * FROM {t} ORDER BY 1') for t in [f'silver_{s}' for s in SILVER] + ['gold_on_time']}


def unaccounted(p):
    """Raw lines that are neither in silver (by key) nor in quarantine."""
    n = 0
    for s, (key, *_rest) in SILVER.items():
        have = {k for k, in p.all(f'SELECT {key} FROM silver_{s}')}
        good = p.all("""SELECT r.body FROM raw r LEFT JOIN quarantine q USING (source, batch, line)
                        WHERE r.source = ? AND q.line IS NULL""", s)
        n += sum(json.loads(body)[key] not in have for body, in good)
    return n


def rerun_is_harmless(p):
    """Works on a copy: a rerun can repair damage, and a check must not hide what the next check should find."""
    copy = Platform()
    p.con.commit()
    p.con.backup(copy.con)
    for day, files in DAYS.items():
        copy.run(day, files)
    return state(copy) == state(p)


def rebuild_matches(p):
    """Replays the raw table into an empty platform."""
    fresh = Platform()
    fresh.con.executemany('INSERT INTO raw VALUES (?, ?, ?, ?)', p.all('SELECT * FROM raw'))
    for day in DAYS:
        fresh.silver(f'day{day}')
    fresh.gold(max(DAYS) + 1)
    return state(fresh) == state(p)


def evidence(p):
    """[(id, must or should, requirement, met?)]"""
    cols = [c[1] for c in p.all('PRAGMA table_info(gold_on_time)')]
    tables = [t for t, in p.all("SELECT name FROM sqlite_master WHERE type = 'table' AND (name LIKE 'silver%' OR name LIKE 'gold%')")]
    return [
        ('R1', 'must', 'every received line is in silver or quarantine', unaccounted(p) == 0),
        ('R2', 'must', 'running the same nights again changes nothing', rerun_is_harmless(p)),
        ('R3', 'must', 'silver and gold can be rebuilt from raw', rebuild_matches(p)),
        ('R4', 'must', 'no personal data in gold', not any('email' in c for c in cols)),
        ('R5', 'must', 'every governed table has an owner', all(t in OWNERS for t in tables)),
        ('R6', 'must', f'monthly cost within {BUDGET}', sum(COSTS.values()) <= BUDGET),
        ('R7', 'should', 'loss of a region has been rehearsed', REHEARSALS['region loss']),
    ]


def decide(checks, risks=RISKS):
    """Rejects on a failed must; a failed should or a risk without an owner becomes a condition."""
    failed = [i for i, kind, _, ok in checks if kind == 'must' and not ok]
    if failed:
        return 'not approved', failed
    conditions = [i for i, kind, _, ok in checks if kind == 'should' and not ok] + [r for r, owner in risks if not owner]
    return ('approved with conditions' if conditions else 'approved'), conditions
