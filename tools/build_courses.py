"""Courses: hub, course landing, learning paths, practice, projects, progress, module and chapter pages.

Content lives in tools/course_catalog.py (structure) and tools/courses/<course>/ch_*.py (chapters), validated by
tools/course_schema.py before anything is written. Called from build_site.py like the other section builders.

Indexing rules (see course_catalog.py for chapter statuses):
  - a course whose status is 'review' builds every page with noindex, outside the sitemap and without share cards;
  - a chapter in 'review' is noindex even in a published course;
  - only indexable pages are returned to build_site.py, which puts them in the sitemap and gives them share cards.
Set MT_COURSE_PREVIEW=published to build review content as if published (for SEO checks of a local copy only).
"""
import hashlib
import html
import importlib
import json
import os
import random
import re
import sys

import course_catalog as CAT
import design_system
import course_schema
import share

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = 'courses/'
ISSUES = 'https://github.com/maitreemanna13/mitechshots/issues/new'
STATUS_LABEL = {'tested': 'Tested', 'illustrative': 'Illustrative', 'untested': 'Untested'}
STATUS_NOTE = {'tested': 'Run by the course test suite; the output shown is the recorded output.',
               'illustrative': 'Shows the pattern; adapt and test it in your environment before use.',
               'untested': 'Not yet run by the course test suite.'}
SECTION_NAV = [('overview', 'Overview'), ('concepts', 'Concepts'), ('diagrams', 'Diagrams'), ('lab', 'Hands-on lab'),
               ('scenarios', 'Scenarios'), ('practice', 'Practice questions'), ('mistakes', 'Common mistakes'),
               ('decision', 'Decision guide'), ('assessment', 'Assessment'), ('revision', 'Revision notes'),
               ('references', 'References')]
esc = html.escape


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


def load_chapters(course):
    """(module slug, chapter slug) -> chapter dict with its status, for every chapter that has content. Validated."""
    refs = {f"{m['slug']}/{c['slug']}" for m in course['modules'] for c in m['chapters']}
    sys.path.insert(0, os.path.join(HERE, 'courses', course['slug']))
    out, errors = {}, []
    for (ms, cs), (modname, status) in course['content'].items():
        ch = importlib.import_module(modname).CHAPTER
        if ch['slug'] != cs:
            errors.append(f'{modname}: slug {ch["slug"]} does not match the catalogue ({cs})')
        if status in ('review', 'published'):
            errors += [f'{modname}: {e}' for e in course_schema.validate(ch, refs)]
        out[(ms, cs)] = dict(ch, status=status)
    if errors:
        raise SystemExit('Course content errors:\n  ' + '\n  '.join(errors))
    return out


def code_text(c):
    if c.get('file'):
        return open(os.path.join(HERE, 'course_code', c['file']), encoding='utf-8').read().rstrip('\n')
    return c['src'].rstrip('\n')


def output_text(ref):
    lab, name = ref.split('/')
    return open(os.path.join(HERE, 'course_code', lab, 'expected', name + '.out'), encoding='utf-8').read().rstrip('\n')


def code_html(c):
    st = c['status']
    src = code_text(c)
    fname = f'<span class="cr-file">{esc(os.path.basename(c["file"]))}</span>' if c.get('file') else ''
    out = ''
    if c.get('output'):
        out = (f'<div class="cr-out"><div class="cr-code-h"><span>Recorded output</span></div>'
               f'<pre><code>{esc(output_text(c["output"]))}</code></pre></div>')
    return (f'<figure class="cr-codefig"><figcaption class="cr-code-h"><span>{esc(c["title"])}</span>{fname}'
            f'<span class="cr-st cr-st-{st}" title="{esc(STATUS_NOTE[st])}">{STATUS_LABEL[st]}</span></figcaption>'
            f'<div class="qa-code"><pre><code class="lang-{c["lang"]}">{esc(src)}</code></pre></div>{out}</figure>')


def build(ns, course=None):
    """Returns (pages, info): pages = [(page, source file)] that are indexable, info = data for the home page card."""
    course = course or CAT.COURSES[0]
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    guide_title = {g[0]: html.unescape(g[1]) for g in ns['GUIDES']}
    preview = os.environ.get('MT_COURSE_PREVIEW') == 'published'
    chapters = load_chapters(course)

    def published(status):
        return status == 'published' or (preview and status == 'review')

    course_public = published(course.get('status', 'review'))
    C = f'{HUB}{course["slug"]}/'
    pages = []
    modules = course['modules']
    by_n = {m['n']: m for m in modules}

    def ch_url(ms, cs):
        return f'{C}{ms}/{cs}/'

    def ch_status(ms, cs):
        return chapters[(ms, cs)]['status'] if (ms, cs) in chapters else 'planned'

    def available(ms, cs):
        return ch_status(ms, cs) in ('review', 'published')

    avail = [(m, c) for m in modules for c in m['chapters'] if available(m['slug'], c['slug'])]
    n_total = sum(len(m['chapters']) for m in modules)
    n_avail = len(avail)
    n_pub = sum(1 for m, c in avail if published(ch_status(m['slug'], c['slug'])))
    all_q = [(m, c, q) for m, c in avail for q in chapters[(m['slug'], c['slug'])]['questions']]
    all_sc = sum(len(chapters[(m['slug'], c['slug'])]['scenarios']) for m, c in avail)
    built_modules = [m for m in modules if any(available(m['slug'], c['slug']) for c in m['chapters'])]

    # subject-area categories (course_catalog.CATEGORIES): every module belongs to exactly one
    cats = course.get('categories', [])
    mod_cats = [k for k in cats if 'page' not in k]
    mod_cat = {m['n']: k for k in mod_cats for m in modules if m['section'] in k['sections']}
    assert cats and len(mod_cat) == len(modules), 'every module needs a category'

    def cat_url(k):
        return C + k.get('page', k['slug'] + '/')

    def cat_mods(k):
        return [m for m in modules if mod_cat[m['n']] is k]

    def mod_home(m):
        """A module's page once it has chapters; until then, its entry on its category page."""
        return f'{C}{m["slug"]}/' if m in built_modules else f'{cat_url(mod_cat[m["n"]])}#module-{m["n"]}'

    def n_avail_of(m):
        return sum(1 for c in m['chapters'] if available(m['slug'], c['slug']))

    def progress_tag(prefixes, total):
        """Filled in the browser from the saved course progress: how many of these chapters are completed."""
        return f'<b class="cr-cprog" data-prefixes="{" ".join(prefixes)}" data-total="{total}" hidden></b>' if total else ''

    def area_card(href, tone, ic, title, desc, foot):
        return (f'<li><a class="dsa-card sd-{tone}" href="{href}">{icon(ic, 24)}<strong>{esc(title)}</strong>'
                f'<span>{esc(desc)}</span><small class="fg-foot">{foot}</small></a></li>')

    card_v = hashlib.md5(''.join(open(os.path.join(HERE, *p), encoding='utf-8').read() for p in
                                 (('sysdesign', 'sysdesign.css'), ('faang', 'faang.css'))).encode('utf-8')).hexdigest()[:10]
    card_css = (f'<link rel="stylesheet" href="assets/sysdesign.css?v={card_v}">\n'
                f'<link rel="stylesheet" href="assets/faang.css?v={card_v}">\n')

    def robots(indexable):
        return '' if indexable else '<meta name="robots" content="noindex">\n'

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{esc(n)}</a>' for n, u in items) + '</nav>')

    def emit(page, title, desc, body, indexable, crumbs, ld_objs=(), data_attrs='', css=''):
        ld_html = ''.join(ld(o) for o in ld_objs) + ld(breadcrumb_ld(crumbs))
        doc = head(title, desc, robots(indexable) + css, page=page, ld_html=ld_html) + (
            f'\n<body data-track="de" class="cr-page"{data_attrs}>\n{header("courses")}\n{body}\n{footer()}')
        write(page + 'index.html', finish(doc, page))
        if indexable:
            pages.append((page, 'tools/course_catalog.py'))

    review_note = ('' if course_public else
                   '<p class="cr-banner" role="note"><strong>In review.</strong> This course is being reviewed before '
                   'publication. Pages are not listed in search engines yet, and content may still change.</p>')

    def level_chip(lv):
        return f'<span class="cr-lv cr-lv-{lv}">{CAT.LEVELS[lv]}</span>'

    course_ld = {'@context': 'https://schema.org', '@type': 'Course', 'name': course['title'],
                 'description': plain(course['tagline']) + ' A free, self-paced course on MiTechShots.',
                 'url': BASE_URL + C, 'inLanguage': 'en', 'isAccessibleForFree': True,
                 'provider': {'@type': 'Organization', 'name': SITE, 'url': BASE_URL}}

    # the topic lists of the shared page frame (page_frame.py)
    import page_frame
    page_frame.COURSE.update(
        prefix=C,
        outline=[(k['title'], [(f'module-{m["n"]}', m['title'], [(c['title'], ch_url(m['slug'], c['slug']) if available(m['slug'], c['slug']) else '') for c in m['chapters']], mod_home(m))
                               for m in cat_mods(k)]) for k in mod_cats],
        modules=[(k['title'], [(m['title'], mod_home(m)) for m in cat_mods(k)]) for k in mod_cats],
        chapters={m['slug']: (f'Module {m["n"]}: {m["title"]}', f'{C}{m["slug"]}/',
                              [(c['title'], ch_url(m['slug'], c['slug'])) for c in m['chapters'] if available(m['slug'], c['slug'])]) for m in built_modules})

    # ------------------------------------------------------------------ courses hub
    hub_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB)])}
    <span class="kicker">Courses</span>
    <h1 class="display">Courses</h1>
    <p class="cr-lead">Structured, self-paced courses for experienced data professionals. Free, with no account needed; your progress is saved in this browser.</p>
    {review_note}
    <a class="cr-feature" href="{C}">
      <span class="kicker">Flagship course</span>
      <strong class="display">{esc(course['title'])}</strong>
      <em>{esc(course['tagline'])}</em>
      <span class="cr-feature-meta"><span>{len(modules)} modules</span><span>{len(course['paths'])} learning paths</span><span>{n_avail} of {n_total} chapters available</span><span>{len(course['capstones'])} capstone projects</span></span>
      <span class="btn btn-rust">View the course {icon("arrow", 18)}</span>
    </a>
  </div>
</main>"""
    emit(HUB, f'Courses · {SITE}', 'Free, structured, self-paced courses on MiTechShots for senior data engineers, '
         'data architects and AI engineers.', hub_body, course_public, [('Home', ''), ('Courses', HUB)])

    # ------------------------------------------------------------------ course landing
    def chapter_row(m, c):
        st = ch_status(m['slug'], c['slug'])
        if st in ('review', 'published'):
            ch = chapters[(m['slug'], c['slug'])]
            label = 'Available' if published(st) else 'In review'
            return (f'<li class="cr-ch is-on" data-ch="{ch_url(m["slug"], c["slug"])}"><a href="{ch_url(m["slug"], c["slug"])}">'
                    f'{esc(c["title"])}</a>{level_chip(c["level"])}<span class="cr-tag">{label}</span>'
                    f'<span class="cr-done-mark" hidden>Completed</span><small>{len(ch["scenarios"])} scenarios · '
                    f'{len(ch["questions"])} questions · lab {ch["lab_minutes"]} min</small></li>')
        return f'<li class="cr-ch"><span>{esc(c["title"])}</span>{level_chip(c["level"])}<span class="cr-tag cr-tag-later">Coming later</span></li>'

    def module_block(m, open_=False, summary=True):
        built = m in built_modules
        title = (f'<a href="{C}{m["slug"]}/">{esc(m["title"])}</a>' if built else esc(m['title']))
        return (f'<details class="cr-mod" id="module-{m["n"]}"{" open" if open_ else ""}><summary><span class="cr-mn">Module {m["n"]}</span>'
                f'<span class="cr-mt">{esc(m["title"])}</span><span class="cr-mc">{sum(1 for c in m["chapters"] if available(m["slug"], c["slug"]))}'
                f' of {len(m["chapters"])} chapters available</span></summary><div class="cr-mod-b">'
                + (f'<p>{esc(m["summary"])}</p>' if summary else '') + f'<p class="cr-case"><strong>Case study:</strong> {esc(m["case"])}</p>'
                + (f'<p><a class="cr-more" href="{C}{m["slug"]}/">Module overview: {title} {icon("arrow", 16)}</a></p>' if built else '')
                + f'<ol class="cr-chs">{"".join(chapter_row(m, c) for c in m["chapters"])}</ol></div></details>')

    def area_foot(k):
        if 'page' not in k:
            mods = cat_mods(k)
            av, tot = sum(n_avail_of(m) for m in mods), sum(len(m['chapters']) for m in mods)
            lo, hi = min(m['n'] for m in mods), max(m['n'] for m in mods)
            return (f'Module{"s" if hi > lo else ""} {lo}{f"–{hi}" if hi > lo else ""} · {av} of {tot} chapters available'
                    + progress_tag([f'{C}{m["slug"]}/' for m in mods], av))
        if k['slug'] == 'projects':
            return f'{len(course["capstones"])} capstone projects'
        if k['slug'] == 'learning-paths':
            return f'{len(course["paths"])} learning paths and a diagnostic'
        return f'{len(all_q)} practice questions · {n_avail} chapter assessments' + progress_tag([C], n_avail)

    areas = ''.join(area_card(cat_url(k), k['tone'], k['icon'], k['title'], k['desc'], area_foot(k)) for k in cats)
    # the curriculum used to be listed on this page: send old links to a module or section to its category page
    moved = {f'module-{m["n"]}': '/' + f'{cat_url(mod_cat[m["n"]])}#module-{m["n"]}' for m in modules}
    moved.update({f'section-{sk}': '/' + cat_url(k) for k in mod_cats for sk in k['sections']})
    moved['capstones'] = '/' + C + 'projects/'
    refreshers = ''.join(f'<li><a href="{url(f)}">{esc(n)}</a><small>{esc(guide_title.get(f, ""))}</small></li>'
                         for n, f in course['refreshers'])
    landing_body = f"""
