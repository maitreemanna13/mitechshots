"""Models of two Databricks operations features, for learning without a workspace.

Job task dependencies (Databricks documentation, "Configure task dependencies" and "Repair job failures"):
- each task has a "Run if" condition over its dependencies; the default is All succeeded;
- when the condition is not met, All succeeded, At least one succeeded and None failed mark the task Upstream failed,
  while At least one failed and All failed mark it Excluded;
- a repair run re-runs only unsuccessful tasks and the tasks that depend on them, each from the beginning.

Pipeline expectations (Lakeflow pipelines, "Manage data quality with pipeline expectations"):
- warn (the default) keeps invalid records and counts them; drop removes them; fail stops the update.
"""

CONDITIONS = {
    'All succeeded': lambda s: all(x == 'Succeeded' for x in s),
    'At least one succeeded': lambda s: any(x == 'Succeeded' for x in s),
    'None failed': lambda s: not any(x in ('Failed', 'Upstream failed') for x in s),
    'All done': lambda s: True,
    'At least one failed': lambda s: any(x in ('Failed', 'Upstream failed') for x in s),
    'All failed': lambda s: all(x in ('Failed', 'Upstream failed') for x in s),
}
EXCLUDED_WHEN_UNMET = {'At least one failed', 'All failed'}


def run_job(tasks, attempt_ok, previous=None):
    """tasks: list of (name, [dependencies], run_if, max_retries) in dependency order.
    attempt_ok(name, attempt) -> bool decides each attempt's outcome (attempts numbered from 1 within this run).
    previous: statuses from an earlier run; if given, this is a repair run and only unsuccessful tasks and their
    dependants run again. Returns (statuses, attempts per task run in this run)."""
    status, attempts = {}, {}
    rerun = set()
    if previous:
        for name, deps, _, _ in tasks:
            if previous[name] != 'Succeeded' or any(d in rerun for d in deps):
                rerun.add(name)
    for name, deps, run_if, retries in tasks:
        if previous and name not in rerun:
            status[name] = previous[name]
            continue
        upstream = [status[d] for d in deps]
        if deps and not CONDITIONS[run_if](upstream):
            status[name] = 'Excluded' if run_if in EXCLUDED_WHEN_UNMET else 'Upstream failed'
            attempts[name] = 0                     # evaluated in this run, but not started
            continue
        n = 0
        while True:
            n += 1
            if attempt_ok(name, n):
                status[name] = 'Succeeded'
                break
            if n > retries:
                status[name] = 'Failed'
                break
        attempts[name] = n
    return status, attempts


class ExpectationFailed(Exception):
    pass


def apply_expectations(rows, expectations):
    """expectations: list of (name, predicate, action) with action 'warn', 'drop' or 'fail'.
    Returns (rows written, {name: failing record count})."""
    metrics = {name: 0 for name, _, _ in expectations}
    out = []
    for r in rows:
        keep = True
        for name, pred, action in expectations:
            if not pred(r):
                metrics[name] += 1
                if action == 'fail':
                    raise ExpectationFailed(f'{name} failed on {r}')
                if action == 'drop':
                    keep = False
        if keep:
            out.append(r)
    return out, metrics
