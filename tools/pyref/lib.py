"""Parser for the Python reference content files. Standard library only, Python 3.10+ (the daily build runs on it).

content/NN-slug.txt holds one curriculum section:

    #section slug | Title | group            group: reference | packages
    #intro one paragraph
    #env versions line shown at the top of the section
    #revise one quick-revision bullet per line
    #link href | label                        cross-links to other MiTechShots pages
    @@ topic-id | Title | Easy|Intermediate|Advanced|Expert
    %what / %why / %tip  inline text
    %syntax              code lines (Python)
    %code KIND           code lines; KIND is one of
                           run            executed on the reference Python, output recorded
                           aws            executed against moto (an AWS simulator), output recorded
                           spark          executed on local PySpark, output recorded
                           local REASON   needs outside infrastructure: syntax-checked only
                           text LANG      not Python (toml, bash, yaml, sql ...)
    %table               first line = header, cells separated by ' | '
    %bad                 one common mistake per line
    %more                expandable detail (paragraph per line); may be followed by %morecode KIND
    %q                   question || answer, one per line
    %doc                 label | url, one per line
Inline marks: `code`, **bold**, [label](href).
"""
import glob, hashlib, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS = ('Easy', 'Intermediate', 'Advanced', 'Expert')
CODE_KINDS = ('run', 'aws', 'spark', 'local', 'text')

def inline(s):
    out, pos = [], 0
    for m in re.finditer(r'`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)', s):
        out.append(html.escape(s[pos:m.start()], quote=False))
        if m.group(1) is not None:
            out.append(f'<code>{html.escape(m.group(1), quote=False)}</code>')
        elif m.group(2) is not None:
            out.append(f'<strong>{inline(m.group(2))}</strong>')
        else:
            ext = ' rel="noopener"' if m.group(4).startswith('http') else ''
            out.append(f'<a href="{html.escape(m.group(4))}"{ext}>{html.escape(m.group(3), quote=False)}</a>')
        pos = m.end()
    out.append(html.escape(s[pos:], quote=False))
    return ''.join(out)

def code_key(kind, code):
    return hashlib.sha256(f'{kind}\n{code}'.encode('utf-8')).hexdigest()[:16]

def split_cells(line):
    return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\) \| ', line.strip())]

def lines_of(block):
    return [l.strip().removeprefix('- ') for l in block.split('\n') if l.strip()]

def blocks(text, marks):
    """[(tag, argument, body)] for every '%tag argument' block."""
    out = []
    for line in text.split('\n'):
        m = re.match(r'%([a-z]+)(?: (.*))?$', line)
        if m and m.group(1) in marks:
            out.append([m.group(1), (m.group(2) or '').strip(), []])
        elif out:
            out[-1][2].append(line)
        elif line.strip():
            raise ValueError('text before the first %tag: ' + line)
    return [(t, a, '\n'.join(b).strip('\n').rstrip()) for t, a, b in out]

TOPIC_TAGS = ('what', 'why', 'tip', 'syntax', 'code', 'table', 'bad', 'more', 'morecode', 'q', 'doc')

def parse_section(path):
    text = open(path, encoding='utf-8').read().replace('\r\n', '\n')
    head, *topics = re.split(r'^@@ ', text, flags=re.M)
    s = {'file': os.path.basename(path), 'num': int(os.path.basename(path)[:2]), 'intro': '', 'env': '', 'revise': [], 'links': [], 'topics': []}
    mode = None
    for line in head.split('\n'):
        m = re.match(r'#(section|intro|env|revise|link)\b ?(.*)$', line)
        if m:
            mode = m.group(1)
            line = m.group(2)
        if not line.strip():
            continue
        if mode == 'section':
            s['slug'], s['title'], s['group'] = split_cells(line)
        elif mode in ('intro', 'env'):
            s[mode] = (s[mode] + ' ' + line).strip()
        elif mode == 'revise':
            s['revise'].append(line.strip().removeprefix('- '))
        elif mode == 'link':
            s['links'].append(split_cells(line))
    for t in topics:
        first, _, body = t.partition('\n')
        tid, title, level = split_cells(first)
        assert level in LEVELS, (path, first)
        d = {'id': tid, 'title': title, 'level': level, 'parts': []}
        for tag, arg, b in blocks(body, TOPIC_TAGS):
            if tag in ('what', 'why', 'tip'):
                b = (arg + ' ' + b).strip()
            if tag in ('code', 'morecode'):
                kind = arg.split(' ')[0]
                assert kind in CODE_KINDS, (path, tid, arg)
            d['parts'].append((tag, arg, b))
        have = {p[0] for p in d['parts']}
        for need in ('what', 'why', 'bad', 'q', 'doc'):
            assert need in have, f'{path}: {tid} has no %{need}'
        assert have & {'syntax', 'code', 'table'}, (path, tid)
        s['topics'].append(d)
    ids = [t['id'] for t in s['topics']]
    assert len(ids) == len(set(ids)), path
    return s

def sections():
    return [parse_section(p) for p in sorted(glob.glob(os.path.join(HERE, 'content', '[0-9][0-9]-*.txt')))]

# ---------------------------------------------------------------- questions
Q_TAGS = ('ask', 'input', 'output', 'limits', 'fn', 'starter', 'code', 'solution', 'alt', 'altnote', 'tests', 'hidden', 'hint',
          'answer', 'explain', 'time', 'space', 'packages', 'trap')
Q_TYPES = {'code': 'Write the code', 'bug': 'Find the bug', 'optimise': 'Optimise the code', 'de': 'Data engineering problem',
           'component': 'Pipeline component', 'predict': 'Predict the output', 'explain': 'Explain the concept',
           'package': 'Choose the package', 'design': 'Design'}

def parse_questions(path):
    """@@ slug | Title | Level | type | section number | subtopic | de relevance 1-3"""
    text = open(path, encoding='utf-8').read().replace('\r\n', '\n')
    out = []
    for t in re.split(r'^@@ ', text, flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        slug, title, level, typ, sec, sub, rel = split_cells(first)
        assert level in LEVELS and typ in Q_TYPES, first
        q = {'slug': slug, 'title': title, 'level': level, 'type': typ, 'sec': int(sec), 'sub': sub, 'rel': int(rel), 'hints': [], 'traps': []}
        for tag, arg, b in blocks(body, Q_TAGS):
            v = (arg + '\n' + b).strip('\n') if tag in ('starter', 'code', 'solution', 'alt', 'trap', 'tests', 'hidden') else (arg + ' ' + b).strip()
            if tag == 'hint':
                q['hints'].append(v)
            elif tag == 'trap':
                q['traps'].append(v)
            else:
                q[tag] = v
        q['coding'] = 'fn' in q
        assert 'ask' in q, slug
        if q['coding']:
            for need in ('solution', 'tests', 'starter', 'explain', 'time', 'space'):
                assert need in q, f'{slug}: no %{need}'
        else:
            assert 'explain' in q and ('answer' in q or typ == 'predict'), slug
        out.append(q)
    return out

def questions():
    qs = [q for p in sorted(glob.glob(os.path.join(HERE, 'questions', '*.txt'))) for q in parse_questions(p)]
    slugs = [q['slug'] for q in qs]
    dup = {s for s in slugs if slugs.count(s) > 1}
    assert not dup, dup
    return qs

def load_outputs(name='outputs.json'):
    p = os.path.join(HERE, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
