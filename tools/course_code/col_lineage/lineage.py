"""Column-level lineage from SQL jobs, emitted as OpenLineage-style events, with impact analysis.

Each job is a simple INSERT ... SELECT with aliased tables. The parser maps every output column to the input
columns in its expression (direct lineage) and records join, filter and group-by columns (indirect lineage).
Events follow the shape of the OpenLineage column lineage facet. Upstream and downstream traversal answer
"where does this number come from?" and "what breaks if this column changes?". Illustrative SQL only; the
parser handles this small dialect, not full SQL.
"""
import json
import re
from collections import defaultdict

NS = 'harbour-bank'
JOBS = {
    'stg_exposure': '''
        INSERT INTO stg.exposure
        SELECT a.account_id AS account_id, c.counterparty_id AS counterparty_id,
               a.balance + a.undrawn * 0.5 AS exposure, a.currency AS currency, c.country AS country
        FROM core.accounts a JOIN core.customers c ON a.customer_id = c.customer_id
        WHERE a.status = 'OPEN' ''',
    'stg_cards': '''
        INSERT INTO stg.card_exposure
        SELECT b.card_id AS account_id, b.holder_id AS counterparty_id, b.limit_amt AS exposure,
               b.currency AS currency, b.country AS country
        FROM cards.balances b''',
    'mart_exposure': '''
        INSERT INTO mart.counterparty_exposure
        SELECT e.counterparty_id AS counterparty_id, SUM(e.exposure * f.rate) AS exposure_gbp,
               MAX(e.country) AS country, g.group_id AS group_id
        FROM stg.exposure e JOIN ref.fx_rates f ON e.currency = f.currency
             JOIN ref.groups g ON e.counterparty_id = g.counterparty_id
        GROUP BY e.counterparty_id, g.group_id''',
    'reg_large_exposures': '''
        INSERT INTO reg.large_exposures
        SELECT m.group_id AS group_id, SUM(m.exposure_gbp) AS total_exposure, COUNT(m.counterparty_id) AS counterparties
        FROM mart.counterparty_exposure m
        GROUP BY m.group_id''',
    'board_kpis': '''
        INSERT INTO rpt.board_kpis
        SELECT m.country AS country, SUM(m.exposure_gbp) AS exposure_gbp
        FROM mart.counterparty_exposure m
        GROUP BY m.country''',
}
AGGREGATES = ('SUM(', 'COUNT(', 'MAX(', 'MIN(', 'AVG(')
REF = re.compile(r'\b([a-z_]\w*)\.([a-z_]\w*)\b')


def split_top(s):
    """Split a select list on commas that are not inside brackets."""
    parts, depth, cur = [], 0, ''
    for ch in s:
        depth += ch == '('
        depth -= ch == ')'
        if ch == ',' and depth == 0:
            parts.append(cur)
            cur = ''
        else:
            cur += ch
    return parts + [cur]


def parse(sql):
    sql = ' '.join(sql.split())
    target = re.search(r'INSERT INTO (\S+)', sql).group(1)
    select = re.search(r'SELECT (.*?) FROM ', sql).group(1)
    aliases = {a: t for t, a in re.findall(r'(?:FROM|JOIN) (\S+) (\w+)', sql)}
    resolve = lambda refs: sorted({(aliases[a], c) for a, c in refs if a in aliases})
    direct = {}
    for item in split_top(select):
        expr, name = item.rsplit(' AS ', 1)
        expr = expr.strip()
        if REF.fullmatch(expr):
            sub = 'IDENTITY'
        elif expr.upper().startswith(AGGREGATES):
            sub = 'AGGREGATION'
        else:
            sub = 'TRANSFORMATION'
        direct[name.strip()] = (resolve(REF.findall(expr)), sub)
    indirect = {}
    for kind, pattern in [('JOIN', r' ON (.*?)(?= JOIN | WHERE | GROUP BY |$)'), ('FILTER', r' WHERE (.*?)(?= GROUP BY |$)'),
                          ('GROUP_BY', r' GROUP BY (.*)$')]:
        for clause in re.findall(pattern, sql):
            for ref in resolve(REF.findall(clause)):
                indirect.setdefault(ref, set()).add(kind)
    return target, sorted(aliases.values()), direct, indirect


def event(job):
    """An OpenLineage-style RunEvent (COMPLETE) with a columnLineage facet on the output dataset."""
    target, inputs, direct, indirect = parse(JOBS[job])
    field = lambda t, c, typ, sub: {'namespace': NS, 'name': t, 'field': c,
                                    'transformations': [{'type': typ, 'subtype': sub}]}
    return {
        'eventType': 'COMPLETE', 'job': {'namespace': NS, 'name': job},
        'inputs': [{'namespace': NS, 'name': t} for t in inputs],
        'outputs': [{'namespace': NS, 'name': target, 'facets': {'columnLineage': {
            'fields': {col: {'inputFields': [field(t, c, 'DIRECT', sub) for t, c in refs]}
                       for col, (refs, sub) in direct.items()},
            'dataset': [field(t, c, 'INDIRECT', k) for (t, c), kinds in sorted(indirect.items()) for k in sorted(kinds)],
        }}}],
    }


def graph(events):
    """Edges from input column to output column, from the direct lineage in the events."""
    up, down = defaultdict(set), defaultdict(set)
    for ev in events:
        for out in ev['outputs']:
            for col, spec in out['facets']['columnLineage']['fields'].items():
                for f in spec['inputFields']:
                    src, dst = (f['name'], f['field']), (out['name'], col)
                    up[dst].add(src)
                    down[src].add(dst)
    return up, down


def walk(edges, start):
    seen, stack = set(), [start]
    while stack:
        for nxt in edges.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def table_level_impact(events, table):
    """What table-level lineage would say: every column of every downstream table."""
    deps = defaultdict(set)
    cols = defaultdict(set)
    for ev in events:
        out = ev['outputs'][0]
        for i in ev['inputs']:
            deps[i['name']].add(out['name'])
        cols[out['name']] |= set(out['facets']['columnLineage']['fields'])
    tables = walk(deps, table)
    return {(t, c) for t in tables for c in cols[t]}


def dead_ends(events, report_prefixes=('reg.', 'rpt.')):
    """Tables that jobs write but no job reads and that are not reports: data that goes nowhere."""
    written = {e['outputs'][0]['name'] for e in events}
    read = {i['name'] for e in events for i in e['inputs']}
    return sorted(t for t in written - read if not t.startswith(report_prefixes))