<main id="main" class="cr">
  <div class="container">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C)])}
    <span class="kicker">Free course · Self-paced</span>
    <h1 class="display cr-h1">{esc(course['title'])}</h1>
    <p class="cr-tagline">{esc(course['tagline'])}</p>
    {review_note}
    <p class="cr-lead">For working data engineers who want to reach senior, lead or architect roles, and for architects
    who want to build with generative and agentic AI. Every chapter follows one structure: concepts at four depths,
    diagrams, a hands-on lab with tested code, at least three production scenarios, fifteen practice questions,
    common mistakes, a decision guide, an assessment, revision notes and versioned references.</p>
    <div class="cr-stats">
      <div><strong>{len(modules)}</strong><span>modules</span></div>
      <div><strong>{n_total}</strong><span>chapters planned</span></div>
      <div><strong>{n_avail}</strong><span>chapters available now</span></div>
      <div><strong>{len(course['paths'])}</strong><span>learning paths</span></div>
      <div><strong>{len(course['capstones'])}</strong><span>capstone projects</span></div>
    </div>
    <div class="hero-actions">
      <a class="btn btn-rust" href="{C}learning-paths/">Find your learning path {icon("arrow", 18)}</a>
      <a class="btn btn-line" href="{C}practice/">Practice questions</a>
      <a class="btn btn-line" href="{C}progress/">My course progress</a>
    </div>

    <h2 class="display cr-h2" id="curriculum">Explore the Masterclass</h2>
    <p>{len(modules)} modules in five subject areas, plus capstone projects, learning paths and practice. Choose an area to see its modules and chapters.</p>
    <ul class="dsa-cards fg-areas cr-areas">{areas}</ul>

    <h2 class="display cr-h2" id="refreshers">Before you start: refreshers</h2>
    <p>The course assumes working knowledge of these. If any is rusty, start with the guide.</p>
    <ul class="cr-refs">{refreshers}</ul>

    <h2 class="display cr-h2" id="how-written">How this course is written</h2>
    <ul class="cr-list">
      <li>Code is labelled <strong>Tested</strong> (run by the course test suite, output recorded),
      <strong>Illustrative</strong> (a pattern to adapt) or <strong>Untested</strong>.</li>
      <li>Production scenarios are <strong>simulated</strong>: realistic, built from common failure patterns, not
      accounts of a named company's incident.</li>
      <li>Every chapter lists the product versions it was checked against and its review date.</li>
      <li>Not affiliated with or endorsed by any vendor or standards body; not an accredited certification course.</li>
    </ul>
  </div>
</main>
<script>/* old links to a module or section of the curriculum go to its category page */
(function () {{ var moved = {json.dumps(moved)};
function go() {{ var to = moved[location.hash.slice(1)]; if (to) location.replace(to); }}
window.addEventListener('hashchange', go); go(); }})();</script>"""
    emit(C, f'{course["title"]} · {SITE}',
         'Free self-paced course: advanced data engineering, data architecture, TOGAF and agentic AI, with tested '
         'labs, production scenarios and learning paths.', landing_body, course_public,
         [('Home', ''), ('Courses', HUB), (course['short'], C)], [course_ld], css=card_css)

    # ------------------------------------------------------------------ learning paths and diagnostic
    def path_stage(p, m):
        """One core module of a path as a learning stage (the shared GenAI stage design). Completion comes from the
        chapters ticked in the course; 'I already know this' is kept apart (MT_P known) and never counts as completed."""
        urls = [ch_url(m['slug'], c['slug']) for c in m['chapters'] if available(m['slug'], c['slug'])]
        first = re.split(r'(?<=[.!?])\s', m['summary'], 1)[0]
        bar = (f'<span class="cr-aprog" data-chs="{" ".join(urls)}"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
               f'<em>0 of {len(urls)} completed</em></span>') if urls else ''
        body = (f'<p>{esc(first)}</p>{bar}'
                + (f'<p class="ge-next"><a href="{C}{m["slug"]}/">Open the module</a> · <a href="{urls[0]}">first chapter</a></p>' if urls
                   else '<p class="ge-next"><strong>Coming later:</strong> this module is planned.</p>'))
        return dict(title=f'Module {m["n"]}: {esc(m["title"])}', body=body, known=f'course-{p["slug"]}-m{m["n"]}',
                    meta=f'{len(urls)} of {len(m["chapters"])} chapters available' if urls else f'{len(m["chapters"])} chapters planned')

    def path_block(p):
        core = design_system.stages(f'course-{p["slug"]}', [path_stage(p, by_n[n]) for n in p['modules']],
                                    f'{p["title"]}: core modules, in order', 'h4')
        then = ''.join(f'<li>{module_link(by_n[n])}</li>' for n in p['then'])
        return (f'<section class="cr-path" id="{p["slug"]}" data-path="{p["slug"]}"><h2 class="display">{esc(p["title"])}</h2>'
                f'<p class="cr-path-meta">{esc(p["years"])} of experience</p><p>{esc(p["goal"])}</p>'
                f'<span class="cr-rec" hidden>Recommended for you</span>'
                f'<h3>Core modules, in order</h3>{core}<h3>Then</h3><ul class="cr-chs">{then}</ul></section>')

    def module_link(m):
        n_av = sum(1 for c in m['chapters'] if available(m['slug'], c['slug']))
        name = f'Module {m["n"]}: {esc(m["title"])}'
        if m in built_modules:
            return f'<a href="{C}{m["slug"]}/">{name}</a> <small>{n_av} of {len(m["chapters"])} chapters available</small>'
        return f'<a href="{mod_home(m)}">{name}</a> <small>coming later</small>'

    diag = ''.join(
        f'<fieldset class="cr-dq"><legend>{i + 1}. {esc(d["q"])}</legend>'
        + ''.join(f'<label><input type="radio" name="d{i}" value="{j}"> {esc(a[0])}</label>' for j, a in enumerate(d['a']))
        + '</fieldset>' for i, d in enumerate(course['diagnostic']))
    diag_data = json.dumps([[a[1] for a in d['a']] for d in course['diagnostic']])
    path_names = json.dumps({p['slug']: p['title'] for p in course['paths']})
    lp_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C), ('Learning paths', C + 'learning-paths/')])}
    <span class="kicker">Learning paths</span>
    <h1 class="display">Choose your learning path</h1>
    {review_note}
    <p class="cr-lead">Each path selects and orders the modules for one role. You can follow a path, or take any module on its own.</p>
    <details class="cr-diag" open><summary>Optional: a five-question diagnostic</summary>
      <form id="cr-diagnostic" data-scores='{esc(diag_data)}' data-names='{esc(path_names)}'>
        {diag}
        <button type="submit" class="btn btn-rust">Suggest a path</button>
        <p class="cr-diag-out" aria-live="polite"></p>
      </form>
      <p class="cr-note">Your answers stay in this browser. The suggestion is a starting point, not an assessment.</p>
    </details>
    {''.join(path_block(p) for p in course['paths'])}
  </div>
</main>"""
    emit(C + 'learning-paths/', f'Learning paths · {course["short"]} · {SITE}',
         'Five role-based learning paths for senior and lead data engineers, data architects and AI engineers, with an '
         'optional diagnostic.', lp_body, course_public,
         [('Home', ''), ('Courses', HUB), (course['short'], C), ('Learning paths', C + 'learning-paths/')])

    # ------------------------------------------------------------------ projects
    meta = course.get('capstone_meta') or [None] * len(course['capstones'])
    assert len(meta) == len(course['capstones'])

    def mod_ref(n):
        return f'<a href="{mod_home(by_n[n])}">Module {n}: {esc(by_n[n]["title"])}</a>'

    def proj_facts(i):
        lv, tech, mods = meta[i]
        return (f'<dl class="cr-pfacts"><dt>Difficulty</dt><dd>{level_chip(lv)}</dd>'
                f'<dt>Technologies</dt><dd>{esc(", ".join(tech))}</dd>'
                f'<dt>Builds on</dt><dd>{", ".join(mod_ref(n) for n in mods)}</dd>'
                f'<dt>Status</dt><dd><span class="cr-tag cr-tag-later">Detailed brief coming later</span></dd></dl>')

    proj = ''.join(f'<section class="cr-proj" id="capstone-{i + 1}"><h2 class="display">{i + 1}. {esc(t)}</h2><p>{esc(d)}</p>'
                   + (proj_facts(i) if meta[i] else '<span class="cr-tag cr-tag-later">Detailed brief coming later</span>')
                   + '<p class="cr-note">Deliverables for every capstone: architecture decision records, a design '
                   'document with diagrams, working code with tests, a runbook, a cost estimate and a presentation for '
                   'a design review.</p></section>'
                   for i, (t, d) in enumerate(course['capstones']))
    pj_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C), ('Capstone projects', C + 'projects/')])}
    <span class="kicker">Capstone projects</span>
    <h1 class="display">Capstone projects</h1>
    {review_note}
    <p class="cr-lead">Six end-to-end projects, each combining several modules into a system you could defend in an
    architecture review or a senior interview. Detailed briefs, starter data and assessment rubrics are released with
    the modules they depend on.</p>
    {proj}
  </div>
