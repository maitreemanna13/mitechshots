"""Verifies cheats.txt and interview.txt by running them. Not part of the site build.

Every cheat line runs in order in one namespace; a note '= value' must equal repr(result). Sheets in mode 'check' are only compiled.
Interview code is run and its output stored in interview.json.
    PYREF_PYTHON=... PYREF_SPARK=... python tools/pyref/crecord.py
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, record

CHILD = r'''
import ast, asyncio, inspect, json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
ns, bad, n = {"__name__": "cheat"}, [], 0
exec(compile(spec["setup"], "setup", "exec"), ns)
async def run():
    global n
    for code, note in spec["rows"]:
        try:
            tree = ast.parse(code)
            last = tree.body.pop() if isinstance(tree.body[-1], ast.Expr) else None
            flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
            value = None
            if tree.body:
                r = eval(compile(tree, "line", "exec", flags), ns)
                if inspect.iscoroutine(r): await r
            if last is not None:
                value = eval(compile(ast.Expression(last.value), "line", "eval", flags), ns)
                if inspect.iscoroutine(value): value = await value
            if note.startswith("= "):
                n += 1
                if repr(value) != note[2:]:
                    bad.append("%s\n     got  %r\n     want %s" % (code, value, note[2:]))
        except BaseException as e:
            bad.append("%s\n     %s: %s" % (code, type(e).__name__, e))
asyncio.run(run())
print("\nRESULT" + json.dumps([n, bad]))
'''

def main():
    fails = 0
    for c in lib.cheats():
        rows = [r for _, g in c['groups'] for r in g]
        for code, _ in rows:
            compile(code, c['id'], 'exec', 0x2000)          # top-level await allowed
        if c['mode'] == 'check':
            print(f"{c['id']:22} {len(rows):3} lines, syntax only")
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            json.dump({'setup': c['setup'], 'rows': rows}, open(os.path.join(d, 'spec.json'), 'w', encoding='utf-8'))
            pre = {'aws': record.AWS_PRE, 'spark': record.SPARK_PRE}.get(c['mode'], '')
            open(os.path.join(d, 'child.py'), 'w', encoding='utf-8').write(pre + CHILD)
            exe = record.SPARK if c['mode'] == 'spark' else record.PY
            env = dict(os.environ, PYTHONUTF8='1', PYSPARK_PYTHON=exe, PYSPARK_DRIVER_PYTHON=exe)
            env.pop('SPARK_HOME', None); env.pop('APP_ENV', None)
            p = subprocess.run([exe, 'child.py', 'spec.json'], cwd=d, capture_output=True, env=env, timeout=240)
        line = next((l for l in p.stdout.decode('utf-8', 'replace').splitlines() if l.startswith('RESULT')), None)
        n, bad = json.loads(line[6:]) if line else (0, [p.stderr.decode('utf-8', 'replace')[-600:]])
        fails += len(bad)
        print(f"{c['id']:22} {len(rows):3} lines, {n} results checked, {len(bad)} failed", *bad, sep='\n   ' if bad else '')
    secs = {f"{s['slug']}#{t['id']}" for s in lib.sections() for t in s['topics']}
    slugs = {s['slug'] for s in lib.sections()}
    out = {}
    for q in lib.interview():
        if q['topic'] not in secs:
            print('interview: no topic', q['topic']); fails += 1
        if q['code']:
            r, err = record.run('run', q['code'])
            if err:
                print('interview', q['id'], err); fails += 1
            out[lib.code_key('interview', q['code'])] = r
    for _, rows in lib.packages():
        for r in rows:
            if r[5].strip('/').split('/')[-1] not in slugs:
                print('packages: no section', r); fails += 1
    json.dump(out, open(os.path.join(lib.HERE, 'interview.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(lib.interview()), 'interview questions,', len(out), 'with code;', fails, 'problems')
    sys.exit(bool(fails))

if __name__ == '__main__':
    main()
