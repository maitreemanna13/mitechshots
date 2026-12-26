"""Parser and checks for the certification course content (tools/awscert/ for AWS, tools/dbxcert/ for Databricks; Src picks the folder).
Standard library only.

Content folder:
  syllabus.txt            official outlines (EXAM / D / T / K / S lines)
  saa/NN-*.txt, sap/NN-*.txt   lesson pages
      #page slug | Title | domain number | short     #intro   #revise (lines)   #link href | label
      @@ id | Title | tasks (1.1, 2.3 or SAP skills 1.1.4) | service ids (comma separated, may be empty)
      %what %why %how %use %avoid %tip                inline text
      %features %security %resilience %performance %pricing %limits %mistakes %traps %best   one point per line
      %keywords  comma separated        %flow  diagram rows 'Box: note -> Box'      %table  first line is the header
      %code LANG [title]  (CLI, JSON policy, IaC: shown, never run here)              %scenario  question || answer (lines)
      %deep Title + text (Deep dive)   %internals text   %example text   %prod text      %check  see QUESTION below
      %input [caption] / %output [caption]  a table (first line is the header): sample input and expected result
      %exercise LANG | Kind | Prompt   starter code, a line '---', the solution, optionally '---' and an explanation
      %see refs (lines 'ref | label')  %doc url | label
  services.txt (Databricks: features.txt + features/)            @@ id | Name | category | levels (A, P or A,P) | tasks
      %purpose one line  %card existing guide 'File.html#anchor' (optional)  then any lesson tag, plus
      %related ids  %quiz words used to filter its quiz
  compare.txt             @@ id | Title | group | service ids     %table  %choose (lines)  %decide table  %traps  %see
  decoder.txt             @@ id | Requirement     %meaning %services %conditions %misleading %example (QUESTION) %reasoning
  patterns.txt            @@ slug | Title | levels | service ids  %req %flow %dataflow %services(table) %alt %security %scale
                          %avail %cost %failure %question (QUESTION)
  labs/*.txt              @@ slug | Title | exam | minutes | cost class (free|low|paid|sim) | tasks
                          %objective %flow %prereq %cost %perms(code) %steps %cli(code) %expect %validate %trouble %cleanup %check
  questions/*.txt, mocks/*.txt   QUESTION records:
      @@ id | exam | task | service ids | Easy|Medium|Hard | single|multi | tags
      %problem %req %constraints (scenarios)   %q stem   %code LANG (optional, shown under the stem)   %o one option per line, '* ' marks a correct one
      %why why the answer is right   %wrong one line per wrong option, in option order   %arch %kw %ref lesson ref %doc url | label
  cheats.txt              @@ id | Title | exams | ref     %group / %table / %list / %text / %code
"""
import glob, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pyref'))
import lib as base

inline, lines_of, blocks = base.inline, base.lines_of, base.blocks
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'awscert')
POINT_TAGS = ('features', 'security', 'resilience', 'performance', 'pricing', 'limits', 'mistakes', 'traps', 'best')
INLINE_TAGS = ('what', 'why', 'how', 'use', 'avoid', 'tip', 'purpose', 'internals', 'example', 'prod', 'keywords', 'card', 'quiz', 'related')
TOPIC_TAGS = INLINE_TAGS + POINT_TAGS + ('flow', 'table', 'code', 'input', 'output', 'exercise', 'scenario', 'deep', 'check', 'see', 'doc')
Q_TAGS = ('problem', 'req', 'constraints', 'q', 'code', 'o', 'why', 'wrong', 'arch', 'tip', 'kw', 'ref', 'doc')
ARG_TAGS = ('code', 'deep', 'perms', 'cli', 'input', 'output', 'exercise')     # the argument is a title, caption or language, not content
DIFF = ('Easy', 'Medium', 'Hard')
EXAMS = ('saa', 'sap')
LAB_COSTS = ('free', 'low', 'paid', 'sim')


class Src:
    """Where one course family keeps its content: the folder, its exam codes and its lab cost classes.
    The AWS courses use the defaults; the Databricks courses (tools/dbxcert/) pass their own."""
    def __init__(self, here=HERE, exams=EXAMS, lab_costs=LAB_COSTS):
        self.here, self.exams, self.lab_costs = here, exams, lab_costs


AWS = Src()


def cells(line):
    return [c.strip() for c in base.split_cells(line.strip())]


def items(text, n, what):
    for t in re.split(r'^@@ ', text, flags=re.M)[1:]:
        first, _, body = t.partition('\n')
        c = cells(first)
        assert len(c) == n, (what, n, first)
        yield c, body


def read(name, src=AWS):
    p = os.path.join(src.here, name)
    return open(p, encoding='utf-8').read().replace('\r\n', '\n') if os.path.exists(p) else ''


def strict(body, tags, where):
    """Reject %tag lines the format does not know (they would otherwise be merged silently into the previous block)."""
    bad = sorted({m for m in re.findall(r'^%([a-z]+)\b', body, re.M) if m not in tags})
    assert not bad, (where, 'unknown tags', bad)


