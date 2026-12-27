"""Planning patterns for agents on one task: backfill six daily partitions of a fact table.

Patterns: a static plan, plan-and-execute with replanning, a ReAct loop, and ReAct plus a reflection (critic) pass.
The "model" is a seeded stand-in policy that picks the right step most of the time and slips with probability
`slip`. The numbers show the shape of each pattern, not the quality of any particular model.
"""
import random

DATES = [f'2026-11-{d:02d}' for d in range(1, 7)]


def jobs(seed=7, n=40):
    """Backfill jobs. Each date is ready, already loaded, schema-drifted, flaky (fails once) or missing."""
    rnd = random.Random(seed)
    out = []
    for j in range(n):
        st = {}
        for d in DATES:
            r = rnd.random()
            st[d] = ('ready' if r < .55 else 'loaded' if r < .75 else 'drift' if r < .85
                     else 'flaky' if r < .95 else 'missing')
        out.append({'id': f'job{j:02d}', 'dates': st})
    return out


class Warehouse:
    """The tools the agent can call. Loading is not idempotent: loading twice duplicates rows."""

    def __init__(self, dates):
        self.kind = dict(dates)
        self.loads = {d: int(s == 'loaded') for d, s in dates.items()}
        self.fixed = set()
        self.flaky_left = {d: 1 for d, s in dates.items() if s == 'flaky'}
        self.tool_calls = 0

    def inspect(self, d):
        self.tool_calls += 1
        if self.loads[d] > 1:
            return f'loaded x{self.loads[d]}'
        if self.loads[d] == 1:
            return 'loaded'
        if self.kind[d] == 'missing':
            return 'missing'
        if self.kind[d] == 'drift' and d not in self.fixed:
            return 'drift'
        return 'ready'

    def load(self, d):
        self.tool_calls += 1
        if self.kind[d] == 'missing':
            return 'error: source file not found'
        if self.kind[d] == 'drift' and d not in self.fixed:
            return 'error: cannot cast amount to DECIMAL(12,2)'
        if self.flaky_left.get(d):
            self.flaky_left[d] -= 1
            return 'error: connection reset'
        self.loads[d] += 1
        return 'ok'

    def fix_cast(self, d):
        self.tool_calls += 1
        if self.kind[d] == 'drift':
            self.fixed.add(d)
            return 'ok'
        return 'nothing to fix'

    def dedupe(self, d):
        self.tool_calls += 1
        if self.loads[d] > 1:
            self.loads[d] = 1
            return 'ok'
        return 'nothing to dedupe'


def score(job, wh, reported):
    """Goal: every available date loaded exactly once, and exactly the missing dates reported."""
    missing = {d for d, s in job['dates'].items() if s == 'missing'}
    dup = sum(max(0, n - 1) for n in wh.loads.values())
    unfinished = sum(1 for d in DATES if d not in missing and wh.loads[d] == 0)
    ok = dup == 0 and unfinished == 0 and set(reported) == missing
    return {'ok': ok, 'dup': dup, 'unfinished': unfinished}


def static_plan(job, rnd=None, slip=0.0):
    """One model call writes 'load every date'; code runs it; failures are just reported."""
    wh, reported = Warehouse(job['dates']), []
    for d in DATES:
        if wh.load(d) != 'ok':
            reported.append(d)
    return {'wh': wh, 'reported': reported, 'calls': 1, 'replans': 0}


def _steps_for(d, status):
    if status.startswith('loaded x'):
        return [('dedupe', d)]
    return {'loaded': [], 'ready': [('load', d)], 'drift': [('fix_cast', d), ('load', d)],
            'missing': [('report', d)]}[status]


def plan_execute(job, rnd, slip=0.1, max_replans=4, wh=None, dates=None, reported=None):
    """Call 1 plans 'inspect everything'; call 2 plans the actions; code executes; an error triggers a replan call."""
    wh = wh or Warehouse(job['dates'])
    reported = [] if reported is None else reported
    dates = list(dates or DATES)
    calls, replans = 2, 0
    status = {d: wh.inspect(d) for d in dates}
    plan = []
    for d in dates:
        s = status[d]
        if rnd.random() < slip:                      # the planner slips while writing this date's steps
            kind = rnd.choice(['omit', 'nofix', 'reload'])
            if kind == 'omit':
                continue
            if kind == 'nofix' and s == 'drift':
                plan.append(('load', d))
                continue
            if kind == 'reload' and s == 'loaded':
                plan.append(('load', d))
                continue
        plan += _steps_for(d, s)
    queue = list(plan)
    while queue:
        action, d = queue.pop(0)
        if action == 'report':
            if d not in reported:
                reported.append(d)
            continue
        obs = getattr(wh, action)(d)
        if obs.startswith('error'):
            if replans >= max_replans:
                break
            replans += 1
            calls += 1                               # the replanner sees the error and rewrites the rest
            if 'cannot cast' in obs:
                queue[:0] = [('fix_cast', d), ('load', d)]
            elif 'connection reset' in obs:
                queue[:0] = [('load', d)]
            else:
                queue[:0] = [('report', d)]
    return {'wh': wh, 'reported': reported, 'calls': calls, 'replans': replans}


