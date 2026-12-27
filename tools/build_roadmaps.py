"""Builds the learning roadmaps: roadmaps/ (hub) and roadmaps/<slug>/ (one page per role).

The pages are complete static HTML (crawlable, no login). Progress is added in the browser by ROADMAP_JS
from the learner's saved progress (window.MT_P): topics marked as done, roadmaps started, and pages,
quizzes and exercises already opened (which make a topic "in progress").
"""
import html
import math

HUB = 'roadmaps/'
HOURS_PER_WEEK = 8
RESUME_URL = 'https://www.miresumebuilder.com/'
KINDS = [('learn', 'Learn'), ('ask', 'Interview questions'), ('do', 'Practise'),
         ('prod', 'Production scenarios'), ('check', 'Check yourself')]


# each roadmap and level borrows an existing track colour (see DESIGN in build_site.py): no new colours
COLOR = {'junior-data-engineer': 'de', 'data-engineer': 'de', 'senior-data-engineer': 'de',
         'lead-data-engineer': 'interview', 'data-engineering-manager': 'interview',
         'data-architect': 'adv', 'cloud-architect': 'adv', 'databricks-architect': 'devops',
         'aws-solutions-architect': 'cloud', 'cloud-data-engineer': 'cloud',
         'databricks-data-engineer': 'devops', 'generative-ai-engineer': 'genai'}
LEVEL_COLOR = {'Beginner': 'cloud', 'Intermediate': 'ds', 'Advanced': 'de'}
# hub filters: first category is the card's label
CATS = [('career', 'Data engineering'), ('arch', 'Architecture'), ('cloud', 'Cloud'), ('databricks', 'Databricks'), ('ai', 'Generative AI')]
CAT = {'junior-data-engineer': ['career'], 'data-engineer': ['career'], 'senior-data-engineer': ['career'],
       'lead-data-engineer': ['career'], 'data-engineering-manager': ['career'], 'data-architect': ['arch', 'career'],
       'aws-solutions-architect': ['cloud', 'arch'], 'cloud-architect': ['arch', 'cloud'], 'cloud-data-engineer': ['cloud'],
       'databricks-data-engineer': ['databricks'], 'databricks-architect': ['databricks', 'arch'], 'generative-ai-engineer': ['ai']}
# starting difficulty, from each roadmap's prerequisites
LEVEL = {'junior-data-engineer': 'Entry level', 'data-engineer': 'Intermediate', 'senior-data-engineer': 'Advanced',
         'lead-data-engineer': 'Advanced', 'data-engineering-manager': 'Advanced', 'data-architect': 'Advanced',
         'aws-solutions-architect': 'Intermediate', 'cloud-architect': 'Advanced', 'cloud-data-engineer': 'Intermediate',
         'databricks-data-engineer': 'Intermediate', 'databricks-architect': 'Advanced', 'generative-ai-engineer': 'Intermediate'}
# technologies covered, as chips on the cards (taken from each roadmap's topics)
TECH = {'junior-data-engineer': ['SQL', 'Python', 'Spark', 'Airflow'],
        'data-engineer': ['Spark', 'Delta Lake', 'Airflow', 'dbt', 'Kafka'],
        'senior-data-engineer': ['Spark tuning', 'Kafka', 'Databricks', 'Flink'],
        'lead-data-engineer': ['Architecture', 'Governance', 'CI/CD', 'Databricks'],
        'data-engineering-manager': ['Architecture', 'Delivery', 'Governance'],
        'data-architect': ['Modelling', 'Lakehouse', 'Governance', 'Migration'],
        'aws-solutions-architect': ['S3', 'Glue', 'Redshift', 'EMR', 'Lambda'],
        'cloud-architect': ['AWS', 'Azure', 'Google Cloud', 'IaC'],
        'cloud-data-engineer': ['AWS', 'Azure', 'Terraform', 'Kubernetes'],
        'databricks-data-engineer': ['PySpark', 'Delta Lake', 'Lakeflow', 'Unity Catalog'],
        'databricks-architect': ['Lakehouse', 'Unity Catalog', 'Delta Lake', 'Spark'],
        'generative-ai-engineer': ['LLMs', 'RAG', 'Vector search', 'Evaluation']}


# role icon on the hub cards (icons from ICONS in build_site.py); tones rotate through the shared pastel card colours
ROLE_ICON = {'junior-data-engineer': 'book', 'data-engineer': 'database', 'senior-data-engineer': 'flame',
             'lead-data-engineer': 'layers', 'data-engineering-manager': 'chat', 'data-architect': 'compass',
             'aws-solutions-architect': 'cloud', 'cloud-architect': 'layers', 'cloud-data-engineer': 'flow',
             'databricks-data-engineer': 'flame', 'databricks-architect': 'compass', 'generative-ai-engineer': 'sparkle'}
TONES = ('peach', 'lav', 'rose', 'sand')
STAGE_ICON = {'Beginner': 'book', 'Intermediate': 'layers', 'Advanced': 'flame'}
CARD_CSS = ('sysdesign/sysdesign.css', 'faang/faang.css')   # shared card styles: dsa-card and sd-* tones, fg-foot


def stage_id(lvl):
    return 'stage-' + lvl.lower()


def rm_url(r):
    return f'{HUB}{r["slug"]}/'


