"""Parser for the Apache Spark guide (standard library only; the daily build runs it). Formats:

content/NN-name.txt      #page slug | Title | tab number | short name      #intro #revise #link as in tools/pyref
    @@ id | Title | Level
    %what %why %how %when %tip    inline text          %flow   one diagram row per line: Box: note -> Box
    %code [run] | local REASON | text LANG              %table  %bad  %doc (page of the Spark docs | label)
    %more Title  text, then optional %morecode          %q  question || answer
practice/*.txt           @@ slug | Title | Level | tag, tag | page#topic
    %ask  %data name | schema + one row per line  %setup code  %hint  %solution (sets out)  %optimized  %sql  %explain  %local REASON
interview.txt            @@ id | Question | Category | Level | Role | page#topic      %a answer   %more detail
incidents.txt            @@ id | Title | Group | search words | page#topic            %incident %see %error %cause %check %now %fix %code %prevent %say
config.txt               name | purpose | when to change | example | effect | risk | where        (default and version: config.json, from the docs)
cheats.txt               @@ id | Title | page    %group title + lines 'code || note'  or %table / %list
projects.txt             @@ slug | Title | summary | stack   then the tags listed in P_TAGS
"""
import ast, glob, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'pyref'))
import lib as base

inline, lines_of, blocks = base.inline, base.lines_of, base.blocks

def split_cells(line):                     # a line that starts with '|' has an empty first cell
    line = line.strip()
    return [''] + base.split_cells(line[1:]) if line.startswith('| ') else base.split_cells(line)

LEVELS = ('Beginner', 'Intermediate', 'Advanced', 'Production')
SETUP = open(os.path.join(HERE, 'setup.py'), encoding='utf-8').read().replace('\r\n', '\n').strip()
TAGS = ('what', 'why', 'how', 'when', 'tip', 'flow', 'code', 'table', 'bad', 'doc', 'more', 'morecode', 'q')
P_TAGS = ('problem', 'flow', 'data', 'schema', 'rules', 'code', 'test', 'quality', 'errors', 'retry', 'performance', 'sizing', 'discuss', 'note')

def read(name):
    return open(os.path.join(HERE, name), encoding='utf-8').read().replace('\r\n', '\n')

def key(kind, code):
    return hashlib.sha256(f'{kind}\n{code}'.encode('utf-8')).hexdigest()[:16]

def items(text, n, what):
    """[(cells, body)] for every '@@ a | b' block"""
    for t in re.split(r'^@@ ', text, flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        c = split_cells(first)
        assert len(c) == n, (what, first)
        yield c, body

def kind_of(arg):
    k, _, rest = (arg or 'run').partition(' ')
    assert k in ('run', 'local', 'text'), arg
    return k, rest

def pages():
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, 'content', '[0-9][0-9]-*.txt'))):
        text = open(p, encoding='utf-8').read().replace('\r\n', '\n')
        head = text.split('\n@@ ', 1)[0]
        s = {'file': os.path.basename(p), 'intro': '', 'revise': [], 'links': [], 'topics': [], 'data': ''}
        mode = None
        for line in head.split('\n'):
            m = re.match(r'#(page|intro|revise|link)\b ?(.*)$', line)
            if m:
                mode, line = m.group(1), m.group(2)
            if not line.strip():
                continue
            if mode == 'page':
                s['slug'], s['title'], tab, s['short'] = split_cells(line); s['tab'] = int(tab)
            elif mode == 'intro':
                s['intro'] = (s['intro'] + ' ' + line).strip()
            elif mode == 'revise':
                s['revise'].append(line.strip().removeprefix('- '))
            else:
                s['links'].append(split_cells(line))
        for (tid, title, level), body in items('\n' + text[len(head):], 3, p):
            assert level in LEVELS, (p, tid)
            parts = []
            for tag, arg, b in blocks(body, TAGS):
                if tag in ('what', 'why', 'how', 'when', 'tip'):
                    b = (arg + ' ' + b).strip()
                if tag in ('code', 'morecode'):
                    kind_of(arg)
                parts.append((tag, arg, b))
            assert any(t == 'what' for t, _, _ in parts), (p, tid)
            s['topics'].append({'id': tid, 'title': title, 'level': level, 'parts': parts})
        ids = [t['id'] for t in s['topics']]
        assert len(ids) == len(set(ids)), p
        out.append(s)
    return out

# ---------------------------------------------------------------- practice
def data_code(name, schema, rows):
    """createDataFrame call for a small table; dates and timestamps are given as text and cast."""
    cast = [(m.group(1), m.group(2).lower()) for m in re.finditer(r'(\w+) (DATE|TIMESTAMP)\b', schema)]
    plain = re.sub(r'\b(DATE|TIMESTAMP)\b', 'STRING', schema)
    body = ',\n'.join('    (' + r + (',)' if len(ast.literal_eval(f'({r},)')) == 1 else ')') for r in rows)
    code = f'{name} = spark.createDataFrame([\n{body}], "{plain}")'
    if cast:
        code += f'\n{name} = {name}' + ''.join(f'.withColumn("{c}", F.col("{c}").cast("{t}"))' for c, t in cast)
    return code

