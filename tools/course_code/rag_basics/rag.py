"""A minimal retrieval-augmented generation (RAG) pipeline with numpy.

Corvane Engineering (fictional) runs water treatment plants. Its knowledge base holds runbooks, equipment manuals,
architecture documents and policies. The pipeline: split documents into chunks, embed them (TF-IDF vectors stand in
for a learned embedding model), retrieve the closest chunks for a question, and answer from those chunks only,
with citations. The 'generator' is extractive (it picks the best sentence) so the lab needs no model or API.
"""
import math
import re
from collections import Counter

import numpy as np

DOCS = [
    ('rb-pump-trip', 'runbook', 'Runbook: pump P-101 trip',
     'If pump P-101 trips, check the motor overload relay first. Reset the relay only after the motor has cooled for 15 minutes. '
     'If it trips again within an hour, switch to standby pump P-102 and raise a priority 2 maintenance ticket.'),
    ('rb-chlorine-alarm', 'runbook', 'Runbook: low chlorine alarm',
     'The low chlorine alarm fires when free chlorine falls below 0.5 mg/L at the outlet. '
     'Check the dosing pump stroke rate and the hypochlorite tank level. Call the shift chemist if the reading stays low for 10 minutes.'),
    ('rb-scada-failover', 'runbook', 'Runbook: SCADA server failover',
     'The primary SCADA server replicates to the standby every 30 seconds. To fail over, promote the standby from the operator console '
     'and confirm the historian reconnects. Expect up to 30 seconds of missing trend data.'),
    ('man-p101', 'manual', 'Manual: pump P-101',
     'P-101 is a 75 kW centrifugal pump rated at 220 cubic metres per hour. The bearings of P-101 are greased every 2,000 running hours '
     'with lithium grease. The motor overload relay is set to 140 amps.'),
    ('man-uv', 'manual', 'Manual: UV disinfection unit',
     'UV lamps are replaced every 9,000 hours or when intensity drops below 70 percent. Wear UV-rated glasses when opening the chamber.'),
    ('arch-historian', 'architecture', 'Architecture: plant data historian',
     'Sensor readings flow from PLCs to SCADA, then to the historian every 5 seconds. The historian keeps raw data for 2 years '
     'and hourly aggregates for 10 years. Analysts query aggregates through the reporting warehouse, refreshed nightly at 02:00.'),
    ('arch-remote-access', 'architecture', 'Architecture: remote access',
     'Vendors connect to plant systems only through the jump host in the DMZ with multi-factor authentication. '
     'Sessions are recorded and expire after 4 hours.'),
    ('arch-warehouse', 'architecture', 'Architecture: reporting warehouse',
     'The warehouse loads historian aggregates, maintenance tickets and lab results nightly. '
     'Dashboards for regulators are built on the compliance mart.'),
    ('pol-incident', 'policy', 'Policy: incident priority',
     'Priority 1 means loss of treatment or a safety risk. The duty manager must be called within 15 minutes. '
     'Priority 2 means degraded equipment with a working standby and is handled within one working day.'),
    ('rb-p101-vibration', 'runbook', 'Runbook: pump P-101 high vibration',
     'If vibration on P-101 exceeds 7 mm/s, reduce flow to 150 cubic metres per hour and inspect the coupling alignment. '
     'Record the bearing condition in the ticket.'),
    ('man-dosing', 'manual', 'Manual: chlorine dosing pump',
     'The dosing pump stroke rate is set between 20 and 80 percent. Calibrate the dosing pump monthly using the drawdown cylinder.'),
    ('rb-historian-gap', 'runbook', 'Runbook: gaps in historian data',
     'Check the SCADA to historian link and the store-and-forward buffer, which holds 72 hours of readings.'),
]

QUESTIONS = [   # question, document that holds the answer, text the answer must contain
    ('Which pump do we switch to if P-101 trips again?', 'rb-pump-trip', 'standby pump P-102'),
    ('How long must the motor cool before the overload relay is reset?', 'rb-pump-trip', '15 minutes'),
    ('At what free chlorine level does the low chlorine alarm fire?', 'rb-chlorine-alarm', '0.5 mg/L'),
    ('How often are the P-101 bearings greased?', 'man-p101', '2,000 running hours'),
    ('When are UV lamps replaced?', 'man-uv', '9,000 hours'),
    ('How long does the historian keep raw data?', 'arch-historian', '2 years'),
    ('How do vendors connect to plant systems?', 'arch-remote-access', 'jump host'),
    ('How much trend data is missing after a SCADA failover?', 'rb-scada-failover', '30 seconds of missing'),
    ('Within how many minutes must the duty manager be called for a priority 1 incident?', 'pol-incident', 'within 15 minutes'),
    ('How many hours of readings does the store-and-forward buffer hold?', 'rb-historian-gap', '72 hours'),
]
OUT_OF_SCOPE = ['What was the plant electricity cost last year?', 'Who won the regional football league?']

