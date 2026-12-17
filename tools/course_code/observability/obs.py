"""Metrics, structured logs and trace spans for a batch pipeline, and how to read them together.

Larkspur Bank's daily report pipeline is a small DAG. Every task opens a span (trace id, span id, parent),
writes JSON log lines carrying the same ids, and emits metrics (duration, rows in, rows out). The clock is
simulated so the output is repeatable. Fourteen normal days build a history; on day 15 the run succeeds but
'validate' quietly rejects far more rows than usual and 'transform' runs three times longer because one
merchant's data is skewed. Robust anomaly scores on the metrics find both; the trace gives the critical path;
the logs, filtered by span id, explain why. All data is generated.
"""
import json
import random
import statistics
from collections import defaultdict

DAG = {                                   # task -> upstream tasks
    'extract_cards': [], 'extract_payments': [],
    'land': ['extract_cards', 'extract_payments'],
    'validate': ['land'], 'transform': ['validate'],
    'fx_rates': [], 'aggregate': ['transform', 'fx_rates'], 'publish': ['aggregate'],
}
ORDER = ['extract_cards', 'extract_payments', 'fx_rates', 'land', 'validate', 'transform', 'aggregate', 'publish']


class Telemetry:
    def __init__(self):
        self.spans, self.logs, self.metrics = [], [], []

    def span(self, trace_id, span_id, name, parent, start, end, status='OK'):
        self.spans.append({'trace_id': trace_id, 'span_id': span_id, 'name': name, 'parent': parent,
                           'start': start, 'end': end, 'status': status})

    def log(self, t, level, trace_id, span_id, event, **fields):
        self.logs.append(json.dumps({'t': t, 'level': level, 'trace_id': trace_id, 'span_id': span_id,
                                     'event': event, **fields}, sort_keys=True))

    def metric(self, day, name, task, value):
        self.metrics.append({'day': day, 'name': name, 'task': task, 'value': value})


def run(tel, day, rng, incident=False):
    """Simulate one run. Tasks start when all upstream tasks have finished (minutes after 01:00)."""
    trace = f'run-{day:02d}'
    root = f'{trace}/root'
    end_at, rows = {}, {}
    base_dur = {'extract_cards': 18, 'extract_payments': 11, 'fx_rates': 2, 'land': 6, 'validate': 9,
                'transform': 22, 'aggregate': 7, 'publish': 3}
    for task in ORDER:
        sid = f'{trace}/{task}'
        start = max((end_at[u] for u in DAG[task]), default=0)
        dur = base_dur[task] * rng.uniform(0.9, 1.1)
        if task == 'extract_cards':
            rin = rout = int(rng.gauss(120_000, 2_500))
        elif task == 'extract_payments':
            rin = rout = int(rng.gauss(45_000, 1_200))
        elif task == 'fx_rates':
            rin = rout = 3
        elif task == 'land':
            rin = rout = rows['extract_cards'] + rows['extract_payments']
        elif task == 'validate':
            rin = rows['land']
            reject = rng.uniform(0.001, 0.003) if not incident else 0.021
            rout = round(rin * (1 - reject))
            if rin - rout > 0:
                tel.log(start + dur - 0.5, 'WARN' if incident else 'INFO', trace, sid, 'rows_rejected',
                        count=rin - rout, reason='amount is null' if incident else 'invalid currency')
        elif task == 'transform':
            rin = rout = rows['validate']
            if incident:
                dur *= 3
                tel.log(start + 1, 'WARN', trace, sid, 'skewed_partition', key='merchant_id=M0042', share=0.38)
        elif task == 'aggregate':
            rin, rout = rows['transform'], 1_840
        else:
            rin = rout = 1_840
        rows[task] = rout
        end_at[task] = start + dur
        tel.span(trace, sid, task, root, round(start, 1), round(start + dur, 1))
        tel.log(start, 'INFO', trace, sid, 'task_start')
        tel.log(start + dur, 'INFO', trace, sid, 'task_end', rows_in=rin, rows_out=rout)
        tel.metric(day, 'duration_min', task, round(dur, 1))
        tel.metric(day, 'rows_out', task, rout)
        tel.metric(day, 'rows_in', task, rin)
    tel.span(trace, root, 'daily_report', None, 0, round(max(end_at.values()), 1))
    return trace


def critical_path(spans):
    """Walk back from the last task to finish, always through the upstream task that finished last."""
    by = {s['name']: s for s in spans if s['parent']}
    task = max(by, key=lambda n: by[n]['end'])
    path = [task]
    while DAG[task]:
        task = max(DAG[task], key=lambda u: by[u]['end'])
        path.append(task)
    return list(reversed(path))


def robust_z(history, value):
    """Distance from the median in units of median absolute deviation (scaled to match a standard deviation)."""
    med = statistics.median(history)
    mad = statistics.median(abs(x - med) for x in history) * 1.4826 or 1e-9
    return (value - med) / mad


def anomalies(metrics, today, threshold=4.0):
    hist = defaultdict(list)
    now = {}
    for m in metrics:
        key = (m['task'], m['name'])
        if m['name'] == 'rows_in':
            continue
        (now.__setitem__(key, m['value']) if m['day'] == today else hist[key].append(m['value']))
    ratio_hist, ratio_now = defaultdict(list), {}
    ins = {(m['day'], m['task']): m['value'] for m in metrics if m['name'] == 'rows_in'}
    for m in metrics:
        if m['name'] == 'rows_out' and ins.get((m['day'], m['task'])):
            r = m['value'] / ins[(m['day'], m['task'])]
            (ratio_now.__setitem__((m['task'], 'pass_ratio'), r) if m['day'] == today
             else ratio_hist[(m['task'], 'pass_ratio')].append(r))
    hist.update(ratio_hist)
    now.update(ratio_now)
    out = []
    for key, v in now.items():
        z = robust_z(hist[key], v)
        if abs(z) >= threshold:
            out.append((key[0], key[1], v, statistics.median(hist[key]), z))
    return sorted(out, key=lambda a: -abs(a[4]))


def logs_for(tel, span_id, min_level='INFO'):
    rank = {'DEBUG': 0, 'INFO': 1, 'WARN': 2, 'ERROR': 3}
    return [json.loads(l) for l in tel.logs
            if json.loads(l)['span_id'] == span_id and rank[json.loads(l)['level']] >= rank[min_level]]


def simulate(days=15, seed=5):
    rng = random.Random(seed)
    tel = Telemetry()
    for d in range(1, days + 1):
        run(tel, d, rng, incident=(d == days))
    return tel
