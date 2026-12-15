"""Quality rules as metadata. Each rule type compiles to one SQL query returning failing row ids.
Thresholds and values are bound as parameters; names are checked. Calder Mutual is fictional."""
import re

IDENT = re.compile(r'^[a-z_][a-z0-9_]{0,62}$')


def q(name):
    if not IDENT.match(name):
        raise ValueError(f'unsafe identifier: {name!r}')
    return '"' + name + '"'


def compile_rule(r):
    t, c = q(r['dataset']), q(r['column'])
    p = r.get('params', {})
    kind = r['rule']
    if kind == 'not_null':
        return f'SELECT row_id FROM {t} WHERE {c} IS NULL', []
    if kind == 'unique':
        return (f'SELECT row_id FROM {t} WHERE {c} IN '
                f'(SELECT {c} FROM {t} WHERE {c} IS NOT NULL GROUP BY {c} HAVING count(*) > 1)'), []
    if kind == 'range':
        return f'SELECT row_id FROM {t} WHERE {c} < ? OR {c} > ?', [p['min'], p['max']]
    if kind == 'allowed':
        marks = ', '.join('?' * len(p['values']))
        return f'SELECT row_id FROM {t} WHERE {c} NOT IN ({marks})', list(p['values'])
    if kind == 'pattern':
        return f'SELECT row_id FROM {t} WHERE {c} NOT REGEXP ?', [p['regex']]
    if kind == 'reference':
        return (f'SELECT row_id FROM {t} WHERE {c} IS NOT NULL AND {c} NOT IN '
                f'(SELECT {q(p["column"])} FROM {q(p["table"])})'), []
    raise ValueError(f'unknown rule: {kind!r}')


def regexp(pattern, value):
    return value is not None and re.fullmatch(pattern, str(value)) is not None


def evaluate(con, rules):
    con.create_function('REGEXP', 2, regexp)
    total = {}
    results = []
    for r in rules:
        sql, args = compile_rule(r)
        ids = sorted({row[0] for row in con.execute(sql, args)})
        n = total.setdefault(r['dataset'], con.execute(f'SELECT count(*) FROM {q(r["dataset"])}').fetchone()[0])
        share = len(ids) / n if n else 0.0
        over = share > r.get('threshold', 0.0)
        verdict = 'pass' if not ids else ('BLOCK' if over and r['severity'] == 'block' else 'warn')
        results.append(dict(rule=r, ids=ids, share=share, verdict=verdict))
    return results


def volume(today, previous, max_change):
    change = (today - previous) / previous
    return change, 'warn' if abs(change) > max_change else 'pass'


def decide(results, mode):
    """mode 'batch': any BLOCK stops everything. mode 'row': rows failing block rules are quarantined."""
    blocked = [x for x in results if x['verdict'] == 'BLOCK']
    if mode == 'batch':
        return ('stop', set()) if blocked else ('publish', set())
    bad = set()
    for x in results:
        if x['rule']['severity'] == 'block':
            bad.update(x['ids'])
    return 'publish', bad