def practice():
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, 'practice', '*.txt'))):
        for (slug, title, level, tags, ref), body in items(open(p, encoding='utf-8').read().replace('\r\n', '\n'), 5, p):
            assert level in LEVELS, slug
            q = dict(slug=slug, title=title, level=level, tags=[t.strip() for t in tags.split(',')], ref=ref, data=[], hints=[], setup='', local='')
            for tag, arg, b in blocks(body, ('ask', 'data', 'setup', 'hint', 'solution', 'optimized', 'sql', 'explain', 'local')):
                if tag == 'data':
                    name, schema = split_cells(arg)
                    rows = [l.strip() for l in b.split('\n') if l.strip()]
                    q['data'].append((name, schema, rows))
                elif tag == 'hint':
                    q['hints'].append((arg + ' ' + b).strip())
                elif tag in ('setup', 'solution', 'optimized', 'sql'):
                    q[tag] = b; q[tag + '_note'] = arg
                else:
                    q[tag] = (arg + ' ' + b).strip()
            for need in ('ask', 'solution', 'explain', 'hints'):
                assert q.get(need), (slug, need)
            assert q['data'] or q['setup'] or q['local'], slug
            q['prep'] = '\n\n'.join([data_code(*d) for d in q['data']] + ([q['setup']] if q['setup'] else []))
            q['key'] = key('practice', json.dumps([q['prep'], q['solution'], q.get('optimized'), q.get('sql'), q['local']]))
            out.append(q)
    slugs = [q['slug'] for q in out]
    assert len(slugs) == len(set(slugs)), {s for s in slugs if slugs.count(s) > 1}
    return out

ROLES = ('Data Engineer', 'Senior Data Engineer', 'Data Architect')

def interview():
    out = []
    for (iid, q, cat, level, role, ref), body in items(read('interview.txt'), 6, 'interview'):
        assert level in LEVELS and role in ROLES, iid
        d = dict(id=iid, q=q, cat=cat, level=level, role=role, ref=ref, more='')
        for tag, arg, b in blocks(body, ('a', 'more')):
            d[tag] = (arg + '\n' + b).strip()
        assert d.get('a'), iid
        out.append(d)
    assert len({d['id'] for d in out}) == len(out), [d['id'] for d in out if [x['id'] for x in out].count(d['id']) > 1]
    return out

I_TAGS = ('incident', 'see', 'error', 'cause', 'check', 'now', 'fix', 'code', 'prevent', 'say')

def incidents():
    out = []
    for (iid, title, group, words, ref), body in items(read('incidents.txt'), 5, 'incidents'):
        d = dict(id=iid, title=title, group=group, words=words, ref=ref)
        for tag, arg, b in blocks(body, I_TAGS):
            d[tag] = b if tag == 'code' else (arg + '\n' + b).strip()
            if tag == 'code':
                d['lang'] = arg or 'Python'
        for need in I_TAGS:
            assert need == 'code' or d.get(need), (iid, need)
        out.append(d)
    assert len({d['id'] for d in out}) == len(out)
    return out

def config():
    facts, out, group = json.load(open(os.path.join(HERE, 'config.json'), encoding='utf-8')), [], ''
    for line in read('config.txt').split('\n'):
        if line.startswith('#group '):
            group = line[7:].strip()
        elif line.strip():
            c = split_cells(line)
            assert len(c) == 7, line
            assert c[0] in facts, c[0]
            out.append(dict(zip(('name', 'purpose', 'when', 'example', 'effect', 'risk', 'where'), c), group=group, **facts[c[0]]))
    return out

def cheats():
    out = []
    for (cid, title, ref), body in items(read('cheats.txt'), 3, 'cheats'):
        out.append(dict(id=cid, title=title, ref=ref, parts=blocks(body, ('group', 'table', 'list', 'text'))))
    return out

def projects():
    out = []
    for (slug, title, summary, stack), body in items(read('projects.txt'), 4, 'projects'):
        d = dict(slug=slug, title=title, summary=summary, stack=stack, parts=[])
        for tag, arg, b in blocks(body, P_TAGS):
            if tag == 'code':
                kind_of(arg)
            d['parts'].append((tag, arg, b))
        have = {t for t, _, _ in d['parts']}
        assert have >= {'problem', 'flow', 'data', 'schema', 'rules', 'code', 'quality', 'errors', 'retry', 'performance', 'sizing', 'discuss'}, (slug, set(P_TAGS) - have)
        out.append(d)
    return out

def outputs():
    p = os.path.join(HERE, 'outputs.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