</main>"""
    emit(C + 'projects/', f'Capstone projects · {course["short"]} · {SITE}',
         'Six capstone projects: banking risk analytics, real-time payments, metadata-driven ingestion, lakehouse '
         'migration, enterprise RAG and agentic DataOps.', pj_body, course_public,
         [('Home', ''), ('Courses', HUB), (course['short'], C), ('Capstone projects', C + 'projects/')])

    # ------------------------------------------------------------------ category pages: the modules of one subject area
    root = os.path.dirname(HERE)

    def exists(rel):
        return os.path.exists(os.path.join(root, *rel.rstrip('/').split('/'), *(['index.html'] if rel.endswith('/') else [])))

    # existing pages elsewhere on the site, linked from a category; a page that is not built is left out
    related = {
        'generative-ai-agentic-ai': ('The wider GenAI engineering track', [
            ('GenAI & Applied AI Engineering', 'genai-engineering/', 'Machine learning, deep learning, transformers, LLMOps and MCP'),
            ('Gen AI learning track', 'gen-ai.html', 'Every Gen AI guide, practice set and interview resource on the site'),
            ('Machine Learning reference', url('Machine Learning Reference.html'), 'Machine learning and deep learning fundamentals'),
            ('Generative AI reference', url('Generative AI Reference.html'), 'Prompting, tool use, embeddings, RAG, evaluation and cost'),
            ('GenAI for Data Engineers', url('GenAI for Data Engineers Reference.html'), 'Data pipelines and platforms for AI workloads'),
            ('Python for GenAI', 'python/genai/', 'Calling models, embeddings and retrieval from Python'),
            ('AI and GenAI system design', 'system-design/ai-genai-design/', 'Designing AI systems for interviews and production')]),
        'architecture-leadership': ('Interview preparation elsewhere on the site', [
            ('FAANG interview preparation', 'faang-interview-preparation/', 'Coding, system design, behavioural and leadership rounds'),
            ('Leadership interviews', 'faang-interview-preparation/leadership/', 'Leadership and architecture rounds'),
            ('System design interviews', 'faang-interview-preparation/system-design/', 'Design rounds for data platforms'),
            ('Mock interviews', 'faang-interview-preparation/mock-interviews/', 'Timed practice interviews'),
            ('Roles and levels', 'faang-interview-preparation/roles/', 'What each role and level is expected to show'),
            ('Data Architect reference', url('Data Architect Reference.html'), 'Architect interview questions and scenarios'),
            ('Course practice questions', C + 'practice/', 'Scenario and architecture questions from every available chapter')]),
    }

    def related_html(k):
        if k['slug'] not in related:
            return ''
        head_, rows = related[k['slug']]
        rows = [r for r in rows if r[1].startswith(C) or exists(html.unescape(r[1]).replace('%20', ' '))]
        if not rows:
            return ''
        return (f'<h2 class="display cr-h2" id="related">{esc(head_)}</h2><ul class="cr-cards">'
                + ''.join(f'<li><a href="{u}"><strong>{esc(t)}</strong><small>{esc(n)}</small></a></li>' for t, u, n in rows) + '</ul>')

    def level_span(m):
        order = list(CAT.LEVELS)
        lv = sorted({c['level'] for c in m['chapters']}, key=order.index)
        return CAT.LEVELS[lv[0]] if len(lv) == 1 else f'{CAT.LEVELS[lv[0]]} to {CAT.LEVELS[lv[-1]]}'

    def module_card(k, m, page):
        av, tot = n_avail_of(m), len(m['chapters'])
        qs = sum(len(chapters[(m['slug'], c['slug'])]['questions']) for c in m['chapters'] if available(m['slug'], c['slug']))
        foot = (f'{av} of {tot} chapters available · {av} lab{"s" if av != 1 else ""} · {qs} questions' + progress_tag([f'{C}{m["slug"]}/'], av)
                if av else f'{tot} chapters planned · coming later')
        first = re.split(r'(?<=[.!?])\s', m['summary'], 1)[0]
        href = f'{C}{m["slug"]}/' if m in built_modules else f'{page}#module-{m["n"]}'
        return (f'<li><a class="dsa-card sd-{k["tone"]}" href="{href}"><b class="cr-mnum">Module {m["n"]} · {esc(level_span(m))}</b>'
                f'<strong>{esc(m["title"])}</strong><span>{esc(first)}</span><small class="fg-foot">{foot}</small></a></li>')

    for k in mod_cats:
        page, mods = cat_url(k), cat_mods(k)
        av, tot = sum(n_avail_of(m) for m in mods), sum(len(m['chapters']) for m in mods)
        crumbs = [('Home', ''), ('Courses', HUB), (course['short'], C), (k['title'], page)]
        others = ''.join(f'<li><a href="{cat_url(o)}">{esc(o["title"])}</a></li>' for o in cats if o is not k)
        body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html(crumbs)}
    <span class="kicker">{esc(course['short'])}</span>
    <h1 class="display">{esc(k['title'])}</h1>
    {review_note}
    <p class="cr-lead">{esc(k['desc'])}</p>
    <div class="cr-stats">
      <div><strong>{len(mods)}</strong><span>modules</span></div>
      <div><strong>{tot}</strong><span>chapters planned</span></div>
      <div><strong>{av}</strong><span>chapters available now</span></div>
    </div>
    <p class="cr-note">Available chapters are complete and in technical review; the others are planned and listed so you can see the whole module.{progress_tag([f'{C}{m["slug"]}/' for m in mods], av).replace('class="cr-cprog"', 'class="cr-cprog cr-cprog-line"')}</p>
    <h2 class="display cr-h2" id="modules">Modules</h2>
    <ul class="dsa-cards fg-areas cr-areas">{''.join(module_card(k, m, page) for m in mods)}</ul>
    <h2 class="display cr-h2" id="chapters">Chapters by module</h2>
    <p>Each chapter shows its level, its lab, scenarios and questions, and whether you have completed it in this browser.</p>
    {''.join(module_block(m, False, summary=False) for m in mods)}
    {related_html(k)}
    <h2 class="display cr-h2" id="more">More of the masterclass</h2>
    <ul class="cr-list">{others}</ul>
    <p><a class="cr-more" href="{C}">Back to the masterclass overview {icon("arrow", 16)}</a></p>
  </div>
</main>
<script>/* a link to a module also opens it */
(function () {{ function open() {{ var d = document.getElementById(location.hash.slice(1)); if (d && d.tagName === 'DETAILS') d.open = true; }}
window.addEventListener('hashchange', open); open(); }})();</script>"""
        emit(page, f'{k["title"]} · {course["short"]} · {SITE}', k['desc'], body, course_public, crumbs, css=card_css)

    # ------------------------------------------------------------------ practice and progress hub
    pp = next(k for k in cats if k['slug'] == 'practice-and-progress')
    pp_page = cat_url(pp)
    pp_crumbs = [('Home', ''), ('Courses', HUB), (course['short'], C), (pp['title'], pp_page)]
    assess = ''.join(
        f'<li class="cr-ch is-on" data-ch="{ch_url(m["slug"], c["slug"])}"><a href="{ch_url(m["slug"], c["slug"])}#assessment">'
        f'{esc(chapters[(m["slug"], c["slug"])]["title"])}</a>{level_chip(c["level"])}<small>Module {m["n"]}</small>'
        f'<span class="cr-done-mark" hidden>Completed</span><span class="cr-ascore" data-ch="{ch_url(m["slug"], c["slug"])}" hidden></span></li>'
        for m, c in avail)
    pp_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html(pp_crumbs)}
    <span class="kicker">{esc(course['short'])}</span>
    <h1 class="display">{esc(pp['title'])}</h1>
    {review_note}
    <p class="cr-lead">{esc(pp['desc'])} Progress is saved in this browser only.</p>
    <div class="cr-stats" id="cr-summary" data-prefix="{C}" data-chapters="{n_avail}" data-questions="{len(all_q)}">
      <div><strong data-k="done">0 / {n_avail}</strong><span>chapters completed</span></div>
      <div><strong data-k="solved">0 / {len(all_q)}</strong><span>questions solved</span></div>
      <div><strong data-k="assessed">0</strong><span>assessments taken</span></div>
    </div>
    <ul class="dsa-cards fg-areas cr-areas">
      {area_card(C + 'practice/', 'peach', 'code', 'Practice questions', f'{len(all_q)} questions from {n_avail} chapters, filtered by chapter, difficulty, format and topic, with hints and solutions.', 'Hints, solutions and interview answers')}
      {area_card(C + 'progress/', 'sand', 'chart', 'My progress dashboard', 'Every chapter you have completed, the questions you have solved, your best assessment scores and your bookmarks.', 'Saved in this browser')}
      {area_card(C + 'learning-paths/', 'lav', 'book', 'Learning paths and diagnostic', 'Five role-based paths and an optional five-question diagnostic that suggests one.', f'{len(course["paths"])} learning paths')}
    </ul>
    <h2 class="display cr-h2" id="assessments">Chapter assessments</h2>
    <p>Every available chapter ends with an assessment. Your best score appears here after you take it.</p>
    <ol class="cr-chs">{assess}</ol>
    <p><a class="cr-more" href="{C}">Back to the masterclass overview {icon("arrow", 16)}</a></p>
  </div>
</main>"""
    emit(pp_page, f'{pp["title"]} · {course["short"]} · {SITE}',
         'Practice questions, chapter assessments and your progress in the Data Architecture Masterclass.',
         pp_body, course_public, pp_crumbs, css=card_css)

    # ------------------------------------------------------------------ module pages (only modules with chapters)
    def module_areas(m):
        """[(title, summary, [chapter dicts])]: the module's learning areas from CAT.AREAS, or its chapters grouped by level."""
        by = {c['slug']: c for c in m['chapters']}
        if m['slug'] in getattr(CAT, 'AREAS', {}):
            areas = [(t, d, [by[x] for x in xs]) for t, d, xs in CAT.AREAS[m['slug']]]
            listed = [c['slug'] for _, _, cs in areas for c in cs]
            assert sorted(listed) == sorted(by) and len(listed) == len(set(listed)), f'AREAS for {m["slug"]} must list every chapter once'
            return areas
        return [(CAT.LEVELS[lv], f'{CAT.LEVELS[lv]} chapters of this module.', [c for c in m['chapters'] if c['level'] == lv])
                for lv in CAT.LEVELS if any(c['level'] == lv for c in m['chapters'])]

    def area_row(m, c):
        """One chapter inside a learning-area card; keeps the cr-ch / data-ch hooks the progress script reads."""
        if not available(m['slug'], c['slug']):
            return f'<li class="cr-ch"><span>{esc(c["title"])}</span>{level_chip(c["level"])}<span class="cr-tag cr-tag-later">Coming later</span></li>'
        ch, u = chapters[(m['slug'], c['slug'])], ch_url(m['slug'], c['slug'])
        return (f'<li class="cr-ch is-on" data-ch="{u}"><a href="{u}">{esc(c["title"])}</a>{level_chip(c["level"])}'
                f'<span class="cr-done-mark" hidden>Completed</span><small>{len(ch["questions"])} questions · '
                f'{len(ch["scenarios"])} scenarios · lab {ch["lab_minutes"]} min</small></li>')

    def facts(chs):
        got = [chapters[(m_of[c['slug']], c['slug'])] for c in chs if (m_of[c['slug']], c['slug']) in chapters]
        return (len(chs), sum(len(x['questions']) for x in got), sum(len(x['scenarios']) for x in got), sum(x['lab_minutes'] for x in got))

    def fact_line(n, q, sc, lab):
        return f'{n} chapter{"s" if n != 1 else ""} · {q} questions · {sc} production scenarios · labs about {lab} min'

    def prog_bar(urls, label):
        return (f'<span class="cr-aprog" data-chs="{" ".join(urls)}"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em>0 of {len(urls)} {label}</em></span>')

    AREA_ICONS = ('book', 'layers', 'code', 'flame', 'compass', 'check', 'sparkle')
    for m in built_modules:
        page = f'{C}{m["slug"]}/'
        m_of = {c['slug']: m['slug'] for c in m['chapters']}
        on = [c for c in m['chapters'] if available(m['slug'], c['slug'])]
        urls = [ch_url(m['slug'], c['slug']) for c in on]
        n_all, q_all, s_all, lab_all = facts(m['chapters'])
        cards = ''
        for i, (title, summary, chs) in enumerate(module_areas(m)):
            n, q, sc, lab = facts(chs)
            aurls = [ch_url(m['slug'], c['slug']) for c in chs if available(m['slug'], c['slug'])]
            cards += (f'<li><section class="cr-area sd-{AREA_TONES[i % len(AREA_TONES)]}" aria-labelledby="area-{i + 1}">'
                      f'<div class="cr-area-h">{icon(AREA_ICONS[i % len(AREA_ICONS)], 24)}<h3 id="area-{i + 1}">{esc(title)}</h3></div>'
                      f'<p>{esc(summary)}</p><p class="cr-area-facts">{fact_line(n, q, sc, lab)}</p>'
                      + (prog_bar(aurls, 'completed') if aurls else '')
                      + f'<ol class="cr-area-chs">{"".join(area_row(m, c) for c in chs)}</ol></section></li>')
        resume = ''
        if on:
            first = chapters[(m['slug'], on[0]['slug'])]['title']
            resume = (f'<div class="cr-mprog" data-chs="{" ".join(urls)}" data-titles="{esc(json.dumps([chapters[(m["slug"], c["slug"])]["title"] for c in on]))}">'
                      f'<div class="cr-mprog-top"><strong data-k="count">0 of {len(urls)} chapters completed</strong><span data-k="pct">0%</span></div>'
                      f'<span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                      f'<p><a class="btn btn-rust" data-k="resume" href="{urls[0]}">Start with: {esc(first)}</a></p></div>')
        rows = (f'<p class="cr-mfacts">{fact_line(n_all, q_all, s_all, lab_all)}</p>{resume}'
                f'<h2 class="display cr-h2" id="chapters">Learning areas</h2><ul class="dsa-cards cr-areas-grid">{cards}</ul>')
        mod_public = course_public and any(published(ch_status(m['slug'], c['slug'])) for c in m['chapters'])
        body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C), (mod_cat[m['n']]['title'], cat_url(mod_cat[m['n']])), (f'Module {m["n"]}', page)])}
    <span class="kicker">Module {m['n']} · {esc(mod_cat[m['n']]['title'])}</span>
    <h1 class="display">{esc(m['title'])}</h1>
    {review_note}
    <p class="cr-lead">{esc(m['summary'])}</p>
    <p class="cr-case"><strong>Module case study:</strong> {esc(m['case'])}</p>
    {rows}
    <p><a class="cr-more" href="{cat_url(mod_cat[m['n']])}">All modules in {esc(mod_cat[m['n']]['title'])} {icon("arrow", 16)}</a></p>
  </div>
