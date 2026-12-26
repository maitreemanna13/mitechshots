"""DSA for Data Engineers: the learning-track pages beside the one-page guide.

The guide keeps its address ('DSA for Data Engineers Reference.html', built by build_guides.py from tools/guides/) and is the
'Quick Reference' tab. This module adds the 'Learning Tracks' hub (dsa/) with four cards, and one page per track:
dsa/classical/, dsa/faang-coding/, dsa/distributed/ and dsa/platform-internals/. Content: tools/dsaref/*.py, helpers in
tools/dsaref/kit.py. Every Python example runs when the site is built.
"""
import hashlib, html, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dsaref import kit                   # noqa: E402

GUIDE = 'DSA for Data Engineers Reference.html'
GUIDE_URL = urllib.parse.quote(GUIDE)
NAME = 'DSA for Data Engineers'
HUB = 'dsa/'
TRACKS = ['classical', 'faang_coding', 'distributed', 'platform_internals']
TABS = [('Quick Reference', GUIDE_URL), ('Learning Tracks', HUB)]

# card icons: simple line drawings in the site's 24px stroke style
ICONS = {
    'code': '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/><line x1="14" y1="4" x2="10" y2="20"/>',
    'target': '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    'network': '<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M12 7.5v4M12 11.5l-6 5.2M12 11.5l6 5.2"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
}

esc = lambda s: html.escape(s, quote=False)


