"""Interview answer signals: detect what a strong senior, lead or principal data engineering answer contains.

A simple, transparent pattern checker for practice, not a hiring tool. It looks for evidence of clarifying
requirements, numbers, trade-offs, failure handling, quality, personal ownership, measured impact,
influence and strategy, and flags vague language. Sample answers are fictional.
"""
import re

SIGNALS = {
    'clarify':   r'\b(clarif\w*|assum\w*|requirements?|first asked|confirmed)\b',
    'numbers':   r'\b\d[\d,.]*\s?(tb|gb|mb|rows|events|per second|/s|ms|seconds|minutes|hours|days|%|k|m)\b',
    'tradeoff':  r'(trade-?offs?|instead of|rather than|at the cost of|versus|\bvs\b|chose .* over)',
    'failure':   r'\b(fail\w*|retr(y|ies)|idempoten\w*|backfill\w*|late data|duplicates?|recover\w*|rollback)\b',
    'quality':   r'\b(tests?|data quality|contracts?|validat\w*|reconcil\w*|expectations?)\b',
    'ownership': r'\bI (led|decided|owned|proposed|designed|wrote|chose|drove|built)\b',
    'impact':    r'\b(reduced|saved|cut|improved|raised|lowered)\b[^.]*\d',
    'influence': r'\b(mentor\w*|aligned|convinc\w*|stakeholders?|other teams?|standards?|review\w*)\b',
    'strategy':  r'\b(roadmap|platform|organi[sz]ation|multi-team|principles?|next (year|two years)|investment)\b',
}
LEVELS = [
    ('senior', ['clarify', 'numbers', 'tradeoff', 'failure', 'quality', 'ownership']),
    ('lead', ['impact', 'influence']),
    ('principal', ['strategy']),
]
VAGUE = r'\b(scalable|robust|seamless(ly)?|best practices?|cutting-edge|world-class|just|simply)\b'


def found(answer):
    return {name for name, pat in SIGNALS.items() if re.search(pat, answer, re.I if name != 'ownership' else 0)}


def level(answer):
    have = found(answer)
    reached, need = 'below senior', []
    for name, required in LEVELS:
        missing = [r for r in required if r not in have]
        if missing:
            need = missing
            break
        reached = name
    return reached, need


def vague_words(answer):
    return sorted({m.group(0).lower() for m in re.finditer(VAGUE, answer, re.I)})


def we_ratio(answer):
    we = len(re.findall(r'\bwe\b', answer, re.I))
    i = len(re.findall(r'\bI\b', answer))
    return we, i


QUESTION = 'Tell me about a data pipeline you designed that failed in production, and what you changed.'
ANSWERS = {
    'A': ('We built a scalable, robust pipeline using best practices. It failed once because of bad data, '
          'so we just fixed it and added monitoring. It has been seamless since.'),
    'B': ('I designed the daily orders pipeline: 40 GB a day from 12 sources into the lakehouse. I first confirmed the '
          'requirements: data by 7 am, no duplicates. It failed when a source re-sent a day and we loaded duplicates. '
          'I chose a merge on order id rather than append, at the cost of a slower write, made the load idempotent, '
          'and added a reconciliation test against source counts. Re-runs are now safe and duplicates are zero.'),
    'C': ('I designed the daily orders pipeline: 40 GB a day from 12 sources. I first confirmed the requirements with '
          'finance: data by 7 am, no duplicates. It failed when a source re-sent a day and we loaded duplicates into '
          'month-end revenue. I chose a merge on order id rather than append, at the cost of a slower write, made the '
          'load idempotent and added a reconciliation test. That reduced incident time from 6 hours to 20 minutes. '
          'I then wrote a standard for idempotent loads, reviewed it with the other teams and mentored two engineers '
          'to apply it.'),
    'D': ('I designed the daily orders pipeline: 40 GB a day from 12 sources. I first confirmed the requirements with '
          'finance: data by 7 am, no duplicates. It failed when a source re-sent a day and we loaded duplicates. '
          'I chose a merge on order id rather than append, at the cost of a slower write, made the load idempotent and '
          'added a reconciliation test. That reduced incident time from 6 hours to 20 minutes. I wrote a standard for '
          'idempotent loads and reviewed it with the other teams. Looking at the organisation, 30% of our incidents had '
          'the same cause, so I proposed a platform investment: a shared ingestion framework on the roadmap for next '
          'year, with principles every team signs up to.'),
}
