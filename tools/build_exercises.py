"""SQL exercises: practice/sql-exercises/ hub plus one page per exercise.

The learner's query runs in the browser on SQLite (sql.js in a Web Worker, self-hosted under
assets/vendor/sql.js/ and loaded only when they press Run). The expected result is computed here
with Python's sqlite3 (same engine), and every `trap` query must give a different result, or the build fails.
"""
import html, json, sqlite3
from build_questions import highlight_sql, LEVEL_CLASS

EX_HUB = 'practice/sql-exercises/'
SQLJS_DIR = 'assets/vendor/sql.js/'

def ex_url(e):
    return f'{EX_HUB}{e["slug"]}/'

def _run(setup, sql):
    con = sqlite3.connect(':memory:')
    con.executescript(setup)
    cur = con.execute(sql)
    return [d[0] for d in cur.description], [list(r) for r in cur.fetchall()]

def _norm(rows, ordered):
    """Same rule as the browser: numbers to 2 decimal places, row order ignored unless ordered."""
    out = [[round(v, 2) if isinstance(v, (int, float)) else v for v in r] for r in rows]
    return out if ordered else sorted(out, key=lambda r: json.dumps(r))

def _tables(setup):
    con = sqlite3.connect(':memory:')
    con.executescript(setup)
    names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY rowid")]
    out = []
    for n in names:
        cols = [(c[1], c[2]) for c in con.execute(f'PRAGMA table_info("{n}")')]
        rows = con.execute(f'SELECT * FROM "{n}"').fetchall()
        out.append((n, cols, rows))
    return out

def _cell(v):
    return '<span class="sx-null">NULL</span>' if v is None else html.escape(str(v))

def _table_html(cols, rows, caption=''):
    head = ''.join(f'<th>{html.escape(c)}</th>' for c in cols)
    body = ''.join('<tr>' + ''.join(f'<td>{_cell(v)}</td>' for v in r) + '</tr>' for r in rows)
    cap = f'<caption>{caption}</caption>' if caption else ''
    return f'<div class="qa-table sx-table"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'

