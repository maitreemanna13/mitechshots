"""A small interpreter for a subset of Amazon States Language (Step Functions), on a simulated clock.

moto stores state machine definitions but does not run them faithfully, so this lab models the semantics in
Python: Task with Retry (IntervalSeconds, BackoffRate, MaxAttempts) and Catch, Choice, Succeed and Fail.
Defaults follow the ASL specification: IntervalSeconds 1, BackoffRate 2.0, MaxAttempts 3.
"""

PIPELINE = {
    'Comment': 'Daily claims load',
    'StartAt': 'Ingest',
    'States': {
        'Ingest': {'Type': 'Task', 'Resource': 'ingest', 'Next': 'Quality',
                   'Retry': [{'ErrorEquals': ['Throttled'], 'IntervalSeconds': 10, 'BackoffRate': 2.0,
                              'MaxAttempts': 3}],
                   'Catch': [{'ErrorEquals': ['States.ALL'], 'Next': 'Notify'}]},
        'Quality': {'Type': 'Task', 'Resource': 'quality', 'Next': 'Gate'},
        'Gate': {'Type': 'Choice', 'Choices': [{'Variable': '$.bad_rows', 'NumericGreaterThan': 0,
                                                'Next': 'Notify'}], 'Default': 'Publish'},
        'Publish': {'Type': 'Task', 'Resource': 'publish', 'End': True},
        'Notify': {'Type': 'Task', 'Resource': 'notify', 'Next': 'Failed'},
        'Failed': {'Type': 'Fail', 'Error': 'PipelineFailed'},
    },
}

DURATION = {'ingest': 60, 'quality': 30, 'publish': 20, 'notify': 1}  # simulated seconds per call


class TaskError(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.name = name


def _matches(errors, name):
    return 'States.ALL' in errors or name in errors


def _choose(state, data):
    for rule in state['Choices']:
        value = data.get(rule['Variable'].removeprefix('$.'))
        if 'NumericGreaterThan' in rule and value is not None and value > rule['NumericGreaterThan']:
            return rule['Next']
        if 'StringEquals' in rule and value == rule['StringEquals']:
            return rule['Next']
    return state['Default']


def run(definition, tasks, data):
    """Returns (status, trace, clock). Each trace line is (time, state, event)."""
    clock, trace, name = 0, [], definition['StartAt']
    while True:
        state = definition['States'][name]
        kind = state['Type']
        if kind == 'Succeed':
            return 'SUCCEEDED', trace, clock
        if kind == 'Fail':
            trace.append((clock, name, state['Error']))
            return 'FAILED', trace, clock
        if kind == 'Choice':
            nxt = _choose(state, data)
            trace.append((clock, name, f'-> {nxt}'))
            name = nxt
            continue
        retries = {i: 0 for i in range(len(state.get('Retry', [])))}
        while True:
            clock += DURATION[state['Resource']]
            try:
                data = tasks[state['Resource']](data)
                trace.append((clock, name, 'ok'))
                break
            except TaskError as err:
                trace.append((clock, name, f'error {err.name}'))
                rule = next((i for i, r in enumerate(state.get('Retry', [])) if _matches(r['ErrorEquals'], err.name)),
                            None)
                if rule is not None:
                    r = state['Retry'][rule]
                    if retries[rule] < r.get('MaxAttempts', 3):
                        wait = r.get('IntervalSeconds', 1) * r.get('BackoffRate', 2.0) ** retries[rule]
                        retries[rule] += 1
                        clock += int(wait)
                        trace.append((clock, name, f'retry {retries[rule]} after {int(wait)} s'))
                        continue
                catch = next((c for c in state.get('Catch', []) if _matches(c['ErrorEquals'], err.name)), None)
                if catch is None:
                    trace.append((clock, name, 'unhandled'))
                    return 'FAILED', trace, clock
                data = dict(data, error=err.name)
                state = None
                name = catch['Next']
                break
        if state is None:
            continue
        if state.get('End'):
            return 'SUCCEEDED', trace, clock
        name = state['Next']


def make_tasks(throttles=0, bad_rows=0):
    """Tasks for the lab: ingest is throttled `throttles` times before it succeeds."""
    calls = {'ingest': 0}

    def ingest(d):
        calls['ingest'] += 1
        if calls['ingest'] <= throttles:
            raise TaskError('Throttled')
        return dict(d, rows=12000)

    return {'ingest': ingest, 'quality': lambda d: dict(d, bad_rows=bad_rows),
            'publish': lambda d: dict(d, published=True), 'notify': lambda d: dict(d, notified=True)}, calls