def svg(name):
    return (f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def load_tracks():
    import importlib
    out = []
    for name in TRACKS:
        m = importlib.import_module(f'dsaref.{name}')
        t = dict(m.TRACK)
        t['chapters'] = m.chapters()
        ids = [c['id'] for c in t['chapters']]
        assert len(ids) == len(set(ids)), f'duplicate chapter ids in {name}'
        out.append(t)
    return out


def all_tabs(tracks):
    return TABS + [(t['short'], HUB + t['slug'] + '/') for t in tracks]


def guide_tabs():
    """Tabs for the one-page guide (used by build_guides.section_tabs): the same bar as the track pages."""
    return [(n, u) for n, u in all_tabs([dict(short=s, slug=g) for s, g in
            (('Classical DSA', 'classical'), ('FAANG Coding', 'faang-coding'), ('Distributed Algorithms', 'distributed'), ('Platform Internals', 'platform-internals'))])]


def counts(t):
    n_prob = sum(c['html'].count('class="dsa-prob"') for c in t['chapters'])
    n_proj = sum(c['html'].count('class="dsa-proj"') for c in t['chapters'])
    n_scen = sum(c['html'].count('class="dsa-scen"') for c in t['chapters'])
    return (f'{len(t["chapters"])} chapters' + (f' · {n_prob} problems' if n_prob else '')
            + (f' · {n_scen} scenarios' if n_scen else '')
            + (f' · {n_proj} projects' if n_proj else ''))


def build(ns):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    write, BASE_URL, ORG = ns['write'], ns['BASE_URL'], ns['ORG']
    import design_system
    tracks = load_tracks()
    assert guide_tabs() == all_tabs(tracks), 'guide_tabs() must match the track list'
    tabs = all_tabs(tracks)
    css = open(os.path.join(HERE, 'dsaref', 'dsaref.css'), encoding='utf-8').read()
    pcss = open(os.path.join(HERE, 'pyref', 'assets', 'pyref.css'), encoding='utf-8').read()
    v = hashlib.md5((css + pcss).encode('utf-8')).hexdigest()[:10]
    write('assets/dsaref.css', css)
    pages, search = [], []

    def page(path, title, desc, tab, body, crumbs, side='', toc=()):
        all_crumbs = [('Home', ''), ('Advanced Data Engineering', 'advanced-data-engineering.html'), (NAME, GUIDE_URL)] + crumbs
        crumb_html = design_system.crumbs([(esc(n), u) for n, u in all_crumbs])
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'adv'}, ensure_ascii=False).replace('</', '<\\/')
        extra = f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/dsaref.css?v={v}">\n'
        h = head(title, desc, extra, page=path)
        h = h.replace('</head>', ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = ('<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>'
                    + ''.join(f'<li><a href="{path}#{i}">{esc(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
        doc = f'''{h}
<body class="py-page" data-track="adv">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {design_system.tabs(tabs, NAME + ' sections', tab)}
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
        write(path + 'index.html', doc)

    # ---------------------------------------------------------------- hub: four cards
    cards = ''.join(
        f'<li><a class="dsa-card dsa-{t["tone"]}" href="{HUB}{t["slug"]}/">{svg(t["icon"])}<strong>{esc(t["short"])}</strong>'
        f'<span>{esc(t["card"])}</span><small>{counts(t)}</small></a></li>'
        for t in tracks)
    from dsaref import roadmaps
    road = roadmaps.html()
    anchors = {f'{HUB}{t["slug"]}/#{c["id"]}' for t in tracks for c in t['chapters']}
    anchors |= {f'{HUB}{t["slug"]}/#{i}' for t in tracks for c in t['chapters'] for i in re.findall(r'class="dsa-prob" id="([^"]+)"', c['html'])}
    bad = [u for u in re.findall(r'href="(dsa/[^"]+)"', road) if u not in anchors]
    assert not bad, f'roadmap links to missing anchors: {bad}'
    order = ''.join(f'<li><strong>{esc(t["short"])}</strong>: {kit.inline(t["when"])}</li>' for t in tracks)
    hub_body = f'''<article class="gd">
<h1 class="display">DSA <span>Learning Tracks</span></h1>
<p class="lead">Four ways into data structures and algorithms for data engineers: the classical foundations, interview problem solving, the distributed algorithms that run on clusters, and the algorithms inside the platforms you use every day.</p>
<ul class="dsa-cards">{cards}</ul>
<h2 id="how-to-use">How to use the tracks</h2>
<ol>{order}</ol>
<h2 id="roadmaps">Preparation roadmaps</h2>
{road}
<p>The <a href="{GUIDE_URL}">Quick Reference</a> keeps the one-page summary of every core topic. Every Python example on these pages runs when the site is built and shows its real output; SQL and PySpark examples say plainly when they were not run.</p>
</article>'''
    desc = 'DSA learning tracks for data engineers: classical algorithms, FAANG-style coding, distributed algorithms and platform internals.'
    page(HUB, 'DSA Learning Tracks · ' + NAME, desc, 1, hub_body, [('Learning Tracks', HUB)])
    pages.append((HUB, 'tools/dsaref/'))
    search.append(dict(title='DSA learning tracks', desc=desc, topics=['DSA', 'Algorithms'], url=HUB, track=NAME, key='adv', q=1))

    # ---------------------------------------------------------------- one page per track
    for n, t in enumerate(tracks):
        path = HUB + t['slug'] + '/'
        side = ('<nav class="py-side" id="py-side" aria-label="Chapters"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
                f'<h2>{esc(t["short"])}</h2><ol>' + ''.join(f'<li data-ch="{c["id"]}"><a href="{path}#{c["id"]}"><span>{i}</span> {esc(c["title"])}</a></li>'
                                                          for i, c in enumerate(t['chapters'], 1)) + '</ol></nav>')
        secs = ''.join(f'<section class="py-topic" id="{c["id"]}"><div class="py-thead"><h2>{i}. {kit.inline(c["title"])}</h2>'
                       f'<span class="lvl lvl-{kit.LEVELS[c["level"]]}">{c["level"]}</span></div>{c["html"]}</section>'
                       for i, c in enumerate(t['chapters'], 1))
        nxt = tracks[n + 1] if n + 1 < len(tracks) else None
        prv = tracks[n - 1] if n else None
        pn = ('<nav class="py-pn" aria-label="Tracks">' + (f'<a href="{HUB}{prv["slug"]}/"><small>Previous track</small>{esc(prv["short"])}</a>' if prv else f'<a href="{HUB}"><small>Back to</small>Learning Tracks</a>')
              + (f'<a class="is-next" href="{HUB}{nxt["slug"]}/"><small>Next track</small>{esc(nxt["short"])}</a>' if nxt else f'<a class="is-next" href="{GUIDE_URL}"><small>Revise with</small>Quick Reference</a>') + '</nav>')
        body = (f'<article class="gd"><h1 class="display">{esc(t["title"])} <span>{esc(t["accent"])}</span></h1><p class="lead">{kit.inline(t["lead"])}</p>'
                f'{secs}</article>{pn}')
        page(path, f'{t["short"]} · {NAME}', t['desc'], n + 2, body, [('Learning Tracks', HUB), (t['short'], path)], side,
             [(c['title'], c['id']) for c in t['chapters']])
        pages.append((path, f'tools/dsaref/{TRACKS[n]}.py'))
        search.append(dict(title=f'DSA: {t["short"]}', desc=', '.join(c['title'] for c in t['chapters'])[:900], topics=['DSA', t['short']],
                           url=path, track=NAME, key='adv', q=1))
        for c in t['chapters']:
            search.append(dict(title=c['title'], desc=t['short'], topics=['DSA'], url=f'{path}#{c["id"]}', track=NAME, key='adv', q=1))
    print(f'dsaref: {len(tracks)} tracks, {sum(len(t["chapters"]) for t in tracks)} chapters, {kit.STATS["run"]} examples run, '
          f'{kit.STATS["untested"]} not run, {kit.STATS["problems"]} problems, '
          f'{kit.STATS["scenarios"]} scenarios, {kit.STATS["projects"]} projects')
    return pages, search
