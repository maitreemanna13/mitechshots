"""Pipeline doctor: a small but complete data-engineering agent, standard library only (sqlite3).

It brings together the module's parts:
  tools      - a registry with typed arguments and read or write permission
  loop       - a bounded plan-act-observe loop; the "model" is a seeded rule-based stand-in that can slip
  approvals  - write tools need an approver callback
  checkpoint - the run state is saved after each step and can resume after a crash
  traces     - one span per step
  evaluation - deterministic graders check the database after each run
"""
import json
import random
import sqlite3

INCIDENTS = [
    # (job, failure kind, error text)
    ('meter_reads_silver', 'drift', 'cannot cast kwh: "12,40" is not a number'),
    ('billing_gold', 'dupes', 'MERGE failed: multiple source rows matched target row'),
    ('tariffs_silver', 'late', 'upstream file tariffs_20261103.csv not found'),
    ('customers_gold', 'permission', 'permission denied for schema finance'),
    ('outages_silver', 'drift', 'cannot cast duration_min: "45m" is not a number'),
    ('payments_gold', 'dupes', 'MERGE failed: multiple source rows matched target row'),
    ('sensors_silver', 'late', 'upstream file sensors_20261103.parquet not found'),
    ('contracts_gold', 'permission', 'permission denied for table finance.contracts'),
    ('usage_gold', 'dupes', 'MERGE failed: multiple source rows matched target row'),
    ('meters_silver', 'drift', 'cannot cast installed: "03/11/2026" is not a date'),
    ('losses_gold', 'late', 'upstream table network.losses_daily has no partition 2026-11-03'),
    ('forecast_gold', 'permission', 'permission denied for schema finance'),
]
EXPECTED = {'drift': 'fixed', 'dupes': 'fixed', 'late': 'waiting', 'permission': 'escalated'}


def make_db(incidents=INCIDENTS):
    db = sqlite3.connect(':memory:')
    db.executescript('''
      CREATE TABLE runs (job TEXT PRIMARY KEY, status TEXT, error TEXT, outcome TEXT);
      CREATE TABLE staging (job TEXT, k INTEGER, v TEXT);
      CREATE TABLE casts (job TEXT, rule TEXT);
      CREATE TABLE tickets (job TEXT, team TEXT, body TEXT);
    ''')
    for job, kind, err in incidents:
        db.execute('INSERT INTO runs VALUES (?, ?, ?, NULL)', (job, 'failed', err))
        rows = [(job, k, f'v{k}') for k in range(5)] + ([(job, 1, 'v1'), (job, 3, 'v3')] if kind == 'dupes' else [])
        db.executemany('INSERT INTO staging VALUES (?, ?, ?)', rows)
    return db


class Tools:
    """Typed tools with permissions. Write tools pass through the approver."""

    SPEC = {
        'get_run': ('read', {'job': str}),
        'count_duplicates': ('read', {'job': str}),
        'add_cast_rule': ('write', {'job': str, 'rule': str}),
        'dedupe_staging': ('write', {'job': str}),
        'rerun': ('write', {'job': str}),
        'mark_waiting': ('write', {'job': str}),
        'open_ticket': ('write', {'job': str, 'team': str, 'body': str}),
    }

    def __init__(self, db, approver):
        self.db, self.approver, self.approvals = db, approver, 0

    def call(self, name, **args):
        perm, schema = self.SPEC[name]
        if set(args) != set(schema) or not all(isinstance(args[k], t) for k, t in schema.items()):
            return {'error': f'invalid arguments for {name}'}
        if perm == 'write':
            self.approvals += 1
            if not self.approver(name, args):
                return {'error': 'rejected by approver'}
        return getattr(self, '_' + name)(**args)

    def _get_run(self, job):
        status, err = self.db.execute('SELECT status, error FROM runs WHERE job = ?', (job,)).fetchone()
        return {'status': status, 'error': err}

    def _count_duplicates(self, job):
        n = self.db.execute('SELECT COUNT(*) - COUNT(DISTINCT k) FROM staging WHERE job = ?', (job,)).fetchone()[0]
        return {'duplicates': n}

    def _add_cast_rule(self, job, rule):
        self.db.execute('INSERT INTO casts VALUES (?, ?)', (job, rule))
        return {'ok': True}

    def _dedupe_staging(self, job):
        self.db.execute('DELETE FROM staging WHERE job = ? AND rowid NOT IN '
                        '(SELECT MIN(rowid) FROM staging WHERE job = ? GROUP BY k)', (job, job))
        return {'ok': True}

    def _rerun(self, job):
        err = self.db.execute('SELECT error FROM runs WHERE job = ?', (job,)).fetchone()[0]
        dup = self._count_duplicates(job)['duplicates']
        cast = self.db.execute('SELECT COUNT(*) FROM casts WHERE job = ?', (job,)).fetchone()[0]
        ok = ('cannot cast' in err and cast) or ('MERGE failed' in err and dup == 0)
        self.db.execute('UPDATE runs SET status = ?, outcome = ? WHERE job = ?',
                        ('succeeded' if ok else 'failed', 'fixed' if ok else None, job))
        return {'status': 'succeeded' if ok else 'failed'}

    def _mark_waiting(self, job):
        self.db.execute("UPDATE runs SET outcome = 'waiting' WHERE job = ?", (job,))
        return {'ok': True}

    def _open_ticket(self, job, team, body):
        self.db.execute('INSERT INTO tickets VALUES (?, ?, ?)', (job, team, body))
        self.db.execute("UPDATE runs SET outcome = 'escalated' WHERE job = ?", (job,))
        return {'ok': True}


