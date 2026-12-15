"""Apache Spark & PySpark guide: static pages from the content files in tools/sparkref/ (see tools/sparkref/TRACKER.md).

    Apache Spark Reference.html        hub: Quick Reference (tab 1)
    spark/<page>/                      reference pages of tabs 1 to 8 (content/NN-*.txt)
    spark/pyspark-api/directory/       function directory (assets/sparkref-functions.json, loaded on demand)
    spark/cluster-sizing/configs/      configuration directory
    spark/troubleshooting/             production incidents with a search box
    spark/practice/ and /<level>/      coding questions with a self-check
    spark/interview/                   interview questions with filters, random and revision modes
    spark/projects/ and /<project>/    end-to-end projects
    spark/cheat-sheets/                searchable, printable cheat sheets

Standard library only: nothing runs here. Outputs were recorded by tools/sparkref/record.py on local PySpark.
"""
import hashlib, html, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'sparkref'))
import build_pyref as pr
import slib as lib

HUB = 'Apache Spark Reference.html'
HUB_URL = urllib.parse.quote(HUB)
NAME = 'Apache Spark & PySpark'
SUB = 'Complete Reference, Performance Tuning & Coding Practice'
INTRO = ('Learn Spark internals, write efficient PySpark code, size production clusters, troubleshoot failures and prepare for '
         'real-world data engineering interviews.')
DOCS = 'https://spark.apache.org/docs/latest/'
LVL = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Production': 4}
TABS = [('Quick Reference', HUB_URL), ('Spark Internals', 'spark/internals/'), ('PySpark API', 'spark/pyspark-api/'), ('Spark SQL', 'spark/sql/'),
        ('Performance Tuning', 'spark/performance/'), ('Cluster Sizing', 'spark/cluster-sizing/'), ('Structured Streaming', 'spark/streaming/'),
        ('Production Troubleshooting', 'spark/troubleshooting/'), ('Coding Practice', 'spark/practice/'), ('Interview Questions', 'spark/interview/'),
        ('Real-World Projects', 'spark/projects/'), ('Cheat Sheets', 'spark/cheat-sheets/')]
RAN = 'Ran on PySpark 3.5.10 in local mode, with ANSI mode on as in Spark 4.'

e = html.escape
esc = lambda s: html.escape(s, quote=False)
inline = lib.inline
PAGES = lib.pages()
PRACTICE = sorted(lib.practice(), key=lambda q: LVL[q['level']])
INTERVIEW = lib.interview()
INCIDENTS = lib.incidents()
CONFIGS = lib.config()
CHEATS = lib.cheats()
PROJECTS = lib.projects()
FUNCS = json.load(open(os.path.join(lib.HERE, 'functions.json'), encoding='utf-8'))

def page_url(slug):
    return HUB_URL if slug == 'quick-reference' else f'spark/{slug}/'

TOPIC_PAGE = {t['id']: s for s in PAGES for t in s['topics']}
SLUGS = {s['slug'] for s in PAGES}
LEVEL_SLUG = {x: x.lower() for x in LVL}
Q_URL = {q['slug']: f'spark/practice/{LEVEL_SLUG[q["level"]]}/#{q["slug"]}' for q in PRACTICE}

def ref_url(ref):
    """'page#topic', 'topic', 'projects#slug', 'practice#slug', 'troubleshooting#id', 'config', 'interview' -> address. Fails on unknown targets."""
    page, _, anchor = ref.partition('#')
    if '/' in page and page not in SLUGS and anchor in TOPIC_PAGE:      # old page name: the topic id still decides
        page = TOPIC_PAGE[anchor]['slug']
    if page in SLUGS:
        assert not anchor or any(t['id'] == anchor for s in PAGES if s['slug'] == page for t in s['topics']), ref
        return page_url(page) + (f'#{anchor}' if anchor else '')
    if page == 'practice':
        return Q_URL[anchor]
    if page == 'projects':
        assert anchor in {p['slug'] for p in PROJECTS}, ref
        return f'spark/projects/{anchor}/'
    if page == 'troubleshooting':
        assert not anchor or anchor in {i['id'] for i in INCIDENTS}, ref
        return 'spark/troubleshooting/' + (f'#{anchor}' if anchor else '')
    if page in ('config', 'interview'):
        return {'config': 'spark/cluster-sizing/configs/', 'interview': 'spark/interview/'}[page]
    assert not anchor and page in TOPIC_PAGE, ref
    return page_url(TOPIC_PAGE[page]['slug']) + '#' + page

def ref_title(ref):
    page, _, anchor = ref.partition('#')
    tid = anchor or page
    for s in PAGES:
        for t in s['topics']:
            if t['id'] == tid:
                return t['title']
    if page == 'practice':
        return next(q['title'] for q in PRACTICE if q['slug'] == anchor)
    if page == 'projects':
        return next(p['title'] for p in PROJECTS if p['slug'] == anchor)
    if page == 'troubleshooting':
        return next((i['title'] for i in INCIDENTS if i['id'] == anchor), 'Production troubleshooting')
    if page in SLUGS:
        return next(s['title'] for s in PAGES if s['slug'] == page)
    return {'config': 'Configuration directory', 'interview': 'Interview questions'}[page]

# ---------------------------------------------------------------- building blocks
def code(arg, body, outputs, key=None):
    kind, rest = lib.kind_of(arg)
    if kind == 'text':
        lang = pr.LANGS.get(rest, rest or 'Text')
        return pr.code_block(body, lang if lang != 'python' else 'Python')
    if kind == 'local':
        return pr.code_block(body, note=f'<p class="py-where"><strong>Not run here.</strong> It {inline(rest)}. The syntax is checked.</p>')
    out = outputs[key or lib.key('run', body)]['out']
    return pr.code_block(body, out=out or '(no output)', note=f'<p class="py-where">{RAN} <a href="{HUB_URL}#sample-data">Sample data</a>.</p>')

def flow(text):
    rows = []
    for line in lib.lines_of(text):
        boxes = []
        for b in line.split(' -> '):
            name, _, note = b.partition(': ')
            boxes.append(f'<li><strong>{inline(name)}</strong>{f"<span>{inline(note)}</span>" if note else ""}</li>')
        rows.append('<ol class="sp-flow">' + ''.join(boxes) + '</ol>')
    return '<figure class="sp-diagram" aria-label="Diagram">' + ''.join(rows) + '</figure>'

def table_of(text):
    return pr.table([lib.split_cells(l) for l in text.split('\n') if l.strip()])

def lvl(level):
    return f'<span class="lvl lvl-{LVL[level]}">{level}</span>'

ACT = pr.ACT_BTNS

