"""Hybrid search with the Python standard library: BM25, a concept-based dense retriever, fusion, filters,
reranking and query rewriting, measured on a synthetic maintenance corpus with known relevant documents.

Corvane Engineering (fictional) keeps maintenance notes for pumps, valves and sensors at five sites. Each note has
an equipment id (P-101), a unique fault code (E-4071), a component, a symptom and an action, written with varied
wording. The 'dense' retriever maps words to concepts through a synonym table: like a learned embedding it matches
paraphrases, and like many embedding models it knows nothing about identifiers it never saw in training.
"""
import math
import random
import re
from collections import Counter, defaultdict

CONCEPTS = {
    'pump': ['pump', 'lifter', 'impeller'], 'valve': ['valve', 'actuator', 'damper'],
    'motor': ['motor', 'drive', 'engine'], 'bearing': ['bearing', 'bushing', 'journal'],
    'seal': ['seal', 'gasket', 'packing'], 'sensor': ['sensor', 'transmitter', 'probe'],
    'filter': ['filter', 'strainer', 'screen'], 'compressor': ['compressor', 'blower', 'fan'],
    'overheat': ['overheating', 'overtemperature', 'hot'], 'vibration': ['vibration', 'shaking', 'judder'],
    'leak': ['leak', 'seepage', 'drip'], 'trip': ['trip', 'shutdown', 'cutout'], 'noise': ['noise', 'rattle', 'grinding'],
    'replace': ['replace', 'swap', 'renew'], 'inspect': ['inspect', 'examine', 'check'],
    'calibrate': ['calibrate', 'adjust', 'tune'], 'clean': ['clean', 'flush', 'purge'],
}
COMPONENTS = ['pump', 'valve', 'motor', 'bearing', 'seal', 'sensor', 'filter', 'compressor']
SYMPTOMS = ['overheat', 'vibration', 'leak', 'trip', 'noise']
ACTIONS = ['replace', 'inspect', 'calibrate', 'clean']
PREFIX = {'pump': 'P', 'valve': 'V', 'motor': 'M', 'bearing': 'B', 'seal': 'S', 'sensor': 'T', 'filter': 'F', 'compressor': 'C'}
SITES = ['north', 'south', 'east', 'west', 'harbour']
WORD2CONCEPT = {w: c for c, ws in CONCEPTS.items() for w in ws}
JARGON = {'journal', 'judder', 'cutout', 'grinding', 'seepage'}      # plant jargon the embedding model never learned
DENSE_VOCAB = {w: c for w, c in WORD2CONCEPT.items() if w not in JARGON}
ABBREVIATIONS = {'brg': 'bearing', 'vib': 'vibration', 'temp': 'overheating', 'insp': 'inspect', 'cal': 'calibrate',
                 'xmtr': 'transmitter', 'comp': 'compressor', 'mtr': 'motor'}

TOKEN = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def tokens(text):
    return TOKEN.findall(text.lower())


def corpus(n=600, seed=7):
    """Notes with a structured truth (component, symptom, equipment, site, code) and free text."""
    rnd = random.Random(seed)
    docs, codes = [], rnd.sample(range(1000, 9999), n)
    for i in range(n):
        comp, sym, act = rnd.choice(COMPONENTS), rnd.choice(SYMPTOMS), rnd.choice(ACTIONS)
        other = rnd.choice([c for c in COMPONENTS if c != comp])
        equip = f'{PREFIX[comp]}-{101 + rnd.randrange(6)}'
        site, code = rnd.choice(SITES), f'E-{codes[i]}'
        say = lambda c: rnd.choice(CONCEPTS[c])
        text = (f'The {say(comp)} on {equip} shows {say(sym)} at the {site} site. Fault code {code}. '
                f'{say(act).capitalize()} the {say(comp)} before restart. Access is beside the {say(other)}.')
        docs.append(dict(id=f'd{i:03d}', comp=comp, sym=sym, equip=equip, site=site, code=code, text=text))
    return docs


