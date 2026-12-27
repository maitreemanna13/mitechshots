"""GenAI & Applied AI Engineering masterclass hub (genai-engineering/): an overview, the learning roadmap with role-based plans, one page
per live module, and a progress page.

The hub curates. Machine learning and data science chapters live in the Learn section (Data Science & ML guides, tools/ml_cards.py);
GenAI chapters live in the Generative AI guides and the AI system design pages. Every chapter link is checked against the guide source
or the built page before anything is written. A tab exists only for a module with real chapters (no empty tabs).
Progress uses the site's store (assets/progress.js, MT_P): chapter and stage ticks are completed topics, so they appear in My learning.
"""
import hashlib, html, json, os, re

from genai import content as C

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 'genai-engineering/'
NAME = 'GenAI Engineering Masterclass'
REVIEWED = '27 December 2026'
esc = lambda s: html.escape(s, quote=False)

PAGES = ([('', 'Overview'), ('roadmap/', 'Learning Roadmap')]
         + [(C.MODULES[k]['slug'], C.MODULES[k]['tab']) for k in C.MODULE_ORDER]
         + [('progress/', 'My Progress')])


def url(slug=''):
    return BASE + slug


def build(ns):
    head, header, footer, ld, breadcrumb_ld, write, icon = (ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld'],
                                                          ns['write'], ns['icon'])
    ROOT = ns['ROOT']
    import design_system

    # ------------------------------------------------------------ link resolution, checked before writing
    guide_ids, page_ids, errors = {}, {}, []

    def ids_of(text):
        return set(re.findall(r'\bid="([^"]+)"', text))

    def link(target):
        """(guide file, anchor) or a site path with an optional #anchor -> address; records an error if it does not exist."""
        if isinstance(target, tuple):
            f, a = target
            if f not in guide_ids:
                p = os.path.join(HERE, 'guides', f)
                guide_ids[f] = ids_of(open(p, encoding='utf-8').read()) if os.path.exists(p) else None
            if guide_ids[f] is None:
                errors.append(f'no guide {f}')
            elif a and a not in guide_ids[f]:
                errors.append(f'no section {f}#{a}')
            return f.replace(' ', '%20') + (f'#{a}' if a else '')
        path, _, a = target.partition('#')
        if path.startswith(BASE):
            if path[len(BASE):] not in [s for s, _ in PAGES]:
                errors.append(f'no hub page {target}')
            return target
        if path not in page_ids:
            p = os.path.join(ROOT, path, 'index.html') if path.endswith('/') or not path else os.path.join(ROOT, path)
            page_ids[path] = ids_of(open(p, encoding='utf-8').read()) if os.path.exists(p) else None
        if page_ids[path] is None:
            errors.append(f'no page {path}')
        elif a and a not in page_ids[path]:
            errors.append(f'no anchor {target}')
        return target

    def a(label, target):
        return f'<a href="{html.escape(link(target))}">{label}</a>'

    # ------------------------------------------------------------ shared pieces
    def tick(tid, title, target_url, label='Done'):
        return (f'<label class="ge-tick" hidden><input type="checkbox" data-topic="{tid}" data-title="{html.escape(title)}" '
                f'data-url="{html.escape(target_url)}"> {label}</label>')

    def chapter_list(key, m):
        rows = []
        for i, (title, what, target) in enumerate(m['chapters'], 1):
            u = link(target)
            rows.append(f'<li class="ge-ch"><span class="ge-n">{i:02d}</span><div><a href="{html.escape(u)}"><strong>{esc(title)}</strong></a>'
                        f'<p>{esc(what)}</p></div>{tick(f"ge-{key}-{i}", title, u)}</li>')
        return f'<ol class="ge-chs" data-mod="{key}">' + ''.join(rows) + '</ol>'

    def road(compact=False):
        items = []
        for s in C.STAGES:
            href = f'{url("roadmap/")}#stage-{s["key"]}'
            items.append(f'<li class="ge-st ge-c{s["col"]}"><a href="{href}"><strong>{s["title"]}</strong><span>{s["topics"]}</span></a></li>')
        return f'<ol class="ge-road{" is-compact" if compact else ""}" aria-label="Recommended GenAI Engineer learning roadmap">' + ''.join(items) + '</ol>'

    tab_items = [(lbl, url(slug)) for slug, lbl in PAGES]

    def tabs_html(n):
        lis = ''.join(f'<li><a href="{u}"{" aria-current=page" if i == n else ""}>{icon("book", 16)}<span>{lbl}</span></a></li>'
                      for i, (lbl, u) in enumerate(tab_items))
        return f'<nav class="ge-tabs" aria-label="{NAME} sections"><ul>{lis}</ul></nav>'

    # ------------------------------------------------------------ pages
    pages_out, search = [], []
    css = open(os.path.join(HERE, 'genai', 'genai.css'), encoding='utf-8').read()
    js = open(os.path.join(HERE, 'genai', 'genai.js'), encoding='utf-8').read()
    deps = ''.join(open(p, encoding='utf-8').read() for p in (os.path.join(HERE, 'pyref', 'assets', 'pyref.css'),
                                                             os.path.join(HERE, 'sysdesign', 'sysdesign.css')))
    v = hashlib.md5((css + js + deps).encode('utf-8')).hexdigest()[:10]
    docs = []

    def page(n, title, desc, h1, lead, body, toc=()):
        slug, lbl = PAGES[n]
        path = url(slug)
        crumbs = [('Home', ''), ('Generative AI', 'gen-ai.html'), (NAME, url())] + ([(html.unescape(lbl), path)] if n else [])
        crumb_html = design_system.crumbs([(esc(x), y) for x, y in crumbs])
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title, 'track': 'genai'}, ensure_ascii=False).replace('</', '<\\/')
        extra = (f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sysdesign.css?v={v}">\n'
                 f'<link rel="stylesheet" href="assets/genai.css?v={v}">\n')
        h = head(title, desc, extra, page=path).replace('</head>', ld(breadcrumb_ld(crumbs)) + '</head>', 1)
        toc_html = ('<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>'
                    + ''.join(f'<li><a href="{path}#{i}">{esc(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        doc = f'''{h}
<body class="py-page ge-page" data-track="genai">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs_html(n)}
    {design_system.toolbar(near=path, topics=False)}
    <div class="py-grid{' has-toc' if toc else ''}"><div class="py-body">
<article class="gd"><h1 class="display">{h1[0]} <span>{h1[1]}</span></h1><p class="lead">{lead}</p>
{body}
<p class="ge-reviewed">Last reviewed {REVIEWED}.</p></article>
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp};</script>
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/genai.js?v={v}" defer></script>\n</body>', 1)
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        assert '&lt;a ' not in doc, f'escaped link markup on {path}'
        docs.append((path, doc))
        search.append(dict(title=title, desc=desc[:300], topics=['GenAI', 'Machine learning'], url=path, track=NAME, key='genai', q=1))

    # ---- overview
    live = [C.MODULES[k] for k in C.MODULE_ORDER]
    status_rows = ''.join(
        f'<tr><td>{s["title"]}</td><td>{s["topics"]}</td><td>'
        + (', '.join(f'<a href="{url(C.MODULES[k]["slug"])}">{C.MODULES[k]["tab"]}</a>' for k in s['mods']) if s['mods'] else 'Starter chapters on the roadmap')
        + (' <span class="ge-chip">more planned</span>' if s.get('next') else '') + '</td></tr>' for s in C.STAGES)
    overview = f'''
<section id="start"><h2>How to use this masterclass</h2>
<ol class="ge-steps">
<li><strong>Pick your path.</strong> The <a href="{url('roadmap/')}#roles">learning roadmap</a> has plans for seven roles over 30, 60, 90 or 180 days. Tick what you already know and the plan shrinks.</li>
<li><strong>Learn module by module.</strong> Each tab lists the chapters in order, with what you will learn in each. Chapters open the guide section that teaches it.</li>
<li><strong>Run the code.</strong> Examples in the Data Science &amp; ML guides were executed when the page was built, and the output shown is the real output.</li>
<li><strong>Track progress.</strong> Tick chapters as you finish them. <a href="{url('progress/')}">My Progress</a> shows completion by module, and the ticks also appear in <a href="my-learning.html#progress">My learning</a>.</li>
</ol></section>
<section id="where"><h2>Where the material lives</h2>
<p>Machine learning and data science chapters are guides in the Learn section's <a href="data-science.html">Data Science &amp; ML</a> track, so they can be read on their own as well as here. GenAI chapters come from the <a href="gen-ai.html">Generative AI</a> track and the <a href="system-design/ai-genai-design/">AI system design</a> pages. This hub orders them into a path and does not repeat them.</p></section>
<section id="status"><h2>What is covered today</h2>
<p>The masterclass is being built module by module, foundations first. This table is updated as modules are added.</p>
<div class="table-wrap"><table class="ge-tbl"><thead><tr><th>Stage</th><th>Topics</th><th>Where to learn it</th></tr></thead><tbody>{status_rows}</tbody></table></div></section>
<section id="related"><h2>Related</h2>
<ul><li><a href="roadmaps/generative-ai-engineer/">Generative AI Engineer roadmap</a> (the shorter, topic-based roadmap)</li>
<li><a href="quizzes/generative-ai/">Generative AI quiz</a></li>
<li><a href="{C.FG}roles/#ai-ml-engineer">FAANG preparation for AI / ML engineers</a></li></ul></section>'''
    page(0, 'GenAI & Applied AI Engineering Masterclass: beginner to FAANG level',
         'A free GenAI and applied AI engineering masterclass: maths for AI, machine learning engineering, LLM engineering, embeddings, RAG, agents and AI '
         'system design, with role-based roadmaps and progress tracking.',
         ('GenAI &amp; Applied AI', 'Engineering Masterclass'),
         'One path from Python and maths to production GenAI systems and senior AI interviews, for GenAI, ML and forward deployed engineers and AI architects. '
         'Free, with tested code and no sign-up.',
         overview, [('How to use this masterclass', 'start'), ('Where the material lives', 'where'), ('What is covered today', 'status'), ('Related', 'related')])

    # ---- roadmap
    stage_secs = []
    for i, s in enumerate(C.STAGES, 1):
        tid = f'ge-stage-{s["key"]}'
        where = [f'<a href="{url(C.MODULES[k]["slug"])}">{C.MODULES[k]["tab"]} module</a> ({len(C.MODULES[k]["chapters"])} chapters)' for k in s['mods']]
        where += [a(lbl, t) for lbl, t in s['res']]
        nxt = f'<p class="ge-next"><strong>Coming next:</strong> {esc(s["next"])}</p>' if s.get('next') else ''
        stage_secs.append(
            f'<section class="ge-stage ge-c{s["col"]}" id="stage-{s["key"]}"><h3><span class="ge-sn">{i}</span>{s["title"]}</h3>'
            f'<p class="ge-meta">{s["topics"]} · about {s["hours"]} hours from scratch</p>'
            f'<ul>' + ''.join(f'<li>{w}</li>' for w in where) + '</ul>' + nxt
            + f'<div class="ge-acts">{tick(tid, html.unescape(s["title"]), url("roadmap/") + "#stage-" + s["key"], "Completed")}'
            f'<label class="ge-skip" hidden><input type="checkbox" data-skip="{s["key"]}"> I already know this</label></div></section>')
    role_opts = ''.join(f'<option value="{r["key"]}">{esc(r["name"])}</option>' for r in C.ROLES)
    role_static = ''.join(
        f'<details class="ge-role" id="role-{r["key"]}"><summary><strong>{esc(r["name"])}</strong> · about {sum(r["hours"].values())} hours</summary>'
        f'<p>{esc(r["who"])}</p><p><strong>Prerequisites:</strong> {esc(r["pre"])}</p><p><strong>Focus:</strong> {esc(r["focus"])}</p>'
        '<div class="table-wrap"><table class="ge-tbl"><thead><tr><th>Stage</th><th>Hours</th></tr></thead><tbody>'
        + ''.join(f'<tr><td><a href="{url("roadmap/")}#stage-{s["key"]}">{s["title"]}</a></td><td>{r["hours"][s["key"]] or "skip"}</td></tr>' for s in C.STAGES)
        + '</tbody></table></div></details>' for r in C.ROLES)
    plan_data = json.dumps({'stages': [dict(key=s['key'], title=html.unescape(s['title'])) for s in C.STAGES],
                            'roles': {r['key']: dict(name=r['name'], hours=r['hours'], focus=r['focus'], pre=r['pre']) for r in C.ROLES}})
    roadmap = f'''
<section id="path"><h2>Recommended GenAI Engineer learning roadmap</h2>
<p>Nine stages, foundations first. Select a stage to see where to learn it, how long it takes and what is coming next.</p>
{road()}</section>
<section id="stages"><h2>The stages in detail</h2>
<p>Tick <strong>Completed</strong> when you finish a stage; it is saved in this browser and shown in My learning. Tick <strong>I already know this</strong> to drop a stage from your plan below.</p>
{''.join(stage_secs)}</section>
<section id="roles"><h2>Role-based learning plans</h2>
<p>Choose a role and a time frame. The plan spreads the stages over the weeks, skipping stages you have completed or marked as known. Hours are planning estimates.</p>
<div class="ge-planner" data-plan='{html.escape(plan_data)}' hidden>
<div class="ge-pick"><label>Role <select id="ge-role">{role_opts}</select></label>
<div class="ge-days" role="group" aria-label="Time frame">{''.join(f'<button type="button" data-days="{d}">{d} days</button>' for d in C.HORIZONS)}</div></div>
<div class="ge-plan" aria-live="polite"></div></div>
<h3 id="role-details">The seven paths</h3>
{role_static}</section>'''
    page(1, 'GenAI Engineer learning roadmap: 9 stages and plans for 7 roles',
         'A GenAI engineer learning roadmap in nine stages, from Python and maths to AI system design, with 30, 60, 90 and 180-day plans for seven roles '
         'and the option to skip what you already know.',
         ('Learning', 'Roadmap'),
         'Nine stages from Python and maths to AI system design and FAANG preparation, and a plan for your role and time frame.',
         roadmap, [('Roadmap', 'path'), ('Stages in detail', 'stages'), ('Role-based plans', 'roles')])

    # ---- module pages
    for n, key in enumerate(C.MODULE_ORDER, 2):
        m = C.MODULES[key]
        stage = next(s for s in C.STAGES if key in s['mods'])
        prev_k = C.MODULE_ORDER[n - 3] if n > 2 else None
        next_k = C.MODULE_ORDER[n - 1] if n - 1 < len(C.MODULE_ORDER) else None
        also = ''.join(f'<li>{a(lbl, t)}</li>' for lbl, t in m['also'])
        pn = ('<nav class="ge-pn" aria-label="Modules">'
              + (f'<a href="{url(C.MODULES[prev_k]["slug"])}">← {C.MODULES[prev_k]["tab"]}</a>' if prev_k else '<span></span>')
              + (f'<a href="{url(C.MODULES[next_k]["slug"])}">{C.MODULES[next_k]["tab"]} →</a>' if next_k else '<span></span>') + '</nav>')
        body = f'''
<p class="ge-why"><strong>Why it matters:</strong> {esc(m["why"])}</p>
<p class="ge-meta">Roadmap stage: <a href="{url("roadmap/")}#stage-{stage["key"]}">{stage["title"]}</a> · {len(m["chapters"])} chapters · <span class="ge-count" data-mod="{key}"></span></p>
<section id="chapters"><h2>Chapters</h2>
{chapter_list(key, m)}</section>
<section id="also"><h2>Also useful</h2><ul>{also}</ul></section>
{pn}'''
        page(n, f'{html.unescape(m["t1"])} {html.unescape(m["t2"])}: GenAI Engineering Masterclass',
             html.unescape(m['lead'])[:300], (m['t1'], m['t2']), esc(m['lead']), body,
             [('Chapters', 'chapters'), ('Also useful', 'also')])

    # ---- progress
    mods = {k: dict(name=html.unescape(C.MODULES[k]['tab']), url=url(C.MODULES[k]['slug']), n=len(C.MODULES[k]['chapters'])) for k in C.MODULE_ORDER}
    stages = [dict(key=s['key'], title=html.unescape(s['title'])) for s in C.STAGES]
    progress = f'''
<section id="modules"><h2>Completion by module</h2>
<div class="ge-prog" data-mods='{html.escape(json.dumps(mods))}' data-stages='{html.escape(json.dumps(stages))}'>
<p class="ge-nojs">Progress is read from this browser's storage, which needs JavaScript.</p></div></section>
<section id="about"><h2>How progress is counted</h2>
<p>A module's percentage is the share of its chapters you have ticked as done. Nothing is estimated or inferred. Ticks are saved in this browser by the site's progress store, appear in <a href="my-learning.html#progress">My learning</a> and are scheduled there for revision. Sign in is optional.</p></section>'''
    page(len(PAGES) - 1, 'My progress: GenAI Engineering Masterclass',
         'Your completion by module and roadmap stage in the GenAI Engineering masterclass, saved in this browser.',
         ('My', 'Progress'), 'Completion by module and roadmap stage, from the chapters and stages you have ticked.', progress,
         [('By module', 'modules'), ('How it is counted', 'about')])

    if errors:
        raise SystemExit('GenAI hub link errors:\n  ' + '\n  '.join(sorted(set(errors))))
    write('assets/genai.css', css)
    write('assets/genai.js', js)
    for path, doc in docs:
        write(path + 'index.html', doc)
        pages_out.append((path, 'tools/genai/'))
    chapters = sum(len(C.MODULES[k]['chapters']) for k in C.MODULE_ORDER)
    print(f'genai: {len(docs)} pages, {len(C.MODULE_ORDER)} modules, {chapters} chapters, {len(C.STAGES)} stages, {len(C.ROLES)} role plans')
    return pages_out, search
