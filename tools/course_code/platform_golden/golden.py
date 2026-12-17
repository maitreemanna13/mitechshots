"""A self-service data platform for Kestrel Freight in miniature (fictional company, generated data).

Standard library only. A team files a request; policy checks it; a golden-path template scaffolds the repo; a
provisioning plan creates platform resources idempotently; the catalog records the result; scorecards and DORA
metrics show whether the platform helps.
"""
import random
import re
from datetime import datetime, timedelta
from statistics import median

# ---------- 1. request + policy as code ----------
TEAMS = {'ops-analytics': 'CC-410', 'billing-data': 'CC-220', 'network-planning': 'CC-305'}
TIERS = {'bronze', 'silver', 'gold'}


def check_request(req):
    errors = []
    if not re.fullmatch(r'[a-z][a-z0-9-]{2,40}', req.get('name', '')):
        errors.append('name must be lower-case kebab-case')
    if req.get('team') not in TEAMS:
        errors.append('team must be a registered team')
    if not req.get('owner', '').endswith('@kestrel.example'):
        errors.append('owner must be a named person')
    if req.get('tier') not in TIERS:
        errors.append('tier must be bronze, silver or gold')
    if req.get('pii') and not req.get('privacy_review'):
        errors.append('PII needs a privacy review id')
    if req.get('tier') == 'gold' and not req.get('on_call'):
        errors.append('gold tier needs an on-call rota')
    if req.get('workers', 1) > 8:
        errors.append('more than 8 workers needs a capacity request')
    return errors


# ---------- 2. golden-path scaffold ----------
TEMPLATE = {
    'databricks.yml': 'bundle:\n  name: {name}\ninclude: [resources/*.yml]\ntargets:\n  dev: {{mode: development, default: true}}\n'
                      '  prod: {{mode: production, run_as: {{service_principal_name: sp-{name}-prod}}}}\n',
    'resources/{snake}_job.yml': 'resources:\n  jobs:\n    {snake}:\n      name: {name}\n      tags: {{team: {team}, cost_centre: {cc}, tier: {tier}}}\n'
                                 '      email_notifications: {{on_failure: [{owner}]}}\n',
    'src/{snake}/transform.py': '"""Transforms for {name}. Keep functions pure so they are easy to test."""\n',
    'tests/test_transform.py': 'from {snake}.transform import *  # starter unit test\n',
    'tests/data_tests.yml': 'not_null: [id]\nunique: [id]\n',
    '.github/workflows/ci.yml': 'on: [pull_request]\njobs: {{test: {{runs-on: ubuntu-latest, steps: [pytest, bundle validate]}}}}\n',
    'CODEOWNERS': '* @{team}\n',
    'README.md': '# {name}\nOwner: {owner}. Tier: {tier}. Runbook: docs/runbook.md\n',
    'docs/runbook.md': '# Runbook for {name}\nAlerts go to {owner}.\n',
}


def scaffold(req):
    v = dict(req, snake=req['name'].replace('-', '_'), cc=TEAMS[req['team']])
    return {path.format(**v): body.format(**v) for path, body in TEMPLATE.items()}


# ---------- 3. idempotent provisioning plan ----------
def desired(req):
    snake = req['name'].replace('-', '_')
    res = {
        'schema': ('kestrel_prod.%s' % snake, {'owner': 'grp-' + req['team']}),
        'service_principal': ('sp-%s-prod' % req['name'], {}),
        'grant': ('USE SCHEMA, SELECT, MODIFY on %s to sp-%s-prod' % (snake, req['name']), {}),
        'grant_read': ('SELECT on %s to grp-%s' % (snake, req['team']), {}),
        'budget_tag': ('cost_centre=%s' % TEAMS[req['team']], {}),
        'alert': ('failure alert to %s' % req['owner'], {}),
    }
    if req['tier'] == 'gold':
        res['slo'] = ('freshness < 2h, success > 99%', {})
    return res


