"""Practice section (Phase 5): practice/ hub, the SQL quiz and the Spark cluster sizing calculator.

Called from build_site.py with its globals. Pages use <base href="/"> like the question bank.
PRACTICE_JS is appended to site.js and PRACTICE_CSS to site.css; quiz scores go through MT_P.quiz().
"""
import html, json, random, re, zlib
import build_pyref

HUB = 'practice/'
PY_HOME = 'practice/python/'
CALC = 'practice/spark-cluster-sizing/'

def quiz_url(quiz):
    return quiz.get('path') or f'practice/{quiz["slug"]}-quiz/'

def quiz_options(quiz, n, q):
    """(options, answer index). Shuffled with a fixed seed when quiz['shuffle'], so builds stay repeatable."""
    opts = list(enumerate(q['options']))
    if quiz.get('shuffle'):
        random.Random(zlib.crc32(f'{quiz["slug"]}:{n}'.encode())).shuffle(opts)
    return [o for _, o in opts], [i for i, _ in opts].index(q['answer'])

def esc(s):
    return html.escape(s, quote=True)

_PY_KW = ('False None True and as assert break class continue def del elif else except finally for from global if import in '
          'is lambda nonlocal not or pass raise return try while with yield print len range sorted sum max min list dict set '
          'tuple int str type super isinstance').split()
_PY_TOKEN = re.compile(r"(#[^\n]*)|('(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\")|(@\w+)|\b(" + '|'.join(_PY_KW) + r")\b")

def highlight_py(code):
    """Tiny build-time Python highlighter: comments, strings, decorators, keywords/builtins. Escapes the rest."""
    out, pos = [], 0
    for m in _PY_TOKEN.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        cls = 'c' if m.group(1) else 's' if m.group(2) else 'k'
        out.append(f'<span class="{cls}">{html.escape(m.group(0))}</span>')
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return ''.join(out)

