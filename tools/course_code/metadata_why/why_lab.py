import inspect
import sqlite3
import bespoke
import framework


def fresh():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE audit (target, row_count)')
    return con


def untrimmed(con, tables):
    return sum(con.execute(f"SELECT count(*) FROM {t} WHERE name <> trim(name)").fetchone()[0] for t in tables if t in ('brokers', 'regions'))


print('== 1. Same six sources, two ways ==')
a, b = fresh(), fresh()
for job in bespoke.JOBS:
    job(a)
framework.run(b)
for label, con in (('bespoke', a), ('metadata-driven', b)):
    audited = [r[0] for r in con.execute('SELECT target FROM audit')]
    print(f'{label:<16} tables audited {len(audited)} of 6, names with stray spaces {untrimmed(con, ["brokers", "regions"])}')

print('\n== 2. Code to read and maintain ==')
lines = lambda obj: len([l for l in inspect.getsource(obj).splitlines() if l.strip() and not l.strip().startswith('#')])
print('bespoke: ', sum(lines(j) for j in bespoke.JOBS), 'lines in 6 functions')
print('framework:', lines(framework.load) + lines(framework.run), 'lines of code, plus', len(framework.METADATA), 'metadata rows')

print('\n== 3. Where would a change have to be made? ==')
code = {'bespoke': inspect.getsource(bespoke), 'framework': inspect.getsource(framework)}
loaders = {'bespoke': bespoke.JOBS, 'framework': [framework.load]}
for label in ('bespoke', 'framework'):
    print(f"{label:<10} places that create tables {code[label].count('CREATE TABLE')}, "
          f"places that write the audit {code[label].count('INSERT INTO audit')}, "
          f"loaders without trimming {sum('.strip()' not in inspect.getsource(f) for f in loaders[label])}")

print('\n== 4. A seventh source, added as one metadata row ==')
c = fresh()
framework.run(c, framework.METADATA + [{'source': 'products', 'target': 'products', 'key': 'product_id'}])
print('tables audited:', c.execute('SELECT count(*) FROM audit').fetchone()[0], ' products:', c.execute('SELECT name FROM products').fetchall())

print('\n== 5. When every exception becomes a flag ==')
for n in (3, 6, 12):
    print(f'{n:>2} yes/no flags in one loader: {2 ** n:>5} combinations to test')
print(f'12 flags split over 4 reader plug-ins of 3 each: {4 * 2 ** 3} combinations to test')
