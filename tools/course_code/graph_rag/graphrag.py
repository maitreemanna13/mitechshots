"""Knowledge graphs for RAG with the Python standard library: extract triples from text, resolve entities,
answer multi-hop questions by traversal, and answer global questions from community summaries (GraphRAG).

Corvane Engineering (fictional) has an equipment register, incident reports and supplier recall notices, all as
short documents. A question such as 'which sites run a recalled model?' needs a recall notice AND register entries
that never mention the recall, which is where chunk retrieval struggles. The triple extractor uses patterns in
place of an LLM, so every step is deterministic and every miss is countable.
"""
import random
import re
from collections import Counter, defaultdict

SUPPLIERS = {'Hydra Ltd': ['Hydra Limited', 'Hydra'], 'Vortex Pumps': ['Vortex Pumps Inc', 'Vortex'],
             'Kestrel Valves': ['Kestrel Valves plc', 'Kestrel'], 'Nordic Sensors': ['Nordic Sensors AB', 'Nordic'],
             'Atlas Motors': ['Atlas Motors Ltd', 'Atlas']}
MODELS = {'Hydra Ltd': ['HX-200', 'HX-310'], 'Vortex Pumps': ['VP-40', 'VP-75'], 'Kestrel Valves': ['KV-9', 'KV-12'],
          'Nordic Sensors': ['NS-1', 'NS-3'], 'Atlas Motors': ['AM-55', 'AM-90']}
PREFIX = {'Hydra Ltd': 'P', 'Vortex Pumps': 'P', 'Kestrel Valves': 'V', 'Nordic Sensors': 'T', 'Atlas Motors': 'M'}
SITES = ['North', 'South', 'East', 'West', 'Harbour']
FAILURES = ['bearing wear', 'seal leak', 'overheating', 'sensor drift', 'vibration']
PRONE = {'HX-200': 'seal leak', 'VP-75': 'bearing wear', 'KV-12': 'seal leak', 'NS-3': 'sensor drift', 'AM-90': 'overheating'}


def world(seed=21, n_equipment=60, n_incidents=150):
    """The ground truth: equipment, incidents and recalls as records."""
    rnd = random.Random(seed)
    equipment, used = [], set()
    for _ in range(n_equipment):
        sup = rnd.choice(list(MODELS))
        while True:
            eid = f'{PREFIX[sup]}-{rnd.randrange(100, 999)}'
            if eid not in used:
                used.add(eid)
                break
        equipment.append(dict(id=eid, supplier=sup, model=rnd.choice(MODELS[sup]), site=rnd.choice(SITES)))
    incidents = []
    for i in range(n_incidents):
        e = rnd.choice(equipment)
        fail = PRONE[e['model']] if e['model'] in PRONE and rnd.random() < 0.6 else rnd.choice(FAILURES)
        incidents.append(dict(id=f'INC-{i + 1:03d}', equipment=e['id'], failure=fail, day=rnd.randrange(1, 365)))
    recalls = [dict(model='HX-200', supplier='Hydra Ltd', reason='seal defects'),
               dict(model='AM-90', supplier='Atlas Motors', reason='winding insulation')]
    return dict(equipment=equipment, incidents=incidents, recalls=recalls)


def documents(w, seed=4):
    """Short documents in varied phrasing; supplier names appear under aliases. About 5% use a phrasing the
    extractor does not know, the way real text always contains a few sentences an extraction prompt misses."""
    rnd = random.Random(seed)
    docs = []
    for e in w['equipment']:
        name = rnd.choice([e['supplier']] + SUPPLIERS[e['supplier']])
        r = rnd.random()
        if r < 0.70:
            text = f"{e['id']} is a {e['model']} supplied by {name} and installed at {e['site']}."
        elif r < 0.95:
            text = f"Installed at {e['site']}: {e['id']} (model {e['model']}, vendor {name})."
        else:
            text = f"{e['site']} took delivery of model {e['model']} from {name}, tagged {e['id']}."
        docs.append(dict(id=f"reg-{e['id']}", kind='register', text=text))
    for i in w['incidents']:
        text = f"Incident {i['id']}: {i['equipment']} stopped with {i['failure']} on day {i['day']}."
        docs.append(dict(id=i['id'].lower(), kind='incident', text=text))
    for r in w['recalls']:
        name = rnd.choice(SUPPLIERS[r['supplier']])
        docs.append(dict(id=f"recall-{r['model'].lower()}", kind='recall',
                         text=f"{name} recalls model {r['model']} because of {r['reason']}."))
    return docs