def build(ns, quizzes, exercises=(), py_exercises=()):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, ORG, write, url = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['write'], ns['url']
    pages, search = [], []

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    def page_doc(title, desc, page, body, ld_obj, crumbs, extra=''):
        doc = head(title, desc, page=page, ld_html=ld(ld_obj) + ld(breadcrumb_ld(crumbs + [(title.split(' · ')[0], page)]))) + \
            f'\n<body data-track="interview">\n{header()}{body}{extra}\n{footer()}'
        write(page + 'index.html', finish(doc, page))

    base_crumbs = [('Home', ''), ('Practice', HUB)]
    py_crumbs = [('Home', ''), ('Python practice', PY_HOME)]          # Python practice pages: one home with its own tabs
    is_py = lambda qz: qz.get('about') == 'Python' and not qz.get('disclaimer')

    # ------------------------------------------------------------------------------------------- quizzes
    for quiz in quizzes:
        page = quiz_url(quiz)
        qs = quiz['questions']
        items = []
        for n, q in enumerate(qs, 1):
            options, answer = quiz_options(quiz, n, q)
            assert len(set(options)) == len(options), (quiz['slug'], n)
            mono = ' qz-mono' if q.get('mono') else ''
            opts = ''.join(
                f'<label class="qz-opt{mono}"><input type="radio" name="q{n}" value="{i}"><span>{esc(o)}</span></label>'
                for i, o in enumerate(options))
            verified = ('<p class="qz-ver">Answer checked by running the query in '
                        f'{"SQLite" if q.get("check", {}).get("engine") == "sqlite" else "DuckDB"}.</p>') if q.get('check') else ''
            dom = q.get('domain')
            items.append(
                f'<li class="qz-q" data-answer="{answer}"' + (f' data-domain="{esc(dom)}"' if dom else '') + '>'
                f'<fieldset><legend><span class="qz-n">Question {n} of {len(qs)}' + (f' · {esc(dom)}' if dom else '') + '</span>'
                f'<span class="qz-text">{q["q"]}</span></legend>' +
                (f'<div class="qa-code qz-code"><span class="qa-lang">Python</span><pre><code>{highlight_py(q["code"])}</code></pre></div>' if q.get('code') else '') +
                f'<div class="qz-opts">{opts}</div></fieldset>'
                f'<div class="qz-exp" hidden><p class="qz-verdict"></p><p>{q["explain"]}</p>{verified}</div></li>')
        cert = bool(quiz.get('disclaimer'))
        desc = (f'{quiz["title"]}: {len(qs)} original multiple-choice questions with explanations'
                f'{" and a score per topic" if cert else ""}. Free, no sign-up, your score stays in your browser.')
        more = quiz.get('more') or [('SQL Interview Questions Reference.html', 'SQL Interview Questions guide')]
        links = [f'<a href="{url(f)}">{t}</a>' for f, t in more]
        more_html = links[0] if len(links) == 1 else ', '.join(links[:-1]) + ' and ' + links[-1]
        disclaimer = f'<p class="qz-disclaimer" role="note">{quiz["disclaimer"]}</p>' if cert else ''
        if quiz.get('prep'):
            disclaimer += (f'<p class="qz-prepnote">Part of the <a href="{quiz["prep"]}">{quiz["title"].split(":")[0]} study plan</a>: '
                           'your score per domain feeds its readiness indicator.</p>')
        mins = quiz.get('minutes')
        mock = (f'<p class="qz-mock"><strong>Mock mode.</strong> Answer all {len(qs)} questions in {mins} minutes, about the pace of the real exam. '
                f'<button type="button" class="btn btn-line qz-timer" data-minutes="{mins}">Start a {mins}-minute timer</button></p>') if mins else ''
        body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap">
    {crumbs_html(py_crumbs if is_py(quiz) else base_crumbs)}
    <span class="kicker">{quiz.get('kicker', 'Quiz')} · {len(qs)} questions</span>
    <h1 class="display qa-title">{quiz['title']}</h1>
    <p class="lead qz-intro">{quiz['intro']}</p>
    {disclaimer}
    {mock}
    <form class="qz" data-quiz="{quiz['slug']}" data-total="{len(qs)}" novalidate>
      <ol class="qz-list">{''.join(items)}</ol>
      <div class="qz-bar"><span class="qz-progress" aria-live="polite">0 of {len(qs)} answered</span><span class="qz-clock" hidden></span>
        <button type="submit" class="btn btn-rust qz-submit">Check my answers</button></div>
      <div class="qz-result" hidden tabindex="-1"></div>
    </form>
    <noscript><p>The quiz needs JavaScript to mark your answers.</p></noscript>
    <p class="qa-guide">Revise the topics in the {more_html}{', or work through the <a href="questions/sql/">SQL question bank</a>' if quiz.get('about', 'SQL') == 'SQL' else ''}.</p>
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'Quiz', 'name': quiz['title'], 'description': desc,
                  'url': BASE_URL + page, 'inLanguage': 'en', 'educationalLevel': 'Intermediate', 'about': quiz.get('about', 'SQL'),
                  'author': ORG, 'publisher': ORG, 'isAccessibleForFree': True}
        page_doc(f'{quiz["title"]} · {SITE}', desc, page, body, ld_obj, py_crumbs if is_py(quiz) else base_crumbs)
        pages.append((page, quiz.get('source', 'tools/quiz_sql.py')))
        search.append(dict(title=quiz['title'], desc=f'Practice · {len(qs)} questions' + (' · unofficial' if cert else ''),
                           topics=quiz.get('topics', ['SQL', 'Quiz', 'Practice']), url=page, track='Practice', key='interview', q=1))

    # ------------------------------------------------------------------------------------------- calculator
    page = CALC
    desc = ('Size a Spark cluster from your data volume and target runtime: tasks, cores, memory, workers and '
            'executor settings for Databricks and YARN/EMR, with every formula shown.')
    body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap calc-wrap">
    {crumbs_html(base_crumbs)}
    <span class="kicker">Calculator</span>
    <h1 class="display qa-title">Spark cluster sizing calculator</h1>
    <p class="lead">A starting point, not a guarantee: it uses the rules of thumb from the
      <a href="{url('Spark Databricks Reference.html')}#cluster-sizing">Spark &amp; Databricks guide</a>. Run a sample, measure
      the real seconds per task in the Spark UI, then come back and refine.</p>
    <form class="calc" id="spark-calc" novalidate>
      <div class="calc-grid">
        <label class="calc-f"><span>Input data size</span>
          <span class="calc-row"><input type="number" name="size" value="100" min="0.1" step="any" inputmode="decimal" required>
          <select name="unit" aria-label="Unit"><option value="1">GB</option><option value="1024">TB</option></select></span></label>
        <label class="calc-f"><span>Seconds per task</span>
          <input type="number" name="secs" value="25" min="1" step="any" inputmode="decimal" required>
          <small>From a sample run: Spark UI → Stages → task duration. 20–40 s is common for Parquet.</small></label>
        <label class="calc-f"><span>Target runtime (minutes)</span>
          <input type="number" name="target" value="15" min="1" step="any" inputmode="decimal" required></label>
        <fieldset class="calc-f"><legend>Workload</legend>
          <label class="calc-radio"><input type="radio" name="work" value="4" checked> Simple: filters, light aggregations (4 GB per core)</label>
          <label class="calc-radio"><input type="radio" name="work" value="7"> Heavy: large joins, wide aggregations (6–8 GB per core)</label></fieldset>
        <label class="calc-f"><span>Instance family (AWS)</span>
          <select name="family"><option value="auto">Pick for me</option><option value="m">m: general purpose, 4 GB per vCPU</option>
          <option value="r">r: memory optimised, 8 GB per vCPU</option><option value="c">c: compute optimised, 2 GB per vCPU</option></select></label>
        <label class="calc-f"><span>Instance size</span>
          <select name="node"><option value="auto">Pick for me</option><option value="4">xlarge: 4 vCPU</option>
          <option value="8">2xlarge: 8 vCPU</option><option value="16">4xlarge: 16 vCPU</option></select></label>
      </div>
    </form>
    <div id="calc-out" class="calc-out" aria-live="polite"><noscript><p>The calculator needs JavaScript.</p></noscript></div>
    <section aria-labelledby="h-limits"><h2 id="h-limits">What this does not know</h2><ul>
      <li>File format: CSV is often 5–10× slower per task than Parquet, and gzip files cannot be split (one task per file).</li>
      <li>Skew: one huge key makes one task run far longer. Enable AQE skew join or salt the key; more cores will not help.</li>
      <li>Startup, shuffles and the driver do not speed up with more cores, so returns diminish as you add them.</li>
      <li>Streaming jobs: size for the peak input rate per trigger, not the total data volume.</li></ul></section>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': 'Spark cluster sizing calculator',
              'description': desc, 'url': BASE_URL + page, 'applicationCategory': 'DeveloperApplication',
              'operatingSystem': 'Any', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'INR'},
              'author': ORG, 'publisher': ORG}
    page_doc(f'Spark cluster sizing calculator · {SITE}', desc, page, body, ld_obj, base_crumbs)
    pages.append((page, 'tools/build_practice.py'))
    search.append(dict(title='Spark cluster sizing calculator', desc='Practice · tasks, cores, workers and executor settings',
                       topics=['Spark', 'Databricks', 'Sizing'], url=page, track='Practice', key='de'))

    # ------------------------------------------------------------------------------------------- SQL exercises
    if exercises:
        ex_pages, ex_search = build_exercises(ns, exercises, crumbs_html, finish, base_crumbs)
        pages += ex_pages
        search += ex_search

    if py_exercises:
        px_pages, px_search = build_py_exercises(ns, py_exercises, crumbs_html, finish, py_crumbs, highlight_py)
        pages += px_pages
        search += px_search

    # ------------------------------------------------------------------------------------------- hub
    def group(qz):
        return 'cert' if qz.get('disclaimer') else 'python' if qz.get('about') == 'Python' else 'sql'

    def quiz_card(qz, badge, cls, blurb):
        return (f'<a class="pr-card" href="{quiz_url(qz)}"><span class="lvl {cls}">{badge}</span><strong>{qz["title"].split(":")[0]}</strong>'
                f'<span>{blurb}</span>'
                f'<small data-quiz-best="{qz["slug"]}" data-total="{len(qz["questions"])}">Not taken yet</small></a>')

    def section(title, note, cards, tag='', id=''):
        tag_html = f' <small>{tag}</small>' if tag else ''
        return (f'<h2 class="pr-h2"' + (f' id="{id}"' if id else '') + f'>{title}{tag_html}</h2>' + (f'<p class="qa-note">{note}</p>' if note else '') +
                f'<div class="pr-cards">{cards}</div>')

    sql_cards = ''
    if exercises:
        sql_cards += (f'<a class="pr-card" href="{EX_HUB}"><span class="lvl lvl-4">Run SQL</span><strong>SQL exercises</strong>'
                      f'<span>{len(exercises)} problems you solve by writing a real query. It runs in your browser and is checked '
                      'against the expected result.</span>'
                      f'<small data-ex-solved data-total="{len(exercises)}">0 of {len(exercises)} solved</small></a>')
    sql_cards += ''.join(quiz_card(qz, 'Quiz', 'lvl-2', f'{len(qz["questions"])} questions with explanations. Answers to '
                                   '“what does this return” questions were checked by running them.')
                         for qz in quizzes if group(qz) == 'sql')
    sql_cards += ('<a class="pr-card" href="questions/sql/"><span class="lvl lvl-3">Question bank</span><strong>SQL interview questions</strong>'
                  '<span>Scenario, interview answer, explanation and tested SQL for each question. Mark them done as you go.</span>'
                  '<small>Progress saved in My learning</small></a>')
    bank = build_pyref.lib.questions()
    coding = sum(q['coding'] for q in bank)
    py_cards = (f'<a class="pr-card" href="python/practice/"><span class="lvl lvl-3">Question bank</span><strong>Python for data engineers: coding practice</strong>'
                f'<span>{len(bank)} questions by topic and level: {coding} coding exercises, find the bug, predict the output and pipeline design. '
                'Most code runs in your browser.</span><small>Progress saved in this browser</small></a>')
    if py_exercises:
        py_cards += (f'<a class="pr-card" href="{PYEX_HUB}"><span class="lvl lvl-4">Run Python</span><strong>Python exercises</strong>'
                     f'<span>{len(py_exercises)} problems, including data engineering tasks, where you write a function. '
                     'It runs in your browser and is checked against test cases.</span>'
                     f'<small data-ex-solved data-prefix="py:" data-total="{len(py_exercises)}">0 of {len(py_exercises)} solved</small></a>')
    py_cards += ''.join(quiz_card(qz, 'Practice set', 'lvl-2', f'{len(qz["questions"])} questions, mostly “what does this print”, '
                                 'each checked by running the code. Score per topic.')
                       for qz in quizzes if group(qz) == 'python')
    spark_cards = (f'<a class="pr-card" href="{CALC}"><span class="lvl lvl-1">Calculator</span><strong>Spark cluster sizing</strong>'
                   '<span>From data size and target runtime to cores, workers and executor settings for Databricks and YARN/EMR.</span>'
                   '<small>Formulas shown</small></a>')
    cert_cards = ''.join(quiz_card(qz, 'Unofficial', 'lvl-2', f'{len(qz["questions"])} scenario questions with explanations and a score per topic.')
                         for qz in quizzes if group(qz) == 'cert')
    qc_card = ('<a class="pr-card" href="quizzes/"><span class="lvl lvl-3">Quiz centre</span><strong>Build your own quiz</strong>'
               '<span>Pick a technology, topic, level and 10 to 50 questions. Practice or timed mode, a daily quiz and a weekly challenge.</span>'
               '<small>Results saved in My learning</small></a>')
    sections = section('Quizzes', '', qc_card) + section('SQL', '', sql_cards)
    if py_cards:
        sections += section('Python', f'All Python practice, with one set of tabs and a link back to the guides: <a href="{PY_HOME}">Python practice</a>.',
                            py_cards, id='python')
    sections += section('Spark', '', spark_cards)
    if cert_cards:
        sections += section('Certification practice', 'Original questions written by MiTechShots for revision. They are not real exam '
                            'questions, and MiTechShots is not affiliated with the exam providers.', cert_cards, 'Unofficial')
    desc = ('Free practice for data interviews: SQL and Python exercises that run in your browser, SQL and Python practice sets with explanations, '
            'a Spark cluster sizing calculator, an SQL question bank and unofficial certification practice.')
    body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap pr-wrap">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Practice</span>
    <h1 class="display qa-title">Practise what you read</h1>
    <p class="lead">Write real SQL, test your Python and work through sizing problems. Everything is free, needs no account
      and saves your scores in this browser; see them on <a href="my-learning.html">My learning</a>.</p>
    {sections}
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Practice', 'description': desc,
              'url': BASE_URL + HUB, 'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                  {'@type': 'ListItem', 'position': n + 1, 'url': BASE_URL + u} for n, u in
                  enumerate(([EX_HUB] if exercises else []) + ['python/practice/'] + ([PYEX_HUB] if py_exercises else []) + [quiz_url(q) for q in quizzes] + [CALC, 'questions/sql/'])]}}
    doc = head(f'Practice: quizzes and calculators · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Practice', HUB)]))) + \
        f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/build_practice.py'))

    # ------------------------------------------------------------------------------------------- Python practice home
    sets = {qz['slug']: qz for qz in quizzes if is_py(qz)}
    def step(href, badge, cls, title, blurb, prog):
        return (f'<li><a href="{href}"><span class="lvl {cls}">{badge}</span><strong>{title}</strong><span>{blurb}</span>{prog}</a></li>')
    def set_step(slug, badge, cls, blurb):
        qz = sets.get(slug)
        return step(quiz_url(qz), badge, cls, qz['title'].split(':')[0], blurb,
                    f'<small data-quiz-best="{slug}" data-total="{len(qz["questions"])}">Not taken yet</small>') if qz else ''
    route = (set_step('python-fundamentals', 'Start here', 'lvl-1', 'Predict what short programs print: types, strings, lists, dictionaries, loops and functions.')
             + set_step('python-oop-advanced', 'Next', 'lvl-2', 'Classes, generators, decorators, context managers and the surprises in mutable defaults and scope.')
             + (step(PYEX_HUB, 'Write code', 'lvl-4', 'Python exercises', f'{len(py_exercises)} problems where you write a function. It runs in your browser and is checked against tests.',
                     f'<small data-ex-solved data-prefix="py:" data-total="{len(py_exercises)}">0 of {len(py_exercises)} solved</small>') if py_exercises else '')
             + set_step('python-for-data-engineers', 'Data work', 'lvl-2', 'Files, JSON, dates, generators for large data and the habits of reliable pipelines.')
             + set_step('numpy-pandas', 'Data work', 'lvl-2', 'Arrays, DataFrames, joins, group by and the pandas results people get wrong.')
             + step('python/practice/', 'Question bank', 'lvl-3', 'Coding practice for data engineers',
                    f'{len(bank)} questions in {len({q["sec"] for q in bank})} topics: ETL, SCD, deduplication, APIs, testing and algorithms, from easy to expert.', '<small>Progress saved in this browser</small>')
             + step('quizzes/python/', 'Check yourself', 'lvl-3', 'Python quiz', 'Questions drawn from the whole Python bank, in practice or timed mode.', '<small>Results saved in My learning</small>'))
    desc = ('Python practice in one place: practice sets, exercises that run in your browser, a question bank for data engineers and a quiz, '
            'in the order to do them.')
    body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap pr-wrap">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Practice</span>
    <h1 class="display qa-title">Python practice</h1>
    <p class="lead">Everything to practise Python, in the order that works for most people. Free, no account; your scores stay in this browser.</p>
    <h2 class="pr-h2">A route through it</h2>
    <ol class="pr-route">{route}</ol>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Python practice', 'description': desc, 'url': BASE_URL + PY_HOME}
    page_doc(f'Python practice · {SITE}', desc, PY_HOME, body, ld_obj, [('Home', '')])
    pages.insert(1, (PY_HOME, 'tools/build_practice.py'))
    search.append(dict(title='Python practice', desc='Practice sets, exercises, question bank and quiz in one place',
                       topics=['Python', 'Practice'], url=PY_HOME, track='Practice', key='interview', q=1))
    return pages, search


