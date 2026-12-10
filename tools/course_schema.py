"""Content schema and validator for course chapters (tools/courses/<course>/ch_*.py).

A chapter module defines CHAPTER, a dict. The build refuses a review or published chapter that breaks any rule
here, so a missing scenario field, a question without a solution or an unlabelled code block cannot reach a page.

Code blocks are dicts: {'lang': 'python' | 'sql' | 'yaml' | 'text' | 'bash' | 'markdown', 'src': ... or 'file': ...,
'status': 'tested' | 'illustrative' | 'untested', 'title': ...}. 'file' points into tools/course_code/ and must
have been run by tools/test_course_code.py; its recorded output can be shown with 'output': '<lab>/<name>'.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

SCENARIO_FIELDS = [
    ('context', 'Business context'), ('architecture', 'Existing architecture'),
    ('volume', 'Data volume and workload'), ('problem', 'Problem statement'),
    ('symptoms', 'Symptoms and evidence'), ('impact', 'Business impact'),
    ('investigation', 'Investigation'), ('root_cause', 'Root cause'),
    ('mitigation', 'Immediate mitigation'), ('solution', 'Permanent solution'),
    ('steps', 'Implementation steps'), ('code', 'Code or configuration'),
    ('alternatives', 'Alternative approaches'), ('tradeoffs', 'Trade-offs'),
    ('validation', 'Validation and testing'), ('monitoring', 'Monitoring and prevention'),
    ('interview', 'Interview-ready explanation'),
]
Q_LEVELS = [('Easy', 4), ('Intermediate', 4), ('Advanced', 4), ('Expert', 3)]
Q_FORMATS = {'Conceptual', 'Scenario', 'Multiple choice', 'Coding', 'Debugging', 'SQL', 'PySpark', 'Configuration',
             'Architecture design', 'Technology selection', 'Open-ended'}
CODE_STATUS = {'tested', 'illustrative', 'untested'}
CODE_LANGS = {'python', 'sql', 'yaml', 'text', 'bash', 'markdown', 'json'}
REVISION_KEYS = ['notes', 'terms', 'configs', 'practices', 'talking']


def _code_errors(where, c):
    e = []
    if not isinstance(c, dict):
        return [f'{where}: code must be a dict']
    if c.get('lang') not in CODE_LANGS:
        e.append(f'{where}: code lang must be one of {sorted(CODE_LANGS)}')
    if c.get('status') not in CODE_STATUS:
        e.append(f'{where}: code status must be tested, illustrative or untested')
    if bool(c.get('src')) == bool(c.get('file')):
        e.append(f'{where}: code needs exactly one of src or file')
    if c.get('file') and not os.path.exists(os.path.join(HERE, 'course_code', c['file'])):
        e.append(f'{where}: no file course_code/{c["file"]}')
    if c.get('file') and c.get('status') != 'tested':
        e.append(f'{where}: lab files are run by test_course_code.py, so mark them tested')
    if c.get('output'):
        lab, name = c['output'].split('/')
        if not os.path.exists(os.path.join(HERE, 'course_code', lab, 'expected', name + '.out')):
            e.append(f'{where}: no recorded output {c["output"]} (run tools/test_course_code.py)')
    return e


def validate(ch, chapter_refs):
    """Returns a list of problems. chapter_refs: set of 'module/chapter' slugs that exist in the catalogue."""
    e = []
    need = ['slug', 'title', 'description', 'level', 'prerequisites', 'objectives', 'why', 'roles', 'outcomes',
            'concepts', 'diagrams', 'lab', 'scenarios', 'questions', 'mistakes', 'decision', 'assessment', 'revision', 'references',
            'versions', 'updated', 'reviewed', 'version', 'lab_minutes']
    e += [f'missing {k}' for k in need if k not in ch]
    if e:
        return e
    if not 50 <= len(ch['description']) <= 160:
        e.append(f'description is {len(ch["description"])} characters (50 to 160)')
    if ch['level'] not in ('F', 'I', 'A', 'E'):
        e.append('level must be F, I, A or E')
    for k in ('simple', 'intermediate', 'advanced', 'architect'):
        if not ch['concepts'].get(k):
            e.append(f'concepts.{k} missing')
    for d in ch['diagrams']:
        for k in ('id', 'title', 'svg', 'caption'):
            if not d.get(k):
                e.append(f'diagram {d.get("id")}: missing {k}')
        if '<title' not in d.get('svg', '') or 'role="img"' not in d.get('svg', ''):
            e.append(f'diagram {d.get("id")}: svg needs role="img" and a <title> for screen readers')
    for i, c in enumerate(ch['lab'].get('code', [])):
        e += _code_errors(f'lab code {i + 1}', c)
    if len(ch['scenarios']) < 3:
        e.append('at least 3 scenarios')
    ids = set()
    for s in ch['scenarios']:
        for k in ('id', 'title', 'industry', 'kind'):
            if not s.get(k):
                e.append(f'scenario {s.get("id")}: missing {k}')
        for k, _ in SCENARIO_FIELDS:
            if not s.get(k):
                e.append(f'scenario {s.get("id")}: missing {k}')
        if isinstance(s.get('code'), dict):
            e += _code_errors(f'scenario {s.get("id")}', s['code'])
        ids.add(s.get('id'))
    qs = ch['questions']
    for lv, n in Q_LEVELS:
        have = sum(1 for q in qs if q.get('level') == lv)
        if have < n:
            e.append(f'{lv} questions: {have}, need at least {n}')
    for q in qs:
        where = f'question {q.get("id")}'
        for k in ('id', 'level', 'tags', 'format', 'q', 'hint', 'solution', 'why', 'mistakes', 'interview', 'related'):
            if not q.get(k):
                e.append(f'{where}: missing {k}')
        if q.get('format') not in Q_FORMATS:
            e.append(f'{where}: format {q.get("format")!r} unknown')
        if q.get('format') in ('Coding', 'SQL', 'PySpark') and not q.get('output'):
            e.append(f'{where}: coding questions need expected output')
        if q.get('format') == 'Multiple choice':
            if not q.get('options') or not isinstance(q.get('answer'), int):
                e.append(f'{where}: multiple choice needs options and answer index')
        if isinstance(q.get('code'), dict):
            e += _code_errors(where, q['code'])
        for r in q.get('related', []):
            if r.startswith('#'):
                continue
            if r.split('#')[0] not in chapter_refs:
                e.append(f'{where}: related {r} is not a chapter')
        if q.get('id') in ids:
            e.append(f'{where}: duplicate id')
        ids.add(q.get('id'))
    for m in ch['mistakes']:
        for k in ('title', 'why', 'detect', 'instead', 'caveat'):
            if not m.get(k):
                e.append(f'mistake {m.get("title")}: missing {k}')
    d = ch['decision']
    if not d.get('intro') or len(d.get('rows', [])) < 4 or any(len(r) != 3 for r in d['rows']):
        e.append('decision guide needs intro and 4+ rows of (situation, choice, why)')
    for k in ('goal', 'setup', 'steps', 'code', 'verify', 'extend'):
        if not ch['lab'].get(k):
            e.append(f'lab.{k} missing')
    if len(ch['mistakes']) < 3:
        e.append('at least 3 common mistakes')
    a = ch['assessment']
    if len(a.get('quiz', [])) < 6:
        e.append('assessment needs at least 6 quiz questions')
    for i, z in enumerate(a.get('quiz', [])):
        if not (z.get('q') and len(z.get('options', [])) >= 3 and isinstance(z.get('answer'), int)
                and z.get('explain') and z.get('topic')):
            e.append(f'assessment question {i + 1}: needs q, 3+ options, answer, explain, topic')
        if z.get('q') in {q.get('q') for q in qs}:
            e.append(f'assessment question {i + 1}: repeats a practice question')
    for k in ('assignment', 'scoring', 'pass_mark'):
        if not a.get(k):
            e.append(f'assessment.{k} missing')
    for k in REVISION_KEYS:
        if not ch['revision'].get(k):
            e.append(f'revision.{k} missing')
    if len(ch['references']) < 3:
        e.append('at least 3 references')
    for r in ch['references']:
        if not (r.get('title') and re.match(r'https://', r.get('url', ''))):
            e.append(f'reference {r.get("title")}: needs title and https url')
    for k in ('updated', 'reviewed'):
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', ch[k]):
            e.append(f'{k} must be YYYY-MM-DD')
    return e
