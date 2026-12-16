"""Parser for the two Databricks guides (standard library only; the daily build runs it).

    g = dbxlib.Guide('tools/dbxref')      content of one guide; every reader below reads that folder

content/NN-name.txt   #page slug | Title | tab number | short name     #intro  #revise (lines)  #link href | label
    @@ id | Title | Level
    %what %why %how %when %use %tip %avail %alias   inline text            %best %bad   one point per line
    %code LANG KIND [why not run]      LANG python|sql|yaml|bash|json|hcl|text   KIND run|local|text
    %flow  one diagram row per line: Box: note -> Box     %table  first line is the header
    %more Title + text, then optional %morecode           %q question || answer       %doc url | label
practice/*.txt        @@ slug | Title | Level | tag, tag | ref
    %ask  %data name | schema + one row per line  %setup LANG  %hint  %solution LANG KIND [why]  %alt LANG KIND
    %expect (expected output when the solution is not run: header line, then rows, cells split by |)  %explain  %prod
interview.txt         @@ id | Question | Category | Level | Role | ref        %a answer   %more detail
incidents.txt         @@ id | Title | Component | search words | ref
    %incident %see %error %cause %check %where %now %fix %code LANG %prevent %say
cases.txt             @@ slug | Title | summary | stack     then the tags in C_TAGS
cheats.txt            @@ id | Title | ref    %group title + lines 'code || note'  or %table / %list / %text
Run code: LANG python runs with `spark` (Delta enabled); LANG sql runs statement by statement. The recorder (tools/dbxrec.py)
stores the real output in outputs.json; 'local' code needs Databricks or a service and is only shown.
"""
import ast, glob, hashlib, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pyref'))
import lib as base

inline, lines_of, blocks = base.inline, base.lines_of, base.blocks
LEVELS = ('Beginner', 'Intermediate', 'Advanced', 'Production')
ROLES = ('Data Engineer', 'Senior Data Engineer', 'Data Architect', 'Engineering Manager')
LANGS = ('python', 'sql', 'yaml', 'bash', 'json', 'hcl', 'text', 'scala')
TAGS = ('what', 'why', 'how', 'when', 'use', 'tip', 'avail', 'alias', 'best', 'bad', 'code', 'flow', 'table', 'more', 'morecode', 'q', 'doc')
INLINE_TAGS = ('what', 'why', 'how', 'when', 'use', 'tip', 'avail', 'alias')
I_TAGS = ('incident', 'see', 'error', 'cause', 'check', 'where', 'now', 'fix', 'code', 'prevent', 'say')
C_TAGS = ('req', 'nfr', 'flow', 'tech', 'decisions', 'dataflow', 'model', 'security', 'governance', 'quality', 'scale', 'cost',
          'failure', 'dr', 'tradeoffs', 'code', 'say')

def split_cells(line):
    line = line.strip()
    return [''] + base.split_cells(line[1:]) if line.startswith('| ') else base.split_cells(line)

def key(kind, code):
    return hashlib.sha256(f'{kind}\n{code}'.encode('utf-8')).hexdigest()[:16]

def code_arg(arg):
    """'%code sql run' -> ('sql', 'run', ''); 'python local needs Auto Loader' -> ('python', 'local', 'needs Auto Loader')"""
    parts = (arg or '').split(' ', 2)
    lang = parts[0] or 'text'
    assert lang in LANGS, arg
    kind = parts[1] if len(parts) > 1 else ('text' if lang not in ('python', 'sql') else '')
    assert kind in ('run', 'local', 'text'), arg
    why = parts[2] if len(parts) > 2 else ''
    assert kind != 'local' or why, ('say why it is not run', arg)
    return lang, kind, why

