"""System Design learning track: a hub with one card per track, and one page per track.

The hub keeps the guide naming of the site ('System Design Reference.html', a static hub like the Python guide), so the card on the
Advanced Data Engineering page, search, progress and the sitemap treat it like any other guide. Track pages live under
system-design/<slug>/. Content: tools/sysdesign/*.py; building blocks: tools/sysdesign/kit.py. Every Python example runs when
the site is built and shows its real output; anything that was not run says so and why.

A track is listed (card, tab, search) only when its module exists and has chapters, so there are never empty tabs.
"""
import hashlib, html, importlib, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sysdesign import kit                  # noqa: E402

HUB = 'System Design Reference.html'
HUB_URL = urllib.parse.quote(HUB)
NAME = 'System Design'
BASE = 'system-design/'
# (module, slug, short name, card text, icon, tone): order of the cards and tabs
TRACKS = [
    ('fundamentals', 'fundamentals', 'System Design Fundamentals', 'Scalability, networking, caching and databases', 'book', 'peach'),
    ('distributed', 'distributed-systems', 'Distributed Systems', 'Consensus, replication, consistency and fault tolerance', 'network', 'lav'),
    ('hld', 'high-level-design', 'High-Level Design', 'Large-scale application architecture', 'layers', 'rose'),
    ('lld', 'low-level-design', 'Low-Level Design', 'SOLID, design patterns and Python implementations', 'code', 'sand'),
    ('data_eng', 'data-engineering-design', 'Data Engineering Design', 'Enterprise data platforms and distributed processing', 'database', 'clay'),
    ('cloud', 'cloud-architecture', 'Cloud Architecture', 'AWS, Azure, GCP and multi-cloud systems', 'cloud', 'lilac'),
    ('ai', 'ai-genai-design', 'AI & GenAI Design', 'RAG, ML platforms and agentic systems', 'brain', 'lav'),
    ('ai_studies', 'ai-case-studies', 'AI Case Studies', 'Eleven FAANG-level AI and GenAI system designs', 'layers', 'rose'),
    ('interview', 'interview-prep', 'FAANG Interview Prep', 'Case studies, mock interviews and troubleshooting', 'chat', 'peach'),
]

ICONS = {
    'book': '<path d="M2 5.5C4.5 4 8 4 12 6c4-2 7.5-2 10-.5V19c-2.5-1.5-6-1.5-10 .5-4-2-7.5-2-10-.5z"/><path d="M12 6v13.5"/>',
    'network': '<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M12 7.5v4M12 11.5l-6 5.2M12 11.5l6 5.2"/>',
    'layers': '<path d="M12 4l9 4.5-9 4.5-9-4.5z"/><path d="M3 12.5l9 4.5 9-4.5"/><path d="M3 16.5l9 4.5 9-4.5"/>',
    'code': '<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="14" y1="4" x2="10" y2="20"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    'cloud': '<path d="M7 18h10a4 4 0 0 0 .6-7.96A6 6 0 0 0 6.1 9.5 4.25 4.25 0 0 0 7 18z"/>',
    'brain': '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a2 2 0 0 0-3-1z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/><path d="M12 9h-2M12 14h2"/>',
    'chat': '<path d="M3 5h12v8H8l-4 3v-3H3z"/><path d="M15 9h6v8h-1v3l-4-3h-5v-4"/>',
}

esc = lambda s: html.escape(s, quote=False)


