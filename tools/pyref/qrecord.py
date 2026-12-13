"""Runs every question of questions/ in CPython and stores expected results in questions.json. Not part of the site build.

    PYREF_PYTHON=<python 3.14 with requirements-record.txt> PYREF_SPARK=<python with pyspark> python tools/pyref/qrecord.py [slug ...]

For coding questions: the solution defines the expected values, every alternative must give the same, every trap and the starter must fail.
For 'predict': the output is recorded. For other code: %solution must run without an error.
"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

PY = os.environ['PYREF_PYTHON']

CHILD = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from harness import run_tests, run_script
q = json.load(sys.stdin)
r, bad = {}, []
if q['coding']:
    names = [n.strip() for n in q['fn'].split(',')]
    tests = q['tests'] + q['hidden']
    go = lambda code, exp=None: run_tests(code, names, q.get('setup', ''), tests, exp)
    sol = go(q['solution'])
    if sol['error']:
        bad.append('solution: ' + sol['error'])
    else:
        exp = [{k: t[k] for k in ('value', 'repr', 'raises') if k in t} for t in sol['tests']]
        r['expected'] = exp
        if json.dumps(exp) != json.dumps([{k: t[k] for k in ('value', 'repr', 'raises') if k in t} for t in go(q['solution'])['tests']]) and not all(t['ok'] for t in go(q['solution'], exp)['tests']):
            bad.append('solution is not deterministic')
        def passes(code):
            x = go(code, exp)
            return not x['error'] and all(t['ok'] for t in x['tests']), x
        if 'alt' in q:
            ok, x = passes(q['alt'])
            if not ok:
                bad.append('alternative fails: %s %s' % (x['error'], [(e, t) for e, t in zip(tests, x['tests']) if not t['ok']][:2]))
        for n, code in enumerate(q['traps'] + [q['starter']]):
            if passes(code)[0]:
                bad.append('starter passes' if n == len(q['traps']) else 'trap %d passes all tests' % (n + 1))
elif q.get('code') and q['type'] == 'predict':
    x = run_script(q['code'])
    r['out'], r['error'] = x['stdout'].rstrip(), x['error']
elif q.get('code'):
    try:
        compile(q['code'], 'q', 'exec')
    except SyntaxError as e:
        bad.append('code: %s' % e)
if not q['coding'] and q.get('solution'):
    x = run_script(q['solution'])
    if x['error'] and not q.get('local'):
        bad.append('solution: ' + x['error'])
    compile(q['solution'], 'q', 'exec')
    if x['stdout'].strip():
        r['out'] = x['stdout'].rstrip()
sys.stdout.write('\nRESULT' + json.dumps([r, bad]) + '\n')
'''

def run(q):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        spark = 'PySpark' in q.get('local', '')
        exe = os.environ['PYREF_SPARK'] if spark else PY
        env = dict(os.environ, PYTHONUTF8='1', PYTHONHASHSEED='0')
        if spark:
            env.pop('SPARK_HOME', None); env['PYSPARK_PYTHON'] = env['PYSPARK_DRIVER_PYTHON'] = exe
        try:
            p = subprocess.run([exe, '-c', CHILD, lib.HERE], input=json.dumps(q).encode(), capture_output=True, cwd=d, env=env, timeout=120)
        except subprocess.TimeoutExpired:
            return {}, ['timeout']
    if p.returncode:
        return {}, [p.stderr.decode('utf-8', 'replace')[-700:]]
    return json.loads(next(l for l in p.stdout.decode('utf-8', 'replace').splitlines() if l.startswith('RESULT'))[6:])

def main(only):
    qs = lib.questions()
    topics = {(s['num'], t['id']) for s in lib.sections() for t in s['topics']}
    old, new, fails = lib.load_outputs('questions.json'), {}, []
    jobs = []
    for q in qs:
        if (q['sec'], q['topic']) not in topics:
            fails.append(f"{q['slug']}: no topic {q['topic']!r} in section {q['sec']}")
        q['key'] = lib.code_key('q', json.dumps([q.get(k) for k in ('type', 'fn', 'code', 'setup', 'solution', 'alt', 'tests', 'hidden', 'traps', 'starter')]))
        if q['key'] in old and q['slug'] not in only:
            new[q['key']] = old[q['key']]
        else:
            jobs.append(q)
    with ThreadPoolExecutor(3) as ex:
        for q, (r, bad) in zip(jobs, ex.map(run, jobs)):
            if bad:
                fails.append(f"{q['slug']}: " + ' | '.join(bad))
            else:
                new[q['key']] = r
                if os.environ.get('SHOW') and not q['coding'] and r.get('out') is not None:
                    print(f"--- {q['slug']}\n{r['out']}{' !! ' + r['error'] if r.get('error') else ''}")
                elif os.environ.get('SHOW') and q['coding']:
                    print(f"--- {q['slug']}", *(e.get('repr', e.get('raises'))[:150] for e in r['expected']), sep='\n    ')
    json.dump(new, open(os.path.join(lib.HERE, 'questions.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(qs), 'questions,', sum(q['coding'] for q in qs), 'coding,', len(jobs), 'run,', len(fails), 'failed')
    print('\n'.join(fails))
    sys.exit(bool(fails))

if __name__ == '__main__':
    main(sys.argv[1:])
