"""Runs the runnable code of the Databricks guides on open-source Delta Lake (local PySpark) and stores the real output
in <guide>/outputs.json. Not part of the site build.

    python tools/dbxrec.py tools/dbxref [word ...]     words: run again what contains the word (file:topic or practice:slug)

Needs pyspark and delta-spark. Windows: the warehouse lives in a folder without spaces (DBX_WH, default C:/Users/Public/mt_dbx).
SQL code runs statement by statement; statements that return rows (queries, DESCRIBE, MERGE counts...) are shown like a notebook.
"""
import contextlib, datetime, io, json, os, re, shutil, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dbxlib
os.environ['PYSPARK_PYTHON'] = os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, DataFrame

ROOT = os.environ.get('DBX_WH', 'C:/Users/Public/mt_dbx')
WH, WORK = ROOT + '/wh', ROOT + '/work'

def session():
    from delta import configure_spark_with_delta_pip
    b = (SparkSession.builder.master('local[2]').appName('dbx').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.extensions', 'io.delta.sql.DeltaSparkSessionExtension')
         .config('spark.sql.catalog.spark_catalog', 'org.apache.spark.sql.delta.catalog.DeltaCatalog')
         .config('spark.sql.shuffle.partitions', '2').config('spark.sql.session.timeZone', 'UTC').config('spark.sql.ansi.enabled', 'true')
         .config('spark.databricks.delta.retentionDurationCheck.enabled', 'true')
         .config('spark.sql.sources.default', 'delta').config('spark.sql.legacy.createHiveTableByDefault', 'false')   # as on Databricks
         .config('spark.driver.memory', '2g').config('spark.sql.warehouse.dir', WH))
    s = configure_spark_with_delta_pip(b).getOrCreate()
    s.sparkContext.setLogLevel('OFF')
    return s

def clean(text):
    """local paths are shortened so the output does not show this machine"""
    for p in (f'file:{WH}', f'file:/{WH}', WH, f'file:{WORK}', f'file:/{WORK}', WORK):
        text = text.replace(p, '' if 'work' in p else 'file:/warehouse')
    return re.sub(r'/warehouse(/[^\s|]*)?', lambda m: '/warehouse' + (m.group(1) or ''), text)

def cell(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(v, float):
        return repr(round(v, 4))
    if hasattr(v, 'asDict'):
        return '{' + ', '.join(cell(x) for x in v) + '}'
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(cell(x) for x in v) + ']'
    if isinstance(v, dict):
        return '{' + ', '.join(f'{cell(a)} -> {cell(b)}' for a, b in v.items()) + '}'
    return str(v)

def rows(df):
    from pyspark.sql.types import TimestampType
    df = df.select([df[f.name].cast('string').alias(f.name) if isinstance(f.dataType, TimestampType) else df[f.name] for f in df.schema.fields])
    return [[clean(cell(x)) for x in r] for r in df.collect()]

def show(df, n=20):
    return df._jdf.showString(n, 60, False).rstrip('\n')

QUIET = re.compile(r'^\s*(CREATE|ALTER|DROP|SET|USE|INSERT\s+OVERWRITE|COMMENT|REFRESH|CACHE|UNCACHE|ANALYZE)\b', re.I)

def statements(sql):
    out, cur = [], []
    for line in sql.split('\n'):
        code = re.sub(r"\s*--[^'\"]*$", '', line).rstrip()       # a statement can end with ';  -- comment'
        if code.endswith(';'):
            cur.append(code[:-1])
            out.append('\n'.join(cur).strip()); cur = []
        else:
            cur.append(line)
    rest = '\n'.join(cur).strip()
    if rest:
        out.append(rest.rstrip(';'))
    return [s for s in out if re.sub(r'--.*', '', s).strip()]

def run_sql(spark, sql, last=False):
    shown, df = [], None
    for st in statements(sql):
        df = spark.sql(st)
        body = re.sub(r'^(\s*--.*\n)+', '', st + '\n').strip()
        if df.columns and not QUIET.match(body):
            shown.append(show(df))
    return ('\n\n'.join(shown), df) if last else '\n\n'.join(shown)

def run_py(code, ns):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, 'example', 'exec'), ns)
    return '\n'.join(l.rstrip() for l in buf.getvalue().split('\n')).strip('\n')

def nomagic(code):
    """notebook magics (%pip, %sql) are not Python: comment them out before the syntax check"""
    return re.sub(r'(?m)^(\s*)%', r'\1#%', code)

def setup_for(g, code):
    """the CREATE statements of setup.sql for the sample tables the code uses"""
    parts = [p for p in re.split(r'\n(?=CREATE )', g.setup()) if p.startswith('CREATE ')]
    need = []
    for p in parts:
        name = re.match(r'CREATE (?:OR REPLACE )?TABLE (\w+)', p).group(1)
        if re.search(rf'\b{name}\b', code):
            need.append(p)
    return '\n'.join(need)