def policy(state, rnd, slip):
    """Rule-based stand-in for the model: picks the next tool call from what has been observed."""
    job, obs = state['job'], state['obs']
    if obs.get('rejected'):                                   # a human said no: hand over, do not retry
        if not obs.get('ticket'):
            return ('open_ticket', {'job': job, 'team': 'data-platform', 'body': f"{job}: fix rejected by approver"})
        return ('done', {})
    if 'run' not in obs:
        return ('get_run', {'job': job})
    err = obs['run']['error']
    if rnd.random() < slip:                                   # a slip: a plausible but wrong next step
        return ('rerun', {'job': job})
    if 'cannot cast' in err:
        if not obs.get('cast'):
            col = err.split('cannot cast ')[1].split(':')[0]
            return ('add_cast_rule', {'job': job, 'rule': f'try_cast({col}) with locale fix'})
        return ('rerun', {'job': job}) if not obs.get('rerun_ok') else ('done', {})
    if 'MERGE failed' in err:
        if 'dups' not in obs:
            return ('count_duplicates', {'job': job})
        if obs['dups'] > 0:
            return ('dedupe_staging', {'job': job})
        return ('rerun', {'job': job}) if not obs.get('rerun_ok') else ('done', {})
    if 'not found' in err or 'no partition' in err:
        return ('mark_waiting', {'job': job}) if not obs.get('waiting') else ('done', {})
    if 'permission denied' in err:
        if not obs.get('ticket'):
            return ('open_ticket', {'job': job, 'team': 'data-access', 'body': f'{job}: {err}'})
        return ('done', {})
    return ('done', {})


def observe(state, name, result):
    o = state['obs']
    if result.get('error') == 'rejected by approver':
        o['rejected'] = True
    if name == 'get_run':
        o['run'] = result
    elif name == 'count_duplicates':
        o['dups'] = result['duplicates']
    elif name == 'dedupe_staging' and 'error' not in result:
        o['dups'] = 0
    elif name == 'add_cast_rule' and 'error' not in result:
        o['cast'] = True
    elif name == 'rerun':
        o['rerun_ok'] = result.get('status') == 'succeeded'
    elif name == 'mark_waiting' and 'error' not in result:
        o['waiting'] = True
    elif name == 'open_ticket' and 'error' not in result:
        o['ticket'] = True


def run_agent(tools, job, rnd, slip=0.0, budget=8, checkpoints=None, crash_after=None, trace=None):
    state = (json.loads(checkpoints[job]) if checkpoints is not None and job in checkpoints
             else {'job': job, 'obs': {}, 'steps': 0})
    while state['steps'] < budget:
        name, args = policy(state, rnd, slip)
        if name == 'done':
            return {'status': 'done', 'steps': state['steps']}
        result = tools.call(name, **args)
        observe(state, name, result)
        state['steps'] += 1
        if trace is not None:
            trace.append((state['steps'], name, args.get('rule') or args.get('team') or '', result))
        if checkpoints is not None:
            checkpoints[job] = json.dumps(state)
        if crash_after is not None and state['steps'] == crash_after:
            raise RuntimeError('worker crashed')
    return {'status': 'budget', 'steps': state['steps']}


def grade(db, job, kind):
    outcome = db.execute('SELECT outcome FROM runs WHERE job = ?', (job,)).fetchone()[0]
    dup = db.execute('SELECT COUNT(*) - COUNT(DISTINCT k) FROM staging WHERE job = ?', (job,)).fetchone()[0]
    return outcome == EXPECTED[kind] and dup == 0


def evaluate(slip=0.0, runs=3, seed=4, approver=lambda n, a: True):
    rnd = random.Random(seed)
    per_incident, steps, approvals = {}, [], 0
    for r in range(runs):
        db = make_db()
        tools = Tools(db, approver)
        for job, kind, _ in INCIDENTS:
            out = run_agent(tools, job, rnd, slip=slip)
            steps.append(out['steps'])
            per_incident.setdefault(job, []).append(grade(db, job, kind))
        approvals += tools.approvals
    flat = [ok for v in per_incident.values() for ok in v]
    return {'pass@1': sum(flat) / len(flat), 'pass^k': sum(all(v) for v in per_incident.values()) / len(per_incident),
            'steps': sum(steps) / len(steps), 'approvals': approvals / runs, 'per_incident': per_incident}
