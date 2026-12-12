"""Documentation produced from a pipeline's own metadata, and checks on the parts people still write by hand."""
import re
import sqlite3

TABLES = """
CREATE TABLE silver_scans (scan_id TEXT NOT NULL, parcel_id TEXT NOT NULL, event TEXT, at_utc TEXT);
CREATE TABLE silver_claims (claim_id TEXT NOT NULL, parcel_id TEXT, pence INT);
CREATE TABLE gold_penalties (parcel_id TEXT NOT NULL, pence INT, reason TEXT);
"""
DESCRIPTIONS = {
    ('silver_scans', ''): 'One row per scan event.', ('silver_scans', 'scan_id'): 'Id given by the handheld.',
    ('silver_scans', 'parcel_id'): 'Parcel that was scanned.', ('silver_scans', 'at_utc'): 'Time of the scan, UTC.',
    ('silver_scans', 'depot'): 'Depot code.',                                          # this column was removed
    ('silver_claims', ''): 'One row per claim, latest version.', ('silver_claims', 'claim_id'): 'Claim number.',
    ('silver_claims', 'pence'): 'Amount claimed, in pence.', ('gold_penalties', ''): 'Penalty due per late parcel.',
}
JOBS = [  # (job, system it belongs to, reads, writes)
    ('load_scans', 'platform', ['scan gateway'], ['silver_scans']), ('load_claims', 'platform', ['claims app'], ['silver_claims']),
    ('build_penalties', 'platform', ['silver_scans', 'silver_claims'], ['gold_penalties']),
    ('send_invoices', 'finance', ['gold_penalties'], ['invoice file']),
]
RUNBOOK = """# Runbook
## load_scans
Alert: no successful load for 120 minutes
First action: check the gateway, then rerun; the load is safe to repeat
Owner: Operations data team
## build_penalties
Alert: penalties differ from claims by more than 1%
Owner: Finance data team
## load_drivers
Alert: none
First action: none
Owner: nobody
"""


def database():
    con = sqlite3.connect(':memory:')
    con.executescript(TABLES)
    return con


def columns(con):
    return {t: [r[1:4] for r in con.execute(f'PRAGMA table_info({t})')]
            for t, in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")}


def dictionary(con):
    """A data dictionary in Markdown, always in step with the schema."""
    out = []
    for t, cols in columns(con).items():
        out += [f'### {t}', DESCRIPTIONS.get((t, ''), 'TODO: describe this table'), '', '| column | type | required | meaning |', '|---|---|---|---|']
        out += [f"| {c} | {ty} | {'yes' if nn else 'no'} | {DESCRIPTIONS.get((t, c), 'TODO')} |" for c, ty, nn in cols] + ['']
    return '\n'.join(out)


def description_gaps(con):
    have = {(t, '') for t in columns(con)} | {(t, c[0]) for t, cols in columns(con).items() for c in cols}
    return sorted(have - set(DESCRIPTIONS)), sorted(set(DESCRIPTIONS) - have)


def context_view(jobs=JOBS, system='platform'):
    """Zoomed out: the system as one box and what it exchanges with the outside."""
    inside = {w for _, s, _, ws in jobs if s == system for w in ws}
    edges = {(r, system) for _, s, rs, _ in jobs if s == system for r in rs if r not in inside}
    edges |= {(system, s) for _, s, rs, _ in jobs if s != system for r in rs if r in inside}
    return sorted(edges)


def mermaid(edges):
    """Edges as Mermaid flowchart text. Names become quoted labels, so spaces are safe."""
    names = sorted({n for e in edges for n in e})
    ids = {n: f'n{i}' for i, n in enumerate(names)}
    return '\n'.join(['flowchart LR'] + [f'  {ids[n]}["{n}"]' for n in names] + [f'  {ids[a]} --> {ids[b]}' for a, b in edges])


def runbook_gaps(text=RUNBOOK, jobs=JOBS, system='platform'):
    entries = {h: b for h, b in re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S)}
    ours = [j for j, s, _, _ in jobs if s == system]
    out = [f'{j}: no runbook entry' for j in ours if j not in entries]
    out += [f'{j}: entry lacks {f}' for j in ours if j in entries for f in ('Alert', 'First action', 'Owner') if f'{f}:' not in entries[j]]
    return out + [f'{h}: entry for a job that does not exist' for h in entries if h not in ours]
