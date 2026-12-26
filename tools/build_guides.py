"""Study guides (the '<name> Reference.html' pages): static pages in the shared learning layout.

Source of a guide: tools/guides/<file>, the article only (a <doc-page> element with inline styles). docmerge.load() and
docmerge.save() read and write that file, so the older tools/page_*.py and patch scripts still work on it.
This module turns the inline styles into the classes of tools/design/guide.css and adds the page frame.
Rebuild:  python tools/build_site.py .
"""
import html, json, os, re
import design_system as ds

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'guides')
strip = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()

# ---------------------------------------------------------------- inline style -> class
HEX = {'#e3d3bd': 'line', '#efe3d2': 'sand', '#8a3716': 'rust-dark', '#66594a': 'muted', '#a9471f': 'rust', '#a9471e': 'rust', '#fcf8f1': 'paper',
       '#2b2117': 'code', '#2f2619': 'ink', '#fffdf9': 'paper', '#f6ede1': 'soft', '#fbe6d4': 'tag-a', '#7a2f10': 'tag-a-t', '#f6d9c4': 'tag-b',
       '#6e2a0e': 'tag-b-t', '#e9c4a8': 'tag-c', '#5c230b': 'tag-c-t', '#e8e1f3': 'tag-v', '#4b3a6b': 'tag-v-t', '#e7dcf0': 'lav-soft',
       '#5e4580': 'plum', '#3d6b35': 'ok', '#ffffff': 'paper', '#fff': 'paper'}
