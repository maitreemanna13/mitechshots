"""Transformations described by metadata and compiled to SQL, plus schema-drift handling.
Only whitelisted functions and checked identifiers reach the SQL. Calder Mutual is fictional."""
import re

IDENT = re.compile(r'^[a-z_][a-z0-9_]{0,62}$')
TYPES = {'text': 'TEXT', 'integer': 'INTEGER', 'decimal': 'REAL', 'date': 'TEXT'}
FUNCS = {                                   # name -> SQL template over quoted source columns
    'trim': 'trim({0})',
    'upper': 'upper(trim({0}))',
    'pence_to_pounds': 'round({0} / 100.0, 2)',
    'bp_to_percent': 'round({0} / 100.0, 2)',
    'year': 'substr({0}, 1, 4)',
}
WIDENING = {('integer', 'decimal')}         # type changes that lose nothing


def q(name):
    if not IDENT.match(name):
        raise ValueError(f'unsafe identifier: {name!r}')
    return '"' + name + '"'


def compile_select(source, target, columns):
    parts = []
    for c in columns:
        cols = [q(s) for s in c['source']]
        func = c.get('func')
        if func and func not in FUNCS:
            raise ValueError(f'unknown function: {func!r}; known: {sorted(FUNCS)}')
        expr = FUNCS[func].format(*cols) if func else cols[0]
        parts.append(f'CAST({expr} AS {TYPES[c["type"]]}) AS {q(c["target"])}')
    return f'CREATE TABLE {q(target)} AS SELECT ' + ', '.join(parts) + f' FROM {q(source)}'


def guess(values):
    vals = [v for v in values if v not in ('', None)]
    if vals and all(re.fullmatch(r'-?\d+', v) for v in vals):
        return 'integer'
    if vals and all(re.fullmatch(r'-?\d+(\.\d+)?', v) for v in vals):
        return 'decimal'
    if vals and all(re.fullmatch(r'\d{4}-\d{2}-\d{2}', v) for v in vals):
        return 'date'
    return 'text'


def drift(registered, header, rows):
    found = [('added', c) for c in header if c not in registered]
    found += [('missing', c) for c in registered if c not in header]
    for i, c in enumerate(header):
        if c in registered:
            seen = guess([r[i] for r in rows])
            if seen != registered[c]['type']:
                found.append(('type', c, registered[c]['type'], seen))
    return found


def decide(policy, found, registered):
    """policy is 'evolve', 'ignore' or 'fail'. Returns ('load' or 'stop', reasons)."""
    stop, notes = False, []
    for f in found:
        kind, col = f[0], f[1]
        if kind == 'missing':
            if registered[col]['nullable']:
                notes.append(f'{col} missing, loaded as NULL')
            else:
                stop = True
                notes.append(f'{col} required but missing')
        elif kind == 'added':
            if policy == 'evolve':
                notes.append(f'{col} added to metadata, pending review')
            elif policy == 'ignore':
                notes.append(f'{col} ignored')
            else:
                stop = True
                notes.append(f'{col} not expected')
        else:
            if policy == 'evolve' and (f[2], f[3]) in WIDENING:
                notes.append(f'{col} widened {f[2]} to {f[3]}, pending review')
            else:
                stop = True
                notes.append(f'{col} is {f[2]} but looks {f[3]}')
    return ('stop' if stop else 'load'), notes
