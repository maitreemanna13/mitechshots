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

    # ------------------------------------------------------------------ one page per roadmap
    for r in roadmaps:
        page = rm_url(r)
        ids = [x for _, lst in r['levels'] for x in lst]
        total_h = hours(ids)
        c = counts(ids)
        n = 0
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
                    f'<div class="rm-body"><div class="rm-top"><h3>{esc(t["title"])}</h3>'
                    f'<span class="rm-status" data-status hidden></span></div>'
                    f'<p class="rm-meta">About {t["hours"]} hours · {nlinks} resources</p>'
                    f'<p>{esc(t["summary"])}</p>'
                    f'<details class="rm-details"><summary>What to study</summary><div class="rm-groups">{groups}</div></details>'
                    f'<button type="button" class="rm-done" data-topic="{tid}" aria-pressed="false" hidden>Mark as done</button>'
                    f'</div></li>')
            levels_html += (f'\n<section class="rm-level"><h2 class="display">{lvl}</h2>'
                            f'<p class="rm-level-meta">{len(lst)} topics · about {hours(lst)} hours</p>'
                            f'<ol class="rm-path">{steps}</ol></section>')

        prereq = ''.join(f'<li>{esc(p)}</li>' for p in r['prereqs'])
        related = ''.join(
            f'<a class="rm-card" href="{rm_url(by_slug[s])}"><strong>{esc(by_slug[s]["title"])}</strong>'
            f'<span>{len([x for _, l in by_slug[s]["levels"] for x in l])} topics · about '
            f'{hours([x for _, l in by_slug[s]["levels"] for x in l])} hours</span></a>' for s in r['related'])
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
    <div class="rm-progress" data-roadmap="{r['slug']}" data-topics="{' '.join(ids)}">
      <div class="rm-progress-top"><strong data-count>0 of {len(ids)} topics done</strong><span data-pct>0%</span></div>
      <span class="dash-track" role="progressbar" aria-label="Roadmap progress" aria-valuemin="0" aria-valuemax="{len(ids)}" aria-valuenow="0"><span style="width: 0%"></span></span>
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
    <section class="rm-related"><h2 class="display">Related roadmaps</h2><div class="rm-cards">{related}</div></section>
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': r['title'],
                  'description': r['desc'], 'url': BASE_URL + page, 'numberOfItems': len(ids),
                  'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': topics[x]['title'],
                                       'url': f'{BASE_URL}{page}#t-{x}'} for i, x in enumerate(ids)]}
        doc = head(f'{r["title"]}: free study plan · {SITE}', r['desc'], page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Roadmaps', HUB), (r['title'], page)]))) + \
            f'\n<body data-track="de">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/roadmaps.py'))

    # ------------------------------------------------------------------ hub
    def card(r):
        ids = [x for _, lst in r['levels'] for x in lst]
        h = hours(ids)
        return (f'<a class="rm-hubcard" href="{rm_url(r)}" data-roadmap="{r["slug"]}" data-topics="{" ".join(ids)}">'
                f'<small>{len(ids)} topics · about {h} hours · ~{weeks(h)} weeks</small>'
                f'<strong>{esc(r["role"])}</strong><span>{esc(r["intro"].split(". ")[0].rstrip("."))}.</span>'
                f'<span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em data-hub-status>Not started</em></a>')

    career = ['junior-data-engineer', 'data-engineer', 'senior-data-engineer', 'lead-data-engineer', 'data-architect',
              'data-engineering-manager']
    special = [r['slug'] for r in roadmaps if r['slug'] not in career]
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
    <section><h2 class="display rm-hub-h">Data engineering career path</h2><div class="rm-hubgrid">{''.join(card(by_slug[s]) for s in career)}</div></section>
    <section><h2 class="display rm-hub-h">Platform and specialist roadmaps</h2><div class="rm-hubgrid">{''.join(card(by_slug[s]) for s in special)}</div></section>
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
    doc = head(f'Data engineering learning roadmaps, free · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Roadmaps', HUB)]))) + \
        f'\n<body data-track="de">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/roadmaps.py'))

    catalog = [{'slug': r['slug'], 'title': r['title'], 'url': rm_url(r),
                'topics': [x for _, lst in r['levels'] for x in lst]} for r in roadmaps]
    topic_cat = {tid: {'title': t['title'], 'hours': t['hours']} for tid, t in topics.items()}
    return pages, catalog, topic_cat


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
  var box = document.querySelector('.rm-progress');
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
        if (isDone) done++; else if (!next) next = li;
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
      P.setTopic(id, on);
      if (on && !P.data().rm[slug]) P.follow(slug, true);
      var all = ids.every(function (x) { return P.data().topics[x]; });
      if (on && all) P.event('roadmap-complete');
      paint();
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
/* learning roadmaps */
.rm { padding-top: 22px; padding-bottom: 64px; }
.rm h1 { font-size: clamp(34px, 4vw, 56px); margin: 8px 0 14px; line-height: 1.05; }
.rm-lede { font-size: 19px; max-width: 760px; color: var(--ink); }
.rm-facts { list-style: none; padding: 0; margin: 18px 0 22px; display: flex; flex-wrap: wrap; gap: 10px; }
.rm-facts li { background: var(--paper); border: 1px solid var(--line); border-radius: 999px; padding: 7px 14px; font-size: 15px; }
.rm-progress { background: var(--paper); border: 1px solid var(--line); border-radius: 20px; padding: 18px 22px; max-width: 760px; }
.rm-progress-top { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.rm-progress .dash-track span { transition: width .3s; }
.rm-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
.rm-actions [hidden] { display: none !important; }
.rm-saved { margin: 12px 0 0; font-size: 14px; color: var(--muted); }
.rm-complete { margin: 14px 0 0; font-weight: 700; color: var(--olive); }
.rm-intro-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 28px; }
.rm-box { background: var(--paper); border: 1px solid var(--line); border-radius: 20px; padding: 18px 24px; }
.rm-box h2 { font-size: 18px; margin: 0 0 8px; }
.rm-box ul { margin: 0; padding-left: 20px; }
.rm-box li { margin: 4px 0; }
.rm-level h2 { font-size: 32px; margin: 44px 0 2px; }
.rm-level-meta { color: var(--muted); margin: 0 0 16px; }
.rm-path { list-style: none; margin: 0; padding: 0; position: relative; }
.rm-path::before { content: ""; position: absolute; left: 19px; top: 20px; bottom: 20px; width: 3px; background: var(--line); border-radius: 3px; }
.rm-step { position: relative; display: flex; gap: 18px; padding: 0 0 18px; scroll-margin-top: 96px; }
.rm-node { position: relative; z-index: 1; flex-shrink: 0; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
  font: 700 15px var(--sans); background: var(--cream); border: 3px solid var(--line); color: var(--muted); }