HEX_RE = re.compile('(?:' + '|'.join(sorted(HEX, key=len, reverse=True)) + r')(?![0-9a-f])', re.I)
var = lambda s: HEX_RE.sub(lambda m: f'var(--{HEX[m.group(0).lower()]})', s)
PILL = {'#e8e1f3': 'gd-v', '#fbe6d4': 'gd-a', '#f6d9c4': 'gd-b', '#e9c4a8': 'gd-c', '#efe3d2': 'gd-0', '#2f2619': 'gd-d'}
LEVEL = {'beginner': 1, 'easy': 1, 'intermediate': 2, 'advanced': 3, 'architect': 4, 'expert': 4}
# styled by element in guide.css
PLAIN = {'h2', 'h3', 'h4', 'p', 'ul', 'ol', 'li', 'td', 'th', 'tr', 'table', 'code', 'a', 'summary', 'svg', 'thead', 'tbody'}
# (tag, start of the style, class); the first match wins
RULES = [
 ('p', 'font-size: 15px; color: #66594a', 'gd-sub'), ('p', 'font-size: 15px; line-height: 1.7; color: #2f2619', ''),
 ('ul', 'list-style: none', 'gd-none'),
 ('a', 'display: block', 'gd-img'), ('a', 'display: inline-block; background: #a9471f', 'btn btn-rust'), ('a', 'color: #a9471f; font-weight: 700', 'gd-strong'),
 ('div', 'background: #efe3d2; border-radius: 16px; padding: 18px 22px; margin: 0 0 14px', 'gd-q'),
 ('div', 'font-size: 16px; font-weight: 700; line-height: 1.5', 'gd-qt'), ('span', 'color: #a9471f; margin-right: 6px', 'gd-qn'),
 ('div', 'font-size: 15px; line-height: 1.7; color: #66594a; margin-top: 8px', 'gd-qa'),
 ('div', 'border: 1px solid #e3d3bd; border-radius: 14px; padding: 14px 18px; margin: 12px 0', 'gd-card'),
 ('div', 'display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 6px', 'gd-meta'),
 ('div', 'font-size: 15px; line-height: 1.7; margin-top: 8px', 'gd-ans'), ('div', 'font-size: 15.5px; line-height: 1.65', 'gd-text'),
 ('div', 'font-size: 15.5px; line-height: 1.7; margin-top: 6px', 'gd-text'), ('div', 'font-size: 15px; line-height: 1.65', 'gd-text'),
 ('div', 'font-size: 16px; line-height: 1.6; font-weight: 700', 'gd-qt'), ('div', 'font-weight: 700; font-size: 16px; margin: 22px 0 8px', 'gd-qt gd-gap'),
 ('div', 'font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase', 'gd-label'),
 ('div', 'margin-top: 4px', 'gd-s1'), ('div', 'margin-top: 8px', 'gd-s1'), ('div', 'margin-top: 10px', 'gd-s1'), ('div', 'margin-top: 14px; font-weight: 700', 'gd-qt gd-gap'),
 ('div', 'background: #efe3d2; border-radius: 18px; padding: 18px 22px; margin-top: 14px', 'py-say'),
 ('div', 'background: #fbe6d4; border-left: 4px solid #a9471f', 'gd-note gd-warn'), ('div', 'background: #f6ede1; border-left: 4px solid #8a3716', 'gd-note gd-tip'),
 ('div', 'background: #efe3d2; border-left: 4px solid #e3d3bd', 'gd-note'),
 ('div', 'background: #efe3d2; border-radius: 16px; padding: 1', 'gd-tile'), ('div', 'background: #fffdf9; border: 1px solid #e3d3bd', 'gd-card'),
 ('div', 'font-size: 14px; color: #66594a; margin-top: 6px', 'gd-sub2'), ('div', 'border-top: 1px solid #e3d3bd; margin-top: 26px', 'gd-src'),
 ('div', 'display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px', 'gd-tiles'), ('div', 'display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px', 'gd-tiles gd-t3'),
 ('span', 'font-weight: 700; color: #2f2619', 'gd-lang'), ('span', 'margin-left: auto', 'gd-why'), ('span', 'font-size: 12.5px; color: #66594a', 'gd-sub2'),
 ('span', 'white-space: nowrap', 'gd-nw'), ('span', 'font-size: 13px; color: #a9471f; font-weight: 700', 'gd-hot'), ('span', 'font-size: 13px; color: #a9471e; font-weight: 700', 'gd-hot'),
 ('strong', 'color: #8a3716', 'gd-hot'), ('strong', 'color: #3d6b35', 'gd-ok'), ('strong', 'white-space: nowrap', 'gd-nw'),
 ('strong', 'font-size: 13px; letter-spacing: .12em', 'gd-cap'), ('strong', '', ''),
 ('details', 'border: 1px solid #e3d3bd', 'gd-card'), ('details', '', ''),
 ('div', 'background: #e7dcf0', 'py-say'), ('div', 'display: grid; grid-template-columns: repeat(3, 1fr)', 'gd-tiles gd-t3'),
 ('div', 'display: grid; grid-template-columns: repeat(auto-fit', 'gd-tiles'), ('div', 'font-size: 15px; line-height: 1.7; color: #2f2619', 'gd-text'),
 ('div', 'font-size: 12px; font-weight: 700; letter-spacing: 0.06em', 'gd-label'),
 ('figure', 'margin: 18px 0', 'gd-fig'), ('figcaption', '', ''), ('img', 'display: block; width: 100%', ''),
]
STATS = {}         # guide file -> counts, for the cards on the track pages
LEFT = {}          # styles without a rule: kept inline with theme colours

def restyle(m):
    tag, attrs = m.group(1), m.group(2) or ''
    sm = re.search(r' style="([^"]*)"', attrs)
    if not sm:
        return m.group(0)
    st, rest, cls = sm.group(1), attrs[:sm.start()] + attrs[sm.end():], None
    for t, pre, c in RULES:
        if t == tag and st.startswith(pre):
            cls = c
            break
    if cls is None and tag in PLAIN:
        cls = ''
    if cls is None:
        LEFT[(tag, st)] = LEFT.get((tag, st), 0) + 1
        return f'<{tag}{rest} style="{var(st)}">'
    if cls and ' class="' in rest:
        return f'<{tag}' + rest.replace(' class="', f' class="{cls} ', 1) + '>'
    return f'<{tag}' + (f' class="{cls}"' if cls else '') + f'{rest}>'

# ---------------------------------------------------------------- code blocks
LANG = {'python': 'Python', 'sql': 'SQL', 'java': 'Java', 'bash': 'Shell', 'yaml': 'YAML', 'json': 'JSON', 'hcl': 'Terraform', 'properties': 'Properties',
        'dockerfile': 'Dockerfile', 'scala': 'Scala', 'groovy': 'Groovy', 'sh': 'Shell', 'ini': 'Properties', 'js': 'JavaScript'}