def build_exercises(ns, exercises, crumbs_html, finish, base_crumbs):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, ORG, write, url = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['write'], ns['url']
    pages, search = [], []
    hub_crumbs = base_crumbs + [('SQL exercises', EX_HUB)]

    for i, e in enumerate(exercises):
        page = ex_url(e)
        ordered = bool(e.get('ordered'))
        cols, rows = _run(e['setup'], e['solution'])
        for t in e['traps']:
            tcols, trows = _run(e['setup'], t)
            assert len(tcols) != len(cols) or _norm(trows, ordered) != _norm(rows, ordered), \
                f'{e["slug"]}: trap query gives the expected result: {t}'
        tables = ''.join(
            f'<div class="sx-tbl"><h3><code>{html.escape(n)}</code></h3>'
            f'<p class="sx-cols">{", ".join(f"{html.escape(c)} <small>{html.escape(ty)}</small>" for c, ty in tcols)}</p>'
            f'{_table_html([c for c, _ in tcols], trows)}</div>'
            for n, tcols, trows in _tables(e['setup']))
        data = json.dumps({'slug': e['slug'], 'setup': e['setup'], 'cols': len(cols), 'rows': rows, 'ordered': ordered},
                          ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        page_json = json.dumps({'kind': 'exercise', 'url': page, 'title': e['title'], 'track': 'interview'},
                               ensure_ascii=False).replace('</', '<\\/')
        hints = ''.join(f'<li hidden>{h}</li>' for h in e['hints'])
        prev_e, next_e = exercises[i - 1] if i else None, exercises[i + 1] if i + 1 < len(exercises) else None
        pn = ''.join([
            f'<a class="qa-pn" href="{ex_url(prev_e)}"><small>Previous</small>{prev_e["title"]}</a>' if prev_e else '<span></span>',
            f'<a class="qa-pn qa-next" href="{ex_url(next_e)}"><small>Next</small>{next_e["title"]}</a>' if next_e else '<span></span>'])
        related = (f'<p class="qa-guide">The full explanation, with more examples, is in the question '
                   f'<a href="questions/sql/{e["question"]}/">{html.escape(e["title"])}</a>.</p>') if e.get('question') else ''
        desc = f'SQL exercise ({e["level"]}): {html.unescape(e["title"])}. Write the query, run it in your browser and get it checked instantly.'
        body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap sx-wrap">
    {crumbs_html(hub_crumbs)}
    <div class="qa-meta"><span class="lvl {LEVEL_CLASS[e['level']]}">{e['level']}</span><span class="qa-topic">{e['topic']}</span><span class="sx-badge" hidden>✓ Solved</span></div>
    <h1 class="display qa-title">{e['title']}</h1>
    <script>window.MT_PAGE = {page_json};</script>
    <section class="sx-task" aria-labelledby="h-task"><h2 id="h-task">Task</h2><p>{e['prompt']}</p>
      <p class="qa-note">{'Order matters: sort your rows as asked.' if ordered else 'Row order does not matter.'} Column names do not have to match. SQLite dialect.</p></section>
    <details class="qa-data sx-data" open><summary>Tables</summary>{tables}</details>
    <div class="sx" data-ex='{html.escape(data, quote=True)}'>
      <label class="sx-label" for="sx-editor">Your query</label>
      <textarea id="sx-editor" class="sx-editor" spellcheck="false" autocapitalize="off" autocomplete="off" rows="9">-- Write your query here, then press Run (Ctrl + Enter)
SELECT </textarea>
      <div class="sx-acts">
        <button type="button" class="btn btn-rust sx-run">▶ Run</button>
        <button type="button" class="btn btn-line sx-hint">Hint</button>
        <button type="button" class="btn btn-line sx-reset">Reset</button>
        <span class="sx-status" aria-live="polite"></span>
      </div>
      <ol class="sx-hints">{hints}</ol>
      <div class="sx-out" aria-live="polite"></div>
    </div>
    <noscript><p>Running queries needs JavaScript. You can still read the solution below.</p></noscript>
    <details class="qa-data sx-expected"><summary>Expected output</summary>{_table_html(cols, rows)}</details>
    <details class="qa-data sx-solution"><summary>Show solution</summary>
      <div class="qa-code"><span class="qa-lang">SQL</span><pre><code>{highlight_sql(e['solution'])}</code></pre></div>
      <p>{e['explain']}</p></details>
    <div class="sx-why" hidden><h2>Why this works</h2><p>{e['explain']}</p></div>
    {related}
    <nav class="qa-pns" aria-label="More exercises">{pn}</nav>
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': html.unescape(e['title']),
                  'description': desc, 'url': BASE_URL + page, 'learningResourceType': 'Exercise',
                  'educationalLevel': e['level'], 'about': e['topic'], 'inLanguage': 'en', 'isAccessibleForFree': True,
                  'author': ORG, 'publisher': ORG}
        crumbs = hub_crumbs + [(html.unescape(e['title']), page)]
        doc = head(f'{html.unescape(e["title"])} · SQL exercise · {SITE}', desc, page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld(crumbs))) + \
            f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/exercises_sql.py'))
        search.append(dict(title=html.unescape(e['title']), desc=f'SQL exercise · {e["level"]} · {e["topic"]}',
                           topics=['SQL', 'Exercise', e['topic']], url=page, track='Practice', key='interview', q=1))

    # hub
    items = ''.join(
        f'<li data-ex="{e["slug"]}"><a href="{ex_url(e)}"><span class="dash-tick" aria-hidden="true"></span>'
        f'<span class="lvl {LEVEL_CLASS[e["level"]]}">{e["level"]}</span><strong>{e["title"]}</strong>'
        f'<small>{e["topic"]}</small></a></li>' for e in exercises)
    desc = (f'{len(exercises)} SQL exercises you solve by writing a real query. It runs in your browser on SQLite and is '
            'checked against the expected result, with hints and a worked solution.')
    body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap">
    {crumbs_html(base_crumbs)}
    <span class="kicker">SQL exercises</span>
    <h1 class="display qa-title">Write the query, get it checked</h1>
    <p class="lead">{desc} Nothing is sent to a server, and your solved exercises are saved in this browser.</p>
    <p class="sx-progress" data-ex-solved data-total="{len(exercises)}">0 of {len(exercises)} solved</p>
    <ul class="dash-list dash-qs sx-list">{items}</ul>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'SQL exercises', 'description': desc,
              'url': BASE_URL + EX_HUB, 'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                  {'@type': 'ListItem', 'position': n + 1, 'url': BASE_URL + ex_url(e), 'name': html.unescape(e['title'])}
                  for n, e in enumerate(exercises)]}}
    doc = head(f'SQL exercises you run in the browser · {SITE}', desc, page=EX_HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld(hub_crumbs))) + \
        f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
    write(EX_HUB + 'index.html', finish(doc, EX_HUB))
    pages.insert(0, (EX_HUB, 'tools/exercises_sql.py'))
    search.insert(0, dict(title='SQL exercises', desc=f'Practice · {len(exercises)} problems you run in the browser',
                          topics=['SQL', 'Exercise', 'Practice'], url=EX_HUB, track='Practice', key='interview', q=1))
    return pages, search