PATTERNS = [
    (re.compile(r'^(?P<e>[A-Z]-\d+) is a (?P<m>[A-Z]+-\d+) supplied by (?P<s>.+?) and installed at (?P<site>\w+)\.$'), 'register'),
    (re.compile(r'^Installed at (?P<site>\w+): (?P<e>[A-Z]-\d+) \(model (?P<m>[A-Z]+-\d+), vendor (?P<s>.+?)\)\.$'), 'register'),
    (re.compile(r'^Incident (?P<i>INC-\d+): (?P<e>[A-Z]-\d+) stopped with (?P<f>[a-z ]+) on day \d+\.$'), 'incident'),
    (re.compile(r'^(?P<s>.+?) recalls model (?P<m>[A-Z]+-\d+) because of (?P<r>.+)\.$'), 'recall'),
]


def extract(doc):
    """Triples (subject, relation, object, source doc id) from one document; [] when no pattern matches."""
    for pat, kind in PATTERNS:
        m = pat.match(doc['text'])
        if not m:
            continue
        g, src = m.groupdict(), doc['id']
        if kind == 'register':
            return [(g['e'], 'IS_MODEL', g['m'], src), (g['e'], 'SUPPLIED_BY', g['s'], src), (g['e'], 'LOCATED_AT', g['site'], src)]
        if kind == 'incident':
            return [(g['i'], 'AFFECTED', g['e'], src), (g['i'], 'FAILURE', g['f'], src)]
        return [(g['m'], 'RECALLED_BY', g['s'], src), (g['m'], 'RECALL_REASON', g['r'], src)]
    return []


def resolve(name):
    """Entity resolution for suppliers: strip legal suffixes and match on the first word."""
    core = re.sub(r'\b(ltd|limited|inc|plc|ab)\b\.?', '', name.lower()).strip()
    for canon in SUPPLIERS:
        if canon.lower().split()[0] == core.split()[0]:
            return canon
    return name


class Graph:
    def __init__(self, triples, resolve_entities=True):
        self.out, self.inn = defaultdict(set), defaultdict(set)
        self.source = {}
        for s, r, o, src in triples:
            if resolve_entities and r in ('SUPPLIED_BY', 'RECALLED_BY'):
                o = resolve(o)
            self.out[(s, r)].add(o)
            self.inn[(o, r)].add(s)
            self.source[(s, r, o)] = src
        self.nodes = {n for (n, _) in self.out} | {n for (n, _) in self.inn}

    def objs(self, s, r):
        return self.out.get((s, r), set())

    def subjs(self, o, r):
        return self.inn.get((o, r), set())

    def edges(self):
        return sum(len(v) for v in self.out.values())


# Traversal queries: in production an LLM writes these as Cypher or SQL from the question; here they are fixed.
def sites_with_recalled(g, model):
    return {site for e in g.subjs(model, 'IS_MODEL') for site in g.objs(e, 'LOCATED_AT')}


def supplier_failures(g, supplier, failure):
    return {e for e in g.subjs(supplier, 'SUPPLIED_BY')
            for inc in g.subjs(e, 'AFFECTED') if failure in g.objs(inc, 'FAILURE')}


def site_failures(g, site):
    return {f for e in g.subjs(site, 'LOCATED_AT') for inc in g.subjs(e, 'AFFECTED') for f in g.objs(inc, 'FAILURE')}


