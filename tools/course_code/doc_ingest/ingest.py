"""Unstructured document ingestion: parse, clean, structure and chunk (standard library only).

Three Corvane Engineering (fictional) documents arrive in different shapes:
  a PDF manual, as text extracted page by page (headers, footers, hyphenation, a sentence split across pages, a table)
  an HTML runbook from the intranet (navigation, cookie banner, footer around the content)
  a Markdown architecture note (headings and a table)
Each is turned into structured elements (heading path, type, text), then chunked with four strategies, and the
strategies are compared on whether answers survive intact in a retrievable chunk.
"""
import math
import re
from collections import Counter
from html.parser import HTMLParser

PDF_PAGES = [
"""CORVANE ENGINEERING | FB-200 Filter Backwash Manual | Confidential
1 Overview
The FB-200 controls backwash for the six gravity filters at Eastbrook works. A filter is backwashed when headloss
reaches 2.1 metres, when turbidity after the filter exceeds 0.3 NTU, or after 72 hours in service, whichever
comes first.
2 Backwash sequence
The sequence drains the filter to 150 mm above the media, then starts the air scour. The air scour runs for
3 minutes at 55 cubic metres per hour per square metre of filter area. Combined air and water wash follows for
4 minutes. The final rinse uses water only at 30 cubic metres per hour per square metre until the waste
Page 1 of 3""",
"""CORVANE ENGINEERING | FB-200 Filter Backwash Manual | Confidential
water turbidity falls below 5 NTU, with a maximum rinse time of 10 minutes. Only one filter may be in back-
wash at a time, because the washwater tank holds enough for a single wash.
3 Alarm codes
Code    Meaning                                   Action
FB-03   Air blower failed to start                Switch to blower B and raise a ticket
FB-05   Washwater tank level low                  Wait for refill before the next wash
FB-07   Turbidity above 1 NTU after backwash      Repeat backwash and notify the shift chemist
Page 2 of 3""",
"""CORVANE ENGINEERING | FB-200 Filter Backwash Manual | Confidential
4 Maintenance
Inspect the air distribution laterals every 6 months. Replace the filter media when the effective size
drifts more than 15 percent from the design value, typically every 10 years.
Page 3 of 3""",
]

HTML_RUNBOOK = """<html><head><title>Runbook: filter high headloss</title><script>track()</script></head><body>
<nav><a href="/">Home</a> | <a href="/runbooks">Runbooks</a> | <a href="/manuals">Manuals</a> | <a href="/contact">Contact</a></nav>
<div class="cookie">We use cookies to improve this site. Accept all cookies?</div>
<main>
<h1>Runbook: filter high headloss</h1>
<p>Use this runbook when a filter reaches high headloss before its scheduled backwash.</p>
<h2>Checks</h2>
<ul><li>Confirm the headloss transmitter reading against the local gauge.</li>
<li>Check that the outlet valve is not stuck partly closed.</li></ul>
<h2>Actions</h2>
<p>If the reading is confirmed, start a manual backwash from the FB-200 panel. If two filters reach high headloss
within one hour, reduce plant flow by 10 percent and call the duty manager.</p>
</main>
<footer>Copyright Corvane Engineering. Privacy policy. Terms of use.</footer>
</body></html>"""

MARKDOWN_NOTE = """# Architecture: filter telemetry

## Data flow
Filter PLCs publish headloss, turbidity and flow every 10 seconds to the SCADA server. SCADA forwards the tags
to the historian, which keeps them for 2 years.

## Tags
| Tag | Unit | Source |
|-----|------|--------|
| FLT_HL | metres | headloss transmitter |
| FLT_TURB | NTU | turbidity meter |
| FLT_FLOW | cubic metres per hour | magnetic flow meter |

## Retention
Hourly aggregates of all filter tags are kept for 10 years in the reporting warehouse.
"""

QUESTIONS = [   # question, phrases that must all appear in one chunk to answer it
    ('How long does the air scour run and at what rate?', ['runs for 3 minutes at 55 cubic metres per hour per square metre']),
    ('When does the final rinse stop?', ['until the waste water turbidity falls below 5 NTU']),
    ('Why may only one filter be in backwash at a time?', ['Only one filter may be in backwash at a time', 'single wash']),
    ('What action is needed for alarm FB-07?', ['FB-07', 'Repeat backwash and notify the shift chemist']),
    ('When is a filter backwashed?', ['headloss reaches 2.1 metres', 'after 72 hours in service']),
    ('How often are the air distribution laterals inspected?', ['every 6 months']),
    ('What checks should be done when a filter has high headloss?', ['Confirm the headloss transmitter reading', 'outlet valve is not stuck']),
    ('What should I do if two filters reach high headloss within one hour?', ['reduce plant flow by 10 percent']),
    ('What unit is the FLT_TURB tag in?', ['FLT_TURB', 'NTU']),
    ('How long are hourly aggregates of filter tags kept?', ['kept for 10 years']),
]