def parts_of(body, tags, where):
    strict(body, tags, where)
    out = []
    for tag, arg, b in blocks(body, tags):
        if tag in INLINE_TAGS:
            b = (arg + ' ' + b).strip()
            arg = ''
        elif tag not in ARG_TAGS and arg:       # '%doc url | label' on one line counts as the first body line
            b = arg + '\n' + b
            arg = ''
        out.append((tag, arg.strip(), unescape(b.strip('\n'))))
    return out


def unescape(b):
    """A body line that must start with a literal % (a notebook magic such as %pip) is written \\% in the source."""
    return re.sub(r'^\\%', '%', b, flags=re.M)


def as_dict(parts):
    d = {}
    for tag, arg, b in parts:
        d.setdefault(tag, []).append((arg, b))
    return d


# ---------------------------------------------------------------- syllabus
def syllabus(src=AWS):
    """{'saa': {'name', 'guide', 'domains': [{'id', 'name', 'weight', 'tasks': [{'id', 'title', 'know': [], 'skills': [(id, text)]}]}]}}"""
    out, ex, dom, task = {}, None, None, None
    for line in read('syllabus.txt', src).split('\n'):
        if not line.strip() or line.startswith('#'):
            continue
        kind, _, rest = line.partition(' ')
        c = cells(rest)
        if kind == 'EXAM':
            ex = out[c[0]] = {'code': c[0], 'name': c[1], 'guide': c[2], 'domains': []}
        elif kind == 'D':
            dom = {'id': c[0], 'name': c[1], 'weight': int(c[2]), 'tasks': []}; ex['domains'].append(dom)
        elif kind == 'T':
            task = {'id': c[0], 'title': c[1], 'know': [], 'skills': []}; dom['tasks'].append(task)
        elif kind == 'K':
            task['know'].append(rest.strip())
        elif kind == 'S':
            task['skills'].append((c[0], c[1]) if len(c) == 2 else ('', rest.strip()))
    for e in out.values():
        assert sum(d['weight'] for d in e['domains']) == 100, e['code']
    return out


def task_ids(syl, exam):
    """Every task id and every numbered skill id of one exam."""
    ids = set()
    for d in syl[exam]['domains']:
        for t in d['tasks']:
            ids.add(t['id'])
            ids.update(s for s, _ in t['skills'] if s)
    return ids


# ---------------------------------------------------------------- lessons
def lessons(exam, src=AWS):
    out = []
    for p in sorted(glob.glob(os.path.join(src.here, exam, '[0-9][0-9]-*.txt'))):
        text = open(p, encoding='utf-8').read().replace('\r\n', '\n')
        head = text.split('\n@@ ', 1)[0]
        s = {'file': f'{exam}/{os.path.basename(p)}', 'exam': exam, 'intro': '', 'revise': [], 'links': [], 'topics': []}
        mode = None
        for line in head.split('\n'):
            m = re.match(r'#(page|intro|revise|link)\b ?(.*)$', line)
            if m:
                mode, line = m.group(1), m.group(2)
            if not line.strip():
                continue
            if mode == 'page':
                s['slug'], s['title'], dom, s['short'] = cells(line); s['domain'] = int(dom)
            elif mode == 'intro':
                s['intro'] = (s['intro'] + ' ' + line).strip()
            elif mode == 'revise':
                s['revise'].append(line.strip().removeprefix('- '))
            elif mode == 'link':
                s['links'].append(cells(line))
        for (tid, title, tasks, svcs), body in items('\n' + text[len(head):], 4, p):
            parts = parts_of(body, TOPIC_TAGS, (p, tid))
            assert any(t == 'what' for t, _, _ in parts), (p, tid, 'needs %what')
            s['topics'].append({'id': tid, 'title': title, 'tasks': split_list(tasks), 'svcs': split_list(svcs), 'parts': parts, 'x': as_dict(parts)})
        ids = [t['id'] for t in s['topics']]
        assert len(ids) == len(set(ids)), p
        out.append(s)
    return out


def split_list(x):
    return [y.strip() for y in re.split(r'[,;]', x or '') if y.strip()]


# ---------------------------------------------------------------- questions
def parse_check(b):
    """'%check question || A ;; *B ;; C || explanation' (one per line) -> [(q, options, answers, explain)]"""
    out = []
    for l in lines_of(b):
        q, opts, why = [x.strip() for x in l.split(' || ')]
        o = [x.strip() for x in opts.split(';;')]
        ans = [i for i, x in enumerate(o) if x.startswith('*')]
        assert ans, ('check needs a * answer', l)
        out.append((q, [x.lstrip('*').strip() for x in o], ans, why))
    return out


