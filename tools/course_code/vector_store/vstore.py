"""Embedding pipeline and a small vector store (numpy + sqlite3).

The 'embedding model' is character-trigram feature hashing: deterministic, local and free. Two versions use different
hash seeds, which is enough to show why vectors from different models must never be mixed. Real systems use learned
embedding models; the pipeline around them (hashing, caching, batching, retries, versioning, filtering) is the same.
Corvane Engineering is fictional.
"""
import hashlib
import json
import random
import sqlite3
import zlib

import numpy as np

EQUIPMENT = ['pump P-101', 'pump P-102', 'blower B-1', 'UV unit U-3', 'dosing pump D-2', 'filter F-4', 'valve V-17',
             'clarifier C-1', 'sludge press S-2', 'chlorine analyser A-5']
TOPICS = [
    ('maintenance', 'Inspect {e} every {n} weeks and record the condition in the maintenance log.'),
    ('alarm', 'If {e} raises a high temperature alarm, reduce load and check the cooling fan within {n} minutes.'),
    ('startup', 'Before starting {e}, confirm isolation is removed and run it unloaded for {n} minutes.'),
    ('spares', 'Keep {n} spare seal kits for {e} in the east store.'),
    ('calibration', 'Calibrate the sensors on {e} every {n} months against the reference instrument.'),
]
SITES = ['Eastbrook', 'Millford', 'Harlow Bay']


def corpus(seed=4):
    r = random.Random(seed)
    rows = []
    for site in SITES:
        for e in EQUIPMENT:
            for topic, tpl in TOPICS:
                n = r.choice([2, 3, 4, 6, 8, 12])
                rows.append({'id': f'{site[:3].lower()}-{e.split()[-1].lower()}-{topic}', 'site': site, 'topic': topic,
                             'equipment': e, 'text': f'{site}: ' + tpl.format(e=e, n=n)})
    return rows


def content_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class TrigramModel:
    """Stand-in embedding model: signed feature hashing of character trigrams and words, unit-normalised."""

    def __init__(self, name='tri-256-v1', dim=256, seed=1, fail_every=0):
        self.name, self.dim, self.seed = name, dim, seed
        self.calls = 0
        self.fail_every = fail_every                 # simulate transient API errors on every n-th batch

    def _vec(self, text):
        v = np.zeros(self.dim, dtype=np.float32)
        t = f'  {text.lower()}  '
        feats = [t[i:i + 3] for i in range(len(t) - 2)] + text.lower().split()
        for f in feats:
            h = zlib.crc32(f'{self.seed}:{f}'.encode())
            v[h % self.dim] += 1.0 if (h >> 16) & 1 else -1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed_batch(self, texts):
        self.calls += 1
        if self.fail_every and self.calls % self.fail_every == 0:
            raise ConnectionError('transient error from embedding service')
        return np.vstack([self._vec(t) for t in texts])


class EmbeddingPipeline:
    """Batch, retry and cache embeddings by (model, content hash): unchanged chunks are never re-embedded."""

    def __init__(self, model, batch_size=32, max_retries=3):
        self.model, self.batch_size, self.max_retries = model, batch_size, max_retries
        self.cache = {}
        self.stats = {'embedded': 0, 'cache hits': 0, 'batches': 0, 'retries': 0}

    def run(self, chunks):
        todo = []
        for c in chunks:
            key = (self.model.name, content_hash(c['text']))
            if key in self.cache:
                self.stats['cache hits'] += 1
            else:
                todo.append((key, c['text']))
        for i in range(0, len(todo), self.batch_size):
            batch = todo[i:i + self.batch_size]
            for attempt in range(self.max_retries + 1):
                try:
                    vecs = self.model.embed_batch([t for _, t in batch])
                    break
                except ConnectionError:
                    self.stats['retries'] += 1
                    if attempt == self.max_retries:
                        raise
            self.stats['batches'] += 1
            for (key, _), v in zip(batch, vecs):
                self.cache[key] = v
                self.stats['embedded'] += 1
        return [self.cache[(self.model.name, content_hash(c['text']))] for c in chunks]


class VectorStore:
    """Vectors and metadata in sqlite; search loads a numpy matrix. Each row records the model that made it."""

    def __init__(self, path=':memory:'):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS chunks (id TEXT PRIMARY KEY, text TEXT, meta TEXT, model TEXT, '
                        'hash TEXT, dim INTEGER, vec BLOB)')
        self._matrix = None

    def upsert(self, chunks, vectors, model_name, dtype=np.float32):
        rows = [(c['id'], c['text'], json.dumps({k: c[k] for k in ('site', 'topic', 'equipment')}), model_name,
                 content_hash(c['text']), len(v), np.asarray(v, dtype=dtype).tobytes()) for c, v in zip(chunks, vectors)]
        self.db.executemany('INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?)', rows)
        self.db.commit()
        self._matrix = None

    def bytes_stored(self):
        return self.db.execute('SELECT sum(length(vec)) FROM chunks').fetchone()[0]

    def models(self):
        return [r[0] for r in self.db.execute('SELECT DISTINCT model FROM chunks ORDER BY model')]

    def _load(self, dtype):
        rows = self.db.execute('SELECT id, meta, model, vec FROM chunks ORDER BY id').fetchall()
        self.ids = [r[0] for r in rows]
        self.meta = [json.loads(r[1]) for r in rows]
        self.row_models = [r[2] for r in rows]
        self._matrix = np.vstack([np.frombuffer(r[3], dtype=dtype).astype(np.float32) for r in rows])

    def search(self, qvec, model_name, k=3, where=None, dtype=np.float32, check_model=True):
        if self._matrix is None:
            self._load(dtype)
        if check_model and set(self.row_models) != {model_name}:
            raise ValueError(f'index holds {sorted(set(self.row_models))}, query uses {model_name}')
        mask = np.ones(len(self.ids), dtype=bool)
        for key, val in (where or {}).items():
            mask &= np.array([m[key] == val for m in self.meta])
        scores = self._matrix @ qvec
        scores[~mask] = -np.inf
        order = np.argsort(-scores, kind='stable')[:k]
        return [(self.ids[i], float(scores[i])) for i in order if np.isfinite(scores[i])]


def queries(rows, n=60, seed=9):
    """Questions written differently from the chunk text, each with its gold chunk id. Like real users, they do
    not name their site: it comes from the user profile and is applied as a metadata filter."""
    r = random.Random(seed)
    forms = {
        'maintenance': 'how often do we inspect {e}',
        'alarm': '{e} high temperature alarm what to do',
        'startup': 'steps before starting {e}',
        'spares': 'how many seal kits for {e}',
        'calibration': 'calibration interval for {e} sensors',
    }
    picks = r.sample(rows, n)
    return [(forms[p['topic']].format(e=p['equipment'], s=p['site']), p['id'], p['site']) for p in picks]


def recall_at_k(store, model, qs, k=3, where_site=False, check_model=True):
    qv = model.embed_batch([q for q, _, _ in qs])
    hits = 0
    for (q, gold, site), v in zip(qs, qv):
        res = store.search(v, model.name, k, where={'site': site} if where_site else None, check_model=check_model)
        hits += gold in [i for i, _ in res]
    return hits / len(qs)
