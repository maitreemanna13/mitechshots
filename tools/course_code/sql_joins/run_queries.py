"""Runs every query in queries.sql against the synthetic bank and prints each result as a table.

    python run_queries.py
"""
import os
import re

from bank_data import connect

HERE = os.path.dirname(os.path.abspath(__file__))


def load_queries(path=os.path.join(HERE, 'queries.sql')):
    """Returns [(name, sql)] split on '-- name:' lines."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    parts = re.split(r'^-- name: *(\w+) *$', text, flags=re.M)
    return [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def fmt(v):
    if v is None:
        return 'NULL'
    if isinstance(v, float):
        return f'{v:.2f}'
    return str(v)


def table(cur):
    cols = [d[0] for d in cur.description]
    rows = [[fmt(v) for v in r] for r in cur.fetchall()]
    w = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    line = lambda cells: '  '.join(c.rjust(w[i]) if re.fullmatch(r'-?[\d.]+|NULL', c) else c.ljust(w[i])
                                  for i, c in enumerate(cells)).rstrip()
    return '\n'.join([line(cols), '  '.join('-' * x for x in w)] + [line(r) for r in rows])


def main():
    con = connect()
    for name, sql in load_queries():
        print(f'== {name}')
        print(table(con.execute(sql)))
        print()


if __name__ == '__main__':
    main()