def svg(name):
    return (f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


_TRACKS = None


def load_tracks():
    """The written tracks, in card order. Cached: the chapters run their Python examples once."""
    global _TRACKS
    if _TRACKS is not None:
        return _TRACKS
    out = []
    for mod, slug, short, card, icon, tone in TRACKS:
        try:
            m = importlib.import_module(f'sysdesign.{mod}')
        except ModuleNotFoundError as e:
            if e.name == f'sysdesign.{mod}':
                continue                      # track not written yet: no card, no tab
            raise
        chapters = m.chapters()
        if not chapters:
            continue
        ids = [c['id'] for c in chapters]
        assert len(ids) == len(set(ids)), f'duplicate chapter ids in {mod}'
        t = dict(m.TRACK, mod=mod, slug=slug, short=short, card=card, icon=icon, tone=tone, chapters=chapters)
        out.append(t)
    all_ids = [c['id'] for t in out for c in t['chapters']]
    dup = {i for i in all_ids if all_ids.count(i) > 1}
    assert not dup, f'chapter ids used by two tracks: {dup}'
    _TRACKS = out
    return out


def track_url(t):
    return f'{BASE}{t["slug"]}/'


def chapter_url(cid):
    """Address of a chapter by id, wherever it lives (for roadmaps and cross-links)."""
    for t in load_tracks():
        for c in t['chapters']:
            if c['id'] == cid:
                return f'{track_url(t)}#{cid}'
    raise KeyError(f'no chapter with id {cid!r}')


def ncls(h, cls):
    return len(re.findall(r'class="[^"]*\b' + cls + r'\b', h))


def counts(t):
    h = ''.join(c['html'] for c in t['chapters'])
    parts = [f'{len(t["chapters"])} chapters']
    for cls, word in (('sd-case', 'case studies'), ('sd-lld', 'LLD problems'), ('sd-iq', 'questions'), ('sd-inc', 'scenarios'),
                      ('sd-mock', 'mock interviews'), ('sd-ex', 'exercises')):
        n = ncls(h, cls)
        if n:
            parts.append(f'{n} {word}')
    return ' · '.join(parts)


# ---------------------------------------------------------------- what build_site needs before build()
STATS = {}


def _words(x):
    return len(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|pre)\b.*?</\1>', ' ', x, flags=re.S)).split())


def hub_headings():
    rows = [('System Design tracks', 'tracks'), ('How to use the tracks', 'how-to-use'), ('Preparation roadmaps', 'roadmaps')]
    for t in load_tracks():
        rows.append((t['short'], 'tracks'))
    return rows


def hub_minutes():
    return 6


def _stats():
    ts = load_tracks()
    h = ''.join(c['html'] for t in ts for c in t['chapters'])
    return dict(chapters=sum(len(t['chapters']) for t in ts), sections=h.count('<h3'), code=h.count('class="py-ex'),
                questions=ncls(h, 'sd-iq'), minutes=max(1, round(_words(h) / 200)))


# ---------------------------------------------------------------- pages
def build(ns):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    write = ns['write']
    import design_system
    tracks = load_tracks()
    STATS.update(_stats())
    tabs = [('Overview', HUB_URL)] + [(esc(t['short']), track_url(t)) for t in tracks]
    css = open(os.path.join(HERE, 'sysdesign', 'sysdesign.css'), encoding='utf-8').read()
    pcss = open(os.path.join(HERE, 'pyref', 'assets', 'pyref.css'), encoding='utf-8').read()
    scss = open(os.path.join(ns['ROOT'], 'assets', 'sparkref.css'), encoding='utf-8').read()
    v = hashlib.md5((css + pcss + scss).encode('utf-8')).hexdigest()[:10]
    write('assets/sysdesign.css', css)
    pages, search = [], []

    def page(path, file, title, desc, tab, body, crumbs, side='', toc=()):
        all_crumbs = [('Home', ''), ('Advanced Data Engineering', 'advanced-data-engineering.html'), (NAME, HUB_URL)] + crumbs
        crumb_html = design_system.crumbs([(esc(n), u) for n, u in all_crumbs])
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'adv'}, ensure_ascii=False).replace('</', '<\\/')
        extra = (f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
                 f'<link rel="stylesheet" href="assets/sysdesign.css?v={v}">\n')
        h = head(title, desc, extra, page=path)
        h = h.replace('</head>', ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = ('<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>'
                    + ''.join(f'<li><a href="{path}#{i}">{esc(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
        tabs_html = design_system.tabs(tabs, NAME + ' sections', tab).replace('class="py-tabs"', 'class="py-tabs sp-tabs"', 1)
        doc = f'''{h}
<body class="py-page" data-track="adv">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs_html}
    {design_system.toolbar(near=path, topics=bool(side))}
    <div class="{grid}">{side}<div class="py-body">
{body}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp};</script>
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        write(file, doc)

    # ---------------------------------------------------------------- hub: one card per track (no sidebar: the cards carry the summaries)
    cards = ''.join(
        f'<li><a class="dsa-card sd-{t["tone"]}" href="{track_url(t)}">{svg(t["icon"])}<strong>{esc(t["short"])}</strong>'
        f'<span>{esc(t["card"])}</span><small>{counts(t)}</small></a></li>'
        for t in tracks)
    order = ''.join(f'<li><strong>{esc(t["short"])}</strong>: {kit.inline(t["when"])}</li>' for t in tracks)
    try:
        road = importlib.import_module('sysdesign.roadmaps').html(chapter_url)
    except ModuleNotFoundError as e:
        if e.name != 'sysdesign.roadmaps':
            raise
        road = ''
    road_html = f'<h2 id="roadmaps">Preparation roadmaps</h2>{road}' if road else ''
    hub_body = f'''<article class="gd">
<h1 class="display">System Design <span>Beginner to Principal Architect</span></h1>
<p class="lead">How to design systems that scale, stay correct and survive failure, from the first back-of-the-envelope estimate to
multi-region data platforms. Written for software and data engineers preparing for demanding interviews, and for anyone who has to run what they design.</p>
<p class="sd-note">Independent learning material. The case studies are hypothetical designs for interview practice, inspired by familiar kinds of
product; they do not describe how any named company actually builds its systems. The interview rubric is educational, not any employer's hiring rubric.</p>
<h2 id="tracks">System Design tracks</h2>
<ul class="dsa-cards sd-cards">{cards}</ul>
<h2 id="how-to-use">How to use the tracks</h2>
<ol>{order}</ol>
{road_html}
<p>Related guides: <a href="DSA%20for%20Data%20Engineers%20Reference.html">DSA for Data Engineers</a> ·
<a href="Data%20Engineering%20System%20Design%20Reference.html">Data Engineering System Design (one-page guide)</a> ·
<a href="Data%20Architecture%20Patterns%20Reference.html">Data Architecture Patterns</a> ·
<a href="Database%20Systems%20Reference.html">Database Systems</a>. Every Python example in the tracks runs when the site is built and shows its real output;
SQL, PySpark and configuration examples say plainly that they were not run.</p>
</article>'''
    desc = ('System Design course: fundamentals, distributed systems, high-level and low-level design, data engineering design, cloud '
            'architecture, AI and GenAI design, and interview preparation with case studies and mock interviews.')
    page(HUB_URL, HUB, 'System Design: Beginner to Principal Architect', desc, 0, hub_body, [])
    pages.append((HUB_URL, 'tools/sysdesign/'))

    # ---------------------------------------------------------------- one page per track
    for n, t in enumerate(tracks):
        path = track_url(t)
        rows = ''.join(f'<li data-ch="{c["id"]}"><a href="{path}#{c["id"]}"><span>{i}</span> {esc(c["title"])}</a></li>'
                       for i, c in enumerate(t['chapters'], 1))
        other = ''.join(f'<li><a href="{u}">{nm}</a></li>' for i, (nm, u) in enumerate(tabs) if i != n + 1)
        filt = ('<input type="search" class="sd-filter" placeholder="Filter chapters" aria-label="Filter the chapters" hidden>'
                '<p class="sd-none" role="status" hidden>No matching chapter</p>') if len(t['chapters']) >= 12 else ''
        side = ('<nav class="py-side" id="py-side" aria-label="Chapters"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
                f'<h2>{esc(t["short"])}</h2>{filt}<ol>{rows}</ol><h2>Other tabs</h2><ol class="sp-other">{other}</ol></nav>')
        secs = ''.join(f'<section class="py-topic" id="{c["id"]}"><div class="py-thead"><h2>{i}. {kit.inline(c["title"])}</h2>'
                       f'<span class="lvl lvl-{kit.LEVELS[c["level"]]}">{c["level"]}</span></div>{c["html"]}</section>'
                       for i, c in enumerate(t['chapters'], 1))
        nxt = tracks[n + 1] if n + 1 < len(tracks) else None
        prv = tracks[n - 1] if n else None
        pn = ('<nav class="py-pn" aria-label="Tracks">'
              + (f'<a href="{track_url(prv)}"><small>Previous track</small>{esc(prv["short"])}</a>' if prv else f'<a href="{HUB_URL}"><small>Back to</small>Overview</a>')
              + (f'<a class="is-next" href="{track_url(nxt)}"><small>Next track</small>{esc(nxt["short"])}</a>' if nxt else f'<a class="is-next" href="{HUB_URL}"><small>Back to</small>Overview</a>')
              + '</nav>')
        body = (f'<article class="gd"><h1 class="display">{esc(t["title"])} <span>{esc(t["accent"])}</span></h1><p class="lead">{kit.inline(t["lead"])}</p>'
                f'{secs}</article>{pn}')
        page(path, path + 'index.html', f'{t["short"]} · {NAME}', t['desc'], n + 1, body, [(t['short'], path)], side,
             [(c['title'], c['id']) for c in t['chapters']])
        pages.append((path, f'tools/sysdesign/{t["mod"]}.py'))
        search.append(dict(title=f'System Design: {t["short"]}', desc=', '.join(c['title'] for c in t['chapters'])[:900],
                           topics=['System Design', t['short']], url=path, track=NAME, key='adv', q=1))
        for c in t['chapters']:
            search.append(dict(title=c['title'], desc=f'System Design · {t["short"]}', topics=['System Design'], url=f'{path}#{c["id"]}',
                               track=NAME, key='adv', q=1))
    print(f'sysdesign: {len(tracks)} tracks, {STATS["chapters"]} chapters, {kit.STATS["run"]} examples run, '
          f'{kit.STATS["untested"]} not run, ' + ', '.join(f'{v} {k}' for k, v in kit.STATS.items() if k not in ('run', 'untested') and v))
    return pages, search


if __name__ == '__main__':                       # quick check without building the site: runs every example and prints counts
    ts = load_tracks()
    for t in ts:
        print(f'{t["short"]:32} {counts(t)}')
    print(kit.STATS)