STOP = set('a an the is are do does did i to of for in on at by be what which who how when if it its and or with '
           'must should after before again within many much long often there their from this that as only into we'.split())


def stem(w):
    for suffix in ('ed', 's'):
        if w.endswith(suffix) and len(w) > len(suffix) + 3 and w[0].isalpha():
            return w[:-len(suffix)]
    return w


def words(text):
    return [stem(w) for w in re.findall(r'[a-z0-9][a-z0-9.,/-]*[a-z0-9]|[a-z0-9]', text.lower()) if w not in STOP]


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.;])\s+', text) if s.strip()]


def n_tokens(text):
    return round(len(text.split()) * 1.3)              # rough rule of thumb for English text


def chunk(docs):
    """One chunk per document here; chapter 2 compares chunking strategies."""
    return [{'id': f'{d}#1', 'doc': d, 'kind': k, 'title': t, 'body': body, 'text': f'{t}. {body}'} for d, k, t, body in docs]


class Index:
    """TF-IDF vectors normalised to unit length: cosine similarity is a dot product."""

    def __init__(self, chunks):
        self.chunks = chunks
        toks = [words(c['text']) for c in chunks]
        self.vocab = sorted({w for t in toks for w in t})
        self.pos = {w: i for i, w in enumerate(self.vocab)}
        df = Counter(w for t in toks for w in set(t))
        n = len(chunks)
        self.idf = np.array([math.log((1 + n) / (1 + df[w])) + 1 for w in self.vocab])
        self.matrix = np.vstack([self.embed_tokens(t) for t in toks])

    def weight(self, w):
        """Rarity of a word; a word the knowledge base never uses counts as rarest of all."""
        return float(self.idf[self.pos[w]]) if w in self.pos else float(self.idf.max())

    def embed_tokens(self, toks):
        v = np.zeros(len(self.vocab))
        for w, c in Counter(toks).items():
            if w in self.pos:
                v[self.pos[w]] = c
        v *= self.idf
        norm = np.linalg.norm(v)
        return v / norm if norm else v

    def search(self, question, k=3):
        scores = self.matrix @ self.embed_tokens(words(question))
        order = np.argsort(-scores, kind='stable')[:k]
        return [(float(scores[i]), self.chunks[i]) for i in order]


def answer(question, passages, weight=None, min_score=0.3, min_coverage=0.4):
    """Extractive stand-in for a generator: best-matching sentence from the passages, with a citation, or abstain.
    Overlap is weighted by word rarity (weight), so 'reset' counts more than 'pump'. It abstains when retrieval
    is weak or when no sentence covers enough of the question."""
    if not passages or passages[0][0] < min_score:
        return {'text': None, 'citation': None}
    weight = weight or (lambda w: 1.0)
    q = set(words(question))
    best = None
    for rank, (score, c) in enumerate(passages):
        for s in sentences(c['body']):          # titles help retrieval but are not answers
            overlap = round(sum(weight(w) for w in q & set(words(s))), 6)
            key = (overlap, score, -rank)
            if best is None or key > best[0]:
                best = (key, s, c['id'])
    total = sum(weight(w) for w in q) or 1.0
    if best is None or best[0][0] / total < min_coverage:
        return {'text': None, 'citation': None}
    return {'text': best[1], 'citation': best[2]}


def run(questions, index, k):
    rows = []
    for q, gold, expected in questions:
        passages = index.search(q, k)
        a = answer(q, passages, index.weight)
        rows.append({'q': q, 'gold': gold, 'hit': any(c['doc'] == gold for _, c in passages),
                     'correct': a['text'] is not None and expected in a['text'], 'answer': a,
                     'context_tokens': sum(n_tokens(c['text']) for _, c in passages)})
    return rows


def count_by_metadata(docs, kind, term):
    """Aggregation questions belong to a query over metadata, not to top-k retrieval."""
    return sorted(d for d, k, t, body in docs if k == kind and term in f'{t} {body}')


def route(question):
    """Not every question is a retrieval question."""
    q = question.lower()
    if re.search(r'\bhow many (runbooks|manuals|documents)\b|\bcount\b', q):
        return 'metadata query'
    if re.search(r'\bright now\b|\bcurrent(ly)?\b|\blatest reading\b', q):
        return 'live system tool'
    return 'retrieval'
