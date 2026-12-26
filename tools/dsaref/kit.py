"""Building blocks for the DSA learning-track pages (tools/build_dsaref.py).

Text uses the Python reference's inline markup: `code`, **bold** and [label](url). Every Python example runs in a
fresh namespace when the site is built and its real output is shown; a failing assertion stops the build, so no
untested Python ships. SQL and PySpark are shown as 'not run here' with the reason, never as executed.
"""
import contextlib
import html
import io
import os
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from pyref.lib import inline           # noqa: E402

esc = lambda s: html.escape(s, quote=False)
STATS = {'run': 0, 'untested': 0, 'problems': 0, 'scenarios': 0, 'projects': 0}
LEVELS = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Expert': 4, 'Easy': 1, 'Medium': 2, 'Hard': 3}


def run(src):
    """Execute src in a fresh namespace; return what it printed. Raises on any error."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(src, '<dsa example>', 'exec'), {'__name__': '__dsa__'})
    return buf.getvalue().rstrip('\n')


def _block(code, lang, out=None, note=''):
    import build_pyref as pr
    return pr.code_block(code, lang, out=out, note=note)


def py(src):
    """Python that runs at build time; shows the code and its real output."""
    src = textwrap.dedent(src).strip('\n')
    out = run(src)
    STATS['run'] += 1
    return _block(src, 'Python', out=out or None,
                  note='<p class="py-where">Ran with Python 3 when this page was built; the output above is real.</p>')


def untested(src, lang, why):
    """SQL, PySpark or configuration that was not executed here, with the reason."""
    src = textwrap.dedent(src).strip('\n')
    STATS['untested'] += 1
    return _block(src, lang, note=f'<p class="py-where"><strong>Not run here:</strong> {inline(why)}</p>')


def p(*texts):
    return ''.join(f'<p>{inline(t)}</p>' for t in texts)


def h3(text):
    return f'<h3>{inline(text)}</h3>'


def ul(*items):
    return '<ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul>'


def ol(*items):
    return '<ol>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ol>'


def table(head, *rows):
    return ('<div class="py-tbl" tabindex="0"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head)
            + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(str(c))}</td>' for c in r) + '</tr>' for r in rows)
            + '</tbody></table></div>')


def diagram(text):
    """A small text diagram, shown as preformatted text."""
    return f'<pre class="py-o dsa-diagram" tabindex="0">{esc(textwrap.dedent(text).strip(chr(10)))}</pre>'


def tip(text, label='In production'):
    return f'<p class="py-tip"><strong>{label}:</strong> {inline(text)}</p>'


def why(text):
    return f'<p class="py-why"><strong>Why it matters:</strong> {inline(text)}</p>'


def mistakes(*items):
    return '<div class="py-bad"><h3>Common mistakes</h3><ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul></div>'


def followups(*pairs):
    """Interview follow-ups: (question, answer) pairs, answers folded."""
    return ('<div class="py-ask"><h3>Interview follow-ups</h3>'
            + ''.join(f'<details><summary>{inline(q)}</summary><p>{inline(a)}</p></details>' for q, a in pairs) + '</div>')


def refs(*items):
    """Official or original sources: (label, url)."""
    return ('<p class="py-doc">Sources: ' + ' · '.join(f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{esc(l)}</a>'
                                                     for l, u in items) + '</p>')


def complexity(time, space, notes=''):
    rows = [('Time', time), ('Space', space)] + ([('Assumptions', notes)] if notes else [])
    return table(('Cost', 'Value'), *rows)


def problem(pid, title, level, pattern, statement, example, hints, approach, code, cost, edges='', brute='', follow=()):
    """A practice problem: statement and example visible; hints, approaches and the tested solution folded."""
    STATS['problems'] += 1
    from dsaref.problem_extras import EXTRAS
    extra = EXTRAS.get(pid, {})
    brute = brute or extra.get('b', '')
    follow = tuple(follow) + tuple(extra.get('f', ()))
    limits = f'<p><strong>Constraints:</strong> {inline(extra["c"])}</p>' if extra.get('c') else ''
    lv = LEVELS[level]
    hint_html = '<ol class="dsa-hints">' + ''.join(f'<li>{inline(h)}</li>' for h in hints) + '</ol>'
    body = (f'<div class="dsa-pmeta"><span class="lvl lvl-{lv}">{level}</span><span class="py-chip">{esc(pattern)}</span>'
            f'<span class="py-chip">{pid}</span></div>' + p(statement) + f'<p><strong>Example:</strong> {inline(example)}</p>' + limits
            + f'<details class="py-more"><summary>Hints ({len(hints)})</summary>{hint_html}</details>'
            + '<details class="py-sol"><summary>Approach and tested solution</summary>'
            + (p('**Brute force:** ' + brute) if brute else '') + p('**Optimised:** ' + approach) + py(code)
            + p('**Complexity:** ' + cost) + (p('**Edge cases:** ' + edges) if edges else '')
            + (followups(*follow) if follow else '') + '</details>')
    return f'<div class="dsa-prob" id="{pid.lower()}"><h3>{pid}. {inline(title)}</h3>{body}</div>'


def chapter(cid, title, level, *blocks):
    return {'id': cid, 'title': title, 'level': level, 'html': ''.join(blocks)}


def scenario(sid, title, business, scale, structure, algorithm, code, limits, distributed, failures, tradeoffs,
             spark=None, follow=()):
    """A production scenario. spark: (language, source, reason not run) or None when plain Python is the right tool."""
    STATS['scenarios'] += 1
    facts = table(('Aspect', 'Decision'), ('Business problem', business), ('Data size and constraints', scale),
                  ('Data structure', structure), ('Algorithm', algorithm))
    body = (facts + h3('Single-machine implementation') + py(code) + p('**Limits of this version:** ' + limits)
            + h3('At scale') + p(distributed) + (untested(spark[1], spark[0], spark[2]) if spark else '')
            + p('**Failure scenarios:** ' + failures, '**Trade-offs:** ' + tradeoffs) + (followups(*follow) if follow else ''))
    return f'<div class="dsa-scen" id="{sid.lower()}"><h3>{sid}. {inline(title)}</h3>{body}</div>'


def project(pid, title, level, goal, builds, skills, milestones, code, extend):
    """A mini project: goal, milestones to attempt first, then a reference implementation tested at build time."""
    STATS['projects'] += 1
    facts = table(('Aspect', 'Details'), ('Level', level), ('What you build', builds), ('Ideas it practises', skills))
    body = (p(goal) + facts + h3('Milestones') + ol(*milestones) + h3('Reference implementation')
            + p('Try the milestones yourself first. This is one working version, run and tested when the page is built.')
            + py(code) + h3('Extend it') + ul(*extend))
    return f'<div class="dsa-proj" id="{pid.lower()}"><h3>{pid}. {inline(title)}</h3>{body}</div>'
