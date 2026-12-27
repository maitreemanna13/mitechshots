"""Multi-agent trade-offs, measured on simulated work with the standard library.

1. Orchestrator and workers: latency falls with parallel workers, tokens rise with repeated instructions.
2. Error compounding along a chain of agents, and what a verifier between stages buys.
3. Shared resources: workers without ownership write to the same tables.
4. Summaries between agents: findings beyond the summary limit are lost.
5. Voting: majority voting helps only when agents' errors are independent.
All agent behaviour is a seeded stand-in; the numbers show shapes, not a real model's rates.
"""
import random

INSTRUCTIONS = 1500          # tokens of system prompt and tool descriptions each agent carries
PER_TABLE_IN = 900           # tokens read to check one table (schema, profile, sample)
PER_TABLE_OUT = 150          # tokens of findings written per table
SECONDS_PER_TABLE = 20
SETUP = 8000                 # tokens each agent spends learning shared context (conventions, lineage, owners)


def tables(n=24, seed=2):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        issues = [f'issue-{i}-{k}' for k in range(rnd.choice([0, 0, 1, 1, 2, 3, 4]))]
        out.append({'name': f'silver.t{i:02d}', 'issues': issues, 'type': rnd.choice(['nulls', 'dupes', 'drift'])})
    return out


def single_agent(ts):
    """One agent checks every table in turn; its context grows with every table's findings."""
    tokens, ctx = SETUP, INSTRUCTIONS
    for _ in ts:
        tokens += ctx + PER_TABLE_IN + PER_TABLE_OUT
        ctx += PER_TABLE_OUT
    return {'seconds': SECONDS_PER_TABLE * len(ts), 'tokens': tokens}


def orchestrated(ts, workers):
    """An orchestrator splits the tables; each worker runs as a single agent on its share; the orchestrator merges."""
    shares = [ts[i::workers] for i in range(workers)]
    runs = [single_agent(s) for s in shares if s]
    plan = INSTRUCTIONS + 200 * workers
    merge = INSTRUCTIONS + PER_TABLE_OUT * len(ts) + 300
    return {'seconds': 10 + max(r['seconds'] for r in runs) + 15,
            'tokens': plan + sum(r['tokens'] for r in runs) + merge}


def chain(stages, reliability, verify=0.0, trials=4000, seed=4):
    """Each stage succeeds with `reliability`; a verifier after each stage catches a failure with `verify`
    and the stage is redone once. Returns end-to-end success and average stage runs."""
    rnd = random.Random(seed)
    ok, runs = 0, 0
    for _ in range(trials):
        good = True
        for _s in range(stages):
            runs += 1
            if rnd.random() < reliability:
                continue
            if rnd.random() < verify:
                runs += 1
                if rnd.random() < reliability:
                    continue
            good = False
            break
        ok += good
    return ok / trials, runs / trials


def split_conflicts(ts, workers, by):
    """Split work by table (each table has one owner) or by issue type (several workers may touch one table)."""
    writes = {}
    if by == 'table':
        for i, t in enumerate(ts):
            writes.setdefault(t['name'], set()).add(i % workers)
    else:
        kinds = ['nulls', 'dupes', 'drift']
        for w in range(workers):
            for t in ts:
                if kinds[w % 3] == t['type'] or (t['issues'] and w % 3 == len(t['issues']) % 3):
                    writes.setdefault(t['name'], set()).add(w)
    return sum(1 for ws in writes.values() if len(ws) > 1)


def summary_recall(ts, workers, limit):
    """Workers report at most `limit` findings each; how many of all issues reach the orchestrator?"""
    total = sum(len(t['issues']) for t in ts)
    got = 0
    for w in range(workers):
        found = [i for t in ts[w::workers] for i in t['issues']]
        got += min(limit, len(found))
    return got / total if total else 1.0


def vote(n_agents, accuracy, shared_blind_spot, trials=4000, seed=6):
    """Majority vote. A share of questions is a blind spot that every agent gets wrong together (correlated error)."""
    rnd = random.Random(seed)
    right = 0
    for _ in range(trials):
        if rnd.random() < shared_blind_spot:
            continue                                         # all agents fail the same way
        p = accuracy / (1 - shared_blind_spot)               # keeps one agent's overall accuracy at `accuracy`
        votes = sum(rnd.random() < p for _ in range(n_agents))
        right += votes * 2 > n_agents
    return right / trials
