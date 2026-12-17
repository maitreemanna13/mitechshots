"""Rules, machine learning, deep learning and generative models on one data-engineering task.

Task: Fenwick Advisory (fictional) triages pipeline failure messages into four causes. numpy and the standard library
only; all messages are generated from templates. Small models, fixed seeds, so results repeat exactly.
"""
import random
from collections import Counter, defaultdict

import numpy as np

CLASSES = ['schema', 'network', 'memory', 'permission']
TEMPLATES = {
    'schema': ['column {col} not found in table {tbl}', 'cannot cast {col} from string to int',
               'unexpected field {col} in file {f}', 'schema mismatch on {tbl} column {col}',
               'null value in non nullable column {col}'],
    'network': ['connection reset by peer while reading {f}', 'timeout after 30s connecting to {host}',
                'could not resolve host {host}', 'read timed out from {host} on file {f}',
                'connection refused by {host}'],
    'memory': ['executor lost java heap space on {tbl}', 'container killed for exceeding memory limits',
               'out of memory while shuffling {tbl}', 'gc overhead limit exceeded reading {f}',
               'spill to disk failed on {tbl} executor lost'],
    'permission': ['access denied reading {f}', 'user lacks select on table {tbl}',
                   'forbidden 403 from {host}', 'permission denied for {tbl} column {col}',
                   'token expired access denied to {host}'],
}
FILL = {'col': ['order_id', 'amount', 'region', 'event_ts', 'customer_id'],
        'tbl': ['orders', 'payments', 'events', 'customers'],
        'f': ['orders_0412.csv', 'events_17.json', 'pay_09.parquet'],
        'host': ['api.partner.example', 'db01.internal', 'sftp.vendor.example']}


def make_data(n, seed):
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        label = rng.choice(CLASSES)
        text = rng.choice(TEMPLATES[label])
        text = text.format(**{k: rng.choice(v) for k, v in FILL.items()})
        rows.append((text, label))
    return rows


# ---------- 1. rules: a person writes them ----------
RULES = [('schema', ['column', 'schema', 'cast']), ('network', ['timeout', 'connection', 'host']),
         ('memory', ['memory', 'heap']), ('permission', ['denied', 'permission'])]


def rule_predict(text):
    for label, words in RULES:                     # first matching rule wins
        if any(w in text for w in words):
            return label
    return 'unknown'


# ---------- 2. machine learning: weights learned from labelled examples ----------
def tokens(text):
    return text.lower().split()


class Vocab:
    def __init__(self, texts, min_count=1):
        counts = Counter(t for x in texts for t in tokens(x))
        self.index = {w: i for i, w in enumerate(sorted(w for w, c in counts.items() if c >= min_count))}

    def bag(self, texts):
        X = np.zeros((len(texts), len(self.index)))
        for r, x in enumerate(texts):
            for t in tokens(x):
                if t in self.index:
                    X[r, self.index[t]] = 1.0
        return X


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def one_hot(labels):
    Y = np.zeros((len(labels), len(CLASSES)))
    for i, l in enumerate(labels):
        Y[i, CLASSES.index(l)] = 1
    return Y


def train_logreg(X, Y, epochs=300, lr=0.5, seed=0):
    rng = np.random.default_rng(seed)
    W = rng.normal(0, 0.01, (X.shape[1], Y.shape[1]))
    b = np.zeros(Y.shape[1])
    for _ in range(epochs):
        P = softmax(X @ W + b)
        W -= lr * X.T @ (P - Y) / len(X)
        b -= lr * (P - Y).mean(axis=0)
    return W, b


# ---------- 3. deep learning: a hidden layer learns its own features ----------
def train_mlp(X, Y, hidden=16, epochs=400, lr=0.5, seed=0):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(0, 0.3, (X.shape[1], hidden))
    b1 = np.zeros(hidden)
    W2 = rng.normal(0, 0.3, (hidden, Y.shape[1]))
    b2 = np.zeros(Y.shape[1])
    for _ in range(epochs):
        H = np.maximum(0, X @ W1 + b1)                # ReLU
        P = softmax(H @ W2 + b2)
        dZ2 = (P - Y) / len(X)
        dH = dZ2 @ W2.T * (H > 0)
        W2 -= lr * H.T @ dZ2
        b2 -= lr * dZ2.sum(axis=0)
        W1 -= lr * X.T @ dH
        b1 -= lr * dH.sum(axis=0)
    return W1, b1, W2, b2


def mlp_predict(params, X):
    W1, b1, W2, b2 = params
    return softmax(np.maximum(0, X @ W1 + b1) @ W2 + b2)


def accuracy(pred, gold):
    return round(sum(p == g for p, g in zip(pred, gold)) / len(gold), 3)


# ---------- 4. generative: predict the next word, then sample ----------
class Bigram:
    """The smallest language model: P(next word | previous word), counted from text."""

    def __init__(self, texts):
        self.counts = defaultdict(Counter)
        for x in texts:
            words = ['<s>'] + tokens(x) + ['</s>']
            for a, b in zip(words, words[1:]):
                self.counts[a][b] += 1

    def next_probs(self, word):
        c = self.counts[word]
        total = sum(c.values())
        return {w: n / total for w, n in c.most_common()}

    def generate(self, rng, temperature=1.0, start='<s>', max_words=14):
        words, w = [], start
        for _ in range(max_words):
            probs = self.next_probs(w)
            options = list(probs)
            weights = np.array([probs[o] for o in options]) ** (1 / temperature)
            w = rng.choices(options, weights=list(weights / weights.sum()))[0]
            if w == '</s>':
                break
            words.append(w)
        return ' '.join(words)


# Messages worded differently from anything in training: how do the approaches cope with new phrasing?
UNSEEN = [
    ('type mismatch for amount expected decimal', 'schema'),
    ('missing required attribute region in payload', 'schema'),
    ('socket closed unexpectedly by api.partner.example', 'network'),
    ('dns lookup failed for db01.internal', 'network'),
    ('oom killer terminated the driver', 'memory'),
    ('task failed java heap space on payments', 'memory'),
    ('insufficient privileges on orders', 'permission'),
    ('401 unauthorized from sftp.vendor.example', 'permission'),
    ('host db01.internal denied the login', 'permission'),
    ('cannot cast region to int column region', 'schema'),
]


def n_params(*arrays):
    return int(sum(a.size for a in arrays))