def build(ns, roadmaps, topics, sections, titles, quiz_keys, ex_keys):
    """sections: {(guide file, anchor): heading}; titles: {site path: title} for non-guide links;
    quiz_keys / ex_keys: {site path: progress key} so a started quiz or solved exercise marks a topic in progress."""
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    guide_name = {g[0]: html.unescape(g[1]) for g in ns['GUIDES']}
    esc = html.escape
    pages = []

    # ------------------------------------------------------------------ check every link before writing anything
    errors = []
    for tid, t in topics.items():
        for kind, _ in KINDS:
            for link in t[kind]:
                if '.html#' in link:
                    f, a = link.split('#', 1)
                    if (f, a) not in sections:
                        errors.append(f'{tid}: no section {link}')
                elif link not in titles:
                    errors.append(f'{tid}: unknown page {link}')
    for r in roadmaps:
        ids = [x for _, lst in r['levels'] for x in lst]
        errors += [f'{r["slug"]}: unknown topic {x}' for x in ids if x not in topics]
        errors += [f'{r["slug"]}: topic repeated {x}' for x in set(ids) if ids.count(x) > 1]
        errors += [f'{r["slug"]}: unknown related {x}' for x in r['related'] if x not in {z['slug'] for z in roadmaps}]
        for kind, _ in KINDS:
            if not any(topics[x][kind] for x in ids if x in topics):
                errors.append(f'{r["slug"]}: no "{kind}" links in the whole roadmap')
    if errors:
        raise SystemExit('Roadmap errors:\n  ' + '\n  '.join(errors))

    def link_html(link):
        if '.html#' in link:
            f, a = link.split('#', 1)
            return (f'<a href="{url(f)}#{a}">{esc(sections[(f, a)])}</a>'
                    f'<small>{esc(guide_name[f])}</small>')
        return f'<a href="{link}">{esc(titles[link])}</a><small>{esc(kind_of(link))}</small>'

    def kind_of(link):
        if link.startswith('questions/'):
            return 'Interview question'
        if link.startswith('practice/certification/'):
            return 'Certification practice'
        if '/exercises/' in link or link.startswith('practice/sql-exercises/'):
            return 'Exercise you run in the browser'
        if link == 'practice/spark-cluster-sizing/':
            return 'Calculator'
        return 'Quiz'

    def touch_keys(t):
        """Progress keys that show a topic has been started."""
        keys = []
        for kind, _ in KINDS:
            for link in t[kind]:
                if '.html#' in link:
                    keys.append('v:' + link.split('#', 1)[0])
                elif link in quiz_keys:
                    keys.append('q:' + quiz_keys[link])
                elif link in ex_keys:
                    keys.append('x:' + ex_keys[link])
                else:
                    keys.append('v:' + link)
        return sorted(set(keys))

    def hours(ids):
        return sum(topics[x]['hours'] for x in ids)

    def weeks(h):
        return max(1, math.ceil(h / HOURS_PER_WEEK))

    def counts(ids):
        c = {k: 0 for k, _ in KINDS}
        for x in ids:
            for k, _ in KINDS:
                c[k] += len(topics[x][k])
        return c

    resume = (f'<aside class="rm-resume"><p><strong>Preparing for your next career move?</strong> Build your professional '
              f'resume for free with MiResumeBuilder.</p><a class="btn btn-line" href="{RESUME_URL}" target="_blank" '
              f'rel="noopener">Build your resume {icon("arrow", 18)}</a></aside>')

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    by_slug = {r['slug']: r for r in roadmaps}
    card_css = ''.join(f'<link rel="stylesheet" href="assets/{p.split("/")[-1]}?v={ns["asset_version"](p)}">\n' for p in CARD_CSS)
    tone_of = {r['slug']: TONES[i % len(TONES)] for i, r in enumerate(roadmaps)}

    def dcard(r):
        """A roadmap card in the shared card design: role icon, title, summary, facts, saved progress, link.
        Keeps the hooks ROADMAP_JS reads: rm-hubcard, data-cat, data-roadmap, data-topics, .dash-track, [data-hub-status]."""
        ids = [x for _, lst in r['levels'] for x in lst]
        h = hours(ids)
        chips = ''.join(f'<i>{esc(x)}</i>' for x in TECH[r['slug']])
        return (f'<li><a class="dsa-card sd-{tone_of[r["slug"]]} rm-hubcard" data-cat="{" ".join(CAT[r["slug"]])}" href="{rm_url(r)}" '
                f'data-roadmap="{r["slug"]}" data-topics="{" ".join(ids)}">'
                f'<span class="rm-dc-top">{icon(ROLE_ICON[r["slug"]], 24)}<b>{dict(CATS)[CAT[r["slug"]][0]]}</b></span>'
                f'<strong>{esc(r["role"])}</strong>'
                f'<span>{esc(r["intro"].split(". ")[0].rstrip("."))}.</span>'
                f'<span class="rm-dc-facts">{LEVEL[r["slug"]]} · {len(ids)} topics · {h} h · ~{weeks(h)} weeks</span>'
                f'<span class="tr-chips">{chips}</span>'
                f'<span class="rm-cardprog"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em data-hub-status>Not started</em></span>'
                f'<small class="fg-foot">Explore roadmap {icon("arrow", 16)}</small></a></li>')

    def area_cards(r, ids, c):
        """Card navigation for one roadmap: its three stages, then practice, interview preparation and progress.
        Every card links to content already on the page; nothing is repeated."""
        out = []
        for i, (lvl, lst) in enumerate(r['levels']):
            out.append((stage_id(lvl), TONES[i % 4], STAGE_ICON.get(lvl, 'book'), lvl,
                        f'Stage {i + 1} of {len(r["levels"])}: ' + ', '.join(topics[x]['title'] for x in lst[:3]) + (' and more' if len(lst) > 3 else '') + '.',
                        f'<span class="rm-cardprog" data-stage-prog data-topics="{" ".join(lst)}"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                        f'<em data-stage-status>{len(lst)} topics · about {hours(lst)} h</em></span>'))
        first = lambda k: next(x for x in ids if topics[x][k])
        n_with = lambda k: sum(1 for x in ids if topics[x][k])
        out.append((f't-{first("do")}', 'rose', 'code', 'Hands-on practice',
                    f'{c["do"]} exercise{"s" if c["do"] != 1 else ""} and tools in {n_with("do")} topic{"s" if n_with("do") != 1 else ""}. '
                    f'Start with {topics[first("do")]["title"]}.', ''))
        out.append((f't-{first("ask")}', 'sand', 'chat', 'Interview preparation',
                    f'{c["ask"]} interview question set{"s" if c["ask"] != 1 else ""} in {n_with("ask")} topics, plus {c["prod"]} production scenarios. '
                    f'Start with {topics[first("ask")]["title"]}.', ''))
        out.append(('rm-progress', 'lav', 'check', 'My progress',
                    'Completion, stage by stage, and where to continue. Saved in this browser.',
                    f'<span class="rm-cardprog"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                    f'<em data-area-pct>0 of {len(ids)} topics done</em></span>'))
        return ('<nav class="rm-areas" aria-label="Learning areas"><ul class="dsa-cards">' + ''.join(
            f'<li><a class="dsa-card sd-{tone}" href="{page_of(r)}#{href}">{icon(ic, 24)}<strong>{esc(title)}</strong>'
            f'<span>{esc(desc)}</span>{extra}<small class="fg-foot">Open {icon("arrow", 16)}</small></a></li>'
            for href, tone, ic, title, desc, extra in out) + '</ul></nav>')

    def page_of(r):
        return rm_url(r)

    def card(r):
        """A roadmap card built from the homepage guide card: colour strip, label, serif title, chips, progress, action."""
        ids = [x for _, lst in r['levels'] for x in lst]
        h = hours(ids)
        chips = ''.join(f'<span class="chip">{esc(x)}</span>' for x in TECH[r['slug']])
        return (f'<a class="guide-card rm-hubcard" data-track="{COLOR[r["slug"]]}" data-cat="{" ".join(CAT[r["slug"]])}" href="{rm_url(r)}" '
                f'data-roadmap="{r["slug"]}" data-topics="{" ".join(ids)}"><span class="strip"></span><span class="inner">'
                f'<span class="tag">{dict(CATS)[CAT[r["slug"]][0]]}</span>'
                f'<h3 class="display">{esc(r["role"])}</h3>'
                f'<span class="rm-cardfacts">{LEVEL[r["slug"]]} · {len(ids)} topics · {h} h · ~{weeks(h)} weeks</span>'
                f'<p>{esc(r["intro"].split(". ")[0].rstrip("."))}.</p>'
                f'<span class="chips">{chips}</span>'
                f'<span class="rm-cardprog"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em data-hub-status>Not started</em></span></span>'
                f'<span class="foot"><span class="read">Explore roadmap</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>')


    # ------------------------------------------------------------------ one page per roadmap
    for r in roadmaps:
        page = rm_url(r)
        ids = [x for _, lst in r['levels'] for x in lst]
        total_h = hours(ids)
        c = counts(ids)
        n = 0
        stage = 0
        levels_html = ''
        for lvl, lst in r['levels']:
            steps = ''
            for tid in lst:
                n += 1
                t = topics[tid]
                groups = ''.join(
                    f'<div class="rm-group"><h4>{label}</h4><ul>' + ''.join(f'<li>{link_html(l)}</li>' for l in t[k]) + '</ul></div>'
                    for k, label in KINDS if t[k])
                nlinks = sum(len(t[k]) for k, _ in KINDS)
                steps += (
                    f'\n<li class="rm-step" id="t-{tid}" data-topic="{tid}" data-keys="{" ".join(esc(k) for k in touch_keys(t))}">'
                    f'<span class="rm-node" aria-hidden="true">{n}</span>'
                    f'<div class="rm-body"><span class="strip" aria-hidden="true"></span><div class="rm-top">'
                    f'<span class="rm-status" data-status hidden></span><span class="rm-meta">About {t["hours"]} h · {nlinks} resources</span></div>'
                    f'<h3>{esc(t["title"])}</h3>'
                    f'<p>{esc(t["summary"])}</p>'
                    f'<details class="rm-details"><summary>What to study</summary><div class="rm-groups">{groups}</div></details>'
                    f'<button type="button" class="rm-done" data-topic="{tid}" aria-pressed="false" hidden>Mark as done</button>'
                    f'</div></li>')
            stage += 1
            # the stage card: the shared GenAI stage design (site.css .ge-stage); the timeline of topics follows it
            learn = [esc(topics[x]['title']) for x in lst]
            learn = ', '.join(learn[:-1]) + ' and ' + learn[-1] if len(learn) > 1 else learn[0]
            levels_html += (f'\n<section class="rm-level" id="{stage_id(lvl)}" data-track="{LEVEL_COLOR[lvl]}">'
                            f'<div class="ge-stage ge-c{(stage - 1) % 4 + 1} rm-stagecard" data-stage-topics="{" ".join(lst)}">'
                            f'<span class="kicker">Stage {stage} of {len(r["levels"])}</span>'
                            f'<h2 id="{lvl.lower()}" class="display ge-sh"><span class="ge-sn">{stage}</span><span>{lvl}</span><span class="ge-state" aria-live="polite"></span></h2>'
                            f'<p class="ge-meta rm-level-meta">{len(lst)} topics · about {hours(lst)} hours · about {weeks(hours(lst))} weeks at {HOURS_PER_WEEK} hours a week'
                            f' · <span data-stage-done data-topics="{" ".join(lst)}">0 done</span></p>'
                            f'<p class="rm-learn"><strong>You will learn:</strong> {learn}.</p>'
                            f'<div class="ge-acts"><label class="ge-tick" hidden><input type="checkbox" data-stage-tick> Completed</label>'
                            f'<label class="ge-skip" hidden><input type="checkbox" data-known="rm:{r["slug"]}:{stage_id(lvl)[6:]}"> I already know this</label></div></div>'
                            f'<ol class="rm-path">{steps}</ol></section>')

        prereq = ''.join(f'<li>{esc(p)}</li>' for p in r['prereqs'])
        related = ''.join(dcard(by_slug[s]) for s in r['related'])
        body = f"""
<main id="main" class="rm">
  <div class="container">
    {crumbs_html([('Home', ''), ('Roadmaps', HUB)])}
    <span class="kicker">Learning roadmap</span>
    <h1 class="display">{esc(r['title'])}</h1>
    <p class="rm-lede">{esc(r['intro'])}</p>
    <ul class="rm-facts">
      <li><strong>{len(ids)}</strong> topics</li>
      <li><strong>{total_h}</strong> hours</li>
      <li>about <strong>{weeks(total_h)}</strong> weeks at {HOURS_PER_WEEK} hours a week</li>
      <li><strong>Free</strong>, no sign-up</li>
    </ul>
    <h2 class="display rm-areas-h">Learning areas</h2>
    {area_cards(r, ids, c)}
    <div class="rm-progress" id="rm-progress" data-roadmap="{r['slug']}" data-topics="{' '.join(ids)}">
      <div class="rm-progress-top"><strong data-count>0 of {len(ids)} topics done</strong><span data-pct>0%</span></div>
      <span class="dash-track" role="progressbar" aria-label="Roadmap progress" aria-valuemin="0" aria-valuemax="{len(ids)}" aria-valuenow="0"><span style="width: 0%"></span></span>
      <ul class="rm-stagebars">{''.join(f'<li><a href="{page}#{stage_id(lvl)}">{lvl}</a><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span><em data-stage-count data-topics="{" ".join(lst)}">0 of {len(lst)}</em></li>' for lvl, lst in r['levels'])}</ul>
      <div class="rm-actions">
        <button type="button" class="btn btn-rust" data-follow hidden>Start this roadmap</button>
        <a class="btn btn-line" data-continue href="{page}#t-{ids[0]}">Start with: {esc(topics[ids[0]]['title'])}</a>
      </div>
      <p class="rm-saved">Progress is saved in this browser. Nothing is sent anywhere.</p>
    </div>

    <div class="rm-intro-grid">
      <section class="rm-box"><h2>Before you start</h2><ul>{prereq}</ul></section>
      <section class="rm-box"><h2>What this roadmap includes</h2><ul>
        <li>{c['learn']} guide sections to study, in order</li>
        <li>{c['ask']} interview question sets</li>
        <li>{c['do']} hands-on exercises and tools</li>
        <li>{c['prod']} production scenarios and case studies</li>
        <li>{c['check']} knowledge checks</li>
      </ul></section>
    </div>
    {levels_html}
    {resume}
    <section class="rm-related"><div class="section-head"><div><span class="kicker">Keep going</span><h2 class="display">Related roadmaps</h2></div></div>
      <ul class="dsa-cards rm-dcards">{related}</ul></section>
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': r['title'],
                  'description': r['desc'], 'url': BASE_URL + page, 'numberOfItems': len(ids),
                  'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': topics[x]['title'],
                                       'url': f'{BASE_URL}{page}#t-{x}'} for i, x in enumerate(ids)]}
        doc = head(f'{r["title"]}: free study plan · {SITE}', r['desc'], card_css, page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Roadmaps', HUB), (r['title'], page)]))) + \
            f'\n<body data-track="{COLOR[r["slug"]]}">\n{header("roadmaps")}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/roadmaps.py'))

    # ------------------------------------------------------------------ hub
    career = ['junior-data-engineer', 'data-engineer', 'senior-data-engineer', 'lead-data-engineer', 'data-architect',
              'data-engineering-manager']
    special = [r['slug'] for r in roadmaps if r['slug'] not in career]
    filters = ''.join(f'<button type="button" aria-pressed="false" data-filter="{k}">{v}</button>' for k, v in CATS)
    desc = ('Free, interactive learning roadmaps for data engineering roles: junior to senior data engineer, lead, '
            'architect and manager, plus AWS, Databricks, cloud and generative AI paths.')
    body = f"""
<main id="main" class="rm">
  <div class="container">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Learning roadmaps</span>
    <h1 class="display">Pick a role. Follow the path.</h1>
    <p class="rm-lede">Each roadmap puts the guides, interview questions, exercises and quizzes already on MiTechShots in a sensible order,
      from beginner to advanced, with study-time estimates. Mark topics as done and your progress is saved in this browser. Everything is free.</p>
    <section class="rm-hubsec" aria-labelledby="rm-all-h">
      <div class="section-head"><div><span class="kicker">{len(roadmaps)} roadmaps</span><h2 class="display" id="rm-all-h">Choose your path</h2></div>
        <div class="rm-filter" role="group" aria-label="Filter roadmaps"><button type="button" aria-pressed="true" data-filter="">All</button>{filters}</div></div>
      <ul class="dsa-cards rm-dcards">{''.join(dcard(by_slug[s]) for s in career + special)}</ul>
      <p class="rm-empty" hidden>No roadmaps in this category.</p>
    </section>
    <section class="rm-box rm-how"><h2>How the roadmaps work</h2><ul>
      <li><strong>Levels.</strong> Each roadmap runs from beginner to advanced. Skip topics you already know and mark them as done.</li>
      <li><strong>Time estimates.</strong> Hours are for reading and practice at a steady pace. Weeks assume {HOURS_PER_WEEK} hours a week.</li>
      <li><strong>Progress.</strong> Opening a guide, quiz or exercise from a topic marks it in progress. Mark it as done when you are confident.</li>
      <li><strong>Private.</strong> Progress stays in this browser. No account is needed.</li>
    </ul></section>
    {resume}
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MiTechShots learning roadmaps',
              'url': BASE_URL + HUB, 'numberOfItems': len(roadmaps),
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': r['title'], 'url': BASE_URL + rm_url(r)}
                                  for i, r in enumerate(roadmaps)]}
    doc = head(f'Data engineering learning roadmaps, free · {SITE}', desc, card_css, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Roadmaps', HUB)]))) + \
        f'\n<body data-track="de">\n{header("roadmaps")}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/roadmaps.py'))

    home = '<div class="guides rm-hubgrid">' + ''.join(card(r) for r in roadmaps) + '</div>'
    catalog = [{'slug': r['slug'], 'title': r['title'], 'url': rm_url(r),
                'topics': [x for _, lst in r['levels'] for x in lst]} for r in roadmaps]
    topic_cat = {tid: {'title': t['title'], 'hours': t['hours']} for tid, t in topics.items()}
    return pages, catalog, topic_cat, home


ROADMAP_JS = r'''
/* learning roadmaps: progress on roadmap pages and the roadmap hub */
(function () {
  var P = window.MT_P;
  if (!P) return;
  function started(keys, d) {
    return keys.some(function (k) {
      var v = k.slice(2);
      return k[0] === 'v' ? !!d.seen[v] : k[0] === 'q' ? !!d.quiz[v] : k[0] === 'x' ? !!d.ex[v] : false;
    });
  }
  // --- roadmap page
  var box = document.querySelector('.rm-progress[data-roadmap]');
  if (box) {
    var slug = box.getAttribute('data-roadmap'), ids = box.getAttribute('data-topics').split(' ');
    var steps = Array.prototype.slice.call(document.querySelectorAll('.rm-step'));
    var follow = box.querySelector('[data-follow]'), cont = box.querySelector('[data-continue]');
    function paint() {
      var d = P.data(), done = 0, next = null;
      steps.forEach(function (li) {
        var id = li.getAttribute('data-topic'), isDone = !!d.topics[id];
        var keys = (li.getAttribute('data-keys') || '').split(' ').filter(Boolean);
        var st = isDone ? 'done' : started(keys, d) ? 'progress' : 'upcoming';
        var lv = li.closest('.rm-level'), kb = lv && lv.querySelector('[data-known]');
        var skip = kb && d.known && d.known[kb.getAttribute('data-known')];
        if (isDone) done++; else if (!next && !skip) next = li;
        li.setAttribute('data-state', st);
        var s = li.querySelector('[data-status]');
        s.textContent = st === 'done' ? 'Done' : st === 'progress' ? 'In progress' : 'Upcoming';
        s.hidden = false;
        var b = li.querySelector('.rm-done');
        b.hidden = false;
        b.setAttribute('aria-pressed', String(isDone));
        b.textContent = isDone ? '✓ Done (undo)' : 'Mark as done';
      });
      steps.forEach(function (li) { li.classList.toggle('is-next', li === next); });
      var pct = Math.round(100 * done / ids.length);
      box.querySelector('[data-count]').textContent = done + ' of ' + ids.length + ' topics done';
      box.querySelector('[data-pct]').textContent = pct + '%';
      var tr = box.querySelector('.dash-track');
      tr.setAttribute('aria-valuenow', String(done));
      tr.firstChild.style.width = pct + '%';
      var on = !!d.rm[slug];
      follow.hidden = on;
      if (next) {
        cont.hidden = false;
        cont.href = location.pathname + '#' + next.id;
        cont.textContent = (done || on ? 'Continue: ' : 'Start with: ') + next.querySelector('h3').textContent;
      } else {
        cont.hidden = true;
      }
      box.classList.toggle('is-complete', !next);
      // stage-wise progress: bars in the progress box, stage cards, and the count beside each stage heading
      Array.prototype.forEach.call(document.querySelectorAll('[data-stage-count], [data-stage-prog], [data-stage-done]'), function (el) {
        var t = el.getAttribute('data-topics').split(' '), k = t.filter(function (x) { return d.topics[x]; }).length;
        var bar = el.hasAttribute('data-stage-prog') ? el.querySelector('.dash-track span') : el.previousElementSibling && el.previousElementSibling.querySelector && el.previousElementSibling.querySelector('span');
        if (bar) bar.style.width = Math.round(100 * k / t.length) + '%';
        if (el.hasAttribute('data-stage-count')) el.textContent = k + ' of ' + t.length;
        else if (el.hasAttribute('data-stage-done')) el.textContent = k === t.length ? 'complete' : k + ' done';
        else el.querySelector('[data-stage-status]').textContent = k === t.length ? 'Stage complete' : k + ' of ' + t.length + ' topics done';
      });
      Array.prototype.forEach.call(document.querySelectorAll('.rm-stagecard'), function (c) {
        var t = c.getAttribute('data-stage-topics').split(' '), all = t.every(function (x) { return d.topics[x]; });
        var kb = c.querySelector('[data-known]'), known = !all && !!(d.known && d.known[kb.getAttribute('data-known')]);
        c.querySelector('[data-stage-tick]').checked = all;
        kb.checked = !!(d.known && d.known[kb.getAttribute('data-known')]);
        c.classList.toggle('is-done', all);
        c.classList.toggle('is-known', known);
        c.querySelector('.ge-state').textContent = all ? 'Completed' : known ? 'Already known' : '';
        Array.prototype.forEach.call(c.querySelectorAll('.ge-tick, .ge-skip'), function (l) { l.hidden = !P.setKnown; });
      });
      var ap = document.querySelector('[data-area-pct]');
      if (ap) { ap.textContent = done + ' of ' + ids.length + ' topics done · ' + pct + '%'; ap.previousElementSibling.firstChild.style.width = pct + '%'; }
      if (!next && !box.querySelector('.rm-complete')) {
        var p = document.createElement('p'); p.className = 'rm-complete';
        p.textContent = 'Roadmap complete. Well done!';
        box.insertBefore(p, box.querySelector('.rm-actions'));
      } else if (next) {
        var old = box.querySelector('.rm-complete'); if (old) old.remove();
      }
    }
    follow.addEventListener('click', function () { P.follow(slug, true); paint(); if (cont && !cont.hidden) cont.focus(); });
    document.addEventListener('click', function (e) {
      var b = e.target.closest('.rm-done');
      if (!b) return;
      var id = b.getAttribute('data-topic'), on = !P.data().topics[id];
      P.setTopic(id, on, { t: b.closest('.rm-step').querySelector('h3').textContent, u: location.pathname.replace(/^\//, '') + '#t-' + id });
      if (on && !P.data().rm[slug]) P.follow(slug, true);
      var all = ids.every(function (x) { return P.data().topics[x]; });
      if (on && all) P.event('roadmap-complete');
      paint();
    });
    // a stage's Completed box ticks or clears every topic in it; "I already know this" only moves the next step on
    Array.prototype.forEach.call(document.querySelectorAll('.rm-stagecard'), function (c) {
      var t = c.getAttribute('data-stage-topics').split(' '), tick = c.querySelector('[data-stage-tick]'), kb = c.querySelector('[data-known]');
      tick.addEventListener('change', function () {
        var d = P.data(), on = tick.checked;
        if (!on && !window.confirm('Clear the ticks on all ' + t.length + ' topics in this stage?')) { tick.checked = true; return; }
        t.forEach(function (x) {
          if (!!d.topics[x] === on) return;
          var li = document.getElementById('t-' + x);
          P.setTopic(x, on, { t: li ? li.querySelector('h3').textContent : x, u: location.pathname.replace(/^\//, '') + '#t-' + x });
        });
        if (on && !P.data().rm[slug]) P.follow(slug, true);
        if (on && ids.every(function (x) { return P.data().topics[x]; })) P.event('roadmap-complete');
        paint();
      });
      kb.addEventListener('change', function () { if (P.setKnown) P.setKnown(kb.getAttribute('data-known'), kb.checked); paint(); });
    });
    // open the topic being linked to, or the next one to study
    function openTarget() {
      var t = location.hash && document.getElementById(location.hash.slice(1));
      if (t && t.classList.contains('rm-step')) { var dt = t.querySelector('details'); if (dt) dt.open = true; }
    }
    window.addEventListener('hashchange', openTarget);
    paint();
    openTarget();
    var nx = document.querySelector('.rm-step.is-next details');
    if (nx && !location.hash) nx.open = true;
  }
  // --- sliding rows (popular guides on the home page): arrows scroll by one card and switch off at the ends
  Array.prototype.forEach.call(document.querySelectorAll('.slider'), function (sec) {
    var row = sec.querySelector('.slide-row'), prev = sec.querySelector('.rm-prev'), next = sec.querySelector('.rm-next');
    if (!row || !prev) return;
    function step() { var c = row.firstElementChild; return c ? c.getBoundingClientRect().width + 18 : 300; }
    function ends() {
      prev.disabled = row.scrollLeft < 4;
      next.disabled = row.scrollLeft + row.clientWidth >= row.scrollWidth - 4;
      sec.classList.toggle('no-scroll', prev.disabled && next.disabled);
    }
    prev.addEventListener('click', function () { row.scrollBy({ left: -step(), behavior: 'smooth' }); });
    next.addEventListener('click', function () { row.scrollBy({ left: step(), behavior: 'smooth' }); });
    row.addEventListener('scroll', function () { window.requestAnimationFrame(ends); }, { passive: true });
    window.addEventListener('resize', ends);
    ends();
  });
  // --- hub: category filter (all cards show without JavaScript)
  var fl = document.querySelector('.rm-filter');
  if (fl) fl.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var f = b.getAttribute('data-filter'), shown = 0;
    Array.prototype.forEach.call(fl.querySelectorAll('button'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    Array.prototype.forEach.call(document.querySelectorAll('.rm-hubsec .rm-hubcard'), function (a) {
      var on = !f || a.getAttribute('data-cat').split(' ').indexOf(f) > -1;
      (a.closest('li') || a).hidden = !on; if (on) shown++;
    });
    document.querySelector('.rm-empty').hidden = shown > 0;
  });
  // --- hub: progress on each card
  Array.prototype.forEach.call(document.querySelectorAll('.rm-hubcard'), function (a) {
    var d = P.data(), ids = a.getAttribute('data-topics').split(' ');
    var n = ids.filter(function (x) { return d.topics[x]; }).length, on = !!d.rm[a.getAttribute('data-roadmap')];
    a.querySelector('.dash-track span').style.width = Math.round(100 * n / ids.length) + '%';
    a.querySelector('[data-hub-status]').textContent = n === ids.length ? 'Complete' : (n || on) ? n + ' of ' + ids.length + ' topics done' : 'Not started';
    if (n || on) a.classList.add('is-started');
  });
})();
'''

ROADMAP_CSS = r'''
/* learning roadmaps: built only from the site's shared tokens and components (guide-card, section-head, kicker, btn, chip, dash-track) */
.rm { padding-top: 22px; padding-bottom: 64px; }
.rm h1 { font-size: clamp(34px, 4vw, 56px); margin: 8px 0 14px; line-height: 1.05; }
.rm-lede { font-size: 19px; max-width: 760px; color: var(--muted); }
.rm-facts { list-style: none; padding: 0; margin: 18px 0 22px; display: flex; flex-wrap: wrap; gap: 8px; }
.rm-facts li { font-size: 13.5px; font-weight: 700; color: var(--accent); background: var(--tint); border-radius: 999px; padding: 6px 13px; }
.rm-facts strong { font-weight: 800; }
.rm-progress, .rm-box { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); padding: 20px 24px; }
.rm-progress { max-width: 760px; }
.rm-progress-top { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.rm-progress .dash-track span { transition: width .3s; }
.rm-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
.rm-actions [hidden] { display: none !important; }
.rm-saved { margin: 12px 0 0; font-size: 14px; color: var(--muted); }
.rm-complete { margin: 14px 0 0; font-weight: 700; color: var(--olive); }
.rm-intro-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 28px; }
.rm-box h2 { font-size: 18px; margin: 0 0 8px; }
.rm-box ul { margin: 0; padding-left: 20px; }
.rm-box li { margin: 4px 0; }
/* stages: same heading pattern as homepage sections */
.rm-level { margin-top: 52px; }
/* the stage card (shared .ge-stage design in site.css) above each stage's timeline */
.rm-stagecard { padding: 20px 24px; margin: 0 0 22px; }
.rm-stagecard .kicker { color: var(--ge-ink); opacity: .75; }
.rm-stagecard h2.ge-sh { margin: 4px 0 6px; font-size: clamp(26px, 3.2vw, 34px); color: var(--ge-ink); }
.rm-stagecard .ge-sn { width: 34px; height: 34px; font-size: 16px; }
.rm-stagecard .ge-state { font-family: var(--sans); }
.rm-level-meta { margin: 0 0 8px; }
.rm-learn { margin: 0; font-size: 15px; line-height: 1.55; }
@media (max-width: 560px) { .rm-stagecard { padding: 16px; } }
/* vertical learning path */
.rm-path { list-style: none; margin: 0; padding: 0; position: relative; }
.rm-path::before { content: ""; position: absolute; left: 19px; top: 20px; bottom: 20px; width: 3px; border-radius: 3px; background: var(--tile); opacity: .45; }
.rm-step { position: relative; display: flex; gap: 18px; padding: 0 0 18px; scroll-margin-top: 96px; }
.rm-node { position: relative; z-index: 1; flex-shrink: 0; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center;
  font: 700 15px var(--sans); background: var(--paper); border: 3px solid var(--tile); color: var(--accent); }
.rm-step[data-state="done"] .rm-node { background: var(--olive); border-color: var(--olive); color: var(--paper); font-size: 0; }
.rm-step[data-state="done"] .rm-node::after { content: "✓"; font-size: 18px; }
.rm-step.is-next .rm-node { background: var(--tile); color: var(--paper); box-shadow: 0 0 0 5px var(--tint); }
.rm-body { position: relative; flex: 1; min-width: 0; background: var(--paper); border-radius: var(--radius); padding: 0 22px 20px; box-shadow: var(--shadow); overflow: hidden; }
.rm-body > .strip { display: block; height: 10px; margin: 0 -22px 16px; background: var(--tile); }
.rm-step.is-next .rm-body { box-shadow: 0 0 0 2px var(--tile), var(--shadow); }
.rm-top { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; justify-content: space-between; }
.rm-body h3 { margin: 10px 0 6px; font-size: 21px; line-height: 1.2; }
.rm-status { font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; padding: 4px 11px; border-radius: 999px;
  background: var(--sand); color: var(--muted); }
.rm-step[data-state="progress"] .rm-status { background: var(--tint); color: var(--accent); }
.rm-step[data-state="done"] .rm-status { background: var(--olive); color: var(--paper); }
.rm-meta { font-size: 13.5px; color: var(--muted); }
.rm-body > p { margin: 6px 0; font-size: 15.5px; color: var(--muted); }
.rm-details { margin: 12px 0 4px; }
.rm-details summary { cursor: pointer; font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--rust); }
.rm-groups { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 22px; margin-top: 6px; }
.rm-group h4 { margin: 12px 0 4px; font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.rm-group ul { list-style: none; margin: 0; padding: 0; }
.rm-group li { margin: 6px 0; line-height: 1.35; font-size: 15px; }
.rm-group li small { display: block; color: var(--muted); font-size: 12.5px; }
.rm-done { margin-top: 12px; display: inline-flex; align-items: center; padding: 11px 20px; border-radius: 999px; font: 700 12.5px var(--sans);
  letter-spacing: .12em; text-transform: uppercase; border: 2px solid currentColor; background: transparent; color: var(--ink); cursor: pointer;
  transition: transform .15s ease, background .15s ease; }
.rm-done:hover { transform: translateY(-1px); }
.rm-done:focus-visible { outline: 2px solid var(--rust); outline-offset: 3px; }
.rm-done[aria-pressed="true"] { background: var(--olive); border-color: var(--olive); color: var(--paper); }
.rm-resume { margin: 44px 0 0; display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: center; justify-content: space-between;
  background: var(--sand); border-radius: var(--radius); padding: 20px 26px; }
.rm-resume p { margin: 0; max-width: 620px; }
.rm-related { margin-top: 52px; }
/* roadmap cards = homepage guide cards plus facts and progress */
.rm-hubgrid { grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); }
.rm-hubcard[hidden] { display: none; }
.rm-cardfacts { font-size: 13.5px; font-weight: 600; color: var(--ink); }
.rm-hubcard .chips { margin-top: 0; padding-top: 2px; }
.rm-cardprog { display: grid; gap: 6px; margin-top: auto; padding-top: 6px; }
.rm-hubcard .dash-track { height: 8px; }
.rm-hubcard em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); }
.rm-hubcard.is-started em { color: var(--rust); }
.rm-hubsec { margin-top: 44px; }
.rm-filter { display: flex; flex-wrap: wrap; gap: 8px; }
.rm-filter button { font: 600 15px var(--sans); padding: 9px 16px; border-radius: 999px; background: var(--paper); border: 1px solid var(--line);
  color: var(--ink); cursor: pointer; }
.rm-filter button:hover { border-color: var(--rust); }
.rm-filter button:focus-visible { outline: 2px solid var(--rust); outline-offset: 2px; }
.rm-filter button[aria-pressed="true"] { background: var(--rust); border-color: var(--rust); color: #fff; }
.rm-empty { color: var(--muted); }
.rm-how { margin-top: 44px; }
/* homepage: role chips and the popular-guides slider */
.slider-head { display: flex; justify-content: flex-end; margin: -6px 0 10px; }
.rm-arrows { display: flex; gap: 8px; }
.rm-arrows button { width: 42px; height: 42px; border-radius: 50%; border: 1.5px solid var(--line); background: var(--paper); color: var(--ink);
  font-size: 18px; cursor: pointer; }
.rm-arrows button:hover:not(:disabled) { border-color: var(--rust); color: var(--rust); }
.rm-arrows button:disabled { opacity: .35; cursor: default; }
.no-scroll .rm-arrows { visibility: hidden; }
.slide-row { display: flex !important; gap: 18px; overflow-x: auto; scroll-snap-type: x mandatory; padding: 6px 4px 22px; scrollbar-width: none; }
.slide-row::-webkit-scrollbar { display: none; }
.slide-row > * { flex: 0 0 290px; scroll-snap-align: start; }
.slide-row:focus-visible { outline: 2px solid var(--rust); outline-offset: 4px; border-radius: 12px; }
.rm-chips { display: flex; flex-wrap: wrap; gap: 10px; }
.rm-chips a { display: inline-flex; align-items: center; gap: 6px; padding: 11px 18px; border-radius: 999px; background: var(--paper); border: 1px solid var(--line);
  color: var(--ink); text-decoration: none; font-weight: 600; }
.rm-chips a:hover { border-color: var(--rust); }
.rm-chips .rm-chip-all { background: var(--rust); border-color: var(--rust); color: #fff; }
/* colour strip still used by the challenge cards */
.rm-strip { display: block; height: 10px; margin: 0 -20px 14px; background: var(--tile);
  background-image: radial-gradient(circle at 6px 5px, rgba(255,255,255,.35) 2px, transparent 2.5px); background-size: 14px 10px; }
@media (max-width: 900px) { .rm-intro-grid, .rm-groups { grid-template-columns: 1fr; } }
@media (max-width: 600px) { .slide-row > * { flex-basis: 82vw; } .rm-lede { font-size: 17px; }
  .rm-step { gap: 10px; } .rm-node { width: 34px; height: 34px; font-size: 13px; } .rm-path::before { left: 15px; }
  .rm-body { padding: 0 16px 16px; } .rm-body > .strip { margin: 0 -16px 12px; } .rm-progress, .rm-box { padding: 18px; }
  .rm-filter { overflow-x: auto; flex-wrap: nowrap; padding-bottom: 4px; } .rm-filter button { flex-shrink: 0; } }

/* shared card design (dsa-card, sysdesign.css) on the hub, related roadmaps and learning areas */
.rm-dcards li[hidden] { display: none; }
.rm .dsa-card .rm-dc-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.rm .dsa-card .rm-dc-top b { font-size: 12.5px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.rm .dsa-card .rm-dc-facts { font-size: 14px; font-weight: 600; color: var(--ink); }
.rm .dsa-card .tr-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.rm .dsa-card .tr-chips i { font-style: normal; font-size: 12.5px; font-weight: 700; padding: 2px 10px; border-radius: 999px; background: var(--paper); color: var(--ink); opacity: .85; }
.rm .dsa-card .rm-cardprog { display: flex; align-items: center; gap: 10px; }
.rm .dsa-card .dash-track { flex: 1; height: 8px; background: var(--paper); }
.rm .dsa-card em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); white-space: nowrap; }
.rm .dsa-card.is-started em { color: var(--rust); }
.rm .dsa-card small svg { width: 16px; height: 16px; margin: 0 0 0 4px; vertical-align: -3px; color: currentColor; }
.rm-areas-h { font-size: clamp(24px, 2.6vw, 30px); margin: 34px 0 0; }
.rm-areas .dsa-cards { margin-top: 16px; }
.rm-stagebars { list-style: none; margin: 14px 0 4px; padding: 0; display: grid; gap: 8px; }
.rm-stagebars li { display: grid; grid-template-columns: 110px 1fr 64px; align-items: center; gap: 12px; margin: 0; font-size: 14.5px; }
.rm-stagebars a { font-weight: 700; color: var(--ink); }
.rm-stagebars em { font-style: normal; font-weight: 600; color: var(--muted); text-align: right; }
.rm-stagebars .dash-track { height: 8px; }
.rm-stagebars .dash-track span { transition: width .3s; }
[id^="stage-"] { scroll-margin-top: 120px; }
'''
