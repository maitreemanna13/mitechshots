"""Quiz centre (quizzes/): a hub, one page per technology and a mixed page with the daily quiz and weekly challenge.

The questions come from the reusable bank (quizbank.py) and are shipped as JSON (assets/quizbank/<tech>.json).
QUIZC_JS runs the quizzes in the browser: practice and timed modes, filters, shuffling, resume, history, bookmarks,
retrying wrong answers and results by topic. Progress is saved in this browser (MT_P, key qc).
"""
import hashlib, html, json

from quizbank import TECHS, TECH, MIXED, TYPES, LEVELS, public

HUB = 'quizzes/'


def build(ns, bank, sections, titles, related):
    """bank: quizbank records; related: {tech: {'sets': [(title, url)], 'certs': [(title, url)]}}. Returns (pages, catalog)."""
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    esc = html.escape
    pages = []

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    # ---- bank files
    by_tech = {t['slug']: [q for q in bank if q['tech'] == t['slug']] for t in TECHS}
    files = {}
    for slug, qs in by_tech.items():
        data = json.dumps([public(q, titles, sections) for q in qs], ensure_ascii=False, separators=(',', ':'))
        v = hashlib.md5(data.encode('utf-8')).hexdigest()[:10]
        write(f'assets/quizbank/{slug}.json', data)
        files[slug] = f'assets/quizbank/{slug}.json?v={v}'

    def stats(qs):
        topics = {}
        for q in qs:
            topics[q['topic']] = topics.get(q['topic'], 0) + 1
        return dict(n=len(qs), topics=sorted(topics.items(), key=lambda x: (-x[1], x[0])),
                    levels={l: sum(q['level'] == l for q in qs) for l in LEVELS},
                    types=sorted({q['type'] for q in qs}, key=list(TYPES).index))

    def tech_url(slug):
        return f'{HUB}{slug}/'

    def card(t, qs):
        s = stats(qs)
        chips = ''.join(f'<span class="chip">{esc(n)}</span>' for n, _ in s['topics'][:4])
        return (f'<a class="guide-card qc-card" data-track="{t["track"]}" href="{tech_url(t["slug"])}" data-qc-tech="{t["slug"]}">'
                f'<span class="strip"></span><span class="inner"><span class="tag">{s["n"]} questions</span>'
                f'<h3 class="display">{esc(t["name"])}</h3>'
                f'<span class="rm-cardfacts">{" · ".join(f"{v} {k.lower()}" for k, v in s["levels"].items() if v)}</span>'
                f'<span class="chips">{chips}</span>'
                f'<span class="rm-cardprog"><em data-qc-best="{t["slug"]}">Not taken yet</em></span></span>'
                f'<span class="foot"><span class="read">Start quiz</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>')

    def app(s, ctx, bank_urls, name, extra_cfg=None):
        cfg = dict(ctx=ctx, name=name, banks=bank_urls, techs={t['slug']: t['name'] for t in TECHS}, types=TYPES)
        cfg.update(extra_cfg or {})
        return app_html(cfg, s['n'], s['topics'], icon)

    def how():
        return """<section class="rm-box rm-how qc-how"><h2>How the quizzes work</h2><ul>
      <li><strong>Practice mode</strong> shows the answer and explanation straight after each question.</li>
      <li><strong>Timed mode</strong> gives you about the time each question needs and shows answers only when you submit.</li>
      <li><strong>Shuffled.</strong> Questions and options are in a new order each time, so you learn the idea, not the position.</li>
      <li><strong>Saved in this browser:</strong> unfinished quizzes, your history, bookmarked questions and the ones you got wrong. No account needed.</li>
      <li><strong>Original questions.</strong> Written by MiTechShots; code and SQL outputs were checked by running them.</li>
    </ul></section>"""

    # ---- one page per technology
    catalog = []
    for t in TECHS:
        qs = by_tech[t['slug']]
        s = stats(qs)
        page = tech_url(t['slug'])
        rel = related.get(t['slug'], {})
        g_file, g_name = t['guide']
        topics_html = ''.join(f'<li><strong>{esc(n)}</strong><span>{c} question{"s" if c != 1 else ""}</span></li>' for n, c in s['topics'])
        links = [(g_name, url(g_file))] + rel.get('sets', []) + rel.get('certs', [])
        rel_html = ''.join(f'<li><a href="{u}">{esc(n)}</a></li>' for n, u in links)
        types_txt = ', '.join(TYPES[x].lower() for x in s['types'])
        body = f"""
<main id="main" class="rm qcp">
  <div class="container">
    {crumbs_html([('Home', ''), ('Quizzes', HUB), (t['name'], page)])}
    <span class="kicker">Quiz centre</span>
    <h1 class="display">{esc(t['name'])} quiz</h1>
    <p class="rm-lede">{esc(t['intro'])}</p>
    <ul class="rm-facts">
      <li><strong>{s['n']}</strong> questions</li>
      <li><strong>{len(s['topics'])}</strong> topics</li>
      <li>{' · '.join(f'<strong>{v}</strong> {k.lower()}' for k, v in s['levels'].items() if v)}</li>
      <li><strong>Free</strong>, no sign-up</li>
    </ul>
    {app(s, t['slug'], [files[t['slug']]], t['name'])}
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">What is covered</span><h2 class="display">Topics</h2></div>
      <p>Question types: {types_txt}.</p></div><ul class="qc-topics">{topics_html}</ul></section>
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">Study first</span><h2 class="display">Related material</h2></div></div>
      <ul class="qc-rel">{rel_html}</ul></section>
    {how()}
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'Quiz', 'name': f'{t["name"]} quiz', 'description': t['desc'],
                  'url': BASE_URL + page, 'inLanguage': 'en', 'isAccessibleForFree': True, 'educationalLevel': 'Beginner to advanced',
                  'about': [n for n, _ in s['topics']], 'provider': {'@type': 'Organization', 'name': SITE, 'url': BASE_URL}}
        doc = head(f'{t["title"]} · {SITE}', t['desc'], page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Quizzes', HUB), (t['name'], page)]))) + \
            f'\n<body data-track="{t["track"]}">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/quizbank.py'))
        catalog.append({'slug': t['slug'], 'name': t['name'], 'url': page, 'n': s['n']})

    # ---- mixed, daily and weekly
    s = stats(bank)
    page = f'{HUB}mixed/'
    body = f"""