def react(job, rnd, slip=0.1, max_steps=24, wh=None, dates=None, reported=None, trace=None):
    """Thought, action, observation: one model call chooses each next action from what it has seen so far."""
    wh = wh or Warehouse(job['dates'])
    reported = [] if reported is None else reported
    dates = list(dates or DATES)
    seen, calls, i = {}, 0, 0
    while i < len(dates) and calls < max_steps:
        d = dates[i]
        obs = seen.get(d)
        if obs in ('loaded', 'ok'):
            i += 1
            continue
        if obs in ('missing', 'error: source file not found'):
            if d not in reported:
                reported.append(d)
            i += 1
            continue
        calls += 1
        mistake = rnd.choice(['move_on', 'blind_load']) if rnd.random() < slip else None
        if mistake == 'move_on' and obs is not None:
            thought, action = 'looks handled, moving on', None
        elif obs is None and mistake != 'blind_load':
            thought, action = 'check the partition first', 'inspect'
        elif obs is None or obs in ('ready', 'fixed'):
            thought, action = 'load it', 'load'
        elif 'connection reset' in obs:
            thought, action = 'transient error, retry the load', 'load'
        elif obs == 'drift' or 'cannot cast' in obs:
            thought, action = 'cast the drifted column, then load', 'fix_cast'
        elif obs.startswith('loaded x'):
            thought, action = 'duplicate rows, dedupe', 'dedupe'
        else:
            thought, action = 'nothing to do', None
        if action is None:
            if trace is not None:
                trace.append(f'{d}  thought: {thought}')
            i += 1
            continue
        out = getattr(wh, action)(d)
        seen[d] = 'fixed' if action == 'fix_cast' and out == 'ok' else ('loaded' if action == 'dedupe' else out)
        if trace is not None:
            trace.append(f'{d}  thought: {thought:<36} action: {action:<9} observation: {out}')
    calls += 1                                       # final answer
    return {'wh': wh, 'reported': reported, 'calls': calls, 'replans': 0}


def critic_todo(wh, reported):
    """The critic compares the warehouse with the goal and lists the dates that still need work."""
    status = {d: wh.inspect(d) for d in DATES}
    return [d for d in DATES if status[d] not in ('loaded', 'missing') or
            (status[d] == 'missing' and d not in reported)]


def reflect(job, rnd, slip=0.1, max_steps=24, rounds=1, base='react'):
    """Run a pattern, then a critic call checks the outcome against the goal and a repair pass fixes what it found."""
    run = react if base == 'react' else plan_execute
    kw = {'max_steps': max_steps} if base == 'react' else {}
    r = run(job, rnd, slip, **kw)
    wh, reported, calls = r['wh'], r['reported'], r['calls']
    for _ in range(rounds):
        calls += 1                                   # critic call
        todo = critic_todo(wh, reported)
        if not todo:
            break
        rep = run(job, rnd, slip, wh=wh, dates=todo, reported=reported, **kw)
        calls += rep['calls']
    return {'wh': wh, 'reported': reported, 'calls': calls, 'replans': r['replans']}


def evaluate(pattern, js, seed=11, **kw):
    rnd = random.Random(seed)
    rows = []
    for j in js:
        r = pattern(j, rnd, **kw)
        s = score(j, r['wh'], r['reported'])
        rows.append({**s, 'calls': r['calls'], 'tools': r['wh'].tool_calls})
    n = len(rows)
    return {'success': sum(r['ok'] for r in rows) / n, 'dup': sum(r['dup'] for r in rows),
            'unfinished': sum(r['unfinished'] for r in rows), 'calls': sum(r['calls'] for r in rows) / n,
            'tools': sum(r['tools'] for r in rows) / n}