def provision(state, req):
    actions = []
    for kind, (name, attrs) in desired(req).items():
        key = (kind, name)
        if key not in state:
            actions.append(('create', kind, name))
        elif state[key] != attrs:
            actions.append(('update', kind, name))
        state[key] = attrs
    return actions


# ---------- 4. catalog ----------
class Catalog:
    def __init__(self):
        self.items = {}

    def register(self, req, files):
        self.items[req['name']] = {'team': req['team'], 'owner': req['owner'], 'tier': req['tier'],
                                   'pii': bool(req.get('pii')), 'files': len(files)}

    def search(self, **kw):
        return sorted(n for n, i in self.items.items() if all(i.get(k) == v for k, v in kw.items()))


# ---------- 5. scorecards ----------
CHECKS = ['owner', 'tests', 'data_tests', 'alerts', 'runbook', 'slo', 'ci']


def maturity(p):
    have = {c for c in CHECKS if p.get(c)}
    missing = [c for c in CHECKS if c not in have]
    if not {'owner', 'alerts'} <= have:
        level = 'at risk'
    elif have == set(CHECKS):
        level = 'gold'
    elif {'tests', 'data_tests', 'ci'} <= have:
        level = 'silver'
    else:
        level = 'bronze'
    return level, missing


def scaffold_checks(files, req):
    """What a freshly scaffolded pipeline already has, read from the generated files."""
    joined = '\n'.join(files.values())
    return {'owner': 'Owner: ' in files.get('README.md', ''),
            'tests': any(p.startswith('tests/test_') for p in files),
            'data_tests': 'tests/data_tests.yml' in files,
            'alerts': 'on_failure' in joined,
            'runbook': 'docs/runbook.md' in files,
            'slo': req['tier'] == 'gold' and 'slo' in desired(req),
            'ci': any(p.startswith('.github/workflows/') for p in files)}


EXISTING = {
    'shipments-daily':   dict(owner=1, tests=1, data_tests=1, alerts=1, runbook=1, slo=1, ci=1),
    'carrier-rates':     dict(owner=1, tests=1, data_tests=1, alerts=1, runbook=0, slo=0, ci=1),
    'fuel-surcharge':    dict(owner=1, tests=0, data_tests=1, alerts=1, runbook=1, slo=0, ci=0),
    'depot-capacity':    dict(owner=0, tests=0, data_tests=0, alerts=0, runbook=0, slo=0, ci=0),
    'customs-docs':      dict(owner=1, tests=1, data_tests=0, alerts=0, runbook=0, slo=0, ci=1),
}


# ---------- 6. DORA metrics from a deploy log ----------
def deploy_log(seed, days, per_week, lead_hours, fail_rate, restore_hours):
    rng = random.Random(seed)
    start = datetime(2026, 6, 1)
    log = []
    n = int(days / 7 * per_week)
    for i in range(n):
        at = start + timedelta(hours=rng.uniform(0, days * 24))
        failed = rng.random() < fail_rate
        log.append({'deployed': at, 'lead_h': rng.uniform(*lead_hours), 'failed': failed,
                    'restore_h': rng.uniform(*restore_hours) if failed else None})
    return sorted(log, key=lambda d: d['deployed'])


def dora(log, days):
    failures = [d for d in log if d['failed']]
    return {'deploys per week': round(len(log) / (days / 7), 1),
            'median change lead time (h)': round(median(d['lead_h'] for d in log), 1),
            'change fail rate': round(len(failures) / len(log), 2),
            'median recovery time (h)': round(median(d['restore_h'] for d in failures), 1) if failures else None}


BEFORE = dict(seed=11, days=91, per_week=2, lead_hours=(48, 240), fail_rate=0.25, restore_hours=(2, 20))
AFTER = dict(seed=12, days=91, per_week=9, lead_hours=(2, 30), fail_rate=0.08, restore_hours=(0.2, 3))
