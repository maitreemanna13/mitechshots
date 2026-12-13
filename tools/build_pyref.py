"""Python reference for data engineers: static pages from the content files in tools/pyref/ (see tools/pyref/TRACKER.md).

    Python for Data Engineers Reference.html   hub (same address as before), with the walkthroughs of the earlier guide
    python/<section>/                          23 reference sections
    python/packages/                           package selection table
    python/practice/ and /<section>/           question bank with a browser playground
    python/interview/                          interview questions by role
    python/cheat-sheets/                       searchable, printable cheat sheets

Standard library only, Python 3.10: nothing is executed here. Outputs were recorded by record.py, qrecord.py and crecord.py, and
browser.json (browser_check.mjs) says which code also runs in the browser.
"""
import hashlib, html, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'pyref'))
import lib
import worker as _worker

HUB = 'Python for Data Engineers Reference.html'
HUB_URL = urllib.parse.quote(HUB)
NAME = 'Python for Data Engineers'
TITLE = 'Python for Data Engineers — Complete Reference & Coding Practice'
TAGLINE = 'Learn. Practice. Code. Revise.'
LVL = {'Easy': 1, 'Intermediate': 2, 'Advanced': 3, 'Expert': 4}
REL = {3: 'Daily work', 2: 'Regular use', 1: 'Good to know'}
# last block on the entry page and on every section page
def practise_end(href, label):
    return f'''<section class="py-end" aria-labelledby="practise"><h2 id="practise">Practise Python</h2>
<p>Test what you read: exercises that run in your browser, the question bank and practice sets with explanations.</p>
<div class="py-jump"><a class="btn btn-rust" href="practice/#python">Practise Python</a><a class="btn btn-line" href="{href}">{label}</a></div></section>'''

TABS = [('Quick Reference', HUB_URL), ('DE Packages', 'python/packages/'), ('Coding Practice', 'python/practice/'),
        ('Interview Questions', 'python/interview/'), ('Cheat Sheets', 'python/cheat-sheets/')]
PIP = {'yaml': 'pyyaml', 'confluent_kafka': 'confluent-kafka', 'botocore': 'boto3', 'psycopg': '"psycopg[binary]"', 'dateutil': 'python-dateutil',
       'pyspark': 'pyspark==3.5.*', 'delta': 'delta-spark==3.*', 'pyflink': 'apache-flink', 'airflow': 'apache-airflow', 'sklearn': 'scikit-learn',
       'pandera': '"pandera[pandas]"'}

e = html.escape
esc = lambda s: html.escape(s, quote=False)
inline = lib.inline
SECTIONS = lib.sections()
QUESTIONS = lib.questions()
WALK = open(os.path.join(lib.HERE, 'walkthroughs.html'), encoding='utf-8').read()

# ---------------------------------------------------------------- code
_KW = ('False None True and as assert async await break case class continue def del elif else except finally for from global if import in is '
       'lambda match nonlocal not or pass raise return try type while with yield').split()
_BI = ('abs all any bool bytes dict enumerate filter float frozenset getattr hasattr hash id input int isinstance issubclass iter len list map max '
       'min next object open print property range repr reversed round set setattr slice sorted staticmethod classmethod str sum super tuple vars zip').split()
TOKEN = (r'(#[^\n]*)'
         r'|((?:[rbftuRBFTU]{0,2})(?:"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'))'
         r'|(@[A-Za-z_][\w.]*)'
         r'|\b(' + '|'.join(k for k in _KW if k not in ('match', 'case', 'type')) + r')\b'
         r'|(?<![\w.])(' + '|'.join(_BI) + r')(?=\()'
         r'|\b(\d[\d_]*(?:\.\d+)?(?:e-?\d+)?)\b')
_TOKEN = re.compile(TOKEN)
_CLS = ('c', 's', 'd', 'k', 'b', 'n')

def highlight(code):
    out, pos = [], 0
    for m in _TOKEN.finditer(code):
        out.append(esc(code[pos:m.start()]))
        out.append(f'<span class="{_CLS[m.lastindex - 1]}">{esc(m.group(0))}</span>')
        pos = m.end()
    return ''.join(out) + esc(code[pos:])

def pip_line(code):
    mods = sorted(set(re.findall(r'^\s*(?:from|import) (\w+)', code, re.M)))
    std = set(getattr(sys, 'stdlib_module_names', ())) | {'tomllib', 'compression', 'annotationlib'}
    names = sorted({PIP.get(m, m) for m in mods if m not in std and m != '__future__' and m in KNOWN})
    return 'pip install ' + ' '.join(names) if names else ''

KNOWN = set('numpy pandas polars pyarrow duckdb pydantic sqlalchemy yaml httpx requests lxml pytest fastavro openpyxl pandera boto3 botocore moto psycopg '
            'pymongo redis mongomock confluent_kafka pyspark delta pyflink airflow anthropic mcp aiohttp snowflake oracledb paho dateutil sklearn '
            'great_expectations pymysql'.split())

def code_block(code, lang='Python', out=None, run=False, note='', cls=''):
    body = highlight(code) if lang == 'Python' else esc(code)
    acts = ('<button type="button" class="py-b py-run1" hidden>▶ Run</button>' if run else '') + '<button type="button" class="py-b py-copy" hidden>Copy</button>' + \
        ('<button type="button" class="py-b py-dl" hidden>Download</button>' if note and lang == 'Python' else '')
    res = f'<div class="py-olabel">Output</div><pre class="py-o" tabindex="0">{esc(out)}</pre>' if out else ''
    return (f'<div class="py-ex {cls}"><div class="py-bar"><span>{esc(lang)}</span><span>{acts}</span></div>'
            f'<pre class="py-code" tabindex="0"><code>{body}</code></pre>{res}{note}</div>')

LANGS = {'toml': 'TOML', 'bash': 'Shell', 'yaml': 'YAML', 'sql': 'SQL', 'dockerfile': 'Dockerfile', 'json': 'JSON', 'text': 'Text', 'ini': 'INI'}