def render_topic(s, t, outputs):
    parts, docs, more = [], [], None
    def close():
        nonlocal more
        if more is not None:
            parts.append(f'<details class="py-more"><summary>Advanced details</summary>{"".join(more)}</details>'); more = None
    for tag, arg, b in t['parts']:
        if tag not in ('more', 'morecode'):
            close()
        if tag == 'what':
            parts.append(f'<p class="py-what">{inline(b)}</p>')
        elif tag == 'why':
            parts.append(f'<p class="py-why"><strong>Why it matters:</strong> {inline(b)}</p>')
        elif tag == 'how':
            parts.append(f'<p class="sp-how"><strong>How it works:</strong> {inline(b)}</p>')
        elif tag == 'when':
            parts.append(f'<p class="sp-when"><strong>When to use:</strong> {inline(b)}</p>')
        elif tag == 'tip':
            parts.append(f'<p class="py-tip"><strong>In production:</strong> {inline(b)}</p>')
        elif tag == 'flow':
            parts.append(flow(b))
        elif tag == 'code':
            parts.append(code(arg, b, outputs))
        elif tag == 'table':
            parts.append(table_of(b))
        elif tag == 'bad':
            parts.append('<div class="py-bad"><h3>Common mistakes</h3><ul>' + ''.join(f'<li>{inline(l)}</li>' for l in lib.lines_of(b)) + '</ul></div>')
        elif tag in ('more', 'morecode'):
            more = more or []
            more.append(pr.paras((arg + '\n' + b).strip()) if tag == 'more' else code(arg, b, outputs))
        elif tag == 'q':
            qs = [[c.strip() for c in l.split(' || ', 1)] for l in lib.lines_of(b)]
            parts.append('<div class="py-ask"><h3>Interview insight</h3>' + ''.join(f'<details><summary>{inline(q[0])}</summary><p>{inline(q[1])}</p></details>' for q in qs) + '</div>')
        elif tag == 'doc':
            docs = [lib.split_cells(l) for l in lib.lines_of(b)]
    close()
    doc = ('<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u if u.startswith("http") else DOCS + u)}" target="_blank" rel="noopener">{inline(l)}</a>' for u, l in docs) + '</p>') if docs else ''
    url = page_url(s['slug']) + '#' + t['id']
    return (f'<section class="py-topic" id="{t["id"]}" data-key="t:{s["slug"]}/{t["id"]}" data-level="{t["level"]}" data-url="{url}" data-title="{e(t["title"])}">'
            f'<div class="py-thead"><h2>{inline(t["title"])}</h2>{lvl(t["level"])}</div>{"".join(parts)}{doc}<div class="py-acts">{ACT}</div></section>')

def data_table(name, schema, rows):
    import ast
    cols = [c.split()[0] for c in re.split(r',\s*(?![^<]*>)', schema)]
    vals = []
    for r in rows:
        v = ast.literal_eval(f'({r},)')
        vals.append(['null' if x is None else (str(x).lower() if isinstance(x, bool) else str(x)) for x in v])
    return (f'<div class="sp-data"><div class="sp-dname"><code>{esc(name)}</code> <small>{esc(schema)}</small></div>'
            + pr.table([cols] + [[esc(x).replace('|', '&#124;') for x in r] for r in vals]) + '</div>')

def result(r):
    if r.get('cols'):
        return pr.table([r['cols']] + [[esc(x) for x in row] for row in r['rows']], 'sp-want')
    return f'<pre class="py-o" tabindex="0">{esc(r.get("stdout", ""))}</pre>'

def starter(q):
    head = 'from pyspark.sql import SparkSession, Window, functions as F\nspark = SparkSession.builder.getOrCreate()\n\n'
    task = '# Your code: build the result in a DataFrame called out\nout = None\n' if 'out =' in q['solution'] else '# Your code\n'
    show = 'out.show()\n' if 'out =' in q['solution'] else ''
    return head + q['prep'] + '\n\n' + task + '\n' + show

def render_question(q, n, rec):
    r = rec[q['key']]
    url = Q_URL[q['slug']]
    tags = ''.join(f'<span class="py-chip">{esc(t)}</span>' for t in q['tags'])
    data = ''.join(data_table(*d) for d in q['data'])
    if q['setup']:
        data += pr.code_block(q['setup']).replace('<span>Python</span>', '<span>Setup</span>', 1)
    sol = [pr.sol_code(q['solution'])]
    if q.get('optimized'):
        sol.append(f'<h3>Optimized solution</h3>{pr.sol_code(q["optimized"], "Optimized")}')
    if q.get('sql'):
        sol.append(f'<h3>Alternative in Spark SQL</h3>{pr.code_block(q["sql"], "SQL")}')
    sol.append(f'<h3>Explanation</h3><p>{inline(q["explain"])}</p>')
    checked = 'The solution' + (', the optimized version' if q.get('optimized') else '') + (' and the SQL' if q.get('sql') else '') + ' ran on PySpark 3.5.10 and gave the expected output.'
    sol.append(f'<p class="py-where">{checked}</p>')
    sol.append(f'<p class="py-doc">Related topic: <a href="{ref_url(q["ref"])}">{inline(ref_title(q["ref"]))}</a></p>')
    return (f'<article class="py-q sp-q" id="{q["slug"]}" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-url="{url}" data-title="{e(q["title"])}">'
            f'<div class="py-thead"><h2><span class="py-num">{n}.</span> {inline(q["title"])}</h2><span class="py-donebadge" hidden>✓ Completed</span></div>'
            f'<div class="py-meta">{lvl(q["level"])}{tags}</div><div class="py-qask"><p>{inline(q["ask"])}</p></div>'
            f'<h3 class="sp-h">Input data</h3>{data}<h3 class="sp-h">Expected output</h3>{result(r)}'
            f'<div class="sp-edit"><label class="py-elabel" for="ed-{q["slug"]}">Your code (runs on your computer with PySpark)</label>'
            f'<textarea id="ed-{q["slug"]}" class="py-editor sp-editor" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" wrap="off" rows="12">{esc(starter(q))}</textarea>'
            f'<div class="py-pacts sp-pacts" hidden><button type="button" class="py-act py-go sp-check">Check answer</button>'
            f'<button type="button" class="py-act sp-copy">Copy</button><button type="button" class="py-act sp-dl">Download .py</button><button type="button" class="py-act sp-reset">Reset</button></div>'
            f'<div class="sp-self" hidden></div></div>'
            + '<ol class="py-hints">' + ''.join(f'<li hidden>{inline(h)}</li>' for h in q['hints']) + '</ol>'
            + f'<details class="py-sol"><summary>Show solution</summary>{"".join(sol)}</details>'
            f'<div class="py-acts"><button type="button" class="py-act py-hintb" hidden>Show hint</button>{ACT}</div></article>')

def filters(selects, what='questions'):
    sel = lambda name, label, opts: (f'<label>{label} <select data-f="{name}"><option value="">All</option>' + ''.join(f'<option value="{e(v)}">{esc(n)}</option>' for v, n in opts) + '</select></label>')
    return (f'<form class="py-filters" aria-label="Filter the {what}" hidden>' + ''.join(sel(*x) for x in selects)
            + sel('state', 'Status', [('todo', 'Not completed'), ('done', 'Completed'), ('bm', 'Bookmarked')])
            + '<label class="py-ftext">Text <input type="search" data-f="text" placeholder="e.g. join"></label><output aria-live="polite"></output></form>')

def slugify(x):
    return re.sub(r'[^a-z0-9]+', '-', html.unescape(x).lower()).strip('-')