PRACTICE_JS = r'''
/* practice: quizzes and the Spark sizing calculator */
(function () {
  var P = window.MT_P;

  // ---------------------------------------------------------------- quiz
  Array.prototype.forEach.call(document.querySelectorAll('form.qz'), function (form) {
    var slug = form.getAttribute('data-quiz'), total = +form.getAttribute('data-total');
    var items = form.querySelectorAll('.qz-q'), progress = form.querySelector('.qz-progress');
    var result = form.querySelector('.qz-result'), bar = form.querySelector('.qz-bar');
    function answered() { return form.querySelectorAll('input[type=radio]:checked').length; }
    function update() { progress.textContent = answered() + ' of ' + total + ' answered'; }
    form.addEventListener('change', update);
    function reset() {
      Array.prototype.forEach.call(items, function (li) {
        li.classList.remove('is-right', 'is-wrong');
        Array.prototype.forEach.call(li.querySelectorAll('input'), function (i) { i.checked = false; i.disabled = false; });
        Array.prototype.forEach.call(li.querySelectorAll('.qz-opt'), function (l) { l.classList.remove('qz-correct', 'qz-picked'); });
        li.querySelector('.qz-exp').hidden = true;
      });
      result.hidden = true; bar.style.display = ''; update();
      form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function domains() {
      var order = [], by = {};
      Array.prototype.forEach.call(items, function (li) {
        var d = li.getAttribute('data-domain');
        if (!d) return;
        if (!by[d]) { by[d] = { ok: 0, n: 0 }; order.push(d); }
        by[d].n++;
        if (li.classList.contains('is-right')) by[d].ok++;
      });
      if (!order.length) return '';
      return '<div class="qz-domains"><h2>Score by topic</h2>' + order.map(function (d) {
        var pct = Math.round(100 * by[d].ok / by[d].n);
        return '<div class="qz-dom"><span class="qz-dom-top"><strong>' + d + '</strong><small>' + by[d].ok + ' / ' + by[d].n +
          (pct < 60 ? ' · revise this' : '') + '</small></span><span class="dash-track" role="progressbar" aria-label="' + d +
          '" aria-valuemin="0" aria-valuemax="' + by[d].n + '" aria-valuenow="' + by[d].ok + '"><span style="width: ' + pct + '%"></span></span></div>';
      }).join('') + '</div>';
    }
    function byDomain() {
      var by = {};
      Array.prototype.forEach.call(items, function (li) {
        var d = li.getAttribute('data-domain');
        if (!d) return;
        if (!by[d]) by[d] = [0, 0];
        by[d][1]++;
        if (li.classList.contains('is-right')) by[d][0]++;
      });
      return by;
    }
    // optional mock timer: counts down, warns at the end, never submits for you
    var tbtn = document.querySelector('.qz-timer'), clock = form.querySelector('.qz-clock'), tick = null;
    function stopTimer() { if (tick) { clearInterval(tick); tick = null; } }
    if (tbtn && clock) tbtn.addEventListener('click', function () {
      var end = Date.now() + 60000 * +tbtn.getAttribute('data-minutes');
      stopTimer(); clock.hidden = false; clock.classList.remove('is-over');
      tbtn.textContent = 'Restart the timer';
      function show() {
        var left = Math.max(0, Math.round((end - Date.now()) / 1000));
        clock.textContent = left ? Math.floor(left / 60) + ':' + ('0' + left % 60).slice(-2) + ' left' : 'Time is up: check your answers';
        if (!left) { clock.classList.add('is-over'); stopTimer(); }
      }
      show(); tick = setInterval(show, 1000);
      form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    // mark the answers on the page; record=false replays a saved attempt without counting a new one
    function mark(record) {
      stopTimer();
      var score = 0, picks = [];
      Array.prototype.forEach.call(items, function (li) {
        var ans = li.getAttribute('data-answer'), picked = li.querySelector('input:checked'), opts = li.querySelectorAll('.qz-opt');
        var ok = !!picked && picked.value === ans;
        picks.push(picked ? +picked.value : -1);
        if (ok) score++;
        li.classList.add(ok ? 'is-right' : 'is-wrong');
        opts[+ans].classList.add('qz-correct');
        if (picked && !ok) picked.closest('.qz-opt').classList.add('qz-picked');
        Array.prototype.forEach.call(li.querySelectorAll('input'), function (i) { i.disabled = true; });
        li.querySelector('.qz-verdict').textContent = ok ? '✓ Correct' : (picked ? '✗ Not quite. ' : '✗ Not answered. ') +
          (ok ? '' : 'The answer is: ' + opts[+ans].textContent);
        li.querySelector('.qz-exp').hidden = false;
      });
      var prev = P ? P.quizResult(slug) : null;
      if (P && record) P.quiz(slug, score, total, { domains: byDomain(), picks: picks });
      var pct = Math.round(100 * score / total);
      var msg = !record ? 'This is your last attempt, marked. Try again when you are ready.' :
        pct >= 90 ? 'Excellent: interview ready on these topics.' : pct >= 70 ? 'Good. Read the explanations for the ones you missed.' :
        pct >= 50 ? 'A fair start. The explanations above show where the traps are.' : 'These are tricky. Work through the explanations, then try again.';
      result.innerHTML = '<p class="qz-score"><strong>' + score + ' / ' + total + '</strong> <span>' + pct + '%</span></p><p>' + msg + '</p>' +
        (prev && record ? '<p class="qz-prev">Your best before this attempt: ' + prev.best + ' / ' + prev.total + '.</p>' : '') + domains() +
        '<p class="qz-acts"><button type="button" class="btn btn-rust qz-again">Try again</button> <a class="btn btn-line" href="my-learning.html">My learning</a></p>';
      result.hidden = false; bar.style.display = 'none';
      try { document.dispatchEvent(new CustomEvent('mt:quiz-result', { detail: { el: result } })); } catch (e) {}   // MiResumeBuilder banner
      result.querySelector('.qz-again').addEventListener('click', reset);
      result.focus({ preventScroll: true });
      result.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var left = total - answered();
      if (left && !window.confirm(left + (left === 1 ? ' question is' : ' questions are') + ' unanswered and will count as wrong. Check anyway?')) return;
      mark(true);
    });
    // review the last attempt (answers saved in this browser)
    var last = P && P.quizResult(slug);
    if (last && last.picks && last.picks.length === items.length) {
      var rv = document.createElement('button');
      rv.type = 'button'; rv.className = 'btn btn-line qz-review';
      rv.textContent = 'Review my last attempt (' + last.last + ' / ' + last.total + ')';
      rv.addEventListener('click', function () {
        reset();
        Array.prototype.forEach.call(items, function (li, i) {
          var inp = last.picks[i] >= 0 && li.querySelector('input[value="' + last.picks[i] + '"]');
          if (inp) inp.checked = true;
        });
        mark(false);
      });
      var rp = document.createElement('p'); rp.className = 'qz-reviewbox'; rp.appendChild(rv);
      form.parentNode.insertBefore(rp, form);
      if (location.hash === '#review') rv.click();
    }
    update();
  });

  // best scores on the practice hub
  Array.prototype.forEach.call(document.querySelectorAll('[data-quiz-best]'), function (el) {
    var r = P && P.quizResult(el.getAttribute('data-quiz-best'));
    if (r) el.textContent = 'Your best: ' + r.best + ' / ' + r.total + ' · ' + r.attempts + (r.attempts === 1 ? ' attempt' : ' attempts');
  });

  // ---------------------------------------------------------------- Spark sizing calculator
  var calc = document.getElementById('spark-calc'), out = document.getElementById('calc-out');
  if (!calc || !out) return;
  var GB_PER_VCPU = { m: 4, c: 2, r: 8 }, SIZE_NAME = { 4: 'xlarge', 8: '2xlarge', 16: '4xlarge' };
  function num(name) { var v = parseFloat(calc.elements[name].value); return isFinite(v) && v > 0 ? v : null; }
  function fmt(n) { return Math.round(n).toLocaleString('en-IN'); }
  function dur(s) { return s < 90 ? '~' + Math.round(s) + ' s' : s < 5400 ? '~' + Math.round(s / 60) + ' min' : '~' + (s / 3600).toFixed(1) + ' h'; }
  // executors on one YARN node: reserve 1 core and 10% memory, executors of 3-5 cores, ~10% of each executor as overhead
  function layout(v, fam) {
    var usable = v - 1, best = null;
    [5, 4, 3].forEach(function (e) {
      if (e > usable) return;
      var k = Math.floor(usable / e);
      if (!best || k * e > best.k * best.e) best = { e: e, k: k };
    });
    if (!best) best = { e: usable, k: 1 };
    var mem = v * GB_PER_VCPU[fam], per = Math.floor(mem * 0.9 / best.k), heap = Math.floor(per / 1.1);
    best.mem = mem; best.heap = heap; best.over = Math.max(1, per - heap); best.perCore = heap / best.e;
    return best;
  }
  function run() {
    var size = num('size'), secs = num('secs'), target = num('target');
    if (!size || !secs || !target) { out.innerHTML = '<p class="calc-warn">Enter a data size, seconds per task and target runtime above zero.</p>'; return; }
    var gb = size * +calc.elements.unit.value, gpc = +calc.querySelector('input[name=work]:checked').value;
    var tasks = Math.max(1, Math.ceil(gb * 1024 / 128));
    var cores = Math.min(tasks, Math.max(1, Math.ceil(tasks * secs / (target * 60))));
    var waves = Math.ceil(tasks / cores), est = waves * secs;
    var v = calc.elements.node.value === 'auto' ? (tasks <= 200 ? 8 : 16) : +calc.elements.node.value;
    var fam = calc.elements.family.value, L;
    if (fam === 'auto') {
      fam = ['m', 'r'].filter(function (f) { return layout(v, f).perCore >= gpc * 0.8; })[0] || 'r';
    }
    L = layout(v, fam);
    var disk = tasks > 2000 && fam !== 'c' ? 'd' : '';
    var inst = fam + '5' + disk + '.' + SIZE_NAME[v];
    var perNode = L.k * L.e;
    var workers = Math.max(2, Math.ceil(cores / perNode));
    var dbWorkers = Math.max(2, Math.ceil(cores / v));
    var execs = workers * L.k;
    var big = tasks > 2000;
    var driver = big ? 'm5.2xlarge' : 'm5.xlarge', driverMem = big ? '16g' : '8g';
    var memOk = L.perCore >= gpc * 0.8;
    var idle = cores >= tasks && tasks * secs / (target * 60) > tasks;

    var h = '';
    h += '<div class="calc-stats">' +
      st(fmt(tasks), 'tasks', 'one per 128 MB') + st(fmt(cores), 'cores', waves + (waves === 1 ? ' wave' : ' waves') + ' of tasks') +
      st(fmt(cores * gpc) + ' GB', 'executor memory', gpc + ' GB per core') + st(dur(est), 'compute time', 'excluding startup and shuffles') + '</div>';
    if (idle || est > target * 60 * 1.05) h += '<p class="calc-warn">Even with one core per task the job needs ' + dur(secs) +
      ' per wave, so the target cannot be met by adding cores. Speed up each task (Parquet, fewer columns, filter early) or split the input finer.</p>';
    if (!memOk) h += '<p class="calc-warn">' + inst + ' gives about ' + L.perCore.toFixed(1) + ' GB per core, below the ' + gpc +
      ' GB this workload needs. Choose the r family, or expect spills to disk.</p>';
    if (gb <= 20) h += '<p class="calc-tip">At ' + (+gb.toFixed(1)) + ' GB a single 16-core machine, or DuckDB/Polars on one node, is often simpler and cheaper than a cluster.</p>';

    h += '<div class="calc-cols"><section class="calc-card"><h2>Databricks</h2><dl>' +
      row('Worker type', inst + (disk ? ' (local NVMe for shuffle)' : '')) +
      row('Workers', dbWorkers + ' (' + fmt(dbWorkers * v) + ' cores)' + (dbWorkers >= 4 ? ', or autoscale ' + Math.max(2, Math.ceil(dbWorkers / 2)) + '–' + dbWorkers : '')) +
      row('Driver', driver) + row('Shuffle partitions', fmt(tasks) + ' (or leave AQE on to coalesce)') +
      row('Executors', 'Sized for you: one executor per worker using all its cores') + '</dl>' +
      '<p class="calc-small">Use spot workers with an on-demand driver to cut cost. Photon speeds up SQL and DataFrame work.</p></section>';

    h += '<section class="calc-card"><h2>YARN / EMR (spark-submit)</h2><dl>' +
      row('Nodes', workers + ' × ' + inst + ' (' + v + ' vCPU, ' + L.mem + ' GB each)') +
      row('Per node', L.k + ' executor' + (L.k === 1 ? '' : 's') + ' × ' + L.e + ' cores, ' + L.heap + ' GB + ' + L.over + ' GB overhead') +
      row('Executors', execs + ' × ' + L.e + ' cores = ' + fmt(execs * L.e) + ' cores') + row('Driver', driver + ', ' + driverMem + ' heap') + '</dl>' +
      '<pre class="calc-cmd">spark-submit --master yarn --deploy-mode cluster \\\n  --driver-memory ' + driverMem + ' \\\n' +
      '  --num-executors ' + execs + ' --executor-cores ' + L.e + ' \\\n  --executor-memory ' + L.heap + 'g \\\n' +
      '  --conf spark.executor.memoryOverhead=' + L.over + 'g \\\n  --conf spark.sql.shuffle.partitions=' + tasks + ' \\\n' +
      '  --conf spark.sql.adaptive.enabled=true \\\n  --conf spark.sql.adaptive.skewJoin.enabled=true \\\n  job.py</pre></section></div>';

    h += '<section class="calc-how"><h2>How this was calculated</h2><ol>' +
      '<li><strong>Tasks</strong> = input ÷ 128 MB = ' + (+gb.toFixed(2)) + ' GB × 1,024 ÷ 128 = <strong>' + fmt(tasks) + '</strong>. Spark reads splittable files in partitions of about 128 MB.</li>' +
      '<li><strong>Cores</strong> = tasks × seconds per task ÷ target seconds = ' + fmt(tasks) + ' × ' + secs + ' ÷ ' + fmt(target * 60) +
        ' = <strong>' + fmt(cores) + '</strong> (capped at one core per task; extra cores would sit idle).</li>' +
      '<li><strong>Waves</strong> = tasks ÷ cores, rounded up = ' + waves + ', so compute time ≈ ' + waves + ' × ' + secs + ' s = ' + dur(est) + '.</li>' +
      '<li><strong>Memory</strong> = cores × ' + gpc + ' GB = ' + fmt(cores * gpc) + ' GB of executor heap, a starting point. You rarely need memory equal to the data size: Spark works in waves and spills to disk. It still needs enough memory per task, enough driver memory and enough local disk for shuffles, or the job fails rather than slows down.</li>' +
      '<li><strong>Executor layout</strong> (YARN): on each ' + v + '-vCPU node keep 1 core for the OS and daemons, split the other ' + (v - 1) +
        ' into executors of 3–5 cores (' + L.k + ' × ' + L.e + '), and give each executor 90% of node memory ÷ ' + L.k + ', about 10% of it as overhead.</li>' +
      '<li><strong>Workers</strong> = cores ÷ usable cores per node, rounded up, with a minimum of 2 so the job survives one node failing.</li></ol></section>';
    out.innerHTML = h;
  }
  function st(n, label, sub) { return '<div class="dash-stat"><strong>' + n + '</strong><span>' + label + '</span><small>' + sub + '</small></div>'; }
  function row(k, v) { return '<div><dt>' + k + '</dt><dd>' + v + '</dd></div>'; }
  calc.addEventListener('input', run);
  calc.addEventListener('change', run);
  calc.addEventListener('submit', function (e) { e.preventDefault(); });
  run();
})();
'''

