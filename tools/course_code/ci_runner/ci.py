"""A local model of a CI/CD runner for a data pipeline repository.

It reads workflow.yml (a subset of GitHub Actions syntax), decides from the event and changed paths whether the
workflow runs, orders jobs by 'needs', expands a matrix, runs each step as a real command in a copy of a small
project, builds one artefact, and deploys that same artefact to environments. Production needs an approval.
Real GitHub Actions and Jenkins syntax is shown in the chapter as untested snippets.
"""
import fnmatch
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))

PROJECT = {
    'src/__init__.py': '',
    'src/transform.py': '''from decimal import Decimal, ROUND_HALF_UP


def shipment_cost(weight_kg, rate_per_kg, min_charge=Decimal('12.00')):
    """Cost of a shipment: weight times rate, never below the minimum charge, rounded to pence."""
    if weight_kg is None or weight_kg < 0:
        raise ValueError('weight must be a non-negative number')
    cost = Decimal(str(weight_kg)) * Decimal(str(rate_per_kg))
    return max(cost, min_charge).quantize(Decimal('0.01'), ROUND_HALF_UP)
''',
    'tests/__init__.py': '',
    'tests/test_transform.py': '''import unittest
from decimal import Decimal

from src.transform import shipment_cost


class Cost(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(shipment_cost(100, '0.35'), Decimal('35.00'))

    def test_minimum(self):
        self.assertEqual(shipment_cost(2, '0.35'), Decimal('12.00'))

    def test_rejects_negative(self):
        with self.assertRaises(ValueError):
            shipment_cost(-1, '0.35')
''',
    'tests/data_check.py': '''import sys
from decimal import Decimal

sys.path.insert(0, '.')
from src.transform import shipment_cost

SAMPLES = {
    'typical': [(120.5, '0.35'), (40, '0.42'), (800, '0.18')],
    'edge_cases': [(0, '0.35'), (34.2857, '0.35'), (1e-6, '0.35')],
}
rows = SAMPLES[sys.argv[1]]
costs = [shipment_cost(w, r) for w, r in rows]
assert all(c >= Decimal('12.00') for c in costs), costs
assert all(c == c.quantize(Decimal('0.01')) for c in costs), costs
print(sys.argv[1], 'ok', [str(c) for c in costs])
''',
    'docs/README.md': 'Shipments pipeline\\n',
}


def load_workflow(path=os.path.join(HERE, 'workflow.yml')):
    with open(path) as f:
        wf = yaml.safe_load(f)
    wf['on'] = wf.pop('on', None) or wf.pop(True)          # YAML 1.1 reads a bare 'on' key as true
    return wf


def triggered(wf, event):
    spec = wf['on'].get(event['type'])
    if spec is None:
        return False, 'event not configured'
    ref = event['ref']
    if event['type'] == 'push':
        ok_branch = ref.startswith('refs/heads/') and ref[11:] in spec.get('branches', [])
        ok_tag = ref.startswith('refs/tags/') and any(fnmatch.fnmatch(ref[10:], p) for p in spec.get('tags', []))
        if not (ok_branch or ok_tag):
            return False, 'ref not configured'
        if ok_tag:
            return True, 'tag'                               # tags run regardless of paths
    paths = spec.get('paths')
    if paths and not any(fnmatch.fnmatch(c, p) for c in event['changed'] for p in paths):
        return False, 'no matching paths changed'
    return True, 'paths matched'


def condition(expr, ref):
    if expr is None:
        return True
    m = re.fullmatch(r"github\.ref == '([^']+)'", expr)
    if m:
        return ref == m.group(1)
    m = re.fullmatch(r"startsWith\(github\.ref, '([^']+)'\)", expr)
    if m:
        return ref.startswith(m.group(1))
    raise ValueError(f'unsupported condition: {expr}')


def order(jobs):
    done, out = set(), []
    while len(out) < len(jobs):
        ready = [j for j in jobs if j not in done and all(n in done for n in jobs[j].get('needs', []))]
        if not ready:
            raise ValueError('cycle in needs')
        for j in ready:
            out.append(j)
            done.add(j)
    return out


def expand(job):
    matrix = job.get('strategy', {}).get('matrix')
    if not matrix:
        return [({}, job.get('steps', []))]
    (key, values), = matrix.items()
    return [({key: v}, job.get('steps', [])) for v in values]


def run_step(step, workdir, vars_):
    if 'artifact' in step:
        path = os.path.join(workdir, step['artifact'])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with zipfile.ZipFile(path, 'w') as z:
            for name in sorted(PROJECT):
                if name.startswith('src/'):
                    info = zipfile.ZipInfo(name, date_time=(2026, 12, 17, 0, 0, 0))
                    with open(os.path.join(workdir, name), 'rb') as f:
                        z.writestr(info, f.read())
        with open(path, 'rb') as f:
            return 0, 'sha256 ' + hashlib.sha256(f.read()).hexdigest()[:12]
    cmd = step['run']
    for k, v in vars_.items():
        cmd = cmd.replace('${{ matrix.%s }}' % k, str(v))
    parts = cmd.split()
    if parts[0] == 'python':
        parts[0] = sys.executable
    r = subprocess.run(parts, cwd=workdir, capture_output=True, text=True)
    last = (r.stdout.strip() or r.stderr.strip()).splitlines()
    return r.returncode, last[-1] if last else 'ok'


def run(wf, event, changes=None, approvals=(), environments=None):
    """Run the workflow for one event. Returns (triggered, reason, results, deployments)."""
    ok, reason = triggered(wf, event)
    if not ok:
        return False, reason, [], environments or {}
    environments = {} if environments is None else environments
    with tempfile.TemporaryDirectory() as work:
        for name, text in PROJECT.items():
            full = os.path.join(work, name)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', newline='\n') as f:
                f.write((changes or {}).get(name, text))
        status, results, artifact = {}, [], None
        for name in order(wf['jobs']):
            job = wf['jobs'][name]
            if any(status.get(n) != 'success' for n in job.get('needs', [])):
                status[name] = 'skipped'
                results.append((name, 'skipped', 'a needed job did not succeed'))
                continue
            if not condition(job.get('if'), event['ref']):
                status[name] = 'skipped'
                results.append((name, 'skipped', f'if: {job["if"]}'))
                continue
            env = job.get('environment')
            if env:
                if env == 'production' and 'production' not in approvals:
                    status[name] = 'waiting'
                    results.append((name, 'waiting', 'production needs approval'))
                    continue
                environments[env] = artifact
                status[name] = 'success'
                results.append((name, 'success', f'deployed artefact {artifact} to {env}'))
                continue
            job_ok = True
            for vars_, steps in expand(job):
                label = name + (f' [{",".join(f"{k}={v}" for k, v in vars_.items())}]' if vars_ else '')
                for step in steps:
                    code, out = run_step(step, work, vars_)
                    if 'artifact' in step and code == 0:
                        artifact = out.split()[1]
                    results.append((label, 'success' if code == 0 else 'failure', out))
                    if code != 0:
                        job_ok = False
                        break
            status[name] = 'success' if job_ok else 'failure'
    return True, reason, results, environments
