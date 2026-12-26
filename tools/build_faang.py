"""FAANG interview preparation hub: a landing page and twelve pages that curate existing MiTechShots material.

Nothing here copies explanations or solutions: every collection, roadmap and path links to the original resource through the
registry (tools/faang/registry.py), which is filled from the built DSA and System Design pages and the practice folders. New
writing is limited to genuine gaps: behavioural and leadership preparation, company and role guidance, mock interview plans and
the self-assessment. Progress uses the site's existing store (assets/progress.js, MT_P): ticks are saved as completed questions
or topics, so they appear in My learning and its revision list.
"""
import hashlib, html, json, os, re

from faang import registry as R
from faang import content as C
from faang import behavioral as B
from faang import leadership as L
from sysdesign import kit

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 'faang-interview-preparation/'
NAME = 'FAANG Preparation'
REVIEWED = '26 December 2026'
esc = lambda s: html.escape(s, quote=False)
_A = re.compile(r'<a\b[^>]*>.*?</a>', re.S)


def inline(text):
    """kit.inline (escapes HTML, renders `code`, **bold** and [label](url)), keeping links already built by the registry."""
    keep = []
    text = _A.sub(lambda m: keep.append(m.group(0)) or f'\x00{len(keep) - 1}\x00', text)
    return re.sub('\x00(\\d+)\x00', lambda m: keep[int(m.group(1))], kit.inline(text))

PAGES = [  # slug, tab label, title, accent, description, module function name
    ('', 'Overview', 'FAANG Interview Preparation', 'From Engineer to Principal Architect', ''),
    ('coding/', 'DSA &amp; Coding', 'DSA and', 'Problem Solving', ''),
    ('system-design/', 'System Design', 'System Design', 'Case Studies', ''),
    ('data-engineering/', 'Data Engineering', 'Data Engineering', 'Interviews', ''),
    ('sql-python/', 'SQL &amp; Python', 'Advanced SQL', 'and Python', ''),
    ('companies/', 'Companies', 'Company-wise', 'Preparation', ''),
    ('roles/', 'Roles', 'Role-based', 'Preparation', ''),
    ('interview-rounds/', 'Interview Rounds', 'Interview Rounds', 'Round by Round', ''),
    ('behavioral/', 'Behavioral', 'Behavioral', 'Interviews', ''),
    ('leadership/', 'Senior to Principal', 'Senior, Staff and', 'Principal Interviews', ''),
    ('mock-interviews/', 'Mock Interviews', 'Mock', 'Interviews', ''),
    ('roadmaps/', 'Roadmaps', 'Preparation', 'Roadmaps', ''),
    ('revision/', 'Revision &amp; Readiness', 'Quick Revision', 'and Readiness', ''),
]


def url(slug=''):
    return BASE + slug


def resource_row_link(rid, label=None):
    r = R.get(rid)
    return f'<a href="{html.escape(r["url"])}">{esc(label or r["title"])}</a>'


def links(ids, sep=' · '):
    return sep.join(resource_row_link(i) for i in ids)


def done_box(rid):
    """A completion tick for one resource, saved with the site's progress store (My learning shows it)."""
    r = R.get(rid)
    return (f'<input type="checkbox" class="fg-done" data-url="{html.escape(r["url"])}" data-title="{html.escape(r["title"])}" '
            f'aria-label="Mark {html.escape(r["title"])} as done" hidden>')


def check(cid, text, link_id=None):
    """A checklist line saved as a completed topic (MT_P.setTopic)."""
    u = R.get(link_id)['url'] if link_id else ''
    return (f'<li><label class="fg-check"><input type="checkbox" data-topic="faang-{cid}" data-title="{html.escape(re.sub(r"[*`]", "", text))}" '
            f'data-url="{html.escape(u)}" hidden><span>{inline(text)}</span></label>'
            + (f' <a class="fg-go" href="{html.escape(u)}">Open</a>' if u else '') + '</li>')


def checklist(cid, items):
    return '<ul class="fg-checklist">' + ''.join(check(f'{cid}-{i}', t, l) for i, (t, l) in enumerate(items, 1)) + '</ul>'


def build(ns):
    head, header, footer, ld, breadcrumb_ld, write = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld'], ns['write']
    import design_system, build_sysdesign
    R.build(ns['ROOT'], build_sysdesign.load_tracks(), build_sysdesign.track_url)
    css = open(os.path.join(HERE, 'faang', 'faang.css'), encoding='utf-8').read()
    js = open(os.path.join(HERE, 'faang', 'faang.js'), encoding='utf-8').read()
    deps = ''.join(open(p, encoding='utf-8').read() for p in (os.path.join(HERE, 'pyref', 'assets', 'pyref.css'),
                                                             os.path.join(ns['ROOT'], 'assets', 'sparkref.css'),
                                                             os.path.join(HERE, 'sysdesign', 'sysdesign.css')))
    v = hashlib.md5((css + js + deps).encode('utf-8')).hexdigest()[:10]
    write('assets/faang.css', css)
    write('assets/faang.js', js)
    tabs = [(lbl, url(slug)) for slug, lbl, *_ in PAGES]
    pages, search = [], []

    def page(n, title, desc, body, toc=()):
        slug, lbl = PAGES[n][:2]
        path = url(slug)
        crumbs = [('Home', ''), ('Interview Prep', 'interview-prep.html'), (NAME, url())] + ([(html.unescape(lbl), path)] if n else [])
        crumb_html = design_system.crumbs([(esc(a), b) for a, b in crumbs])
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title, 'track': 'interview'}, ensure_ascii=False).replace('</', '<\\/')
        extra = (f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
                 f'<link rel="stylesheet" href="assets/sysdesign.css?v={v}">\n<link rel="stylesheet" href="assets/faang.css?v={v}">\n')
        h = head(title, desc, extra, page=path).replace('</head>', ld(breadcrumb_ld(crumbs)) + '</head>', 1)
        toc_html = ('<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>'
                    + ''.join(f'<li><a href="{path}#{i}">{esc(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        tabs_html = design_system.tabs(tabs, NAME + ' sections', n).replace('class="py-tabs"', 'class="py-tabs sp-tabs"', 1)
        doc = f'''{h}
<body class="py-page fg-page" data-track="interview">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs_html}
    {design_system.toolbar(near=path, topics=False)}
    <div class="py-grid{' has-toc' if toc else ''}"><div class="py-body">
{body}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp};</script>
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/faang.js?v={v}" defer></script>\n</body>', 1)
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        assert '&lt;a ' not in doc, f'escaped link markup on {path}'
        write(path + 'index.html', doc)
        pages.append((path, 'tools/faang/'))
        search.append(dict(title=title, desc=desc[:300], topics=['FAANG', 'Interview'], url=path, track=NAME, key='interview', q=1))

    def article(n, lead, body, note=True):
        _, _, t1, t2, _ = PAGES[n]
        disc = (f'<p class="sd-note">{inline(C.DISCLAIMER)}</p>' if note else '')
        return f'<article class="gd"><h1 class="display">{t1} <span>{t2}</span></h1><p class="lead">{inline(lead)}</p>{disc}{body}</article>'

    ctx = dict(R=R, links=links, link=resource_row_link, done_box=done_box, checklist=checklist, check=check, url=url, inline=inline,
               esc=esc, kit=kit, REVIEWED=REVIEWED)
    for n, (title, desc, lead, render, toc) in enumerate(C.pages(ctx, B, L)):
        page(n, title, desc, article(n, lead, render), toc)

    print(f'faang: {len(pages)} pages, {len(R.REG)} registry resources, {C.STATS_LINE(ctx, B, L)}')
    return pages, search
