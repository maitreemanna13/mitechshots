"""Agent memory on long sessions: full history, a token-budget window, a rolling summary, and structured state.

A session is a long chat with a data-ops assistant. Early turns set facts (warehouse, protected table, on-call,
...); some facts change later; questions ask for the current value. Tokens are counted as words. The summariser
and extractor are seeded stand-ins that sometimes drop or fail to update a fact.
"""
import random

FACTS = {
    'warehouse': ['wh_prod_eu', 'wh_prod_us'],
    'protected_table': ['finance.gl_entries', 'finance.ledger_v2'],
    'dialect': ['Spark SQL', 'ANSI SQL'],
    'oncall': ['Priya', 'Tomasz', 'Amara'],
    'sla': ['06:00 UTC', '07:30 UTC'],
    'region': ['eu-west-2', 'eu-central-1'],
    'owner_team': ['metering', 'billing-data'],
    'retention_days': ['400', '730'],
}
FILLER = ('the run log shows stage {n} finished with {m} tasks and shuffle read of {k} MB while the driver '
          'reported normal memory use and the next stage waited on the upstream export').split()


def session(seed, turns=80, questions=20, updates=3):
    rnd = random.Random(seed)
    keys = list(FACTS)
    plan = [{'n': t, 'words': rnd.randint(40, 120), 'facts': {}, 'question': None} for t in range(turns)]
    for i, k in enumerate(keys):                                   # facts stated early
        plan[1 + i]['facts'][k] = FACTS[k][0]
    for k in rnd.sample(keys, updates):                            # some facts change later
        plan[rnd.randint(35, 60)]['facts'][k] = FACTS[k][1 if k != 'oncall' else rnd.choice([1, 2])]
    qturns = sorted(rnd.sample(range(15, turns), questions))
    for t in qturns:
        plan[t]['question'] = rnd.choice(keys)
    truth, out = {}, []
    for p in plan:
        if p['question']:                                          # the answer is what was true before this turn
            p['truth'] = truth[p['question']]
            p['history'] = [v for q in plan[:p['n']] for k, v in q['facts'].items() if k == p['question']]
        truth.update(p['facts'])
        out.append(p)
    return out


def turn_tokens(p):
    return p['words'] + 6 * len(p['facts'])


def _latest(turns, key):
    for p in reversed(turns):
        if key in p['facts']:
            return p['facts'][key]
    return None


def full_history(sess, rnd=None, **kw):
    for p in sess:
        ctx = sess[:p['n']]
        yield p, _latest(ctx, p['question']) if p['question'] else None, sum(turn_tokens(q) for q in ctx)


def window(sess, rnd=None, budget=2000, **kw):
    for p in sess:
        ctx, used = [], 0
        for q in reversed(sess[:p['n']]):
            if used + turn_tokens(q) > budget:
                break
            ctx.insert(0, q)
            used += turn_tokens(q)
        yield p, _latest(ctx, p['question']) if p['question'] else None, used


def rolling_summary(sess, rnd, every=10, keep=0.9, overwrite=0.75, **kw):
    """Every `every` turns the old turns are folded into a summary. The summariser may drop a fact or keep a stale one."""
    summary, last = {}, 0
    for p in sess:
        if p['n'] - last >= every:
            for q in sess[last:p['n']]:
                for k, v in q['facts'].items():
                    if k in summary and rnd.random() > overwrite:
                        continue                                   # stale value survives
                    if k not in summary and rnd.random() > keep:
                        continue                                   # fact lost
                    summary[k] = v
            last = p['n']
        recent = sess[last:p['n']]
        tokens = 8 * len(summary) + sum(turn_tokens(q) for q in recent)
        ans = None
        if p['question']:
            ans = _latest(recent, p['question']) or summary.get(p['question'])
        yield p, ans, tokens


def structured_state(sess, rnd, recent=4, extract=0.97, **kw):
    """After each turn an extractor writes facts into a typed state object (overwriting old values)."""
    state = {}
    for p in sess:
        ctx = sess[max(0, p['n'] - recent):p['n']]
        tokens = 8 * len(state) + sum(turn_tokens(q) for q in ctx)
        ans = None
        if p['question']:
            ans = _latest(ctx, p['question']) or state.get(p['question'])
        yield p, ans, tokens
        for k, v in p['facts'].items():
            if rnd.random() < extract:
                state[k] = v


def evaluate(strategy, sessions, seed=5, **kw):
    rnd = random.Random(seed)
    right = stale = unknown = asked = 0
    tokens, last_tokens = [], []
    for s in sessions:
        t = 0
        for p, ans, tok in strategy(s, rnd, **kw):
            tokens.append(tok)
            t = tok
            if p['question']:
                asked += 1
                if ans == p['truth']:
                    right += 1
                elif ans is None:
                    unknown += 1
                elif ans in p['history']:
                    stale += 1
        last_tokens.append(t)
    return {'right': right / asked, 'stale': stale, 'unknown': unknown, 'asked': asked,
            'avg_tokens': sum(tokens) / len(tokens), 'end_tokens': sum(last_tokens) / len(last_tokens)}


# Long-term memory across sessions: notes from past incidents, scoped by team.

NOTES = [
    ('metering', 'meter_reads late because upstream sftp export moved to 05:00, shifted schedule to 05:30'),
    ('metering', 'meter_reads duplicate rows after retry, switched load to MERGE on meter_id and read_ts'),
    ('metering', 'schema drift amount column decimal precision changed, added cast in silver'),
    ('billing-data', 'invoice export failed permission denied on finance bucket, role grant renewed'),
    ('billing-data', 'invoice totals mismatch after currency table late, added freshness check'),
    ('billing-data', 'schema drift in invoice lines, new column discount_code added to contract'),
]


def recall(query, team=None, k=2, notes=NOTES):
    """Keyword-overlap retrieval over past notes; `team` scopes memory to the asking team."""
    q = set(query.lower().split())
    pool = [(t, n) for t, n in notes if team is None or t == team]
    scored = sorted(pool, key=lambda tn: (-len(q & set(tn[1].split())), tn[1]))
    return [tn for tn in scored[:k] if q & set(tn[1].split())]