def items(text, n, what):
    for t in re.split(r'^@@ ', text, flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        c = split_cells(first)
        assert len(c) == n, (what, first)
        yield c, body

class Guide:
    def __init__(self, here):
        self.here = os.path.abspath(here)

    def read(self, name):
        p = os.path.join(self.here, name)
        return open(p, encoding='utf-8').read().replace('\r\n', '\n') if os.path.exists(p) else ''

    def setup(self):
        return self.read('setup.sql').strip()

    def pages(self):
        out = []
        for p in sorted(glob.glob(os.path.join(self.here, 'content', '[0-9][0-9]-*.txt'))):
            text = open(p, encoding='utf-8').read().replace('\r\n', '\n')
            head = text.split('\n@@ ', 1)[0]
            s = {'file': os.path.basename(p), 'intro': '', 'revise': [], 'links': [], 'topics': []}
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
                elif mode == 'link':
                    s['links'].append(split_cells(line))
            for (tid, title, level), body in items('\n' + text[len(head):], 3, p):
                assert level in LEVELS, (p, tid)
                parts = []
                for tag, arg, b in blocks(body, TAGS):
                    if tag in INLINE_TAGS:
                        b = (arg + ' ' + b).strip()
                    if tag in ('code', 'morecode'):
                        code_arg(arg)
                    parts.append((tag, arg, b))
                assert any(t == 'what' for t, _, _ in parts), (p, tid, 'needs %what')
                s['topics'].append({'id': tid, 'title': title, 'level': level, 'parts': parts})
            ids = [t['id'] for t in s['topics']]
            assert len(ids) == len(set(ids)), p
            out.append(s)
        return out

    def practice(self):
        out = []
        for p in sorted(glob.glob(os.path.join(self.here, 'practice', '*.txt'))):
            for (slug, title, level, tags, ref), body in items(open(p, encoding='utf-8').read().replace('\r\n', '\n'), 5, p):
                assert level in LEVELS, slug
                q = dict(slug=slug, title=title, level=level, tags=[t.strip() for t in tags.split(',')], ref=ref, data=[], hints=[], setup='', setup_lang='sql')
                for tag, arg, b in blocks(body, ('ask', 'data', 'setup', 'hint', 'solution', 'alt', 'expect', 'explain', 'prod')):
                    if tag == 'data':
                        name, schema = split_cells(arg)
                        q['data'].append((name, schema, [l.strip() for l in b.split('\n') if l.strip()]))
                    elif tag == 'hint':
                        q['hints'].append((arg + ' ' + b).strip())
                    elif tag == 'setup':
                        q['setup'], q['setup_lang'] = b.strip(), (arg or 'sql')
                    elif tag in ('solution', 'alt'):
                        q[tag] = b.strip(); q[tag + '_arg'] = code_arg(arg)
                    elif tag == 'expect':
                        rows = [split_cells(l) for l in b.split('\n') if l.strip()]
                        q['expect'] = rows
                    else:
                        q[tag] = (arg + ' ' + b).strip()
                for need in ('ask', 'solution', 'explain', 'hints', 'prod'):
                    assert q.get(need), (slug, need)
                lang, kind, _ = q['solution_arg']
                assert kind in ('run', 'local'), slug
                assert kind == 'run' or q.get('expect'), (slug, 'a solution that is not run needs %expect')
                q['key'] = key('practice', json.dumps([q['data'], q['setup'], q['solution'], q.get('alt', '')]))
                out.append(q)
        slugs = [q['slug'] for q in out]
        assert len(slugs) == len(set(slugs)), {s for s in slugs if slugs.count(s) > 1}
        return out

    def interview(self):
        out = []
        for (iid, q, cat, level, role, ref), body in items(self.read('interview.txt'), 6, 'interview'):
            assert level in LEVELS and role in ROLES, iid
            d = dict(id=iid, q=q, cat=cat, level=level, role=role, ref=ref, more='')
            for tag, arg, b in blocks(body, ('a', 'more')):
                d[tag] = (arg + '\n' + b).strip()
            assert d.get('a'), iid
            out.append(d)
        ids = [d['id'] for d in out]
        assert len(ids) == len(set(ids)), {i for i in ids if ids.count(i) > 1}
        return out

    def incidents(self):
        out = []
        for (iid, title, comp, words, ref), body in items(self.read('incidents.txt'), 5, 'incidents'):
            d = dict(id=iid, title=title, group=comp, words=words, ref=ref)
            for tag, arg, b in blocks(body, I_TAGS):
                if tag == 'code':
                    d['code'], d['lang'] = b, (arg or 'python')
                else:
                    d[tag] = (arg + '\n' + b).strip()
            for need in I_TAGS:
                assert need == 'code' or d.get(need), (iid, need)
            out.append(d)
        ids = [d['id'] for d in out]
        assert len(ids) == len(set(ids)), {i for i in ids if ids.count(i) > 1}
        return out

    def cases(self):
        out = []
        for (slug, title, summary, stack), body in items(self.read('cases.txt'), 4, 'cases'):
            d = dict(slug=slug, title=title, summary=summary, stack=stack, parts=blocks(body, C_TAGS))
            have = {t for t, _, _ in d['parts']}
            miss = set(C_TAGS) - have - {'code'}
            assert not miss, (slug, miss)
            out.append(d)
        return out

    def cheats(self):
        return [dict(id=cid, title=title, ref=ref, parts=blocks(body, ('group', 'table', 'list', 'text', 'code')))
                for (cid, title, ref), body in items(self.read('cheats.txt'), 3, 'cheats')]

    def outputs(self):
        p = os.path.join(self.here, 'outputs.json')
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

def data_sql(name, schema, rows):
    """CREATE TABLE ... AS VALUES for a small sample table (Delta)."""
    cols, depth, cur = [], 0, ''
    for ch in schema:                                    # split on commas outside <...> and (...), e.g. DECIMAL(8,2)
        depth += ch in '<(' and 1 or ch in '>)' and -1 or 0
        if ch == ',' and depth == 0:
            cols.append(cur.strip()); cur = ''
        else:
            cur += ch
    cols.append(cur.strip())
    vals = ',\n  '.join('(' + r + ')' for r in rows)
    names = ', '.join(c.split()[0] for c in cols)
    casts = ', '.join(f'CAST({c.split()[0]} AS {c.split(None, 1)[1]}) AS {c.split()[0]}' for c in cols)
    return f'CREATE OR REPLACE TABLE {name} AS\nSELECT {casts}\nFROM VALUES\n  {vals}\nAS t({names});'