EX_JS = r'''
/* SQL exercises: run the learner's query on SQLite (sql.js in a worker, loaded on first Run) and check it */
(function () {
  var P = window.MT_P;
  function solvedMap() { var d = P ? P.data() : null; return (d && d.ex) || {}; }

  // solved ticks and counts on hubs
  var solved = solvedMap();
  Array.prototype.forEach.call(document.querySelectorAll('li[data-ex]'), function (li) {
    if (solved[li.getAttribute('data-ex')]) { li.classList.add('is-done'); li.querySelector('.dash-tick').textContent = '✓'; }
  });
  Array.prototype.forEach.call(document.querySelectorAll('[data-ex-solved]'), function (el) {
    var prefix = el.getAttribute('data-prefix') || '', total = +el.getAttribute('data-total');
    var n = Object.keys(solved).filter(function (k) { return prefix ? k.indexOf(prefix) === 0 : k.indexOf(':') < 0; }).length;
    el.textContent = Math.min(n, total) + ' of ' + total + ' solved';
  });

  var box = document.querySelector('.sx[data-ex]');
  if (!box) return;
  var ex = JSON.parse(box.getAttribute('data-ex'));
  var editor = box.querySelector('.sx-editor'), out = box.querySelector('.sx-out'), status = box.querySelector('.sx-status');
  var runBtn = box.querySelector('.sx-run'), badge = document.querySelector('.sx-badge'), why = document.querySelector('.sx-why');
  var starter = editor.value, DRAFTS = 'mt_sx_drafts_v1';

  function drafts() { try { return JSON.parse(localStorage.getItem(DRAFTS) || '{}') || {}; } catch (e) { return {}; } }
  function saveDraft() { try { var d = drafts(); if (editor.value === starter) delete d[ex.slug]; else d[ex.slug] = editor.value; localStorage.setItem(DRAFTS, JSON.stringify(d)); } catch (e) {} }
  var saved = drafts()[ex.slug];
  if (saved) editor.value = saved;
  if (solvedMap()[ex.slug]) { badge.hidden = false; }
  var draftTimer = null;
  editor.addEventListener('input', function () { clearTimeout(draftTimer); draftTimer = setTimeout(saveDraft, 400); });
  editor.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(); }
    else if (e.key === 'Tab' && !e.shiftKey && !e.altKey) {
      // indent; Esc then Tab still leaves the editor for keyboard users
      if (editor.getAttribute('data-esc') === '1') { editor.removeAttribute('data-esc'); return; }
      e.preventDefault();
      var s = editor.selectionStart;
      editor.setRangeText('  ', s, editor.selectionEnd, 'end');
    } else if (e.key === 'Escape') { editor.setAttribute('data-esc', '1'); }
  });

  // ---- worker plumbing
  var worker = null, seq = 0, pending = {};
  function getWorker() {
    if (worker) return worker;
    worker = new Worker('__SQLJS__worker.sql-wasm.js');
    worker.onmessage = function (e) { var cb = pending[e.data.id]; if (cb) { delete pending[e.data.id]; cb(e.data); } };
    worker.onerror = function () { failAll('The SQL engine could not load. Check your connection and try again.'); };
    return worker;
  }
  function failAll(msg) {
    Object.keys(pending).forEach(function (k) { var cb = pending[k]; delete pending[k]; cb({ error: msg }); });
    if (worker) { worker.terminate(); worker = null; }
  }
  function call(msg, ms) {
    return new Promise(function (resolve) {
      var id = ++seq, w = getWorker();
      var t = setTimeout(function () {
        if (!pending[id]) return;
        delete pending[id]; w.terminate(); if (worker === w) worker = null;
        resolve({ error: 'Stopped after ' + Math.round(ms / 1000) + ' seconds. Is there a runaway recursive CTE or a huge cross join?' });
      }, ms);
      pending[id] = function (d) { clearTimeout(t); resolve(d); };
      msg.id = id;
      w.postMessage(msg);
    });
  }

  // ---- checking
  function norm(v) { return typeof v === 'number' ? Math.round(v * 100) / 100 : v; }
  function key(r) { return JSON.stringify(r); }
  function canon(rows, ordered) {
    var r = rows.map(function (row) { return row.map(norm); });
    return ordered ? r : r.slice().sort(function (a, b) { var x = key(a), y = key(b); return x < y ? -1 : x > y ? 1 : 0; });
  }
  function same(a, b) { return key(a) === key(b); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function cell(v) { return v === null ? '<span class="sx-null">NULL</span>' : esc(v instanceof Uint8Array ? '(blob)' : v); }
  function table(cols, rows) {
    var shown = rows.slice(0, 200);
    return '<div class="qa-table sx-table"><table><thead><tr>' + cols.map(function (c) { return '<th>' + esc(c) + '</th>'; }).join('') +
      '</tr></thead><tbody>' + shown.map(function (r) { return '<tr>' + r.map(function (v) { return '<td>' + cell(v) + '</td>'; }).join('') + '</tr>'; }).join('') +
      '</tbody></table></div>' + (rows.length > 200 ? '<p class="qa-note">Showing the first 200 of ' + rows.length + ' rows.</p>' : '');
  }
  function verdict(ok, title, detail) {
    return '<div class="sx-verdict ' + (ok ? 'is-ok' : 'is-bad') + '"><strong>' + title + '</strong>' + (detail ? '<span>' + detail + '</span>' : '') + '</div>';
  }
  function check(cols, rows) {
    if (cols.length !== ex.cols) return verdict(false, 'Not yet: wrong number of columns.', 'Expected ' + ex.cols + (ex.cols === 1 ? ' column' : ' columns') + ', your query returned ' + cols.length + '.');
    var mine = canon(rows, ex.ordered), want = canon(ex.rows, ex.ordered);
    if (same(mine, want)) return null;
    if (ex.ordered && same(canon(rows, false), canon(ex.rows, false))) return verdict(false, 'Right rows, wrong order.', 'Add or fix the ORDER BY.');
    if (rows.length !== ex.rows.length) return verdict(false, 'Not yet: ' + rows.length + (rows.length === 1 ? ' row' : ' rows') + ' returned, ' + ex.rows.length + ' expected.', 'Compare your output with the tables above. A hint may help.');
    var wantKeys = {}; canon(ex.rows, false).forEach(function (r) { wantKeys[key(r)] = (wantKeys[key(r)] || 0) + 1; });
    var off = 0; canon(rows, false).forEach(function (r) { if (wantKeys[key(r)]) wantKeys[key(r)]--; else off++; });
    return verdict(false, 'Not yet: the row count is right, but ' + off + (off === 1 ? ' row differs' : ' rows differ') + '.', 'Check the values, NULL handling and rounding.');
  }

  var busy = false;
  function run() {
    if (busy) return;
    var sql = editor.value.trim();
    if (!sql || /^(--[^\n]*\s*)*(select)?\s*$/i.test(sql)) { out.innerHTML = verdict(false, 'Write a query first.', ''); return; }
    busy = true; runBtn.disabled = true;
    status.textContent = worker ? 'Running…' : 'Loading the SQL engine (about 700 KB, first run only)…';
    var t0 = Date.now();
    call({ action: 'open' }, 30000).then(function (r) {
      if (r.error) return r;
      return call({ action: 'exec', sql: ex.setup }, 5000).then(function (s) { return s.error ? s : call({ action: 'exec', sql: sql }, 5000); });
    }).then(function (r) {
      busy = false; runBtn.disabled = false;
      if (r.error) { status.textContent = ''; out.innerHTML = verdict(false, 'Error', esc(r.error)); return; }
      var res = (r.results || []).filter(function (x) { return x.columns; }).pop();
      status.textContent = 'Ran in ' + (Date.now() - t0) + ' ms';
      if (!res) { out.innerHTML = verdict(false, 'Your query returned no rows.', ex.rows.length + ' rows expected.'); return; }
      var bad = check(res.columns, res.values);
      if (!bad) {
        out.innerHTML = verdict(true, '✓ Correct!', 'Your result matches the expected output.') + table(res.columns, res.values);
        if (P && P.solve) P.solve(ex.slug);
        badge.hidden = false; why.hidden = false;
      } else {
        out.innerHTML = bad + table(res.columns, res.values);
      }
    });
  }
  runBtn.addEventListener('click', run);
  // warm the engine when the learner starts typing, so the first Run is quick
  editor.addEventListener('focus', function () { if (!worker) getWorker(); }, { once: true });

  var hints = box.querySelectorAll('.sx-hints li'), hintBtn = box.querySelector('.sx-hint'), shown = 0;
  if (!hints.length) hintBtn.hidden = true;
  hintBtn.addEventListener('click', function () {
    if (shown < hints.length) hints[shown++].hidden = false;
    hintBtn.textContent = shown < hints.length ? 'Another hint' : 'No more hints';
    hintBtn.disabled = shown >= hints.length;
  });
  box.querySelector('.sx-reset').addEventListener('click', function () {
    if (editor.value !== starter && !window.confirm('Replace your query with the starter text?')) return;
    editor.value = starter; saveDraft(); out.innerHTML = ''; status.textContent = ''; editor.focus();
  });
})();
'''.replace('__SQLJS__', SQLJS_DIR)

