"""Kestrel Freight's deployment framework, end to end, in miniature (fictional company, generated changes).

Standard library only. Each change carries flags describing what is really in it (a secret, a logic bug, a broken
contract...). Every stage is a gate that can only see what its kind of check can see. The run shows which layer
stops which defect, what reaches production, and what rollback costs.
"""
import hashlib

STAGES = [   # name, minutes it takes when it runs
    ('policy and secret scan', 1), ('unit tests', 4), ('contract check', 1), ('build artefact', 3),
    ('deploy test + data tests', 18), ('approval', None), ('prod blue-green + gate', 12), ('post-switch checks', 5),
]

CHANGES = [
    {'id': 'PR-301', 'title': 'feat: add carrier column to fct_shipments', 'author': 'maya', 'approver': 'maya',
     'second_approver': 'lead-ravi', 'wait': 95},
    {'id': 'PR-302', 'title': 'fix: retry carrier API on timeout', 'author': 'tom', 'has_secret': True},
    {'id': 'PR-303', 'title': 'feat: rename weight to weight_value', 'author': 'li', 'breaks_contract': True},
    {'id': 'PR-304', 'title': 'fix: tidy SLA calculation', 'author': 'tom', 'logic_bug': 'boundary',
     'unit_tests_cover_it': False, 'visible_in_test_data': True},
    {'id': 'PR-305', 'title': 'feat: faster dedupe of tracking events', 'author': 'li', 'approver': 'lead-ravi',
     'wait': 40, 'logic_bug': 'drops late events', 'unit_tests_cover_it': False, 'visible_in_test_data': False,
     'prod_row_change': -0.015, 'creates_duplicates': 0},
    {'id': 'PR-306', 'title': 'feat: merge depot dimension', 'author': 'maya', 'approver': 'lead-ravi', 'wait': 30,
     'logic_bug': 'fan-out join', 'unit_tests_cover_it': False, 'visible_in_test_data': False,
     'prod_row_change': 0.012, 'creates_duplicates': 418},
]


def artefact(change):
    return hashlib.sha256(('%s|%s' % (change['id'], change['title'])).encode()).hexdigest()[:12]


def gate_result(stage, c, gate_limit=0.02):
    """Return (passed, note). Each stage sees only what its check can see."""
    if stage == 'policy and secret scan':
        return (False, 'secret found in diff') if c.get('has_secret') else (True, '')
    if stage == 'unit tests':
        return (False, 'unit test failed: %s' % c['logic_bug']) if c.get('logic_bug') and c.get(
            'unit_tests_cover_it') else (True, '')
    if stage == 'contract check':
        return (False, 'breaking: column weight removed') if c.get('breaks_contract') else (True, '')
    if stage == 'build artefact':
        return True, 'artefact %s' % artefact(c)
    if stage == 'deploy test + data tests':
        return (False, 'golden/data test failed: %s' % c['logic_bug']) if c.get('logic_bug') and c.get(
            'visible_in_test_data') else (True, '')
    if stage == 'approval':
        if c.get('approver') == c['author']:
            if c.get('second_approver'):
                return True, 'self-approval refused; approved by %s' % c['second_approver']
            return False, 'self-approval refused'
        return True, 'approved by %s' % c['approver']
    if stage == 'prod blue-green + gate':
        change = c.get('prod_row_change', 0.0)
        return (False, 'row change %+.1f%% over limit' % (100 * change)) if abs(change) > gate_limit else \
            (True, 'row change %+.1f%%' % (100 * change))
    if stage == 'post-switch checks':
        d = c.get('creates_duplicates', 0)
        return (False, '%d duplicate keys -> rolled back' % d) if d else (True, '')
    raise ValueError(stage)


def bump(version, title):
    major, minor, patch = map(int, version.split('.'))
    return '%d.%d.0' % (major, minor + 1) if title.startswith('feat') else '%d.%d.%d' % (major, minor, patch + 1)


def run(changes=CHANGES, start_version='1.4.1', rollback_minutes=2):
    live, results = start_version, []
    for c in changes:
        minutes, notes = 0, []
        outcome, stopped_at = 'released', None
        for stage, cost in STAGES:
            minutes += c.get('wait', 0) if stage == 'approval' else cost
            ok, note = gate_result(stage, c)
            if note:
                notes.append(note)
            if not ok:
                stopped_at = stage
                outcome = 'rolled back' if stage == 'post-switch checks' else 'stopped'
                break
        version = None
        if outcome == 'released':
            live = version = bump(live, c['title'])
        elif outcome == 'rolled back':
            version = bump(live, c['title']) + ' (withdrawn)'
            minutes += rollback_minutes
        results.append({'id': c['id'], 'outcome': outcome, 'stopped_at': stopped_at, 'minutes': minutes,
                        'version': version, 'notes': notes, 'escaped': bool(c.get('logic_bug')) and outcome == 'released'})
    return live, results


def summary(results):
    reached_prod = [r for r in results if r['outcome'] in ('released', 'rolled back')]
    released = [r for r in results if r['outcome'] == 'released']
    return {'changes': len(results), 'stopped before prod': len(results) - len(reached_prod),
            'prod deployments': len(reached_prod), 'rolled back': len(reached_prod) - len(released),
            'rollback rate': round((len(reached_prod) - len(released)) / len(reached_prod), 2),
            'defects that escaped': sum(r['escaped'] for r in results),
            'lead time of released changes (min)': [r['minutes'] for r in released]}


def caught_by(results):
    return {r['id']: r['stopped_at'] or '-' for r in results}


def reconcile(results, changes=CHANGES, tolerance=0.005):
    """Next-day source-to-target reconciliation in production: catches what the release gates let through."""
    by_id = {c['id']: c for c in changes}
    return [(r['id'], by_id[r['id']].get('prod_row_change', 0.0)) for r in results
            if r['outcome'] == 'released' and abs(by_id[r['id']].get('prod_row_change', 0.0)) > tolerance]


FIX = {'id': 'PR-307', 'title': 'fix: keep late tracking events', 'author': 'li', 'approver': 'lead-ravi', 'wait': 20}
