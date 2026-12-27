"""Evaluating and observing agents, standard library only.

A suite of data-platform tasks is run several times per agent version (agents are not deterministic). Metrics:
pass@1, pass@k (any of k runs succeeds), pass^k (all k succeed: consistency), steps, tool precision and cost.
Versions are compared with a bootstrap interval over tasks and per category. An LLM judge stand-in is checked
against human labels. Runs emit trace spans with OpenTelemetry-style GenAI attributes.
Agent and judge behaviour are seeded stand-ins.
"""
import random

CATEGORIES = ['lineage', 'quality', 'permissions', 'cost', 'incident']


def suite(seed=51, n=40):
    rnd = random.Random(seed)
    return [{'id': f't{i:02d}', 'category': CATEGORIES[i % 5], 'difficulty': rnd.choice([1, 1, 2, 2, 3])}
            for i in range(n)]


VERSIONS = {
    'v1': {'base': {1: 0.92, 2: 0.75, 3: 0.45}, 'tweak': {}, 'steps': 5.0, 'waste': 0.20},
    'v2': {'base': {1: 0.93, 2: 0.84, 3: 0.62}, 'tweak': {'permissions': -0.30}, 'steps': 4.2, 'waste': 0.10},
}


def run_task(task, version, rnd):
    v = VERSIONS[version]
    p = v['base'][task['difficulty']] + v['tweak'].get(task['category'], 0)
    ok = rnd.random() < max(0.0, min(1.0, p))
    steps = max(2, round(rnd.gauss(v['steps'] + task['difficulty'], 1.0)))
    wasted = sum(rnd.random() < v['waste'] for _ in range(steps))
    tokens = steps * 1800 + rnd.randint(0, 900)
    return {'ok': ok, 'steps': steps, 'tool_calls': steps, 'useful_calls': steps - wasted, 'tokens': tokens}


def run_suite(tasks, version, k=5, seed=7):
    rnd = random.Random(f'{version}-{seed}')
    return {t['id']: [run_task(t, version, rnd) for _ in range(k)] for t in tasks}


def metrics(tasks, results):
    n = len(tasks)
    runs = [r for t in tasks for r in results[t['id']]]
    return {'pass@1': sum(r['ok'] for r in runs) / len(runs),
            'pass@k': sum(any(r['ok'] for r in results[t['id']]) for t in tasks) / n,
            'pass^k': sum(all(r['ok'] for r in results[t['id']]) for t in tasks) / n,
            'steps': sum(r['steps'] for r in runs) / len(runs),
            'tool_precision': sum(r['useful_calls'] for r in runs) / sum(r['tool_calls'] for r in runs),
            'tokens': sum(r['tokens'] for r in runs) / len(runs)}


def task_rates(tasks, results):
    return [sum(r['ok'] for r in results[t['id']]) / len(results[t['id']]) for t in tasks]


def bootstrap_delta(a, b, iters=2000, seed=3):
    """95% interval for mean(b) - mean(a), resampling tasks."""
    rnd = random.Random(seed)
    n, deltas = len(a), []
    for _ in range(iters):
        idx = [rnd.randrange(n) for _ in range(n)]
        deltas.append(sum(b[i] - a[i] for i in idx) / n)
    deltas.sort()
    return deltas[int(0.025 * iters)], deltas[int(0.975 * iters)]


def by_category(tasks, results):
    out = {}
    for c in CATEGORIES:
        sub = [t for t in tasks if t['category'] == c]
        out[c] = sum(task_rates(sub, results)) / len(sub)
    return out


# LLM-as-judge versus human labels

def judged_answers(seed=61, n=120):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        correct = rnd.random() < 0.6
        long = rnd.random() < 0.5
        # judge stand-in: mostly agrees, but long confident answers sway it (verbosity bias)
        if correct:
            judge = rnd.random() < 0.93
        else:
            judge = rnd.random() < (0.35 if long else 0.08)
        out.append({'human': correct, 'judge': judge, 'long': long})
    return out


def judge_report(rows):
    agree = sum(r['human'] == r['judge'] for r in rows) / len(rows)
    wrong_long = [r for r in rows if not r['human'] and r['long']]
    wrong_short = [r for r in rows if not r['human'] and not r['long']]
    return {'agreement': agree,
            'false_pass_long': sum(r['judge'] for r in wrong_long) / len(wrong_long),
            'false_pass_short': sum(r['judge'] for r in wrong_short) / len(wrong_short)}


# Tracing

def trace_run(task, version, seed=1):
    rnd = random.Random(seed)
    r = run_task(task, version, rnd)
    spans = [(0, 'invoke_agent', {'gen_ai.operation.name': 'invoke_agent', 'gen_ai.agent.name': f'dq-agent-{version}',
                                  'task.id': task['id'], 'task.category': task['category']})]
    tools = ['search_catalog', 'read_schema', 'row_count', 'get_run', 'get_logs', 'profile_column']
    for s in range(r['steps']):
        spans.append((1, 'chat', {'gen_ai.operation.name': 'chat', 'gen_ai.request.model': 'model-x',
                                  'gen_ai.usage.input_tokens': 1500 + 200 * s, 'gen_ai.usage.output_tokens': 120}))
        spans.append((1, 'execute_tool', {'gen_ai.operation.name': 'execute_tool', 'gen_ai.tool.name': tools[s % 6]}))
    spans.append((0, 'result', {'task.success': r['ok'], 'agent.steps': r['steps']}))
    return spans