DRAWN = '[─-╿▶▼↓→]'

def detect(t):
    """Language of a block that does not name it. Plain text and drawings return None."""
    n = lambda p: len(re.findall(p, t, re.M))
    if re.search(DRAWN + '{2}', t):
        return None
    lines = len([x for x in t.split('\n') if x.strip()])
    if re.match(r'\s*[\[{]', t) and re.search(r'"[\w$.:@-]+"\s*:', t) and not n(r'^\s*(?:import|from|def)\s'):
        return 'json'
    if n(r'^\s*(?:resource|provider|variable|module|terraform|output|data)\s+(?:"[^"]*"\s*)*\{'):
        return 'hcl'
    if n(r'^FROM \S+[:\w./-]+\s*$') and n(r'^(?:RUN|COPY|CMD|WORKDIR|ENTRYPOINT) '):
        return 'dockerfile'
    sc = {
        'python': 3 * n(r'^\s*(?:import [a-z_]\w*|from [\w.]+ import |def \w+\(|class \w+[^{]*:\s*$|@\w[\w.]*(?:\(|\s*$)|async def )')
                  + 2 * n(r'^\s*(?:for .+ in .+:|if .+:|elif .+:|else:|try:|except.*:|with .+:|while .+:|return\b.*)\s*(?:#.*)?$')
                  + 2 * n(r'^\s*print\(') + n(r'''^\s*[a-z_][\w.\[\]"']*(?:, \w+)* = [^=;\n]*$''') + n(r'^\s*\.\w+\(') + n(r'^[a-z_]\w*\.\w+\([^;{\n]*$'),
        'sql': 3 * n(r'^\s*(?:SELECT|INSERT INTO|CREATE |MERGE INTO|DELETE FROM|ALTER |UPDATE \w+|WITH \w+ AS|COPY |UNLOAD|GRANT |DROP |EXPLAIN|OPTIMIZE |VACUUM |CALL \w|SET \w|SHOW |DESCRIBE )')
               + 2 * n(r'^\s*(?:FROM|WHERE|GROUP BY|ORDER BY|(?:LEFT |INNER |RIGHT |FULL |CROSS )?JOIN|HAVING|WHEN |VALUES|PARTITION BY|USING|ON )\b')
               + (3 * n(r'^\s*(?:select|from|where|with|group by|order by|(?:left |inner )?join)\b') if n(r'^\s*select\b') and n(r'^\s*from\b') else 0),
        'java': 3 * n(r'^\s*(?:public|private|protected) |^\s*import (?:java|org|com|static)[\w.*]*;|^\s*(?:val|const|let) \w+|^\s*(?:pipeline|stage\(.*\)|steps|stages|agent)\s*\{?|=> \{') + n(r';\s*$'),
        'bash': 3 * n(r'^\s*(?:#!/|\$ |(?:sudo |)(?:aws|docker|kubectl|helm|git|pip|curl|cd|mkdir|chmod|export|hdfs|hadoop|spark-submit|databricks|dbt|terraform|airflow|npm|python|apt|apt-get|ssh|java|kafka-[\w-]+|systemctl|gcloud|az|crontab|yum|wget|tar|ls|cat|jps|[\w./-]+\.sh|echo) )'),
        'yaml': 0}
    keys = n(r'^\s*(?:- )*[\w./$"-]+:(?:\s|$)')
    if keys >= 2 and keys >= lines * .5 and not n(r'[;{]\s*$'):
        sc['yaml'] = 3 * keys
    best = None
    for k in ('python', 'sql', 'java', 'bash', 'yaml'):
        if sc[k] >= 2 and (best is None or sc[k] > sc[best]):
            best = k
    if best == 'java':
        if n(r'^\s*(?:pipeline|stage)\b.*\{'):
            return 'groovy'
        if n(r'^\s*val \w+'):
            return 'scala'
    return best

def label(lang, text):
    if lang is None:
        return 'Diagram' if re.search(DRAWN, text) else 'Text'
    if lang == 'python' and re.search(r'\bpyspark\b|\bspark\.(?:read|sql|table|conf|createDataFrame)|\bF\.\w+\(', text):
        return 'PySpark'
    return LANG.get(lang, lang.capitalize())