def queries(docs, seed=3):
    """Three kinds of question with relevance judged from the structured truth, not from the text."""
    rnd = random.Random(seed)
    say = lambda c: rnd.choice(CONCEPTS[c])
    qs = []
    for _ in range(40):                                       # paraphrase: component + symptom, any wording
        comp, sym = rnd.choice(COMPONENTS), rnd.choice(SYMPTOMS)
        rel = {d['id'] for d in docs if d['comp'] == comp and d['sym'] == sym}
        qs.append(dict(kind='paraphrase', text=f'{say(comp)} with {say(sym)}', rel=rel))
    for d in rnd.sample(docs, 40):                            # exact identifier: one fault code
        qs.append(dict(kind='fault code', text=f'what does fault {d["code"]} mean', rel={d['id']}))
    seen = 0
    while seen < 40:                                          # identifier + meaning: equipment and symptom
        d = rnd.choice(docs)
        rel = {x['id'] for x in docs if x['equip'] == d['equip'] and x['sym'] == d['sym']}
        qs.append(dict(kind='equipment + symptom', text=f'{d["equip"]} {say(d["sym"])}', rel=rel))
        seen += 1
    return qs


class BM25:
    """Okapi BM25 over exact tokens: strong on identifiers, blind to synonyms."""

    def __init__(self, docs, k1=1.2, b=0.75):
        self.ids = [d['id'] for d in docs]
        self.tf = [Counter(tokens(d['text'])) for d in docs]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(w for t in self.tf for w in t)
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.k1, self.b = k1, b

    def search(self, text, k=50, allow=None):
        q = tokens(text)
        out = []
        for i, tf in enumerate(self.tf):
            if allow is not None and self.ids[i] not in allow:
                continue
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if f:
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            if s > 0:
                out.append((s, self.ids[i]))
        out.sort(key=lambda t: (-t[0], t[1]))
        return [(i, s) for s, i in out[:k]]


def embed(text, id_weight=0.3, buckets=8, vocab=None):
    """Concept vector: synonyms share a dimension. Identifiers such as P-106 or E-6305 only add weak character
    trigrams hashed into a few shared buckets, so lookalike codes collide, as rare strings do in a learned model.
    Plant jargon outside the model's vocabulary and other unknown words are dropped."""
    vocab = DENSE_VOCAB if vocab is None else vocab
    v = Counter()
    for w in tokens(text):
        if w in vocab:
            v[vocab[w]] += 1
        elif any(ch.isdigit() for ch in w):
            for j in range(len(w) - 2):
                v[f'#{sum(map(ord, w[j:j + 3])) % buckets}'] += id_weight
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {c: x / norm for c, x in v.items()}


class Dense:
    def __init__(self, docs):
        self.ids = [d['id'] for d in docs]
        self.vecs = [embed(d['text']) for d in docs]

    def search(self, text, k=50, allow=None):
        q = embed(text)
        out = []
        for i, v in zip(self.ids, self.vecs):
            if allow is not None and i not in allow:
                continue
            s = sum(q[c] * v.get(c, 0.0) for c in q)
            if s > 0:
                out.append((s, i))
        out.sort(key=lambda t: (-t[0], t[1]))
        return [(i, s) for s, i in out[:k]]


def rrf(*lists, k=60, top=50):
    """Reciprocal rank fusion: uses ranks only, so score scales never need to agree."""
    score = defaultdict(float)
    for lst in lists:
        for rank, (i, _) in enumerate(lst, 1):
            score[i] += 1 / (k + rank)
    return sorted(score.items(), key=lambda t: (-t[1], t[0]))[:top]


def weighted(dense, sparse, alpha=0.5, top=50):
    """Convex combination of min-max normalised scores; alpha is the dense weight."""
    def norm(lst):
        if not lst:
            return {}
        hi, lo = max(s for _, s in lst), min(s for _, s in lst)
        return {i: (s - lo) / (hi - lo) if hi > lo else 1.0 for i, s in lst}
    a, b = norm(dense), norm(sparse)
    score = {i: alpha * a.get(i, 0) + (1 - alpha) * b.get(i, 0) for i in set(a) | set(b)}
    return sorted(score.items(), key=lambda t: (-t[1], t[0]))[:top]