def main(here, only):
    g = dbxlib.Guide(here)
    old, new, todo, bad = g.outputs(), {}, [], []
    def want(k, where, job):
        if k in old and not any(o in where for o in only):
            new[k] = old[k]
        else:
            todo.append((k, where, job))
    for s in g.pages():
        for t in s['topics']:
            for tag, arg, b in t['parts']:
                if tag in ('code', 'morecode'):
                    lang, kind, _ = dbxlib.code_arg(arg)
                    if kind == 'run':
                        want(dbxlib.key('run', lang + '\n' + b), f'{s["file"]}:{t["id"]}', ('run', lang, b))
                    elif lang == 'python':
                        compile(nomagic(b), t['id'], 'exec')
    for q in g.practice():
        if q['solution_arg'][1] == 'run':
            want(q['key'], 'practice:' + q['slug'], ('practice', q))
        elif q['solution_arg'][0] == 'python':
            compile(nomagic(q['solution']), q['slug'], 'exec')
    if not todo:
        print('nothing to run'); json.dump(new, open(os.path.join(g.here, 'outputs.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True); return
    shutil.rmtree(ROOT, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    os.chdir(WORK)
    spark = session()
    for k, where, job in todo:
        for t in spark.catalog.listTables():
            spark.sql(f'DROP TABLE IF EXISTS {t.name}')
        shutil.rmtree(WH, ignore_errors=True)
        for n in os.listdir(WORK):
            shutil.rmtree(n, ignore_errors=True) if os.path.isdir(n) else os.remove(n)
        ns = {'__name__': '__main__', 'spark': spark}
        exec('from pyspark.sql import Window, functions as F\nfrom delta.tables import DeltaTable', ns)
        try:
            if job[0] == 'run':
                _, lang, code = job
                prep = setup_for(g, code)
                if prep:
                    run_sql(spark, prep)
                out = run_sql(spark, code) if lang == 'sql' else run_py(code, ns)
                new[k] = {'out': clean(out)}
                if os.environ.get('SHOW'):
                    print('---', where); print(new[k]['out'])
            else:
                q = job[1]
                prep = '\n'.join(dbxlib.data_sql(*d) for d in q['data'])
                if prep:
                    run_sql(spark, prep)
                if q['setup']:
                    run_sql(spark, q['setup']) if q['setup_lang'] == 'sql' else run_py(q['setup'], ns)
                r = {}
                lang = q['solution_arg'][0]
                if lang == 'sql':
                    r['stdout'], df = run_sql(spark, q['solution'], last=True)
                else:
                    r['stdout'] = clean(run_py(q['solution'], ns)); df = ns.get('out')
                if isinstance(df, DataFrame) and df.columns and (lang == 'python' or not QUIET.match(statements(q['solution'])[-1])):
                    r['cols'], r['rows'] = df.columns, rows(df)
                    assert len(r['rows']) <= 40, 'more than 40 rows'
                    r['stdout'] = '' if lang == 'sql' else r['stdout']
                    if q.get('alt') and q['alt_arg'][1] == 'run':
                        for t in spark.catalog.listTables():
                            spark.sql(f'DROP TABLE IF EXISTS {t.name}')
                        shutil.rmtree(WH, ignore_errors=True)
                        if prep:
                            run_sql(spark, prep)
                        if q['setup']:
                            run_sql(spark, q['setup']) if q['setup_lang'] == 'sql' else run_py(q['setup'], ns)
                        if q['alt_arg'][0] == 'sql':
                            _, d2 = run_sql(spark, q['alt'], last=True)
                        else:
                            n2 = dict(ns); n2.pop('out', None); run_py(q['alt'], n2); d2 = n2.get('out')
                        got = rows(d2)
                        assert sorted(got) == sorted(r['rows']), f'alternative differs:\n{got}\n{r["rows"]}'
                r['stdout'] = clean(r['stdout'])
                assert r['stdout'] or r.get('rows') is not None, 'no result'
                new[k] = r
                if os.environ.get('SHOW'):
                    print('---', where); print(r['stdout']); print(r.get('cols'), *r.get('rows', []), sep='\n')
        except BaseException as e:
            bad.append(f'--- {where}\n' + ''.join(traceback.format_exception_only(type(e), e))[:900])
        finally:
            for x in spark.streams.active:
                x.stop()
            spark.catalog.clearCache()
    json.dump(new, open(os.path.join(g.here, 'outputs.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(todo) - len(bad), 'recorded,', len(new), 'stored,', len(bad), 'failed')
    print('\n'.join(bad))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1], sys.argv[2:])