<main id="main" class="rm qcp">
  <div class="container">
    {crumbs_html([('Home', ''), ('Quizzes', HUB), ('Mixed', page)])}
    <span class="kicker">Quiz centre</span>
    <h1 class="display">Mixed technical quiz</h1>
    <p class="rm-lede">{esc(MIXED['intro'])}</p>
    <div class="qc-today">
      <a class="pr-card" href="{page}#daily"><span class="lvl lvl-1">Daily quiz</span><strong>Today's 10 questions</strong>
        <span>The same mix for everyone today, across every technology. A new set at midnight.</span><small data-qc-daily>Not taken today</small></a>
      <a class="pr-card" href="{page}#weekly"><span class="lvl lvl-3">Weekly challenge</span><strong>20 harder questions, timed</strong>
        <span>Intermediate and advanced questions, new every Monday.</span><small data-qc-weekly>Not taken this week</small></a>
    </div>
    {app(s, 'mixed', [files[t['slug']] for t in TECHS], 'Mixed')}
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">By technology</span><h2 class="display">Focus on one subject</h2></div></div>
      <div class="guides rm-hubgrid">{''.join(card(t, by_tech[t['slug']]) for t in TECHS)}</div></section>
    {how()}
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'Quiz', 'name': 'Mixed technical quiz', 'description': MIXED['desc'],
              'url': BASE_URL + page, 'inLanguage': 'en', 'isAccessibleForFree': True,
              'about': [t['name'] for t in TECHS], 'provider': {'@type': 'Organization', 'name': SITE, 'url': BASE_URL}}
    doc = head(f'{MIXED["title"]} · {SITE}', MIXED['desc'], page=page,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Quizzes', HUB), ('Mixed', page)]))) + \
        f'\n<body data-track="de">\n{header()}{body}\n{footer()}'
    write(page + 'index.html', finish(doc, page))
    pages.append((page, 'tools/quizbank.py'))

    # ---- hub
    desc = (f'Free technical quizzes with explained answers: {len(bank)} questions on SQL, Python, PySpark, Databricks, AWS, Kafka, Airflow, '
            'data architecture and generative AI. Practice or timed mode, daily quiz and weekly challenge.')
    body = f"""
<main id="main" class="rm qcp qc-hub">
  <div class="container">
    {crumbs_html([('Home', ''), ('Quizzes', HUB)])}
    <span class="kicker">Quiz centre</span>
    <h1 class="display">Test what you know.</h1>
    <p class="rm-lede">{len(bank)} original questions across {len(TECHS)} technologies, with an explanation for every answer.
      Choose a subject, a difficulty and a topic, then practise or take a timed test. Your results stay in this browser.</p>
    <section class="qc-sec qc-me" hidden><div class="section-head"><div><span class="kicker">Your quizzes</span><h2 class="display">Pick up where you left off</h2></div></div>
      <div class="qc-me-body"></div></section>
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">Every day</span><h2 class="display">Daily and weekly</h2></div></div>
      <div class="qc-today">
        <a class="pr-card" href="{HUB}mixed/#daily"><span class="lvl lvl-1">Daily quiz</span><strong>Today's 10 questions</strong>
          <span>The same mix for everyone today, across every technology.</span><small data-qc-daily>Not taken today</small></a>
        <a class="pr-card" href="{HUB}mixed/#weekly"><span class="lvl lvl-3">Weekly challenge</span><strong>20 harder questions, timed</strong>
          <span>Intermediate and advanced questions, new every Monday.</span><small data-qc-weekly>Not taken this week</small></a>
        <a class="pr-card" href="{HUB}mixed/"><span class="lvl lvl-2">Mixed</span><strong>Mixed technical quiz</strong>
          <span>Every subject shuffled together, the way interviews jump between topics.</span><small>{len(bank)} questions</small></a>
      </div></section>
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">{len(TECHS)} subjects</span><h2 class="display">Choose a technology</h2></div></div>
      <div class="guides rm-hubgrid">{''.join(card(t, by_tech[t['slug']]) for t in TECHS)}</div></section>
    <section class="qc-sec"><div class="section-head"><div><span class="kicker">Going further</span><h2 class="display">Related practice</h2></div></div>
      <ul class="qc-rel">
        <li><a href="certifications/">Certification preparation</a>: study plans and timed practice for AWS and Databricks exams.</li>
        <li><a href="practice/">Practice</a>: SQL and Python exercises that run in your browser, and the fixed practice sets.</li>
        <li><a href="challenges/">Daily tech challenge</a>: one production-style problem a day, with a worked solution.</li>
        <li><a href="interview-prep.html">Interview prep</a>: interview questions by technology and role.</li>
      </ul></section>
    {how()}
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MiTechShots quiz centre', 'url': BASE_URL + HUB,
              'numberOfItems': len(TECHS) + 1,
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': f'{t["name"]} quiz', 'url': BASE_URL + tech_url(t['slug'])}
                                  for i, t in enumerate(TECHS + [MIXED])]}
    doc = head(f'Free technical quizzes: SQL, PySpark, AWS, Kafka and more · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Quizzes', HUB)]))) + \
        f'\n<body data-track="de">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/quizbank.py'))
    return pages, catalog, files


def setup_form(topics, ctx, icon):
    """The quiz set-up form. topics: [(name, count)]."""
    esc = html.escape
    lv = ''.join(f'<label class="qc-pill"><input type="radio" name="level" value="{l}"{" checked" if l == "any" else ""}><span>{n}</span></label>'
                 for l, n in [('any', 'Any')] + [(l, l) for l in LEVELS])
    tp = ''.join(f'<option value="{esc(n, quote=True)}">{esc(n)} ({c})</option>' for n, c in sorted(topics))
    nums = ''.join(f'<label class="qc-pill"><input type="radio" name="count" value="{n}"{" checked" if n == 10 else ""}><span>{n}</span></label>'
                   for n in (10, 20, 30, 50))
    return f"""
    <form class="qc-setup" data-ctx="{ctx}" hidden>
      <fieldset><legend>Difficulty</legend><div class="qc-pills">{lv}</div></fieldset>
      <div class="qc-row">
        <label class="qc-field"><span>Topic</span><select name="topic"><option value="">All topics</option>{tp}</select></label>
      </div>
      <fieldset><legend>Questions</legend><div class="qc-pills">{nums}</div></fieldset>
      <fieldset><legend>Mode</legend><div class="qc-pills qc-modes">
        <label class="qc-pill qc-mode"><input type="radio" name="mode" value="practice" checked><span><strong>Practice</strong><small>See the answer and explanation after each question</small></span></label>
        <label class="qc-pill qc-mode"><input type="radio" name="mode" value="timed"><span><strong>Timed test</strong><small>A countdown; answers are shown when you submit</small></span></label>
      </div></fieldset>
      <p class="qc-avail" aria-live="polite"></p>
      <div class="qc-actions"><button type="submit" class="btn btn-rust">Start quiz {icon("arrow", 18)}</button></div>
      <div class="qc-extra"></div>
    </form>"""


def app_html(cfg, n, topics, icon):
    """A quiz app (one per page): config, loading note, set-up form, run, result and history areas."""
    data = json.dumps(cfg, ensure_ascii=False).replace('</', '<' + chr(92) + '/')
    return (f'<section class="qc" id="quiz" aria-label="{html.escape(cfg["name"])} quiz">'
            f'<script type="application/json" class="qc-config">{data}</script>'
            f'<p class="qc-loading">Loading {n} questions…</p>'
            f'<noscript><p class="qc-loading">The quiz needs JavaScript. The related practice sets work the same way.</p></noscript>'
            f'{setup_form(topics, cfg["ctx"], icon)}<div class="qc-run" hidden></div><div class="qc-result" hidden></div>'
            f'<div class="qc-history" hidden></div></section>')


QUIZC_JS = r'''
/* Quiz centre: practice and timed quizzes from the question bank (saved in this browser) */
(function () {
  var P = window.MT_P;
  if (!P || !P.qc) return;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function today() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function monday() { var d = new Date(); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function clock(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + pad(s % 60); }
  function dur(s) { s = Math.round(s); return s < 60 ? s + ' s' : Math.floor(s / 60) + ' min ' + (s % 60 ? (s % 60) + ' s' : ''); }
  function ago(ts) {
    var m = Math.round((Date.now() - ts) / 60000);
    return m < 60 ? (m <= 1 ? 'just now' : m + ' min ago') : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago';
  }
  // seeded shuffle, so the daily quiz and weekly challenge are the same for everyone
  function rng(seed) {
    var h = 1779033703 ^ seed.length;
    for (var i = 0; i < seed.length; i++) { h = Math.imul(h ^ seed.charCodeAt(i), 3432918353); h = h << 13 | h >>> 19; }
    return function () {
      h = Math.imul(h ^ h >>> 16, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); h ^= h >>> 16;
      return (h >>> 0) / 4294967296;
    };
  }
  function shuffle(a, r) { a = a.slice(); r = r || Math.random; for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(r() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function same(a, b) { a = (a || []).slice().sort(); b = (b || []).slice().sort(); return a.length === b.length && a.every(function (x, i) { return x === b[i]; }); }
  var CTX_NAMES = { daily: 'Daily quiz', weekly: 'Weekly challenge' };

  // ------------------------------------------------------------------ cards and the hub (no question data needed)
  function paintCards() {
    var q = P.qc();
    Array.prototype.forEach.call(document.querySelectorAll('[data-qc-best]'), function (el) {
      var t = el.getAttribute('data-qc-best');
      var hs = q.h.filter(function (h) { return h.ctx === t; });
      if (!hs.length) return;
      var best = Math.max.apply(null, hs.map(function (h) { return Math.round(100 * h.ok / h.n); }));
      el.textContent = hs.length + (hs.length === 1 ? ' attempt' : ' attempts') + ' · best ' + best + '%';
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-qc-daily]'), function (el) {
      var r = q.daily[today()]; if (r) el.textContent = 'Done today: ' + r[0] + ' of ' + r[1];
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-qc-weekly]'), function (el) {
      var r = q.week[monday()]; if (r) el.textContent = 'Done this week: ' + r[0] + ' of ' + r[1];
    });
    var me = document.querySelector('.qc-me');
    if (me) {
      var parts = [];
      Object.keys(q.cur).forEach(function (c) {
        var s = q.cur[c], done = Object.keys(s.ans).length;
        parts.push('<a class="pr-card" href="' + (c.indexOf('cert-') === 0 ? 'certifications/' + c.slice(5) : 'quizzes/' + (CTX_NAMES[c] ? 'mixed' : c)) + '/#resume-' + c + '"><span class="lvl lvl-2">Unfinished</span><strong>' +
          esc(s.name) + '</strong><span>' + done + ' of ' + s.ids.length + ' answered · ' + (s.mode === 'timed' ? 'timed' : 'practice') +
          '</span><small>Continue ' + ago(s.ts) + '</small></a>');
      });
      var wrong = Object.keys(q.wrong).length, bms = Object.keys(q.bm).length;
      if (wrong) parts.push('<a class="pr-card" href="quizzes/mixed/#wrong"><span class="lvl lvl-3">Retry</span><strong>' + wrong +
        ' question' + (wrong === 1 ? '' : 's') + ' you got wrong</strong><span>Answer them again until they stick.</span><small>Mixed quiz</small></a>');
      if (bms) parts.push('<a class="pr-card" href="quizzes/mixed/#bookmarks"><span class="lvl lvl-1">Bookmarks</span><strong>' + bms +
        ' bookmarked question' + (bms === 1 ? '' : 's') + '</strong><span>Quiz yourself on the ones you saved.</span><small>Mixed quiz</small></a>');
      var hist = q.h.slice(-6).reverse();
      if (parts.length || hist.length) {
        me.hidden = false;
        me.querySelector('.qc-me-body').innerHTML = (parts.length ? '<div class="qc-today">' + parts.join('') + '</div>' : '') +
          (hist.length ? '<h3 class="qc-h3">Recent attempts</h3>' + histTable(hist) : '');
      }
    }
  }
  function histTable(hist) {
    return '<table class="qc-table"><thead><tr><th>Quiz</th><th>Score</th><th>Mode</th><th>Time</th><th>When</th></tr></thead><tbody>' +
      hist.map(function (h) {
        return '<tr><td>' + esc(h.name) + '</td><td><strong>' + Math.round(100 * h.ok / h.n) + '%</strong> (' + h.ok + '/' + h.n + ')</td><td>' +
          (h.mode === 'timed' ? 'Timed' : 'Practice') + '</td><td>' + dur(h.sec) + '</td><td>' + ago(h.ts) + '</td></tr>';
      }).join('') + '</tbody></table>';
  }
  paintCards();

  var root = document.querySelector('.qc');
  if (!root) return;
  var cfg = JSON.parse(root.querySelector('.qc-config').textContent);
  var form = root.querySelector('.qc-setup'), run = root.querySelector('.qc-run'), res = root.querySelector('.qc-result');
  var histBox = root.querySelector('.qc-history'), loading = root.querySelector('.qc-loading');
  var BANK = [], BY = {}, S = null, timer = null;

  Promise.all(cfg.banks.map(function (u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }))
    .then(function (lists) {
      lists.forEach(function (l) { BANK = BANK.concat(l); });
      if (cfg.cert) BANK = BANK.filter(function (q) { return q.certs.indexOf(cfg.cert) > -1; });
      BANK.forEach(function (q) { BY[q.id] = q; });
      loading.hidden = true; form.hidden = false;
      setupExtras(); avail(); showHistory();
      route();
      window.addEventListener('hashchange', route);
    })
    .catch(function () { loading.textContent = 'The questions could not be loaded. Check your connection and reload the page.'; });

  function filters() {
    var f = new FormData(form);
    return { level: f.get('level'), topic: f.get('topic'), count: +f.get('count'), mode: f.get('mode') };
  }
  var EX = {};   // extra filters from the course quiz modes: svc, task (domain number), type
  function pool(f) {
    return BANK.filter(function (q) {
      return (f.level === 'any' || q.level === f.level) && (!f.topic || q.topic === f.topic) &&
        (!EX.svc || (q.svc || []).indexOf(EX.svc) > -1) && (!EX.type || q.type === EX.type) &&
        (!EX.task || String(q.task || '').split('.')[0] === String(EX.task));
    });
  }
  function avail() {
    var f = filters(), n = pool(f).length;
    Array.prototype.forEach.call(form.querySelectorAll('input[name=count]'), function (i) {
      var ok = +i.value <= n || +i.value === 10;
      i.disabled = !ok; i.parentNode.classList.toggle('is-off', !ok);
      if (!ok && i.checked) form.querySelector('input[name=count][value="10"]').checked = true;
    });
    f = filters();
    form.querySelector('.qc-avail').textContent = (EX.svc ? 'Service: ' + (cfg.svcNames && cfg.svcNames[EX.svc] || EX.svc) + '. ' : '') + (n ? n + ' question' + (n === 1 ? '' : 's') + ' match' + (n === 1 ? 'es' : '') :'') +
      (n ? (n < f.count ? ': the quiz will use all ' + n + '.' : '. You get ' + f.count + ', picked at random.') : 'No questions match. Choose another difficulty or topic.');
    form.querySelector('button[type=submit]').disabled = !n;
  }
  form.addEventListener('change', avail);
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var f = filters(), ids = shuffle(pool(f)).slice(0, f.count).map(function (q) { return q.id; });
    var label = cfg.name + (f.topic ? ': ' + f.topic : '') + (EX.svc ? ': ' + (cfg.svcNames && cfg.svcNames[EX.svc] || EX.svc) : '') + (f.level !== 'any' ? ' (' + f.level.toLowerCase() + ')' : '');
    start(cfg.ctx, label, ids, f.mode);
  });

  function mine(map) {   // ids in a {id: ts} map that belong to this page's bank
    return Object.keys(map).filter(function (id) { return BY[id]; });
  }
  function setupExtras() {
    var q = P.qc(), box = form.querySelector('.qc-extra'), b = [];
    var cur = q.cur[cfg.ctx];
    if (cur) b.push('<button type="button" class="btn btn-line" data-x="resume">Continue: ' + Object.keys(cur.ans).length + ' of ' + cur.ids.length + ' answered</button>');
    var w = mine(q.wrong), m = mine(q.bm);
    if (w.length) b.push('<button type="button" class="btn btn-line" data-x="wrong">Retry ' + w.length + ' you got wrong</button>');
    if (m.length) b.push('<button type="button" class="btn btn-line" data-x="bookmarks">Bookmarked (' + m.length + ')</button>');
    if (cfg.mock) b.unshift('<button type="button" class="btn btn-rust" data-x="mock">Full mock exam: ' + Math.min(cfg.mock.n, BANK.length) + ' questions, ' + cfg.mock.minutes + ' minutes</button>');
    if (cfg.ctx === 'mixed') {
      b.push('<button type="button" class="btn btn-line" data-x="daily">Daily quiz</button>');
      b.push('<button type="button" class="btn btn-line" data-x="weekly">Weekly challenge</button>');
    }
    box.innerHTML = b.length ? '<p class="qc-or">Or</p><div class="qc-actions">' + b.join('') + '</div>' : '';
    if (cfg.modes) modesPanel();
  }
  // ------------------------------------------------------------------ course quiz modes (certification courses)
  function modesPanel() {
    var box = root.querySelector('.qc-modesbox');
    if (!box) { box = document.createElement('div'); box.className = 'qc-modesbox'; box.id = 'quiz-modes'; root.insertBefore(box, form); }
    var q = P.qc(), svcs = {};
    BANK.forEach(function (x) { (x.svc || []).forEach(function (s) { svcs[s] = (svcs[s] || 0) + 1; }); });
    var sopt = Object.keys(svcs).sort(function (a, b) { return (cfg.svcNames[a] || a).localeCompare(cfg.svcNames[b] || b); })
      .map(function (s) { return '<option value="' + esc(s) + '"' + (EX.svc === s ? ' selected' : '') + '>' + esc(cfg.svcNames[s] || s) + ' (' + svcs[s] + ')</option>'; }).join('');
    var dopt = cfg.domains.map(function (d) { return '<option value="' + esc(d[0]) + '">' + esc(d[0] + '. ' + d[1]) + '</option>'; }).join('');
    var card = function (k, t, sub, extra) { return '<div class="qc-mcard"><strong>' + t + '</strong><span>' + sub + '</span>' + (extra || '') + '<button type="button" class="btn btn-line" data-m="' + k + '">Start</button></div>'; };
    var w = mine(q.wrong).length, m = mine(q.bm).length;
    box.innerHTML = '<h2 class="qc-h3">Quiz modes</h2><div class="qc-mgrid">' +
      card('quick', 'Quick quiz', '5 random questions, answers as you go.') +
      card('service', 'Service quiz', '10 questions on one service.', '<select data-ms aria-label="Service">' + sopt + '</select>') +
      card('domain', 'Domain quiz', '20 questions from one exam domain.', '<select data-md aria-label="Domain">' + dopt + '</select>') +
      card('scenario', 'Scenario quiz', '10 business scenarios.') +
      card('random', 'Random quiz', '20 questions from every domain.') +
      card('weak', 'Weak-area quiz', '15 questions from your two weakest domains.') +
      card('wrong', 'Incorrect-answer revision', w ? w + ' to retry.' : 'None yet: questions you miss land here.') +
      card('bookmarks', 'Bookmarked questions', m ? m + ' saved.' : 'Bookmark questions during a quiz.') +
      card('daily', 'Daily challenge', '10 questions, the same for everyone today.') +
      card('timed', 'Timed quiz', '20 questions against the clock, answers at the end.') +
      card('diagnostic', 'Diagnostic test', '20 questions weighted like the exam, to find where to start.') +
      (cfg.mock ? card('mock', 'Mini mock', cfg.mock.n + ' questions, ' + cfg.mock.minutes + ' minutes.') : '') + '</div>' +
      '<p class="qc-or">Or build your own quiz below.</p>';
  }
  root.addEventListener('click', function (e) {
    var b = e.target.closest('[data-m]'); if (!b || !cfg.modes) return;
    var k = b.getAttribute('data-m'), q = P.qc(), r;
    var pick = function (list, n) { return shuffle(list).slice(0, n).map(function (x) { return x.id; }); };
    EX = {};
    if (k === 'quick') return start(cfg.ctx, cfg.name + ': quick quiz', pick(BANK, 5), 'practice');
    if (k === 'service') { var s = root.querySelector('[data-ms]').value; return start(cfg.ctx, cfg.name + ': ' + (cfg.svcNames[s] || s), pick(BANK.filter(function (x) { return (x.svc || []).indexOf(s) > -1; }), 10), 'practice'); }
    if (k === 'domain') { var d = root.querySelector('[data-md]').value, dn = cfg.domains.filter(function (x) { return x[0] === d; })[0][1];
      return start(cfg.ctx, cfg.name + ': ' + dn, pick(BANK.filter(function (x) { return x.topic === dn; }), 20), 'practice'); }
    if (k === 'scenario') return start(cfg.ctx, cfg.name + ': scenarios', pick(BANK.filter(function (x) { return x.type === 'scenario'; }), 10), 'practice');
    if (k === 'random') return start(cfg.ctx, cfg.name + ': random quiz', pick(BANK, 20), 'practice');
    if (k === 'timed') return start(cfg.ctx, cfg.name + ': timed quiz', pick(BANK, 20), 'timed');
    if (k === 'weak') {
      var acc = {};
      q.h.filter(function (h) { return h.ctx === cfg.ctx; }).forEach(function (h) { Object.keys(h.top || {}).forEach(function (t) { acc[t] = acc[t] || [0, 0]; acc[t][0] += h.top[t][0]; acc[t][1] += h.top[t][1]; }); });
      var names = cfg.domains.map(function (x) { return x[1]; }).sort(function (a, b2) {
        var pa = acc[a] ? acc[a][0] / acc[a][1] : 0.5, pb = acc[b2] ? acc[b2][0] / acc[b2][1] : 0.5; return pa - pb; }).slice(0, 2);
      return start(cfg.ctx, cfg.name + ': weak areas (' + names.join(', ') + ')', pick(BANK.filter(function (x) { return names.indexOf(x.topic) > -1; }), 15), 'practice');
    }
    if (k === 'daily') { r = rng(cfg.ctx + '-daily-' + today()); return start(cfg.ctx, cfg.name + ': daily challenge ' + today(), shuffle(BANK, r).slice(0, 10).map(function (x) { return x.id; }), 'practice', r); }
    if (k === 'diagnostic') {
      var ids = [];
      cfg.domains.forEach(function (x) { ids = ids.concat(pick(BANK.filter(function (y) { return y.topic === x[1]; }), Math.max(1, Math.round(20 * x[2] / 100)))); });
      return start(cfg.ctx, cfg.name + ': diagnostic test', shuffle(ids), 'timed', null, 40 * 60);
    }
    go(k);
  });
  form.querySelector('.qc-extra').addEventListener('click', function (e) {
    var x = e.target.closest('[data-x]'); if (!x) return;
    go(x.getAttribute('data-x'));
  });
  function route() {
    var h = location.hash.replace('#', '');
    if (cfg.modes && !route.done) {
      route.done = 1;
      var sp = new URLSearchParams(location.search);
      if (sp.get('svc')) { EX.svc = sp.get('svc'); var ms = root.querySelector('[data-ms]'); if (ms) ms.value = EX.svc; avail(); }
      if (sp.get('dom')) { var dd = cfg.domains.filter(function (x) { return x[0] === sp.get('dom'); })[0]; var ts = form.querySelector('select[name=topic]');
        if (dd && ts) { ts.value = dd[1]; avail(); } var md = root.querySelector('[data-md]'); if (md && dd) md.value = dd[0]; }
      if (sp.get('mode') === 'diagnostic') { var db = root.querySelector('[data-m=diagnostic]'); if (db) db.closest('.qc-mcard').classList.add('is-hi'); }
    }
    if (!route.back) { route.back = 1; if (comeBack()) return; }
    if (/^resume-/.test(h)) go('resume', h.slice(7));
    else if (/^similar-/.test(h)) go('similar', decodeURIComponent(h.slice(8)));
    else if (['daily', 'weekly', 'wrong', 'bookmarks'].indexOf(h) > -1 || (h === 'mock' && cfg.mock)) go(h);
  }
  function go(kind, ctx) {
    var q = P.qc();
    if (kind === 'resume') {
      var s = q.cur[ctx || cfg.ctx];
      if (s && s.ids.every(function (id) { return BY[id]; })) { S = s; S.ctxKey = ctx || cfg.ctx; show(); }
      return;
    }
    // an unfinished daily quiz or weekly challenge from the same day or week carries on where it stopped
    var open = q.cur[kind];
    if ((kind === 'daily' || kind === 'weekly') && open && open.name.indexOf(kind === 'daily' ? today() : monday()) > -1 &&
        open.ids.every(function (id) { return BY[id]; })) { S = open; S.ctxKey = kind; show(); return; }
    if (kind === 'daily') {
      var r = rng('daily-' + today()), byTech = {};
      shuffle(BANK, r).forEach(function (x) { (byTech[x.tech] = byTech[x.tech] || []).push(x.id); });
      var techs = shuffle(Object.keys(byTech).sort(), r), ids = [];
      for (var i = 0; ids.length < 10 && i < 50; i++) techs.forEach(function (t) { if (ids.length < 10 && byTech[t][i]) ids.push(byTech[t][i]); });
      return start('daily', 'Daily quiz ' + today(), ids, 'practice', r);
    }
    if (kind === 'weekly') {
      var r2 = rng('week-' + monday());
      var ids2 = shuffle(BANK.filter(function (x) { return x.level !== 'Beginner'; }), r2).slice(0, 20).map(function (x) { return x.id; });
      return start('weekly', 'Weekly challenge, week of ' + monday(), ids2, 'timed', r2);
    }
    if (kind === 'mock') return start(cfg.ctx, cfg.name + ' mock exam', shuffle(BANK).slice(0, cfg.mock.n).map(function (x) { return x.id; }), 'timed', null, cfg.mock.minutes * 60);
    if (kind === 'wrong') return start(cfg.ctx, cfg.name + ': retry wrong answers', shuffle(mine(q.wrong)).slice(0, 50), 'practice');
    if (kind === 'bookmarks') return start(cfg.ctx, cfg.name + ': bookmarked questions', shuffle(mine(q.bm)).slice(0, 50), 'practice');
    if (kind === 'similar') {             // up to 10 questions on the same topic or AWS service; kept apart from an unfinished quiz
      var b = BY[ctx]; if (!b) return;
      var near = function (x) { return x.id !== b.id && x.tech === b.tech && (x.topic === b.topic || (b.svc && x.svc && x.svc.some(function (s) { return b.svc.indexOf(s) > -1; }))); };
      var pool = BANK.filter(near);
      if (pool.length < 3) pool = BANK.filter(function (x) { return x.id !== b.id && x.tech === b.tech; });
      return start('similar', 'Similar to: ' + b.topic, [b.id].concat(shuffle(pool).slice(0, 9).map(function (x) { return x.id; })), 'practice');
    }
  }

  // ------------------------------------------------------------------ running a quiz
  function start(ctx, name, ids, mode, r, limit) {
    if (!ids.length) return;
    var ord = {};
    ids.forEach(function (id) {
      var q = BY[id], idx = q.o.map(function (_, i) { return i; });
      ord[id] = q.type === 'tf' ? idx : shuffle(idx, r);
    });
    var lim = mode === 'timed' ? (limit || ids.reduce(function (s, id) { return s + (BY[id].secs || 60); }, 0)) : 0;
    S = { ctxKey: ctx, ctx: ctx === 'daily' || ctx === 'weekly' ? ctx : cfg.ctx, name: name, ids: ids, ord: ord, ans: {}, chk: {},
          mode: mode, i: 0, el: 0, lim: lim, ts: Date.now() };
    persist(); show();
    try { P.event && P.event('quiz-centre-start'); } catch (e) {}
  }
  function persist() {
    var copy = {}; for (var k in S) if (k !== 'ctxKey') copy[k] = S[k];
    copy.ts = Date.now();
    P.qcUpdate(function (q) { q.cur[S.ctxKey] = copy; });
  }
  var tick0 = 0;
  function startClock() {
    stopClock(); tick0 = Date.now();
    timer = setInterval(function () {
      var now = Date.now(); S.el += (now - tick0) / 1000; tick0 = now;
      var c = run.querySelector('.qc-clock');
      if (c) c.textContent = S.lim ? clock(S.lim - S.el) + ' left' : clock(S.el);
      if (S.lim && S.el >= S.lim) { stopClock(); finish(true); }
      else if (Math.round(S.el) % 10 === 0) persist();
    }, 1000);
  }
  function stopClock() { if (timer) { clearInterval(timer); timer = null; } }
  function show() {
    form.hidden = true; res.hidden = true; histBox.hidden = true; run.hidden = false;
    if (history.replaceState && location.hash) history.replaceState(null, '', location.pathname);
    render(); startClock();
    root.scrollIntoView({ block: 'start' });
  }
  function render() {
    var id = S.ids[S.i], q = BY[id], ord = S.ord[id], multi = q.type === 'multi', checked = !!S.chk[id], mine = S.ans[id] || [];
    var practice = S.mode === 'practice', bm = !!P.qc().bm[id];
    var opts = ord.map(function (oi) {
      var cls = 'qc-opt' + (q.mono ? ' qc-mono' : '');
      if (checked) cls += q.a.indexOf(oi) > -1 ? ' is-right' : mine.indexOf(oi) > -1 ? ' is-wrong' : '';
      return '<label class="' + cls + '"><input type="' + (multi ? 'checkbox' : 'radio') + '" name="qc-o" value="' + oi + '"' +
        (mine.indexOf(oi) > -1 ? ' checked' : '') + (checked ? ' disabled' : '') + '><span>' + esc(q.o[oi]) + '</span></label>';
    }).join('');
    var answered = Object.keys(S.ans).length;
    var dots = S.ids.map(function (x, k) {
      var c = 'qc-dot' + (k === S.i ? ' is-on' : '') + (S.ans[x] ? ' is-done' : '') + ((S.flag || {})[x] ? ' is-flag' : '') +
        (practice && S.chk[x] ? (same(S.ans[x], BY[x].a) ? ' is-right' : ' is-wrong') : '');
      return '<button type="button" class="' + c + '" data-go="' + k + '" aria-label="Question ' + (k + 1) + (S.ans[x] ? ', answered' : '') + '">' + (k + 1) + '</button>';
    }).join('');
    var fb = '';
    if (checked) {
      var ok = same(mine, q.a);
      fb = '<div class="qc-fb ' + (ok ? 'is-right' : 'is-wrong') + '" role="status"><strong>' + (ok ? 'Correct.' : 'Not quite.') + '</strong> ' +
        (ok ? '' : 'Answer: ' + q.a.map(function (a) { return esc(q.o[a]); }).join('; ') + '. ') + q.x + acts(q, id, true) + '</div>';
    }
    var last = S.i === S.ids.length - 1;
    var main = practice && !checked
      ? '<button type="button" class="btn btn-rust" data-act="check"' + (mine.length ? '' : ' disabled') + '>Check answer</button>'
      : (last ? '<button type="button" class="btn btn-rust" data-act="finish">' + (practice ? 'See results' : 'Submit test') + '</button>'
              : '<button type="button" class="btn btn-rust" data-act="next">Next question</button>');
    run.innerHTML =
      '<div class="qc-bar"><span><strong>' + esc(S.name) + '</strong> · ' + (practice ? 'Practice' : 'Timed test') + '</span>' +
      '<span class="qc-clock" aria-live="off">' + (S.lim ? clock(S.lim - S.el) + ' left' : clock(S.el)) + '</span></div>' +
      '<div class="qc-prog"><span style="width:' + Math.round(100 * answered / S.ids.length) + '%"></span></div>' +
      '<div class="qc-q" data-id="' + esc(id) + '"><div class="qc-meta"><span>Question ' + (S.i + 1) + ' of ' + S.ids.length + '</span>' +
      '<span class="chip">' + esc(cfg.techs[q.tech] || q.tech) + '</span><span class="chip">' + esc(q.topic) + '</span><span class="chip">' + esc(q.level) + '</span>' +
      '<span class="chip">' + esc(cfg.types[q.type] || q.type) + '</span>' +
      '<button type="button" class="qc-bm' + (bm ? ' is-on' : '') + '" data-act="bm" aria-pressed="' + bm + '">' + (bm ? '★ Bookmarked' : '☆ Bookmark') + '</button>' +
      '<button type="button" class="qc-bm qc-flag' + ((S.flag || {})[id] ? ' is-on' : '') + '" data-act="flag" aria-pressed="' + !!(S.flag || {})[id] + '">' + ((S.flag || {})[id] ? '⚑ Marked for review' : '⚐ Mark for review') + '</button></div>' +
      '<h2 class="qc-text" id="qc-text" tabindex="-1">' + q.q + '</h2>' +
      (q.code ? '<pre class="qc-code"><code>' + esc(q.code) + '</code></pre>' : '') +
      (multi ? '<p class="qc-hint">' + (cfg.cert || q.tech === 'aws' ? 'Choose ' + q.a.length + '.' : 'Select all that apply.') + '</p>' : '') +
      '<fieldset class="qc-opts" aria-labelledby="qc-text">' + opts + '</fieldset>' + fb +
      '<div class="qc-nav"><button type="button" class="btn btn-line" data-act="prev"' + (S.i ? '' : ' disabled') + '>Previous</button>' + main +
      (!last && !practice ? '<button type="button" class="btn btn-line" data-act="finish">Submit now</button>' : '') + '</div></div>' +
      '<details class="qc-map"><summary>All questions (' + answered + ' of ' + S.ids.length + ' answered)</summary><div class="qc-dots">' + dots + '</div>' +
      '<button type="button" class="qc-quit" data-act="quit">Save and exit</button></details>';
  }
  run.addEventListener('change', function (e) {
    if (e.target.name !== 'qc-o') return;
    var id = S.ids[S.i];
    var need = BY[id].type === 'multi' && (cfg.cert || BY[id].tech === 'aws') ? BY[id].a.length : 0;
    if (need && e.target.checked && run.querySelectorAll('input[name=qc-o]:checked').length > need) {
      e.target.checked = false;
      var h = run.querySelector('.qc-hint'); if (h) h.textContent = 'Choose ' + need + '. Clear one answer before you pick another.';
    }
    S.ans[id] = Array.prototype.map.call(run.querySelectorAll('input[name=qc-o]:checked'), function (i) { return +i.value; });
    if (!S.ans[id].length) delete S.ans[id];
    persist();
    var c = run.querySelector('[data-act=check]'); if (c) c.disabled = !S.ans[id];
    var p = run.querySelector('.qc-prog span'); if (p) p.style.width = Math.round(100 * Object.keys(S.ans).length / S.ids.length) + '%';
  });
  run.addEventListener('click', function (e) {
    var g = e.target.closest('[data-go]');
    if (g) { S.i = +g.getAttribute('data-go'); render(); focusQ(); return; }
    var a = e.target.closest('[data-act]'); if (!a) return;
    var act = a.getAttribute('data-act'), id = S.ids[S.i];
    if (act === 'check') { S.chk[id] = 1; persist(); render(); var f = run.querySelector('.qc-fb'); if (f) f.focus && f.setAttribute('tabindex', '-1'); }
    else if (act === 'next') { S.i++; persist(); render(); focusQ(); }
    else if (act === 'prev') { S.i--; persist(); render(); focusQ(); }
    else if (act === 'flag') { S.flag = S.flag || {}; if (S.flag[id]) delete S.flag[id]; else S.flag[id] = 1; persist(); render(); }
    else if (act === 'bm') { P.qcUpdate(function (q) { if (q.bm[id]) delete q.bm[id]; else q.bm[id] = Date.now(); }); render(); }
    else if (act === 'finish') {
      var left = S.ids.length - Object.keys(S.ans).length, fl = Object.keys(S.flag || {}).length;
      if ((left || fl) && !confirm((left ? left + ' question' + (left === 1 ? ' is' : 's are') + ' unanswered and will count as wrong. ' : '') +
          (fl ? fl + ' question' + (fl === 1 ? ' is' : 's are') + ' marked for review. ' : '') + 'Submit anyway?')) return;
      finish(false);
    }
    else if (act === 'quit') { persist(); stopClock(); run.hidden = true; form.hidden = false; setupExtras(); showHistory(); }
  });
  function focusQ() { var t = document.getElementById('qc-text'); if (t) t.focus(); }
  // under an explanation: the lesson, the wider topic, similar questions (new tab) and a bookmark (tools/topic_links.py)
  function acts(q, id, bmBtn) {
    var a = [];
    if (q.art) a.push('<a class="qc-act" data-keep href="' + q.art.u + '">Read detailed explanation<small>' + esc(q.art.t) + '</small></a>');
    if (q.rev) a.push('<a class="qc-act" data-keep href="' + q.rev.u + '">Revise this concept<small>' + esc(q.rev.t) + '</small></a>');
    a.push('<a class="qc-act" href="' + (q.sim || location.pathname.replace(/^\//, '') + '#similar-' + encodeURIComponent(id)) +
      '" target="_blank" rel="noopener">Practice similar questions<small>Opens in a new tab</small></a>');
    if (bmBtn) { var on = !!P.qc().bm[id];
      a.push('<button type="button" class="qc-act" data-act="bm" aria-pressed="' + on + '">' + (on ? 'Bookmarked' : 'Bookmark this question') + '<small>' + (on ? 'Saved in My learning' : 'Find it in My learning') + '</small></button>'); }
    return '<div class="qc-acts">' + a.join('') + '</div>';
  }
  // leaving for a lesson keeps the quiz: it is saved, and coming back to this page opens the same question
  var BACK = 'mt_qc_back';
  root.addEventListener('click', function (e) {
    var l = e.target.closest('a[data-keep]'); if (!l || !S) return;
    persist();
    try { sessionStorage.setItem(BACK, JSON.stringify({ p: location.pathname, k: S.ctxKey, t: Date.now() })); } catch (x) {}
  });
  function comeBack() {
    var b; try { b = JSON.parse(sessionStorage.getItem(BACK) || 'null'); sessionStorage.removeItem(BACK); } catch (x) {}
    if (b && b.p === location.pathname && Date.now() - b.t < 6 * 3600e3) { go('resume', b.k); return true; }
    return false;
  }
  window.addEventListener('pageshow', function (e) { if (e.persisted) { try { sessionStorage.removeItem(BACK); } catch (x) {} } });

  // ------------------------------------------------------------------ results
  function finish(timeUp) {
    stopClock();
    var ok = 0, top = {}, wrongIds = [], prev = null;
    S.ids.forEach(function (id) {
      var q = BY[id], good = same(S.ans[id], q.a);
      if (good) ok++; else wrongIds.push(id);
      var t = (S.ctx === 'mixed' || S.ctx === 'daily' || S.ctx === 'weekly' ? (cfg.techs[q.tech] || q.tech) + ': ' : '') + q.topic;
      top[t] = top[t] || [0, 0, q.tech]; top[t][1]++; if (good) top[t][0]++;
    });
    var all = P.qc().h.filter(function (h) { return h.ctx === S.ctx; });
    prev = all[all.length - 1] || null;
    var rec = { ctx: S.ctx, name: S.name, ts: Date.now(), n: S.ids.length, ok: ok, sec: Math.round(S.el), mode: S.mode,
                top: {}, techs: {} };
    Object.keys(top).forEach(function (t) { rec.top[t] = [top[t][0], top[t][1]]; });
    S.ids.forEach(function (id) { var q = BY[id], k = q.tech, g = same(S.ans[id], q.a); rec.techs[k] = rec.techs[k] || [0, 0]; rec.techs[k][1]++; if (g) rec.techs[k][0]++; });
    var key = S.ctxKey, ctx = S.ctx;
    P.qcUpdate(function (q) {
      q.h.push(rec); if (q.h.length > 200) q.h = q.h.slice(-200);
      delete q.cur[key];
      S.ids.forEach(function (id) { if (same(S.ans[id], BY[id].a)) delete q.wrong[id]; else q.wrong[id] = Date.now(); });
      if (ctx === 'daily') q.daily[today()] = [ok, S.ids.length];
      if (ctx === 'weekly') q.week[monday()] = [ok, S.ids.length];
    });
    if (cfg.certSlug && P.certDomains) P.certDomains(cfg.certSlug, rec.top);   // feeds the readiness estimate
    try { P.event && P.event('quiz-centre-finish'); } catch (e) {}
    var pct = Math.round(100 * ok / S.ids.length);
    var cmp = prev ? (function () {
      var d = pct - Math.round(100 * prev.ok / prev.n);
      return '<p class="qc-cmp">' + (d > 0 ? 'Up ' + d + ' points' : d < 0 ? 'Down ' + (-d) + ' points' : 'Same score') +
        ' on your last ' + esc(ctx === 'daily' ? 'daily quiz' : ctx === 'weekly' ? 'weekly challenge' : cfg.name + ' quiz') +
        ' (' + Math.round(100 * prev.ok / prev.n) + '%, ' + ago(prev.ts) + ').</p>';
    })() : '<p class="qc-cmp">Your first attempt here: take another later to see your trend.</p>';
    var rows = Object.keys(top).sort(function (a, b) { return top[a][0] / top[a][1] - top[b][0] / top[b][1]; }).map(function (t) {
      var p = Math.round(100 * top[t][0] / top[t][1]);
      return '<li class="' + (p < 60 ? 'is-weak' : '') + '"><span>' + esc(t) + '</span><span class="dash-track" aria-hidden="true"><span style="width:' + p + '%"></span></span><strong>' +
        top[t][0] + '/' + top[t][1] + '</strong></li>';
    }).join('');
    var weak = Object.keys(top).filter(function (t) { return top[t][0] / top[t][1] < 0.6; });
    var reads = {}, readList = [];
    wrongIds.forEach(function (id) { var a = BY[id].art; if (a && !reads[a.u]) { reads[a.u] = 1; readList.push(a); } });
    var review = S.ids.map(function (id, k) {
      var q = BY[id], mine = S.ans[id] || [], good = same(mine, q.a);
      return '<details class="qc-rev ' + (good ? 'is-right' : 'is-wrong') + '"' + (good ? '' : ' open') + '><summary><span class="qc-mark">' + (good ? '✓' : '✗') + '</span> ' +
        (k + 1) + '. ' + q.q.replace(/<[^>]+>/g, '') + '</summary>' +
        (q.code ? '<pre class="qc-code"><code>' + esc(q.code) + '</code></pre>' : '') +
        '<p><strong>Your answer:</strong> ' + (mine.length ? mine.map(function (a) { return esc(q.o[a]); }).join('; ') : 'not answered') + '</p>' +
        (good ? '' : '<p><strong>Correct answer:</strong> ' + q.a.map(function (a) { return esc(q.o[a]); }).join('; ') + '</p>') +
        '<p>' + q.x + '</p>' + acts(q, id, false) +
        '<p class="qc-revmeta">' + esc(q.topic) + ' · ' + esc(q.level) + ' · ' + esc(cfg.types[q.type] || q.type) + ' · id ' + esc(q.id) + '</p></details>';
    }).join('');
    run.hidden = true; res.hidden = false;
    res.innerHTML = '<div class="qc-score"><div><span class="kicker">' + (timeUp ? 'Time is up' : 'Your result') + '</span>' +
      '<p class="qc-big display">' + pct + '%</p><p>' + ok + ' of ' + S.ids.length + ' correct · ' + dur(S.el) + ' · ' + (S.mode === 'timed' ? 'timed test' : 'practice') + '</p>' + cmp + '</div>' +
      '<div class="qc-actions">' + (wrongIds.length ? '<button type="button" class="btn btn-rust" data-r="retry">Retry the ' + wrongIds.length + ' you missed</button>' : '') +
      '<button type="button" class="btn btn-line" data-r="new">New quiz</button></div></div>' +
      '<section class="qc-sec"><h2 class="qc-h3">By topic</h2><ul class="qc-tops">' + rows + '</ul>' +
      (weak.length ? '<p class="qc-weak"><strong>Weak areas:</strong> ' + weak.map(esc).join(', ') + '.</p>' : '<p class="qc-weak">No weak topics in this quiz.</p>') + '</section>' +
      (readList.length ? '<section class="qc-sec"><h2 class="qc-h3">Recommended reading</h2><ul class="qc-rel">' +
        readList.slice(0, 8).map(function (a) { return '<li><a href="' + a.u + '">' + esc(a.t) + '</a></li>'; }).join('') + '</ul></section>' : '') +
      '<section class="qc-sec"><h2 class="qc-h3">Answers and explanations</h2>' + review + '</section>';
    try { document.dispatchEvent(new CustomEvent('mt:quiz-result', { detail: { el: res } })); } catch (e) {}   // MiResumeBuilder banner
    res.querySelector('.qc-big').focus && res.querySelector('.qc-big').setAttribute('tabindex', '-1');
    res.querySelector('.qc-big').focus();
    res.onclick = function (e) {
      var b = e.target.closest('[data-r]'); if (!b) return;
      if (b.getAttribute('data-r') === 'retry') start(S.ctx === 'daily' || S.ctx === 'weekly' ? cfg.ctx : S.ctx, S.name.replace(/: retry.*$/, '') + ': retry wrong answers', shuffle(wrongIds), 'practice');
      else { res.hidden = true; form.hidden = false; setupExtras(); showHistory(); root.scrollIntoView({ block: 'start' }); }
    };
    paintCards(); showHistory(true);
  }
  function showHistory(keepHidden) {
    var hs = P.qc().h.filter(function (h) { return h.ctx === cfg.ctx || (cfg.ctx === 'mixed' && (h.ctx === 'daily' || h.ctx === 'weekly')); }).slice(-8).reverse();
    if (!hs.length) return;
    histBox.innerHTML = '<h2 class="qc-h3">Your attempts</h2>' + histTable(hs);
    histBox.hidden = false;
  }
})();
'''

QUIZC_CSS = r'''
/* quiz centre */
.qcp .qc { scroll-margin-top: 84px; margin: 28px 0 8px; background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); box-shadow: var(--shadow); padding: 26px 28px; }
.qc-loading { color: var(--muted); margin: 0; }
.qc-setup fieldset { border: 0; padding: 0; margin: 0 0 18px; }
.qc-setup legend, .qc-field > span { display: block; font-weight: 700; font-size: 12.5px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); margin-bottom: 8px; }
.qc-pills { display: flex; flex-wrap: wrap; gap: 8px; }
.qc-pill { position: relative; cursor: pointer; }
.qc-pill input { position: absolute; opacity: 0; inset: 0; margin: 0; cursor: pointer; }
.qc-pill span { display: inline-block; padding: 9px 16px; border-radius: 999px; border: 1.5px solid var(--line); background: var(--cream); font-weight: 700; font-size: 14px; }
.qc-pill input:checked + span { background: var(--rust); border-color: var(--rust); color: #fff; }
.qc-pill input:focus-visible + span { outline: 2px solid var(--rust); outline-offset: 2px; }
.qc-pill.is-off span { opacity: .45; cursor: not-allowed; }
.qc-modes { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
.qc-mode span { display: block; border-radius: 16px; padding: 12px 16px; height: 100%; box-sizing: border-box; }
.qc-mode strong { display: block; font-size: 15px; }
.qc-mode small { display: block; font-weight: 400; font-size: 13.5px; line-height: 1.4; margin-top: 2px; }
.qc-row { margin: 0 0 18px; }
.qc-field select { font: inherit; font-size: 15px; padding: 10px 12px; border-radius: 12px; border: 1.5px solid var(--line); background: var(--cream); color: var(--ink); width: 100%; max-width: 380px; box-sizing: border-box; }
.qc-avail { color: var(--muted); font-size: 15px; margin: 0 0 14px; }
.qc-actions { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.qc-actions .btn { border: 0; cursor: pointer; font-family: inherit; }
.qc-actions .btn-line, .qc-nav .btn-line { background: transparent; }
.qc-or { margin: 20px 0 10px; font-weight: 700; font-size: 12.5px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
.qc-bar { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; font-size: 15px; color: var(--muted); }
.qc-clock { font-variant-numeric: tabular-nums; font-weight: 700; color: var(--ink); }
.qc-prog { height: 6px; background: var(--sand); border-radius: 999px; margin: 10px 0 20px; overflow: hidden; }
.qc-prog span { display: block; height: 100%; background: var(--rust); border-radius: 999px; transition: width .2s ease; }
.qc-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px; font-size: 14px; color: var(--muted); }
.qc-meta > span:first-child { font-weight: 700; color: var(--ink); margin-right: 4px; }
.qc-bm { margin-left: auto; background: none; border: 1.5px solid var(--line); border-radius: 999px; padding: 5px 12px; font: 700 12.5px var(--sans); color: var(--ink); cursor: pointer; }
.qc-bm.is-on { border-color: var(--rust); color: var(--rust); }
.qc-text { font-family: var(--serif); font-size: clamp(21px, 2vw, 25px); line-height: 1.3; margin: 14px 0 12px; outline: none; }
.qc-text code, .qc-fb code, .qc-rev code { font-size: .86em; background: var(--sand); padding: 1px 6px; border-radius: 6px; }
.qc-code { background: var(--coffee); color: #fcf8f1; border-radius: 14px; padding: 16px 18px; overflow-x: auto; font: 500 14px/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; margin: 0 0 14px; }
.qc-code code { background: none; padding: 0; color: inherit; }
.qc-hint { margin: 0 0 8px; font-size: 14px; color: var(--muted); }
.qc-opts { border: 0; margin: 0; padding: 0; display: grid; gap: 8px; }
.qc-opt { display: flex; gap: 12px; align-items: flex-start; padding: 12px 16px; border: 1.5px solid var(--line); border-radius: 14px; background: var(--cream); cursor: pointer; }
.qc-opt:hover { border-color: var(--rust); }
.qc-opt input { margin-top: 5px; accent-color: var(--rust); }
.qc-opt.qc-mono span { font: 500 14.5px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; white-space: pre-wrap; }
.qc-opt.is-right { border-color: var(--olive); background: #eef0e1; }
.qc-opt.is-wrong { border-color: var(--rust); background: #f6e1d5; }
.qc-fb { margin: 14px 0 0; padding: 14px 16px; border-radius: 14px; border-left: 4px solid var(--olive); background: #eef0e1; font-size: 16px; }
.qc-fb.is-wrong { border-left-color: var(--rust); background: #f6e1d5; }
.qc-art { display: block; margin-top: 6px; font-weight: 700; color: var(--rust); }
.qc-acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.qc-act { display: inline-flex; flex-direction: column; gap: 2px; padding: 8px 14px; border: 1.5px solid var(--line); border-radius: 12px; background: var(--paper);
  color: var(--rust); font: 700 14px var(--sans); text-decoration: none; text-align: left; cursor: pointer; min-height: 44px; justify-content: center; }
.qc-act small { font-weight: 500; font-size: 12px; color: var(--muted, var(--ink)); opacity: .85; }
.qc-act:hover, .qc-act:focus-visible { border-color: var(--rust); }
.qc-act[aria-pressed="true"] { background: var(--sand); }
.qc-nav { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.qc-nav .btn { border: 0; cursor: pointer; font-family: inherit; }
.qc-nav .btn[disabled] { opacity: .45; cursor: not-allowed; transform: none; }
.qc-map { margin-top: 18px; border-top: 1px solid var(--line); padding-top: 12px; }
.qc-map summary { cursor: pointer; font-weight: 700; font-size: 14px; color: var(--muted); }
.qc-dots { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0; }
.qc-dot { width: 36px; height: 36px; border-radius: 10px; border: 1.5px solid var(--line); background: var(--cream); font: 700 13px var(--sans); color: var(--ink); cursor: pointer; }
.qc-dot.is-done { background: var(--sand); }
.qc-dot.is-on { border-color: var(--ink); }
.qc-dot.is-right { background: #eef0e1; border-color: var(--olive); }
.qc-dot.is-wrong { background: #f6e1d5; border-color: var(--rust); }
.qc-quit { background: none; border: 0; padding: 0; font: 700 14px var(--sans); color: var(--rust); cursor: pointer; text-decoration: underline; }
.qc-score { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 16px; }
.qc-big { font-size: 64px; line-height: 1; margin: 6px 0; outline: none; }
.qc-score p { margin: 4px 0; }
.qc-cmp { color: var(--muted); font-size: 15px; }
.qc-sec { margin: 34px 0 0; }
.qc-h3 { font-family: var(--serif); font-size: 24px; margin: 0 0 12px; }
.qc-tops { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.qc-tops li { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(80px, 1fr) auto; gap: 12px; align-items: center; font-size: 15px; }
.qc-tops li.is-weak span:first-child { color: var(--rust); font-weight: 700; }
.qc-weak { margin: 12px 0 0; }
.qc-rel { margin: 0; padding-left: 20px; display: grid; gap: 6px; }
.qc-rel a { font-weight: 700; }
.qc-rev { border: 1px solid var(--line); border-radius: 14px; padding: 12px 16px; margin: 0 0 8px; background: var(--paper); }
.qc-rev summary { cursor: pointer; font-weight: 700; }
.qc-rev.is-wrong .qc-mark { color: var(--rust); }
.qc-rev.is-right .qc-mark { color: var(--olive); }
.qc-revmeta { font-size: 13px; color: var(--muted); }
.qc-table { width: 100%; border-collapse: collapse; font-size: 15px; }
.qc-table th, .qc-table td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); }
.qc-table th { font-size: 12px; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.qc-history { margin-top: 26px; }
.qc-topics { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; }
.qc-topics li { background: var(--paper); border: 1px solid var(--line); border-radius: 14px; padding: 12px 16px; display: flex; justify-content: space-between; gap: 10px; }
.qc-topics span { color: var(--muted); font-size: 14px; white-space: nowrap; }
.qc-today { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; margin: 20px 0 0; }
.qc-card .rm-cardprog em { font-style: normal; }
@media (max-width: 600px) {
  .qcp .qc { padding: 18px 16px; }
  .qc-bm { margin-left: 0; }
  .qc-tops li { grid-template-columns: 1fr auto; }
  .qc-tops .dash-track { display: none; }
  .qc-table th:nth-child(3), .qc-table td:nth-child(3), .qc-table th:nth-child(4), .qc-table td:nth-child(4) { display: none; }
}
'''