class Reranker:
    """Stand-in for a cross-encoder: reads query and passage together, sentence by sentence.

    A passage scores by the best single sentence: the share of query concepts that sentence covers, plus exact
    identifier matches. A note that names the queried component only in its 'access is beside the ...' sentence
    therefore scores lower than one where component and symptom appear together. Each call counts one pair.
    """

    def __init__(self, docs):
        self.text = {d['id']: d['text'] for d in docs}
        self.pairs = 0

    def score(self, query, doc_id):
        self.pairs += 1
        qc = {c for c in embed(query, vocab=WORD2CONCEPT) if not c.startswith('#')}
        qid = {w for w in tokens(query) if any(ch.isdigit() for ch in w)}
        best = 0.0
        for sent in self.text[doc_id].split('. '):
            st = tokens(sent)
            cov = len(qc & set(embed(sent, vocab=WORD2CONCEPT))) / len(qc) if qc else 0.0
            best = max(best, cov + 2 * len(qid & set(st)))
        return best

    def rerank(self, query, candidates, top=20):
        head = candidates[:top]
        scored = [(self.score(query, i), -r, i) for r, (i, _) in enumerate(head)]
        scored.sort(reverse=True)
        return [(i, s) for s, _, i in scored] + candidates[top:]


def rewrite(text):
    """Query rewriting: expand known abbreviations (a real system might also ask an LLM for variants)."""
    return ' '.join(ABBREVIATIONS.get(w, w) for w in tokens(text))


def metrics(ranked, rel, k=10):
    ids = [i for i, _ in ranked[:k]]
    hits = [1 if i in rel else 0 for i in ids]
    recall = sum(hits) / min(len(rel), k)
    mrr = next((1 / (r + 1) for r, h in enumerate(hits) if h), 0.0)
    dcg = sum(h / math.log2(r + 2) for r, h in enumerate(hits))
    ideal = sum(1 / math.log2(r + 2) for r in range(min(len(rel), k)))
    return recall, mrr, dcg / ideal


def evaluate(search, qs, k=10):
    """Mean recall@k, MRR@k and nDCG@k per query kind and overall."""
    by = defaultdict(list)
    for q in qs:
        m = metrics(search(q['text']), q['rel'], k)
        by[q['kind']].append(m)
        by['all'].append(m)
    return {kind: tuple(sum(x[j] for x in ms) / len(ms) for j in range(3)) for kind, ms in by.items()}


def site_queries(docs, site='harbour', n=30, seed=5):
    """Paraphrase questions restricted to one site: about one note in five passes the filter."""
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        comp, sym = rnd.choice(COMPONENTS), rnd.choice(SYMPTOMS)
        rel = {d['id'] for d in docs if d['comp'] == comp and d['sym'] == sym and d['site'] == site}
        if rel:
            out.append(dict(kind='site filter', text=f'{rnd.choice(CONCEPTS[comp])} {rnd.choice(CONCEPTS[sym])}', rel=rel))
    return out


def abbreviated_queries(docs, n=30, seed=8):
    """Questions typed the way technicians write them: 'brg vib', 'mtr temp'."""
    rnd = random.Random(seed)
    short = {v: k for k, v in ABBREVIATIONS.items()}
    pairs = [('bearing', 'vibration'), ('motor', 'overheat'), ('compressor', 'vibration'), ('sensor', 'overheat'),
             ('bearing', 'overheat'), ('motor', 'vibration')]
    out = []
    for _ in range(n):
        comp, sym = rnd.choice(pairs)
        cw = short.get(CONCEPTS[comp][0], CONCEPTS[comp][0]) if comp != 'sensor' else 'xmtr'
        sw = 'vib' if sym == 'vibration' else 'temp'
        rel = {d['id'] for d in docs if d['comp'] == comp and d['sym'] == sym}
        out.append(dict(kind='abbreviated', text=f'{cw} {sw}', rel=rel))
    return out


def filtered(search, allow, mode, k=10):
    """'post': search the whole index then drop rows that fail the filter. 'pre': search only allowed rows."""
    if mode == 'pre':
        return search(allow=allow)[:k]
    return [r for r in search(allow=None)[:k] if r[0] in allow]