.rm-step[data-state="progress"] .rm-node, .rm-step.is-next .rm-node { border-color: var(--rust); color: var(--rust); }
.rm-step[data-state="done"] .rm-node { background: var(--olive); border-color: var(--olive); color: #fff; }
.rm-step[data-state="done"] .rm-node { font-size: 0; }
.rm-step[data-state="done"] .rm-node::after { content: "✓"; font-size: 18px; }
.rm-body { flex: 1; min-width: 0; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 16px 20px; }
.rm-step.is-next .rm-body { border-color: var(--rust); box-shadow: 0 0 0 1px var(--rust); }
.rm-top { display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: baseline; justify-content: space-between; }
.rm-top h3 { margin: 0; font-size: 20px; line-height: 1.3; }
.rm-status { font-size: 11.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 4px 10px; border-radius: 999px;
  background: var(--sand); color: var(--muted); }
.rm-step[data-state="progress"] .rm-status { background: var(--tint); color: var(--accent); }
.rm-step[data-state="done"] .rm-status { background: var(--olive); color: #fff; }
.rm-meta { margin: 4px 0 6px; font-size: 14px; color: var(--muted); }
.rm-body > p { margin: 6px 0; }
.rm-details { margin: 10px 0 4px; }
.rm-details summary { cursor: pointer; font-weight: 700; color: var(--rust); }
.rm-groups { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 22px; margin-top: 10px; }
.rm-group h4 { margin: 10px 0 4px; font-size: 12px; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.rm-group ul { list-style: none; margin: 0; padding: 0; }
.rm-group li { margin: 6px 0; line-height: 1.35; }
.rm-group li small { display: block; color: var(--muted); font-size: 13px; }
.rm-done { margin-top: 10px; font: 700 12px var(--sans); letter-spacing: .08em; text-transform: uppercase; padding: 9px 16px; border-radius: 999px;
  border: 1.5px solid var(--line); background: var(--cream); color: var(--ink); cursor: pointer; }
.rm-done:hover, .rm-done:focus-visible { border-color: var(--rust); }
.rm-done[aria-pressed="true"] { background: var(--olive); border-color: var(--olive); color: #fff; }
.rm-resume { margin: 40px 0 0; display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: center; justify-content: space-between;
  background: var(--sand); border-radius: 20px; padding: 18px 24px; }
.rm-resume p { margin: 0; max-width: 620px; }
.rm-related h2 { font-size: 28px; margin: 40px 0 14px; }
.rm-cards, .rm-hubgrid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.rm-card, .rm-hubcard { display: flex; flex-direction: column; gap: 6px; padding: 18px 20px; background: var(--paper); border: 1px solid var(--line);
  border-radius: 18px; text-decoration: none; color: var(--ink); }
.rm-card:hover, .rm-hubcard:hover { border-color: var(--rust); }
.rm-card span, .rm-hubcard span { color: var(--muted); font-size: 15px; }
.rm-hubcard strong, .rm-card strong { font-size: 19px; line-height: 1.25; }
.rm-hubcard small { font-size: 11.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.rm-hubcard .dash-track { margin-top: auto; }
.rm-hubcard em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); }
.rm-hubcard.is-started em { color: var(--rust); }
.rm-hub-h { font-size: 28px; margin: 36px 0 14px; }
.rm-how { margin-top: 36px; }
.rm-chips { display: flex; flex-wrap: wrap; gap: 10px; }
.rm-chips a { display: inline-flex; align-items: center; gap: 6px; padding: 11px 18px; border-radius: 999px; background: var(--paper); border: 1px solid var(--line);
  color: var(--ink); text-decoration: none; font-weight: 600; }
.rm-chips a:hover { border-color: var(--rust); }
.rm-chips .rm-chip-all { background: var(--rust); border-color: var(--rust); color: #fff; }
@media (max-width: 900px) { .rm-cards, .rm-hubgrid { grid-template-columns: 1fr 1fr; } .rm-intro-grid, .rm-groups { grid-template-columns: 1fr; } }
@media (max-width: 600px) { .rm-cards, .rm-hubgrid { grid-template-columns: 1fr; } .rm-step { gap: 10px; } .rm-node { width: 32px; height: 32px; font-size: 13px; }
  .rm-path::before { left: 15px; } .rm-body { padding: 14px 16px; } .rm-lede { font-size: 17px; } }
'''
