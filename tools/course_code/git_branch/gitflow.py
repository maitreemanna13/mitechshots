"""Branching strategies for a data team, run with real git in a throwaway folder.

Kestrel Freight's data team keeps SQL models and pipeline config in one repository. The lab drives git with a
fixed author, fixed dates and no user or system config, so every run gives the same history. It compares
trunk-based development with long-lived branches, produces and resolves a real merge conflict on a SQL model,
carries a hotfix to two branches with cherry-pick, and undoes a bad change on main with revert.
"""
import os
import subprocess
import tempfile
from datetime import datetime, timedelta

T0 = datetime(2026, 12, 1, 9, 0)


class Repo:
    def __init__(self, path):
        self.path, self.clock = path, T0
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME='Kestrel Dev', GIT_AUTHOR_EMAIL='dev@kestrel.example',
                        GIT_COMMITTER_NAME='Kestrel Dev', GIT_COMMITTER_EMAIL='dev@kestrel.example')
        self.git('init', '-q', '-b', 'main')
        for k, v in [('core.autocrlf', 'false'), ('commit.gpgsign', 'false'), ('merge.conflictstyle', 'merge')]:
            self.git('config', k, v)

    def git(self, *args, check=True):
        stamp = self.clock.strftime('%Y-%m-%dT%H:%M:%S+0000')
        env = dict(self.env, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        r = subprocess.run(['git', *args], cwd=self.path, env=env, capture_output=True, text=True)
        if check and r.returncode != 0:
            raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
        return r

    def write(self, name, text):
        full = os.path.join(self.path, name)
        os.makedirs(os.path.dirname(full) or self.path, exist_ok=True)
        with open(full, 'w', newline='\n') as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.path, name)) as f:
            return f.read()

    def commit(self, msg, files, hours=1):
        self.clock += timedelta(hours=hours)
        for name, text in files.items():
            self.write(name, text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', msg)

    def count(self, rng):
        return int(self.git('rev-list', '--count', rng).stdout)

    def ahead_behind(self, a, b):
        behind, ahead = self.git('rev-list', '--left-right', '--count', f'{b}...{a}').stdout.split()
        return int(ahead), int(behind)

    def subjects(self, ref='HEAD', n=20):
        return self.git('log', '--format=%s', f'-{n}', ref).stdout.splitlines()


MODEL = """select
  shipment_id,
  route_id,
  weight_kg,
  delivered_at
from {{ ref('stg_shipments') }}
where status = 'DELIVERED'
"""


def trunk_based(tmp):
    """Small branches, merged within a day, each rebased on main first."""
    r = Repo(tmp)
    r.commit('init: shipments model', {'models/fct_shipments.sql': MODEL, 'README.md': 'Kestrel data\n'})
    ages = []
    for i, (feat, change) in enumerate([('add-carrier', ('route_id,', 'route_id,\n  carrier_id,')),
                                        ('cast-weight', ('weight_kg,', 'cast(weight_kg as decimal(10,2)) as weight_kg,')),
                                        ('late-flag', ('delivered_at', 'delivered_at,\n  delivered_at > promised_at as is_late'))]):
        start = r.clock
        r.git('switch', '-q', '-c', feat)
        text = r.read('models/fct_shipments.sql').replace(*change)
        r.commit(f'feat: {feat}', {'models/fct_shipments.sql': text}, hours=3)
        r.git('switch', '-q', 'main')
        r.clock += timedelta(hours=2)
        r.git('merge', '-q', '--no-ff', feat, '-m', f'merge {feat}')
        r.git('branch', '-q', '-d', feat)
        ages.append((feat, (r.clock - start).total_seconds() / 3600))
        r.clock += timedelta(hours=16)
    return r, ages


def long_lived(tmp):
    """A develop branch and a feature branch that live for two weeks while main moves on."""
    r = Repo(tmp)
    r.commit('init: shipments model', {'models/fct_shipments.sql': MODEL})
    r.git('switch', '-q', '-c', 'develop')
    r.git('switch', '-q', '-c', 'feature/route-cost')
    for d in range(10):                                   # two weeks of feature work
        text = r.read('models/fct_shipments.sql')
        if d == 0:
            text = text.replace("where status = 'DELIVERED'", "where status in ('DELIVERED', 'RETURNED')")
        r.commit(f'wip route cost {d + 1}', {'models/fct_shipments.sql': text,
                                             f'models/route_cost_{d}.sql': f'select {d} as step\n'}, hours=24)
    r.git('switch', '-q', 'main')
    r.clock = T0 + timedelta(days=3)
    text = r.read('models/fct_shipments.sql').replace("where status = 'DELIVERED'",
                                                     "where status = 'DELIVERED' and is_test = false")
    r.commit('fix: exclude test shipments', {'models/fct_shipments.sql': text})
    for d in range(6):
        r.commit(f'chore: docs {d + 1}', {f'docs/page_{d}.md': 'doc\n'}, hours=24)
    return r


def merge_conflict(r):
    """Merge main into the feature branch and resolve the conflict on the WHERE clause by hand."""
    r.git('switch', '-q', 'feature/route-cost')
    res = r.git('merge', 'main', '-m', 'merge main', check=False)
    conflicted = r.git('diff', '--name-only', '--diff-filter=U').stdout.split()
    text = r.read('models/fct_shipments.sql')
    resolved = text.split('<<<<<<<')[0] + "where status in ('DELIVERED', 'RETURNED') and is_test = false\n"
    r.write('models/fct_shipments.sql', resolved)
    r.git('add', 'models/fct_shipments.sql')
    r.clock += timedelta(hours=1)
    r.git('commit', '-q', '--no-edit')
    return res.returncode, conflicted, text.count('<<<<<<<'), r.read('models/fct_shipments.sql').splitlines()[-1]


def hotfix(r):
    """A production fix lands on main, then is carried to develop with cherry-pick."""
    r.git('switch', '-q', 'main')
    r.commit('hotfix: null weights to 0', {'models/fix_weights.sql': 'select coalesce(weight_kg, 0) as weight_kg\n'})
    fix = r.git('rev-parse', 'HEAD').stdout.strip()
    r.git('switch', '-q', 'develop')
    r.clock += timedelta(minutes=30)
    r.git('cherry-pick', '-x', fix)
    on_dev = r.git('log', '-1', '--format=%B', 'develop').stdout
    return 'cherry picked from commit' in on_dev, os.path.exists(os.path.join(r.path, 'models/fix_weights.sql'))


def revert_bad(r):
    """A bad commit reaches main; revert creates a new commit that undoes it, keeping history."""
    r.git('switch', '-q', 'main')
    before = r.read('models/fct_shipments.sql')
    r.commit('feat: drop status filter (bad)', {'models/fct_shipments.sql': before.replace('where', '-- where')})
    n_before = r.count('HEAD')
    r.clock += timedelta(hours=1)
    r.git('revert', '--no-edit', 'HEAD')
    r.git('tag', '-a', 'v1.4.1', '-m', 'release 1.4.1')
    return r.read('models/fct_shipments.sql') == before, r.count('HEAD') - n_before, r.git('describe').stdout.strip()


def run():
    out = {}
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        t, ages = trunk_based(a)
        out['trunk'] = {'ages': ages, 'commits': t.count('main'), 'branches': t.git('branch', '--format=%(refname:short)').stdout.split(),
                        'final': t.read('models/fct_shipments.sql')}
        r = long_lived(b)
        out['long'] = {'ahead_behind': r.ahead_behind('feature/route-cost', 'main')}
        out['conflict'] = merge_conflict(r)
        out['hotfix'] = hotfix(r)
        out['revert'] = revert_bad(r)
        out['log'] = r.subjects('main', 4)
    return out
