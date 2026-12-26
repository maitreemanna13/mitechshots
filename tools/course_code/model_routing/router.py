"""Model selection and routing, measured on an evaluation set (standard library only).

Model profiles are ILLUSTRATIVE (made-up capability, price units and latency), not any vendor's models. Whether a
model answers a task correctly is simulated from its capability and the task's difficulty with a fixed seed. The
method is what matters: measure every option on your own tasks, compare cost per correct answer and latency, then
route. Fenwick Advisory (fictional) runs four kinds of task.
"""
import random
from statistics import quantiles

MODELS = {   # capability 1-5, price units per 1M input / output tokens, latency seconds = base + per 1k output tokens
    'small-open':  {'capability': 2.6, 'price_in': 0.1, 'price_out': 0.4, 'base_s': 0.3, 'per_1k_s': 2.0,
                    'hosting': 'self-hosted'},
    'medium':      {'capability': 3.6, 'price_in': 1.0, 'price_out': 5.0, 'base_s': 0.6, 'per_1k_s': 4.0,
                    'hosting': 'API'},
    'large':       {'capability': 4.6, 'price_in': 4.0, 'price_out': 20.0, 'base_s': 1.2, 'per_1k_s': 7.0,
                    'hosting': 'API'},
}
TASK_TYPES = {   # difficulty range, tokens in/out, and whether a wrong answer can be detected automatically
    'classify':  {'difficulty': (1, 2.5), 'tok_in': 400, 'tok_out': 20, 'checkable': 0.5},
    'extract':   {'difficulty': (1.5, 3.5), 'tok_in': 1500, 'tok_out': 300, 'checkable': 0.85},
    'sql':       {'difficulty': (2, 4.5), 'tok_in': 2500, 'tok_out': 250, 'checkable': 0.8},
    'design':    {'difficulty': (3, 5), 'tok_in': 4000, 'tok_out': 1500, 'checkable': 0.2},
}


def eval_set(n_per_type=40, seed=21):
    rng = random.Random(seed)
    tasks = []
    for t, spec in TASK_TYPES.items():
        for i in range(n_per_type):
            tasks.append({'id': '%s-%02d' % (t, i), 'type': t, 'difficulty': round(rng.uniform(*spec['difficulty']), 2),
                          'noise': rng.gauss(0, 0.5), 'detect': rng.random()})
    return tasks


def attempt(model, task):
    """Simulated outcome: correct when capability beats difficulty (with per-task noise)."""
    m, spec = MODELS[model], TASK_TYPES[task['type']]
    capability = m['capability'] + m.get('type_bonus', {}).get(task['type'], 0)
    correct = capability + task['noise'] >= task['difficulty']
    cost = (spec['tok_in'] * m['price_in'] + spec['tok_out'] * m['price_out']) / 1e6
    latency = m['base_s'] + spec['tok_out'] / 1000 * m['per_1k_s']
    detected_wrong = (not correct) and task['detect'] < spec['checkable']        # validator catches it
    return {'correct': correct, 'cost': cost, 'latency': latency, 'flagged': detected_wrong}


def policy_always(model):
    return lambda task: [model]


def policy_rules(task):
    return [{'classify': 'small-open', 'extract': 'medium', 'sql': 'medium', 'design': 'large'}[task['type']]]


def policy_cascade(task, ladder=('small-open', 'medium', 'large')):
    return list(ladder) if task['type'] != 'design' else ['large']


def run(policy, tasks, cascade=False):
    results = []
    for task in tasks:
        cost = latency = 0.0
        for model in policy(task):
            r = attempt(model, task)
            cost += r['cost']
            latency += r['latency']
            if not (cascade and r['flagged']):                           # escalate only when validation fails
                break
        results.append({'task': task, 'model': model, 'correct': r['correct'], 'cost': cost, 'latency': latency})
    return results


def summarise(results):
    n = len(results)
    correct = sum(r['correct'] for r in results)
    cost = sum(r['cost'] for r in results)
    lat = sorted(r['latency'] for r in results)
    return {'accuracy': round(correct / n, 3), 'cost per 1k tasks': round(cost / n * 1000, 2),
            'cost per 1k correct': round(cost / max(correct, 1) * 1000, 3), 'p95 latency s': round(quantiles(lat, n=20)[18], 2)}


def by_type(results):
    out = {}
    for t in TASK_TYPES:
        rs = [r for r in results if r['task']['type'] == t]
        out[t] = round(sum(r['correct'] for r in rs) / len(rs), 2)
    return out


def with_failover(tasks, primary='large', fallback='medium', outage=(60, 90)):
    """The primary API is down for requests outage[0]..outage[1]-1. Compare failing those with failing over."""
    no_failover = failover = 0
    for i, task in enumerate(tasks):
        down = outage[0] <= i < outage[1]
        no_failover += (not down) and attempt(primary, task)['correct']
        failover += attempt(fallback if down else primary, task)['correct']
    return {'requests': len(tasks), 'outage requests': outage[1] - outage[0],
            'correct without failover': no_failover, 'correct with failover': failover}


def regression(tasks, model, type_shift, name='candidate'):
    """A new version of a model is better at some task types and worse at others: compare before switching."""
    MODELS[name] = dict(MODELS[model], type_bonus=type_shift)
    try:
        return by_type(run(policy_always(model), tasks)), by_type(run(policy_always(name), tasks))
    finally:
        del MODELS[name]
