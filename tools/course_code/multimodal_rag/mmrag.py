"""Multimodal RAG with the Python standard library: tables, diagrams and scanned pages, indexed two ways.

Corvane Engineering (fictional) keeps equipment specification tables, piping diagrams (images) and scanned work
orders. A naive pipeline extracts plain text only: tables become a soup of cells, images contribute nothing but a
file name, and scans arrive with OCR errors. A structure-aware pipeline serialises each table row with its headers,
describes each image with a vision model (simulated here by a captioner that sometimes misses small labels), and
normalises OCR confusions in identifiers. The same retriever and the same strict reader run on both.
"""
import math
import random
import re
from collections import Counter

COLUMNS = [('max pressure', 'bar'), ('flow', 'm3/h'), ('power', 'kW'), ('service interval', 'h')]
OCR_CONFUSIONS = {'0': 'O', '1': 'l', '5': 'S', '8': 'B'}
OCR_FIX = {'O': '0', 'o': '0', 'l': '1', 'I': '1', 'S': '5', 'B': '8'}


def specs(seed=2, n=24):
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        rows.append({'id': f'P-{201 + i}', 'max pressure': rnd.choice([4, 6, 8, 10, 12, 16]),
                     'flow': rnd.randrange(60, 400, 10), 'power': rnd.choice([7, 11, 15, 22, 30, 45, 55, 75]),
                     'service interval': rnd.choice([1000, 2000, 4000, 8000])})
    return rows


def diagrams(seed=3, n=30):
    """Piping diagrams: each shows one valve, the pump it isolates and a feature such as a bypass."""
    rnd = random.Random(seed)
    feats = ['bypass', 'non-return valve', 'pressure relief', 'flow meter', 'drain point', 'strainer']
    out = []
    for i in range(n):
        out.append(dict(id=f'fig-{i + 1:02d}', file=f'drawings/fig-{i + 1:02d}.png', valve=f'V-{301 + i}',
                        pump=f'P-{201 + rnd.randrange(24)}', feature=rnd.choice(feats), small=rnd.random() < 0.25))
    return out


def work_orders(seed=4, n=30):
    rnd = random.Random(seed)
    tasks = ['replaced mechanical seal', 'realigned coupling', 'changed bearing', 'cleaned strainer', 'recalibrated flow meter']
    return [dict(id=f'WO-{1000 + rnd.randrange(9000)}', pump=f'P-{201 + rnd.randrange(24)}', task=rnd.choice(tasks),
                 tech=rnd.choice(['Okafor', 'Lindqvist', 'Mehta', 'Romero'])) for _ in range(n)]


def ocr(text, rnd, rate=0.35):
    """Scanned page to text: digits in identifiers are misread as look-alike letters at the given rate."""
    def mangle(m):
        return ''.join(OCR_CONFUSIONS.get(c, c) if c in OCR_CONFUSIONS and rnd.random() < rate else c for c in m.group(0))
    return re.sub(r'[A-Z]{1,2}-\d+', mangle, text)


def fix_ocr(text):
    """Normalise look-alike characters inside identifier-shaped tokens only (prefix, dash, then 3-4 characters)."""
    def fix(m):
        return m.group(1) + '-' + ''.join(OCR_FIX.get(c, c) for c in m.group(2))
    return re.sub(r'\b([A-Z]{1,2})-([0-9OolISB]{3,4})\b', fix, text)


def caption(d, rnd):
    """Vision-model stand-in: names the valve, the pump and the feature, but misses small labels 60% of the time."""
    parts = [f"Piping diagram showing valve {d['valve']} isolating pump {d['pump']}"]
    if not (d['small'] and rnd.random() < 0.6):
        parts.append(f"with a {d['feature']}")
    return ' '.join(parts) + '.'


