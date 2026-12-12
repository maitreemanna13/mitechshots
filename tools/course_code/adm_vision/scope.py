"""Phase A with evidence: what must be in scope for one outcome, where the time goes, and whether the target is possible.
Northmoor Bank is fictional; durations are minutes from its invented run log."""

JOBS = {  # job -> (minutes, jobs it waits for)
    'extract_uk': (40, []), 'extract_pl': (95, []), 'extract_treasury': (15, []), 'extract_crm': (30, []),
    'load_accounts': (35, ['extract_uk', 'extract_pl']), 'load_positions': (20, ['extract_treasury']),
    'fx_rates': (5, []), 'manual_fix': (70, ['load_accounts']), 'liquidity_calc': (45, ['manual_fix', 'load_positions', 'fx_rates']),
    'liquidity_report': (15, ['liquidity_calc']),
    'load_customers': (50, ['extract_uk', 'extract_pl', 'extract_crm']), 'marketing_segments': (60, ['load_customers']),
    'campaign_report': (10, ['marketing_segments']), 'branch_dashboard': (25, ['load_accounts']),
}
START = 4 * 60                                   # the batch starts at 04:00


def clock(minutes):
    return f'{(START + minutes) // 60:02d}:{(START + minutes) % 60:02d}'


def needed_for(target, jobs=JOBS):
    """The scope: the target and everything it waits for, directly or not."""
    seen, stack = set(), [target]
    while stack:
        j = stack.pop()
        if j not in seen:
            seen.add(j)
            stack += jobs[j][1]
    return seen


def finish_times(jobs=JOBS):
    """Earliest finish of each job when everything that can run in parallel does."""
    done = {}

    def finish(j):
        if j not in done:
            minutes, after = jobs[j]
            done[j] = minutes + max([finish(a) for a in after], default=0)
        return done[j]
    for j in jobs:
        finish(j)
    return done


def critical_path(target, jobs=JOBS):
    """The chain of jobs that decides when the target is ready."""
    done, path = finish_times(jobs), [target]
    while jobs[path[-1]][1]:
        path.append(max(jobs[path[-1]][1], key=lambda a: done[a]))
    return path[::-1]


def with_change(jobs=JOBS, **minutes):
    """The same batch with some durations changed."""
    return {j: (minutes.get(j, m), after) for j, (m, after) in jobs.items()}


REQUIRED = ['sponsor', 'problem', 'in scope', 'out of scope', 'measure', 'baseline', 'target', 'decision date']


def work_statement_gaps(statement):
    """What is missing from a Statement of Architecture Work, by Northmoor's own one-page template."""
    gaps = [f for f in REQUIRED if statement.get(f) in (None, '', [])]
    overlap = set(statement.get('in scope') or []) & set(statement.get('out of scope') or [])
    return gaps + [f'both in and out of scope: {o}' for o in sorted(overlap)]