def words(x):
    return len(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', x, flags=re.S)).split())

# ---------------------------------------------------------------- navigation
def tab_pages():
    """{tab: [(label, address, topics or None)]}: the left menu of each tab."""
    t = {i: [] for i in range(len(TABS))}
    for s in PAGES:
        t[s['tab']].append((s['short'], page_url(s['slug']), s))
    t[2].append(('Function directory', 'spark/pyspark-api/directory/', None))
    t[5].append(('Configuration directory', 'spark/cluster-sizing/configs/', None))
    t[5].append(('Cluster sizing calculator', 'practice/spark-cluster-sizing/', None))
    t[7].insert(0, ('Incidents and fixes', 'spark/troubleshooting/', None))
    t[8] = [('All questions', 'spark/practice/', None)] + [(f'{x} ({sum(q["level"] == x for q in PRACTICE)})', f'spark/practice/{LEVEL_SLUG[x]}/', None) for x in LVL]
    t[9] = [('All questions', 'spark/interview/', None)]
    t[10] = [('All projects', 'spark/projects/', None)] + [(p['title'], f'spark/projects/{p["slug"]}/', None) for p in PROJECTS]
    t[11] = [('All cheat sheets', 'spark/cheat-sheets/', None)]
    return t

TAB_PAGES = tab_pages()
READING = [u for i in range(len(TABS)) for _, u, s in TAB_PAGES[i] if s is not None]      # reference pages in reading order

def sidebar(tab, current):
    rows = []
    for label, u, s in TAB_PAGES[tab]:
        here = u == current
        sub = ''
        if here and s is not None and len(s['topics']) > 1:
            sub = '<ul>' + ''.join(f'<li><a href="{u}#{t["id"]}" data-t="{s["slug"]}/{t["id"]}">{inline(t["title"])}</a></li>' for t in s['topics']) + '</ul>'
        rows.append(f'<li{" class=is-here" if here else ""}><a href="{u}"{" aria-current=page" if here else ""}>{esc(label)}</a>{sub}</li>')
    other = ''.join(f'<li><a href="{u}">{n}</a></li>' for i, (n, u) in enumerate(TABS) if i != tab)
    return (f'<nav class="py-side" id="py-side" aria-label="Topics"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
            f'<h2>{TABS[tab][0]}</h2><ol class="sp-side">{"".join(rows)}</ol><h2>Other tabs</h2><ol class="sp-other">{other}</ol></nav>')

def tabs_html(current):
    return '<nav class="py-tabs sp-tabs" aria-label="Spark guide sections"><ul>' + ''.join(
        f'<li><a href="{u}"{" aria-current=page" if i == current else ""}>{n}</a></li>' for i, (n, u) in enumerate(TABS)) + '</ul></nav>'

def prev_next(u):
    if u not in READING:
        return ''
    i = READING.index(u)
    title = lambda x: next(s['title'] for s in PAGES if page_url(s['slug']) == x)
    p = f'<a href="{READING[i - 1]}"><small>Previous</small>{esc(title(READING[i - 1]))}</a>' if i else '<span></span>'
    n = f'<a class="is-next" href="{READING[i + 1]}"><small>Next</small>{esc(title(READING[i + 1]))}</a>' if i + 1 < len(READING) else '<a class="is-next" href="spark/practice/"><small>Next</small>Coding practice</a>'
    return f'<nav class="py-pn" aria-label="Pages">{p}{n}</nav>'

STATS = {}

def build(ns):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, ORG, write = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['write']
    track = ns['TRACK']['data-engineering']
    outputs = lib.outputs()
    pages, search = [], []
    n_topics = sum(len(s['topics']) for s in PAGES)
    n_run = sum(1 for s in PAGES for t in s['topics'] for tag, arg, _ in t['parts'] if tag in ('code', 'morecode') and lib.kind_of(arg)[0] == 'run')

    here = os.path.join(lib.HERE, 'assets')
    css, js = (open(os.path.join(here, f), encoding='utf-8').read() for f in ('sparkref.css', 'sparkref.js'))
    import design_system
    plain = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inline(x)))).strip()
    index = ([{'t': plain(t['title']), 'k': 'Spark · ' + s['short'], 'u': page_url(s['slug']) + '#' + t['id'],
               'w': ' '.join(re.findall(r'\w+', ' '.join(b for tag, _, b in t['parts'] if tag in ('what', 'why'))))[:200]} for s in PAGES for t in s['topics']]
             + [{'t': q['title'], 'k': 'Spark practice · ' + q['level'], 'u': Q_URL[q['slug']], 'w': ' '.join(q['tags'])} for q in PRACTICE]
             + [{'t': plain(q['q']), 'k': 'Spark interview · ' + q['cat'], 'u': f'spark/interview/#{q["id"]}', 'w': ''} for q in INTERVIEW]
             + [{'t': i['title'], 'k': 'Spark troubleshooting', 'u': f'spark/troubleshooting/#{i["id"]}', 'w': i['words'] + ' ' + plain(i['error'])[:160]} for i in INCIDENTS]
             + [{'t': c['name'], 'k': 'Spark config', 'u': f'spark/cluster-sizing/configs/#{c["name"].replace(".", "-")}', 'w': plain(c['purpose'])} for c in CONFIGS]
             + [{'t': c['title'], 'k': 'Spark cheat sheet', 'u': f'spark/cheat-sheets/#{c["id"]}', 'w': ''} for c in CHEATS]
             + [{'t': p['title'], 'k': 'Spark project', 'u': f'spark/projects/{p["slug"]}/', 'w': p['stack']} for p in PROJECTS]
             + [{'t': f['name'] + ('()' if f['kind'] != 'Window' else ''), 'k': 'PySpark ' + f['kind'], 'u': 'spark/pyspark-api/directory/?q=' + f['name'], 'w': f['what'][:90]} for f in FUNCS['items']])
    gl = next(t for s in PAGES if s['slug'] == 'glossary' for t in s['topics'])
    for tag, _, b in gl['parts']:
        if tag == 'table':
            index += [{'t': c[0], 'k': 'Spark glossary', 'u': 'spark/glossary/#glossary', 'w': c[1][:120]} for c in (lib.split_cells(l) for l in b.split('\n')[1:] if l.strip())]
    idx = json.dumps(index, ensure_ascii=False, separators=(',', ':'))
    fjson = json.dumps(FUNCS, ensure_ascii=False, separators=(',', ':'))
    v = hashlib.md5((css + js + idx + fjson).encode('utf-8')).hexdigest()[:10]
    write('assets/sparkref.css', css)
    write('assets/sparkref.js', js)
    write('assets/sparkref-index.json', idx)
    write('assets/sparkref-functions.json', fjson)
    tools = design_system.toolbar(f'assets/sparkref-index.json?v={v}', 'Search the Spark guide', 'Search Spark topics, functions, errors and questions ( / )')

    def page(path, title, desc, tab, body, crumbs, side=True, toc=None, ld_obj=None, file=None, ld_html=None, cls='', mt=None):
        all_crumbs = [('Home', ''), (html.unescape(track['name']), f'{track["slug"]}.html'), (NAME, HUB_URL)] + crumbs
        if path == HUB_URL:
            all_crumbs = all_crumbs[:3]
        crumb_html = ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            (f'<a href="{u or "index.html"}">{esc(n)}</a>' if i < len(all_crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>') for i, (n, u) in enumerate(all_crumbs)) + '</nav>')
        mtp = json.dumps(dict({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'de'}, **(mt or {})), ensure_ascii=False).replace('</', '<\\/')
        extra = f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
        h = head(title, desc, extra, page=path, ld_html=ld_html if ld_html is not None else '')
        if ld_html is None:
            h = h.replace('</head>', (ld(ld_obj) if ld_obj else '') + ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = (f'<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{path}#{i}">{inline(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        side_html = sidebar(tab, path) if side else ''
        grid = 'py-grid' + (' has-side' if side_html else '') + (' has-toc' if toc else '')
        doc = f'''{h}
<body class="py-page sp-page {cls}" data-track="de">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs_html(tab)}
    {tools}
    <div class="{grid}">{side_html}<div class="py-body">
{body}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp}; window.MT_PYREF = {{ v: "{v}", key: "mt_sparkref_v1", name: "Spark", items: ".py-topic, .py-q, .py-iq, .sp-inc" }};</script>
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/pyref.js?v={v}" defer></script>\n<script src="assets/sparkref.js?v={v}" defer></script>\n</body>')
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        STATS['code'] = STATS.get('code', 0) + doc.count('<pre class="py-code')
        write(file or path + 'index.html', doc)

    def resource(title, desc, path, kind='LearningResource', **more):
        return dict({'@context': 'https://schema.org', '@type': kind, 'name': title, 'description': desc, 'url': BASE_URL + path, 'inLanguage': 'en',
                     'isAccessibleForFree': True, 'author': ORG, 'publisher': ORG, 'isPartOf': {'@type': 'WebPage', 'name': NAME, 'url': BASE_URL + HUB_URL}}, **more)

    # ------------------------------------------------------------------------------------ reference pages
    def content_body(s, top=''):
        links = ''.join(f'<li><a href="{e(l[0])}">{inline(l[1])}</a></li>' for l in s['links'])
        rev = f'<section class="py-rev" aria-labelledby="revise"><h2 id="revise">Revise in two minutes</h2><ul>{"".join(f"<li>{inline(x)}</li>" for x in s["revise"])}</ul></section>' if s['revise'] else ''
        return f'''{top}
<div class="py-jump"><span class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</span><button type="button" class="py-act sp-openall" hidden>Expand all details</button></div>
{f'<ul class="sp-links">{links}</ul>' if links else ''}
{rev}
{"".join(render_topic(s, t, outputs) for t in s["topics"])}
{prev_next(page_url(s["slug"]))}'''

    for s in PAGES:
        if s['slug'] == 'quick-reference':
            continue
        path = page_url(s['slug'])
        extra = CALC if s['slug'] == 'cluster-sizing' else ''
        body = content_body(s, f'<h1 class="display">{esc(s["title"])}</h1>\n<p class="lead">{inline(s["intro"])}</p>')
        if extra:
            body = body.replace('<section class="py-rev"', extra + '<section class="py-rev"', 1)
        desc = re.sub(r'[`*]', '', f'{s["intro"]} {len(s["topics"])} topics with tested PySpark examples, common mistakes and interview insights.')
        toc = ([('Check an executor layout', 'layout')] if extra else []) + ([('Revise in two minutes', 'revise')] if s['revise'] else []) + [(t['title'], t['id']) for t in s['topics']]
        page(path, f'{s["title"]} · Apache Spark & PySpark · {SITE}', desc, s['tab'], body, [(TABS[s['tab']][0], TABS[s['tab']][1]), (s['short'], path)] if path != TABS[s['tab']][1] else [(TABS[s['tab']][0], path)],
             toc=toc, ld_obj=resource(s['title'], desc, path, 'TechArticle', headline=f'{s["title"]}: Apache Spark and PySpark', teaches=[plain(t['title']) for t in s['topics']],
                                      image=BASE_URL + 'assets/og-image.png', datePublished='2026-12-15'))
        pages.append((path, f'tools/sparkref/content/{s["file"]}'))
        search.append(dict(title=f'Spark: {s["title"]}', desc=', '.join(plain(t['title']) for t in s['topics'])[:400], topics=['Spark', TABS[s['tab']][0]], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ function directory
    path = 'spark/pyspark-api/directory/'
    kinds = sorted({f['kind'] for f in FUNCS['items']}, key=lambda k: ['function', 'DataFrame', 'Column', 'reader', 'writer', 'Window'].index(k))
    n_f = len(FUNCS['items'])
    body = f'''<h1 class="display">PySpark function directory</h1>
<p class="lead">{n_f} functions and methods: <code>pyspark.sql.functions</code>, DataFrame, Column, reader, writer and Window. Search by name or by what it does; each row links to the official documentation.</p>
<form class="py-filters sp-fdir" data-own aria-label="Search the functions" hidden><label class="py-ftext">Name or description <input type="search" id="sp-fq" placeholder="e.g. explode, date, json"></label>
<label>Kind <select id="sp-fk"><option value="">All</option>{"".join(f'<option value="{k}">{k}</option>' for k in kinds)}</select></label><output id="sp-fn" aria-live="polite"></output></form>
<div class="py-tbl sp-ftable" tabindex="0" data-src="assets/sparkref-functions.json?v={v}"><table><thead><tr><th>Name</th><th>Kind</th><th>What it does</th><th>Since</th></tr></thead><tbody></tbody></table></div>
<noscript><p>The directory needs JavaScript. The full list is in the <a href="https://spark.apache.org/docs/latest/api/python/reference/index.html">PySpark API reference</a>.</p></noscript>
<p class="py-where">Generated from the docstrings of PySpark {FUNCS["pyspark"]} (Apache License 2.0). Spark 4 adds more functions, such as <code>try_*</code> variants and VARIANT helpers: see the official reference for the latest list. Deprecated aliases are left out.</p>'''
    desc = f'Searchable directory of {n_f} PySpark functions and DataFrame methods with one-line descriptions and links to the official documentation.'
    page(path, f'PySpark function directory · Apache Spark & PySpark · {SITE}', desc, 2, body, [('PySpark API', 'spark/pyspark-api/'), ('Function directory', path)], ld_obj=resource('PySpark function directory', desc, path))
    pages.append((path, 'tools/sparkref/functions.json'))
    search.append(dict(title='PySpark function directory', desc='Search every pyspark.sql function and DataFrame method', topics=['Spark', 'PySpark API'], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ configuration directory
    path = 'spark/cluster-sizing/configs/'
    groups = []
    for c in CONFIGS:
        if not groups or groups[-1][0] != c['group']:
            groups.append((c['group'], []))
        groups[-1][1].append(c)
    def crow(c):
        ver = f'<br><small>{esc(c["version"])}</small>' if c['version'] else ''
        return (f'<tr id="{c["name"].replace(".", "-")}"><th scope="row"><code>{esc(c["name"])}</code><small>since {esc(c["since"])}</small></th>'
                f'<td data-l="Default"><code>{esc(c["default"])}</code>{ver}</td><td data-l="Purpose">{inline(c["purpose"])}</td><td data-l="When to change">{inline(c["when"])}</td>'
                f'<td data-l="Example"><code>{esc(c["example"])}</code></td><td data-l="Effect">{inline(c["effect"])}</td><td data-l="Risk">{inline(c["risk"])}</td><td data-l="Where">{inline(c["where"])}</td></tr>')
    tbl = ''.join(f'<h2 id="{slugify(g)}">{esc(g)}</h2><div class="py-tbl py-pk sp-cfg" tabindex="0"><table><thead><tr><th>Config</th><th>Default</th><th>Purpose</th><th>When to change</th><th>Example</th><th>Effect of increasing</th><th>Risk</th><th>Where to set</th></tr></thead><tbody>'
                  + ''.join(crow(c) for c in rows) + '</tbody></table></div>' for g, rows in groups)
    body = f'''<h1 class="display">Spark configuration directory</h1>
<p class="lead">{len(CONFIGS)} settings that matter in production, grouped by area. Defaults and versions come from the official configuration pages of the current Spark 4 documentation; differences from Spark 3.x are noted under the default.</p>
<div class="py-jump"><label class="py-csearch" hidden>Find a setting <input type="search" id="sp-cfind" data-rows=".sp-cfg tbody tr" placeholder="e.g. broadcast, memory, skew"></label><output id="sp-ccount" aria-live="polite"></output></div>
<ul class="sp-legend"><li><strong>where</strong>: <em>submit</em> = spark-submit or cluster config (fixed when the app starts); <em>session</em> = can also be changed with <code>spark.conf.set</code> at run time.</li>
<li>Examples are starting values, not recommendations for every job. Change one setting at a time and compare runs.</li></ul>
{tbl}
<p class="py-doc">Official pages: <a href="{DOCS}configuration.html">Configuration</a> · <a href="{DOCS}sql-performance-tuning.html">SQL performance tuning</a> · <a href="{DOCS}running-on-yarn.html">Running on YARN</a></p>'''
    desc = f'{len(CONFIGS)} Spark configuration settings with defaults, Spark 3 vs 4 differences, when to change them, examples, effects and risks.'
    page(path, f'Spark configuration directory · {SITE}', desc, 5, body, [('Cluster Sizing', 'spark/cluster-sizing/'), ('Configuration directory', path)],
         toc=[(g, slugify(g)) for g, _ in groups], ld_obj=resource('Spark configuration directory', desc, path))
    pages.append((path, 'tools/sparkref/config.txt'))
    search.append(dict(title='Spark configuration directory', desc=', '.join(c['name'] for c in CONFIGS)[:500], topics=['Spark', 'Configuration'], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ troubleshooting
    path = 'spark/troubleshooting/'
    igroups = list(dict.fromkeys(i['group'] for i in INCIDENTS))
    FIELDS = [('see', 'Symptoms'), ('error', 'Error or Spark UI observation'), ('cause', 'Possible root causes'), ('check', 'How to investigate and metrics to check'),
              ('now', 'Immediate solution'), ('fix', 'Permanent solution'), ('prevent', 'Prevention')]
    def inc(i):
        rows = ''.join(f'<div><dt>{n}</dt><dd>{inline(i[k]) if k != "error" else "<code>" + esc(i[k]) + "</code>"}</dd></div>' for k, n in FIELDS if not (k == 'error' and i[k] == '-'))
        c = pr.code_block(i['code'], i['lang'] if i['lang'] != 'Python' or re.search(r'\b(F|spark|df)\.', i['code']) or '=' in i['code'] else 'Text') if i.get('code') else ''
        c = c.replace('<span>Python</span>', '<span>Fix (Python)</span>', 1) if c else ''
        if c and i['code'].lstrip().startswith(('--', '#')):
            c = c.replace('<span>Python</span>', '<span>Config</span>', 1)
        return (f'<details class="sp-inc" id="{i["id"]}" data-key="x:{i["id"]}" data-group="{e(i["group"])}" data-url="{path}#{i["id"]}" data-title="{e(i["title"])}" data-words="{e(i["words"])}">'
                f'<summary><strong>{esc(i["title"])}</strong><span>{inline(i["incident"])}</span></summary>'
                f'<dl class="sp-fields">{rows}</dl>{c}<div class="py-say"><strong>Interview-ready answer</strong><p>{inline(i["say"])}</p></div>'
                f'<p class="py-doc">Read more: <a href="{ref_url(i["ref"])}">{inline(ref_title(i["ref"]))}</a></p><div class="py-acts">{ACT}</div></details>')
    body = f'''<h1 class="display">Production troubleshooting</h1>
<p class="lead">{len(INCIDENTS)} realistic incidents in {len(igroups)} groups. Search for an error message such as <code>FetchFailedException</code> or a symptom such as <em>one task slow</em>; each card gives the diagnosis, the fix and an interview-ready answer.</p>
<form class="py-filters sp-tsearch" data-own aria-label="Search the incidents" hidden><label class="py-ftext">Error or symptom <input type="search" id="sp-tq" placeholder="e.g. exit code 137, skew, Kafka lag"></label>
<label>Group <select id="sp-tg"><option value="">All</option>{"".join(f'<option>{esc(g)}</option>' for g in igroups)}</select></label><output id="sp-tn" aria-live="polite"></output></form>
<div class="py-jump"><span class="py-prog" data-prefix="x:" data-total="{len(INCIDENTS)}">{len(INCIDENTS)} incidents</span><button type="button" class="py-act sp-openall" data-sel=".sp-inc" hidden>Expand all</button><a class="btn btn-line" href="spark/troubleshooting/spark-ui/">Spark UI guide</a></div>
{"".join(f'<section class="sp-igroup"><h2 id="{slugify(g)}">{esc(g)}</h2>' + "".join(inc(i) for i in INCIDENTS if i["group"] == g) + "</section>" for g in igroups)}
<p class="py-none" hidden>No incident matches. Try a shorter word, or the site search above.</p>
<p class="py-where">Error messages are representative: exact wording differs between Spark versions and platforms.</p>'''
    desc = f'{len(INCIDENTS)} Spark production incidents with symptoms, error messages, root causes, investigation steps, fixes, prevention and interview answers. Searchable.'
    page(path, f'Spark production troubleshooting · {SITE}', desc, 7, body, [('Production Troubleshooting', path)], toc=[(g, slugify(g)) for g in igroups],
         ld_obj=resource('Spark production troubleshooting', desc, path))
    pages.append((path, 'tools/sparkref/incidents.txt'))
    search.append(dict(title='Spark production troubleshooting', desc=', '.join(i['title'] for i in INCIDENTS)[:700], topics=['Spark', 'Troubleshooting'], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ practice
    rec = outputs
    SELF = ('<details class="py-more py-how"><summary>How checking works</summary><ul><li>Spark needs a JVM and a cluster engine, so it cannot run in this browser. Write your code here, then run it on your computer '
            '(<code>pip install pyspark</code> and Java 17) or in a notebook. <strong>Download .py</strong> gives a file with the sample data ready to run.</li>'
            '<li><strong>Check answer</strong> is a self-assessment: compare what your code prints with the expected output, then mark the question as completed.</li>'
            '<li>Every expected output was produced by the solution on PySpark 3.5.10. Optimized and SQL versions were checked to give the same rows.</li>'
            '<li>Your code is saved in this browser only.</li></ul></details>')
    counts = {x: sum(q['level'] == x for q in PRACTICE) for x in LVL}
    num = {q['slug']: k for k, q in enumerate(PRACTICE, 1)}
    for x in LVL:
        path = f'spark/practice/{LEVEL_SLUG[x]}/'
        qs = [q for q in PRACTICE if q['level'] == x]
        body = f'''<h1 class="display">{x} PySpark practice</h1>
<p class="lead">{len(qs)} questions with input data, expected output, hints, a tested solution{", an optimized version" if any(q.get("optimized") for q in qs) else ""} and a Spark SQL alternative where it helps.</p>
<div class="py-jump"><span class="py-prog" data-keys="{e(",".join("q:" + q["slug"] for q in qs))}" data-total="{len(qs)}">{len(qs)} questions</span></div>
{SELF}
{filters([])}
{"".join(render_question(q, num[q["slug"]], rec) for q in qs)}
<p class="py-none" hidden>No question matches these filters.</p>
<nav class="py-pn"><a href="spark/practice/"><small>All levels</small>Question list</a>{next((f'<a class="is-next" href="spark/practice/{LEVEL_SLUG[y]}/"><small>Next level</small>{y}</a>' for y in list(LVL)[list(LVL).index(x) + 1:]), '<span></span>')}</nav>'''
        desc = f'{len(qs)} {x.lower()} PySpark coding questions with sample data, expected output, hints, tested solutions and Spark SQL alternatives.'
        page(path, f'{x} PySpark practice questions · {SITE}', desc, 8, body, [('Coding Practice', 'spark/practice/'), (x, path)],
             toc=[(f'{num[q["slug"]]}. {q["title"]}', q['slug']) for q in qs], ld_obj=resource(f'{x} PySpark practice questions', desc, path, learningResourceType='Exercise'))
        pages.append((path, 'tools/sparkref/practice/'))
        search.append(dict(title=f'PySpark practice: {x}', desc=', '.join(q['title'] for q in qs)[:600], topics=['Spark', 'Practice'], url=path, track='Apache Spark guide', key='interview', q=1))

    path = 'spark/practice/'
    tags = sorted({t for q in PRACTICE for t in q['tags']})
    lists = ''.join(f'<section class="py-qgroup"><h2 id="{LEVEL_SLUG[x]}"><a href="spark/practice/{LEVEL_SLUG[x]}/">{x}</a> <small>{counts[x]}</small></h2><ul class="py-qlist">' + ''.join(
        f'<li class="py-qi" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-tag=" {e(" ".join(q["tags"]))} " data-url="{Q_URL[q["slug"]]}">'
        f'<a href="{Q_URL[q["slug"]]}"><span class="py-tick" aria-hidden="true"></span><strong>{num[q["slug"]]}. {inline(q["title"])}</strong><small>{esc(", ".join(q["tags"]))}</small>{lvl(q["level"])}</a></li>'
        for q in PRACTICE if q['level'] == x) + '</ul></section>' for x in LVL)
    body = f'''<h1 class="display">PySpark coding practice</h1>
<p class="lead">{len(PRACTICE)} original questions: {", ".join(f"{counts[x]} {x.lower()}" for x in LVL)}. Each has input data, the expected output, hints, a tested solution, an explanation and a Spark SQL or optimized alternative where useful.</p>
<p class="py-counts">{" ".join(f"{lvl(x)} {counts[x]}" for x in LVL)}</p>
<div class="py-jump"><span class="py-prog" data-prefix="q:" data-total="{len(PRACTICE)}">{len(PRACTICE)} questions</span><button type="button" class="btn btn-rust py-random" hidden>Give me a random one</button></div>
{SELF}
{filters([('level', 'Level', [(x, x) for x in LVL]), ('tag', 'Topic', [(t, t) for t in tags])])}
{lists}
<p class="py-none" hidden>No question matches these filters.</p>'''
    desc = f'{len(PRACTICE)} PySpark coding questions from beginner to production, with sample data, expected output, hints, tested solutions and SQL alternatives.'
    page(path, f'PySpark coding practice · {SITE}', desc, 8, body, [('Coding Practice', path)],
         ld_obj=resource('PySpark coding practice', desc, path, 'CollectionPage'))
    pages.append((path, 'tools/sparkref/practice/'))
    search.append(dict(title='PySpark coding practice', desc=f'{len(PRACTICE)} questions with tested solutions', topics=['Spark', 'Practice'], url=path, track='Apache Spark guide', key='interview', q=1))

    # ------------------------------------------------------------------------------------ interview
    path = 'spark/interview/'
    cats = list(dict.fromkeys(q['cat'] for q in INTERVIEW))
    def iv(q):
        more = f'<details class="py-more"><summary>Detailed explanation</summary>{pr.paras(q["more"])}</details>' if q['more'] else ''
        ans = ''.join(f'<p>{inline(l)}</p>' for l in q['a'].split('\n') if l.strip())
        return (f'<article class="py-iq" id="{q["id"]}" data-key="i:{q["id"]}" data-cat="{e(q["cat"])}" data-level="{q["level"]}" data-role="{e(q["role"])}" data-url="{path}#{q["id"]}" data-title="{e(plain(q["q"]))}">'
                f'<h3>{inline(q["q"])}</h3><div class="py-meta">{lvl(q["level"])}<span class="py-chip">{esc(q["role"])}</span></div>'
                f'<details class="py-ans"><summary>Show answer</summary>{ans}{more}<p class="py-doc">Read more: <a href="{ref_url(q["ref"])}">{inline(ref_title(q["ref"]))}</a></p></details>'
                f'<div class="py-acts">{ACT.replace("Mark as completed", "I can answer this")}</div></article>')
    body = f'''<h1 class="display">Spark interview questions</h1>
<p class="lead">{len(INTERVIEW)} questions in {len(cats)} topics, for data engineers, senior data engineers and data architects. Answer aloud first, then compare with the short model answer.</p>
<div class="py-jump"><span class="py-prog" data-prefix="i:" data-total="{len(INTERVIEW)}">{len(INTERVIEW)} questions</span>
<button type="button" class="btn btn-rust sp-rand" hidden>Random question</button><button type="button" class="btn btn-line sp-revise" aria-pressed="false" hidden>Revision mode</button><button type="button" class="py-act py-openall" hidden>Open all answers</button></div>
<div class="sp-card" hidden></div>
<form class="py-filters sp-ifilters" data-own aria-label="Filter the questions" hidden>
<label>Topic <select data-i="cat"><option value="">All</option>{"".join(f'<option>{esc(c)}</option>' for c in cats)}</select></label>
<label>Difficulty <select data-i="level"><option value="">All</option>{"".join(f'<option>{x}</option>' for x in LVL if any(q["level"] == x for q in INTERVIEW))}</select></label>
<label>Experience <select data-i="role"><option value="">All</option>{"".join(f'<option>{r}</option>' for r in lib.ROLES)}</select></label>
<label>Status <select data-i="state"><option value="">All</option><option value="todo">Not yet</option><option value="done">I can answer</option><option value="bm">Bookmarked</option></select></label>
<label class="py-ftext">Text <input type="search" data-i="text" placeholder="e.g. skew"></label><output aria-live="polite"></output></form>
{"".join(f'<section class="py-role sp-icat"><h2 id="{slugify(c)}">{esc(c)}</h2>' + "".join(iv(q) for q in INTERVIEW if q["cat"] == c) + "</section>" for c in cats)}
<p class="py-none" hidden>No question matches these filters.</p>'''
    desc = f'{len(INTERVIEW)} Apache Spark and PySpark interview questions with short model answers: internals, tuning, sizing, streaming, troubleshooting and architecture.'
    page(path, f'Apache Spark interview questions · {SITE}', desc, 9, body, [('Interview Questions', path)], toc=[(c, slugify(c)) for c in cats],
         ld_obj={'@context': 'https://schema.org', '@type': 'FAQPage', 'name': 'Apache Spark interview questions', 'url': BASE_URL + path,
                 'mainEntity': [{'@type': 'Question', 'name': plain(q['q']), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(q['a'].replace('\n', ' '))}} for q in INTERVIEW]})
    pages.append((path, 'tools/sparkref/interview.txt'))
    search.append(dict(title='Apache Spark interview questions', desc=', '.join(plain(q['q']) for q in INTERVIEW)[:900], topics=['Spark', 'Interview'], url=path, track='Apache Spark guide', key='interview', q=1))

    # ------------------------------------------------------------------------------------ projects
    PART = [('problem', 'Business problem'), ('flow', 'Architecture'), ('schema', 'Input and output schemas'), ('rules', 'Transformation requirements'),
            ('code', 'PySpark implementation'), ('test', 'Testing'), ('quality', 'Data quality checks'), ('errors', 'Exception handling and logging'),
            ('retry', 'Retry and recovery'), ('performance', 'Performance considerations'), ('sizing', 'Cluster sizing assumptions'), ('discuss', 'Interview discussion points'), ('note', 'Note')]
    for k, p in enumerate(PROJECTS):
        path = f'spark/projects/{p["slug"]}/'
        data = '\n'.join(b for t, _, b in p['parts'] if t == 'data')
        out, seen = [], set()
        full = []
        for tag, title in PART:
            items = [(a, b) for t, a, b in p['parts'] if t == tag]
            if not items:
                continue
            html_ = ''
            for a, b in items:
                if tag == 'flow':
                    html_ += flow(b)
                elif tag == 'code':
                    kind = lib.kind_of(a)[0]
                    html_ += code(a, b, outputs, lib.key('run', data + '\n' + b) if kind == 'run' else None)
                    if kind == 'run':
                        full.append(b)
                elif tag == 'schema':
                    html_ += '<pre class="sp-schema">' + esc(b) + '</pre>'
                else:
                    html_ += pr.paras((a + '\n' + b).strip())
            if tag == 'code':
                html_ = f'<details class="py-more" open><summary>Sample data</summary>{pr.code_block(data)}</details>' + html_
            out.append(f'<section class="sp-part"><h2 id="{tag}">{title}</h2>{html_}</section>')
        script = ('# ' + p['title'] + ' (MiTechShots Spark guide). Run: python file.py with PySpark installed.\n'
                  'from pyspark.sql import SparkSession, functions as F\nspark = SparkSession.builder.appName("' + p['slug'] + '").getOrCreate()\n\n' + data + '\n\n' + '\n\n'.join(full) + '\n')
        blob = json.dumps({'name': p['slug'] + '.py', 'code': script}, ensure_ascii=False).replace('</', '<\\/')
        nav = (f'<nav class="py-pn"><a href="spark/projects/{PROJECTS[k - 1]["slug"]}/"><small>Previous</small>{esc(PROJECTS[k - 1]["title"])}</a>' if k else '<nav class="py-pn"><a href="spark/projects/"><small>All</small>Projects</a>') + \
              (f'<a class="is-next" href="spark/projects/{PROJECTS[k + 1]["slug"]}/"><small>Next</small>{esc(PROJECTS[k + 1]["title"])}</a></nav>' if k + 1 < len(PROJECTS) else '<a class="is-next" href="spark/cheat-sheets/"><small>Next</small>Cheat sheets</a></nav>')
        body = f'''<h1 class="display">{esc(p["title"])}</h1>
<p class="lead">{inline(p["summary"])}</p>
<p class="py-counts"><span class="py-chip">{esc(p["stack"])}</span></p>
<div class="py-jump"><button type="button" class="btn btn-rust sp-dlproj" hidden>Download the complete code</button><script type="application/json" class="sp-proj">{blob}</script></div>
{"".join(out)}
{nav}'''
        desc = re.sub(r'[`*]', '', f'End-to-end PySpark project: {p["summary"]} Architecture, sample data, tested code, data quality, recovery, performance and sizing.')
        page(path, f'{p["title"]} · Spark project · {SITE}', desc, 10, body, [('Real-World Projects', 'spark/projects/'), (p['title'], path)],
             toc=[(t, tag) for tag, t in PART if any(x == tag for x, _, _ in p['parts'])], ld_obj=resource(p['title'], desc, path, 'TechArticle', headline=p['title'], image=BASE_URL + 'assets/og-image.png', datePublished='2026-12-15'))
        pages.append((path, 'tools/sparkref/projects.txt'))
        search.append(dict(title=f'Spark project: {p["title"]}', desc=p['summary'], topics=['Spark', 'Project'], url=path, track='Apache Spark guide', key='de', q=1))
    path = 'spark/projects/'
    cards = ''.join(f'<li><a href="spark/projects/{p["slug"]}/"><strong>{k}. {esc(p["title"])}</strong><span>{inline(p["summary"])}</span><small>{esc(p["stack"])}</small></a></li>' for k, p in enumerate(PROJECTS, 1))
    body = f'''<h1 class="display">Real-world Spark projects</h1>
<p class="lead">{len(PROJECTS)} end-to-end mini projects. Each has the business problem, an architecture diagram, sample data, schemas, rules, PySpark code with its real output, quality checks, error handling, recovery, performance and sizing notes, and interview discussion points.</p>
<ul class="py-cards sp-pcards">{cards}</ul>
<p class="py-where">Code marked as run was executed on PySpark 3.5.10 with the sample data shown. Kafka and Delta Lake parts need those services and are labelled as not run.</p>'''
    desc = f'{len(PROJECTS)} end-to-end PySpark projects: banking, insurance, Kafka monitoring, metadata-driven ETL, reconciliation, CDC, file ingestion, data quality, customer 360 and tuning.'
    page(path, f'Real-world Spark projects · {SITE}', desc, 10, body, [('Real-World Projects', path)], ld_obj=resource('Real-world Spark projects', desc, path, 'CollectionPage'))
    pages.append((path, 'tools/sparkref/projects.txt'))
    search.append(dict(title='Real-world Spark projects', desc=', '.join(p['title'] for p in PROJECTS), topics=['Spark', 'Project'], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ cheat sheets
    path = 'spark/cheat-sheets/'
    def sheet(c):
        parts = []
        for tag, arg, b in c['parts']:
            if tag == 'group':
                parts.append(f'<h3>{inline((arg + " " + b).strip())}</h3>')
            elif tag == 'table':
                parts.append(table_of(b))
            elif tag == 'list':
                parts.append('<ul>' + ''.join(f'<li>{inline(l)}</li>' for l in lib.lines_of(b)) + '</ul>')
            else:
                parts.append(pr.paras(b))
        return (f'<section class="py-sheet sp-sheet" id="{c["id"]}"><h2>{esc(c["title"])}</h2>{"".join(parts)}'
                f'<p class="py-doc">More: <a href="{ref_url(c["ref"])}">{inline(ref_title(c["ref"]))}</a></p></section>')
    body = f'''<h1 class="display">Spark cheat sheets</h1>
<p class="lead">{len(CHEATS)} compact sheets on one page, including <a href="spark/cheat-sheets/#spark-30-min">Spark in 30 Minutes</a>. Search them, or print them.</p>
<div class="py-jump"><label class="py-csearch" hidden>Find in the sheets <input type="search" id="sp-cfind" data-rows=".sp-sheet tbody tr, .sp-sheet li" placeholder="e.g. broadcast, window, overhead"></label><output id="sp-ccount" aria-live="polite"></output><button type="button" class="btn btn-line py-print" hidden>Print</button></div>
{"".join(sheet(c) for c in CHEATS)}'''
    desc = 'Apache Spark and PySpark cheat sheets: API, functions, SQL, joins, windows, partitioning and sizing formulas, configs, Spark UI, errors, streaming, Kafka and Spark in 30 minutes.'
    page(path, f'Spark cheat sheets · {SITE}', desc, 11, body, [('Cheat Sheets', path)], side=False, toc=[(c['title'], c['id']) for c in CHEATS],
         ld_obj=resource('Spark cheat sheets', desc, path), cls='py-cheat')
    pages.append((path, 'tools/sparkref/cheats.txt'))
    search.append(dict(title='Spark cheat sheets', desc=', '.join(c['title'] for c in CHEATS), topics=['Spark', 'Cheat sheet'], url=path, track='Apache Spark guide', key='de', q=1))

    # ------------------------------------------------------------------------------------ hub
    g = next(x for x in ns['GUIDES'] if x[0] == HUB)
    s = next(x for x in PAGES if x['slug'] == 'quick-reference')
    paths = pr.table([['Goal', 'Read', 'Then'],
        ['New to Spark', f'[Quick reference]({HUB_URL}), [architecture](spark/internals/), [create DataFrames](spark/pyspark-api/), [transformations](spark/pyspark-api/transformations/)', '[Beginner practice](spark/practice/beginner/)'],
        ['Daily PySpark work', '[Functions](spark/pyspark-api/functions/), [joins](spark/pyspark-api/joins/), [windows](spark/pyspark-api/windows/), [Spark SQL](spark/sql/)', '[Intermediate practice](spark/practice/intermediate/)'],
        ['Make jobs fast', '[Job execution](spark/internals/job-execution/), [memory](spark/internals/memory/), [performance](spark/performance/), [cluster sizing](spark/cluster-sizing/)', '[Advanced practice](spark/practice/advanced/)'],
        ['Run Spark in production', '[Streaming](spark/streaming/), [troubleshooting](spark/troubleshooting/), [Spark UI](spark/troubleshooting/spark-ui/), [projects](spark/projects/)', '[Production practice](spark/practice/production/)'],
        ['Interview next week', '[Spark in 30 minutes](spark/cheat-sheets/#spark-30-min), [interview questions](spark/interview/), [cheat sheets](spark/cheat-sheets/)', 'Revision mode on the interview page']])
    tiles = ''.join(f'<li><a href="{u}"><strong>{n}</strong><span>{d}</span></a></li>' for n, u, d in [
        ('Spark Internals', 'spark/internals/', 'Driver, executors, stages, Catalyst, memory, shuffle'),
        ('PySpark API', 'spark/pyspark-api/', f'DataFrames, functions, joins, windows, UDFs and a {n_f}-entry directory'),
        ('Spark SQL', 'spark/sql/', 'Tables, MERGE, ANSI mode, SQL next to PySpark'),
        ('Performance Tuning', 'spark/performance/', 'Partitions, joins, skew, AQE, caching'),
        ('Cluster Sizing', 'spark/cluster-sizing/', f'Method, 10 scenarios, layout checker, {len(CONFIGS)} configs'),
        ('Structured Streaming', 'spark/streaming/', 'Watermarks, state, Kafka, CDC'),
        ('Production Troubleshooting', 'spark/troubleshooting/', f'{len(INCIDENTS)} incidents with fixes'),
        ('Coding Practice', 'spark/practice/', f'{len(PRACTICE)} questions with tested solutions'),
        ('Interview Questions', 'spark/interview/', f'{len(INTERVIEW)} questions, random and revision modes'),
        ('Real-World Projects', 'spark/projects/', f'{len(PROJECTS)} end-to-end projects'),
        ('Cheat Sheets', 'spark/cheat-sheets/', f'{len(CHEATS)} sheets and Spark in 30 minutes')])
    top = f'''<h1 class="display">{esc(NAME)} <span>{esc(SUB)}</span></h1>
<p class="lead">{INTRO}</p>
<div class="py-jump"><a class="btn btn-rust" href="{HUB_URL}#what-is-spark">Start learning</a><a class="btn btn-line" href="spark/practice/">Practise PySpark</a></div>
<div class="sp-continue" hidden></div>
<div class="py-stats" data-total-t="{n_topics}" data-total-q="{len(PRACTICE)}" hidden></div>
<ul class="py-cards sp-tiles">{tiles}</ul>
<h2 id="paths">Learning paths</h2>{paths}
<h2 id="how">How this guide was checked</h2>
<ul><li>{n_run} examples and all {len(PRACTICE)} practice solutions and {len(PROJECTS)} projects ran on PySpark 3.5.10 in local mode with ANSI mode on, so results match Spark 4. The output under each example is the real result.</li>
<li>Code that needs Kafka, Delta Lake, S3 or a cluster is labelled <strong>Not run here</strong>; its syntax is checked.</li>
<li>Configuration defaults and version notes come from the official Spark 4.x documentation and release notes (latest: Spark 4.3). Spark 3.x and 4.x differences are marked.</li>
<li>Cluster sizes and timings are starting points to test, not guarantees. Spark UI figures in tables are labelled as examples.</li></ul>
<h2 id="sample-data">Sample data used by the examples</h2>
<p>Most examples on these pages start from these DataFrames. Copy them into a notebook or a script to run the examples yourself.</p>
{pr.code_block(lib.SETUP)}
<h2 id="basics">Spark basics</h2>'''
    body = content_body(s, top) + '<p class="py-doc">Next: <a href="spark/glossary/">the Spark glossary</a> or <a href="spark/internals/">Spark internals</a>.</p>'
    desc = html.unescape(g[2])
    page(HUB_URL, f'{NAME}: Reference and Practice · {SITE}', desc, 0, body, [], ld_html='', file=HUB, mt={'url': HUB, 'title': NAME},
         toc=[('Learning paths', 'paths'), ('How this guide was checked', 'how'), ('Sample data', 'sample-data'), ('Revise in two minutes', 'revise')] + [(t['title'], t['id']) for t in s['topics']])
    p = os.path.join(ns['ROOT'], HUB)
    doc = open(p, encoding='utf-8').read()
    write(HUB, doc.replace('</head>', ns['guide_ld'](g) + '</head>', 1))
    pages.append((HUB_URL, 'tools/sparkref/content/01-basics.txt'))

    STATS.update(chapters=len(PAGES), sections=n_topics, questions=len(PRACTICE) + len(INTERVIEW))
    print(f'spark guide: {len(PAGES)} pages, {n_topics} topics ({n_run} run examples), {len(PRACTICE)} practice, {len(INTERVIEW)} interview, '
          f'{len(INCIDENTS)} incidents, {len(CONFIGS)} configs, {n_f} functions, {len(PROJECTS)} projects, {len(CHEATS)} cheat sheets')
    return pages, search

def hub_headings():
    s = next(x for x in PAGES if x['slug'] == 'quick-reference')
    return [('Learning paths', 'paths'), ('How this guide was checked', 'how'), ('Sample data', 'sample-data')] + [(re.sub('[`*]', '', t['title']), t['id']) for t in s['topics']]

def hub_minutes():
    s = next(x for x in PAGES if x['slug'] == 'quick-reference')
    text = ' '.join(b for t in s['topics'] for _, _, b in t['parts'])
    return max(5, round(len(text.split()) / 200))

CALC = '''<section class="sp-calc" id="layout" aria-labelledby="layout-h"><h2 id="layout-h">Check an executor layout</h2>
<p>Enter a node type and an executor shape. The checker fits executors on the node, flags layouts that can never start, and builds a spark-submit line. It is arithmetic only: test the result on real data.</p>
<form class="sp-cform" hidden>
<label>Nodes <input type="number" name="nodes" value="10" min="1" max="2000"></label>
<label>Cores per node <input type="number" name="ncores" value="16" min="1" max="512"></label>
<label>Memory per node (GB) <input type="number" name="nmem" value="64" min="1" max="4096"></label>
<label>Reserved for OS: cores <input type="number" name="oscores" value="1" min="0" max="16"></label>
<label>Reserved for OS (GB) <input type="number" name="osmem" value="6" min="0" max="256"></label>
<label>Cores per executor <input type="number" name="ecores" value="5" min="1" max="64"></label>
<label>Executor memory (GB) <input type="number" name="emem" value="16" min="1" max="1024"></label>
<label>Overhead factor <input type="number" name="factor" value="0.10" min="0" max="1" step="0.05"></label>
<label>PySpark memory (GB) <input type="number" name="py" value="0" min="0" max="256"></label>
<label>Cores per task <input type="number" name="tcpus" value="1" min="1" max="64"></label>
</form>
<div class="sp-cout" aria-live="polite"></div>
<noscript><p>The checker needs JavaScript. The formulas are in the topic below and in the <a href="spark/cheat-sheets/#sizing-formulas">sizing cheat sheet</a>.</p></noscript>
<p class="py-doc">For a full sizing estimate from data volume and SLA, use the <a href="practice/spark-cluster-sizing/">cluster sizing calculator</a>.</p></section>'''