PRACTICE_CSS = r'''
/* practice hub */
.pf-back { margin: 0 0 10px; }
.pf-back a { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 700; text-decoration: none; }
.pf-back a:hover span { text-decoration: underline; }
.pr-route { list-style: none; counter-reset: step; padding: 0; margin: 12px 0 0; display: grid; gap: 12px; }
.pr-route li { counter-increment: step; }
.pr-route a { display: grid; grid-template-columns: 40px 1fr auto; grid-template-areas: "n badge prog" "n title prog" "n text prog"; column-gap: 14px; row-gap: 4px;
  padding: 18px 22px; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; text-decoration: none; color: var(--ink); }
.pr-route a::before { content: counter(step); grid-area: n; align-self: center; font-family: var(--serif); font-size: 26px; color: var(--muted, #888); }
.pr-route .lvl { grid-area: badge; justify-self: start; }
.pr-route strong { grid-area: title; font-size: 18px; }
.pr-route a > span:not(.lvl) { grid-area: text; color: var(--muted, inherit); }
.pr-route small { grid-area: prog; align-self: center; font-size: 13px; white-space: nowrap; }
.pr-route a:hover { border-color: var(--rust, currentColor); }
@media (max-width: 640px) { .pr-route a { grid-template-columns: 32px 1fr; grid-template-areas: "n badge" "n title" "n text" "n prog"; } .pr-route small { align-self: start; } }
.pr-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; margin-top: 8px; }
.pr-card { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; padding: 22px 24px; background: var(--paper); border: 1px solid var(--line); border-radius: 20px; text-decoration: none; color: var(--ink); }
.pr-card:hover, .pr-card:focus-visible { border-color: var(--rust); }
.pr-card strong { font-family: var(--serif); font-size: 23px; line-height: 1.2; }
.pr-card span:not(.lvl) { color: var(--muted); font-size: 15.5px; line-height: 1.55; }
.pr-card small { margin-top: auto; font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--rust); }
.pr-banner { display: flex; flex-wrap: wrap; gap: 12px; }

/* quiz */
.qz-list { list-style: none; padding: 0 !important; margin: 0; counter-reset: none; }
.qz-q { margin: 0 0 18px !important; padding: 20px 22px; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; }
.qz-q.is-right { border-color: var(--olive); }
.qz-q.is-wrong { border-color: var(--rust); }
.qz-q fieldset { border: 0; margin: 0; padding: 0; min-width: 0; }
.qz-q legend { padding: 0; margin-bottom: 12px; }
.qz-n { display: block; font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin-bottom: 6px; }
.qz-text { display: block; font-size: 18px; font-weight: 600; line-height: 1.5; }
.qz-opts { display: grid; gap: 8px; }
.qz-opt { display: flex; gap: 12px; align-items: flex-start; padding: 11px 14px; border: 1.5px solid var(--line); border-radius: 12px; cursor: pointer; background: var(--cream); line-height: 1.45; overflow-wrap: anywhere; }
.qz-opt:hover { border-color: var(--rust); }
.qz-opt input { margin: 3px 0 0; accent-color: var(--rust); flex-shrink: 0; }
.qz-opt:has(input:checked) { border-color: var(--rust); background: var(--sand); }
.qz-opt:has(input:disabled) { cursor: default; }
.qz-opt.qz-correct, .qz-opt.qz-correct:has(input:checked) { border-color: var(--olive); background: #e7ebd5; }
.qz-opt.qz-picked, .qz-opt.qz-picked:has(input:checked) { border-color: var(--rust); background: var(--tint, #f6e1d5); text-decoration: line-through; }
.qz-exp { margin-top: 14px; padding-top: 12px; border-top: 1px dashed var(--line); }
.qz-exp p { margin: 0 0 8px; font-size: 16px !important; }
.qz-verdict { font-weight: 700; }
.is-right .qz-verdict { color: var(--olive); }
.is-wrong .qz-verdict { color: var(--rust); }
.qz-ver { color: var(--muted); font-size: 14px !important; }
.qz-bar { position: sticky; bottom: 12px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 14px 12px 20px; background: rgba(252,248,242,.97); border: 1px solid var(--line); border-radius: 999px; box-shadow: 0 10px 30px rgba(43,33,23,.12); }
.qz-bar .btn { padding: 12px 20px; border: 0; cursor: pointer; font-family: var(--sans); }
.qz-progress { font-weight: 700; color: var(--muted); font-size: 14px; }
.qz-result { margin-top: 18px; padding: 24px 26px; background: var(--paper); border: 2px solid var(--rust); border-radius: 20px; }
.qz-result:focus { outline: none; }
.qz-score { margin: 0 0 6px; display: flex; gap: 14px; align-items: baseline; }
.qz-score strong { font-family: var(--serif); font-size: 46px; line-height: 1; }
.qz-score span { font-weight: 700; color: var(--muted); }
.qz-prev { color: var(--muted); }
.qz-acts { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0 0; }
.qz-acts .btn { border: 0; cursor: pointer; font-family: var(--sans); }
.qz-acts .btn-line { border: 2px solid currentColor; }

.qz-code { margin: 4px 0 14px; }
.qz-code pre { font-size: 14px; padding: 28px 20px 16px; }
.qz-mono span { font: 500 14.5px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; white-space: pre-wrap; }
.qz-disclaimer { background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--mustard); border-radius: 12px; padding: 12px 16px; font-size: 14.5px !important; color: var(--muted); margin: 0 0 24px; }
.qz-disclaimer strong { color: var(--ink); }
.qz-domains { margin-top: 18px; display: grid; gap: 12px; }
.qz-mock, .qz-prepnote { margin: 0 0 18px; color: var(--muted); }
.qz-mock .btn { margin-top: 10px; display: flex; width: max-content; }
.qz-clock { font-weight: 700; font-variant-numeric: tabular-nums; color: var(--accent); }
.qz-clock.is-over { color: var(--rust); }
.qz-reviewbox { margin: 0 0 18px; }
.qa .qz-domains h2 { margin: 6px 0 2px; font-size: 22px; }
.qz-dom-top { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 6px; }
.qz-dom-top small { color: var(--muted); font-weight: 700; white-space: nowrap; }
.qz-dom .dash-track span { background: var(--rust); }
.pr-h2 { font-family: var(--serif); font-size: 28px; margin: 44px 0 6px; scroll-margin-top: 90px; display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
.pr-h2 small { font-family: var(--sans); font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 4px 10px; border-radius: 999px; background: var(--mustard); color: var(--ink); }

/* calculator */
.calc-wrap { max-width: 1040px; }
.calc { background: var(--paper); border: 1px solid var(--line); border-radius: 20px; padding: 22px 24px; }
.calc-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px 22px; }
.calc-f { display: flex; flex-direction: column; gap: 6px; border: 0; margin: 0; padding: 0; min-width: 0; }
.calc-f > span:first-child, .calc-f legend { font-size: 12.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); padding: 0; margin-bottom: 6px; }
.calc-f small { color: var(--muted); font-size: 13px; line-height: 1.45; }
.calc input[type=number], .calc select { font: 500 16px var(--sans); color: var(--ink); background: var(--cream); border: 1.5px solid var(--line); border-radius: 10px; padding: 9px 12px; width: 100%; min-width: 0; box-sizing: border-box; }
.calc input:focus-visible, .calc select:focus-visible { outline: 2px solid var(--rust); outline-offset: 1px; }
.calc-row { display: flex; gap: 8px; }
.calc-row select { width: auto; flex-shrink: 0; }
.calc-radio { display: flex; gap: 8px; align-items: flex-start; font-size: 15px; line-height: 1.4; margin-bottom: 6px; cursor: pointer; }
.calc-radio input { accent-color: var(--rust); margin-top: 3px; }
.calc-f:has(.calc-radio) { grid-column: span 1; }
.calc-out { margin-top: 22px; }
.calc-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.calc-stats .dash-stat strong { font-size: 34px; }
.calc-warn, .calc-tip { padding: 12px 16px; border-radius: 12px; font-size: 15.5px !important; margin: 14px 0 0; }
.calc-warn { background: var(--tint, #f6e1d5); border: 1px solid var(--rust); }
.calc-tip { background: #e7ebd5; border: 1px solid var(--olive); }
.calc-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 18px; }
.calc-card { background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 18px 22px; min-width: 0; }
.qa .calc-card h2, .qa .calc-how h2 { margin-top: 0; font-size: 22px; }
.calc-card dl { margin: 0; }
.calc-card dl div { display: grid; grid-template-columns: 130px 1fr; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--line); }
.calc-card dt { font-size: 12px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); padding-top: 3px; }
.calc-card dd { margin: 0; font-size: 15.5px; overflow-wrap: anywhere; }
.calc-small { color: var(--muted); font-size: 14px !important; margin: 12px 0 0; }
.calc-cmd { margin: 14px 0 0; background: var(--coffee); color: #fcf8f1; padding: 16px 18px; border-radius: 14px; overflow-x: auto; font: 500 13px/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.calc-how { margin-top: 26px; }
.calc-how li { font-size: 16px !important; }
@media (max-width: 900px) { .calc-grid { grid-template-columns: 1fr 1fr; } .calc-stats { grid-template-columns: 1fr 1fr; } .calc-cols { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .calc-grid { grid-template-columns: 1fr; } .calc { padding: 18px; } .calc-card dl div { grid-template-columns: 1fr; gap: 2px; }
  .qz-q { padding: 16px; } .qz-bar { border-radius: 18px; } .qz-bar .btn { width: 100%; justify-content: center; } }
'''

from build_exercises import build_exercises, ex_url, EX_HUB, EX_JS, EX_CSS  # noqa: E402
PRACTICE_JS += EX_JS
PRACTICE_CSS += EX_CSS

from build_py_exercises import build_py_exercises, pyex_url, pyex_key, PYEX_HUB, PYEX_JS, PYEX_CSS  # noqa: E402
PRACTICE_JS += PYEX_JS
PRACTICE_CSS += PYEX_CSS
