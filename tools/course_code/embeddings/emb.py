"""Embeddings from scratch for a data catalog (numpy and the standard library).

Fenwick Advisory (fictional) wants analysts to find tables by meaning, not exact words. Word vectors are learned from
a generated corpus with PPMI + SVD (a classic count-based method); documents are averaged word vectors. No external
model is downloaded. The same ideas apply to the neural embedding models providers offer.
"""
import math
import random
import re
import zlib
from collections import Counter

import numpy as np

SYNONYMS = [('customer', 'client'), ('revenue', 'sales'), ('order', 'purchase'), ('shipment', 'delivery'),
            ('employee', 'staff'), ('product', 'item')]
ATTRS = {'customer': ['segment', 'loyalty', 'signup', 'address'], 'revenue': ['amount', 'currency', 'margin', 'total'],
         'order': ['basket', 'checkout', 'quantity', 'line'], 'shipment': ['carrier', 'tracking', 'dispatched', 'parcel'],
         'employee': ['department', 'salary', 'manager', 'payroll'], 'product': ['category', 'price', 'sku', 'brand']}
ATTR_TEMPLATES = ['every {a} has a {x} and a {y}', 'the {x} of the {a} is updated daily', '{a} {x} and {a} {y} are reported',
                  'filter {a} rows where {x} is missing']
TEMPLATES = ['the {a} table stores one row per {a}', 'each {a} has an id and a created date',
             'we join {a} data to the warehouse every night', 'the {a} record links to the {b} record',
             'analysts count {a} rows by region and month', 'a {a} belongs to exactly one {b}',
             'the {a} feed arrives from the source system', 'dashboards show {a} totals for the quarter']


def corpus(n=4000, seed=11):
    """Each synonym pair is used interchangeably, so the two words end up in the same contexts."""
    rng = random.Random(seed)
    lines = []
    for _ in range(n):
        a, b = rng.sample(SYNONYMS, 2)
        if rng.random() < 0.6:                                            # concept-specific contexts
            x, y = rng.sample(ATTRS[a[0]], 2)
            lines.append(rng.choice(ATTR_TEMPLATES).format(a=rng.choice(a), x=x, y=y))
        else:                                                             # generic contexts shared by all concepts
            lines.append(rng.choice(TEMPLATES).format(a=rng.choice(a), b=rng.choice(b)))
    return lines


def tokens(text):
    return re.findall(r'[a-z0-9]+', text.lower())


def word_vectors(lines, window=2, dim=16):
    vocab = sorted({t for l in lines for t in tokens(l)})
    idx = {w: i for i, w in enumerate(vocab)}
    C = np.zeros((len(vocab), len(vocab)))
    for l in lines:
        ts = tokens(l)
        for i, w in enumerate(ts):
            for j in range(max(0, i - window), min(len(ts), i + window + 1)):
                if i != j:
                    C[idx[w], idx[ts[j]]] += 1
    total = C.sum()
    pw = C.sum(axis=1, keepdims=True) / total
    pc = C.sum(axis=0, keepdims=True) / total
    with np.errstate(divide='ignore'):
        pmi = np.log((C / total) / (pw @ pc))
    ppmi = np.maximum(pmi, 0)                                         # positive PMI: keep informative pairs only
    U, S, _ = np.linalg.svd(ppmi)
    vecs = U[:, :dim] * np.sqrt(S[:dim])
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    return idx, vecs


def nearest(word, idx, vecs, k=3):
    v = vecs[idx[word]]
    sims = vecs @ v
    order = [i for i in np.argsort(-sims) if i != idx[word]][:k]
    inv = {i: w for w, i in idx.items()}
    return [(inv[i], round(float(sims[i]), 2)) for i in order]


STOP = {'the', 'a', 'an', 'and', 'of', 'with', 'per', 'by', 'from', 'which', 'has', 'is', 'was', 'each', 'when',
        'their', 'list', 'one', 'row', 'rows', 'table', 'made', 'records', 'data', 'lines', 'events', 'master'}


def content_words(text, idx):
    out = []
    for t in tokens(text):
        if t in STOP:
            continue
        if t not in idx:
            for singular in (t[:-1], t[:-2], t[:-3] + 'y'):                 # items -> item, categories -> category
                if singular in idx:
                    t = singular
                    break
        if t in idx:
            out.append(t)
    return out


def embed(text, idx, vecs):
    ids = [idx[t] for t in content_words(text, idx)]
    if not ids:
        return np.zeros(vecs.shape[1])
    v = vecs[ids].mean(axis=0)
    return v / (np.linalg.norm(v) + 1e-12)


CATALOG = {
    'sales.fct_orders': 'customer order lines with revenue per product',
    'crm.dim_customer': 'one row per customer with region and segment',
    'hr.dim_employee': 'employee master data with department',
    'ops.fct_shipments': 'shipment events from the carrier with delivery dates',
    'pim.dim_product': 'product catalogue with category and price',
    'fin.fct_invoices': 'invoice headers and payment status',
}
QUERIES = [('which table has client purchases', 'sales.fct_orders'),
           ('staff records by department', 'hr.dim_employee'),
           ('when was each delivery made', 'ops.fct_shipments'),
           ('list of items and categories', 'pim.dim_product'),
           ('clients and their segment', 'crm.dim_customer'),
           ('sales by item', 'sales.fct_orders'),
           ('unpaid invoice status', 'fin.fct_invoices'),
           ('invoice 88231', 'fin.fct_invoices')]


def keyword_scores(query, docs):
    """Very small BM25-style score: shared words, rarer words count more."""
    n = len(docs)
    words = {name: set(tokens(text)) | set(tokens(name.replace('_', ' ').replace('.', ' '))) for name, text in docs.items()}
    df = Counter(t for ws in words.values() for t in ws)
    out = {}
    for name in docs:
        out[name] = sum(math.log(1 + n / df[t]) for t in set(tokens(query)) if t in words[name])
    return out


def vector_scores(query, docs, idx, vecs):
    q = embed(query, idx, vecs)
    return {name: float(embed(text, idx, vecs) @ q) for name, text in docs.items()}


def hybrid_scores(query, docs, idx, vecs, alpha=0.5):
    k, v = keyword_scores(query, docs), vector_scores(query, docs, idx, vecs)
    kmax = max(k.values()) or 1.0
    return {n: alpha * k[n] / kmax + (1 - alpha) * max(v[n], 0) for n in docs}


def top1(scores):
    """Best match, or None when nothing scored above zero (for vectors: no known words in the query)."""
    best = max(sorted(scores), key=lambda n: scores[n])
    return best if scores[best] > 1e-9 else None


# ---------- column-name matching with character trigrams ----------
def trigram_vector(name, dim=256):
    s = '#' + name.lower().replace('_', '#') + '#'
    v = np.zeros(dim)
    for i in range(len(s) - 2):
        v[zlib.crc32(s[i:i + 3].encode()) % dim] += 1                  # hashing trick: fixed size, no vocabulary
    return v / (np.linalg.norm(v) + 1e-12)


def match_columns(left, right, threshold=0.35):
    pairs = []
    for a in left:
        sims = {b: float(trigram_vector(a) @ trigram_vector(b)) for b in right}
        best = max(sorted(sims), key=lambda b: sims[b])
        pairs.append((a, best if sims[best] >= threshold else None, round(sims[best], 2)))
    return pairs


# ---------- storage: float32 against int8 ----------
def quantize(V):
    scale = np.abs(V).max(axis=1, keepdims=True) / 127
    return np.round(V / scale).astype(np.int8), scale


def dequantize(Q, scale):
    return Q.astype(np.float32) * scale