# ---------------------------------------------------------------- parsing to elements

def element(doc, path, kind, text, page=None):
    return {'doc': doc, 'path': list(path), 'kind': kind, 'text': text.strip(), 'page': page}


def naive_pdf_text(pages):
    """What a careless pipeline indexes: raw extracted text, headers, footers and all."""
    return '\n'.join(pages)


def clean_pdf(pages, doc='man-fb200'):
    # 1. lines that repeat on most pages are headers or footers
    first_lines = Counter(p.splitlines()[0] for p in pages)
    header = {l for l, c in first_lines.items() if c >= len(pages) - 1}
    lines = []
    for n, page in enumerate(pages, start=1):
        for line in page.splitlines():
            if line in header or re.fullmatch(r'Page \d+ of \d+', line.strip()):
                continue
            lines.append((n, line.rstrip()))
    # 2. join words hyphenated across line ends, then rebuild paragraphs and tables
    elements, path, para, para_page, table = [], [], [], None, []

    def flush():
        nonlocal para, table
        if para:
            elements.append(element(doc, path, 'paragraph', ' '.join(para), para_page))
            para = []
        if table:
            elements.append(element(doc, path, 'table', table_text(table), para_page))
            table = []

    for page, line in lines:
        if m := re.fullmatch(r'(\d+) ([A-Z][A-Za-z ]+)', line.strip()):
            flush()
            path = [m.group(2)]
            elements.append(element(doc, path, 'heading', m.group(2), page))
            continue
        if re.match(r'^\S+\s{3,}\S', line):          # columns separated by runs of spaces
            if para:
                flush()
            table.append(re.split(r'\s{3,}', line.strip()))
            para_page = para_page or page
            continue
        if not para:
            para_page = page
        if para and para[-1].endswith('-') and line[:1].islower():
            para[-1] = para[-1][:-1] + line.strip().split(' ', 1)[0]
            rest = line.strip().split(' ', 1)[1:]
            if rest:
                para.append(rest[0])
        else:
            para.append(line.strip())
    flush()
    return elements


def table_text(rows):
    """Keep each row with its column names, so a chunk holding one row still makes sense."""
    header, body = rows[0], rows[1:]
    return '\n'.join('; '.join(f'{h}: {v}' for h, v in zip(header, r)) for r in body)


