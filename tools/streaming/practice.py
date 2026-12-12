"""Question layouts for Phase 8 (brief section 14): multiple choice, open questions and interview questions.

Question data is a plain tuple, so a set reads like a list of questions:
  M(level, kind, question, [(option, correct, why), ...], production note, link)
  O(level, kind, question, answer, production note, link)
COUNTS collects what was really rendered, for the learning map and the tracker.
"""
from collections import Counter, defaultdict
from ui import *

V = '13 December 2026'
KAF = 'Streaming%20Kafka%20Kinesis%20Reference.html'
KIN = 'AWS%20Kinesis%20Reference.html'
PYF = 'PyFlink%20Reference.html'
ARC = 'Streaming%20Architecture%20Reference.html'
TRO = 'Streaming%20Troubleshooting%20Reference.html'
GREEN, RED = '#3d6b35', '#9a3412'
COUNTS = defaultdict(Counter)              # section id -> Counter of levels
KINDS = Counter()                          # question format -> number


def M(lvl, kind, question, options, prod, link):
    return dict(lvl=lvl, kind=kind, q=question, options=options, prod=prod, link=link)


def O(lvl, kind, question, answer, prod, link):
    return dict(lvl=lvl, kind=kind, q=question, answer=answer, prod=prod, link=link)


def _more(q):
    label, url = q['link']
    return f'<strong>In production:</strong> {q["prod"]}<br><strong>Read more:</strong> <a href="{url}">{label}</a>'


def _render(n, q, sid):
    if isinstance(q, tuple):               # a question from an earlier phase: (level, kind, question, answer)
        COUNTS[sid][q[0]] += 1
        KINDS['open'] += 1
        return qa(n, *q)
    COUNTS[sid][q['lvl']] += 1
    if 'answer' in q:
        KINDS['open'] += 1
        return qa(n, q['lvl'], q['kind'], q['q'], q['answer'], _more(q))
    right = [chr(65 + i) for i, o in enumerate(q['options']) if o[1]]
    assert right and len(q['options']) >= 3, q['q']
    KINDS['multiple response' if len(right) > 1 else 'multiple choice'] += 1
    ask = '<ol type="A" style="margin: 10px 0 0; padding-left: 26px; line-height: 1.75;">' + ''.join(f'<li>{o[0]}</li>' for o in q['options']) + '</ol>'
    if len(right) > 1:
        ask = f' <em>Choose {["", "", "two", "three", "four"][len(right)]}.</em>' + ask
    rows = ''.join(f'<li style="margin: 4px 0;"><strong style="color: {GREEN if ok else RED};">{chr(65 + i)}: {"correct" if ok else "not correct"}.</strong> {why}</li>'
                   for i, (_, ok, why) in enumerate(q['options']))
    return qa(n, q['lvl'], q['kind'], q['q'] + ask,
              f'<strong>Answer: {" and ".join(right) if len(right) < 3 else ", ".join(right[:-1]) + " and " + right[-1]}.</strong>'
              f'<ul style="list-style: none; padding-left: 0; margin: 8px 0 0;">{rows}</ul>', _more(q))


def questions(sid, items, start=1):
    order = ['Beginner', 'Intermediate', 'Advanced', 'Architect']
    items = sorted(items, key=lambda q: order.index(q[0] if isinstance(q, tuple) else q['lvl']))      # stable
    return [_render(i, q, sid) for i, q in enumerate(items, start)]


def interview(sid, items):
    """(level, question, short answer, detail, (label, url)). The short answer is what you say first; the detail expands."""
    b = []
    for n, (lvl, q, short, detail, (label, url)) in enumerate(items, 1):
        COUNTS[sid][lvl] += 1
        KINDS['interview'] += 1
        b.append(f'<div style="border: 1px solid {BORDER}; border-radius: 14px; padding: 14px 18px; margin: 12px 0; background: #fffdf9;">'
                 f'<div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 6px;"><strong style="color: {RUST_DARK};">Q{n}</strong>{level(lvl)}</div>'
                 f'<div style="font-size: 16px; line-height: 1.6; font-weight: 700;">{q}</div>'
                 f'<div style="font-size: 15.5px; line-height: 1.7; margin-top: 6px;">{short}</div>'
                 f'<details style="margin-top: 8px;"><summary style="cursor: pointer; font-weight: 700; color: {RUST};">Go deeper</summary>'
                 f'<div style="font-size: 15px; line-height: 1.7; margin-top: 8px;">{detail}<div style="margin-top: 10px;"><strong>Read more:</strong> <a href="{url}">{label}</a></div></div></details></div>')
    return b


def s(page, anchor):
    return f'{page}#{anchor}'