LONG = 32          # lines; a longer block gets Collapse and Full screen buttons

def code_block(m):
    bar, attrs, body = m.group(1) or '', m.group(2), m.group(3)
    style = (re.search(r'style="([^"]*)"', attrs) or [None, ''])[1]
    text = html.unescape(re.sub(r'<[^>]+>', '', body))
    if 'color: #fcf8f1' not in style:                       # a light box is program output
        return f'{bar}<div class="py-ex gd-out"><pre class="py-o">{body}</pre></div>'
    lang = (re.search(r'data-lang="([^"]+)"', attrs) or [None, None])[1] or detect(text)
    lang = None if lang in ('text', 'txt', 'plain') else lang
    head, note = f'<span>{label(lang, text)}</span>', ''
    if bar:                                                # [status pill] [language] [file name] [note]
        parts = re.findall(r'<span(?: style="([^"]*)")?>(.*?)</span>', re.sub(r'^<div[^>]*>|</div>$', '', bar), re.S)
        assert 3 <= len(parts) <= 4, bar[:400]             # the file name can be missing
        status, name, file, why = parts[0][1], parts[1][1], parts[2][1] if len(parts) == 4 else '', parts[-1][1]
        head = f'<span>{LANG.get(name, name.capitalize())}' + (f' <em>{file}</em>' if file else '') + '</span>'
        note = f'<p class="py-where"><strong>{status}</strong> {why}</p>'
    n = body.strip('\n').count('\n') + 1
    tools = ('<button type="button" class="py-b" data-code="fold" aria-expanded="true" hidden>Collapse</button>'
             '<button type="button" class="py-b" data-code="full" aria-pressed="false" hidden>Full screen</button>') if n > LONG else ''
    wrap = ' gd-wrap' if 'pre-wrap' in style else ''
    dl = f' data-lang="{lang}"' if lang else ''
    return (f'<div class="py-ex"><div class="py-bar">{head}<span>{tools}<button type="button" class="py-b" data-code="copy" hidden>Copy</button></span></div>'
            f'<pre class="py-code{wrap}"{dl}>{body}</pre>{note}</div>')

def svg_colours(m):
    s = re.sub(r'\b(fill|stroke)="(#[0-9a-fA-F]{3,6})"', lambda x: f'{x.group(1)}="{var(x.group(2))}"', m.group(0))
    return s.replace('var(--code)', 'var(--ink)')

