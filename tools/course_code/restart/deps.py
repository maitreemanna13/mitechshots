"""Step dependencies from metadata: order them, find cycles, and run with checkpoints so a restart
repeats only what failed and what depends on it. Calder Mutual is fictional."""

STEPS = {  # step -> steps it depends on
    'extract_policies': [], 'extract_claims': [], 'extract_payments': [],
    'stage_policies': ['extract_policies'],
    'stage_claims': ['extract_claims', 'stage_policies'],
    'payments_fact': ['extract_payments', 'stage_policies'],
    'claims_fact': ['stage_claims'],
    'report': ['claims_fact', 'payments_fact'],
}


def levels(steps):
    """Kahn's algorithm by levels: steps in one level can run in parallel."""
    waiting = {s: set(d) for s, d in steps.items()}
    for s, d in steps.items():
        unknown = set(d) - set(steps)
        if unknown:
            raise ValueError(f'{s} depends on unknown {sorted(unknown)}')
    out, done = [], set()
    while waiting:
        ready = sorted(s for s, d in waiting.items() if d <= done)
        if not ready:
            raise ValueError(f'cycle among {sorted(waiting)}')
        out.append(ready)
        done.update(ready)
        for s in ready:
            del waiting[s]
    return out


def run(steps, checkpoint, action, run_key):
    """checkpoint: dict (run_key, step) -> 'done' | 'failed'. action(step) raises on failure.
    Returns the steps executed in this call."""
    executed = []
    for level in levels(steps):
        for s in level:
            if checkpoint.get((run_key, s)) == 'done':
                continue                                  # finished in an earlier attempt
            if any(checkpoint.get((run_key, d)) != 'done' for d in steps[s]):
                checkpoint[(run_key, s)] = 'blocked'
                continue
            executed.append(s)
            try:
                action(s)
                checkpoint[(run_key, s)] = 'done'
            except RuntimeError:
                checkpoint[(run_key, s)] = 'failed'
    return executed
