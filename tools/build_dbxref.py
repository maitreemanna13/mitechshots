"""The two Databricks guides: static pages from tools/dbxref/ (Databricks & Delta Lake) and tools/dbxadv/ (Databricks Advanced &
Architecture). Content format: tools/dbxlib.py. Outputs of runnable code: tools/dbxrec.py (open-source Delta Lake, local).

Each guide keeps its old address as its hub ('Spark Databricks Reference.html', 'Databricks Advanced Reference.html'), so links,
bookmarks and progress keep working; links to sections of the old one-page guides are sent to their new page (REDIRECTS).
Page frame, progress, filters and search are shared with the Spark guide: assets/pyref.* and assets/sparkref.*.
"""
import hashlib, html, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_pyref as pr
import dbxlib

e = html.escape
esc = lambda s: html.escape(s, quote=False)
inline = dbxlib.inline
LVL = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Production': 4}
DOCS = 'https://docs.databricks.com/aws/en/'
RAN = 'Ran on open-source Delta Lake 3.3.3 with PySpark 3.5.10 (local mode, ANSI on). Databricks Runtime gives the same result unless the text says otherwise.'
LANG_NAME = {'python': 'Python', 'sql': 'SQL', 'yaml': 'YAML', 'bash': 'Shell', 'json': 'JSON', 'hcl': 'Terraform', 'text': 'Text', 'scala': 'Scala'}
SPARK_HUB = urllib.parse.quote('Apache Spark Reference.html')

def plain(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inline(x)))).strip()

def slugify(x):
    return re.sub(r'[^a-z0-9]+', '-', html.unescape(x).lower()).strip('-')

def lvl(level):
    return f'<span class="lvl lvl-{LVL[level]}">{level}</span>'

def flow(text):
    rows = []
    for line in dbxlib.lines_of(text):
        boxes = []
        for b in line.split(' -> '):
            name, _, note = b.partition(': ')
            boxes.append(f'<li><strong>{inline(name)}</strong>{f"<span>{inline(note)}</span>" if note else ""}</li>')
        rows.append('<ol class="sp-flow">' + ''.join(boxes) + '</ol>')
    return '<figure class="sp-diagram" aria-label="Diagram">' + ''.join(rows) + '</figure>'

def table_of(text, cls=''):
    return pr.table([dbxlib.split_cells(l) for l in text.split('\n') if l.strip()], cls) if cls else pr.table([dbxlib.split_cells(l) for l in text.split('\n') if l.strip()])

def points(text, cls, title):
    return f'<div class="{cls}"><h3>{title}</h3><ul>' + ''.join(f'<li>{inline(l)}</li>' for l in dbxlib.lines_of(text)) + '</ul></div>'