def convert(src):
    """Article source -> dict(h1, lead, toc, body)."""
    inner = src[src.index('>', src.index('<doc-page')) + 1:src.rindex('</doc-page>')]
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', inner, re.S)
    lead = re.compile(r'\s*<p[^>]*>(.*?)</p>', re.S).match(inner, h1.end())
    rest = re.sub(r'\s*<div id="mt-meta"[^>]*>.*?</div>', '', inner[lead.end():], count=1, flags=re.S)
    box = re.search(r'<div(?: id="mt-toc")? style="background: [^"]*; border-radius: 20px; padding: 24px 28px; margin-bottom: 48px;">.*?</div>\s*<div[^>]*>(.*?)</div>\s*</div>', rest, re.S)
    assert box and not rest[:box.start()].strip(), 'contents box not found, or text before it'
    toc = re.findall(r'<a href="#([^"]+)"[^>]*>(.*?)</a>', box.group(1), re.S)
    b = rest[box.end():]
    b = re.sub(r'sc-raw-(table|thead|tbody|tfoot|tr|td|th)\b', r'\1', b)
    b = b.replace('<span></span>', '')                      # they kept the old page runtime from changing code
    b = re.sub(r'<svg\b.*?</svg>', svg_colours, b, flags=re.S)
    pres = []
    def keep(m):
        pres.append(code_block(m))
        return f'\x00{len(pres) - 1}\x00'
    b = re.sub(r'(<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center; background: #efe3d2; border-radius: 16px 16px 0 0;[^"]*">(?:(?!</div>).)*</div>)?\s*<pre([^>]*)>(.*?)</pre>', keep, b, flags=re.S)
    def pill(m):
        st, txt = m.group(1), m.group(2)
        lv = LEVEL.get(strip(txt).lower())
        bg = (re.search(r'background: (#\w+)', st) or [None, ''])[1]
        return f'<span class="lvl lvl-{lv}">{txt}</span>' if lv else f'<span class="gd-pill {PILL.get(bg, "gd-0")}">{txt}</span>'
    b = re.sub(r'<span style="(display: inline-block; background: #\w+; color: #\w+; font-size: 11\.5px;[^"]*)">(.*?)</span>', pill, b, flags=re.S)
    b = re.sub(r'<([a-z][a-z0-9]*)((?:\s[^<>]*)?)>', restyle, b)
    b = re.sub(r'<table\b.*?</table>', lambda m: f'<div class="py-tbl">{m.group(0)}</div>', b, flags=re.S)
    b = re.sub(r'\x00(\d+)\x00', lambda m: pres[int(m.group(1))], b)
    # numbered questions can be linked to
    seen, ch = set(re.findall(r' id="([^"]+)"', b)), ['']
    def qid(m):
        if m.group(1):
            ch[0] = m.group(1)
            return m.group(0)
        i = f'{ch[0]}--q{m.group(4) or m.group(5)}'
        if i in seen:
            return m.group(0)
        seen.add(i)
        return f'<div class="{m.group(2)}" id="{i}">{m.group(3)}'
    b = re.sub(r'<h[23] id="([^"]+)"|<div class="(gd-q|gd-card)">(\s*(?:<div class="gd-qt"><span class="gd-qn">Q(\d+)\.|<div class="gd-meta"><strong class="gd-hot">Q(\d+)<))', qid, b)
    return dict(h1=h1.group(1), lead=lead.group(1), toc=toc, body=b.strip())

def code_words(body):
    """Section id -> the names used in its code (functions, options, commands), so that the search box also finds code."""
    out = {}
    for part in re.split(r'(?=<h[23] id=")', body)[1:]:
        i = re.match(r'<h[23] id="([^"]+)"', part).group(1)
        code = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', x)) for x in re.findall(r'<(?:pre|code)\b[^>]*>(.*?)</(?:pre|code)>', part, re.S))
        found = re.findall(r'[A-Za-z_][\w.]{3,28}(?=\()|\b[a-z]+(?:[_.-][a-z0-9]+)+\b|\b[A-Z][A-Z_]{4,}\b', code)
        out[i] = ' '.join(list(dict.fromkeys(x.lower() for x in found if len(x) < 30))[:14])
    return out

def questions(body):
    """[(text, anchor)] of the numbered questions, for the search box."""
    out = []
    for m in re.finditer(r'<div class="(?:gd-q|gd-card)" id="([^"]+)">(.*?)(?=<div class="(?:gd-q|gd-card)" id=|<h2 |\Z)', body, re.S):
        t = re.search(r'<div class="gd-(?:qt|text)">(.*?)</div>', m.group(2), re.S)
        if t:
            out.append((re.sub(r'^Q\d+\.\s*', '', strip(t.group(1)))[:150], m.group(1)))
    return out

# ---------------------------------------------------------------- related practice: only pages that exist
QUIZ = [(r'kafka|kinesis|msk|streaming', 'quizzes/kafka/', 'Kafka quiz'), (r'airflow', 'quizzes/airflow/', 'Airflow quiz'), (r'^databricks|delta lake', 'quizzes/databricks/', 'Databricks quiz'),
        (r'spark', 'quizzes/pyspark/', 'PySpark quiz'), (r'^aws', 'quizzes/aws/', 'AWS quiz'), (r'sql', 'quizzes/sql/', 'SQL quiz'), (r'^python', 'quizzes/python/', 'Python quiz'),
        (r'gen ?ai|generative', 'quizzes/generative-ai/', 'Generative AI quiz'), (r'architect|data lake|warehous|modell?ing|system design', 'quizzes/data-architecture/', 'Data architecture quiz')]
