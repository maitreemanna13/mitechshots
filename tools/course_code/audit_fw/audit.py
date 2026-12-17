"""An audit framework across pipelines: one event model, a tamper-evident log, provenance and control checks.

Module 8 recorded what one load read and wrote. Here the question is the auditor's: for the figure in the
16 December regulatory report, which run produced it, from which input versions, which checks ran, who
approved it, and can you prove nobody edited the record afterwards? Every pipeline writes the same events to
an append-only log. Each event carries the SHA-256 of the previous one, so a changed record breaks the chain.
Control checks then look for runs published with failed checks, approvals by the run's own operator, and
pipelines that never write audit events at all. All data is generated.
"""
import hashlib
import json
import random
from datetime import datetime, timedelta

PIPELINES = {                       # pipeline -> (owner, required checks, critical?)
    'card_ingest': ('cards-team', ['row_count', 'manifest_match'], True),
    'payments_ingest': ('payments-team', ['row_count', 'manifest_match'], True),
    'fx_rates': ('treasury-data', ['rates_present'], True),
    'reg_report': ('reg-reporting', ['reconciled', 'no_open_breaks', 'totals_within_tolerance'], True),
    'marketing_extract': ('marketing-data', ['row_count'], False),
}
GENESIS = '0' * 64


class AuditLog:
    def __init__(self):
        self.events = []

    def append(self, **event):
        prev = self.events[-1]['hash'] if self.events else GENESIS
        body = dict(event, seq=len(self.events) + 1, prev=prev)
        body['hash'] = digest(body)
        self.events.append(body)
        return body


def digest(event):
    payload = {k: v for k, v in event.items() if k != 'hash'}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def verify(events):
    """Return the sequence numbers where the chain breaks (edited content or broken link)."""
    bad, prev = [], GENESIS
    for e in events:
        if e['prev'] != prev or digest(e) != e['hash']:
            bad.append(e['seq'])
        prev = e['hash']
    return bad


def run_pipeline(log, rng, day, pipeline, operator, inputs, fail=None, override_by=None, approver=None):
    owner, checks, _ = PIPELINES[pipeline]
    run_id = f'{pipeline}-{day:%Y%m%d}'
    t = day + timedelta(hours=2)
    log.append(type='run_start', run_id=run_id, pipeline=pipeline, operator=operator, t=t)
    for ds, ver in inputs:
        log.append(type='input', run_id=run_id, dataset=ds, version=ver, t=t)
    results = {}
    for c in checks:
        results[c] = 'FAIL' if c == fail else 'PASS'
        log.append(type='check', run_id=run_id, check=c, result=results[c], t=t + timedelta(minutes=5))
    if fail and override_by:
        log.append(type='override', run_id=run_id, check=fail, by=override_by, reason='deadline', t=t + timedelta(minutes=20))
    out_ver = hashlib.sha256(f'{run_id}{rng.random()}'.encode()).hexdigest()[:12]
    published = not fail or bool(override_by)
    if published:
        log.append(type='output', run_id=run_id, dataset=pipeline, version=out_ver, t=t + timedelta(minutes=30))
    if approver:
        log.append(type='approval', run_id=run_id, by=approver, t=t + timedelta(hours=1))
    log.append(type='run_end', run_id=run_id, status='PUBLISHED' if published else 'HELD', t=t + timedelta(hours=1, minutes=5))
    return run_id, (pipeline, out_ver) if published else None


def simulate(days=30, seed=13):
    rng = random.Random(seed)
    log = AuditLog()
    start = datetime(2026, 11, 17)
    for d in range(days):
        day = start + timedelta(days=d)
        outs = {}
        for p, op in [('card_ingest', 'svc-cards'), ('payments_ingest', 'svc-payments'), ('fx_rates', 'svc-treasury')]:
            fail = 'manifest_match' if (p == 'card_ingest' and d == 12) else None
            _, out = run_pipeline(log, rng, day, p, op, [(f'src.{p}', f'{day:%Y%m%d}')], fail=fail)
            outs[p] = out
        inputs = [o for o in outs.values() if o]
        if d == 21:      # published after a failed check, overridden by the run's operator, who also approves
            run_pipeline(log, rng, day, 'reg_report', 'j.okafor', inputs, fail='no_open_breaks',
                         override_by='j.okafor', approver='j.okafor')
        elif len(inputs) == 3:
            run_pipeline(log, rng, day, 'reg_report', 'svc-report', inputs, approver='a.mensah')
        else:
            run_pipeline(log, rng, day, 'reg_report', 'svc-report', inputs, fail='reconciled')
        # marketing_extract runs every day but was never wired to the audit log
    return log


def runs(events):
    out = {}
    for e in events:
        out.setdefault(e['run_id'], []).append(e)
    return out


def provenance(events, run_id):
    ev = runs(events)[run_id]
    return {
        'operator': next(e['operator'] for e in ev if e['type'] == 'run_start'),
        'inputs': [(e['dataset'], e['version']) for e in ev if e['type'] == 'input'],
        'checks': {e['check']: e['result'] for e in ev if e['type'] == 'check'},
        'overrides': [(e['check'], e['by']) for e in ev if e['type'] == 'override'],
        'output': next(((e['dataset'], e['version']) for e in ev if e['type'] == 'output'), None),
        'approved_by': [e['by'] for e in ev if e['type'] == 'approval'],
        'status': next(e['status'] for e in ev if e['type'] == 'run_end'),
    }


def control_findings(events):
    """Controls: required checks present; failed checks not published without an independent override;
    critical outputs approved by someone other than the operator; every catalogued pipeline audited."""
    found = []
    seen = set()
    for run_id, ev in runs(events).items():
        p = provenance(events, run_id)
        pipeline = next(e['pipeline'] for e in ev if e['type'] == 'run_start')
        seen.add(pipeline)
        _, required, critical = PIPELINES[pipeline]
        missing = [c for c in required if c not in p['checks']]
        if missing:
            found.append((run_id, f'required checks missing: {missing}'))
        failed = [c for c, r in p['checks'].items() if r == 'FAIL']
        if failed and p['output']:
            by = [b for c, b in p['overrides']]
            if not by:
                found.append((run_id, f'published with failed {failed} and no override'))
            elif p['operator'] in by:
                found.append((run_id, f'failed {failed} overridden by the run\'s own operator {p["operator"]}'))
        if critical and pipeline == 'reg_report' and p['output']:
            if not p['approved_by']:
                found.append((run_id, 'published without approval'))
            elif p['operator'] in p['approved_by']:
                found.append((run_id, f'approved by its own operator {p["operator"]} (segregation of duties)'))
    for pipeline in PIPELINES:
        if pipeline not in seen:
            found.append((pipeline, 'no audit events at all (coverage gap)'))
    return found
