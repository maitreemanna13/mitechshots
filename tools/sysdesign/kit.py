"""Building blocks for the System Design track pages (tools/build_sysdesign.py).

Text uses the site's inline markup: `code`, **bold** and [label](url); everything else is escaped. Internal links are
root-relative without a leading slash (the pages use <base href="/">).

Every Python example runs in a fresh namespace when the site is built and its real output is shown; a failing assertion stops
the build, so no untested Python ships. SQL, PySpark, configuration and API contracts are shown as 'not run here' with the
reason, never as executed.
"""
import contextlib
import html
import io
import os
import re
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from pyref.lib import inline           # noqa: E402

esc = lambda s: html.escape(s, quote=False)
STATS = {'run': 0, 'untested': 0, 'case studies': 0, 'LLD problems': 0, 'questions': 0, 'scenarios': 0, 'mocks': 0, 'exercises': 0,
         'diagrams': 0}
LEVELS = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Expert': 4, 'Easy': 1, 'Medium': 2, 'Hard': 3}

# guides and pages elsewhere on the site, for cross-links (checked by tools/check_links.py after the build)
SITE = {
    'dsa': 'DSA%20for%20Data%20Engineers%20Reference.html',
    'dsa-classical': 'dsa/classical/',
    'dsa-distributed': 'dsa/distributed/',
    'dsa-internals': 'dsa/platform-internals/',
    'db': 'Database%20Systems%20Reference.html',
    'dwh': 'Data%20Warehousing%20Deep%20Dive%20Reference.html',
    'de-design': 'Data%20Engineering%20System%20Design%20Reference.html',
    'arch': 'Data%20Architecture%20Patterns%20Reference.html',
    'architect': 'Data%20Architect%20Reference.html',
    'modelling': 'Data%20Modelling%20Reference.html',
    'spark': 'Apache%20Spark%20Reference.html',
    'databricks': 'Spark%20Databricks%20Reference.html',
    'dbx-adv': 'Databricks%20Advanced%20Reference.html',
    'delta': 'Delta%20Lake%20Reference.html',
    'iceberg': 'Apache%20Iceberg%20Reference.html',
    'hudi': 'Apache%20Hudi%20Reference.html',
    'kafka': 'Streaming%20Kafka%20Kinesis%20Reference.html',
    'stream-arch': 'Streaming%20Architecture%20Reference.html',
    'stream-trouble': 'Streaming%20Troubleshooting%20Reference.html',
    'kinesis': 'AWS%20Kinesis%20Reference.html',
    'sqs': 'AWS%20SQS%20Reference.html',
    'sns': 'AWS%20SNS%20EventBridge%20Reference.html',
    'msk': 'AWS%20MSK%20Reference.html',
    'dynamodb': 'AWS%20DynamoDB%20Reference.html',
    'rds': 'AWS%20RDS%20Aurora%20Reference.html',
    's3': 'AWS%20S3%20Reference.html',
    'glue': 'AWS%20Glue%20Reference.html',
    'emr': 'AWS%20EMR%20Reference.html',
    'redshift': 'AWS%20Redshift%20Reference.html',
    'athena': 'AWS%20Athena%20Reference.html',
    'lambda': 'AWS%20Lambda%20Reference.html',
    'stepfn': 'AWS%20Step%20Functions%20Reference.html',
    'dms': 'AWS%20DMS%20Reference.html',
    'aws': 'AWS%20Reference.html',
    'aws-migration': 'AWS%20Migration%20Use%20Case%201%20Reference.html',
    'azure': 'Azure%20Reference.html',
    'cloud': 'Cloud%20Data%20Services%20Reference.html',
    'airflow': 'Apache%20Airflow%20Reference.html',
    'dbt': 'dbt%20Reference.html',
    'k8s': 'Kubernetes%20Reference.html',
    'devops': 'DevOps%20for%20Data%20Engineering%20Reference.html',
    'mongodb': 'MongoDB%20Reference.html',
    'sql': 'Advanced%20SQL%20Reference.html',
    'python': 'Python%20for%20Data%20Engineers%20Reference.html',
    'genai': 'GenAI%20for%20Data%20Engineers%20Reference.html',
    'incremental': 'Incremental%20Load%20Reference.html',
    'lake': 'Data%20Lake%20Reference.html',
    'warehouse': 'Data%20Warehouse%20Reference.html',
    'aws-sa': 'certifications/aws-solutions-architect-associate/',
    'aws-sap': 'certifications/aws-solutions-architect-professional/',
    'dbx-cert': 'certifications/databricks-data-engineer/',
    'sizing': 'practice/spark-cluster-sizing/',
}


def link(key, label):
    """Markup for a link to another guide on the site: [label](address)."""
    return f'[{label}]({SITE[key]})'