CODING = [(r'sql', 'practice/sql-exercises/', 'SQL exercises'), (r'spark|^databricks', 'practice/spark-cluster-sizing/', 'Cluster sizing')]
PARTS = [(r'interview(?!-ready)|rapid-fire|sample questions|behavioral', 'Interview Questions'), (r'cheat sheet|quick (?:reference|revision)', 'Cheat Sheet'),
         (r'^practice|coding exercises|hands-on', 'Practice Questions'), (r'use case|^project|walkthrough', 'Projects'), (r'troubleshoot', 'Troubleshooting'),
         (r'common mistakes', 'Common Mistakes'), (r'best practices', 'Best Practices')]

def practice_links(name):
    if re.search(r'^python', name, re.I):           # one home for Python practice: sets, exercises, question bank and quiz
        return [('Python practice', 'practice/python/')]
    out = []
    for rules in (CODING, QUIZ):
        for pat, u, text in rules:
            if re.search(pat, name, re.I):
                out.append((text, u))
                break
    return out

def section_tabs(name, page, toc):
    if name == 'DSA for Data Engineers':              # shares its tab bar with the learning-track pages (build_dsaref.py)
        import build_dsaref
        return build_dsaref.guide_tabs()
    out, used = [('Quick Reference', page)], set()
    for pat, text in PARTS:
        for i, t in toc:
            if i not in used and re.search(pat, re.sub(r'^\d+[.)]\s*', '', strip(t)), re.I):
                used.add(i)
                out.append((text, f'#{i}'))
                break
    return out + practice_links(name)

# ---------------------------------------------------------------- page
def side(title, page, toc, subs):
    rows = []
    for n, (i, t) in enumerate(toc, 1):
        s = subs.get(i, [])
        more = f'<button type="button" class="sd-more" aria-expanded="false" aria-label="Sections of {html.escape(strip(t))}" hidden></button>' if len(s) > 1 else ''
        ul = '<ul>' + ''.join(f'<li><a href="#{j}">{x}</a></li>' for j, x in s) + '</ul>' if len(s) > 1 else ''
        name = re.sub(r'^[0-9]+[.)] *', '', t)
        rows.append(f'<li data-ch="{i}"><a href="#{i}"><span>{n}</span> {name}</a>{more}{ul}</li>')
    filt = '<input type="search" class="sd-filter" placeholder="Filter chapters" aria-label="Filter the chapters" hidden><p class="sd-none" role="status" hidden>No matching chapter</p>' if len(toc) >= 12 else ''
    return (f'<nav class="py-side" id="py-side" aria-label="Chapters"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
            f'<h2>{title}</h2>{filt}<ol>{"".join(rows)}</ol></nav>')

H1_END = re.compile(r'(.+?) (Reference|Revision Sheet|Interview Questions|for Data Engineers|Use Case 1|Interview Questions and Practice|with erwin and Databricks)$')

