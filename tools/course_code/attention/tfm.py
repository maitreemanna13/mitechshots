"""Tokens, attention and context windows, built from scratch (numpy and the standard library).

Fenwick Advisory (fictional) wants to know what an LLM really "sees" and what it costs. A byte-level BPE tokenizer is
trained on generated data-engineering text; attention is computed by hand; context budgets are planned in tokens.
Model sizes used for memory estimates are illustrative, not any vendor's real model.
"""
import json
import random
from collections import Counter

import numpy as np


# ---------- 1. byte-level BPE tokenizer ----------
def corpus(seed=3, n=600):
    rng = random.Random(seed)
    tables, cols = ['orders', 'payments', 'customers', 'shipments'], ['order_id', 'amount', 'region', 'status',
                                                                         'created_at', 'customer_id']
    lines = []
    for _ in range(n):
        t, c1, c2 = rng.choice(tables), rng.choice(cols), rng.choice(cols)
        lines.append(rng.choice([
            'select %s, sum(%s) from %s group by %s;' % (c1, c2, t, c1),
            'the pipeline loads %s into the silver layer every hour.' % t,
            'column %s in table %s is the primary key for the %s data.' % (c1, t, t),
            'the job failed because the %s file for %s arrived late.' % (t, c2),
            'join %s and customers on customer_id where status = \'active\';' % t,
        ]))
    return lines


def train_bpe(texts, merges=300):
    """Start from UTF-8 bytes; repeatedly merge the most frequent adjacent pair into a new token."""
    words = Counter()
    for t in texts:
        for w in t.split(' '):
            words[tuple(bytes(' ' + w, 'utf-8'))] += 1          # leading space is part of the token, as in GPT-style BPE
    vocab = {i: bytes([i]) for i in range(256)}
    rules = []
    for _ in range(merges):
        pairs = Counter()
        for w, n in words.items():
            for a, b in zip(w, w[1:]):
                pairs[(a, b)] += n
        if not pairs:
            break
        (a, b), _ = max(pairs.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))
        new = len(vocab)
        vocab[new] = vocab[a] + vocab[b]
        rules.append((a, b, new))
        merged = Counter()
        for w, n in words.items():
            out, i = [], 0
            while i < len(w):
                if i + 1 < len(w) and (w[i], w[i + 1]) == (a, b):
                    out.append(new)
                    i += 2
                else:
                    out.append(w[i])
                    i += 1
            merged[tuple(out)] += n
        words = merged
    return vocab, rules


def encode(text, rules):
    ids = []
    for w in text.split(' '):
        seq = list(bytes(' ' + w, 'utf-8'))
        for a, b, new in rules:
            i, out = 0, []
            while i < len(seq):
                if i + 1 < len(seq) and seq[i] == a and seq[i + 1] == b:
                    out.append(new)
                    i += 2
                else:
                    out.append(seq[i])
                    i += 1
            seq = out
        ids.extend(seq)
    return ids


def decode(ids, vocab):
    return b''.join(vocab[i] for i in ids).decode('utf-8', errors='replace')[1:]


def as_json(rows):
    return json.dumps(rows, separators=(', ', ': '))


def as_csv(rows):
    keys = list(rows[0])
    return '\n'.join([','.join(keys)] + [','.join(str(r[k]) for k in keys) for r in rows])


# ---------- 2. attention ----------
def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)


def attention(Q, K, V, causal=False):
    """Scaled dot-product attention: softmax(Q K^T / sqrt(d)) V."""
    d = Q.shape[-1]
    scores = Q @ K.T / np.sqrt(d)
    if causal:
        scores = scores + np.triu(np.full(scores.shape, -1e9), k=1)    # a token may not look at later tokens
    weights = softmax(scores)
    return weights @ V, weights


def toy_sentence():
    """Hand-made 4-d vectors so the attention pattern is readable: dims = [job-ness, data-ness, event-ness, pronoun]."""
    words = ['the', 'job', 'read', 'orders', 'then', 'it', 'failed']
    E = np.array([[0, 0, 0, 0], [3, 0, 1, 0], [0, 1, 2, 0], [0, 3, 0, 0], [0, 0, 1, 0], [0, 0, 0, 3],
                  [1, 0, 2, 0]], dtype=float)
    Wq = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], dtype=float)     # row 4: a pronoun asks for job-ness
    Wk = np.eye(4)
    return words, E @ Wq, E @ Wk, E


def saturation(d, seed=0):
    rng = np.random.default_rng(seed)
    q, K = rng.normal(size=d), rng.normal(size=(8, d))
    raw = softmax(K @ q)
    scaled = softmax(K @ q / np.sqrt(d))
    return round(float(raw.max()), 3), round(float(scaled.max()), 3)


def positional(n, d):
    pos, i = np.arange(n)[:, None], np.arange(d)[None, :]
    angle = pos / np.power(10000, (2 * (i // 2)) / d)
    return np.where(i % 2 == 0, np.sin(angle), np.cos(angle))


# ---------- 3. context windows ----------
def fit_budget(items, budget, count):
    """Greedy: keep whole items in order until the token budget is used; report what was dropped."""
    kept, used = [], 0
    for name, text in items:
        n = count(text)
        if used + n <= budget:
            kept.append(name)
            used += n
    return kept, used


def kv_cache_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * tokens * bytes_per_value      # keys and values, per layer
