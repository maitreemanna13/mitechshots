"""One task, three designs: a deterministic workflow, a single-call chatbot and a tool-using agent.

The task: given a pipeline failure alert, find the cause and the fix. Corvane Engineering (fictional) sees five
known failure types and, occasionally, new ones. The 'models' are deterministic stand-ins with a seeded error rate,
so the lab is offline and repeatable; they show the shape of each design, not any vendor's quality.
"""
import random
import re

KNOWN = {
    'schema_change': ('column .* not found', 'upstream schema change', 'update the mapping and re-run'),
    'late_upstream': ('source partition .* missing', 'upstream data late', 'wait for the partition, then re-run'),
    'null_spike': ('null rate .* above threshold', 'null spike in a key column', 'quarantine the batch, contact the source owner'),
    'oom': ('OutOfMemoryError', 'executor out of memory', 'raise memory or fix the skewed join'),
    'permission': ('AccessDenied', 'expired or missing permission', 'renew the service role grant'),
}
NOVEL = {
    'cert_expired': ('certificate has expired', 'expired TLS certificate on the source API', 'rotate the certificate'),
    'disk_full': ('No space left on device', 'driver disk full', 'clean the temp volume and add an alert'),
}
RUNBOOKS = {t: (cause, fix) for t, (_, cause, fix) in {**KNOWN, **NOVEL}.items()}


def incidents(seed=4, n=60, novel_share=0.15):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        kind = rnd.choice(list(NOVEL)) if rnd.random() < novel_share else rnd.choice(list(KNOWN))
        fill = {'schema_change': ['customer_id', 'meter_ref'], 'late_upstream': ['orders/2026-12-01', 'meters/2026-12-02'],
                'null_spike': ['0.31 for customer_id', '0.27 for meter_ref']}.get(kind, [''])
        pattern = {**KNOWN, **NOVEL}[kind][0].replace('.*', ' ' + rnd.choice(fill) + ' ' if fill != [''] else ' ').replace('  ', ' ')
        noise = [f'INFO step {s} ok' for s in range(rnd.randint(3, 9))]
        logs = noise + [f'ERROR {pattern}'] + [f'WARN retry {r}' for r in range(rnd.randint(0, 3))]
        out.append(dict(id=f'inc-{i:02d}', kind=kind, title=f'Pipeline {rnd.choice(["orders", "billing", "meters"])} failed',
                        logs=logs, truth=RUNBOOKS[kind]))
    return out


def workflow(inc):
    """Rules written for the five known failure types. Unknown errors are escalated to a person."""
    for kind, (pattern, cause, fix) in KNOWN.items():
        if any(re.search(pattern, line) for line in inc['logs']):
            return dict(answer=(cause, fix), llm_calls=0, steps=1, escalated=False)
    return dict(answer=None, llm_calls=0, steps=1, escalated=True)


def chatbot(inc, rnd):
    """One model call with the alert title only (no tools, no logs): it can only guess the most common cause."""
    guess = rnd.choice(list(KNOWN))
    return dict(answer=RUNBOOKS[guess], llm_calls=1, steps=1, escalated=False)


def agent(inc, rnd, slip=0.08, max_steps=8):
    """A tool loop: read logs, extract the error, search runbooks, answer. Each model step has a small chance of a
    detour (reading irrelevant tools, re-reading logs) and a smaller chance of a wrong conclusion."""
    calls, steps = 0, 0
    error = None
    while steps < max_steps:
        steps += 1
        calls += 1
        if rnd.random() < slip:                     # detour: an extra, unnecessary tool call
            continue
        if error is None:
            error = next((line for line in inc['logs'] if line.startswith('ERROR')), None)
            continue
        hits = [t for t, (p, _, _) in {**KNOWN, **NOVEL}.items() if re.search(p, error)]
        calls += 1                                  # final answer step
        if hits and rnd.random() > slip / 2:
            return dict(answer=RUNBOOKS[hits[0]], llm_calls=calls, steps=steps + 1, escalated=False)
        return dict(answer=RUNBOOKS[rnd.choice(list(KNOWN))], llm_calls=calls, steps=steps + 1, escalated=False)
    return dict(answer=None, llm_calls=calls, steps=steps, escalated=True)


def evaluate(design, incs, seed=9):
    rnd = random.Random(seed)
    rows = []
    for inc in incs:
        r = design(inc) if design is workflow else design(inc, rnd)
        r['correct'] = r['answer'] == inc['truth']
        r['novel'] = inc['kind'] in NOVEL
        rows.append(r)
    return rows


def summary(rows):
    def share(sel, key):
        sub = [r for r in rows if sel(r)]
        return sum(r[key] for r in sub) / len(sub) if sub else 0.0
    return dict(known=share(lambda r: not r['novel'], 'correct'), novel=share(lambda r: r['novel'], 'correct'),
                wrong=sum(1 for r in rows if r['answer'] is not None and not r['correct']),
                escalated=sum(r['escalated'] for r in rows), calls=sum(r['llm_calls'] for r in rows) / len(rows),
                max_steps=max(r['steps'] for r in rows))
