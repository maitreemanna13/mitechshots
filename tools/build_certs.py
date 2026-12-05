"""Certification preparation pages: certifications/ (hub) and certifications/<exam>/ (study plan, checklist, readiness).

Built from tools/certs.py. Uses only the site's shared components (section-head, kicker, guide-card, btn, chip,
dash-track) and the roadmap boxes. Progress (checklist, plan days, start date) lives in the browser through MT_P.
"""
import html
import json

HUB = 'certifications/'
LABELS = [(80, 'Looking ready'), (65, 'Nearly ready'), (40, 'Building up'), (0, 'Early days')]


def cert_url(e):
    return f'{HUB}{e["slug"]}/'


def plan(e):
    """Day-by-day plan. Weeks 1..W-1: six study days (topics shared out by domain weight) and a weekly review.
    Final week: two timed mocks, revision of the weakest domains, the official guide and rest."""
    W = e['weeks']
    slots = (W - 1) * 6
    items = [(d, it) for d in e['domains'] for it in d['items']]
    share = [slots * d['weight'] / 100 / len(d['items']) for d, _ in items]
    alloc = [max(1, int(x)) for x in share]
    order = sorted(range(len(items)), key=lambda i: share[i] - int(share[i]), reverse=True)
    i = 0
    while sum(alloc) < slots:                       # largest remainder first
        alloc[order[i % len(order)]] += 1
        i += 1
    while sum(alloc) > slots:                       # too many minimums: trim the biggest
        alloc[alloc.index(max(alloc))] -= 1
    queue = []
    for (d, it), n in zip(items, alloc):
        for p in range(n):
            queue.append(dict(kind='study', title=it['title'].rstrip('.'), dom=d, item=it, p=p, parts=n,
                              part=f'part {p + 1} of {n}' if n > 1 else ''))
    days = []
    for w in range(W - 1):
        week = queue[w * 6:(w + 1) * 6]
        days += week
        doms = []
        for x in week:
            if x['dom']['name'] not in doms:
                doms.append(x['dom']['name'])
        days.append(dict(kind='review', title='Weekly review', doms=doms))
    days += [
        dict(kind='mock', title='Mock assessment 1: the full practice set, timed'),
        dict(kind='weak', title='Revise your weakest domain', n=0),
        dict(kind='weak', title='Revise your second-weakest domain', n=1),
        dict(kind='guide', title='Read the official exam guide again'),
        dict(kind='mock', title='Mock assessment 2: retake the practice set, timed'),
        dict(kind='final', title='Final revision: everything not ticked in the checklist'),
        dict(kind='rest', title='Rest, and check the exam-day arrangements'),
    ]
    for n, x in enumerate(days, 1):
        x['n'] = n
    return days


FINAL_CHECKS = [
    ('f1', 'Re-read the official exam guide about two weeks before the exam, in case it has changed.'),
    ('f2', 'Scored 80% or more on the practice set twice, on different days, with the timer on.'),
    ('f3', 'Read the explanation of every question you got wrong, and the guide section it links to.'),
    ('f4', 'Every item in the topic checklist is ticked, or you have decided to accept the gap.'),
    ('f5', 'Booked the exam and checked the ID and room or system requirements for test-centre or online delivery.'),
    ('f6', 'Planned your pace: flag hard questions, move on, and come back at the end.'),
]


