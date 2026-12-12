"""What the Architecture Board looks at: evidence for each phase, the cutover rule, and who still uses the old report."""
from pipeline import closing_part
from sources import old_workbook

JOBS_NOW = {'extract PL': 95, 'load accounts': 35, 'fix by hand': 70, 'calculate': 45, 'write report': 15}
JOBS_NEW = {'change capture PL': 10, 'extract UK': 40, 'load accounts': 35, 'calculate': 45, 'write report': 15}   # PL now waits for the UK
START = 4 * 60

PROGRAMME = {
    'definition of closed': 'approved by both account owners',
    'columns without a decision': ['BRANCH'],
    'temporary feeds': [('accounts to credit report', 'Risk data', 'wave 2'), ('accounts to customer table', 'CRM', None)],
    'change requests': [('C1', 'R1'), ('C2', None)],
}
OLD_REPORT_READERS = [(6, 'treasury'), (7, 'treasury'), (8, 'branch control'), (9, 'branch control'), (9, 'treasury')]


def clock(minutes):
    return f'{minutes // 60:02d}:{minutes % 60:02d}'


def ready(jobs):
    """Both extracts start together at 04:00, so only the longer one counts. The other jobs follow one another."""
    extracts = [m for j, m in jobs.items() if j.startswith(('extract', 'change'))]
    return START + max(extracts) + sum(m for j, m in jobs.items() if not j.startswith(('extract', 'change')))


def phase_gates(p):
    """[(phase, question, passed, evidence)]. An answer without evidence does not pass."""
    feeds = [f for f, owner, end in p['temporary feeds'] if not (owner and end)]
    loose = [c for c, req in p['change requests'] if not req]
    return [
        ('A', 'can the target be reached?', ready(JOBS_NEW) <= 7 * 60, f'{clock(ready(JOBS_NOW))} today, {clock(ready(JOBS_NEW))} planned'),
        ('B', 'is "closed" defined?', bool(p['definition of closed']), p['definition of closed'] or 'nothing'),
        ('C', 'has each column a decision?', not p['columns without a decision'], ', '.join(p['columns without a decision']) or 'all decided'),
        ('E', 'has each feed an owner and an end?', not feeds, ', '.join(feeds) or 'all stated'),
        ('H', 'does each change name a requirement?', not loose, ', '.join(loose) or 'all named'),
    ]


def parallel_run(con, days, needed=5):
    """[(day, old, new or None, unexplained, good days in a row)]. A day counts if it was published in its own night."""
    out, row = [], 0
    for day in days:
        new = con.execute('SELECT pence, published_on FROM report WHERE day = ?', (day,)).fetchone()
        old = old_workbook(day)
        rest = new[0] - old - closing_part(con, day) if new else None
        row = row + 1 if new and new[1] == day and rest == 0 else 0
        out.append((day, old, new, rest, row))
    return out, next((d for d, *_, r in out if r >= needed), None)


def still_reading(since):
    return sorted({who for day, who in OLD_REPORT_READERS if day >= since})