EX_CSS = r'''
/* SQL exercises */
.sx-wrap { max-width: 980px; }
.sx-badge { font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 4px 10px; border-radius: 999px; background: var(--olive); color: #fff; }
.sx-data .sx-tbl { margin: 6px 0 16px; }
.sx-tbl h3 { margin: 10px 0 2px !important; }
.sx-cols { margin: 0 0 6px; color: var(--muted); font-size: 14px !important; }
.sx-cols small { font-size: 11px; letter-spacing: .06em; text-transform: uppercase; }
.sx-table { max-height: 320px; overflow: auto; }
.sx-null { color: var(--muted); font-style: italic; }
.sx { margin: 26px 0 18px; }
.sx-label { display: block; font-size: 12.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin-bottom: 8px; }
.sx-editor { display: block; width: 100%; box-sizing: border-box; min-height: 190px; resize: vertical; background: var(--coffee); color: #fcf8f1; caret-color: var(--mustard);
  border: 2px solid transparent; border-radius: 16px; padding: 18px 20px; font: 500 15px/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; tab-size: 2; }
.sx-editor:focus { outline: none; border-color: var(--mustard); }
.sx-acts { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 12px; }
.sx-acts .btn { padding: 12px 20px; cursor: pointer; font-family: var(--sans); background-color: transparent; }
.sx-acts .btn-rust { background: var(--rust); border: 0; }
.sx-acts .btn:disabled { opacity: .55; cursor: default; }
.sx-status { color: var(--muted); font-size: 14px; }
.sx-hints { margin: 12px 0 0; padding: 0 !important; }
.sx-hints li { background: #fdf3d8; border: 1px solid var(--mustard); border-radius: 12px; padding: 10px 14px; margin-bottom: 8px; list-style-position: inside; }
.sx-out { margin-top: 14px; }
.sx-verdict { display: flex; flex-direction: column; gap: 2px; padding: 12px 16px; border-radius: 12px; margin-bottom: 10px; }
.sx-verdict span { font-size: 15px; }
.sx-verdict.is-ok { background: #e7ebd5; border: 1px solid var(--olive); color: var(--olive); }
.sx-verdict.is-ok span { color: var(--ink); }
.sx-verdict.is-bad { background: var(--tint, #f6e1d5); border: 1px solid var(--rust); }
.sx-verdict.is-bad strong { color: var(--rust); }
.sx-verdict span { overflow-wrap: anywhere; }
.sx-why { margin-top: 10px; padding: 4px 22px 10px; background: var(--paper); border: 1px solid var(--olive); border-radius: 16px; }
.sx-why h2 { margin-top: 16px !important; font-size: 22px !important; }
.sx-progress { font-weight: 700; color: var(--rust); letter-spacing: .06em; text-transform: uppercase; font-size: 13px !important; }
.sx-list { padding-left: 0 !important; }
.sx-list a { flex-wrap: wrap !important; }
.sx-list a strong { flex: 1 1 220px; }
@media (max-width: 560px) { .sx-editor { font-size: 14px; padding: 14px; } .sx-acts .btn { flex: 1 1 auto; justify-content: center; } }
'''