def build(pipeline, seed=9, ocr_rate=0.35):
    """Chunks for one pipeline: 'naive' (plain text extraction) or 'structured' (structure-aware)."""
    rnd = random.Random(seed)
    rows, figs, wos = specs(), diagrams(), work_orders()
    chunks = []
    if pipeline == 'naive':
        for k in range(0, len(rows), 6):                         # the cell soup, cut into page-sized pieces
            part = ' '.join(f"{r['id']} " + ' '.join(str(r[c]) for c, _ in COLUMNS) for r in rows[k:k + 6])
            chunks.append(dict(id=f'spec-page-{k // 6 + 1}', kind='table', text='Pump specification ' + part))
        for d in figs:
            chunks.append(dict(id=d['id'], kind='image', text=f"[image {d['file']}]"))
    else:
        for r in rows:
            text = f"Pump {r['id']} specification: " + ', '.join(f'{c} {r[c]} {u}' for c, u in COLUMNS) + '.'
            chunks.append(dict(id=f"spec-{r['id']}", kind='table', text=text))
        for d in figs:
            chunks.append(dict(id=d['id'], kind='image', text=caption(d, rnd), source=d['file']))
    for w in wos:
        page = f"Work order {w['id']}: technician {w['tech']} {w['task']} on pump {w['pump']}."
        text = ocr(page, rnd, ocr_rate)
        if pipeline == 'structured':
            text = fix_ocr(text)
        chunks.append(dict(id=w['id'], kind='scan', text=text))
    return chunks


def tokens(text):
    return re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', text.lower())


STOP = {'what', 'is', 'the', 'of', 'which', 'a', 'on', 'for', 'show', 'shows', 'did', 'who', 'with', 'pump', 'does'}


class Retriever:
    """Keyword retrieval with IDF weights, the same for both pipelines."""

    def __init__(self, chunks):
        self.chunks = chunks
        self.toks = [set(tokens(c['text'])) for c in chunks]
        df = Counter(t for ts in self.toks for t in ts)
        self.idf = {t: math.log(len(chunks) / f) + 0.1 for t, f in df.items()}

    def search(self, question, k=3):
        q = [t for t in tokens(question) if t not in STOP]
        scored = [(sum(self.idf.get(t, 0) for t in q if t in ts), i) for i, ts in enumerate(self.toks)]
        scored.sort(key=lambda t: (-t[0], t[1]))
        return [self.chunks[i] for s, i in scored[:k] if s > 0]


def questions():
    rows, figs, wos = specs(), diagrams(), work_orders()
    qs = []
    for r in rows[:12]:
        col, unit = COLUMNS[len(qs) % 4]
        qs.append(dict(kind='table', text=f"What is the {col} of pump {r['id']}?", key=(r['id'], col), answer=f'{r[col]} {unit}'))
    for d in figs[:12]:
        qs.append(dict(kind='image', text=f"Which drawing shows the {d['feature']} at valve {d['valve']}?", answer=d['id']))
    for w in wos[:12]:
        qs.append(dict(kind='scan', text=f"Who did work order {w['id']}?", key=w['id'], answer=w['tech']))
    return qs


def read(question, chunks):
    """A strict reader: answers only when the retrieved text states the fact unambiguously, else None."""
    if question['kind'] == 'table':
        pid, col = question['key']
        for c in chunks:
            m = re.search(rf'{re.escape(pid)} specification:.*?{col} (\d+) (\S+?)[,.]', c['text'])
            if m:
                return f'{m.group(1)} {m.group(2)}'
        return None
    if question['kind'] == 'image':
        want = re.search(r'the (.+) at valve (V-\d+)', question['text'])
        for c in chunks:
            if c['kind'] == 'image' and want.group(2) in c['text'] and want.group(1) in c['text']:
                return c['id']
        return None
    for c in chunks:
        m = re.search(rf'Work order {re.escape(question["key"])}: technician (\w+)', c['text'])
        if m:
            return m.group(1)
    return None


def evaluate(pipeline, k=3, ocr_rate=0.35):
    chunks = build(pipeline, ocr_rate=ocr_rate)
    r = Retriever(chunks)
    out = {}
    for q in questions():
        got = r.search(q['text'], k)
        ans = read(q, got)
        context = sum(len(c['text']) for c in got)
        out.setdefault(q['kind'], []).append((ans == q['answer'], ans is None, context))
    return out, chunks