def build(ns, exams, sections, quizzes, existing_certs):
    """exams: certs.EXAMS; quizzes: certs.PREP_SETS; existing_certs: other certification practice sets to list on the hub."""
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    guide_name = {g[0]: html.unescape(g[1]) for g in ns['GUIDES']}
    esc = html.escape
    pages = []

    errors = []
    for e in exams:
        assert abs(sum(d['weight'] for d in e['domains']) - 100) < 0.01, e['slug']
        for d in e['domains']:
            for it in d['items']:
                for link in it['links']:
                    f, a = link.split('#', 1)
                    if (f, a) not in sections:
                        errors.append(f'{e["slug"]} {it["id"]}: no section {link}')
        names = {d['name'] for d in e['domains']}
        qz = next(q for q in quizzes if q['slug'] == e['quiz'])
        errors += [f'{e["slug"]}: question domain "{q["domain"]}" is not an exam domain' for q in qz['questions'] if q['domain'] not in names]
    if errors:
        raise SystemExit('Certification errors:\n  ' + '\n  '.join(errors))

    def link_html(link):
        f, a = link.split('#', 1)
        return f'<a href="{url(f)}#{a}">{esc(sections[(f, a)])}</a><small>{esc(guide_name[f])}</small>'

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    def spec(e):
        return {'slug': e['slug'], 'quiz': e['quiz'],
                'domains': [{'name': d['name'], 'w': d['weight'], 'items': [it['id'] for it in d['items']]} for d in e['domains']]}

    def disclaimer(e):
        return (f'<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> This study plan, checklist and practice set are written by MiTechShots. '
                f'They are not affiliated with, endorsed by or sponsored by {e["vendor"]}, and the practice questions are not real exam questions. '
                f'{esc(e["name"])} is a trademark of its owner. Exam details were checked against the '
                f'<a href="{e["guide"]}" rel="noopener" target="_blank">official exam guide</a> on {ns["CERT_CHECKED"]}; '
                f'check the <a href="{e["official"]}" rel="noopener" target="_blank">official exam page</a> before you book.</p>')

    def card(e):
        n_items = sum(len(d['items']) for d in e['domains'])
        chips = ''.join(f'<span class="chip">{esc(c)}</span>' for c in e['chips'])
        return (f'<a class="guide-card cx-card" data-track="{e["track"]}" href="{cert_url(e)}" data-cert=\'{esc(json.dumps(spec(e)), quote=True)}\'>'
                f'<span class="strip"></span><span class="inner"><span class="tag">{esc(e["vendor"])} · {e["level"]}</span>'
                f'<h3 class="display">{esc(e["short"])}</h3>'
                f'<span class="rm-cardfacts">{esc(e["code"])} · {len(e["domains"])} domains · {n_items} topics · {e["weeks"]}-week plan</span>'
                f'<p>{esc(e["intro"].split(". ")[0].rstrip("."))}.</p><span class="chips">{chips}</span>'
                f'<span class="rm-cardprog"><span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span>'
                f'<em data-cx-status>Not started</em></span></span>'
                f'<span class="foot"><span class="read">Open study plan</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>')

    # ------------------------------------------------------------------ one page per exam
    for e in exams:
        page = cert_url(e)
        days = plan(e)
        facts = ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in e['facts'])
        dom_html = ''
        for i, d in enumerate(e['domains'], 1):
            items = ''.join(
                f'<li class="cx-item" id="t-{it["id"]}"><label class="cx-tick"><input type="checkbox" data-chk="{it["id"]}">'
                f'<span><strong>{esc(it["title"])}</strong><small>{esc(it["know"])}</small></span></label>'
                f'<div class="cx-links"><span>Study:</span><ul>' + ''.join(f'<li>{link_html(l)}</li>' for l in it['links']) + '</ul></div></li>'
                for it in d['items'])
            dom_html += (f'\n<section class="cx-dom" id="{d["id"]}"><div class="section-head"><div><span class="kicker">Domain {i} · {d["weight"]}% of scored content</span>'
                         f'<h3 class="display">{esc(d["name"])}</h3></div><p class="cx-dommeta" data-dom="{esc(d["name"])}">{len(d["items"])} topics</p></div>'
                         f'<ol class="cx-items">{items}</ol></section>')

        weeks_html = ''
        for w in range(e['weeks']):
            rows = ''
            for x in days[w * 7:(w + 1) * 7]:
                if x['kind'] == 'study':
                    step = ('Read the linked sections and note what is new to you.' if x['p'] == 0 and x['parts'] > 1 else
                            'Recap: explain each point aloud without notes, then tick it in the checklist.' if x['p'] == x['parts'] - 1 and x['parts'] > 1 else
                            'Go deeper: draw the architecture or write the commands for each point.' if x['parts'] > 1 else
                            'Read the linked sections, then explain each point aloud and tick it.')
                    sub = (f'{esc(x["dom"]["name"])}{" · " + x["part"] if x["part"] else ""}. {step}'
                           + (f' Covers: {esc(x["item"]["know"])}' if x['p'] == 0 else ''))
                    links = ' · '.join(f'<a href="{url(l.split("#")[0])}#{l.split("#")[1]}">{esc(sections[tuple(l.split("#", 1))])}</a>' for l in x['item']['links'])
                    act = f'{links} · <a href="{page}#t-{x["item"]["id"]}">tick it in the checklist</a>'
                elif x['kind'] == 'review':
                    sub = 'Go back over this week: ' + esc('; '.join(x['doms'])) + '. Tick the checklist items you can now explain to someone else.'
                    act = f'<a href="{e["practice"]}">Practice set</a> · <a href="{e["practice"]}#review">review your last attempt</a>'
                elif x['kind'] == 'mock':
                    sub = f'All {e["nq"]} questions with the {e["minutes"]}-minute timer, no notes. Then read every explanation.'
                    act = f'<a href="{e["practice"]}">Start the practice set</a>'
                elif x['kind'] == 'weak':
                    sub = '<span data-weak="' + str(x['n']) + '">Your readiness panel shows which domain this is.</span> Re-read its checklist topics and the linked guide sections.'
                    act = '<a href="' + page + '#readiness">See readiness by domain</a>'
                elif x['kind'] == 'guide':
                    sub = 'Check the domains and weightings still match this plan, and note anything new.'
                    act = f'<a href="{e["guide"]}" rel="noopener" target="_blank">Official exam guide</a>'
                elif x['kind'] == 'final':
                    sub = 'Go through every checklist item you have not ticked, and the exam-day checklist below.'
                    act = f'<a href="{page}#checklist">Topic checklist</a>'
                else:
                    sub = 'Light reading only. Confirm the time, ID and room or system check.'
                    act = f'<a href="{page}#exam-day">Exam-day checklist</a>'
                rows += (f'<li class="cx-day" data-day="{x["n"]}" data-kind="{x["kind"]}"><label class="cx-tick"><input type="checkbox" data-plan="{x["n"]}">'
                         f'<span><em class="cx-date">Day {x["n"]}</em><strong>{esc(x["title"])}</strong><small>{sub}</small></span></label>'
                         f'<p class="cx-act">{act}</p></li>')
            label = 'Final week: mocks and revision' if w == e['weeks'] - 1 else f'Week {w + 1}'
            weeks_html += (f'<details class="cx-week" data-week="{w + 1}"{" open" if w == 0 else ""}><summary><span>{label}</span>'
                           f'<small data-weekcount="{w + 1}">0 of 7 done</small></summary><ol class="cx-days">{rows}</ol></details>')

        final = ''.join(f'<li><label class="cx-tick"><input type="checkbox" data-chk="{k}"><span>{esc(t)}</span></label></li>' for k, t in FINAL_CHECKS)
        others = ''.join(card(x) for x in exams if x is not e)
        body = f"""
<main id="main" class="rm cx">
  <div class="container">
    {crumbs_html([('Home', ''), ('Certifications', HUB)])}
    <span class="kicker">Unofficial certification preparation</span>
    <h1 class="display">{esc(e['short'])} study plan</h1>
    <p class="rm-lede">{esc(e['intro'])}</p>
    <ul class="rm-facts">
      <li><strong>{esc(e['code'])}</strong></li>
      <li><strong>{len(e['domains'])}</strong> domains</li>
      <li><strong>{e['weeks']}</strong>-week daily plan</li>
      <li><strong>{e['nq']}</strong>-question practice set</li>
      <li><strong>Free</strong>, no sign-up</li>
    </ul>

    <div class="rm-progress cx-ready" id="readiness" data-cert='{esc(json.dumps(spec(e)), quote=True)}'>
      <div class="rm-progress-top"><strong>Readiness <span data-ready-label>· Early days</span></strong><span data-ready-pct>0%</span></div>
      <span class="dash-track" role="progressbar" aria-label="Exam readiness" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span style="width: 0%"></span></span>
      <ul class="cx-doms" data-ready-doms></ul>
      <div class="rm-actions">
        <a class="btn btn-rust" href="{e['practice']}">Take the practice set</a>
        <a class="btn btn-line" href="{page}#plan">Daily study plan</a>
      </div>
      <p class="rm-saved">Readiness is an estimate from your checklist (40%) and your last practice score in each domain (60%), weighted like the exam.
        It is not a prediction of your result. Everything is saved in this browser only.</p>
    </div>

    {disclaimer(e)}

    <section class="cx-sec"><div class="section-head"><div><span class="kicker">The exam</span><h2 class="display">At a glance</h2></div>
      <p><a href="{e['guide']}" rel="noopener" target="_blank">{esc(e['guide_note'])}</a></p></div>
      <dl class="cx-facts">{facts}</dl></section>

    <section class="cx-sec" id="checklist"><div class="section-head"><div><span class="kicker">Topic-wise tracking</span><h2 class="display">Domains and topic checklist</h2></div>
      <p>The domains and weightings come from the official guide. Tick a topic when you can explain it without notes.</p></div>
      {dom_html}</section>

    <section class="cx-sec" id="plan"><div class="section-head"><div><span class="kicker">{e['weeks']} weeks · about an hour a day</span><h2 class="display">Daily study plan</h2></div>
      <p>Time is shared out by domain weight. Pick a start date to see each day's date and today's task.</p></div>
      <div class="rm-box cx-start"><label for="cx-date"><strong>Start date</strong></label>
        <input type="date" id="cx-date"> <button type="button" class="btn btn-rust" data-plan-start>Start my plan</button>
        <button type="button" class="btn btn-line" data-plan-reset hidden>Reset the plan</button>
        <p class="cx-today" data-today hidden></p></div>
      {weeks_html}</section>

    <section class="cx-sec" id="exam-day"><div class="section-head"><div><span class="kicker">Before you sit it</span><h2 class="display">Exam-day revision checklist</h2></div></div>
      <ul class="rm-box cx-final">{final}</ul></section>

    <section class="rm-related"><div class="section-head"><div><span class="kicker">Keep going</span><h2 class="display">Related</h2></div></div>
      <p class="rm-home-all"><a class="btn btn-line" href="{e['roadmap']}">The matching learning roadmap</a> <a class="btn btn-line" href="{HUB}">All certifications</a></p>
      <div class="guides rm-hubgrid">{others}</div></section>
  </div>
</main>"""
        desc = (f'Free, unofficial {e["short"]} ({e["code"]}) preparation: a {e["weeks"]}-week daily study plan, a checklist for every exam domain, '
                f'a timed {e["nq"]}-question practice set and a readiness score.')
        ld_obj = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': f'{e["short"]} study plan',
                  'description': desc, 'url': BASE_URL + page, 'inLanguage': 'en', 'isAccessibleForFree': True,
                  'learningResourceType': 'Study plan', 'educationalLevel': e['level'],
                  'teaches': [d['name'] for d in e['domains']]}
        doc = head(f'{e["short"]} ({e["code"]}) study plan, free · {SITE}', desc, page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Certifications', HUB), (e['short'], page)]))) + \
            f'\n<body data-track="{e["track"]}">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/certs.py'))

    # ------------------------------------------------------------------ hub
    more = ''.join(f'<a class="pr-card" href="{q["path"]}"><span class="lvl lvl-2">Practice set</span><strong>{esc(q["title"].split(":")[0])}</strong>'
                   f'<span>{len(q["questions"])} original scenario questions with explanations and a score per topic.</span>'
                   f'<small data-quiz-best="{q["slug"]}" data-total="{len(q["questions"])}">Not taken yet</small></a>' for q in existing_certs)
    desc = ('Free, unofficial certification preparation for AWS Solutions Architect Associate and Professional and Databricks Data Engineer '
            'Professional: daily study plans, domain checklists, timed practice sets and readiness tracking.')
    body = f"""
<main id="main" class="rm cx">
  <div class="container">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Certification preparation</span>
    <h1 class="display">Prepare for your next certification.</h1>
    <p class="rm-lede">Each plan follows the official exam guide's domains and weightings, with a topic checklist, a day-by-day plan,
      a timed practice set of original questions and a readiness score. Everything is free and saved in this browser.</p>
    <section class="rm-hubsec"><div class="section-head"><div><span class="kicker">{len(exams)} study plans</span><h2 class="display">Choose your exam</h2></div></div>
      <div class="guides rm-hubgrid">{''.join(card(e) for e in exams)}</div></section>
    <section class="cx-sec"><div class="section-head"><div><span class="kicker">Practice only</span><h2 class="display">More practice sets</h2></div>
      <p>Associate-level practice sets, without a study plan yet.</p></div><div class="pr-cards">{more}</div></section>
    <section class="rm-box rm-how"><h2>How this works</h2><ul>
      <li><strong>Unofficial.</strong> Plans and questions are written by MiTechShots. They are not real exam questions and we are not affiliated with AWS or Databricks.</li>
      <li><strong>Checked.</strong> Domains, weightings and exam facts were checked against each official exam guide on {ns["CERT_CHECKED"]}. Exams change: check before you book.</li>
      <li><strong>Readiness.</strong> 40% from your checklist and 60% from your last practice score, per domain, weighted like the exam.</li>
      <li><strong>Private.</strong> Progress stays in this browser. No account is needed.</li>
    </ul></section>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MiTechShots certification preparation',
              'url': BASE_URL + HUB, 'numberOfItems': len(exams),
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': e['short'], 'url': BASE_URL + cert_url(e)}
                                  for i, e in enumerate(exams)]}
    doc = head(f'Certification preparation: AWS and Databricks, free · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Certifications', HUB)]))) + \
        f'\n<body data-track="cloud">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/certs.py'))

    catalog = [dict(spec(e), title=e['short'], url=cert_url(e)) for e in exams]
    return pages, catalog


CERT_JS = r'''
/* certification preparation: readiness, topic checklist and daily plan (saved in this browser) */
(function () {
  var P = window.MT_P;
  if (!P) return;
  function label(p) { return p >= 80 ? 'Looking ready' : p >= 65 ? 'Nearly ready' : p >= 40 ? 'Building up' : 'Early days'; }
  function spec(el) { try { return JSON.parse(el.getAttribute('data-cert')); } catch (e) { return null; } }
  // cards on the hub and the related lists
  Array.prototype.forEach.call(document.querySelectorAll('.cx-card'), function (a) {
    var s = spec(a); if (!s) return;
    var r = P.certReady(s);
    a.querySelector('.dash-track span').style.width = r.pct + '%';
    a.querySelector('[data-cx-status]').textContent = r.started ? 'Readiness ' + r.pct + '% · ' + label(r.pct) : 'Not started';
    if (r.started) a.classList.add('is-started');
  });
  var box = document.querySelector('.cx-ready');
  if (!box) return;
  var S = spec(box), slug = S.slug;
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parse(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function fmt(d) { return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }); }
  var dateIn = document.getElementById('cx-date'), startBtn = document.querySelector('[data-plan-start]'),
      resetBtn = document.querySelector('[data-plan-reset]'), todayP = document.querySelector('[data-today]');
  var esc = function (t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; };

  function paint() {
    var c = P.cert(slug), r = P.certReady(S);
    // readiness
    box.querySelector('[data-ready-pct]').textContent = r.pct + '%';
    box.querySelector('[data-ready-label]').textContent = '· ' + label(r.pct);
    var tr = box.querySelector('.dash-track'); tr.setAttribute('aria-valuenow', String(r.pct)); tr.firstChild.style.width = r.pct + '%';
    box.querySelector('[data-ready-doms]').innerHTML = r.domains.map(function (d) {
      var p = Math.round(100 * d.score);
      return '<li><span class="cx-dtop"><strong>' + esc(d.name) + '</strong><small>' + d.w + '% of exam · checklist ' + d.ticked + '/' + d.n +
        ' · practice ' + (d.quiz === null ? 'not taken' : Math.round(100 * d.quiz) + '%') + '</small></span>' +
        '<span class="dash-track" aria-hidden="true"><span style="width: ' + p + '%"></span></span></li>';
    }).join('');
    // weakest domains for the final-week days (lowest score, ties broken by weight)
    var weak = r.domains.slice().sort(function (a, b) { return a.score - b.score || b.w - a.w; });
    Array.prototype.forEach.call(document.querySelectorAll('[data-weak]'), function (el) {
      var w = weak[+el.getAttribute('data-weak')];
      if (w) el.textContent = (r.taken ? 'Right now that is ' : 'Until you take the practice set, this is the domain with the fewest ticks: ') + w.name + '.';
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-dom]'), function (el) {
      var d = r.domains.filter(function (x) { return x.name === el.getAttribute('data-dom'); })[0];
      if (d) el.textContent = d.ticked + ' of ' + d.n + ' topics ticked';
    });
    // ticks
    Array.prototype.forEach.call(document.querySelectorAll('[data-chk]'), function (i) { i.checked = !!c.chk[i.getAttribute('data-chk')]; i.closest('li').classList.toggle('is-done', i.checked); });
    Array.prototype.forEach.call(document.querySelectorAll('[data-plan]'), function (i) { i.checked = !!c.plan[i.getAttribute('data-plan')]; i.closest('li').classList.toggle('is-done', i.checked); });
    // plan dates and today
    var start = c.start && parse(c.start), now = new Date(); now.setHours(0, 0, 0, 0);
    var todayN = start ? Math.floor((now - start) / 86400000) + 1 : 0;
    dateIn.value = c.start || iso(now);
    startBtn.textContent = c.start ? 'Change the start date' : 'Start my plan';
    resetBtn.hidden = !c.start;
    Array.prototype.forEach.call(document.querySelectorAll('.cx-day'), function (li) {
      var n = +li.getAttribute('data-day'), em = li.querySelector('.cx-date');
      if (start) { var dt = new Date(start.getTime()); dt.setDate(dt.getDate() + n - 1); em.textContent = 'Day ' + n + ' · ' + fmt(dt); }
      else em.textContent = 'Day ' + n;
      li.classList.toggle('is-today', n === todayN);
    });
    Array.prototype.forEach.call(document.querySelectorAll('.cx-week'), function (w) {
      var all = w.querySelectorAll('[data-plan]'), done = w.querySelectorAll('[data-plan]:checked').length;
      w.querySelector('[data-weekcount]').textContent = done + ' of ' + all.length + ' done';
    });
    var total = document.querySelectorAll('.cx-day').length;
    if (start) {
      var t = document.querySelector('.cx-day.is-today');
      todayP.hidden = false;
      todayP.innerHTML = t ? 'Today is day ' + todayN + ' of ' + total + ': <a href="' + location.pathname + '#plan-today">' + esc(t.querySelector('strong').textContent) + '</a>' :
        todayN < 1 ? 'Your plan starts on ' + fmt(start) + '.' : 'Your ' + total + '-day plan has finished. Keep revising with the practice set.';
    } else todayP.hidden = true;
  }
  function openToday() {
    var t = document.querySelector('.cx-day.is-today');
    if (!t) return;
    var w = t.closest('details'); if (w) w.open = true;
    t.id = 'plan-today';
  }
  document.addEventListener('change', function (e) {
    var i = e.target;
    if (i.hasAttribute('data-chk')) P.certTick(slug, 'chk', i.getAttribute('data-chk'), i.checked);
    else if (i.hasAttribute('data-plan')) P.certTick(slug, 'plan', i.getAttribute('data-plan'), i.checked);
    else return;
    paint();
  });
  startBtn.addEventListener('click', function () { if (dateIn.value) { P.certStart(slug, dateIn.value); paint(); openToday(); } });
  resetBtn.addEventListener('click', function () {
    if (window.confirm('Clear the start date and the ticked plan days? Your topic checklist is kept.')) { P.certStart(slug, null); paint(); }
  });
  paint();
  openToday();
  if (location.hash === '#plan-today') { var t = document.getElementById('plan-today'); if (t) t.scrollIntoView(); }
})();
'''

CERT_CSS = r'''
/* certification preparation (shared tokens only) */
.cx-ready { max-width: 860px; }
.cx-doms { list-style: none; margin: 16px 0 0; padding: 0; display: grid; gap: 12px; }
.cx-dtop { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 12px; margin-bottom: 6px; font-size: 14.5px; }
.cx-dtop small { color: var(--muted); }
.cx-doms .dash-track { height: 8px; }
.cx .qz-disclaimer { max-width: 860px; margin-top: 22px; }
.cx-sec { margin-top: 52px; }
.cx-facts { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; margin: 0; }
.cx-facts div { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); padding: 16px 20px; }
.cx-facts dt { font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.cx-facts dd { margin: 6px 0 0; }
.cx-dom { margin-top: 34px; }
.cx-dom h3 { font-size: clamp(24px, 2.2vw, 30px); line-height: 1.1; margin: 8px 0 0; }
.cx-dommeta { margin: 0; }
.cx-items, .cx-days, .cx-final { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
.cx-item { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); padding: 18px 22px; scroll-margin-top: 96px; border-left: 6px solid var(--tile); }
.cx-item.is-done { border-left-color: var(--olive); }
.cx-tick { display: flex; gap: 14px; align-items: flex-start; cursor: pointer; }
.cx-tick input { flex-shrink: 0; width: 22px; height: 22px; margin: 2px 0 0; accent-color: var(--olive); cursor: pointer; }
.cx-tick span { display: grid; gap: 4px; }
.cx-tick strong { font-size: 17.5px; line-height: 1.3; }
.cx-tick small { color: var(--muted); font-size: 15px; line-height: 1.5; }
.is-done > .cx-tick strong { text-decoration: line-through; text-decoration-color: var(--olive); }
.cx-links { display: flex; gap: 10px; margin: 12px 0 0 36px; font-size: 14.5px; }
.cx-links > span { font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); padding-top: 2px; }
.cx-links ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
.cx-links small { display: block; color: var(--muted); font-size: 12.5px; }
.cx-start { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; margin-bottom: 18px; }
.cx-start input[type=date] { font: 600 15px var(--sans); padding: 10px 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--cream); color: var(--ink); }
.cx-start [hidden] { display: none !important; }
.cx-today { flex-basis: 100%; margin: 4px 0 0; font-weight: 600; }
.cx-week { background: var(--paper); border-radius: var(--radius); box-shadow: var(--shadow); margin-bottom: 12px; overflow: hidden; }
.cx-week > summary { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 16px 22px; cursor: pointer;
  font-family: var(--serif); font-weight: 800; font-size: 21px; border-top: 6px solid var(--tile); }
.cx-week > summary small { font: 600 13.5px var(--sans); color: var(--muted); }
.cx-days { padding: 0 22px 18px; gap: 0; }
.cx-day { padding: 14px 0; border-top: 1px solid var(--line); scroll-margin-top: 96px; }
.cx-day.is-today { background: var(--tint); margin: 0 -22px; padding: 14px 22px; border-radius: 12px; border-top-color: transparent; }
.cx-date { font-style: normal; font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.cx-day .cx-tick strong { font-size: 16.5px; }
.cx-day .cx-tick small { font-size: 14.5px; }
.cx-act { margin: 6px 0 0 36px; font-size: 14.5px; }
.cx-final { padding: 20px 24px; }
.cx-card em { font-style: normal; font-size: 13.5px; font-weight: 600; color: var(--muted); }
.cx-card .dash-track { height: 8px; }
.cx-card.is-started em { color: var(--rust); }
@media (max-width: 600px) { .cx-item { padding: 16px; } .cx-links, .cx-act { margin-left: 0; flex-direction: column; gap: 6px; }
  .cx-week > summary { padding: 14px 16px; font-size: 19px; } .cx-days { padding: 0 16px 14px; } .cx-day.is-today { margin: 0 -16px; padding: 14px 16px; } }
'''
