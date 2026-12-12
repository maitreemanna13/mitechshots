"""Decision records as files with checks: required sections, a consistent history, and assumptions that are watched."""
import re

SECTIONS = ['Context', 'Options', 'Decision', 'Consequences', 'Revisit when']
STATUSES = {'proposed', 'accepted', 'superseded', 'rejected'}

RECORDS = {
    'ADR-001': """# Reload the customer table in full every night
Status: superseded
Date: 2026-03-02
Superseded by: ADR-004
## Context
Sales need customers by 06:00. The source sends complete files of about 40,000 rows.
## Options
Full reload; merge of changes.
## Decision
Full reload.
## Consequences
Simple and self-correcting. Cost grows with the table, not with the changes.
## Revisit when
customer_rows > 500000
""",
    'ADR-002': """# Keep raw files for 400 days
Status: accepted
Date: 2026-03-09
## Context
Claims can be raised up to 13 months after delivery.
## Options
90 days; 400 days; for ever.
## Decision
400 days.
## Consequences
Any silver table can be rebuilt for that period. Storage is paid for 400 days.
## Revisit when
raw_tb > 2
""",
    'ADR-003': """# Use one queue for all depots
Status: accepted
Date: 2026-04-20
## Context
22 depots send scans.
## Decision
One queue.
## Consequences
Easy to operate.
""",
    'ADR-004': """# Merge customer changes by key
Status: accepted
Date: 2026-10-05
Supersedes: ADR-001
## Context
The customer table passed 500,000 rows after an acquisition. About 1% change each night.
## Options
Full reload; merge of changes; merge with a weekly full comparison.
## Decision
Merge nightly, with a full comparison every Sunday.
## Consequences
Far fewer rows written. Missed changes are possible between Sundays.
## Revisit when
nightly_change_share > 0.3
""",
}


def parse(text):
    r = {'title': re.match(r'# (.+)', text).group(1)}
    r.update({k.lower(): v for k, v in re.findall(r'^(Status|Date|Supersedes|Superseded by): (.+)$', text, re.M)})
    r['sections'] = {h: b.strip() for h, b in re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S)}
    return r


def lint(records):
    """Problems in single records and in the links between them."""
    rs, out = {k: parse(t) for k, t in records.items()}, []
    for k, r in rs.items():
        missing = [s for s in SECTIONS if not r['sections'].get(s)]
        if missing:
            out.append(f'{k}: missing {", ".join(missing)}')
        if r.get('status') not in STATUSES:
            out.append(f'{k}: unknown status {r.get("status")}')
        if r.get('status') == 'superseded' and rs.get(r.get('superseded by'), {}).get('supersedes') != k:
            out.append(f'{k}: superseded, but no record replaces it')
        old = r.get('supersedes')
        if old and rs.get(old, {}).get('status') != 'superseded':
            out.append(f'{k}: {old} should be marked superseded')
    return out


def due(records, metrics):
    """Accepted decisions whose 'Revisit when' condition is true for the measured values."""
    out = []
    for k, t in records.items():
        r = parse(t)
        m = re.fullmatch(r'(\w+) (>|<) ([\d.]+)', r['sections'].get('Revisit when', ''))
        if r['status'] == 'accepted' and m and m[1] in metrics:
            value, limit = metrics[m[1]], float(m[3])
            if value > limit if m[2] == '>' else value < limit:
                out.append((k, r['title'], f'{m[1]} is {value:g}, limit {m[2]} {limit:g}'))
    return out