</main>"""
        emit(page, f'{m["title"]} · {course["short"]} · {SITE}',
             (m['summary'][:150].rsplit(' ', 1)[0] + '…') if len(m['summary']) > 155 else m['summary'], body, mod_public,
             [('Home', ''), ('Courses', HUB), (course['short'], C), (mod_cat[m['n']]['title'], cat_url(mod_cat[m['n']])), (m['title'], page)],
             css=card_css)

    # ------------------------------------------------------------------ chapter pages
    practice_data = {}
    flat = [(m, c) for m, c in avail]
    for idx, (m, c) in enumerate(flat):
        ch = chapters[(m['slug'], c['slug'])]
        page = ch_url(m['slug'], c['slug'])
        indexable = course_public and published(ch['status'])
        mod_on = [x for x in m['chapters'] if available(m['slug'], x['slug'])]
        body = chapter_body(ch, m, c, page, idx, flat, chapters, C, crumbs_html, icon, url, course, published,
                            ch_url, level_chip, (mod_cat[m['n']]['title'], cat_url(mod_cat[m['n']])),
                            mod_ctx=([ch_url(m['slug'], x['slug']) for x in mod_on], [x['slug'] for x in mod_on].index(c['slug'])))
        art = {'@context': 'https://schema.org', '@type': 'TechArticle', 'headline': ch['title'],
               'description': ch['description'], 'url': BASE_URL + page, 'mainEntityOfPage': BASE_URL + page,
               'inLanguage': 'en', 'datePublished': ch.get('published', ch['updated']), 'dateModified': ch['updated'],
               'proficiencyLevel': CAT.LEVELS[ch['level']],
               'author': {'@type': 'Organization', 'name': SITE, 'url': BASE_URL},
               'publisher': {'@type': 'Organization', 'name': SITE, 'url': BASE_URL},
               'isPartOf': {'@type': 'Course', 'name': course['title'], 'url': BASE_URL + C}}
        if indexable:      # indexable pages get a share card (drawn by build_site.py), used as the article image
            art['image'] = f'{BASE_URL}{share.OG_DIR}/{share.key_for(page)}.png'
        emit(page, f'{ch["title"]} · {SITE}', ch['description'], body, indexable,
             [('Home', ''), ('Courses', HUB), (course['short'], C), (mod_cat[m['n']]['title'], cat_url(mod_cat[m['n']])),
              (m['title'], f'{C}{m["slug"]}/'), (ch['title'], page)],
             [art], f' data-chapter="{page}" data-title="{esc(ch["title"])}"', css=card_css)
        for q in ch['questions']:
            practice_data[f'{page}#{q["id"]}'] = {
                'hint': q['hint'], 'solution': q['solution'], 'why': q['why'], 'output': q.get('output', ''),
                'options': q.get('options'), 'answer': q.get('answer'), 'interview': q['interview'],
                'code': q['format'] in ('Coding', 'SQL', 'PySpark')}

    # ------------------------------------------------------------------ practice hub
    write(C + 'practice/practice.json', json.dumps(practice_data, ensure_ascii=False, separators=(',', ':')))
    fmts = sorted({q['format'] for _, _, q in all_q})
    tags = sorted({t for _, _, q in all_q for t in q['tags']})
    cards = ''.join(
        f'<li class="cr-pq" data-key="{ch_url(m["slug"], c["slug"])}#{q["id"]}" data-level="{q["level"]}" '
        f'data-format="{esc(q["format"])}" data-chapter="{ch_url(m["slug"], c["slug"])}" data-tags="{esc(" ".join(q["tags"]))}">'
        f'<div class="cr-q-meta"><span class="cr-ql cr-ql-{q["level"].lower()}">{q["level"]}</span><span>{esc(q["format"])}</span>'
        f'<span>{esc(chapters[(m["slug"], c["slug"])]["title"])}</span><span class="cr-solved-mark" hidden>Solved</span></div>'
        f'<p class="cr-pq-q">{esc(q["q"])}</p>'
        f'<div class="cr-pq-act"><button type="button" class="cr-b" data-act="hint">Hint</button>'
        f'<button type="button" class="cr-b" data-act="solution">Show solution</button>'
        f'<button type="button" class="cr-b" data-act="solved" aria-pressed="false">Mark solved</button>'
        f'<button type="button" class="cr-b" data-act="bookmark" aria-pressed="false">Bookmark</button>'
        f'<a class="cr-b" href="{ch_url(m["slug"], c["slug"])}#{q["id"]}">Open in chapter</a></div>'
        f'<div class="cr-pq-out" aria-live="polite"></div></li>' for m, c, q in all_q)
    opts = lambda vals: ''.join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in vals)
    ch_opts = ''.join(f'<option value="{ch_url(m["slug"], c["slug"])}">{esc(chapters[(m["slug"], c["slug"])]["title"])}</option>'
                      for m, c in avail)
    pr_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C), ('Practice', C + 'practice/')])}
    <span class="kicker">Practice</span>
    <h1 class="display">Practice questions</h1>
    {review_note}
    <p class="cr-lead">{len(all_q)} questions from {n_avail} chapters, from easy to expert: concepts, debugging, code,
    configuration and architecture design. Try each one before you reveal the solution; mark it solved, bookmark it, or
    come back later to retry.</p>
    <form class="cr-filters" id="cr-filters" aria-label="Filter questions">
      <label>Chapter <select name="chapter"><option value="">All chapters</option>{ch_opts}</select></label>
      <label>Difficulty <select name="level"><option value="">All levels</option>{opts([lv for lv, _ in course_schema.Q_LEVELS])}</select></label>
      <label>Format <select name="format"><option value="">All formats</option>{opts(fmts)}</select></label>
      <label>Topic <select name="tag"><option value="">All topics</option>{opts(tags)}</select></label>
      <label>Status <select name="status"><option value="">Any</option><option value="unsolved">Not solved</option><option value="solved">Solved</option><option value="bookmarked">Bookmarked</option></select></label>
      <button type="button" class="cr-b" id="cr-retry">Retry all solved</button>
      <p class="cr-count" aria-live="polite"></p>
    </form>
    <ol class="cr-pqs" id="cr-pqs" data-src="{C}practice/practice.json">{cards}</ol>
    <p class="cr-note">Found a mistake? Each question in its chapter has a "Report an issue" link.</p>
  </div>
</main>"""
    emit(C + 'practice/', f'Practice questions · {course["short"]} · {SITE}',
         f'{len(all_q)} data engineering, data architecture and agentic AI practice questions with hints, solutions '
         'and interview answers, by level.', pr_body, course_public,
         [('Home', ''), ('Courses', HUB), (course['short'], C), ('Practice', C + 'practice/')])

    # ------------------------------------------------------------------ progress (always noindex: personal)
    catalog = {'chapters': [{'u': ch_url(m['slug'], c['slug']), 't': chapters[(m['slug'], c['slug'])]['title'],
                             'm': m['n'], 'q': len(chapters[(m['slug'], c['slug'])]['questions'])} for m, c in avail],
               'paths': {p['slug']: p['title'] for p in course['paths']}, 'total': n_total}
    pg_body = f"""
<main id="main" class="cr">
  <div class="container cr-wrap">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C), ('My progress', C + 'progress/')])}
    <span class="kicker">Your progress</span>
    <h1 class="display">My course progress</h1>
    <p class="cr-lead">Saved in this browser only: nothing is sent to a server, and clearing your browser data removes it.</p>
    <div id="cr-progress" data-catalog='{esc(json.dumps(catalog, ensure_ascii=False))}'><p class="cr-note">Loading your progress…</p></div>
    <noscript><p>Your progress is stored in your browser and needs JavaScript to display.</p></noscript>
  </div>
</main>"""
    emit(C + 'progress/', f'My course progress · {course["short"]} · {SITE}',
         'Your progress in the course: chapters completed, questions solved, assessment scores and your learning path.',
         pg_body, False, [('Home', ''), ('Courses', HUB), (course['short'], C), ('My progress', C + 'progress/')])

    info = {'url': C, 'title': course['title'], 'tagline': course['tagline'], 'modules': len(modules),
            'paths': len(course['paths']), 'chapters_total': n_total, 'chapters_available': n_avail,
            'chapters_published': n_pub, 'questions': len(all_q), 'scenarios': all_sc,
            'capstones': len(course['capstones']), 'public': course_public}
    return pages, info


AREA_TONES = ('peach', 'lav', 'rose', 'sand')


