"""Agentic RAG versus one-shot RAG on a data-platform knowledge base, standard library only.

Question types: single-hop (one document answers), multi-hop (a lineage document names a table, a second document
about that table answers), numeric (only the warehouse knows), and unanswerable (no source has it).
One-shot RAG retrieves once with the question and answers from what it got. The agent routes numeric questions to a
SQL tool, follows entities it finds into new queries, checks whether the evidence answers the question, and
abstains when it cannot. Reading and planning are deterministic stand-ins with a seeded slip rate.
"""
import random
import re

TEAMS = ['metering', 'billing-data', 'customer-data', 'network-ops']
REGIONS = {'north': 1412, 'south': 1176, 'harbour': 655, 'east': 903}


def knowledge(seed=12, n_tables=16):
    rnd = random.Random(seed)
    silver = [f'silver.s{i:02d}_{w}' for i, w in enumerate(['reads', 'meters', 'tariffs', 'accounts', 'outages',
                                                             'sensors', 'payments', 'contracts'])]
    gold = [f'gold.g{i:02d}_{w}' for i, w in enumerate(['billing', 'usage', 'churn', 'losses', 'forecast',
                                                         'collections', 'sla', 'capacity'])]
    docs, facts = [], {}
    for t in silver:
        owner, sla = rnd.choice(TEAMS), f'{rnd.randint(4, 8):02d}:{rnd.choice(["00", "30"])} UTC'
        facts[t] = {'owner': owner, 'sla': sla}
        docs.append({'id': f'own-{t}', 'text': f'{t} is owned by the {owner} team and lands by {sla} each day.'})
    for t in gold:
        src = rnd.choice(silver)
        facts[t] = {'source': src, 'owner': rnd.choice(TEAMS)}
        docs.append({'id': f'lin-{t}', 'text': f'{t} is built nightly from {src} by a dbt model.'})
        docs.append({'id': f'own-{t}', 'text': f"{t} is a gold product published by {facts[t]['owner']}."})
    docs.append({'id': 'faq-regions', 'text': 'Meters are grouped into regions such as north, south, harbour and east.'})
    return docs, facts, silver, gold


def questions(facts, silver, gold, seed=13):
    rnd = random.Random(seed)
    qs = []
    for t in rnd.sample(silver, 6):
        qs.append({'type': 'single-hop', 'q': f'Who owns {t}?', 'answer': facts[t]['owner']})
    for t in rnd.sample(gold, 8):
        src = facts[t]['source']
        kind = rnd.choice(['owner', 'sla'])
        q = f'Who owns the source table of {t}?' if kind == 'owner' else f'When does the source table of {t} land?'
        qs.append({'type': 'multi-hop', 'q': q, 'answer': facts[src][kind]})
    for r in rnd.sample(sorted(REGIONS), 4):
        qs.append({'type': 'numeric', 'q': f'How many meters are in the {r} region?', 'answer': str(REGIONS[r])})
    for name in ('gold.g99_carbon', 'silver.s42_weather', 'gold.g77_fraud', 'silver.s31_vehicles'):
        qs.append({'type': 'unanswerable', 'q': f'Who owns {name}?', 'answer': None})
    return qs


TOKEN = re.compile(r'[a-z0-9_.]+')


def search(docs, query, k=3):
    """Top-k by word overlap, boosted when the document is about a table named in the query.
    Like vector search, it always returns k documents, relevant or not."""
    q = set(TOKEN.findall(query.lower()))

    def score(d):
        words = TOKEN.findall(d['text'].lower())
        return len(q & set(words)) + (2 if words and words[0] in q else 0)
    return sorted(docs, key=lambda d: (-score(d), d['id']))[:k]


def read(evidence, q):
    """Reader stand-in: extracts an owner team, a landing time or a number from evidence about the question's table."""
    tables = TOKEN.findall(q.lower())
    target = next((t for t in tables if t.startswith(('silver.', 'gold.'))), None)
    for d in evidence:
        text = d['text']
        if target and target not in text:
            continue
        if 'own' in q.lower():
            m = re.search(r'owned by the ([\w-]+) team|published by ([\w-]+)', text)
            if m and 'source table' not in q:
                return m.group(1) or m.group(2)
        if 'land' in q.lower() and 'source table' not in q:
            m = re.search(r'lands by ([\d:]+ UTC)', text)
            if m:
                return m.group(1)
    return None


def one_shot(qa, docs, rnd, slip=0.0):
    ev = search(docs, qa['q'])
    ans = read(ev, qa['q'].replace('the source table of ', '')) if ev else None
    if ans is None and ev:                          # a plain RAG prompt answers from whatever it retrieved
        m = re.search(r'owned by the ([\w-]+) team|published by ([\w-]+)|lands by ([\d:]+ UTC)|(\d{3,})', ev[0]['text'])
        ans = next((g for g in m.groups() if g), None) if m else 'unknown'
    return {'answer': ans, 'llm': 1, 'searches': 1}


def agent(qa, docs, rnd, slip=0.05, max_steps=4, trace=None):
    q, llm, searches = qa['q'], 1, 0                # 1 call to plan/route
    if 'how many' in q.lower() and rnd.random() >= slip:
        region = next(r for r in REGIONS if r in q.lower())
        return {'answer': str(REGIONS[region]), 'llm': llm + 1, 'searches': 0, 'sql': 1}
    target = next(t for t in TOKEN.findall(q.lower()) if t.startswith(('silver.', 'gold.'))) if \
        any(t.startswith(('silver.', 'gold.')) for t in TOKEN.findall(q.lower())) else None
    want = 'sla' if 'land' in q.lower() else 'owner'
    query = q
    for _ in range(max_steps):
        ev = search(docs, query)
        searches += 1
        llm += 1                                    # read and decide
        if trace is not None:
            trace.append((query, [d['id'] for d in ev]))
        if 'source table of' in query:
            m = next((re.search(r'built nightly from ([\w.]+)', d['text']) for d in ev
                      if target and target in d['text'] and 'built nightly' in d['text']), None)
            if m and rnd.random() >= slip:
                target = m.group(1)
                query = f'{"Who owns" if want == "owner" else "When does"} {target} {"" if want == "owner" else "land"}'
                continue
            break
        ans = read(ev, query)
        if ans:                                     # sufficiency check passed: evidence names the table and the fact
            return {'answer': ans, 'llm': llm, 'searches': searches}
        break
    return {'answer': None, 'llm': llm, 'searches': searches}   # abstain


def evaluate(style, qs, docs, seed=21, **kw):
    rnd = random.Random(seed)
    by = {}
    tot = {'llm': 0, 'searches': 0, 'wrong': 0}
    for qa in qs:
        r = style(qa, docs, rnd, **kw)
        ok = r['answer'] == qa['answer']
        b = by.setdefault(qa['type'], [0, 0])
        b[0] += ok
        b[1] += 1
        tot['llm'] += r['llm']
        tot['searches'] += r['searches']
        tot['wrong'] += (not ok) and r['answer'] is not None
    return {'by_type': {k: v[0] / v[1] for k, v in by.items()}, 'overall': sum(v[0] for v in by.values()) / len(qs),
            'llm': tot['llm'] / len(qs), 'searches': tot['searches'] / len(qs), 'wrong': tot['wrong']}