def example(arg, code, outputs, browser):
    kind, _, rest = arg.partition(' ')
    if kind == 'text':
        return code_block(code, LANGS.get(rest, rest or 'Text'))
    pip = pip_line(code)
    pip = f' Install: <code>{esc(pip)}</code>.' if pip else ''
    if kind == 'local':
        return code_block(code, note=f'<p class="py-where"><strong>Not run here.</strong> It {inline(rest)}. The syntax is checked.{pip} '
                                     'Keep credentials in the environment or a secret manager, never in the code.</p>')
    key = lib.code_key(kind, code)
    out = outputs[key]['out']
    if kind == 'aws':
        return code_block(code, out=out, note='<p class="py-where"><strong>Runs on your computer.</strong> The output was recorded with moto, a free AWS simulator; no AWS '
                          f'account was used.{pip} To repeat it, add <code>from moto import mock_aws; mock_aws().start()</code> at the top (<code>pip install moto</code>). '
                          'Without that, boto3 uses your own profile or role, and AWS may charge for it.</p>')
    if kind == 'spark':
        return code_block(code, out=out, note=f'<p class="py-where"><strong>Runs on your computer.</strong> Recorded with PySpark 3.5 in local mode; needs Java 17.{pip}</p>')
    b = browser.get(key)
    if b:
        return code_block(code, out=out, run=True, note='' if b == 1 else '<p class="py-where">Sizes, timings and paths can differ in the browser.</p>').replace(
            '<button type="button" class="py-b py-dl" hidden>Download</button>', '')
    return code_block(code, out=out, note=f'<p class="py-where"><strong>Runs on your computer.</strong> It needs a feature or package that Python in the browser does not have.{pip}</p>')

def table(rows, cls=''):
    h, *body = rows
    return (f'<div class="py-tbl {cls}" tabindex="0"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in h) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body) + '</tbody></table></div>')

def paras(text):
    """Paragraph per line; lines starting with '|' form a table, lines starting with '- ' a list."""
    out, rows, items = [], [], []
    def flush():
        if rows:
            out.append(table(rows)); rows.clear()
        if items:
            out.append('<ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul>'); items.clear()
    for line in text.split('\n'):
        line = line.strip()
        if line.startswith('|'):
            rows.append(lib.split_cells(line[1:]))
        elif line.startswith('- '):
            items.append(line[2:])
        elif line:
            flush(); out.append(f'<p>{inline(line)}</p>')
    flush()
    return ''.join(out)

def lvl(level):
    return f'<span class="lvl lvl-{LVL[level]}">{level}</span>'

# ---------------------------------------------------------------- one topic, one question
def render_topic(s, t, outputs, browser):
    parts, docs = [], []
    open_more = None
    for tag, arg, b in t['parts']:
        if tag not in ('more', 'morecode') and open_more is not None:
            parts.append(f'<details class="py-more"><summary>Advanced details</summary>{"".join(open_more)}</details>'); open_more = None
        if tag == 'what':
            parts.append(f'<p class="py-what">{inline(b)}</p>')
        elif tag == 'why':
            parts.append(f'<p class="py-why"><strong>Why it matters:</strong> {inline(b)}</p>')
        elif tag == 'tip':
            parts.append(f'<p class="py-tip"><strong>In production:</strong> {inline(b)}</p>')
        elif tag == 'syntax':
            parts.append(code_block(b, cls='py-syntax').replace('<span>Python</span>', '<span>Syntax</span>', 1))
        elif tag == 'code':
            parts.append(example(arg, b, outputs, browser))
        elif tag == 'table':
            parts.append(table([lib.split_cells(l) for l in b.split('\n') if l.strip()]))
        elif tag == 'bad':
            parts.append('<div class="py-bad"><h3>Common mistakes</h3><ul>' + ''.join(f'<li>{inline(l)}</li>' for l in lib.lines_of(b)) + '</ul></div>')
        elif tag in ('more', 'morecode'):
            open_more = open_more or []
            open_more.append(paras((arg + '\n' + b).strip()) if tag == 'more' else example(arg, b, outputs, browser))
        elif tag == 'q':
            qs = [lib.split_cells(l.replace(' || ', ' | ')) if False else [c.strip() for c in l.split(' || ', 1)] for l in lib.lines_of(b)]
            parts.append('<div class="py-ask"><h3>Check yourself</h3>' + ''.join(
                f'<details><summary>{inline(q[0])}</summary><p>{inline(q[1])}</p></details>' for q in qs) + '</div>')
        elif tag == 'doc':
            docs = [lib.split_cells(l) for l in lib.lines_of(b)]
    if open_more is not None:
        parts.append(f'<details class="py-more"><summary>Advanced details</summary>{"".join(open_more)}</details>')
    doc = ('<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u)}" target="_blank" rel="noopener">{inline(l)}</a>' for l, u in docs) + '</p>') if docs else ''
    key = f'{s["slug"]}/{t["id"]}'
    return (f'<section class="py-topic" id="{t["id"]}" data-key="t:{key}" data-level="{t["level"]}" data-url="python/{s["slug"]}/#{t["id"]}" data-title="{e(t["title"])}">'
            f'<div class="py-thead"><h2>{inline(t["title"])}</h2>{lvl(t["level"])}</div>'
            f'{"".join(parts)}{doc}<div class="py-acts">{ACT_BTNS}</div></section>')

ACT_BTNS = ('<button type="button" class="py-act" data-act="done" aria-pressed="false" hidden>Mark as completed</button>'
            '<button type="button" class="py-act" data-act="bm" aria-pressed="false" hidden>☆ Bookmark</button>')

def sol_code(code, label='Solution'):
    return code_block(code).replace('<span>Python</span>', f'<span>{label}</span>', 1)