class Guide:
    def __init__(self, cfg):
        self.c = cfg
        self.g = dbxlib.Guide(os.path.join(HERE, cfg['dir']))
        self.PAGES = self.g.pages()
        self.PRACTICE = sorted(self.g.practice(), key=lambda q: LVL[q['level']])
        self.INTERVIEW = self.g.interview()
        self.INCIDENTS = self.g.incidents()
        self.CASES = self.g.cases()
        self.CHEATS = self.g.cheats()
        self.HUB, self.HUB_URL = cfg['hub'], urllib.parse.quote(cfg['hub'])
        self.BASE = cfg['base']
        self.TOPIC_PAGE = {t['id']: s for s in self.PAGES for t in s['topics']}
        self.SLUGS = {s['slug'] for s in self.PAGES}
        assert len(self.TOPIC_PAGE) == sum(len(s['topics']) for s in self.PAGES), 'topic ids must be unique in a guide'
        self.TABS = [(n, self.HUB_URL if u == '' else self.BASE + u) for n, u in cfg['tabs']]
        self.Q_URL = {q['slug']: f'{self.BASE}practice/{q["level"].lower()}/#{q["slug"]}' for q in self.PRACTICE}
        self.STATS = {}
        self.TAB_PAGES = self.tab_pages()
        self.READING = [u for i in range(len(self.TABS)) for _, u, s in self.TAB_PAGES[i] if s is not None]

    # ------------------------------------------------------------------ addresses
    def page_url(self, slug):
        return self.HUB_URL if slug == self.c['hub_slug'] else f'{self.BASE}{slug}/'

    def ref_url(self, ref, others=None):
        """'page#topic', 'topic', 'practice#slug', 'troubleshooting#id', 'cases#slug', 'interview', 'spark:<path>' or 'other:<ref>'."""
        if ref.startswith('spark:'):
            p = ref[6:]
            if p in ('', 'hub'):
                return SPARK_HUB
            path, _, anchor = p.partition('#')            # Spark guide pages are folders: always end with '/', no redirect
            return 'spark/' + path.rstrip('/') + '/' + (f'#{anchor}' if anchor else '')
        if ref.startswith('other:'):
            return others.ref_url(ref[6:]) if others else ''
        page, _, anchor = ref.partition('#')
        if page in self.SLUGS:
            assert not anchor or any(t['id'] == anchor for t in next(s for s in self.PAGES if s['slug'] == page)['topics']), ref
            return self.page_url(page) + (f'#{anchor}' if anchor else '')
        if page == 'practice':
            return self.Q_URL[anchor]
        if page == 'troubleshooting':
            assert not anchor or anchor in {i['id'] for i in self.INCIDENTS}, ref
            return self.BASE + 'troubleshooting/' + (f'#{anchor}' if anchor else '')
        if page == 'cases':
            assert not anchor or anchor in {c['slug'] for c in self.CASES}, ref
            return self.BASE + 'case-studies/' + (f'{anchor}/' if anchor else '')
        if page in ('interview', 'cheat-sheets'):
            return self.BASE + page + '/'
        assert not anchor and page in self.TOPIC_PAGE, (self.c['key'], ref)
        return self.page_url(self.TOPIC_PAGE[page]['slug']) + '#' + page

    def ref_title(self, ref, others=None):
        if ref.startswith('spark:'):
            return 'Apache Spark guide'
        if ref.startswith('other:'):
            return others.ref_title(ref[6:]) + ' (' + html.unescape(others.c['name']) + ')'
        page, _, anchor = ref.partition('#')
        tid = anchor or page
        if tid in self.TOPIC_PAGE:
            return next(t['title'] for t in self.TOPIC_PAGE[tid]['topics'] if t['id'] == tid)
        if page == 'practice':
            return next(q['title'] for q in self.PRACTICE if q['slug'] == anchor)
        if page == 'troubleshooting':
            return next((i['title'] for i in self.INCIDENTS if i['id'] == anchor), 'Production troubleshooting')
        if page == 'cases':
            return next((c['title'] for c in self.CASES if c['slug'] == anchor), 'Case studies')
        if page in self.SLUGS:
            return next(s['title'] for s in self.PAGES if s['slug'] == page)
        return {'interview': 'Interview questions', 'cheat-sheets': 'Cheat sheets'}[page]

    # ------------------------------------------------------------------ navigation
    def tab_pages(self):
        t = {i: [] for i in range(len(self.TABS))}
        for s in self.PAGES:
            t[s['tab']].append((s['short'], self.page_url(s['slug']), s))
        c = self.c
        if 'practice' in c['special']:
            i = c['special']['practice']
            t[i] = [('All exercises', f'{self.BASE}practice/', None)] + [(f'{x} ({n})', f'{self.BASE}practice/{x.lower()}/', None)
                                                                      for x in LVL for n in [sum(q['level'] == x for q in self.PRACTICE)] if n]
        if 'interview' in c['special']:
            t[c['special']['interview']] = [('All questions', f'{self.BASE}interview/', None)]
        if 'cheats' in c['special']:
            t[c['special']['cheats']] = [('All cheat sheets', f'{self.BASE}cheat-sheets/', None)]
        if 'troubleshooting' in c['special']:
            t[c['special']['troubleshooting']].insert(0, ('Incidents and fixes', f'{self.BASE}troubleshooting/', None))
        if 'cases' in c['special']:
            t[c['special']['cases']] = [('All case studies', f'{self.BASE}case-studies/', None)] + [(x['title'], f'{self.BASE}case-studies/{x["slug"]}/', None) for x in self.CASES]
        for i, label, u in c.get('extra_side', []):
            t[i].append((label, u, None))
        for slug, title, tab, _, _ in c.get('legacy', []):        # chapters of the old one-page guide, kept in full
            t[tab].append(('In depth: ' + title, f'{c["legacy_base"]}{slug}/', None))
        return t

    def sidebar(self, tab, current):
        rows = []
        for label, u, s in self.TAB_PAGES[tab]:
            here = u == current
            sub = ''
            if here and s is not None and len(s['topics']) > 1:
                sub = '<ul>' + ''.join(f'<li><a href="{u}#{t["id"]}" data-t="{s["slug"]}/{t["id"]}">{inline(t["title"])}</a></li>' for t in s['topics']) + '</ul>'
            rows.append(f'<li{" class=is-here" if here else ""}><a href="{u}"{" aria-current=page" if here else ""}>{esc(label)}</a>{sub}</li>')
        other = ''.join(f'<li><a href="{u}">{n}</a></li>' for i, (n, u) in enumerate(self.TABS) if i != tab)
        return (f'<nav class="py-side" id="py-side" aria-label="Topics"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
                f'<h2>{self.TABS[tab][0]}</h2><ol class="sp-side">{"".join(rows)}</ol><h2>Other tabs</h2><ol class="sp-other">{other}</ol></nav>')

    def tabs_html(self, current):
        return f'<nav class="py-tabs sp-tabs" aria-label="{e(html.unescape(self.c["name"]))} sections"><ul>' + ''.join(
            f'<li><a href="{u}"{" aria-current=page" if i == current else ""}>{n}</a></li>' for i, (n, u) in enumerate(self.TABS)) + '</ul></nav>'

    def prev_next(self, u):
        if u not in self.READING:
            return ''
        i = self.READING.index(u)
        title = lambda x: next(s['title'] for s in self.PAGES if self.page_url(s['slug']) == x)
        p = f'<a href="{self.READING[i - 1]}"><small>Previous</small>{esc(title(self.READING[i - 1]))}</a>' if i else '<span></span>'
        nxt = self.c['after_reading']
        n = (f'<a class="is-next" href="{self.READING[i + 1]}"><small>Next</small>{esc(title(self.READING[i + 1]))}</a>' if i + 1 < len(self.READING)
             else f'<a class="is-next" href="{self.BASE}{nxt[0]}"><small>Next</small>{nxt[1]}</a>')
        return f'<nav class="py-pn" aria-label="Pages">{p}{n}</nav>'

    # ------------------------------------------------------------------ building blocks
    def code(self, arg, body, outputs):
        lang, kind, why = dbxlib.code_arg(arg)
        name = LANG_NAME[lang]
        if kind == 'text' or lang not in ('python', 'sql'):
            return pr.code_block(body, name if lang != 'python' else 'Python')
        if kind == 'local':
            return pr.code_block(body, name, note=f'<p class="py-where"><strong>Not run here:</strong> {inline(why)}.</p>')
        out = outputs[dbxlib.key('run', lang + '\n' + body)]['out']
        return pr.code_block(body, name, out=out or '(no rows returned)', note=f'<p class="py-where">{RAN}</p>')

    def render_topic(self, s, t, outputs):
        parts, docs, more = [], [], None
        def close():
            nonlocal more
            if more is not None:
                parts.append(f'<details class="py-more"><summary>Deep dive{": " + inline(more[0]) if more[0] else ""}</summary>{"".join(more[1:])}</details>'); more = None
        tps = t['parts']
        k = 0
        while k < len(tps):
            tag, arg, b = tps[k]
            if tag not in ('more', 'morecode'):
                close()
            if tag == 'what':
                parts.append(f'<p class="py-what">{inline(b)}</p>')
            elif tag == 'avail':
                parts.append(f'<p class="dx-avail"><strong>Availability:</strong> {inline(b)}</p>')
            elif tag == 'alias':
                parts.append(f'<p class="dx-alias"><strong>Also called:</strong> {inline(b)}</p>')
            elif tag == 'why':
                parts.append(f'<p class="py-why"><strong>Why it matters:</strong> {inline(b)}</p>')
            elif tag == 'how':
                parts.append(f'<p class="sp-how"><strong>How it works:</strong> {inline(b)}</p>')
            elif tag == 'when':
                parts.append(f'<p class="sp-when"><strong>When to use:</strong> {inline(b)}</p>')
            elif tag == 'use':
                parts.append(f'<p class="dx-use"><strong>Production use case:</strong> {inline(b)}</p>')
            elif tag == 'tip':
                parts.append(f'<p class="py-tip"><strong>In production:</strong> {inline(b)}</p>')
            elif tag == 'flow':
                parts.append(flow(b))
            elif tag == 'code':
                nxt = tps[k + 1] if k + 1 < len(tps) else None
                l1 = dbxlib.code_arg(arg)
                if nxt and nxt[0] == 'code' and l1[0] == 'sql' and dbxlib.code_arg(nxt[1])[0] == 'python':
                    parts.append(f'<div class="dx-pair">{self.code(arg, b, outputs)}{self.code(nxt[1], nxt[2], outputs)}</div>')
                    k += 1
                else:
                    parts.append(self.code(arg, b, outputs))
            elif tag == 'table':
                parts.append(table_of(b))
            elif tag == 'bad':
                parts.append(points(b, 'py-bad', 'Common mistakes'))
            elif tag == 'best':
                parts.append(points(b, 'dx-best', 'Best practices'))
            elif tag == 'more':
                more = [arg.strip(), pr.paras(b.strip()) if b.strip() else '']
            elif tag == 'morecode':
                (more if more is not None else parts).append(self.code(arg, b, outputs))
            elif tag == 'q':
                qs = [[c.strip() for c in l.split(' || ', 1)] for l in dbxlib.lines_of(b)]
                parts.append('<div class="py-ask"><h3>Interview-ready answer</h3>' + ''.join(f'<details><summary>{inline(q[0])}</summary><p>{inline(q[1])}</p></details>' for q in qs) + '</div>')
            elif tag == 'doc':
                docs = [dbxlib.split_cells(l) for l in dbxlib.lines_of(b)]
            k += 1
        close()
        doc = ('<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u if u.startswith("http") else DOCS + u)}" target="_blank" rel="noopener">{inline(l)}</a>' for u, l in docs) + '</p>') if docs else ''
        url = self.page_url(s['slug']) + '#' + t['id']
        return (f'<section class="py-topic" id="{t["id"]}" data-key="t:{s["slug"]}/{t["id"]}" data-level="{t["level"]}" data-url="{url}" data-title="{e(plain(t["title"]))}">'
                f'<div class="py-thead"><h2>{inline(t["title"])}</h2>{lvl(t["level"])}</div>{"".join(parts)}{doc}<div class="py-acts">{pr.ACT_BTNS}</div></section>')

    def data_table(self, name, schema, rows):
        import ast
        cols = [c.split()[0] for c in re.split(r',\s*(?![^<]*>)', schema)]
        vals = []
        for r in rows:
            py = re.sub(r"\b(DATE|TIMESTAMP)'", "'", r)
            py = re.sub(r"\bNULL\b", 'None', re.sub(r"\bTRUE\b", 'True', re.sub(r"\bFALSE\b", 'False', py)))
            v = ast.literal_eval('(' + py + ',)')
            vals.append(['null' if x is None else (str(x).lower() if isinstance(x, bool) else str(x)) for x in v])
        return (f'<div class="sp-data"><div class="sp-dname"><code>{esc(name)}</code> <small>{esc(schema)}</small></div>'
                + pr.table([cols] + [[esc(x).replace('|', '&#124;') for x in r] for r in vals]) + '</div>')

    def render_question(self, q, n, rec, others):
        url = self.Q_URL[q['slug']]
        lang, kind, why = q['solution_arg']
        tags = ''.join(f'<span class="py-chip">{esc(t)}</span>' for t in q['tags'])
        data = ''.join(self.data_table(*d) for d in q['data'])
        if q['setup']:
            data += pr.code_block(q['setup'], LANG_NAME[q['setup_lang']]).replace(f'<span>{LANG_NAME[q["setup_lang"]]}</span>', '<span>Setup</span>', 1)
        if kind == 'run':
            r = rec[q['key']]
            want = (pr.table([r['cols']] + [[esc(x) for x in row] for row in r['rows']], 'sp-want') if r.get('cols') else f'<pre class="py-o" tabindex="0">{esc(r.get("stdout", ""))}</pre>')
            if r.get('cols') and r.get('stdout'):
                want = f'<pre class="py-o" tabindex="0">{esc(r["stdout"])}</pre>' + want
            src = '<p class="py-where">Produced by the solution on open-source Delta Lake 3.3.3 (local).</p>'
        else:
            ex = q['expect']
            want = pr.table([ex[0]] + [[esc(x) for x in row] for row in ex[1:]], 'sp-want')
            src = f'<p class="py-where"><strong>Expected result, not run here:</strong> {inline(why)}.</p>'
        sol = [pr.code_block(q['solution'], LANG_NAME[lang]).replace(f'<span>{LANG_NAME[lang]}</span>', f'<span>Solution ({LANG_NAME[lang]})</span>', 1)]
        if q.get('alt'):
            al = q['alt_arg'][0]
            sol.append(f'<h3>{"PySpark" if al == "python" else "SQL"} version</h3>' + pr.code_block(q['alt'], LANG_NAME[al]))
        sol.append(f'<h3>Explanation</h3><p>{inline(q["explain"])}</p>')
        sol.append(f'<h3>Production considerations</h3><p>{inline(q["prod"])}</p>')
        if kind == 'run':
            sol.append('<p class="py-where">The solution' + (' and the other version' if q.get('alt') and q['alt_arg'][1] == 'run' else '') + ' ran on open-source Delta Lake 3.3.3 and gave the expected output.</p>')
        sol.append(f'<p class="py-doc">Related topic: <a href="{self.ref_url(q["ref"], others)}">{inline(self.ref_title(q["ref"], others))}</a></p>')
        starter = (f'-- {q["title"]}\n-- Tables: {", ".join(d[0] for d in q["data"]) or "see the setup above"}\n\n' if lang == 'sql'
                   else f'# {q["title"]}\n# `spark` is ready in a Databricks notebook\n\n')
        nb = json.dumps({'name': q['slug'].replace('-', '_'), 'lang': lang, 'title': plain(q['title']), 'ask': plain(q['ask']),
                         'setup': '\n'.join(dbxlib.data_sql(*d) for d in q['data']) + ('\n' + q['setup'] if q['setup'] and q['setup_lang'] == 'sql' else ''),
                         'pysetup': q['setup'] if q['setup_lang'] == 'python' else ''}, ensure_ascii=False).replace('</', '<\\/')
        return (f'<article class="py-q sp-q" id="{q["slug"]}" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-url="{url}" data-title="{e(plain(q["title"]))}">'
                f'<div class="py-thead"><h2><span class="py-num">{n}.</span> {inline(q["title"])}</h2><span class="py-donebadge" hidden>✓ Completed</span></div>'
                f'<div class="py-meta">{lvl(q["level"])}{tags}<span class="py-chip">{LANG_NAME[lang]}</span></div><div class="py-qask"><p>{inline(q["ask"])}</p></div>'
                + (f'<h3 class="sp-h">Sample input</h3>{data}' if data else '') + f'<h3 class="sp-h">Expected output</h3>{want}{src}'
                f'<div class="sp-edit"><label class="py-elabel" for="ed-{q["slug"]}">Your code (run it in a Databricks notebook)</label>'
                f'<textarea id="ed-{q["slug"]}" class="py-editor sp-editor" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" wrap="off" rows="10">{esc(starter)}</textarea>'
                f'<div class="py-pacts sp-pacts" hidden><button type="button" class="py-act py-go sp-check">Check answer</button>'
                f'<button type="button" class="py-act sp-copy">Copy</button><button type="button" class="py-act sp-dl dx-nb">Download notebook</button><button type="button" class="py-act sp-reset">Reset</button></div>'
                f'<div class="sp-self" hidden></div><script type="application/json" class="dx-nbdata">{nb}</script></div>'
                + '<ol class="py-hints">' + ''.join(f'<li hidden>{inline(h)}</li>' for h in q['hints']) + '</ol>'
                + f'<details class="py-sol"><summary>Show solution</summary>{"".join(sol)}</details>'
                f'<div class="py-acts"><button type="button" class="py-act py-hintb" hidden>Show hint</button>{pr.ACT_BTNS}</div></article>')

    # ------------------------------------------------------------------ pages
    def build(self, ns, others=None):
        c = self.c
        head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
        SITE, BASE_URL, ORG, write = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['write']
        track = ns['TRACK']['data-engineering']
        outputs = self.g.outputs()
        pages, search = [], []
        n_topics = sum(len(s['topics']) for s in self.PAGES)
        n_run = sum(1 for s in self.PAGES for t in s['topics'] for tag, arg, _ in t['parts'] if tag in ('code', 'morecode') and dbxlib.code_arg(arg)[1] == 'run')
        n_local = sum(1 for s in self.PAGES for t in s['topics'] for tag, arg, _ in t['parts'] if tag in ('code', 'morecode') and dbxlib.code_arg(arg)[1] == 'local')
        A = os.path.join(HERE, 'sparkref', 'assets')
        css = open(os.path.join(A, 'sparkref.css'), encoding='utf-8').read()
        js = open(os.path.join(A, 'sparkref.js'), encoding='utf-8').read()
        dcss = open(os.path.join(HERE, 'dbxref', 'assets', 'dbx.css'), encoding='utf-8').read()
        djs = open(os.path.join(HERE, 'dbxref', 'assets', 'dbx.js'), encoding='utf-8').read()
        import design_system
        index = ([{'t': plain(t['title']), 'k': c['short'] + ' · ' + s['short'], 'u': self.page_url(s['slug']) + '#' + t['id'],
                   'w': ' '.join(re.findall(r'\w+', ' '.join(b for tag, _, b in t['parts'] if tag in ('what', 'alias'))))[:220]} for s in self.PAGES for t in s['topics']]
                 + [{'t': plain(q['title']), 'k': c['short'] + ' practice · ' + q['level'], 'u': self.Q_URL[q['slug']], 'w': ' '.join(q['tags'])} for q in self.PRACTICE]
                 + [{'t': plain(q['q']), 'k': c['short'] + ' interview · ' + q['cat'], 'u': f'{self.BASE}interview/#{q["id"]}', 'w': ''} for q in self.INTERVIEW]
                 + [{'t': i['title'], 'k': c['short'] + ' troubleshooting · ' + i['group'], 'u': f'{self.BASE}troubleshooting/#{i["id"]}', 'w': i['words'] + ' ' + plain(i['error'])[:160]} for i in self.INCIDENTS]
                 + [{'t': x['title'], 'k': c['short'] + ' case study', 'u': f'{self.BASE}case-studies/{x["slug"]}/', 'w': x['stack']} for x in self.CASES]
                 + [{'t': x['title'], 'k': c['short'] + ' cheat sheet', 'u': f'{self.BASE}cheat-sheets/#{x["id"]}', 'w': ''} for x in self.CHEATS])
        idx = json.dumps(index, ensure_ascii=False, separators=(',', ':'))
        v = hashlib.md5((css + js + dcss + djs + idx).encode('utf-8')).hexdigest()[:10]
        write(f'assets/{c["key"]}-index.json', idx)
        write('assets/dbx.css', dcss)
        write('assets/dbx.js', djs)
        tools = design_system.toolbar(f'assets/{c["key"]}-index.json?v={v}', f'Search the {html.unescape(c["name"])} guide', c['search'])
        GUIDE_URL = self.HUB_URL

        def page(path, title, desc, tab, body, crumbs, side=True, toc=None, ld_obj=None, file=None, ld_html=None, cls='', mt=None, extra_js=''):
            all_crumbs = [('Home', ''), (html.unescape(track['name']), f'{track["slug"]}.html'), (html.unescape(c['name']), GUIDE_URL)] + crumbs
            if path == GUIDE_URL:
                all_crumbs = all_crumbs[:3]
            crumb_html = ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
                (f'<a href="{u or "index.html"}">{esc(n)}</a>' if i < len(all_crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>') for i, (n, u) in enumerate(all_crumbs)) + '</nav>')
            mtp = json.dumps(dict({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'de'}, **(mt or {})), ensure_ascii=False).replace('</', '<\\/')
            extra = (f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
                     f'<link rel="stylesheet" href="assets/dbx.css?v={v}">\n')
            h = head(title, desc, extra, page=path, ld_html=ld_html if ld_html is not None else '')
            if ld_html is None:
                h = h.replace('</head>', (ld(ld_obj) if ld_obj else '') + ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
            toc_html = (f'<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{path}#{i}">{inline(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
            side_html = self.sidebar(tab, path) if side else ''
            grid = 'py-grid' + (' has-side' if side_html else '') + (' has-toc' if toc else '')
            doc = f'''{h}
<body class="py-page sp-page dx-page {cls}" data-track="de">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {self.tabs_html(tab)}
    {tools}
    <div class="{grid}">{side_html}<div class="py-body">
{body}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp}; window.MT_PYREF = {{ v: "{v}", key: "{c["store"]}", name: "{c["short"]}", items: ".py-topic, .py-q, .py-iq, .sp-inc" }};</script>
{extra_js}
{footer()}'''
            doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
            doc = doc.replace('</body>', f'<script src="assets/pyref.js?v={v}" defer></script>\n<script src="assets/sparkref.js?v={v}" defer></script>\n'
                                         f'<script src="assets/dbx.js?v={v}" defer></script>\n</body>')
            doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
            self.STATS['code'] = self.STATS.get('code', 0) + doc.count('<pre class="py-code')
            write(file or path + 'index.html', doc)

        def resource(title, desc, path, kind='LearningResource', **more):
            return dict({'@context': 'https://schema.org', '@type': kind, 'name': title, 'description': desc, 'url': BASE_URL + path, 'inLanguage': 'en',
                         'isAccessibleForFree': True, 'author': ORG, 'publisher': ORG, 'isPartOf': {'@type': 'WebPage', 'name': html.unescape(c['name']), 'url': BASE_URL + GUIDE_URL}}, **more)

        def content_body(s, top=''):
            links = ''.join(f'<li><a href="{e(self.ref_url(l[0], others) if ":" in l[0] or "#" in l[0] or l[0] in self.SLUGS else l[0])}">{inline(l[1])}</a></li>' for l in s['links'])
            rev = f'<section class="py-rev" aria-labelledby="revise"><h2 id="revise">Revise in two minutes</h2><ul>{"".join(f"<li>{inline(x)}</li>" for x in s["revise"])}</ul></section>' if s['revise'] else ''
            return f'''{top}
<div class="py-jump"><span class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</span><button type="button" class="py-act sp-openall" hidden>Expand all deep dives</button></div>
{f'<ul class="sp-links">{links}</ul>' if links else ''}
{rev}
{"".join(self.render_topic(s, t, outputs) for t in s["topics"])}
{self.prev_next(self.page_url(s["slug"]))}'''

        # reference pages
        for s in self.PAGES:
            if s['slug'] == c['hub_slug']:
                continue
            path = self.page_url(s['slug'])
            extra = c.get('inserts', {}).get(s['slug'], ('', '', ''))
            body = content_body(s, f'<h1 class="display">{esc(s["title"])}</h1>\n<p class="lead">{inline(s["intro"])}</p>')
            if extra[0]:
                body = body.replace('<section class="py-rev"', extra[0] + '<section class="py-rev"', 1) if '<section class="py-rev"' in body else body.replace('<section class="py-topic"', extra[0] + '<section class="py-topic"', 1)
            desc = re.sub(r'[`*]', '', f'{plain(s["intro"])} {len(s["topics"])} topics with examples, common mistakes and interview answers.')
            toc = ([(extra[1], extra[2])] if extra[0] else []) + ([('Revise in two minutes', 'revise')] if s['revise'] else []) + [(t['title'], t['id']) for t in s['topics']]
            tabn, tabu = self.TABS[s['tab']]
            page(path, f'{s["title"]} · {html.unescape(c["name"])} · {SITE}', desc, s['tab'], body, [(tabn, tabu), (s['short'], path)] if path != tabu else [(tabn, path)],
                 toc=toc, ld_obj=resource(s['title'], desc, path, 'TechArticle', headline=s['title'], teaches=[plain(t['title']) for t in s['topics']],
                                          image=BASE_URL + 'assets/og-image.png', datePublished=c['date']))
            pages.append((path, f'tools/{c["dir"]}/content/{s["file"]}'))
            search.append(dict(title=f'{c["short"]}: {s["title"]}', desc=', '.join(plain(t['title']) for t in s['topics'])[:400], topics=[c['short'], tabn], url=path, track=html.unescape(c['name']), key='de', q=1))

        # in-depth chapters of the old one-page guide
        for grp in c.get('legacy', []):
            import legacy_guides
            path = f'{c["legacy_base"]}{grp[0]}/'
            body, toc, _ = legacy_guides.body(ns, grp, html.unescape(c['name']), GUIDE_URL, c.get('legacy_file', legacy_guides.OLD))
            desc = f'{grp[1]}: {grp[4]}'
            page(path, f'{grp[1]} · {html.unescape(c["name"])} · {SITE}', desc, grp[2], body, [(self.TABS[grp[2]][0], self.TABS[grp[2]][1]), (grp[1], path)],
                 toc=toc, ld_obj=resource(grp[1], desc, path, 'TechArticle', headline=grp[1], image=BASE_URL + 'assets/og-image.png', datePublished=c['date']))
            pages.append((path, 'tools/guides/' + c.get('legacy_file', legacy_guides.OLD)))
            search.append(dict(title=f'{c["short"]} in depth: {grp[1]}', desc=grp[4], topics=[c['short'], self.TABS[grp[2]][0]], url=path, track=html.unescape(c['name']), key='de', q=1))

        # practice
        if self.PRACTICE:
            pt = c['special']['practice']
            SELF = ('<details class="py-more py-how"><summary>How checking works</summary><ul><li>Databricks can not run in this browser. Write your code here, '
                    'then run it in a Databricks notebook (Free Edition works for most exercises). <strong>Download notebook</strong> gives a notebook file with the sample data ready to import.</li>'
                    '<li><strong>Check answer</strong> is a self-assessment: compare your result with the expected output, then mark the exercise as completed.</li>'
                    '<li>Outputs marked as run were produced by the solution on open-source Delta Lake 3.3.3. Exercises that need Unity Catalog, Auto Loader, Lakeflow or Jobs show the expected result and say so.</li>'
                    '<li>Your code is saved in this browser only.</li></ul></details>')
            counts = {x: sum(q['level'] == x for q in self.PRACTICE) for x in LVL}
            num = {q['slug']: k for k, q in enumerate(self.PRACTICE, 1)}
            for x in [x for x in LVL if counts[x]]:
                path = f'{self.BASE}practice/{x.lower()}/'
                qs = [q for q in self.PRACTICE if q['level'] == x]
                body = f'''<h1 class="display">{x} exercises</h1>
<p class="lead">{len(qs)} hands-on exercises with sample input, expected output, hints, a solution, an explanation and production notes.</p>
<div class="py-jump"><span class="py-prog" data-keys="{e(",".join("q:" + q["slug"] for q in qs))}" data-total="{len(qs)}">{len(qs)} exercises</span></div>
{SELF}
{self.filters([])}
{"".join(self.render_question(q, num[q["slug"]], outputs, others) for q in qs)}
<p class="py-none" hidden>No exercise matches these filters.</p>'''
                desc = f'{len(qs)} {x.lower()} Databricks and Delta Lake exercises with sample data, expected output, hints and solutions.'
                page(path, f'{x} exercises · {html.unescape(c["name"])} · {SITE}', desc, pt, body, [(self.TABS[pt][0], f'{self.BASE}practice/'), (x, path)],
                     toc=[(f'{num[q["slug"]]}. {plain(q["title"])}', q['slug']) for q in qs], ld_obj=resource(f'{x} Databricks exercises', desc, path, learningResourceType='Exercise'))
                pages.append((path, f'tools/{c["dir"]}/practice/'))
                search.append(dict(title=f'{c["short"]} practice: {x}', desc=', '.join(plain(q['title']) for q in qs)[:600], topics=[c['short'], 'Practice'], url=path, track=html.unescape(c['name']), key='interview', q=1))
            path = f'{self.BASE}practice/'
            tags = sorted({t for q in self.PRACTICE for t in q['tags']})
            lists = ''.join(f'<section class="py-qgroup"><h2 id="{x.lower()}"><a href="{self.BASE}practice/{x.lower()}/">{x}</a> <small>{counts[x]}</small></h2><ul class="py-qlist">' + ''.join(
                f'<li class="py-qi" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-tag=" {e(" ".join(q["tags"]))} " data-url="{self.Q_URL[q["slug"]]}">'
                f'<a href="{self.Q_URL[q["slug"]]}"><span class="py-tick" aria-hidden="true"></span><strong>{num[q["slug"]]}. {inline(q["title"])}</strong><small>{esc(", ".join(q["tags"]))}</small>{lvl(q["level"])}</a></li>'
                for q in self.PRACTICE if q['level'] == x) + '</ul></section>' for x in LVL if counts[x])
            n_run_q = sum(q['solution_arg'][1] == 'run' for q in self.PRACTICE)
            body = f'''<h1 class="display">Hands-on practice</h1>
<p class="lead">{len(self.PRACTICE)} exercises: {", ".join(f"{counts[x]} {x.lower()}" for x in LVL if counts[x])}. {n_run_q} solutions ran on open-source Delta Lake; the rest need Databricks features and show the expected result.</p>
<div class="py-jump"><span class="py-prog" data-prefix="q:" data-total="{len(self.PRACTICE)}">{len(self.PRACTICE)} exercises</span><button type="button" class="btn btn-rust py-random" hidden>Give me a random one</button></div>
{SELF}
{self.filters([('level', 'Level', [(x, x) for x in LVL if counts[x]]), ('tag', 'Topic', [(t, t) for t in tags])])}
{lists}
<p class="py-none" hidden>No exercise matches these filters.</p>'''
            desc = f'{len(self.PRACTICE)} hands-on Databricks and Delta Lake exercises with sample data, expected output, hints, solutions and production notes.'
            page(path, f'Hands-on practice · {html.unescape(c["name"])} · {SITE}', desc, pt, body, [(self.TABS[pt][0], path)], ld_obj=resource('Databricks hands-on practice', desc, path, 'CollectionPage'))
            pages.append((path, f'tools/{c["dir"]}/practice/'))
            search.append(dict(title=f'{c["short"]} hands-on practice', desc=f'{len(self.PRACTICE)} exercises', topics=[c['short'], 'Practice'], url=path, track=html.unescape(c['name']), key='interview', q=1))

        # interview
        if self.INTERVIEW:
            it = c['special']['interview']
            path = f'{self.BASE}interview/'
            cats = list(dict.fromkeys(q['cat'] for q in self.INTERVIEW))
            roles = [r for r in dbxlib.ROLES if any(q['role'] == r for q in self.INTERVIEW)]
            def iv(q):
                more = f'<details class="py-more"><summary>{c["more_label"]}</summary>{pr.paras(q["more"])}</details>' if q['more'] else ''
                ans = ''.join(f'<p>{inline(l)}</p>' for l in q['a'].split('\n') if l.strip())
                return (f'<article class="py-iq" id="{q["id"]}" data-key="i:{q["id"]}" data-cat="{e(q["cat"])}" data-level="{q["level"]}" data-role="{e(q["role"])}" data-url="{path}#{q["id"]}" data-title="{e(plain(q["q"]))}">'
                        f'<h3>{inline(q["q"])}</h3><div class="py-meta">{lvl(q["level"])}<span class="py-chip">{esc(q["role"])}</span></div>'
                        f'<details class="py-ans"><summary>Show answer</summary>{ans}{more}<p class="py-doc">Read more: <a href="{self.ref_url(q["ref"], others)}">{inline(self.ref_title(q["ref"], others))}</a></p></details>'
                        f'<div class="py-acts">{pr.ACT_BTNS.replace("Mark as completed", "I can answer this")}</div></article>')
            body = f'''<h1 class="display">{c["iv_title"]}</h1>
<p class="lead">{len(self.INTERVIEW)} questions in {len(cats)} topics. Answer aloud first, then compare with the short answer; open the {c["more_label"].lower()} when you need more depth.</p>
<div class="py-jump"><span class="py-prog" data-prefix="i:" data-total="{len(self.INTERVIEW)}">{len(self.INTERVIEW)} questions</span>
<button type="button" class="btn btn-rust sp-rand" hidden>Random question</button><button type="button" class="btn btn-line sp-revise" aria-pressed="false" hidden>Revision mode</button><button type="button" class="py-act py-openall" hidden>Open all answers</button></div>
<div class="sp-card" hidden></div>
<form class="py-filters sp-ifilters" data-own aria-label="Filter the questions" hidden>
<label>Topic <select data-i="cat"><option value="">All</option>{"".join(f'<option>{esc(x)}</option>' for x in cats)}</select></label>
<label>Difficulty <select data-i="level"><option value="">All</option>{"".join(f'<option>{x}</option>' for x in LVL if any(q["level"] == x for q in self.INTERVIEW))}</select></label>
<label>Experience <select data-i="role"><option value="">All</option>{"".join(f'<option>{r}</option>' for r in roles)}</select></label>
<label>Status <select data-i="state"><option value="">All</option><option value="todo">Not yet</option><option value="done">I can answer</option><option value="bm">Bookmarked</option></select></label>
<label class="py-ftext">Text <input type="search" data-i="text" placeholder="e.g. MERGE"></label><output aria-live="polite"></output></form>
{"".join(f'<section class="py-role sp-icat"><h2 id="{slugify(x) if slugify(x) not in {q["id"] for q in self.INTERVIEW} else "cat-" + slugify(x)}">{esc(x)}</h2>' + "".join(iv(q) for q in self.INTERVIEW if q["cat"] == x) + "</section>" for x in cats)}
<p class="py-none" hidden>No question matches these filters.</p>'''
            desc = f'{len(self.INTERVIEW)} {plain(c["iv_title"])} with concise answers and detailed explanations.'
            page(path, f'{plain(c["iv_title"])} · {SITE}', desc, it, body, [(self.TABS[it][0], path)], toc=[(x, slugify(x)) for x in cats],
                 ld_obj={'@context': 'https://schema.org', '@type': 'FAQPage', 'name': plain(c['iv_title']), 'url': BASE_URL + path,
                         'mainEntity': [{'@type': 'Question', 'name': plain(q['q']), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(q['a'].replace('\n', ' '))}} for q in self.INTERVIEW]})
            pages.append((path, f'tools/{c["dir"]}/interview.txt'))
            search.append(dict(title=plain(c['iv_title']), desc=', '.join(plain(q['q']) for q in self.INTERVIEW)[:900], topics=[c['short'], 'Interview'], url=path, track=html.unescape(c['name']), key='interview', q=1))

        # troubleshooting
        if self.INCIDENTS:
            tt = c['special']['troubleshooting']
            path = f'{self.BASE}troubleshooting/'
            groups = list(dict.fromkeys(i['group'] for i in self.INCIDENTS))
            F = [('see', 'Symptoms'), ('error', 'Representative error'), ('cause', 'Root causes'), ('check', 'Investigation steps'), ('where', 'Where to look (UI or system table)'),
                 ('now', 'Immediate recovery'), ('fix', 'Permanent solution'), ('prevent', 'Prevention')]
            def inc(i):
                rows = ''.join(f'<div><dt>{n}</dt><dd>{"<code>" + esc(i[k]) + "</code>" if k == "error" else inline(i[k])}</dd></div>' for k, n in F if not (k == 'error' and i[k] == '-'))
                cd = pr.code_block(i['code'], LANG_NAME.get(i['lang'], 'Text')).replace(f'<span>{LANG_NAME.get(i["lang"], "Text")}</span>', f'<span>Fix ({LANG_NAME.get(i["lang"], "Text")})</span>', 1) if i.get('code') else ''
                return (f'<details class="sp-inc" id="{i["id"]}" data-key="x:{i["id"]}" data-group="{e(i["group"])}" data-url="{path}#{i["id"]}" data-title="{e(i["title"])}" data-words="{e(i["words"])}">'
                        f'<summary><strong>{esc(i["title"])}</strong><span>{inline(i["incident"])}</span></summary>'
                        f'<dl class="sp-fields">{rows}</dl>{cd}<div class="py-say"><strong>Interview-ready explanation</strong><p>{inline(i["say"])}</p></div>'
                        f'<p class="py-doc">Read more: <a href="{self.ref_url(i["ref"], others)}">{inline(self.ref_title(i["ref"], others))}</a></p><div class="py-acts">{pr.ACT_BTNS}</div></details>')
            body = f'''<h1 class="display">Production troubleshooting</h1>
<p class="lead">{len(self.INCIDENTS)} Databricks production incidents across {len(groups)} components. Search by error text or symptom, or filter by component.</p>
<form class="py-filters sp-tsearch" data-own aria-label="Search the incidents" hidden><label class="py-ftext">Error or symptom <input type="search" id="sp-tq" placeholder="e.g. ConcurrentAppendException, PERMISSION_DENIED"></label>
<label>Component <select id="sp-tg"><option value="">All</option>{"".join(f'<option>{esc(g)}</option>' for g in groups)}</select></label><output id="sp-tn" aria-live="polite"></output></form>
<div class="py-jump"><span class="py-prog" data-prefix="x:" data-total="{len(self.INCIDENTS)}">{len(self.INCIDENTS)} incidents</span><button type="button" class="py-act sp-openall" data-sel=".sp-inc" hidden>Expand all</button></div>
{"".join(f'<section class="sp-igroup"><h2 id="{slugify(g)}">{esc(g)}</h2>' + "".join(inc(i) for i in self.INCIDENTS if i["group"] == g) + "</section>" for g in groups)}
<p class="py-none" hidden>No incident matches. Try a shorter word.</p>
<p class="py-where">Error messages are representative: exact wording differs between Databricks Runtime versions.</p>'''
            desc = f'{len(self.INCIDENTS)} Databricks production incidents with symptoms, errors, root causes, investigation, recovery, fixes and prevention. Searchable.'
            page(path, f'Databricks production troubleshooting · {SITE}', desc, tt, body, [(self.TABS[tt][0], path)], toc=[(g, slugify(g)) for g in groups],
                 ld_obj=resource('Databricks production troubleshooting', desc, path))
            pages.append((path, f'tools/{c["dir"]}/incidents.txt'))
            search.append(dict(title='Databricks production troubleshooting', desc=', '.join(i['title'] for i in self.INCIDENTS)[:700], topics=[c['short'], 'Troubleshooting'], url=path, track=html.unescape(c['name']), key='de', q=1))

        # case studies
        if self.CASES:
            ct = c['special']['cases']
            PART = [('req', 'Business requirements'), ('nfr', 'Non-functional requirements'), ('flow', 'Architecture'), ('tech', 'Technology selection'),
                    ('decisions', 'Design decisions'), ('dataflow', 'Data flow'), ('model', 'Data modelling'), ('security', 'Security'), ('governance', 'Governance'),
                    ('quality', 'Data quality'), ('scale', 'Scalability'), ('cost', 'Cost considerations'), ('failure', 'Failure handling'), ('dr', 'Disaster recovery'),
                    ('tradeoffs', 'Trade-offs'), ('code', 'Implementation sketch'), ('say', 'Interview-ready explanation')]
            for k, x in enumerate(self.CASES):
                path = f'{self.BASE}case-studies/{x["slug"]}/'
                out = []
                for tag, title in PART:
                    its = [(a, b) for t, a, b in x['parts'] if t == tag]
                    if not its:
                        continue
                    h = ''
                    for a, b in its:
                        if tag == 'flow':
                            h += flow(b)
                        elif tag == 'code':
                            h += pr.code_block(b, LANG_NAME[a.split()[0] if a else 'text'])
                        elif tag in ('tech', 'decisions', 'tradeoffs') and b.lstrip().startswith(('| ', '|')) is False and ' | ' in b.split('\n')[0]:
                            h += table_of(b)
                        else:
                            lines = [l for l in b.split('\n') if l.strip()]
                            h += ('<ul>' + ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in lines) + '</ul>') if lines and all(l.startswith('- ') for l in lines) else pr.paras((a + '\n' + b).strip())
                    out.append(f'<section class="sp-part"><h2 id="{tag}">{title}</h2>{h}</section>')
                nav = (f'<nav class="py-pn"><a href="{self.BASE}case-studies/{self.CASES[k - 1]["slug"]}/"><small>Previous</small>{esc(self.CASES[k - 1]["title"])}</a>' if k else f'<nav class="py-pn"><a href="{self.BASE}case-studies/"><small>All</small>Case studies</a>') + \
                      (f'<a class="is-next" href="{self.BASE}case-studies/{self.CASES[k + 1]["slug"]}/"><small>Next</small>{esc(self.CASES[k + 1]["title"])}</a></nav>' if k + 1 < len(self.CASES) else f'<a class="is-next" href="{self.BASE}interview/"><small>Next</small>Interview questions</a></nav>')
                body = f'''<h1 class="display">{esc(x["title"])}</h1>
<p class="lead">{inline(x["summary"])}</p>
<p class="py-counts"><span class="py-chip">{esc(x["stack"])}</span></p>
{"".join(out)}
{nav}'''
                desc = re.sub(r'[`*]', '', f'Databricks system design case study: {plain(x["summary"])}')[:300]
                page(path, f'{x["title"]} · Databricks case study · {SITE}', desc, ct, body, [(self.TABS[ct][0], f'{self.BASE}case-studies/'), (x['title'], path)],
                     toc=[(t, tag) for tag, t in PART if any(y == tag for y, _, _ in x['parts'])], ld_obj=resource(x['title'], desc, path, 'TechArticle', headline=x['title'], image=BASE_URL + 'assets/og-image.png', datePublished=c['date']))
                pages.append((path, f'tools/{c["dir"]}/cases.txt'))
                search.append(dict(title=f'Databricks case study: {x["title"]}', desc=plain(x['summary']), topics=[c['short'], 'System design'], url=path, track=html.unescape(c['name']), key='de', q=1))
            path = f'{self.BASE}case-studies/'
            cards = ''.join(f'<li><a href="{self.BASE}case-studies/{x["slug"]}/"><strong>{k}. {esc(x["title"])}</strong><span>{inline(x["summary"])}</span><small>{esc(x["stack"])}</small></a></li>' for k, x in enumerate(self.CASES, 1))
            body = f'''<h1 class="display">System design and case studies</h1>
<p class="lead">{len(self.CASES)} senior-level scenarios. Each covers requirements, an architecture diagram, technology choices, data flow and modelling, security, governance, quality, scale, cost, failure handling, disaster recovery, trade-offs and an interview-ready summary.</p>
<ul class="py-cards sp-pcards">{cards}</ul>'''
            desc = f'{len(self.CASES)} Databricks lakehouse system design case studies for senior data engineers and architects.'
            page(path, f'Databricks system design case studies · {SITE}', desc, ct, body, [(self.TABS[ct][0], path)], side=False, ld_obj=resource('Databricks system design case studies', desc, path, 'CollectionPage'))
            pages.append((path, f'tools/{c["dir"]}/cases.txt'))

        # cheat sheets
        if self.CHEATS:
            ch = c['special']['cheats']
            path = f'{self.BASE}cheat-sheets/'
            def sheet(x):
                parts = []
                for tag, arg, b in x['parts']:
                    if tag == 'group':
                        parts.append(f'<h3>{inline((arg + " " + b).strip())}</h3>')
                    elif tag == 'table':
                        parts.append(table_of(b))
                    elif tag == 'list':
                        parts.append('<ul>' + ''.join(f'<li>{inline(l)}</li>' for l in dbxlib.lines_of(b)) + '</ul>')
                    elif tag == 'code':
                        parts.append(pr.code_block(b, LANG_NAME[arg.split()[0] if arg else 'text']))
                    else:
                        parts.append(pr.paras((arg + '\n' + b).strip()))
                return (f'<section class="py-sheet sp-sheet" id="{x["id"]}"><h2>{esc(x["title"])}</h2>{"".join(parts)}'
                        f'<p class="py-doc">More: <a href="{self.ref_url(x["ref"], others)}">{inline(self.ref_title(x["ref"], others))}</a></p></section>')
            body = f'''<h1 class="display">Cheat sheets</h1>
<p class="lead">{len(self.CHEATS)} compact sheets on one page, including <a href="{path}#{c["thirty"]}">{esc(next(x["title"] for x in self.CHEATS if x["id"] == c["thirty"]))}</a>. Search them, or print them.</p>
<div class="py-jump"><label class="py-csearch" hidden>Find in the sheets <input type="search" id="sp-cfind" data-rows=".sp-sheet tbody tr, .sp-sheet li, .sp-sheet .py-ex" placeholder="e.g. VACUUM, GRANT, cloudFiles"></label><output id="sp-ccount" aria-live="polite"></output><button type="button" class="btn btn-line py-print" hidden>Print</button></div>
{"".join(sheet(x) for x in self.CHEATS)}'''
            desc = f'{html.unescape(c["name"])} cheat sheets: ' + ', '.join(x['title'] for x in self.CHEATS)[:240] + '.'
            page(path, f'Cheat sheets · {html.unescape(c["name"])} · {SITE}', desc, ch, body, [(self.TABS[ch][0], path)], side=False, toc=[(x['title'], x['id']) for x in self.CHEATS],
                 ld_obj=resource(f'{html.unescape(c["name"])} cheat sheets', desc, path), cls='py-cheat')
            pages.append((path, f'tools/{c["dir"]}/cheats.txt'))
            search.append(dict(title=f'{c["short"]} cheat sheets', desc=', '.join(x['title'] for x in self.CHEATS), topics=[c['short'], 'Cheat sheet'], url=path, track=html.unescape(c['name']), key='de', q=1))

        # hub
        g = next(x for x in ns['GUIDES'] if x[0] == self.HUB)
        s = next(x for x in self.PAGES if x['slug'] == c['hub_slug'])
        setup = self.g.setup()
        n_run_q = sum(q['solution_arg'][1] == 'run' for q in self.PRACTICE)
        checked = (f'<ul><li>{n_run} examples{f" and {n_run_q} practice solutions" if n_run_q else ""} ran on open-source Delta Lake 3.3.3 with PySpark 3.5.10; the output under each one is the real result. '
                   f'Local paths in outputs are shortened.</li><li>{n_local} examples need Databricks (Unity Catalog, Auto Loader, Lakeflow, Jobs, Photon, dbutils) or a cloud service and are labelled <strong>Not run here</strong>.</li>'
                   '<li>Product names, defaults and availability were checked against the official Databricks documentation (AWS edition) in December 2026; Azure and GCP differences are noted. '
                   'Older names are kept as searchable aliases. Preview features are marked.</li><li>Prices and sizes are illustrative assumptions you can edit, not quotes.</li></ul>')
        # links to a chapter of the old one-page guide (#chapter or #chapter--section) go to the page that now holds it
        redirect = ('<script>(function(){var m=' + json.dumps(self.redirects(), separators=(',', ':')) +
                    ',h=decodeURIComponent(location.hash.slice(1)),c=h.split("--")[0];'
                    'if(h&&m[c]&&!document.getElementById(h))location.replace(m[c]+"#"+encodeURIComponent(h));})();</script>')
        top = f'''<h1 class="display">{esc(html.unescape(c["name"]))} <span>{esc(c["sub"])}</span></h1>
<p class="lead">{c["intro"]}</p>
<div class="py-jump"><a class="btn btn-rust" href="{GUIDE_URL}#{s["topics"][0]["id"]}">Start learning</a>{"".join(f'<a class="btn btn-line" href="{u}">{n}</a>' for n, u in c["hub_buttons"])}</div>
<div class="sp-continue" hidden></div>
<div class="py-stats" data-total-t="{n_topics}" data-total-q="{len(self.PRACTICE)}" hidden></div>
<h2 id="paths">Learning paths</h2>{pr.table(c["paths"])}
<h2 id="how">How this guide was checked</h2>{checked}
{f'<h2 id="sample-data">Sample data used by the examples</h2><p>The runnable examples start from these banking tables. Run the script once in a notebook (on Databricks, inside a schema such as <code>bank.core</code>).</p>' + pr.code_block(setup, "SQL") if setup else ""}
<h2 id="basics">{esc(s["title"])}</h2>'''
        body = content_body(s, top)
        desc = html.unescape(g[2])
        page(self.HUB_URL, f'{html.unescape(c["name"])}: {c["title_tail"]} · {SITE}', desc, 0, body, [], ld_html='', file=self.HUB, mt={'url': self.HUB, 'title': html.unescape(c['name'])},
             toc=[('Learning paths', 'paths'), ('How this guide was checked', 'how')] + ([('Sample data', 'sample-data')] if setup else []) + ([('Revise in two minutes', 'revise')] if s['revise'] else []) + [(t['title'], t['id']) for t in s['topics']],
             extra_js=redirect)
        p = os.path.join(ns['ROOT'], self.HUB)
        doc = open(p, encoding='utf-8').read()
        write(self.HUB, doc.replace('</head>', ns['guide_ld'](g) + '</head>', 1))
        pages.append((self.HUB_URL, f'tools/{c["dir"]}/content/{s["file"]}'))
        self.STATS.update(chapters=len(self.PAGES), sections=n_topics, questions=len(self.PRACTICE) + len(self.INTERVIEW))
        print(f'{c["key"]}: {len(self.PAGES)} pages, {n_topics} topics ({n_run} run, {n_local} not run), {len(self.PRACTICE)} exercises ({n_run_q} run), '
              f'{len(self.INTERVIEW)} interview, {len(self.INCIDENTS)} incidents, {len(self.CASES)} case studies, {len(self.CHEATS)} cheat sheets')
        return pages, search

    def filters(self, selects):
        sel = lambda name, label, opts: (f'<label>{label} <select data-f="{name}"><option value="">All</option>' + ''.join(f'<option value="{e(v)}">{esc(n)}</option>' for v, n in opts) + '</select></label>')
        return ('<form class="py-filters" aria-label="Filter the exercises" hidden>' + ''.join(sel(*x) for x in selects)
                + sel('state', 'Status', [('todo', 'Not completed'), ('done', 'Completed'), ('bm', 'Bookmarked')])
                + '<label class="py-ftext">Text <input type="search" data-f="text" placeholder="e.g. MERGE"></label><output aria-live="polite"></output></form>')

    def redirects(self):
        """old chapter id -> new page"""
        if self.c.get('legacy') is None:
            return {}
        import legacy_guides
        return legacy_guides.WANT[self.c.get('legacy_file', legacy_guides.OLD)]

    def hub_headings(self):
        s = next(x for x in self.PAGES if x['slug'] == self.c['hub_slug'])
        heads = [('Learning paths', 'paths'), ('How this guide was checked', 'how')] + [(re.sub('[`*]', '', t['title']), t['id']) for t in s['topics']]
        # headings of the old one-page guide still resolve (the hub sends them to their new page), so quizzes and roadmaps that link to them stay valid
        if self.c.get('legacy') is not None:
            import legacy_guides
            have = {h for _, h in heads}
            heads += [(t, i) for t, i in legacy_guides.old_headings(legacy_guides.NS, self.c.get('legacy_file', legacy_guides.OLD)) if i not in have]
        return heads

    def hub_minutes(self):
        s = next(x for x in self.PAGES if x['slug'] == self.c['hub_slug'])
        return max(5, round(len(' '.join(b for t in s['topics'] for _, _, b in t['parts']).split()) / 200))


# ---------------------------------------------------------------------- the two guides
from dbx_config import CONFIGS           # noqa: E402  (tabs, paths, texts of each guide)

GUIDES = [Guide(c) for c in CONFIGS if c.get('on')]
HUBS = {g.HUB: g for g in GUIDES}          # for build_site: STATIC_HUBS (hub_headings, hub_minutes)

def build(ns):
    pages, search = [], []
    for g in GUIDES:
        other = next((x for x in GUIDES if x is not g), None)
        p, s = g.build(ns, other)
        pages += p; search += s
    return pages, search