def chapter_map(ch, page, icon):
    """The chapter's sections as six grouped cards (replaces the long 'On this page' list). Every link is an existing anchor."""
    q = ch['questions']
    code = ch['lab']['code']
    lv = [('simple', 'Simple'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced'), ('architect', 'Architect')]
    groups = [
        ('peach', 'book', 'Concepts and Theory', '#overview',
         f'{len(ch["objectives"])} objectives, then the concepts at four depths.',
         [('Overview', '#overview')] + [(f'Concepts: {n}', f'#concepts-{k}') for k, n in lv]),
        ('lav', 'layers', 'Visual Learning', '#diagrams', f'{len(ch["diagrams"])} annotated diagrams.',
         [(d['title'], f'#diagram-{d["id"]}') for d in ch['diagrams']]),
        ('rose', 'code', 'Hands-on Lab', '#lab',
         f'About {ch["lab_minutes"]} minutes · {len(code)} code example{"s" if len(code) != 1 else ""}'
         f' ({sum(1 for x in code if x["status"] == "tested")} tested).',
         [('Goal, setup and steps', '#lab')]),
        ('sand', 'flame', 'Production Scenarios', '#scenarios', f'{len(ch["scenarios"])} simulated production scenarios.',
         [(s['title'], f'#{s["id"]}') for s in ch['scenarios']]),
        ('lav', 'check', 'Practice and Assessment', '#practice',
         f'{len(q)} practice questions, {len(ch["mistakes"])} common mistakes and a {len(ch["assessment"]["quiz"])}-question assessment.',
         [('Practice questions', '#practice'), ('Common mistakes', '#mistakes'), ('Assessment', '#assessment')]),
        ('peach', 'sparkle', 'Quick Revision', '#revision', 'Key points, terms, a decision guide and references.',
         [('Revision notes', '#revision'), ('Decision guide', '#decision'), ('References', '#references')]),
    ]
    extra = {'#practice': f'<em class="cr-map-st" data-solved="{page}#" data-total="{len(q)}" hidden></em>',
             '#assessment': f'<em class="cr-map-st" data-assess="{page}" hidden></em>'}
    cards = ''.join(
        f'<li><div class="cr-mapcard sd-{tone}">{icon(ic, 24)}<a class="cr-map-t" href="{page}{href}">{title}</a>'
        f'<p>{esc(desc)}</p><ul>' + ''.join(f'<li><a href="{page}{h}">{esc(n)}</a>{extra.get(h, "") if h != href or h == "#practice" else ""}</li>'
                                            for n, h in links) + '</ul></div></li>'
        for tone, ic, title, href, desc, links in groups)
    return (f'<nav class="cr-map" aria-label="Chapter sections"><p class="cr-resume" hidden><a href="{page}">Resume where you left off</a></p>'
            f'<ul class="dsa-cards">{cards}</ul></nav>')


def chapter_body(ch, m, c, page, idx, flat, chapters, C, crumbs_html, icon, url, course, published, ch_url, level_chip, area=None, mod_ctx=None):
    words = len(plain(json.dumps(ch, default=str)).split())
    read_min = max(5, round(words / 220))
    status_banner = ('' if published(ch['status']) else
                     '<p class="cr-banner" role="note"><strong>In technical review.</strong> This chapter is complete '
                     'and being reviewed before publication. It is not listed in search engines yet.</p>')

    def li(items):
        return ''.join(f'<li>{x}</li>' for x in items)

    def issue_link(what):
        from urllib.parse import quote
        t = quote(f'[Course] {ch["title"]}: {what}')
        b = quote(f'Page: https://mitechshots.com/{page}\nItem: {what}\n\nWhat is wrong, and what should it say?\n')
        return f'<a class="cr-issue" href="{ISSUES}?title={t}&amp;body={b}" rel="nofollow noopener" target="_blank">Report an issue</a>'

    # A. overview
    overview = f"""
<section id="overview" class="cr-s"><h2 class="display">Overview</h2>
  {ch['why']}
  <div class="cr-cols">
    <div><h3>You will be able to</h3><ul class="cr-list">{li(esc(x) for x in ch['objectives'])}</ul></div>
    <div><h3>Prerequisites</h3><ul class="cr-list">{li(ch['prerequisites'])}</ul>
         <h3>Useful for</h3><p>{esc(', '.join(ch['roles']))}</p>
         <h3>What you take away</h3><ul class="cr-list">{li(esc(x) for x in ch['outcomes'])}</ul></div>
  </div>
</section>"""
    # B. concepts
    lv_names = [('simple', 'Simple explanation'), ('intermediate', 'Intermediate'), ('advanced', 'Advanced'),
                ('architect', 'Architect perspective')]
    concepts = ('<section id="concepts" class="cr-s"><h2 class="display">Concepts</h2>'
                '<p class="cr-note">Four depths: read as far as you need, or jump to your level.</p>'
                + ''.join(f'<div class="cr-depth" id="concepts-{k}"><h3>{n}</h3>{ch["concepts"][k]}</div>' for k, n in lv_names)
                + '</section>')
    # C. diagrams
    diagrams = ('<section id="diagrams" class="cr-s"><h2 class="display">Diagrams</h2>'
                + ''.join(f'<figure class="cr-fig" id="diagram-{d["id"]}"><div class="cr-svg">{d["svg"]}</div>'
                          f'<figcaption><strong>{esc(d["title"])}.</strong> {esc(d["caption"])}</figcaption></figure>'
                          for d in ch['diagrams']) + '</section>')
    # D. lab
    lab = ch['lab']
    labs = f"""
<section id="lab" class="cr-s"><h2 class="display">Hands-on lab</h2>
  <p class="cr-lab-meta"><span>About {ch['lab_minutes']} minutes</span><span>{esc(ch['versions'])}</span></p>
  <p><strong>Goal:</strong> {esc(lab['goal'])}</p>
  <h3>Setup</h3>{lab['setup']}
  <h3>Steps</h3><ol class="cr-list">{li(lab['steps'])}</ol>
  <h3>Code</h3>
  <p class="cr-note">Labels: <strong>Tested</strong> code is run by the course test suite and the output shown is the
  recorded output; <strong>Illustrative</strong> code shows a pattern to adapt.</p>
  {''.join(code_html(x) for x in lab['code'])}
  <h3>Check your results</h3>{lab['verify']}
  <h3>Go further</h3>{lab['extend']}
</section>"""
    # E. scenarios
    def scen(i, s):
        rows = ''
        for k, n in course_schema.SCENARIO_FIELDS:
            v = s[k]
            if k == 'code':
                v = code_html(v) if isinstance(v, dict) else v
            elif not v.lstrip().startswith('<'):
                v = f'<p>{esc(v) if "<" not in v else v}</p>'
            rows += f'<div class="cr-sf"><h4>{n}</h4>{v}</div>'
        return (f'<details class="cr-scn" id="{s["id"]}"{" open" if i == 0 else ""}><summary><span class="cr-sim">Simulated scenario</span>'
                f'<strong>{esc(s["title"])}</strong><small>{esc(s["industry"])} · {esc(s["kind"])}</small></summary>'
                f'<div class="cr-scn-b">{rows}<p>{issue_link("scenario " + s["id"])}</p></div></details>')
    scenarios = ('<section id="scenarios" class="cr-s"><h2 class="display">Production scenarios</h2>'
                 '<p class="cr-note">Simulated scenarios: realistic and built from common failure patterns, but not '
                 'accounts of a specific organisation. Figures in them are illustrative.</p>'
                 + ''.join(scen(i, s) for i, s in enumerate(ch['scenarios'])) + '</section>')

    # F. practice
    def rel(r):
        if r.startswith('#'):
            return f'<a href="{page}{r}">{dict(SECTION_NAV).get(r[1:], r[1:])} (this chapter)</a>'
        ms, cs = r.split('/')
        mod = next(x for x in course['modules'] if x['slug'] == ms)
        cht = next(x for x in mod['chapters'] if x['slug'] == cs)
        if (ms, cs) in chapters:
            return f'<a href="{ch_url(ms, cs)}">{esc(cht["title"])}</a>'
        return f'{esc(cht["title"])} <small>(Module {mod["n"]}, coming later)</small>'

    # authors tend to write the right answer first; spread answers over A, B, C... the same way on every build
    def spread(items):
        rng = random.Random(page)
        slots = {}
        out = []
        for z in items:
            if not z.get('options'):
                out.append(z)
                continue
            n = len(z['options'])
            if not slots.get(n):
                slots[n] = rng.sample(range(n), n)
            at, rest = slots[n].pop(), [o for j, o in enumerate(z['options']) if j != z['answer']]
            out.append(dict(z, options=rest[:at] + [z['options'][z['answer']]] + rest[at:], answer=at))
        return out

    def question(q):
        opts = ''
        if q.get('options'):
            opts = f'<ol class="cr-opts" type="A" data-answer="{q["answer"]}">' + li(esc(o) for o in q['options']) + '</ol>'
        sol = q['solution']
        sol_html = (f'<pre class="cr-sol-code"><code>{esc(sol)}</code></pre>' if q['format'] in ('Coding', 'SQL', 'PySpark')
                    else f'<p>{esc(sol)}</p>')
        if q.get('options'):
            sol_html = f'<p><strong>Answer: {"ABCDEFG"[q["answer"]]}.</strong></p>' + sol_html
        out = f'<h4>Expected output</h4><pre class="cr-sol-code"><code>{esc(q["output"])}</code></pre>' if q.get('output') else ''
        return f"""
<li class="cr-q" id="{q['id']}" data-key="{page}#{q['id']}" data-level="{q['level']}">
  <div class="cr-q-meta"><span class="cr-ql cr-ql-{q['level'].lower()}">{q['level']}</span><span>{esc(q['format'])}</span>
  <span class="cr-qtags">{' '.join('#' + esc(t) for t in q['tags'])}</span><span class="cr-solved-mark" hidden>Solved</span></div>
  <p class="cr-q-text">{esc(q['q'])}</p>{opts}
  <details class="cr-hint"><summary>Hint</summary><p>{esc(q['hint'])}</p></details>
  <details class="cr-sol"><summary>Show solution</summary>
    {sol_html}{out}
    <h4>Why this works</h4><p>{esc(q['why'])}</p>
    <h4>Alternatives</h4><p>{esc(q['alternatives'])}</p>
    <h4>Common mistakes</h4><p>{esc(q['mistakes'])}</p>
    <h4>Interview-ready answer</h4><p class="cr-interview">{esc(q['interview'])}</p>
    <h4>Related</h4><p>{' · '.join(rel(r) for r in q['related'])}</p>
  </details>
  <div class="cr-pq-act"><button type="button" class="cr-b" data-act="solved" aria-pressed="false">Mark solved</button>
  <button type="button" class="cr-b" data-act="bookmark" aria-pressed="false">Bookmark</button>
  <button type="button" class="cr-b" data-act="retry">Retry</button>{issue_link('question ' + q['id'])}</div>
</li>"""
    levels = [lv for lv, _ in course_schema.Q_LEVELS]
    practice = (f'<section id="practice" class="cr-s"><h2 class="display">Practice questions</h2>'
                f'<p class="cr-note">{len(ch["questions"])} questions: '
                + ', '.join(f'{sum(1 for q in ch["questions"] if q["level"] == lv)} {lv.lower()}' for lv in levels)
                + '. Try each before revealing the solution.</p>'
                '<div class="cr-qfilter" role="group" aria-label="Filter by difficulty"><button type="button" class="cr-b" data-lv="" aria-pressed="true">All</button>'
                + ''.join(f'<button type="button" class="cr-b" data-lv="{lv}" aria-pressed="false">{lv}</button>' for lv in levels)
                + '</div><ol class="cr-qs">' + ''.join(question(q) for q in spread(ch['questions'])) + '</ol></section>')
    # G. mistakes
    mistakes = ('<section id="mistakes" class="cr-s"><h2 class="display">Common mistakes</h2><div class="cr-mistakes">'
                + ''.join(f'<div class="cr-mk"><h3>{esc(x["title"])}</h3><dl><dt>Why it happens</dt><dd>{esc(x["why"])}</dd>'
                          f'<dt>How to detect it</dt><dd>{esc(x["detect"])}</dd><dt>Do this instead</dt><dd>{esc(x["instead"])}</dd>'
                          f'<dt>Exception</dt><dd>{esc(x["caveat"])}</dd></dl></div>' for x in ch['mistakes'])
                + '</div></section>')
    # H. decision guide
    d = ch['decision']
    decision = (f'<section id="decision" class="cr-s"><h2 class="display">Decision guide</h2><p>{esc(d["intro"])}</p>'
                '<div class="cr-table"><table><thead><tr><th scope="col">Situation</th><th scope="col">Choose</th><th scope="col">Why</th></tr></thead><tbody>'
                + ''.join(f'<tr><td>{esc(a)}</td><td><strong>{esc(b)}</strong></td><td>{esc(cc)}</td></tr>' for a, b, cc in d['rows'])
                + '</tbody></table></div></section>')
    # I. assessment
    a = ch['assessment']
    quiz = ''.join(
        f'<fieldset class="cr-aq" data-answer="{z["answer"]}" data-topic="{esc(z["topic"])}"><legend>{i + 1}. {esc(z["q"])}</legend>'
        + ''.join(f'<label><input type="radio" name="a{i}" value="{j}"> {esc(o)}</label>' for j, o in enumerate(z['options']))
        + f'<p class="cr-aq-ex" hidden>{esc(z["explain"])}</p></fieldset>' for i, z in enumerate(spread(a['quiz'])))
    assessment = f"""
<section id="assessment" class="cr-s"><h2 class="display">Assessment</h2>
  <p class="cr-note">Different from the practice questions. Answer all {len(a['quiz'])}, then check: pass mark {a['pass_mark']} of {len(a['quiz'])}.
  Your best score is saved in this browser.</p>
  <form class="cr-assess" data-slug="{page}" data-pass="{a['pass_mark']}">{quiz}
    <button type="submit" class="btn btn-rust">Check my answers</button>
    <div class="cr-assess-out" aria-live="polite"></div>
  </form>
  <h3>Assignment</h3>{a['assignment']}
  <h3>Scoring</h3>{a['scoring']}
</section>"""
    # J. revision
    r = ch['revision']
    revision = f"""
<section id="revision" class="cr-s"><h2 class="display">Revision notes</h2>
  <div class="cr-cols"><div><h3>Key points</h3><ul class="cr-list">{li(esc(x) for x in r['notes'])}</ul>
  <h3>Best practices</h3><ul class="cr-list">{li(esc(x) for x in r['practices'])}</ul>
  <h3>Interview talking points</h3><ul class="cr-list">{li(esc(x) for x in r['talking'])}</ul></div>
  <div><h3>Terms</h3><dl class="cr-terms">{''.join(f'<dt>{esc(t)}</dt><dd>{esc(dd)}</dd>' for t, dd in r['terms'])}</dl></div></div>
  <h3>Quick reference</h3>
  <div class="cr-table"><table><thead><tr><th scope="col">Item</th><th scope="col">Value</th><th scope="col">Note</th></tr></thead><tbody>
  {''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(v)}</td><td>{esc(n)}</td></tr>' for k, v, n in r['configs'])}</tbody></table></div>
</section>"""
    # K. references
    refs = f"""
<section id="references" class="cr-s"><h2 class="display">References</h2>
  <ul class="cr-reflist">{''.join(f'<li><a href="{esc(x["url"])}" rel="noopener" target="_blank">{esc(x["title"])}</a><small>{esc(x["version"])} · {esc(x["note"])}</small></li>' for x in ch['references'])}</ul>
  <p class="cr-note">Versions: {esc(ch['versions'])} Chapter version {esc(ch['version'])}, last updated {ch['updated']}, technically reviewed {ch['reviewed']}.
  {issue_link('chapter')}</p>
</section>"""
    prev_ = flat[idx - 1] if idx > 0 else None
    next_ = flat[idx + 1] if idx + 1 < len(flat) else None
    pn = '<nav class="cr-pn" aria-label="Chapter navigation">'
    if prev_:
        pn += f'<a href="{ch_url(prev_[0]["slug"], prev_[1]["slug"])}"><small>Previous available chapter</small>{esc(chapters[(prev_[0]["slug"], prev_[1]["slug"])]["title"])}</a>'
    if next_:
        pn += f'<a class="cr-pn-next" href="{ch_url(next_[0]["slug"], next_[1]["slug"])}"><small>Next available chapter</small>{esc(chapters[(next_[0]["slug"], next_[1]["slug"])]["title"])}</a>'
    pn += '</nav>'
    modbar = ''
    if mod_ctx:
        murls, pos = mod_ctx
        step = lambda u, lbl, cls: f'<a class="cr-b {cls}" href="{u}" rel="{cls[3:]}">{lbl}</a>' if u else ''
        modbar = (f'<div class="cr-modbar"><span>Chapter {pos + 1} of {len(murls)} in <a href="{C}{m["slug"]}/">Module {m["n"]}</a></span>'
                  f'<span class="cr-aprog" data-chs="{" ".join(murls)}"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                  f'<em>0 of {len(murls)} completed</em></span>'
                  f'<span class="cr-modstep">{step(murls[pos - 1] if pos else "", "Previous chapter", "cr-prev")}'
                  f'{step(murls[pos + 1] if pos + 1 < len(murls) else "", "Next chapter", "cr-next")}</span></div>')
    return f"""
<main id="main" class="cr cr-chapter">
  <div class="container">
    {crumbs_html([('Home', ''), ('Courses', HUB), (course['short'], C)] + ([area] if area else []) + [(f'Module {m["n"]}', f'{C}{m["slug"]}/')])}
      <article class="cr-art">
        <span class="kicker">Module {m['n']} · {esc(m['title'])}</span>
        <h1 class="display cr-h1">{esc(ch['title'])}</h1>
        <p class="cr-meta">{level_chip(ch['level'])}<span>About {read_min} min read</span><span>Lab about {ch['lab_minutes']} min</span>
        <span>{len(ch['scenarios'])} scenarios</span><span>{len(ch['questions'])} questions</span><span>Updated {ch['updated']}</span></p>
        {status_banner}
        <div class="cr-actions"><button type="button" class="cr-b" id="cr-complete" aria-pressed="false">Mark chapter complete</button>
        <button type="button" class="cr-b" id="cr-bookmark" aria-pressed="false">Bookmark chapter</button>
        <a class="cr-b" href="{C}progress/">My progress</a></div>
        {modbar}
        {chapter_map(ch, page, icon)}
        {overview}{concepts}{diagrams}{labs}{scenarios}{practice}{mistakes}{decision}{assessment}{revision}{refs}
        {pn}
      </article>
  </div>
</main>"""


COURSE_CSS = r'''
/* courses (tools/build_courses.py) */
.cr-wrap { max-width: 1040px; padding-top: 28px; padding-bottom: 64px; }
.cr .crumbs { display: flex; flex-wrap: wrap; gap: 8px; font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 24px 0 18px; }
.cr .crumbs a { color: var(--rust); text-decoration: none; }
.cr h1.display { font-size: clamp(34px, 4.2vw, 54px); line-height: 1.05; margin: 10px 0 12px; text-wrap: balance; }
.cr-h2 { font-size: clamp(26px, 3vw, 34px); margin: 44px 0 10px; }
.cr-lead { font-size: 18.5px; color: var(--muted); max-width: 780px; }
.cr-tagline { font-family: var(--serif); font-size: 22px; font-style: italic; color: var(--plum); margin: 0 0 14px; }
.cr-banner { background: var(--lav-soft); border-left: 5px solid var(--plum); padding: 12px 16px; border-radius: 10px; max-width: 820px; }
.cr-note { color: var(--muted); font-size: 15px; }
.cr-list li { margin: 6px 0; }
.cr-stats { display: flex; flex-wrap: wrap; gap: 28px; margin: 22px 0; padding: 18px 0; border-block: 1px solid var(--line); }
.cr-stats strong { display: block; font-family: var(--serif); font-size: 32px; line-height: 1; }
.cr-stats span { font-size: 12.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.cr-cards, .cr-refs, .cr-reflist { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }
.cr-cards a, .cr-refs li { display: block; background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 16px 18px; text-decoration: none; color: var(--ink); height: 100%; }
.cr-cards a:hover { border-color: var(--rust); }
.cr-cards small, .cr-refs small, .cr-reflist small { display: block; color: var(--muted); font-size: 14px; margin-top: 4px; }
.cr-reflist { grid-template-columns: 1fr; }
.cr-feature { display: grid; gap: 10px; background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); padding: 28px; text-decoration: none; color: var(--ink); box-shadow: var(--shadow); margin-top: 18px; }
.cr-feature strong { font-size: clamp(26px, 3vw, 36px); line-height: 1.1; }
.cr-feature em { font-family: var(--serif); color: var(--plum); font-size: 19px; }
.cr-feature-meta { display: flex; flex-wrap: wrap; gap: 8px 18px; color: var(--muted); font-weight: 600; font-size: 15px; }
.cr-feature .btn { justify-self: start; }
.cr-sec h3 { font-family: var(--serif); font-size: 22px; margin: 28px 0 10px; color: var(--plum); }
.cr-mod { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; margin: 10px 0; }
.cr-mod > summary { cursor: pointer; padding: 14px 18px; display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: baseline; }
.cr-mn { font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--rust); }
.cr-mt { font-weight: 700; font-size: 18px; }
.cr-mc { margin-left: auto; color: var(--muted); font-size: 14px; }
.cr-mod-b { padding: 0 18px 14px; }
.cr-case { color: var(--muted); }
.cr-chs { padding-left: 22px; }
.cr-ch { margin: 6px 0; }
.cr-ch small { display: block; color: var(--muted); font-size: 14px; }
.cr-ch:not(.is-on) > span:first-child { color: var(--muted); }
.cr-lv, .cr-tag, .cr-ql { display: inline-block; font-size: 12px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; border-radius: 999px; padding: 2px 9px; margin-left: 8px; vertical-align: 2px; }
.cr-lv { background: var(--sand); color: var(--ink); }
.cr-lv-E { background: var(--coffee); color: #fcf8f1; }
.cr-lv-A { background: var(--lav); color: var(--plum); }
.cr-tag { background: var(--tint); color: var(--rust-dark); }
.cr-tag-later { background: transparent; border: 1px solid var(--line); color: var(--muted); }
.cr-done-mark, .cr-solved-mark { font-size: 12px; font-weight: 700; color: var(--plum); margin-left: 8px; }
.cr-more { font-weight: 700; display: inline-flex; gap: 6px; align-items: center; }
.cr-path { border-top: 1px solid var(--line); padding-top: 18px; margin-top: 28px; scroll-margin-top: 90px; }
.cr-path h2 { font-size: 28px; margin: 0; }
.cr-path.is-rec { background: var(--paper); border: 2px solid var(--plum); border-radius: 18px; padding: 18px 20px; }
.cr-rec { display: inline-block; background: var(--plum); color: #fff; border-radius: 999px; padding: 3px 12px; font-weight: 700; font-size: 13px; }
.cr-path-meta { color: var(--muted); font-weight: 600; margin: 4px 0; }
.cr-diag { background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 16px 20px; margin: 18px 0; }
.cr-diag > summary { cursor: pointer; font-weight: 700; }
.cr-dq, .cr-aq { border: 0; padding: 0; margin: 16px 0; }
.cr-dq legend, .cr-aq legend { font-weight: 700; margin-bottom: 6px; }
.cr-dq label, .cr-aq label { display: block; padding: 6px 10px; border-radius: 10px; cursor: pointer; }
.cr-dq label:hover, .cr-aq label:hover { background: var(--sand); }
.cr-diag-out { font-weight: 700; color: var(--plum); }
.cr-proj { border-top: 1px solid var(--line); padding-top: 14px; margin-top: 22px; }
.cr-proj h2 { font-size: 24px; margin: 0 0 6px; }
/* chapter layout */
.cr-art { max-width: 880px; min-width: 0; }
.cr-meta { display: flex; flex-wrap: wrap; gap: 6px 16px; color: var(--muted); font-size: 15px; align-items: center; }
.cr-meta .cr-lv { margin-left: 0; }
.cr-actions, .cr-pq-act { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0; align-items: center; }
.cr-b { font: 700 14px var(--sans); border: 1.5px solid var(--line); background: var(--paper); color: var(--ink); border-radius: 999px; padding: 8px 14px; cursor: pointer; text-decoration: none; }
.cr-b:hover { border-color: var(--rust); }
.cr-b[aria-pressed="true"] { background: var(--plum); border-color: var(--plum); color: #fff; }
.cr-s { scroll-margin-top: 90px; border-top: 1px solid var(--line); margin-top: 36px; padding-top: 8px; }
.cr-s > h2 { font-size: clamp(26px, 3vw, 34px); margin: 18px 0 10px; }
.cr-s h3 { font-size: 20px; margin: 22px 0 8px; }
.cr-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; }
.cr-depth { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 4px 20px 10px; margin: 14px 0; scroll-margin-top: 90px; }
.cr-art code { background: var(--sand); padding: 1px 5px; border-radius: 5px; font-size: .92em; }
.cr-art pre code { background: none; padding: 0; font-size: inherit; }
.cr-fig { margin: 18px 0 26px; }
.cr-svg { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 14px; overflow-x: auto; }
.cr-svg svg { display: block; width: 100%; min-width: 520px; height: auto; }
.cr-fig figcaption { color: var(--muted); font-size: 15px; margin-top: 8px; }
.cr-lab-meta { display: flex; flex-wrap: wrap; gap: 6px 18px; color: var(--muted); font-size: 15px; }
.cr-codefig { margin: 16px 0 22px; }
.cr-code-h { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; font-weight: 700; font-size: 15px; margin-bottom: 6px; }
.cr-file { font: 600 13px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; color: var(--muted); }
.cr-st { margin-left: auto; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; border-radius: 999px; padding: 2px 10px; }
.cr-st-tested { background: var(--plum); color: #fff; }
.cr-st-illustrative { background: var(--mustard); color: var(--ink); }
.cr-st-untested { background: var(--rust); color: #fff; }
.cr-codefig .qa-code pre { max-height: 560px; }
.cr-out pre, .cr-sol-code { margin: 0; background: var(--sand); color: var(--ink); padding: 14px 18px; border-radius: 14px; overflow-x: auto; font: 500 13.5px/1.55 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; white-space: pre; }
.cr-out { margin-top: 10px; }
.cr-scn { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; margin: 12px 0; scroll-margin-top: 90px; }
.cr-scn > summary { cursor: pointer; padding: 14px 18px; display: grid; gap: 2px; }
.cr-scn > summary small { color: var(--muted); }
.cr-sim { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--plum); }
.cr-scn-b { padding: 0 18px 12px; }
.cr-sf h4 { margin: 16px 0 4px; font-size: 13px; letter-spacing: .1em; text-transform: uppercase; color: var(--rust-dark); }
.cr-sf p, .cr-sf ul, .cr-sf ol { margin-top: 4px; }
.cr-qfilter { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 4px; }
.cr-qs, .cr-pqs { list-style: none; padding: 0; }
.cr-q, .cr-pq { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 14px 18px; margin: 12px 0; scroll-margin-top: 90px; }
.cr-q.is-solved, .cr-pq.is-solved { border-color: var(--plum); }
.cr-q-meta { display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: center; color: var(--muted); font-size: 14px; }
.cr-q-meta .cr-ql { margin-left: 0; }
.cr-ql-easy { background: var(--sand); color: var(--ink); }
.cr-ql-intermediate { background: var(--tint); color: var(--rust-dark); }
.cr-ql-advanced { background: var(--lav); color: var(--plum); }
.cr-ql-expert { background: var(--coffee); color: #fcf8f1; }
.cr-qtags { font-size: 13px; }
.cr-q-text, .cr-pq-q { font-weight: 600; margin: 8px 0; }
.cr-hint, .cr-sol { margin: 6px 0; }
.cr-hint > summary, .cr-sol > summary { cursor: pointer; font-weight: 700; color: var(--rust); }
.cr-sol h4 { margin: 12px 0 2px; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.cr-interview { border-left: 4px solid var(--plum); padding-left: 12px; font-style: italic; }
.cr-issue { font-size: 14px; color: var(--muted); }
.cr-mistakes { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 14px; }
.cr-mk { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 4px 18px 10px; }
.cr-mk dt { font-weight: 700; font-size: 13px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin-top: 8px; }
.cr-mk dd { margin: 2px 0 0; }
.cr-table { overflow-x: auto; }
.cr-table table { border-collapse: collapse; width: 100%; background: var(--paper); border-radius: 12px; overflow: hidden; font-size: 15.5px; }
.cr-table th, .cr-table td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }
.cr-table th { background: var(--sand); }
.cr-terms dt { font-weight: 700; margin-top: 8px; }
.cr-terms dd { margin: 2px 0 0; }
.cr-assess { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 6px 20px 16px; }
.cr-aq.is-right legend::after { content: "  Correct"; color: var(--plum); }
.cr-aq.is-wrong legend::after { content: "  Not quite"; color: var(--rust); }
.cr-aq-ex { color: var(--muted); margin: 4px 10px; }
.cr-assess-out { margin-top: 12px; font-weight: 600; }
.cr-pn { display: flex; justify-content: space-between; gap: 14px; margin-top: 44px; border-top: 1px solid var(--line); padding-top: 18px; }
.cr-pn a { display: grid; text-decoration: none; font-weight: 700; max-width: 48%; }
.cr-pn small { color: var(--muted); font-weight: 600; }
.cr-pn-next { margin-left: auto; text-align: right; }
.cr-filters { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: end; background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 14px 18px; margin: 18px 0; }
.cr-filters label { display: grid; gap: 4px; font-size: 13px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
.cr-filters select { font: 500 15px var(--sans); padding: 7px 10px; border-radius: 10px; border: 1.5px solid var(--line); background: #fff; color: var(--ink); max-width: 260px; }
.cr-count { flex-basis: 100%; margin: 0; color: var(--muted); }
.cr-pq-out:empty { display: none; }
.cr-pq-out { border-top: 1px dashed var(--line); margin-top: 8px; padding-top: 8px; }
.cr-prog-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 14px; margin: 18px 0; }
.cr-prog-grid div { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; }
.cr-prog-grid strong { display: block; font-family: var(--serif); font-size: 30px; }
.cr-bar { height: 10px; background: var(--sand); border-radius: 999px; overflow: hidden; margin: 8px 0 16px; }
.cr-bar i { display: block; height: 100%; background: var(--plum); }
/* home page card */
.cr-home { padding-top: 10px; }
.cr-home-card { display: grid; grid-template-columns: 1.4fr 1fr; gap: 24px; align-items: center; background: var(--coffee); color: #fcf8f1; border-radius: var(--radius); padding: 30px 34px; text-decoration: none; }
.cr-home-card .kicker { color: var(--mustard); }
.cr-home-card h2 { font-size: clamp(26px, 3vw, 38px); line-height: 1.1; margin: 8px 0; color: #fcf8f1; }
.cr-home-card em { font-family: var(--serif); color: var(--lav); font-size: 19px; }
.cr-home-card ul { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.cr-home-card li strong { display: block; font-family: var(--serif); font-size: 28px; line-height: 1; }
.cr-home-card li span { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #d9cbb8; }
.cr-home-card .btn { margin-top: 14px; }
/* diagrams: colours come from variables, so a dark theme only has to redefine them */
.dg { --dg-box: var(--paper); --dg-stroke: #8f7f6a; --dg-ink: var(--ink); --dg-muted: var(--muted); --dg-hot: var(--rust); --dg-null: var(--plum); --dg-warn: #f5dfa6; --dg-acc: var(--lav-soft); }
.dg text { font-family: var(--sans); font-size: 13px; }
.dg-box, .dg-box rect { fill: var(--dg-box); stroke: var(--dg-stroke); stroke-width: 1.2; }
.dg-hot { fill: var(--dg-hot); } .dg-null { fill: var(--dg-null); }
.dg-warn { fill: var(--dg-warn); stroke: #b8891f; stroke-width: 1.2; }
.dg-acc, .dg-acc rect { fill: var(--dg-acc); stroke: var(--dg-null); stroke-width: 1.4; }
.dg-txt { fill: var(--dg-ink); font-weight: 600; } .dg-txt-inv { fill: #fff; font-weight: 700; }
.dg-mut, .dg-mut text { fill: var(--dg-muted); font-size: 12px; }
.dg-line, .dg-line line, .dg-line path { stroke: var(--dg-ink); stroke-width: 1.4; fill: none; }
.dg-arrow { fill: var(--dg-ink); }
.dg-ring { fill: none; stroke: var(--line); stroke-width: 2; stroke-dasharray: 6 6; }
@media (max-width: 980px) {
  .cr-cols, .cr-home-card { grid-template-columns: 1fr; }
}
@media (max-width: 560px) { .cr-wrap { padding-top: 12px; } .cr-mc { margin-left: 0; flex-basis: 100%; } .cr-pn { flex-direction: column; } .cr-pn a { max-width: none; } }

/* masterclass hub: area and module cards reuse the FAANG / DSA card styles (sysdesign.css, faang.css) */
.cr .cr-areas { margin-top: 18px; }
.cr .dsa-card .cr-mnum { font-size: 12.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.cr .dsa-card .cr-cprog { font-weight: 700; color: var(--ink); }
.cr .cr-cprog-line { font-weight: 600; color: var(--ink); }
.cr-ch.is-done .cr-done-mark::before { content: '\2713  '; }
.cr-ascore { font-size: 12.5px; font-weight: 700; color: var(--muted); margin-left: 8px; }
.cr-pfacts { display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; margin: 12px 0; }
.cr-pfacts dt { font-weight: 700; color: var(--muted); font-size: 14px; }
.cr-pfacts dd { margin: 0; }
@media (max-width: 560px) { .cr-pfacts { grid-template-columns: 1fr; } .cr-pfacts dd { margin-bottom: 6px; } }

/* learning areas (module pages) and the chapter map: the shared pastel cards (sd-* tones from sysdesign.css) */
.cr-mfacts { font-weight: 600; color: var(--ink); margin: 14px 0; }
.cr-mprog { background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 16px 20px; max-width: 760px; margin: 18px 0; }
.cr-mprog-top { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.cr-mprog p { margin: 14px 0 0; }
.cr-mprog .dash-track span, .cr-aprog .dash-track span { transition: width .3s; }
.cr-areas-grid { margin-top: 16px; }
.cr-area { height: 100%; box-sizing: border-box; display: flex; flex-direction: column; gap: 8px; padding: 22px 24px; border-radius: 18px; border: 1px solid transparent; transition: border-color .15s ease; }
.cr-area:hover, .cr-area:focus-within { border-color: var(--line); }
.cr-area-h { display: flex; align-items: center; gap: 10px; }
.cr-area-h svg { width: 24px; height: 24px; flex: none; }
.cr-area h3 { margin: 0; font-size: 20px; line-height: 1.3; color: var(--ink); }
.cr-area p { margin: 0; color: var(--muted); font-size: 15.5px; line-height: 1.55; }
.cr-area .cr-area-facts { font-size: 14px; font-weight: 600; color: var(--ink); }
.cr-aprog { display: flex; align-items: center; gap: 10px; }
.cr-aprog .dash-track { flex: 1; height: 8px; background: var(--paper); }
.cr-aprog em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); white-space: nowrap; }
.cr-aprog.is-started em { color: var(--rust); }
.cr-area-chs { list-style: none; margin: 6px 0 0; padding: 10px 0 0; border-top: 1px solid var(--line); display: grid; gap: 4px; }
.cr-area-chs .cr-ch { margin: 0; padding: 6px 8px; border-radius: 10px; }
.cr-area-chs .cr-ch:hover { background: var(--paper); }
.cr-area-chs .cr-ch a { font-weight: 700; color: var(--ink); text-decoration: none; }
.cr-area-chs .cr-ch a:hover { color: var(--rust); text-decoration: underline; }
.cr-area-chs .cr-lv { margin-left: 6px; }
.cr-area-chs small { font-size: 13.5px; }
.cr-modbar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px; margin: 16px 0 6px; padding: 12px 16px; border-radius: 14px; background: var(--paper); border: 1px solid var(--line); font-size: 14.5px; font-weight: 600; }
.cr-modbar .cr-aprog { flex: 1 1 200px; }
.cr-modbar .cr-aprog .dash-track { background: var(--soft); }
.cr-modstep { display: flex; gap: 8px; }
.cr-map { margin: 22px 0 8px; }
.cr-map .dsa-cards { margin: 12px 0 0; }
.cr-mapcard { height: 100%; box-sizing: border-box; display: flex; flex-direction: column; gap: 6px; padding: 20px 22px; border-radius: 18px; border: 1px solid transparent; transition: border-color .15s ease; }
.cr-mapcard:hover, .cr-mapcard:focus-within { border-color: var(--line); }
.cr-mapcard svg { width: 24px; height: 24px; }
.cr-map-t { font-size: 19px; font-weight: 700; line-height: 1.3; color: var(--ink); text-decoration: none; }
.cr-map-t:hover { color: var(--rust); text-decoration: underline; }
.cr-mapcard p { margin: 0; color: var(--muted); font-size: 15px; line-height: 1.5; }
.cr-mapcard ul { list-style: none; margin: 4px 0 0; padding: 8px 0 0; border-top: 1px solid var(--line); display: grid; gap: 2px; }
.cr-mapcard li { margin: 0; font-size: 14.5px; line-height: 1.4; }
.cr-mapcard li a { color: var(--ink); text-decoration: none; display: inline-block; padding: 3px 0; }
.cr-mapcard li a:hover { color: var(--rust); text-decoration: underline; }
.cr-map-st { font-style: normal; font-size: 13px; font-weight: 700; color: var(--rust); margin-left: 8px; }
.cr-resume { margin: 0 0 4px; font-weight: 700; }
.cr-opts[data-answer] li { cursor: pointer; border-radius: 8px; padding: 2px 6px; }
.cr-opts[data-answer] li:hover, .cr-opts[data-answer] li:focus-visible { background: var(--soft); }
.cr-opts li.is-right { background: var(--ok-soft); color: var(--ok-text); font-weight: 700; }
.cr-opts li.is-wrong { background: var(--bad-soft); color: var(--bad-text); text-decoration: line-through; }
.cr-codefig .qa-code.cr-fold pre { max-height: 22em; overflow: hidden; -webkit-mask-image: linear-gradient(#000 75%, transparent); mask-image: linear-gradient(#000 75%, transparent); }
.cr-expand { margin: 8px 0 0; }
@media print { .cr-map, .cr-modbar { display: none; } .cr-codefig .qa-code.cr-fold pre { max-height: none; -webkit-mask-image: none; mask-image: none; } }
'''

COURSE_JS = r'''
  // ---- courses (tools/build_courses.py): progress kept in this browser under mt_course_v1
  (function () {
    if (!document.querySelector('.cr')) return;
    var KEY = 'mt_course_v1';
    function load() { try { var d = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { d = {}; }
      d.done = d.done || {}; d.solved = d.solved || {}; d.bm = d.bm || {}; d.quiz = d.quiz || {}; return d; }
    function save(d) { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {} }
    function ev(name) { if (window.MT_P && MT_P.event) MT_P.event(name); }
    function press(b, on) { if (b) b.setAttribute('aria-pressed', String(!!on)); }
    var body = document.body, chapter = body.getAttribute('data-chapter'), title = body.getAttribute('data-title');

    // chapter: complete and bookmark, plus the site-wide recent list and bookmarks
    if (chapter) {
      if (window.MT_P && MT_P.visit) MT_P.visit({ url: chapter, title: title, kind: 'course', track: 'de' });
      var cb = document.getElementById('cr-complete'), bb = document.getElementById('cr-bookmark');
      press(cb, load().done[chapter]);
      press(bb, window.MT_P && MT_P.isBookmarked ? MT_P.isBookmarked(chapter) : false);
      cb && cb.addEventListener('click', function () {
        var d = load(); if (d.done[chapter]) delete d.done[chapter]; else { d.done[chapter] = Date.now(); ev('course-chapter-complete'); }
        save(d); press(cb, d.done[chapter]); cb.textContent = d.done[chapter] ? 'Chapter completed' : 'Mark chapter complete';
      });
      if (cb && load().done[chapter]) cb.textContent = 'Chapter completed';
      bb && bb.addEventListener('click', function () {
        if (window.MT_P && MT_P.toggleBookmark) press(bb, MT_P.toggleBookmark({ url: chapter, title: title, kind: 'course', track: 'de' }));
      });
      // practice level filter
      Array.prototype.forEach.call(document.querySelectorAll('.cr-qfilter [data-lv]'), function (b, _, all) {
        b.addEventListener('click', function () {
          var lv = b.getAttribute('data-lv');
          Array.prototype.forEach.call(all, function (x) { press(x, x === b); });
          Array.prototype.forEach.call(document.querySelectorAll('.cr-q'), function (q) { q.hidden = !!lv && q.getAttribute('data-level') !== lv; });
        });
      });
      Array.prototype.forEach.call(document.querySelectorAll('.cr-sol'), function (s) {
        s.addEventListener('toggle', function () { if (s.open) ev('course-solution-reveal'); });
      });
    }

    // question cards (chapter and practice page): solved, bookmark, retry
    function paintQ(el) {
      var d = load(), k = el.getAttribute('data-key');
      el.classList.toggle('is-solved', !!d.solved[k]);
      var m = el.querySelector('.cr-solved-mark'); if (m) m.hidden = !d.solved[k];
      press(el.querySelector('[data-act="solved"]'), d.solved[k]);
      press(el.querySelector('[data-act="bookmark"]'), d.bm[k]);
    }
    var qs = document.querySelectorAll('.cr-q, .cr-pq');
    Array.prototype.forEach.call(qs, function (el) {
      paintQ(el);
      el.addEventListener('click', function (e) {
        var b = e.target.closest('button[data-act]'); if (!b) return;
        var act = b.getAttribute('data-act'), k = el.getAttribute('data-key'), d = load();
        if (act === 'solved') { if (d.solved[k]) delete d.solved[k]; else { d.solved[k] = Date.now(); ev('course-question-solved'); } }
        else if (act === 'bookmark') { if (d.bm[k]) delete d.bm[k]; else d.bm[k] = Date.now(); }
        else if (act === 'retry') { delete d.solved[k]; Array.prototype.forEach.call(el.querySelectorAll('details'), function (x) { x.open = false; }); }
        else { reveal(el, act); return; }
        save(d); paintQ(el); filter();
      });
    });

    // practice page: hint and solution are fetched from the chapter data on demand
    var list = document.getElementById('cr-pqs'), data = null;
    function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
    function reveal(el, act) {
      var out = el.querySelector('.cr-pq-out');
      function show() {
        var q = data[el.getAttribute('data-key')]; if (!q) return;
        if (act === 'hint') out.innerHTML = '<p><strong>Hint:</strong> ' + esc(q.hint) + '</p>';
        else {
          var ans = q.options ? '<p><strong>Answer: ' + 'ABCDEFG'.charAt(q.answer) + '.</strong></p>' : '';
          out.innerHTML = ans + (q.code ? '<pre class="cr-sol-code"><code>' + esc(q.solution) + '</code></pre>' : '<p>' + esc(q.solution) + '</p>') +
            (q.output ? '<p><strong>Expected output:</strong></p><pre class="cr-sol-code"><code>' + esc(q.output) + '</code></pre>' : '') +
            '<p><strong>Why:</strong> ' + esc(q.why) + '</p><p class="cr-interview">' + esc(q.interview) + '</p>';
          ev('course-solution-reveal');
        }
      }
      if (data) return show();
      out.textContent = 'Loading…';
      fetch(list.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (j) { data = j; show(); })
        .catch(function () { out.textContent = 'Could not load the answer. Open the question in its chapter instead.'; });
    }
    var form = document.getElementById('cr-filters');
    function filter() {
      if (!form || !list) return;
      var f = {}; Array.prototype.forEach.call(form.querySelectorAll('select'), function (s) { f[s.name] = s.value; });
      var d = load(), n = 0;
      Array.prototype.forEach.call(list.children, function (el) {
        var k = el.getAttribute('data-key');
        var ok = (!f.chapter || el.getAttribute('data-chapter') === f.chapter) && (!f.level || el.getAttribute('data-level') === f.level) &&
          (!f.format || el.getAttribute('data-format') === f.format) && (!f.tag || (' ' + el.getAttribute('data-tags') + ' ').indexOf(' ' + f.tag + ' ') >= 0) &&
          (!f.status || (f.status === 'solved' ? d.solved[k] : f.status === 'unsolved' ? !d.solved[k] : d.bm[k]));
        el.hidden = !ok; if (ok) n++;
      });
      form.querySelector('.cr-count').textContent = n + ' of ' + list.children.length + ' questions shown';
    }
    if (form) {
      form.addEventListener('change', filter); filter();
      document.getElementById('cr-retry').addEventListener('click', function () {
        var d = load(); Array.prototype.forEach.call(list.children, function (el) { delete d.solved[el.getAttribute('data-key')]; });
        save(d); Array.prototype.forEach.call(list.children, function (el) { paintQ(el); var o = el.querySelector('.cr-pq-out'); o.innerHTML = ''; }); filter();
      });
    }

    // assessment
    Array.prototype.forEach.call(document.querySelectorAll('.cr-assess'), function (f) {
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var qsets = f.querySelectorAll('.cr-aq'), score = 0, missing = 0, topics = [];
        Array.prototype.forEach.call(qsets, function (q) {
          var c = q.querySelector('input:checked');
          if (!c) { missing++; return; }
        });
        var out = f.querySelector('.cr-assess-out');
        if (missing) { out.textContent = 'Answer every question first (' + missing + ' left).'; return; }
        Array.prototype.forEach.call(qsets, function (q) {
          var ok = q.querySelector('input:checked').value === q.getAttribute('data-answer');
          q.classList.toggle('is-right', ok); q.classList.toggle('is-wrong', !ok);
          q.querySelector('.cr-aq-ex').hidden = false;
          if (ok) score++; else topics.push(q.getAttribute('data-topic'));
        });
        var pass = +f.getAttribute('data-pass'), slug = f.getAttribute('data-slug'), d = load(), r = d.quiz[slug] || { best: 0, attempts: 0 };
        d.quiz[slug] = { best: Math.max(r.best, score), last: score, total: qsets.length, attempts: r.attempts + 1, ts: Date.now() };
        save(d); ev('course-assessment');
        out.innerHTML = 'You scored ' + score + ' of ' + qsets.length + (score >= pass ? '. Passed.' : '. The pass mark is ' + pass + '.') +
          (topics.length ? ' Revise: ' + esc(topics.join(', ')) + '.' : '') + ' Best so far: ' + d.quiz[slug].best + '.';
      });
    });

    // learning paths diagnostic
    var dg = document.getElementById('cr-diagnostic');
    function markPath(slug) {
      Array.prototype.forEach.call(document.querySelectorAll('.cr-path'), function (p) {
        var on = p.getAttribute('data-path') === slug; p.classList.toggle('is-rec', on); p.querySelector('.cr-rec').hidden = !on;
      });
    }
    if (dg) {
      var scores = JSON.parse(dg.getAttribute('data-scores')), names = JSON.parse(dg.getAttribute('data-names'));
      if (load().path) markPath(load().path);
      dg.addEventListener('submit', function (e) {
        e.preventDefault();
        var tot = {}, answered = 0;
        scores.forEach(function (opts, i) {
          var c = dg.querySelector('input[name="d' + i + '"]:checked'); if (!c) return; answered++;
          var s = opts[+c.value]; for (var k in s) tot[k] = (tot[k] || 0) + s[k];
        });
        var out = dg.querySelector('.cr-diag-out');
        if (answered < scores.length) { out.textContent = 'Answer all ' + scores.length + ' questions first.'; return; }
        var best = Object.keys(tot).sort(function (a, b) { return tot[b] - tot[a]; })[0];
        var d = load(); d.path = best; save(d); ev('course-diagnostic');
        out.innerHTML = 'Suggested path: <a href="' + location.pathname + '#' + best + '">' + esc(names[best]) + '</a>';
        markPath(best);
      });
    }

    // learning areas, module progress and resume, and the chapter map
    (function () {
      var d = load();
      Array.prototype.forEach.call(document.querySelectorAll('.cr-aprog[data-chs]'), function (el) {
        var u = el.getAttribute('data-chs').split(' '), n = u.filter(function (x) { return d.done[x]; }).length;
        el.querySelector('.dash-track span').style.width = Math.round(100 * n / u.length) + '%';
        el.querySelector('em').textContent = n === u.length ? 'All ' + u.length + ' completed' : n + ' of ' + u.length + ' completed';
        el.classList.toggle('is-started', n > 0);
        var st = el.closest('.ge-stage');    // a module stage on a learning path: complete when every chapter is
        if (st && n === u.length) { st.classList.add('is-done'); st.classList.remove('is-known'); var lb = st.querySelector('.ge-state'); if (lb) lb.textContent = 'Completed'; }
      });
      var mp = document.querySelector('.cr-mprog[data-chs]');
      if (mp) {
        var u = mp.getAttribute('data-chs').split(' '), t = JSON.parse(mp.getAttribute('data-titles'));
        var n = u.filter(function (x) { return d.done[x]; }).length, pct = Math.round(100 * n / u.length), nx = -1;
        for (var i = 0; i < u.length; i++) if (!d.done[u[i]]) { nx = i; break; }
        mp.querySelector('[data-k="count"]').textContent = n + ' of ' + u.length + ' chapters completed';
        mp.querySelector('[data-k="pct"]').textContent = pct + '%';
        mp.querySelector('.dash-track span').style.width = pct + '%';
        var a = mp.querySelector('[data-k="resume"]');
        if (nx < 0) { a.textContent = 'Module complete. Review: ' + t[0]; a.href = u[0]; }
        else { a.href = u[nx]; a.textContent = (n ? 'Continue: ' : 'Start with: ') + t[nx]; }
      }
      Array.prototype.forEach.call(document.querySelectorAll('.cr-map-st[data-solved]'), function (el) {
        var pre = el.getAttribute('data-solved'), n = Object.keys(d.solved).filter(function (k) { return k.indexOf(pre) === 0; }).length;
        if (n) { el.textContent = n + ' of ' + el.getAttribute('data-total') + ' solved'; el.hidden = false; }
      });
      Array.prototype.forEach.call(document.querySelectorAll('.cr-map-st[data-assess]'), function (el) {
        var r = d.quiz[el.getAttribute('data-assess')];
        if (r) { el.textContent = 'best ' + r.best + ' of ' + r.total; el.hidden = false; }
      });
      // chapter: remember the section being read, and offer to go back to it next time
      if (chapter && window.IntersectionObserver) {
        var secs = document.querySelectorAll('.cr-s[id]'), names = {}, res = document.querySelector('.cr-resume');
        Array.prototype.forEach.call(secs, function (s) { var h = s.querySelector('h2'); names[s.id] = h ? h.textContent : s.id; });
        d.pos = d.pos || {};
        var last = d.pos[chapter];
        if (res && last && names[last] && last !== 'overview' && !location.hash) {
          var ra = res.querySelector('a'); ra.href = chapter + '#' + last; ra.textContent = 'Resume where you left off: ' + names[last]; res.hidden = false;
        }
        var io = new IntersectionObserver(function (es) {
          es.forEach(function (e) {
            if (!e.isIntersecting) return;
            var dd = load(); dd.pos = dd.pos || {}; dd.pos[chapter] = e.target.id; save(dd);
          });
        }, { rootMargin: '-30% 0px -60% 0px' });
        Array.prototype.forEach.call(secs, function (s) { io.observe(s); });
      }
      // practice: pick an option first, then the answer is shown with the solution
      Array.prototype.forEach.call(document.querySelectorAll('.cr-opts[data-answer]'), function (ol) {
        var ans = +ol.getAttribute('data-answer'), items = ol.querySelectorAll('li');
        Array.prototype.forEach.call(items, function (li, i) {
          li.tabIndex = 0; li.setAttribute('role', 'button');
          function pick() {
            Array.prototype.forEach.call(items, function (x, j) { x.classList.toggle('is-right', j === ans); x.classList.toggle('is-wrong', j === i && i !== ans); });
            var sol = ol.parentNode.querySelector('.cr-sol'); if (sol) sol.open = true;
          }
          li.addEventListener('click', pick);
          li.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
        });
      });
      // long code: start folded, with a button to show all of it
      Array.prototype.forEach.call(document.querySelectorAll('.cr-codefig .qa-code'), function (box) {
        var pre = box.querySelector('pre'), lines = pre ? pre.textContent.split('\n').length : 0;
        if (lines <= 28) return;
        box.classList.add('cr-fold');
        var b = document.createElement('button'); b.type = 'button'; b.className = 'cr-b cr-expand';
        b.textContent = 'Show all ' + lines + ' lines'; b.setAttribute('aria-expanded', 'false');
        b.addEventListener('click', function () {
          var shut = box.classList.toggle('cr-fold');
          b.textContent = shut ? 'Show all ' + lines + ' lines' : 'Show less'; b.setAttribute('aria-expanded', String(!shut));
        });
        box.parentNode.insertBefore(b, box.nextSibling);
      });
    })();

    // cards, chapter lists and the practice hub: what this browser has completed
    (function () {
      var d = load(), done = Object.keys(d.done);
      Array.prototype.forEach.call(document.querySelectorAll('.cr-cprog'), function (el) {
        var pre = el.getAttribute('data-prefixes').split(' '), total = +el.getAttribute('data-total');
        var n = done.filter(function (k) { return pre.some(function (p) { return k.indexOf(p) === 0; }); }).length;
        if (n) { el.textContent = el.classList.contains('cr-cprog-line') ? ' You have completed ' + n + ' of the ' + total + ' available.' : ' · ' + n + ' of ' + total + ' completed'; el.hidden = false; }
      });
      Array.prototype.forEach.call(document.querySelectorAll('.cr-ch[data-ch]'), function (li) {
        var mark = li.querySelector('.cr-done-mark');
        if (mark && d.done[li.getAttribute('data-ch')]) { mark.hidden = false; li.classList.add('is-done'); }
      });
      Array.prototype.forEach.call(document.querySelectorAll('.cr-ascore[data-ch]'), function (el) {
        var q = d.quiz[el.getAttribute('data-ch')];
        if (q) { el.textContent = 'Best ' + q.best + ' of ' + q.total; el.hidden = false; }
      });
      var sm = document.getElementById('cr-summary');
      if (sm) {
        var pre = sm.getAttribute('data-prefix');
        var put = function (k, v) { var el = sm.querySelector('[data-k="' + k + '"]'); if (el) el.textContent = v; };
        put('done', done.filter(function (k) { return k.indexOf(pre) === 0; }).length + ' / ' + sm.getAttribute('data-chapters'));
        put('solved', Object.keys(d.solved).filter(function (k) { return k.indexOf(pre) === 0; }).length + ' / ' + sm.getAttribute('data-questions'));
        put('assessed', String(Object.keys(d.quiz).filter(function (k) { return k.indexOf(pre) === 0; }).length));
      }
    })();

    // progress page
    var pg = document.getElementById('cr-progress');
    if (pg) {
      var cat = JSON.parse(pg.getAttribute('data-catalog')), d = load();
      var done = cat.chapters.filter(function (c) { return d.done[c.u]; }).length;
      var qtot = cat.chapters.reduce(function (s, c) { return s + c.q; }, 0), solved = Object.keys(d.solved).length;
      var rows = cat.chapters.map(function (c) {
        var q = d.quiz[c.u];
        return '<tr><td><a href="' + c.u + '">' + esc(c.t) + '</a></td><td>' + (d.done[c.u] ? 'Completed' : 'Not yet') + '</td><td>' +
          Object.keys(d.solved).filter(function (k) { return k.indexOf(c.u + '#') === 0; }).length + ' of ' + c.q + '</td><td>' +
          (q ? q.best + ' of ' + q.total : '-') + '</td></tr>';
      }).join('');
      var bms = Object.keys(d.bm).map(function (k) { return '<li><a href="' + k + '">' + esc(k.split('#')[1] || k) + '</a> in ' +
        esc((cat.chapters.filter(function (c) { return k.indexOf(c.u) === 0; })[0] || { t: '' }).t) + '</li>'; }).join('');
      pg.innerHTML = '<div class="cr-prog-grid"><div><strong>' + done + ' / ' + cat.chapters.length + '</strong>available chapters completed</div>' +
        '<div><strong>' + solved + ' / ' + qtot + '</strong>practice questions solved</div>' +
        '<div><strong>' + cat.total + '</strong>chapters in the full course</div>' +
        '<div><strong>' + (d.path ? esc(cat.paths[d.path]) : 'None yet') + '</strong><a href="courses/data-architecture/learning-paths/">' + (d.path ? 'Your learning path' : 'Take the diagnostic') + '</a></div></div>' +
        '<div class="cr-bar" role="img" aria-label="' + done + ' of ' + cat.chapters.length + ' chapters completed"><i style="width:' + (cat.chapters.length ? Math.round(100 * done / cat.chapters.length) : 0) + '%"></i></div>' +
        '<div class="cr-table"><table><thead><tr><th scope="col">Chapter</th><th scope="col">Status</th><th scope="col">Questions solved</th><th scope="col">Best assessment</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<h2 class="display cr-h2">Bookmarked questions</h2>' + (bms ? '<ul>' + bms + '</ul>' : '<p class="cr-note">No bookmarked questions yet.</p>') +
        '<p><button type="button" class="cr-b" id="cr-reset">Reset my course progress</button></p>';
      document.getElementById('cr-reset').addEventListener('click', function () {
        if (confirm('Remove your course progress from this browser? This cannot be undone.')) { localStorage.removeItem(KEY); location.reload(); }
      });
    }
  })();
'''


def home_card(info, icon):
    return f"""
  <section class="section cr-home" id="courses" aria-label="Featured course">
    <div class="container">
      <a class="cr-home-card" href="{info['url']}">
        <div><span class="kicker">New · Free course</span><h2 class="display">{esc(info['title'])}</h2>
          <em>{esc(info['tagline'])}</em><br><span class="btn btn-rust">View the course {icon("arrow", 18)}</span></div>
        <ul><li><strong>{info['modules']}</strong><span>modules</span></li><li><strong>{info['paths']}</strong><span>learning paths</span></li>
          <li><strong>{info['chapters_available']}</strong><span>chapters available</span></li><li><strong>{info['capstones']}</strong><span>capstone projects</span></li></ul>
      </a>
    </div>
  </section>"""