def questions(path_glob, kind, src=AWS):
    """QUESTION records from every file matching path_glob (relative to the content folder)."""
    out = []
    for p in sorted(glob.glob(os.path.join(src.here, path_glob))):
        for (qid, exam, task, svcs, diff, typ, tags), body in items(open(p, encoding='utf-8').read().replace('\r\n', '\n'), 7, p):
            assert exam in src.exams and diff in DIFF and typ in ('single', 'multi'), (p, qid)
            d = {'id': qid, 'exam': exam, 'task': task, 'svcs': split_list(svcs), 'diff': diff, 'type': typ, 'tags': split_list(tags),
                 'file': os.path.relpath(p, os.path.dirname(src.here)).replace('\\', '/'), 'kind': kind}
            strict(body, Q_TAGS, (p, qid))
            for tag, arg, b in blocks(body, Q_TAGS):
                d[tag] = (arg + '\n' + b).strip() if tag not in ('o', 'wrong', 'req', 'constraints') else b.strip('\n')
                if tag in ('o', 'wrong', 'req', 'constraints'):
                    d[tag] = [x for x in lines_of((arg + '\n' + b).strip())]
                if tag == 'code':                    # '%code sql' then the code: shown under the question
                    d[tag] = {'lang': arg.strip() or 'text', 'body': unescape(b.strip('\n'))}
            for need in ('q', 'o', 'why', 'wrong'):
                assert d.get(need), (p, qid, need)
            d['answer'] = [i for i, x in enumerate(d['o']) if x.startswith('* ')]
            d['o'] = [x[2:] if x.startswith('* ') else x for x in d['o']]
            n, a = len(d['o']), len(d['answer'])
            if typ == 'single':
                assert n == 4 and a == 1, (p, qid, 'single: 4 options, 1 answer')
            else:
                assert n >= 5 and a >= 2, (p, qid, 'multi: 5+ options, 2+ answers')
            assert len(d['wrong']) == n - a, (p, qid, f'%wrong needs {n - a} lines, one per wrong option')
            d['docs'] = [cells(l) for l in lines_of(d.get('doc', ''))]
            out.append(d)
    return out


# ---------------------------------------------------------------- shared material
def services(src=AWS, name='services'):
    out = []
    text = read(name + '.txt', src) + ''.join('\n' + open(f, encoding='utf-8').read().replace('\r\n', '\n') for f in sorted(glob.glob(os.path.join(src.here, name, '*.txt'))))
    for (sid, name, cat, levels, tasks), body in items(text, 5, 'services'):
        parts = parts_of(body, TOPIC_TAGS, sid)
        d = {'id': sid, 'name': name, 'cat': cat, 'levels': split_list(levels), 'tasks': split_list(tasks), 'parts': parts, 'x': as_dict(parts)}
        assert set(d['levels']) <= {'A', 'P'} and d['levels'], sid
        assert d['x'].get('purpose'), (sid, 'needs %purpose')
        assert d['x'].get('doc'), (sid, 'needs %doc')
        out.append(d)
    ids = [d['id'] for d in out]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    return out


def simple(name, n, tags, src=AWS):
    out = []
    for c, body in items(read(name, src), n, name):
        parts = parts_of(body, tags, c[0])
        out.append({'head': c, 'parts': parts, 'x': as_dict(parts)})
    return out


def compares(src=AWS):
    return simple('compare.txt', 4, ('table', 'choose', 'decide', 'traps', 'see'), src)


def decoder(src=AWS):
    return simple('decoder.txt', 2, ('match', 'meaning', 'services', 'conditions', 'misleading', 'example', 'reasoning', 'see', 'doc'), src)


def patterns(src=AWS):
    return simple('patterns.txt', 4, ('req', 'flow', 'dataflow', 'services', 'alt', 'security', 'scale', 'avail', 'cost', 'failure', 'question', 'see'), src)


LAB_TAGS = ('objective', 'level', 'flow', 'prereq', 'data', 'cost', 'perms', 'steps', 'cli', 'expect', 'validate', 'trouble', 'cleanup', 'check', 'see')


def labs(src=AWS):
    out = []
    for p in sorted(glob.glob(os.path.join(src.here, 'labs', '*.txt'))):
        for c, body in items(open(p, encoding='utf-8').read().replace('\r\n', '\n'), 6, p):
            parts = parts_of(body, LAB_TAGS, c[0])
            x = as_dict(parts)
            for need in ('objective', 'flow', 'prereq', 'cost', 'steps', 'expect', 'validate', 'trouble', 'cleanup', 'check'):
                assert x.get(need), (c[0], need)
            assert c[2] in src.exams and c[4] in src.lab_costs, c
            out.append({'head': c, 'parts': parts, 'x': x})
    return out


def cheats(src=AWS):
    return [dict(id=cid, title=title, exams=split_list(ex), ref=ref, parts=[(t, a, unescape(b)) for t, a, b in blocks(body, ('group', 'table', 'list', 'text', 'code'))])
            for (cid, title, ex, ref), body in items(read('cheats.txt', src), 4, 'cheats')]
