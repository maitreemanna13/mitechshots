"""Runs the code of the Spark guide on local PySpark and stores the real results in outputs.json. Not part of the site build.

    python tools/sparkref/record.py [word ...]      words: run again what contains the word (page file, topic or question)

ANSI mode is on, as in Spark 4, so results are the same on 3.5 and 4.x. 'local' code is only compiled.
Practice: the solution defines the expected output; %optimized and %sql must return the same rows.
"""
import contextlib, datetime, io, json, os, re, shutil, sys, tempfile, traceback, decimal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slib as lib
os.environ['PYSPARK_PYTHON'] = os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, DataFrame

def session():
    s = (SparkSession.builder.master('local[2]').config('spark.ui.enabled', 'false').config('spark.ui.showConsoleProgress', 'false')
         .config('spark.sql.shuffle.partitions', '2').config('spark.sql.session.timeZone', 'UTC').config('spark.sql.ansi.enabled', 'true')
         .config('spark.driver.memory', '2g').config('spark.sql.warehouse.dir', os.path.join(tempfile.gettempdir(), 'sparkref-wh')).getOrCreate())
    s.sparkContext.setLogLevel('OFF')
    return s

def cell(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d %H:%M:%S')
    if hasattr(v, 'asDict'):
        return '{' + ', '.join(cell(x) for x in v) + '}'
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(cell(x) for x in v) + ']'
    if isinstance(v, dict):
        return '{' + ', '.join(f'{cell(a)} -> {cell(b)}' for a, b in v.items()) + '}'
    if isinstance(v, float):
        return repr(round(v, 4))
    return str(v)

def rows(df):
    # timestamps are formatted by Spark in the session zone (UTC); collect() would turn them into this machine's local time
    from pyspark.sql.types import TimestampType
    df = df.select([df[f.name].cast('string').alias(f.name) if isinstance(f.dataType, TimestampType) else df[f.name] for f in df.schema.fields])
    return [[cell(x) for x in r] for r in df.collect()]

def run(code, ns):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, 'example', 'exec'), ns)
    return '\n'.join(l.rstrip() for l in buf.getvalue().split('\n')).strip('\n')

def main(only):
    old, new, todo, bad = lib.outputs(), {}, [], []
    def want(k, where, job):
        if k in old and not any(o in where for o in only):
            new[k] = old[k]
        else:
            todo.append((k, where, job))
    def code(kind_arg, c, where, prep=''):
        kind = lib.kind_of(kind_arg)[0]
        if kind == 'local':
            compile(c, where, 'exec')
        elif kind == 'run':
            want(lib.key('run', prep + c), where, ('run', prep, c))
    for s in lib.pages():
        for t in s['topics']:
            for tag, arg, b in t['parts']:
                if tag in ('code', 'morecode'):
                    code(arg, b, f'{s["file"]}:{t["id"]}')
    if os.path.exists(os.path.join(lib.HERE, 'projects.txt')):
        for p in lib.projects():
            data = '\n'.join(b for t, _, b in p['parts'] if t == 'data')
            for tag, arg, b in p['parts']:
                if tag == 'code':
                    code(arg, b, 'project:' + p['slug'], data + '\n')
    for q in lib.practice():
        if q['local']:
            compile(q['solution'], q['slug'], 'exec')
        else:
            want(q['key'], 'practice:' + q['slug'], ('practice', q))
    work = tempfile.mkdtemp(prefix='sparkref-')          # the JVM keeps the folder it was started in, so all examples share this one
    os.chdir(work)
    spark = session()
    for k, where, job in todo:
        for n in os.listdir(work):
            shutil.rmtree(n, ignore_errors=True) if os.path.isdir(n) else os.remove(n)
        s = spark.newSession()
        ns = {'__name__': '__main__'}
        try:
            exec('from pyspark.sql import Window, functions as F', ns); ns['spark'] = s
            if job[0] == 'run':
                if not job[1]:
                    exec(re.sub(r'^spark = .*$', '', lib.SETUP, flags=re.M), ns); ns['spark'] = s
                else:
                    exec(job[1], ns)
                new[k] = {'out': run(job[2], ns)}
                if os.environ.get('SHOW'):
                    print('---', where); print(new[k]['out'])
            else:
                q = job[1]
                exec(q['prep'], ns)
                views = {n: v for n, v in ns.items() if isinstance(v, DataFrame)}
                for n, v in views.items():
                    if not v.isStreaming:
                        v.createOrReplaceTempView(n)
                r = {}
                r['stdout'] = run(q['solution'], ns)
                if isinstance(ns.get('out'), DataFrame):
                    r['cols'], r['rows'] = ns['out'].columns, rows(ns['out'])
                    assert len(r['rows']) <= 40, 'more than 40 rows'
                    for alt in ('optimized', 'sql'):
                        if q.get(alt):
                            if alt == 'sql':
                                got = rows(s.sql(q['sql']))
                            else:
                                n2 = dict(ns); n2.pop('out'); run(q['optimized'], n2); got = rows(n2['out'])
                            assert sorted(got) == sorted(r['rows']), f'{alt} differs:\n{got}\n{r["rows"]}'
                assert r['stdout'] or 'rows' in r, 'no result'
                new[k] = r
                if os.environ.get('SHOW'):
                    print('---', where); print(r['stdout']); print(r.get('cols'), *r.get('rows', []), sep='\n')
        except BaseException as e:
            bad.append(f'--- {where}\n' + ''.join(traceback.format_exception_only(type(e), e))[:700])
        finally:
            for x in s.streams.active:
                x.stop()
            s.catalog.clearCache()
    json.dump(new, open(os.path.join(lib.HERE, 'outputs.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(todo) - len(bad), 'recorded,', len(new), 'stored,', len(bad), 'failed')
    print('\n'.join(bad))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
