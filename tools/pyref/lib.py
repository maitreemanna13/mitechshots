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
Q_TAGS = ('ask', 'input', 'output', 'limits', 'fn', 'starter', 'code', 'setup', 'solution', 'alt', 'altnote', 'tests', 'hidden', 'hint',
          'answer', 'explain', 'time', 'space', 'packages', 'trap', 'local')
Q_TYPES = {'code': 'Write the code', 'bug': 'Find the bug', 'optimise': 'Optimise the code', 'de': 'Data engineering problem',
           'component': 'Pipeline component', 'predict': 'Predict the output', 'explain': 'Explain the concept',
           'package': 'Choose the package', 'design': 'Design'}
Q_ASK = {'predict': 'What does this code print?', 'bug': 'What is wrong with this code, and how do you fix it?',
         'optimise': 'The result is right, but the code is slow or wasteful. How do you improve it?'}
Q_CODE = ('starter', 'code', 'setup', 'solution', 'alt', 'trap', 'tests', 'hidden')

def parse_questions(path):
    """questions/*.txt. One question:

    @@ slug | Title | Level | type | section number | topic id in that section | de relevance 1-3
    %ask            statement (a default exists for predict, bug and optimise)
    A coding question has %fn (names the learner must define) and is checked in the browser:
    %input %output %limits   input format, expected output, constraints
    %starter %solution       code
    %setup                   code that runs after the learner's code and before the tests (sample data, stand-ins); shown to the learner
    %tests / %hidden         one Python expression per line; the expected value is recorded from %solution
    %alt %altnote            another solution, must pass the same tests
    %trap                    a typical wrong answer, must fail at least one test
    %packages                Pyodide packages to load      %local REASON   not runnable in the browser
    Others have %code (run and recorded for 'predict'), %answer, and optionally %solution (fixed code, is run) and %explain.
    """
    text = open(path, encoding='utf-8').read().replace('\r\n', '\n')
    out = []
    for t in re.split(r'^@@ ', text, flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        cells = split_cells(first)
        assert len(cells) == 7, (path, first)
        slug, title, level, typ, sec, topic, rel = cells
        assert level in LEVELS and typ in Q_TYPES, first
        q = {'slug': slug, 'title': title, 'level': level, 'type': typ, 'sec': int(sec), 'topic': topic, 'rel': int(rel), 'hints': [], 'traps': []}
        for tag, arg, b in blocks(body, Q_TAGS):
            v = (arg + '\n' + b).strip('\n') if tag in Q_CODE else (arg + ' ' + b).strip()
            if tag == 'hint':
                q['hints'].append(v)
            elif tag == 'trap':
                q['traps'].append(v)
            else:
                assert tag not in q, (slug, tag)
                q[tag] = v
        for tag in ('tests', 'hidden'):
            q[tag] = [l.strip() for l in q.get(tag, '').split('\n') if l.strip()]
        q['packages'] = q.get('packages', '').split()
        q['coding'] = 'fn' in q
        q.setdefault('ask', Q_ASK.get(typ))
        assert q['ask'], slug
        if q['coding']:
            for need in ('input', 'output', 'limits', 'solution', 'tests', 'starter', 'explain', 'time', 'space'):
                assert q.get(need), f'{slug}: no %{need}'
            assert q['hints'], f'{slug}: no %hint'
        else:
            assert q.get('answer') or (typ == 'predict' and q.get('explain')), slug
            assert typ not in ('predict', 'bug', 'optimise') or q.get('code'), slug
        out.append(q)
    return out

def questions():
    qs = [q for p in sorted(glob.glob(os.path.join(HERE, 'questions', '*.txt'))) for q in parse_questions(p)]
    slugs = [q['slug'] for q in qs]
    dup = {s for s in slugs if slugs.count(s) > 1}
    assert not dup, dup
    return qs

def question_key(q):
    return code_key('q', json.dumps([q.get(k) for k in ('type', 'fn', 'code', 'setup', 'solution', 'alt', 'tests', 'hidden', 'traps', 'starter')]))

def load_outputs(name='outputs.json'):
    p = os.path.join(HERE, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

# ---------------------------------------------------------------- cheat sheets, package table, interview
def cheats():
    """cheats.txt: '@@ id | Title | section slug | run|aws|spark|check', %setup code, %group title, then lines 'code || note'.
    '\\\\n' in the code is a line break. A note '= value' is the expected result and is verified by crecord.py."""
    out = []
    for t in re.split(r'^@@ ', open(os.path.join(HERE, 'cheats.txt'), encoding='utf-8').read().replace('\r\n', '\n'), flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        cid, title, sec, mode = split_cells(first)
        c = {'id': cid, 'title': title, 'sec': sec, 'mode': mode, 'setup': '', 'groups': []}
        for tag, arg, b in blocks(body, ('setup', 'group')):
            if tag == 'setup':
                c['setup'] = b
                continue
            rows = []
            for line in b.split('\n'):
                if line.strip():
                    code, sep, note = line.rpartition(' || ')
                    assert sep, (cid, line)
                    rows.append((re.sub(r'\\n(?= {4}|except|else|finally|class |def |@|$)', '\n', code.strip()), note.strip()))
            c['groups'].append((arg, rows))
        out.append(c)
    return out

def packages():
    groups = []
    for line in open(os.path.join(HERE, 'packages.txt'), encoding='utf-8').read().splitlines():
        if line.startswith('#group '):
            groups.append((line[7:].strip(), []))
        elif line.strip():
            cells = split_cells(line)
            assert len(cells) == 6, line
            groups[-1][1].append(cells)
    return groups

ROLES = ('Python Developer', 'Data Engineer', 'Senior Data Engineer', 'Lead Data Engineer', 'Data Architect')

def interview():
    out = []
    for t in re.split(r'^@@ ', open(os.path.join(HERE, 'interview.txt'), encoding='utf-8').read().replace('\r\n', '\n'), flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        iid, title, role, topic = split_cells(first)
        assert role in ROLES, first
        d = {'id': iid, 'title': title, 'role': role, 'topic': topic, 'code': '', 'follow': []}
        for tag, arg, b in blocks(body, ('answer', 'code', 'follow')):
            if tag == 'follow':
                d['follow'].append((arg + ' ' + b).strip().split(' || '))
            else:
                d[tag] = b if tag == 'code' else (arg + ' ' + b).strip()
        out.append(d)
    return out