def build(ns, g, index_url):
    """Writes one guide. Returns (reading time in minutes, rows of its sections and questions for the site search)."""
    f, title, desc, _topics, tracks = g[:5]
    url, track = ns['url'], ns['TRACK'][g[4][0]]
    with open(os.path.join(SRC, f), encoding='utf-8') as fh:
        d = convert(ns['add_h3_ids'](ns['recolor'](fh.read(), None, ns['GUIDE_PAL'])))
    page, body, toc, name = url(f), d['body'], d['toc'], f[:-len(' Reference.html')]
    ids = re.findall(r' id="([^"]+)"', body)
    assert all(i in ids for i, _ in toc), (f, [i for i, _ in toc if i not in ids])
    subs, cur = {}, None
    for lv, i, t in re.findall(r'<h([23]) id="([^"]+)"[^>]*>(.*?)</h\1>', body, re.S):
        if lv == '2':
            cur = subs.setdefault(i, [])
        elif cur is not None:
            cur.append((i, html.escape(strip(t), quote=False)))
    # the last words of the title go on the second line in the accent colour, as on the Python page
    h1 = d['h1'].strip()
    m = H1_END.match(h1) or re.match(r'(.+?:) (.+)$', h1)
    if m:
        h1 = f'{m.group(1)} <span>{m.group(2)}</span>'
    minutes = max(1, round(len(strip(re.sub(r'<style[^>]*>.*?</style>', ' ', body, flags=re.S)).split()) / 200))
    n_code, n_sub = body.count('class="py-code'), sum(len(v) for v in subs.values())
    n_q = len(re.findall(r'class="(?:gd-q|gd-card)" id="', body))
    stats = ([f'{len(toc)} chapters'] + ([f'{n_sub} sections'] if n_sub else []) + ([f'{n_code} code examples'] if n_code > 1 else [])
             + ([f'{n_q} questions'] if n_q > 1 else []) + [f'{minutes} min read'])
    STATS[f] = dict(chapters=len(toc), sections=n_sub, code=n_code, questions=n_q, minutes=minutes)
    prac = practice_links(name) or [('Interview prep', 'interview-prep.html')]
    mates = [x for x in ns['GUIDES'] if tracks[0] in x[4]]             # the guides of the same track, in reading order
    at = next(i for i, x in enumerate(mates) if x[0] == f)
    prv, nxt = (mates[at - 1] if at else None), (mates[at + 1] if at + 1 < len(mates) else None)
    pn = ('<nav class="py-pn" aria-label="Guides">' + (f'<a href="{url(prv[0])}"><small>Previous guide</small>{prv[1]}</a>' if prv else '<span></span>')
          + (f'<a class="is-next" href="{url(nxt[0])}"><small>Next guide</small>{nxt[1]}</a>' if nxt else '<span></span>') + '</nav>')
    near = [x for x in mates[max(0, at - 3):at + 5] if x[0] != f][:6]
    follow = ''.join(f'<li data-of="{i}" class="tc-off"><a href="#{j}">{x}</a></li>' for i, v in subs.items() for j, x in v)
    toc_html = ('<aside class="py-toc" aria-label="On this page" data-follow>'
                + (f'<div class="tc-page tc-off"><h2>On this page</h2><ul>{follow}</ul></div>' if follow else '')
                + '<h2>Related guides</h2><ul>' + ''.join(f'<li><a data-ext href="{url(x[0])}">{x[1]}</a></li>' for x in near) + '</ul></aside>')
    mtp = json.dumps({'kind': 'guide', 'url': f, 'title': html.unescape(title), 'track': track['key']}, ensure_ascii=False).replace('</', '<\\/')
    ns['write'](f, f'''{ns['head'](html.escape(html.unescape(title) + ' · ' + ns['SITE']), html.unescape(desc), page=page, guide=g)}
<body class="py-page" data-track="{track['key']}">
{ns['header'](current=track['key'])}
<main id="main" class="py">
  <div class="container">
    {ds.crumbs([('Home', 'index.html'), (track['name'], track['slug'] + '.html'), (title, page)])}
    {ds.tabs(section_tabs(name, page, toc), f'{strip(title)} sections')}
    {ds.toolbar(index_url, near=page)}
    <div class="py-grid has-side has-toc">{side(title, page, toc, subs)}<div class="py-body">
<article class="gd{" mt-paywall" if ns["FREE_GUIDES"] else ""}">
<h1 class="display">{h1}</h1>
<p class="lead">{d["lead"]}</p>
<div class="py-jump"><a class="btn btn-rust" href="#{toc[0][0]}">Start learning</a><a class="btn btn-line" href="{prac[0][1]}">{prac[0][0]}</a></div>
<div id="mt-meta" class="gd-stats">{"".join(f"<span>{x}</span>" for x in stats)}</div>
{body}
</article>
{pn}
    </div>{toc_html}</div>
  </div>
</main>
<script>window.MT_PAGE = {mtp};</script>
{ns['footer'](guide=True)}''')
    rows, words, kind = [], code_words(body), html.unescape(title)
    for i, t in toc:
        n = re.sub(r'^\d+[.)]\s*', '', strip(t))
        rows.append({'t': n, 'k': kind, 'u': f'{page}#{i}', 'w': words.get(i, '')})
        rows += [{'t': html.unescape(x), 'k': kind, 'u': f'{page}#{j}', 'w': words.get(j, '')} for j, x in subs.get(i, [])]
    rows += [{'t': t, 'k': kind, 'u': f'{page}#{i}', 'w': 'interview question'} for t, i in questions(body)]
    return minutes, rows
