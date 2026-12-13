"""Step 1 of the browser check: writes the jobs (examples and questions) as JSON. See browser_check.mjs."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, worker

root = os.path.dirname(os.path.dirname(lib.HERE))
open(os.path.join(root, 'assets', 'pyref-worker.mjs'), 'w', encoding='utf-8', newline='\n').write(worker.worker_js())
out, rec, jobs = lib.load_outputs(), lib.load_outputs('questions.json'), []
for s in lib.sections():
    for t in s['topics']:
        for tag, arg, code in t['parts']:
            if tag in ('code', 'morecode') and arg.split(' ')[0] == 'run':
                key = lib.code_key('run', code)
                jobs.append({'key': key, 'name': f"{s['slug']}#{t['id']}", 'kind': 'script', 'code': code, 'want': out[key]['out']})
for q in lib.interview():
    if q['code']:
        key = lib.code_key('interview', q['code'])
        jobs.append({'key': key, 'name': 'interview ' + q['id'], 'kind': 'script', 'code': q['code'], 'want': lib.load_outputs('interview.json')[key]})
for q in lib.questions():
    if q.get('local'):
        continue
    r = rec[lib.question_key(q)]
    if q['coding']:
        base = {'kind': 'tests', 'names': [n.strip() for n in q['fn'].split(',')], 'setup': q.get('setup', ''), 'tests': q['tests'] + q['hidden'],
                'expected': r['expected'], 'packages': q['packages'], 'key': 'q:' + q['slug']}
        jobs.append(dict(base, name='question ' + q['slug'], code=q['solution'], want='pass'))
        jobs.append(dict(base, name='starter ' + q['slug'], code=q['starter'], want='fail'))
        if q.get('alt'):
            jobs.append(dict(base, name='alternative ' + q['slug'], code=q['alt'], want='pass'))
    elif q['type'] == 'predict':
        jobs.append({'key': 'q:' + q['slug'], 'name': 'predict ' + q['slug'], 'kind': 'script', 'code': q['code'], 'want': r['out'], 'error': r.get('error')})
json.dump(jobs, open(sys.argv[1], 'w', encoding='utf-8'))
print(len(jobs), 'jobs')