def run(src):
    """Execute src in a fresh namespace; return what it printed. Raises on any error."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(src, '<system design example>', 'exec'), {'__name__': '__sd__'})
    return buf.getvalue().rstrip('\n')


def _block(code, lang, out=None, note=''):
    import build_pyref as pr
    return pr.code_block(code, lang, out=out, note=note)


def py(src, note=''):
    """Python that runs at build time; shows the code and its real output."""
    src = textwrap.dedent(src).strip('\n')
    out = run(src)
    STATS['run'] += 1
    return _block(src, 'Python', out=out or None,
                  note='<p class="py-where">Ran with Python 3 when this page was built; the output above is real.'
                       + (f' {inline(note)}' if note else '') + '</p>')


def untested(src, lang, why):
    """SQL, PySpark, configuration or an API contract that was not executed here, with the reason."""
    src = textwrap.dedent(src).strip('\n')
    STATS['untested'] += 1
    return _block(src, lang, note=f'<p class="py-where"><strong>Not run here:</strong> {inline(why)}</p>')


def contract(src, lang='HTTP'):
    """An API contract or schema: a specification to read, not code to run."""
    src = textwrap.dedent(src).strip('\n')
    return _block(src, lang, note='<p class="py-where">An illustrative contract, not a live endpoint.</p>')


def p(*texts):
    return ''.join(f'<p>{inline(t)}</p>' for t in texts)


def h3(text, hid=''):
    return f'<h3{f" id={chr(34)}{hid}{chr(34)}" if hid else ""}>{inline(text)}</h3>'


def h4(text):
    return f'<h4>{inline(text)}</h4>'


def ul(*items):
    return '<ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul>'


def ol(*items):
    return '<ol>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ol>'


def table(head, *rows):
    for r in rows:
        assert len(r) == len(head), f'table row has {len(r)} cells, header has {len(head)}: {r}'
    return ('<div class="py-tbl" tabindex="0"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head)
            + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(str(c))}</td>' for c in r) + '</tr>' for r in rows)
            + '</tbody></table></div>')


def defs(*pairs):
    """Term and definition pairs, as a two-column table."""
    return table(('Term', 'Meaning'), *pairs)


def tip(text, label='In production'):
    return f'<p class="py-tip"><strong>{label}:</strong> {inline(text)}</p>'


def why(text):
    return f'<p class="py-why"><strong>Why it matters:</strong> {inline(text)}</p>'


def warn(text, label='Common misconception'):
    return f'<p class="sd-warn"><strong>{label}:</strong> {inline(text)}</p>'


def answer(text):
    """The interview-ready answer: what to say in 30 to 60 seconds."""
    return f'<div class="sd-ans"><h4>Interview-ready answer</h4><p>{inline(text)}</p></div>'


def mistakes(*items):
    return '<div class="py-bad"><h3>Common mistakes</h3><ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul></div>'


def followups(*pairs):
    """Interview follow-ups: (question, answer) pairs, answers folded."""
    return ('<div class="py-ask"><h3>Interview follow-ups</h3>'
            + ''.join(f'<details><summary>{inline(q)}</summary><p>{inline(a)}</p></details>' for q, a in pairs) + '</div>')


def refs(*items):
    """Authoritative sources: (label, url)."""
    return ('<p class="py-doc">Sources: ' + ' · '.join(f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{esc(l)}</a>'
                                                     for l, u in items) + '</p>')


def see(*items):
    """Cross-links to other pages: (site key or address, label)."""
    out = []
    for k, label in items:
        u = SITE.get(k, k)
        out.append(f'<a href="{html.escape(u)}">{esc(label)}</a>')
    return '<p class="sd-see"><strong>Go deeper:</strong> ' + ' · '.join(out) + '</p>'


def pros_cons(pros, cons):
    return ('<div class="sd-pc"><div><h4>Advantages</h4><ul>' + ''.join(f'<li>{inline(x)}</li>' for x in pros) + '</ul></div>'
            '<div><h4>Limitations</h4><ul>' + ''.join(f'<li>{inline(x)}</li>' for x in cons) + '</ul></div></div>')


# ---------------------------------------------------------------- diagrams
def _flow_row(row):
    """'A: note -> B ~> C': boxes; '->' is a synchronous call, '~>' asynchronous (queue, stream or event)."""
    parts = re.split(r'\s+(->|~>)\s+', row.strip())
    boxes, arrows = parts[0::2], parts[1::2] + ['']
    out = []
    for b, a in zip(boxes, arrows):
        name, _, note = b.partition(': ')
        cls = ' class="sd-async"' if a == '~>' else ''
        out.append(f'<li{cls}><strong>{inline(name)}</strong>{f"<span>{inline(note)}</span>" if note else ""}</li>')
    return '<ol class="sp-flow sd-flow">' + ''.join(out) + '</ol>'


def arch(caption, *zones, legend=True):
    """An architecture diagram made of boundaries (zones) holding flows of components.

    zones: (label, rows) where rows is a string with one flow per line; label '' draws no boundary.
    Arrows: '->' synchronous, '~>' asynchronous. Readable on phones (flows turn vertical) and in both themes.
    """
    STATS['diagrams'] += 1
    zs = []
    for label, rows in zones:
        flows = ''.join(_flow_row(r) for r in textwrap.dedent(rows).strip('\n').split('\n') if r.strip())
        zs.append(f'<div class="sd-zone"><div class="sd-zlabel">{inline(label)}</div>{flows}</div>' if label else flows)
    has_async = any('~>' in rows for _, rows in zones)
    leg = ('<p class="sd-legend">→ synchronous call · <span>⇢</span> asynchronous (queue, stream or event)</p>' if legend and has_async else '')
    return (f'<figure class="sp-diagram sd-arch" aria-label="Diagram: {html.escape(caption)}">{"".join(zs)}'
            f'<figcaption>{inline(caption)}{leg}</figcaption></figure>')


def diagram(text, caption=''):
    """A small text diagram (timelines, ring layouts, class sketches), shown as preformatted text."""
    STATS['diagrams'] += 1
    cap = f'<figcaption>{inline(caption)}</figcaption>' if caption else ''
    return f'<figure class="sd-text"><pre class="py-o dsa-diagram" tabindex="0">{esc(textwrap.dedent(text).strip(chr(10)))}</pre>{cap}</figure>'


# ---------------------------------------------------------------- structures
def chapter(cid, title, level, *blocks):
    return {'id': cid, 'title': title, 'level': level, 'html': ''.join(blocks)}


def concept(title, *, what, why_=None, how=None, example=None, pros=(), cons=(), failures=None, alts=None, prod=None, ans=None,
            follow=(), src=(), hid=''):
    """One concept in the standard order. Only the parts that add something are given; nothing is padded."""
    out = [h3(title, hid), p(what)]
    if why_:
        out.append(p('**Why it is needed:** ' + why_))
    for x in (how if isinstance(how, (list, tuple)) else ([how] if how else [])):
        out.append(x if x.startswith('<') else p(x))
    for x in (example if isinstance(example, (list, tuple)) else ([example] if example else [])):
        out.append(x if x.startswith('<') else p('**Example:** ' + x))
    if pros or cons:
        out.append(pros_cons(pros, cons))
    if failures:
        out.append(p('**Failure scenarios:** ' + failures))
    if alts:
        out.append(p('**Alternatives and trade-offs:** ' + alts))
    if prod:
        out.append(tip(prod))
    if ans:
        out.append(answer(ans))
    if follow:
        out.append(followups(*follow))
    if src:
        out.append(refs(*src))
    return ''.join(out)


CASE_STEPS = [
    ('problem', 'Problem statement'), ('clarify', 'Clarifying questions'), ('functional', 'Functional requirements'),
    ('nonfunctional', 'Non-functional requirements'), ('assumptions', 'Assumptions and constraints'), ('capacity', 'Capacity estimation'),
    ('architecture', 'High-level architecture'), ('api', 'API design'), ('data', 'Data model'), ('components', 'Detailed component design'),
    ('tech', 'Technology selection'), ('flow', 'End-to-end flow'), ('scale', 'Scaling to 10x and 100x'), ('failures', 'Failure scenarios'),
    ('correctness', 'Data correctness'), ('security', 'Security and governance'), ('observability', 'Observability'),
    ('dr', 'Disaster recovery'), ('cost', 'Cost'), ('tradeoffs', 'Architectural trade-offs'), ('follow', 'Interview follow-ups'),
    ('principal', 'Senior and principal-level extensions'), ('summary', 'Final interview-ready answer'),
]


def _part(v):
    if isinstance(v, str):
        return v if v.startswith('<') else p(v)
    return ''.join(_part(x) for x in v)


def case(cid, **steps):
    """A case study in the standard 23-step order. Steps that do not apply say why instead of being padded.

    Each step value: markup string, list of strings/markup, or for 'follow' a list of (question, answer) pairs.
    """
    STATS['case studies'] += 1
    unknown = set(steps) - {k for k, _ in CASE_STEPS}
    assert not unknown, f'{cid}: unknown steps {unknown}'
    missing = [k for k, _ in CASE_STEPS if k not in steps]
    assert not missing, f'{cid}: missing steps {missing} (say why a step does not apply instead of leaving it out)'
    assert len(steps['follow']) >= 5, f'{cid}: needs at least five follow-up questions'
    out = []
    for n, (k, label) in enumerate(CASE_STEPS, 1):
        v = steps[k]
        body = followups(*v).replace('<h3>Interview follow-ups</h3>', '') if k == 'follow' else _part(v)
        if k == 'summary':
            body = f'<div class="sd-ans">{body}</div>'
        out.append(f'<h3 id="{cid}-{k}"><span class="sd-step">{n}</span> {label}</h3>{body}')
    return f'<div class="sd-case" id="{cid}-case">{"".join(out)}</div>'


def lld(pid, title, level, *, requirements, entities, diagram_, patterns, code, concurrency, extend, edges, follow=()):
    """A low-level design problem: requirements, entities, class sketch, patterns, a tested implementation with its tests."""
    STATS['LLD problems'] += 1
    body = (f'<div class="dsa-pmeta"><span class="lvl lvl-{LEVELS[level]}">{level}</span><span class="py-chip">{pid}</span></div>'
            + h4('Requirements') + ul(*requirements) + h4('Entities and responsibilities') + table(('Entity', 'Responsibility'), *entities)
            + h4('Class diagram') + diagram(diagram_) + p('**Design patterns:** ' + patterns)
            + h4('Implementation and tests') + py(code, 'The assertions at the end are the tests; the build stops if any fails.')
            + p('**Concurrency:** ' + concurrency, '**Extensibility:** ' + extend, '**Edge cases:** ' + edges)
            + (followups(*follow) if follow else ''))
    return f'<div class="sd-lld" id="{pid.lower()}"><h3>{pid}. {inline(title)}</h3>{body}</div>'


def incident(iid, title, *, symptoms, causes, signals, sequence, root, mitigate, fix, prevent, arch_change, ans):
    """A production troubleshooting scenario in ten parts. Hypothetical: not a real incident at any company."""
    STATS['scenarios'] += 1
    body = (table(('Part', 'Detail'), ('Symptoms', symptoms), ('Possible causes', causes), ('Metrics and logs to inspect', signals))
            + h4('Diagnostic sequence') + ol(*sequence)
            + table(('Part', 'Detail'), ('Root cause (in this scenario)', root), ('Immediate mitigation', mitigate),
                    ('Permanent resolution', fix), ('Prevention', prevent), ('Architecture change', arch_change))
            + answer(ans))
    return (f'<details class="sp-inc sd-inc" id="{iid.lower()}"><summary><strong>{iid}. {inline(title)}</strong>'
            f'<span>{inline(symptoms)}</span></summary>{body}</details>')


def question(qid, q, *, kind, difficulty, level, short, detail, example, tradeoffs, mistakes_, follow):
    """An interview question. kind: 'Knowledge' (has a factual answer) or 'Design' (open-ended)."""
    STATS['questions'] += 1
    assert kind in ('Knowledge', 'Design'), qid
    body = (f'<div class="dsa-pmeta"><span class="lvl lvl-{LEVELS[difficulty]}">{difficulty}</span><span class="py-chip">{kind}</span>'
            f'<span class="py-chip">{esc(level)}</span></div>' + answer(short) + p('**Explanation:** ' + detail, '**Example:** ' + example,
                                                                             '**Trade-offs:** ' + tradeoffs, '**Common mistakes:** ' + mistakes_)
            + '<p><strong>Follow-ups:</strong></p>' + ul(*follow))
    return (f'<details class="sp-inc sd-iq" id="{qid.lower()}" data-kind="{kind}"><summary><strong>{qid}. {inline(q)}</strong>'
            f'<span>{kind} · {difficulty} · {esc(level)}</span></summary>{body}</details>')


def mock(mid, title, level, *, brief, turns, weak, ok, excellent, evaluation):
    """A mock interview: a conversation, then weak, acceptable and excellent answers to its hardest moment, and an evaluation."""
    STATS['mocks'] += 1
    conv = ''.join(f'<div class="sd-turn sd-{"i" if who == "I" else "c"}"><strong>{"Interviewer" if who == "I" else "Candidate"}</strong>'
                   f'<p>{inline(text)}</p></div>' for who, text in turns)
    body = (p('**Brief given to the candidate:** ' + brief) + f'<div class="sd-conv">{conv}</div>'
            + table(('Answer quality', 'What it sounds like'), ('Weak', weak), ('Acceptable', ok), ('Excellent', excellent))
            + p('**Evaluation:** ' + evaluation))
    return (f'<details class="sp-inc sd-mock" id="{mid.lower()}"><summary><strong>{mid}. {inline(title)}</strong>'
            f'<span>{esc(level)}</span></summary>{body}</details>')


def exercise(eid, title, prompt, code, explain=''):
    """A capacity estimation exercise: the question, and a folded answer key computed by Python at build time."""
    STATS['exercises'] += 1
    return (f'<div class="sd-ex" id="{eid.lower()}"><h3>{eid}. {inline(title)}</h3>{p(prompt)}'
            f'<details class="py-sol"><summary>Answer key with the calculation</summary>{py(code)}{p(explain) if explain else ""}</details></div>')