def render_question(q, n, rec, topics):
    r = rec[lib.question_key(q)]
    s = SECTIONS[q['sec'] - 1]
    url = f'python/practice/{s["slug"]}/#{q["slug"]}'
    meta = f'{lvl(q["level"])}<span class="py-chip">{lib.Q_TYPES[q["type"]]}</span><span class="py-chip">{REL[q["rel"]]}</span>'
    out = [f'<div class="py-thead"><h2><span class="py-num">{n}.</span> {inline(q["title"])}</h2><span class="py-donebadge" hidden>✓ Completed</span></div><div class="py-meta">{meta}</div>',
           f'<div class="py-qask">{paras(q["ask"])}</div>']
    if q.get('local'):
        out.append(f'<p class="py-where"><strong>Solve it on your computer.</strong> {inline(q["local"][0].upper() + q["local"][1:])}. Copy or download the code.</p>')
    show = 'Show solution'
    sol = []
    if q['coding']:
        tests = q['tests'] + q['hidden']
        want = [x['raises'] + ' is raised' if 'raises' in x else x['repr'] for x in r['expected']]
        out.append('<dl class="py-io">' + ''.join(f'<div><dt>{k}</dt><dd>{inline(q[t])}</dd></div>' for k, t in (('Input', 'input'), ('Expected output', 'output'), ('Constraints', 'limits'))) + '</dl>')
        if q.get('setup'):
            out.append(f'<details class="py-more"><summary>Sample data used by the tests</summary>{code_block(q["setup"])}</details>')
        out.append('<div class="py-tbl py-tests" tabindex="0"><table><thead><tr><th>Example test</th><th>Expected</th></tr></thead><tbody>' + ''.join(
            f'<tr><td><code>{esc(x)}</code></td><td><code>{esc(w)}</code></td></tr>' for x, w in zip(q['tests'], want)) + '</tbody></table></div>')
        if q.get('local'):
            out.append(code_block(q['starter'], note='<span></span>').replace('<span>Python</span>', '<span>Starter code</span>', 1))
        else:
            data = {'names': [x.strip() for x in q['fn'].split(',')], 'setup': q.get('setup', ''), 'tests': tests, 'shown': len(q['tests']),
                    'expected': r['expected'], 'packages': q['packages']}
            blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            out.append(f'<div class="py-play"><script type="application/json">{blob}</script><label class="py-elabel" for="ed-{q["slug"]}">Your code</label>'
                       f'<textarea id="ed-{q["slug"]}" class="py-editor" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" wrap="off" '
                       f'rows="{min(18, max(8, q["starter"].count(chr(10)) + 4))}">{esc(q["starter"])}</textarea></div>')
        if q['hints']:
            out.append('<ol class="py-hints">' + ''.join(f'<li hidden>{inline(h)}</li>' for h in q['hints']) + '</ol>')
        sol.append(sol_code(q['solution']))
        if q.get('explain'):
            sol.append(f'<h3>Explanation</h3>{paras(q["explain"])}')
        if q.get('alt'):
            sol.append(f'<h3>Alternative</h3>{paras(q.get("altnote", ""))}{sol_code(q["alt"], "Alternative solution")}')
    else:
        if q.get('code'):
            run = q['type'] == 'predict' and not q.get('local')
            out.append(code_block(q['code'], run=run).replace('py-run1" hidden>▶ Run', 'py-run1" hidden>▶ Run to check'))
        if q['hints']:
            out.append('<ol class="py-hints">' + ''.join(f'<li hidden>{inline(h)}</li>' for h in q['hints']) + '</ol>')
        show = 'Show answer'
        if q['type'] == 'predict':
            shown = '\n'.join(x for x in (r.get('out'), r.get('error')) if x)
            sol.append(f'<div class="py-ex"><div class="py-olabel">Output</div><pre class="py-o" tabindex="0">{esc(shown)}</pre></div>')
        if q.get('answer'):
            sol.append(paras(q['answer']))
        if q.get('solution'):
            sol.append(sol_code(q['solution'], 'Better code' if q['type'] in ('bug', 'optimise') else 'Example'))
            if r.get('out') and q['type'] != 'predict':
                sol.append(f'<div class="py-ex"><div class="py-olabel">Output</div><pre class="py-o" tabindex="0">{esc(r["out"])}</pre></div>')
        if q.get('explain'):
            sol.append(paras(q['explain']))
        if q.get('alt'):
            sol.append(f'<h3>Alternative</h3>{paras(q.get("altnote", ""))}{sol_code(q["alt"], "Alternative")}')
    if q.get('time'):
        sol.append(f'<p class="py-big"><strong>Time:</strong> {inline(q["time"])} · <strong>Memory:</strong> {inline(q.get("space", ""))}</p>')
    t = topics[(q['sec'], q['topic'])]
    sol.append(f'<p class="py-doc">Related topic: <a href="python/{s["slug"]}/#{q["topic"]}">{inline(t["title"])}</a></p>')
    out.append(f'<details class="py-sol"><summary>{show}</summary>{"".join(sol)}</details>')
    hint = '<button type="button" class="py-act py-hintb" hidden>Hint</button>' if q['hints'] else ''
    out.append(f'<div class="py-acts">{hint}{ACT_BTNS}</div>')
    return (f'<article class="py-q" id="{q["slug"]}" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-type="{q["type"]}" data-rel="{q["rel"]}" '
            f'data-coding="{int(q["coding"])}" data-url="{url}" data-title="{e(q["title"])}">{"".join(out)}</article>')

