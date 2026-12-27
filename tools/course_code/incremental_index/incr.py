"""Incremental indexing, deletion and re-indexing with the Python standard library.

Corvane Engineering (fictional) syncs a document source into a chunk index every day. Documents are edited, added
and deleted. The lab compares sync strategies by embedding calls (the main cost), and checks the index against the
source for stale chunks (from deleted documents), orphans (extra chunks left when a document shrinks) and gaps.
The embedding model is a stand-in that counts calls.
"""
import hashlib
import random

WORDS = ('pump valve seal bearing motor filter pressure flow alarm reset inspect replace calibrate drain vent '
         'isolate restart torque lubricate align').split()


def h(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def paragraph(rnd, n=40):
    return ' '.join(rnd.choice(WORDS) for _ in range(n))


def source(seed=1, n=200):
    rnd = random.Random(seed)
    return {f'doc-{i:03d}': [paragraph(rnd) for _ in range(rnd.randint(3, 8))] for i in range(n)}


def evolve(src, day, edit=0.05, delete=0.02, add=0.03, shrink=0.01, prepend=0.01):
    """One day of change. Edits replace one paragraph; prepends insert a paragraph at the top; shrinks drop the
    last two paragraphs. Returns the new source; the old one is not modified."""
    rnd = random.Random(1000 + day)
    new = {k: list(v) for k, v in src.items()}
    ids = sorted(new)
    for d in rnd.sample(ids, int(len(ids) * delete)):
        del new[d]
    ids = sorted(new)
    for d in rnd.sample(ids, int(len(ids) * edit)):
        new[d][rnd.randrange(len(new[d]))] = paragraph(rnd)
    for d in rnd.sample(ids, int(len(ids) * prepend)):
        new[d].insert(0, paragraph(rnd))
    for d in rnd.sample(ids, int(len(ids) * shrink)):
        if len(new[d]) > 3:
            new[d] = new[d][:-2]
    for i in range(int(len(ids) * add)):
        new[f'doc-new-{day}-{i}'] = [paragraph(rnd) for _ in range(rnd.randint(3, 8))]
    return new


def chunks(paragraphs, mode):
    """'paragraph': one chunk per paragraph (boundaries follow content).
    'fixed': 60-word windows over the whole document (boundaries follow position)."""
    if mode == 'paragraph':
        return list(paragraphs)
    words = ' '.join(paragraphs).split()
    return [' '.join(words[i:i + 60]) for i in range(0, len(words), 60)]


class Embedder:
    def __init__(self, version='v1'):
        self.version, self.calls = version, 0

    def embed(self, text):
        self.calls += 1
        return h(self.version + text)


class Index:
    """Chunk rows keyed by (doc id, position), with the chunk hash and the vector."""

    def __init__(self):
        self.rows = {}
        self.doc_hash = {}

    def doc_chunks(self, doc):
        return {k: v for k, v in self.rows.items() if k[0] == doc}


def sync(index, src, emb, strategy, mode='paragraph'):
    """Bring the index in line with the source.
    'full': rebuild everything. 'doc': re-embed every chunk of a changed document (by document hash).
    'chunk': re-embed only chunks whose hash is not already stored for that document.
    'naive upsert': like 'doc' but never deletes anything (no deleted documents, no extra chunks)."""
    if strategy == 'full':
        index.rows, index.doc_hash = {}, {}
    for doc, paras in src.items():
        dh = h('\n'.join(paras))
        if strategy != 'full' and index.doc_hash.get(doc) == dh:
            continue
        cs = chunks(paras, mode)
        old = index.doc_chunks(doc)
        reuse = {r['hash']: r['vec'] for r in old.values()} if strategy == 'chunk' else {}
        if strategy != 'naive upsert':
            for k in old:
                del index.rows[k]
        for pos, text in enumerate(cs):
            ch = h(text)
            vec = reuse[ch] if ch in reuse else emb.embed(text)
            index.rows[(doc, pos)] = dict(hash=ch, vec=vec)
        index.doc_hash[doc] = dh
    if strategy != 'naive upsert':
        for doc in set(index.doc_hash) - set(src):
            for k in index.doc_chunks(doc):
                del index.rows[k]
            del index.doc_hash[doc]


def audit(index, src, mode='paragraph'):
    """Compare index with source: stale rows (document deleted), orphans (position beyond the document's chunks),
    wrong rows (hash differs from the source chunk) and missing rows."""
    expected = {(d, i): h(t) for d, ps in src.items() for i, t in enumerate(chunks(ps, mode))}
    stale = sum(1 for (d, _) in index.rows if d not in src)
    orphans = sum(1 for k in index.rows if k[0] in src and k not in expected)
    wrong = sum(1 for k, r in index.rows.items() if k in expected and r['hash'] != expected[k])
    missing = sum(1 for k in expected if k not in index.rows)
    return dict(rows=len(index.rows), stale=stale, orphans=orphans, wrong=wrong, missing=missing)


def simulate(strategy, mode='paragraph', days=10):
    src, idx, emb = source(), Index(), Embedder()
    sync(idx, src, emb, 'full', mode)
    initial = emb.calls
    calls = []
    for day in range(1, days + 1):
        src = evolve(src, day)
        before = emb.calls
        sync(idx, src, emb, strategy, mode)
        calls.append(emb.calls - before)
    return initial, calls, audit(idx, src, mode), src


def blue_green(src, built_share, switch_early):
    """Re-embed into a new index version for a model change. Returns the share of source chunks queries can find
    under the new model once the alias points at the new index."""
    new, emb = Index(), Embedder('v2')
    docs = sorted(src)
    sync(new, {d: src[d] for d in docs[:int(len(docs) * built_share)]}, emb, 'full')
    if not switch_early:
        sync(new, src, emb, 'chunk')
    total = sum(len(p) for p in src.values())
    return len(new.rows) / total, emb.calls