def questions(w):
    """Multi-hop questions with answers computed from the ground truth records."""
    eq = {e['id']: e for e in w['equipment']}
    qs = []
    for r in w['recalls']:
        ans = {e['site'] for e in w['equipment'] if e['model'] == r['model']}
        qs.append(dict(kind='recall exposure', text=f"Which sites run equipment of the recalled model {r['model']}?",
                       ask=(sites_with_recalled, r['model']), answer=ans,
                       support={f"recall-{r['model'].lower()}"} | {f"reg-{e['id']}" for e in w['equipment'] if e['model'] == r['model']}))
    for sup in MODELS:
        for f in ('seal leak', 'bearing wear', 'overheating'):
            hits = [i for i in w['incidents'] if eq[i['equipment']]['supplier'] == sup and i['failure'] == f]
            qs.append(dict(kind='supplier + failure', text=f'Which {sup} equipment had {f}?', ask=(supplier_failures, sup, f),
                           answer={i['equipment'] for i in hits},
                           support={i['id'].lower() for i in hits} | {f"reg-{i['equipment']}" for i in hits}))
    for site in SITES:
        hits = [i for i in w['incidents'] if eq[i['equipment']]['site'] == site]
        qs.append(dict(kind='site failures', text=f'Which failure modes occurred at {site}?', ask=(site_failures, site),
                       answer={i['failure'] for i in hits},
                       support={i['id'].lower() for i in hits} | {f"reg-{i['equipment']}" for i in hits}))
    return [q for q in qs if q['answer']]


def f1(got, want):
    if not got and not want:
        return 1.0
    tp = len(got & want)
    if not tp:
        return 0.0
    p, r = tp / len(got), tp / len(want)
    return 2 * p * r / (p + r)


def words(text):
    return set(re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)?', text.lower())) - {'which', 'the', 'of', 'at', 'had', 'a', 'run', 'is'}


def chunk_retrieve(docs, text, k):
    """Keyword-overlap retrieval of whole documents (each document is one chunk)."""
    q = words(text)
    scored = sorted(((len(q & words(d['text'])), d['id']) for d in docs), key=lambda t: (-t[0], t[1]))
    by_id = {d['id']: d for d in docs}
    return [by_id[i] for s, i in scored[:k] if s > 0]


def chunk_answer(docs, q, k):
    """Best case for chunk RAG: a perfect reader that extracts and reasons over the retrieved chunks only."""
    got = chunk_retrieve(docs, q['text'], k)
    g = Graph([t for d in got for t in extract(d)])
    fn, *args = q['ask']
    return fn(g, *args), {d['id'] for d in got}


def communities(g, rounds=10):
    """Label propagation over equipment, model and supplier links: each equipment item joins the label most
    common among its neighbours. Seeds are suppliers, so communities follow supply chains."""
    label = {n: n for n in g.nodes}
    nbrs = defaultdict(set)
    for (s, r), objs in g.out.items():
        if r in ('SUPPLIED_BY', 'IS_MODEL'):
            for o in objs:
                nbrs[s].add(o)
                nbrs[o].add(s)
    for _ in range(rounds):
        changed = False
        for n in sorted(nbrs):
            c = Counter(label[m] for m in nbrs[n])
            best = sorted(c.items(), key=lambda t: (-t[1], t[0]))[0][0]
            if best != label[n] and c[best] > c.get(label[n], 0):
                label[n], changed = best, True
        if not changed:
            break
    groups = defaultdict(set)
    for n in nbrs:
        groups[label[n]].add(n)
    return [grp for grp in groups.values() if len(grp) > 1]


def summarise(g, community):
    """Community summary (an LLM call in GraphRAG): failure counts for the community's equipment."""
    counts = Counter()
    for n in community:
        for inc in g.subjs(n, 'AFFECTED'):
            for f in g.objs(inc, 'FAILURE'):
                counts[f] += 1
    return counts


def global_answer(summaries, top=3):
    """Map-reduce over community summaries: add the partial counts, report the top failure modes."""
    total = Counter()
    for s in summaries:
        total.update(s)
    return [f for f, _ in total.most_common(top)], total