# ---------------------------------------------------------------- page frame
def hub_headings():
    """[(heading, anchor)] of the hub page, for the search index and the roadmaps."""
    rows = [(t, i) for t, i in HUB_HEADS]
    for lv, hid, txt in re.findall(r'<h([23]) id="([^"]+)"[^>]*>(.*?)</h\1>', WALK, re.S):
        txt = re.sub(r'^\d+[.)]\s*', '', re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', txt)))).strip()
        rows.append((txt, hid))
    return rows

HUB_HEADS = [('All Python topics', 'topics'), ('Study plan', 'plan'), ('Worked walkthroughs', 'walkthroughs')]

def words(x):
    return len(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', x, flags=re.S)).split())

def tabs_html(current):
    return '<nav class="py-tabs" aria-label="Python reference"><ul>' + ''.join(
        f'<li><a href="{u}"{" aria-current=page" if i == current else ""}>{n}</a></li>' for i, (n, u) in enumerate(TABS)) + '</ul></nav>'

def sidebar(slug='', practice=False, counts=None):
    def group(title, key):
        rows = []
        for s in SECTIONS:
            if s['group'] != key:
                continue
            here = s['slug'] == slug
            href = f'python/practice/{s["slug"]}/' if practice else f'python/{s["slug"]}/'
            n = f'<small>{counts[s["num"]]}</small>' if practice and counts else ''
            sub = ''
            if here and not practice:
                sub = '<ul>' + ''.join(f'<li><a href="{href}#{t["id"]}" data-t="{s["slug"]}/{t["id"]}">{inline(t["title"])}</a></li>' for t in s['topics']) + '</ul>'
            rows.append(f'<li{" class=is-here" if here else ""}><a href="{href}"{" aria-current=page" if here else ""}><span>{s["num"]}</span> {inline(s["title"])}{n}</a>{sub}</li>')
        return f'<h2>{title}</h2><ol>{"".join(rows)}</ol>'
    return (f'<nav class="py-side" id="py-side" aria-label="Topics"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
            f'{group("Python core", "reference")}{group("Data engineering", "packages")}</nav>')

TOOLBAR = '''<div class="py-tools">
      <button type="button" class="py-tool py-sidebtn" aria-controls="py-side" aria-expanded="true" hidden>☰ Topics</button>
      <div class="py-search"><label class="py-vh" for="py-find">Search the Python reference</label>
        <input id="py-find" type="search" placeholder="Search topics, questions and cheat sheets ( / )" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="py-found" aria-autocomplete="list" disabled>
        <ul id="py-found" role="listbox" aria-label="Search results" hidden></ul></div>
      <button type="button" class="py-tool py-theme" aria-pressed="false" hidden>Dark mode</button>
    </div>'''
THEME = ("<script>try { if (localStorage.getItem('mt_py_theme') === 'dark') document.documentElement.setAttribute('data-py-theme', 'dark'); "
         "if (localStorage.getItem('mt_py_side') === '0') document.documentElement.setAttribute('data-py-side', '0'); } catch (e) {}</script>\n")

def filters(types, sections=None):
    sel = lambda name, label, opts: (f'<label>{label} <select data-f="{name}"><option value="">All</option>' + ''.join(f'<option value="{e(str(v))}">{esc(n)}</option>' for v, n in opts) + '</select></label>')
    return ('<form class="py-filters" aria-label="Filter the questions" hidden>'
            + sel('level', 'Level', [(x, x) for x in LVL]) + sel('type', 'Type', types)
            + (sel('sec', 'Topic', sections) if sections else '')
            + sel('coding', 'Kind', [('1', 'Coding'), ('0', 'Conceptual')]) + sel('rel', 'Relevance', [(k, v) for k, v in REL.items()])
            + sel('state', 'Status', [('todo', 'Not completed'), ('done', 'Completed'), ('bm', 'Bookmarked')])
            + '<label class="py-ftext">Text <input type="search" data-f="text" placeholder="e.g. json"></label><output aria-live="polite"></output></form>')

def build(ns):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, ORG, write, track = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['write'], ns['TRACK']['advanced-data-engineering']
    outputs, rec, browser, iout = (lib.load_outputs(n) for n in ('outputs.json', 'questions.json', 'browser.json', 'interview.json'))
    topics = {(s['num'], t['id']): t for s in SECTIONS for t in s['topics']}
    by_sec = {s['num']: sorted((q for q in QUESTIONS if q['sec'] == s['num']), key=lambda q: LVL[q['level']]) for s in SECTIONS}
    counts = {k: len(v) for k, v in by_sec.items()}
    n_topics, n_q = len(topics), len(QUESTIONS)
    n_code = sum(q['coding'] for q in QUESTIONS)
    types = [(k, v) for k, v in lib.Q_TYPES.items() if any(q['type'] == k for q in QUESTIONS)]
    pages, search = [], []

    here = os.path.join(lib.HERE, 'assets')
    css, js = (open(os.path.join(here, f), encoding='utf-8').read() for f in ('pyref.css', 'pyref.js'))
    js = js.replace('__TOKEN__', json.dumps(TOKEN.replace('(?<![\\w.])', '\\b')))
    wjs = _worker.worker_js()
    index = ([{'t': re.sub('[`*]', '', t['title']), 'k': s['title'], 'u': f'python/{s["slug"]}/#{t["id"]}', 'w': ' '.join(re.findall(r'\w+', ' '.join(b for tag, _, b in t['parts'] if tag in ('what', 'why'))))[:220]} for s in SECTIONS for t in s['topics']]
             + [{'t': q['title'], 'k': 'Question · ' + q['level'], 'u': f'python/practice/{SECTIONS[q["sec"] - 1]["slug"]}/#{q["slug"]}', 'w': lib.Q_TYPES[q['type']]} for q in QUESTIONS]
             + [{'t': c['title'], 'k': 'Cheat sheet', 'u': f'python/cheat-sheets/#{c["id"]}', 'w': ''} for c in lib.cheats()]
             + [{'t': q['title'], 'k': 'Interview · ' + q['role'], 'u': f'python/interview/#{q["id"]}', 'w': ''} for q in lib.interview()]
             + [{'t': r[0], 'k': 'Package', 'u': 'python/packages/#' + slugify(r[0]), 'w': r[1] + ' ' + r[2]} for _, rows in lib.packages() for r in rows])
    idx = json.dumps(index, ensure_ascii=False, separators=(',', ':'))
    v = hashlib.md5((css + js + wjs + idx).encode('utf-8')).hexdigest()[:10]
    write('assets/pyref.css', css)
    write('assets/pyref.js', js)
    write('assets/pyref-worker.mjs', wjs)
    write('assets/pyref-index.json', idx)

    def page(path, title, desc, tab, body, crumbs, side='', toc='', ld_obj=None, mt=None, file=None, ld_html=None, cls=''):
        """Writes one page. path is the public address, file the name on disk when it differs."""
        all_crumbs = [('Home', ''), (html.unescape(track['name']), f'{track["slug"]}.html')] + crumbs
        crumb_html = ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            (f'<a href="{u or "index.html"}">{esc(n)}</a>' if i < len(all_crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>') for i, (n, u) in enumerate(all_crumbs)) + '</nav>')
        mtp = json.dumps(dict({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'adv'}, **(mt or {})), ensure_ascii=False).replace('</', '<\\/')
        extra = f'<link rel="stylesheet" href="assets/pyref.css?v={v}">\n{THEME}'
        h = head(title, desc, extra, page=path, ld_html=ld_html if ld_html is not None else '')
        if ld_html is None:                 # after head(): the share card of the page exists now
            h = h.replace('</head>', (ld(ld_obj) if ld_obj else '') + ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = (f'<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{path}#{i}">{inline(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
        doc = f'''{h}
<body class="py-page {cls}" data-track="de">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs_html(tab)}
    {TOOLBAR}
    <div class="{grid}">{side}<div class="py-body">
{body}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp}; window.MT_PYREF = {{ v: "{v}" }};</script>
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/pyref.js?v={v}" defer></script>\n</body>')
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        write(file or path + 'index.html', doc)

    def resource(title, desc, path, kind='LearningResource', **more):
        return dict({'@context': 'https://schema.org', '@type': kind, 'name': title, 'description': desc, 'url': BASE_URL + path, 'inLanguage': 'en',
                     'isAccessibleForFree': True, 'author': ORG, 'publisher': ORG, 'isPartOf': {'@type': 'WebPage', 'name': NAME, 'url': BASE_URL + HUB_URL}}, **more)

    hub_crumb = (NAME, HUB_URL)

    # ------------------------------------------------------------------------------------ 23 reference sections
    for i, s in enumerate(SECTIONS):
        path = f'python/{s["slug"]}/'
        prev_s, next_s = (SECTIONS[i - 1] if i else None), (SECTIONS[i + 1] if i + 1 < len(SECTIONS) else None)
        pn = '<nav class="py-pn" aria-label="Sections">' + (f'<a href="python/{prev_s["slug"]}/"><small>Previous</small>{esc(prev_s["title"])}</a>' if prev_s else '<span></span>') + \
            (f'<a class="is-next" href="python/{next_s["slug"]}/"><small>Next</small>{esc(next_s["title"])}</a>' if next_s else '<span></span>') + '</nav>'
        links = ''.join(f'<li><a href="{e(l[0])}">{inline(l[1])}</a></li>' for l in s['links'])
        env = f'<p class="py-env">{inline(s["env"])}</p>' if s['env'] else ''
        body = f'''<h1 class="display">{esc(s["title"])}</h1>
<p class="lead">{inline(s["intro"])}</p>
{env}
<div class="py-jump"><a class="btn btn-rust" href="python/practice/{s["slug"]}/">Practise: {counts[s["num"]]} questions</a><span class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</span></div>
<section class="py-rev" aria-labelledby="revise"><h2 id="revise">Revise in two minutes</h2><ul>{"".join(f"<li>{inline(x)}</li>" for x in s["revise"])}</ul></section>
{"".join(render_topic(s, t, outputs, browser) for t in s["topics"])}
{f'<section class="py-links"><h2 id="related">Related on MiTechShots</h2><ul>{links}</ul></section>' if links else ''}
{practise_end(f'python/practice/{s["slug"]}/', f'Questions on this topic: {counts[s["num"]]}')}
{pn}'''
        desc = f'{s["intro"]} {len(s["topics"])} topics with tested examples, common mistakes and practice questions.'
        desc = re.sub(r'[`*]', '', desc)
        page(path, f'{s["title"]} · Python for data engineers · {SITE}', desc, 0 if s['group'] == 'reference' else 1, body, [hub_crumb, (s['title'], path)],
             side=sidebar(s['slug']), toc=[('Revise in two minutes', 'revise')] + [(t['title'], t['id']) for t in s['topics']],
             ld_obj=resource(s['title'], desc, path, 'TechArticle', headline=f'{s["title"]}: Python for data engineers', teaches=[re.sub('[`*]', '', t['title']) for t in s['topics']],
                             image=BASE_URL + 'assets/og-image.png', datePublished='2026-12-13'))
        pages.append((path, f'tools/pyref/content/{s["file"]}'))
        search.append(dict(title=f'Python: {s["title"]}', desc=', '.join(re.sub('[`*]', '', t['title']) for t in s['topics']), topics=['Python', 'Reference'], url=path, track='Python reference', key='de', q=1))

    # ------------------------------------------------------------------------------------ packages
    path = 'python/packages/'
    groups = lib.packages()
    n_pk = sum(len(r) for _, r in groups)
    cards = ''.join(f'<li><a href="python/{s["slug"]}/"><strong>{esc(s["title"])}</strong><span>{inline(s["intro"])}</span></a></li>' for s in SECTIONS if s['group'] == 'packages')
    tbl = ''.join(f'<h2 id="{slugify(g)}">{esc(g)}</h2><div class="py-tbl py-pk" tabindex="0"><table><thead><tr><th>Package</th><th>Purpose</th><th>When to use</th><th>Important functions</th><th>Short example</th></tr></thead><tbody>'
                  + ''.join(f'<tr id="{slugify(r[0])}"><th scope="row"><a href="{r[5]}">{esc(r[0])}</a></th><td data-l="Purpose">{inline(r[1])}</td><td data-l="When">{inline(r[2])}</td><td data-l="Functions">{", ".join(f"<code>{esc(x.strip())}</code>" for x in r[3].split(","))}</td><td data-l="Example"><code>{esc(r[4])}</code></td></tr>' for r in rows)
                  + '</tbody></table></div>' for g, rows in groups)
    body = f'''<h1 class="display">Python packages for data engineers</h1>
<p class="lead">Which package for which job: {n_pk} packages in one table, then a section with tested examples for each area.</p>
<section class="py-rev"><h2 id="rules">How to choose</h2><ul>
<li>Start with the standard library. Add a package when it saves real work.</li>
<li>Under a few GB: pandas, Polars or DuckDB. One machine is simpler and cheaper than a cluster.</li>
<li>Larger than one machine, or lakehouse tables: PySpark.</li>
<li>SQL on files: DuckDB. Files between tools: Parquet, written with PyArrow.</li>
<li>Check licence, last release and number of maintainers before you depend on a package.</li></ul></section>
{tbl}
<h2 id="sections">Sections with examples</h2><ul class="py-cards">{cards}</ul>'''
    desc = f'Choose the right Python package for data engineering: {n_pk} packages compared by purpose, use case, important functions and a short example.'
    page(path, f'Python packages for data engineers · {SITE}', desc, 1, body, [hub_crumb, ('Packages', path)], side=sidebar(),
         toc=[('How to choose', 'rules')] + [(g, slugify(g)) for g, _ in groups] + [('Sections with examples', 'sections')],
         ld_obj=resource('Python packages for data engineers', desc, path))
    pages.append((path, 'tools/pyref/packages.txt'))
    search.append(dict(title='Python package selection table', desc='pandas, Polars, DuckDB, PySpark, SQLAlchemy, boto3 and more: which one, when', topics=['Python', 'Packages'], url=path, track='Python reference', key='de', q=1))

    # ------------------------------------------------------------------------------------ practice
    for i, s in enumerate(SECTIONS):
        path = f'python/practice/{s["slug"]}/'
        qs = by_sec[s['num']]
        next_s = SECTIONS[(i + 1) % len(SECTIONS)]
        nc = sum(q['coding'] for q in qs)
        body = f'''<h1 class="display">{esc(s["title"])}: practice questions</h1>
<p class="lead">{len(qs)} original questions{f", {nc} of them coding tasks that run and are checked in your browser" if nc else ""}. Try first; solutions stay hidden until you open them.</p>
<div class="py-jump"><a class="btn btn-line" href="python/{s["slug"]}/">Read the topic</a><span class="py-prog" data-keys="{e(",".join("q:" + q["slug"] for q in qs))}" data-total="{len(qs)}">{len(qs)} questions</span></div>
{PLAY_NOTE if nc else ""}
{filters([(k, n) for k, n in types if any(q["type"] == k for q in qs)])}
{"".join(render_question(q, k, rec, topics) for k, q in enumerate(qs, 1))}
<p class="py-none" hidden>No question matches these filters.</p>
<nav class="py-pn"><a href="python/practice/"><small>All topics</small>Question bank</a><a class="is-next" href="python/practice/{next_s["slug"]}/"><small>Next topic</small>{esc(next_s["title"])}</a></nav>'''
        desc = f'{len(qs)} Python practice questions on {s["title"]} for data engineers, with hints, tested solutions, explanations and complexity. Runs in your browser.'
        page(path, f'{s["title"]}: Python practice questions · {SITE}', desc, 2, body, [hub_crumb, ('Coding practice', 'python/practice/'), (s['title'], path)],
             side=sidebar(s['slug'], True, counts), toc=[(f'{k}. {q["title"]}', q['slug']) for k, q in enumerate(qs, 1)],
             ld_obj=resource(f'{s["title"]}: Python practice questions', desc, path, learningResourceType='Exercise', about=s['title']))
        pages.append((path, 'tools/pyref/questions/'))
        search.append(dict(title=f'Python practice: {s["title"]}', desc=', '.join(q['title'] for q in qs), topics=['Python', 'Practice'], url=path, track='Python reference', key='interview', q=1))

    path = 'python/practice/'
    lvls = {x: sum(q['level'] == x for q in QUESTIONS) for x in LVL}
    lists = ''.join(f'<section class="py-qgroup"><h2 id="{s["slug"]}"><a href="python/practice/{s["slug"]}/">{esc(s["title"])}</a></h2><ul class="py-qlist">' + ''.join(
        f'<li class="py-qi" data-key="q:{q["slug"]}" data-level="{q["level"]}" data-type="{q["type"]}" data-rel="{q["rel"]}" data-coding="{int(q["coding"])}" data-sec="{s["slug"]}" data-url="python/practice/{s["slug"]}/#{q["slug"]}">'
        f'<a href="python/practice/{s["slug"]}/#{q["slug"]}"><span class="py-tick" aria-hidden="true"></span><strong>{inline(q["title"])}</strong><small>{lib.Q_TYPES[q["type"]]}</small>{lvl(q["level"])}</a></li>'
        for q in by_sec[s['num']]) + '</ul></section>' for s in SECTIONS)
    body = f'''<h1 class="display">Python coding practice</h1>
<p class="lead">{n_q} original questions for data engineers: {n_code} coding tasks with automatic checks, plus predict-the-output, find-the-bug, optimisation and design questions.</p>
<p class="py-counts">{" ".join(f"{lvl(x)} {c}" for x, c in lvls.items())}</p>
<div class="py-jump"><span class="py-prog" data-prefix="q:" data-total="{n_q}">{n_q} questions</span><button type="button" class="btn btn-rust py-random" hidden>Give me a random one</button></div>
{PLAY_NOTE}
{filters(types, [(s["slug"], s["title"]) for s in SECTIONS])}
{lists}
<p class="py-none" hidden>No question matches these filters.</p>
<p class="py-doc">More practice on this site: <a href="practice/python/exercises/">short Python exercises</a> and the <a href="quizzes/">quiz centre</a>.</p>'''
    desc = f'{n_q} Python practice questions for data engineers, {n_code} of them checked in your browser: ETL, SCD, deduplication, APIs, pandas, testing and algorithms.'
    page(path, f'Python coding practice for data engineers · {SITE}', desc, 2, body, [hub_crumb, ('Coding practice', path)], side=sidebar('', True, counts),
         ld_obj=resource('Python coding practice for data engineers', desc, path, 'CollectionPage', mainEntity={'@type': 'ItemList', 'itemListElement': [
             {'@type': 'ListItem', 'position': k, 'url': f'{BASE_URL}python/practice/{s["slug"]}/', 'name': s['title']} for k, s in enumerate(SECTIONS, 1)]}))
    pages.append((path, 'tools/pyref/questions/'))
    search.append(dict(title='Python coding practice', desc=f'{n_q} questions with a Python playground in the browser', topics=['Python', 'Practice', 'Exercise'], url=path, track='Python reference', key='interview', q=1))

    # ------------------------------------------------------------------------------------ interview
    path = 'python/interview/'
    iq = lib.interview()
    secs = {s['slug']: s for s in SECTIONS}
    def iv(q):
        s, tid = q['topic'].split('#')
        code = ''
        if q['code']:
            key = lib.code_key('interview', q['code'])
            code = '<details class="py-more"><summary>Code</summary>' + code_block(q['code'], out=iout[key], run=bool(browser.get(key))) + '</details>'
        fol = ''.join(f'<details class="py-more"><summary>Follow-up: {inline(a)}</summary><p>{inline(b)}</p></details>' for a, b in q['follow'])
        t = topics[(secs[s]['num'], tid)]
        return (f'<article class="py-iq" id="{q["id"]}" data-role="{q["role"]}" data-key="i:{q["id"]}" data-url="{path}#{q["id"]}" data-title="{e(q["title"])}"><h3>{inline(q["title"])}</h3>'
                f'<details class="py-ans"><summary>Show answer</summary><p>{inline(q["answer"])}</p>{code}{fol}<p class="py-doc">Read more: <a href="python/{s}/#{tid}">{inline(t["title"])}</a></p></details>'
                f'<div class="py-acts">{ACT_BTNS.replace("Mark as completed", "I can answer this")}</div></article>')
    body = f'''<h1 class="display">Python interview questions for data engineers</h1>
<p class="lead">{len(iq)} questions for five roles. Say your answer aloud first, then compare it with the short model answer.</p>
<div class="py-jump"><span class="py-prog" data-prefix="i:" data-total="{len(iq)}">{len(iq)} questions</span><button type="button" class="py-act py-openall" hidden>Open all answers</button></div>
{"".join(f'<section class="py-role"><h2 id="{slugify(r)}">{r}</h2>' + "".join(iv(q) for q in iq if q["role"] == r) + "</section>" for r in lib.ROLES)}
<p class="py-doc">Also useful: <a href="python/practice/">coding practice</a>, <a href="interview-prep.html">interview preparation</a> and <a href="questions/sql/">SQL questions</a>.</p>'''
    desc = f'{len(iq)} Python interview questions with short model answers for Python developers, data engineers, senior and lead engineers and data architects.'
    plain = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inline(x)))).strip()
    page(path, f'Python interview questions for data engineers · {SITE}', desc, 3, body, [hub_crumb, ('Interview questions', path)], side=sidebar(), toc=[(r, slugify(r)) for r in lib.ROLES],
         ld_obj={'@context': 'https://schema.org', '@type': 'FAQPage', 'name': 'Python interview questions for data engineers', 'url': BASE_URL + path,
                 'mainEntity': [{'@type': 'Question', 'name': plain(q['title']), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(q['answer'])}} for q in iq]})
    pages.append((path, 'tools/pyref/interview.txt'))
    search.append(dict(title='Python interview questions', desc=', '.join(q['title'] for q in iq)[:900], topics=['Python', 'Interview'], url=path, track='Python reference', key='interview', q=1))

    # ------------------------------------------------------------------------------------ cheat sheets
    path = 'python/cheat-sheets/'
    sheets = lib.cheats()
    def sheet(c):
        rows = ''
        for g, lines in c['groups']:
            rows += f'<tbody><tr class="py-cg"><th colspan="2" scope="rowgroup">{esc(g)}</th></tr>' + ''.join(
                f'<tr><td><pre><code>{highlight(code)}</code></pre></td><td>{("<code>" + esc(n[2:]) + "</code>") if n.startswith("= ") else inline(n)}</td></tr>' for code, n in lines) + '</tbody>'
        setup = f'<details class="py-more"><summary>Imports and sample data</summary>{code_block(c["setup"])}</details>' if c['setup'] else ''
        how = {'check': 'Syntax checked. Run it as a script on your computer.', 'aws': 'Results checked with moto, an AWS simulator.', 'spark': 'Results checked with PySpark 3.5.'}.get(c['mode'], '')
        return (f'<section class="py-sheet" id="{c["id"]}"><h2>{esc(c["title"])}</h2>{f"<p class=py-where>{how}</p>" if how else ""}{setup}'
                f'<div class="py-tbl"><table>{rows}</table></div><p class="py-doc">Full section: <a href="python/{c["sec"]}/">{esc(secs[c["sec"]]["title"])}</a></p></section>')
    pk = table([['Package', 'Purpose', 'When to use', 'Important functions', 'Short example']] + [[r[0], r[1], r[2], r[3], '`' + r[4] + '`'] for _, rows in groups for r in rows])
    body = f'''<h1 class="display">Python cheat sheets</h1>
<p class="lead">{len(sheets) + 1} sheets on one page. Search them, or print them. Results shown as code come from a real run on Python 3.14.</p>
<div class="py-jump"><label class="py-csearch" hidden>Find in the sheets <input type="search" id="py-cfind" placeholder="e.g. merge, regex, group"></label><output id="py-ccount" aria-live="polite"></output><button type="button" class="btn btn-line py-print" hidden>Print</button></div>
{"".join(sheet(c) for c in sheets)}
<section class="py-sheet" id="de-packages"><h2>Data engineering packages</h2>{pk}</section>'''
    desc = 'Python cheat sheets for data engineers: syntax, collections, pandas, Polars, PyArrow, PySpark, SQLAlchemy, boto3, asyncio and more. Searchable and printable.'
    page(path, f'Python cheat sheets for data engineers · {SITE}', desc, 4, body, [hub_crumb, ('Cheat sheets', path)],
         side='', toc=[(c['title'], c['id']) for c in sheets] + [('Data engineering packages', 'de-packages')], ld_obj=resource('Python cheat sheets', desc, path), cls='py-cheat')
    pages.append((path, 'tools/pyref/cheats.txt'))
    search.append(dict(title='Python cheat sheets', desc=', '.join(c['title'] for c in sheets), topics=['Python', 'Cheat sheet'], url=path, track='Python reference', key='de', q=1))

    # ------------------------------------------------------------------------------------ hub
    g = next(x for x in ns['GUIDES'] if x[0] == HUB)
    def scard(s):
        lv = sorted({t['level'] for t in s['topics']}, key=LVL.get)
        return (f'<li><a href="python/{s["slug"]}/"><strong><span>{s["num"]}</span> {esc(s["title"])}</strong><span>{inline(s["intro"])}</span>'
                f'<small>{len(s["topics"])} topics · {counts[s["num"]]} questions · {lv[0]}{" to " + lv[-1] if len(lv) > 1 else ""}</small>'
                f'<i class="py-bar1" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}"></i></a></li>')
    walk = []
    for part in re.split(r'(?=<h2 id=")', WALK)[1:]:
        m = re.match(r'<h2 id="([^"]+)">(?:\d+\.\s*)?(.*?)</h2>', part, re.S)
        rest = part[m.end():]
        rest = re.sub(r'<pre>(.*?)</pre>\s*<div>Output</div>\s*<pre>(.*?)</pre>', lambda x: code_block(html.unescape(x.group(1)), out=html.unescape(x.group(2))), rest, flags=re.S)
        rest = re.sub(r'<pre>(.*?)</pre>', lambda x: code_block(html.unescape(x.group(1)), 'Python' if 'import ' in x.group(1) else 'Text'), rest, flags=re.S)
        rest = rest.replace('<table>', '<div class="py-tbl" tabindex="0"><table>').replace('</table>', '</table></div>').replace('<img ', '<img loading="lazy" width="806" height="534" ')
        rest = re.sub(r'<div><strong>Say this in the interview</strong>', '<div class="py-say"><strong>Say this in the interview</strong>', rest)
        rest = re.sub(r'<(/?)h3', r'<\1h4', rest)
        walk.append(f'<details class="py-walk"><summary><h3 id="{m.group(1)}">{m.group(2)}</h3></summary>{rest}</details>')
    plan = table([['Goal', 'Sections', 'Then practise'],
                  ['Python basics in a week', '[Fundamentals](python/fundamentals/), [data structures](python/data-structures/), [functions](python/functions/), [files](python/files-formats/)', 'Easy questions'],
                  ['Ready for pipelines', '[pandas](python/pandas/), [databases](python/databases/), [APIs](python/apis/), [boto3](python/aws-boto3/), [exceptions and logging](python/exceptions-logging/)', 'Data engineering problems'],
                  ['Senior level', '[DE patterns](python/de-patterns/), [performance](python/performance/), [concurrency](python/concurrency/), [testing](python/testing/), [production](python/production/)', 'Advanced and Expert questions'],
                  ['Interview next week', '[Interview questions](python/interview/), [algorithms](python/dsa/), [cheat sheets](python/cheat-sheets/)', 'Predict the output, find the bug']])
    body = f'''<h1 class="display">Python for Data Engineers <span>Complete Reference &amp; Coding Practice</span></h1>
<p class="lead"><strong>{TAGLINE}</strong> {len(SECTIONS)} sections, {n_topics} topics with tested examples and {n_q} questions, with a Python playground that runs in your browser. Free, no account.</p>
<div class="py-jump"><a class="btn btn-rust" href="python/fundamentals/">Start learning</a><a class="btn btn-line" href="python/practice/">Practise coding</a></div>
<p class="py-doc">More in the <a href="practice/#python">Practice section</a>: <a href="practice/python/exercises/">Python exercises</a> and practice sets on
<a href="practice/python/python-fundamentals/">fundamentals</a>, <a href="practice/python/python-oop-advanced/">OOP</a>, <a href="practice/python/python-for-data-engineers/">data engineering</a> and <a href="practice/python/numpy-pandas/">NumPy and pandas</a>.</p>
<div class="py-stats" data-total-t="{n_topics}" data-total-q="{n_q}" hidden></div>
<h2 id="topics">All Python topics</h2>
<h3>Python core</h3><ul class="py-cards">{"".join(scard(s) for s in SECTIONS if s["group"] == "reference")}</ul>
<h3>Data engineering</h3><ul class="py-cards">{"".join(scard(s) for s in SECTIONS if s["group"] == "packages")}</ul>
<h2 id="plan">Study plan</h2>{plan}
<h2 id="how">How the examples were checked</h2>
<ul><li>Python examples ran on Python 3.14. Features that need 3.15 or a newer version are marked.</li>
<li>Buttons marked <em>Run</em> use Python 3.14 in your browser (Pyodide). The code stays on your device.</li>
<li>AWS examples ran against a simulator, Spark examples on one machine. Code that needs other services is labelled as not run.</li>
<li>Never type real passwords or keys into the playground.</li></ul>
<h2 id="walkthroughs">Worked walkthroughs</h2>
<p>Longer, connected examples from the earlier version of this guide, from a Python refresher to a stock market project. Open the one you need.</p>
{"".join(walk)}
{practise_end('python/practice/', f'All {n_q} questions')}'''
    desc = html.unescape(g[2])
    # fragment links inside the walkthroughs
    page(HUB_URL, f'{TITLE} · {SITE}', desc, 0, body, [hub_crumb], side=sidebar(), ld_html='', file=HUB, mt={'url': HUB, 'title': NAME},
         toc=[('All Python topics', 'topics'), ('Study plan', 'plan'), ('How the examples were checked', 'how'), ('Worked walkthroughs', 'walkthroughs'), ('Practise Python', 'practise')])
    p = os.path.join(ns['ROOT'], HUB)
    doc = open(p, encoding='utf-8').read()
    write(HUB, doc.replace('</head>', ns['guide_ld'](g) + '</head>', 1))      # after head(), which makes the share card

    print(f'python reference: {len(SECTIONS)} sections, {n_topics} topics, {n_q} questions ({n_code} coding), {len(iq)} interview questions, {len(sheets) + 1} cheat sheets')
    return pages, search

def slugify(x):
    return re.sub(r'[^a-z0-9]+', '-', html.unescape(x).lower()).strip('-')

def hub_minutes():
    return max(1, round(words(WALK) / 200)) + 5

PLAY_NOTE = ('<details class="py-more py-how"><summary>How the playground works</summary><ul><li><strong>Run</strong> shows the results of the example tests and everything you print. '
             '<strong>Check</strong> also runs additional tests. <kbd>Ctrl</kbd>+<kbd>Enter</kbd> runs your code.</li>'
             '<li>Python 3.14 runs inside your browser. The first run downloads about 13 MB; pandas, Polars and other packages are downloaded only when your code imports them (3 to 20 MB).</li>'
             '<li>A run is stopped after 20 seconds, and output after 20,000 characters is cut. Threads, processes and network sockets are not available.</li>'
             '<li>Your code and progress stay in this browser. Do not type real passwords or keys.</li></ul></details>')