class _Html(HTMLParser):
    SKIP = {'nav', 'footer', 'script', 'style', 'head'}

    def __init__(self, doc):
        super().__init__()
        self.doc, self.out, self.path, self.stack, self.buf, self.skip = doc, [], [], [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP or ('class', 'cookie') in attrs:
            self.skip += 1
            self.stack.append(('skip', tag))
            return
        self.stack.append(('keep', tag))
        if tag in ('p', 'li', 'h1', 'h2', 'h3'):
            self.buf = []

    def handle_endtag(self, tag):
        mode, _ = self.stack.pop() if self.stack else ('keep', tag)
        if mode == 'skip':
            self.skip -= 1
            return
        if self.skip:
            return
        text = ' '.join(''.join(self.buf).split())
        if tag in ('h1', 'h2', 'h3') and text:
            level = int(tag[1])
            self.path = self.path[:level - 1] + [text]
            self.out.append(element(self.doc, self.path, 'heading', text))
        elif tag in ('p', 'li') and text:
            self.out.append(element(self.doc, self.path, 'list item' if tag == 'li' else 'paragraph', text))
        self.buf = []

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


def parse_html(html, doc='rb-headloss'):
    p = _Html(doc)
    p.feed(html)
    return p.out


def parse_markdown(md, doc='arch-filter-telemetry'):
    out, path, para, table = [], [], [], []

    def flush():
        nonlocal para, table
        if para:
            out.append(element(doc, path, 'paragraph', ' '.join(para)))
            para = []
        if table:
            rows = [r for r in table if not set(''.join(r)) <= set('-: ')]
            out.append(element(doc, path, 'table', table_text(rows)))
            table = []

    for line in md.splitlines():
        if m := re.match(r'^(#+) (.*)', line):
            flush()
            path = path[:len(m.group(1)) - 1] + [m.group(2)]
            out.append(element(doc, path, 'heading', m.group(2)))
        elif line.startswith('|'):
            table.append([c.strip() for c in line.strip('|').split('|')])
        elif line.strip():
            para.append(line.strip())
        else:
            flush()
    flush()
    return out


def all_elements():
    return clean_pdf(PDF_PAGES) + parse_html(HTML_RUNBOOK) + parse_markdown(MARKDOWN_NOTE)


def raw_texts():
    """The careless baseline: raw text of each source, boilerplate included."""
    html_text = re.sub(r'<[^>]+>', ' ', HTML_RUNBOOK)
    return {'man-fb200': naive_pdf_text(PDF_PAGES), 'rb-headloss': ' '.join(html_text.split()), 'arch-filter-telemetry': MARKDOWN_NOTE}


# ---------------------------------------------------------------- chunking strategies

def words_of(text):
    return text.split()


def fixed_chunks(doc, text, size=40, overlap=0):
    w = words_of(text)
    step = max(1, size - overlap)
    return [{'doc': doc, 'text': ' '.join(w[i:i + size])} for i in range(0, max(1, len(w) - overlap), step)]


def sentence_chunks(doc, text):
    text = ' '.join(text.split())
    return [{'doc': doc, 'text': s} for s in re.split(r'(?<=[.?!])\s+', text) if s]


def structure_chunks(elements, max_words=80):
    """Heading-aware: group elements under their section, prefix the heading path, keep tables whole."""
    chunks, current, key = [], [], None
    for e in elements + [None]:
        k = None if e is None else (e['doc'], tuple(e['path']))
        if current and (k != key or sum(len(x['text'].split()) for x in current) + len(e['text'].split()) > max_words
                        or e['kind'] == 'table'):
            title = ' > '.join(current[0]['path'])
            body = '\n'.join(x['text'] for x in current if x['kind'] != 'heading')
            if body:
                chunks.append({'doc': current[0]['doc'], 'text': f'{title}\n{body}', 'path': title})
            current = []
        if e is not None:
            current.append(e)
            key = k
    return chunks


def make_chunks(strategy):
    if strategy == 'structure-aware':
        return structure_chunks(all_elements())
    out = []
    if strategy == 'cleaned, fixed 40, overlap 10':
        by_doc = {}
        for e in all_elements():
            by_doc.setdefault(e['doc'], []).append(e['text'])
        for doc, texts in by_doc.items():
            out += fixed_chunks(doc, ' '.join(texts), overlap=10)
        return out
    for doc, text in raw_texts().items():
        if strategy == 'fixed 40 words':
            out += fixed_chunks(doc, text)
        elif strategy == 'fixed 40, overlap 10':
            out += fixed_chunks(doc, text, overlap=10)
        elif strategy == 'sentences':
            out += sentence_chunks(doc, text)
    return out


STRATEGIES = ['fixed 40 words', 'fixed 40, overlap 10', 'sentences', 'cleaned, fixed 40, overlap 10', 'structure-aware']


# ---------------------------------------------------------------- retrieval and evaluation

STOP = set('a an the is are do does i to of for in on at by be what which who how when if it and or with must '
           'should after before only this that as may at per'.split())


def toks(text):
    return [w for w in re.findall(r'[a-z0-9_-]+', text.lower()) if w not in STOP]


def bm25(chunks, query, k=3, k1=1.2, b=0.75):
    docs = [toks(c['text']) for c in chunks]
    avg = sum(map(len, docs)) / len(docs)
    df = Counter(w for d in docs for w in set(d))
    n = len(docs)
    scores = []
    for i, d in enumerate(docs):
        tf = Counter(d)
        s = sum(math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * (k1 + 1) /
                (tf[w] + k1 * (1 - b + b * len(d) / avg)) for w in toks(query) if w in tf)
        scores.append((s, i))
    return [chunks[i] for s, i in sorted(scores, key=lambda x: (-x[0], x[1]))[:k]]


def normalise(text):
    return ' '.join(text.split())          # whitespace only: repairing text is the cleaner's job, not the test's


def intact(chunk, phrases):
    t = normalise(chunk['text'])
    return all(p in t for p in phrases)


def evaluate(strategy):
    chunks = make_chunks(strategy)
    stored = retrieved = 0
    for q, phrases in QUESTIONS:
        stored += any(intact(c, phrases) for c in chunks)
        retrieved += any(intact(c, phrases) for c in bm25(chunks, q))
    boiler = sum(bool(re.search(r'Confidential|Page \d of|cookies|Privacy policy|Contact', c['text'])) for c in chunks)
    size = sum(len(c['text'].split()) for c in chunks) / len(chunks)
    return {'chunks': len(chunks), 'avg words': size, 'answers intact in a chunk': stored,
            'intact answer in top 3': retrieved, 'chunks with boilerplate': boiler}
