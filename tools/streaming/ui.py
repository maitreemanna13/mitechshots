"""Building blocks for the Streaming Kafka Kinesis reference page.

Colours come from the guide palette in build_site.GUIDE_PAL so they survive re-theming unchanged.
Code blocks carry a status badge:
  tested          ran here; the output shown is the real output
  static-checked  compiles (Python) but needs a broker or cloud account, so it was not run here
  illustrative    a sketch or configuration fragment
"""
import html, json, os, subprocess, sys, zlib
from docmerge import p, h3, ul, note, table, tighten, nobind

VERIFIED = '10 December 2026'
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE_DIR = os.path.join(ROOT, 'tools', 'streaming_code')

INK, MUTED, RUST, RUST_DARK, CARD, BORDER, CODEBG = '#2f2619', '#66594a', '#a9471f', '#8a3716', '#efe3d2', '#e3d3bd', '#2b2117'

STATUS = {
    'tested': ('Tested', '#fbe6d4', '#7a2f10', 'Ran while building this page; the output below is real.'),
    'local': ('Tested locally', '#fbe6d4', '#7a2f10', 'Ran on local Spark 3.5.0 and Delta Lake 3.2.0, with a file source in place of Kafka; the output below is the recorded output.'),
    'local-flink': ('Tested locally', '#fbe6d4', '#7a2f10', 'Ran on a local PyFlink 1.20.6 mini cluster, with an in-memory source in place of Kafka; the output below is the recorded output.'),
    'local-spark-kinesis': ('Tested locally', '#fbe6d4', '#7a2f10', "Ran on local Spark 3.5.0 with a file source that has the Kinesis connector's columns in place of a Kinesis stream; the output below is the recorded output."),
    'local-flink-kinesis': ('Tested locally', '#fbe6d4', '#7a2f10', 'Ran on a local PyFlink 1.20.6 mini cluster with a JSON file in place of the Kinesis stream; the output below is the recorded output.'),
    'local-spark-firehose': ('Tested locally', '#fbe6d4', '#7a2f10', 'Ran on local Spark 3.5.0 with local files in place of Kafka, Firehose and S3; the output below is the recorded output.'),
    'local-flink-iot': ('Tested locally', '#fbe6d4', '#7a2f10', 'Ran on a local PyFlink 1.20.6 mini cluster, with an in-memory source in place of the Kinesis stream; the output below is the recorded output.'),
    'lint': ('Lint-checked', '#e8e1f3', '#4b3a6b', 'Checked with cfn-lint 1.60.1 for ap-south-1, which validates resource types, properties and values; not deployed.'),
    'recorded': ('Tested', '#fbe6d4', '#7a2f10', 'Ran offline with botocore 1.44.23; the output below is the recorded output.'),
    'schema': ('Schema-checked', '#e8e1f3', '#4b3a6b', 'Fields, types and allowed values checked against the AWS API model (botocore 1.44.23); not sent to AWS.'),
    'plan': ('Plan-checked', '#e8e1f3', '#4b3a6b', 'Flink built the execution plan with the real 1.20 connector jars, which validates every connector option; nothing connected to Kafka, a database or AWS.'),
    'starter': ('Starter', '#e8e1f3', '#4b3a6b', 'Only the signature. You write the body.'),
    'static': ('Static-checked', '#e8e1f3', '#4b3a6b', 'Syntax checked at build time; needs a running broker, Connect cluster or cloud account, so it was not executed here.'),
    'illustrative': ('Illustrative', '#efe3d2', '#66594a', 'A sketch or fragment to show the idea.'),
}

LEVELS = {
    'Beginner': ('#fbe6d4', '#7a2f10'),
    'Intermediate': ('#f6d9c4', '#6e2a0e'),
    'Advanced': ('#e9c4a8', '#5c230b'),
    'Architect': ('#2f2619', '#fcf8f1'),
}


def badge(text, bg, fg):
    return (f'<span style="display: inline-block; background: {bg}; color: {fg}; font-size: 11.5px; font-weight: 700; '
            f'letter-spacing: .06em; text-transform: uppercase; padding: 3px 10px; border-radius: 999px;">{text}</span>')


def level(name):
    bg, fg = LEVELS[name]
    return badge(name, bg, fg)


def _tighten(src):
    """docmerge.tighten, but a line that is only a comment keeps its indentation."""
    return '\n'.join(l if l.lstrip().startswith('#') else tighten(l) for l in src.split('\n'))


def _pre(src, lang):
    return (f'<pre data-lang="{lang}" style="background: {CODEBG}; color: #fcf8f1; padding: 18px 22px; border-radius: 0 0 16px 16px; '
            'font-size: 14px; overflow-x: auto; line-height: 1.7; margin-top: 0;">'
            + nobind(html.escape(_tighten(src.strip('\n')))) + '</pre>')


def code(src, status, lang='python', title=''):
    """A labelled code block. Python marked tested or static is compiled here, so syntax errors fail the build."""
    if lang == 'python' and status in ('tested', 'local', 'local-flink', 'local-spark-kinesis', 'local-flink-kinesis', 'local-flink-iot', 'local-spark-firehose', 'recorded', 'plan', 'static', 'starter'):
        compile(src, title or '<page code>', 'exec')
    if lang == 'json' and status in ('static', 'schema'):
        json.loads(src)                                     # connector configs must be valid JSON
    if lang == 'yaml' and status == 'static':
        import yaml
        yaml.safe_load(src)                                 # compose files must parse
    label, bg, fg, why = STATUS[status]
    head = (f'<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center; background: {CARD}; '
            f'border-radius: 16px 16px 0 0; padding: 8px 14px; margin-top: 14px; font-size: 13px; color: {MUTED};">'
            f'{badge(label, bg, fg)}<span style="font-weight: 700; color: {INK};">{html.escape(lang)}</span>'
            + (f'<span>{title}</span>' if title else '') + f'<span style="margin-left: auto;">{why}</span></div>')
    return head + _pre(src, lang)


def out(text, label='Output'):
    return (f'<div style="font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: {RUST}; margin: 10px 0 4px;">'
            + label + '</div><pre style="background: #f6ede1; color: #2f2619; padding: 14px 20px; border-radius: 14px; '
            'font-size: 13.5px; overflow-x: auto; line-height: 1.6; margin-top: 0;">'
            + nobind(html.escape(text.rstrip('\n'))) + '</pre>')


def run_tested(rel_dir, script, args=()):
    """Run a script under tools/streaming_code and its unit tests; return (source, stdout). Fails the build on error."""
    d = os.path.join(CODE_DIR, rel_dir)
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    t = subprocess.run([sys.executable, '-m', 'unittest', '-q'], cwd=d, capture_output=True, text=True, env=env)
    if t.returncode != 0:
        raise RuntimeError(f'tests failed in {rel_dir}:\n{t.stderr[-2000:]}')
    r = subprocess.run([sys.executable, script, *args], cwd=d, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError(f'{script} failed:\n{r.stderr[-2000:]}')
    return open(os.path.join(d, script), encoding='utf-8').read(), r.stdout


def recorded(rel_dir, script):
    """Source and recorded output of a slow local Spark example. Fails if the code changed since it was recorded."""
    d = os.path.join(CODE_DIR, rel_dir)
    import importlib.util                                  # each example folder has its own record.py
    spec = importlib.util.spec_from_file_location(f'record_{rel_dir}', os.path.join(d, 'record.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fingerprint = mod.fingerprint
    with open(os.path.join(d, script[:-3] + '.out.txt'), encoding='utf-8') as f:
        head, _, output = f.read().partition('\n')
    if head != f'# sha256 {fingerprint(script)}':
        raise RuntimeError(f'{rel_dir}/{script} changed since its output was recorded: run python record.py {script}')
    return open(os.path.join(d, script), encoding='utf-8').read(), output


def callout(title, body, tone='info'):
    bg = {'info': CARD, 'warn': '#fbe6d4', 'key': '#f6ede1'}[tone]
    edge = {'info': BORDER, 'warn': RUST, 'key': RUST_DARK}[tone]
    return (f'<div style="background: {bg}; border-left: 4px solid {edge}; border-radius: 12px; padding: 14px 18px; margin: 16px 0; '
            f'font-size: 15px; line-height: 1.65;"><strong style="color: {INK};">{title}</strong><div style="margin-top: 4px;">{body}</div></div>')


def refs(links, verified=VERIFIED):
    """Official documentation links with the date they were last checked."""
    items = ''.join(f'<li><a href="{u}" rel="noopener" style="color: {RUST};">{html.escape(t)}</a></li>' for t, u in links)
    return (f'<div style="border-top: 1px solid {BORDER}; margin-top: 26px; padding-top: 12px; font-size: 14px; color: {MUTED};">'
            f'<strong style="color: {INK};">Official documentation</strong> · last verified {verified}'
            f'<ul style="margin: 6px 0 0; padding-left: 20px; line-height: 1.7;">{items}</ul></div>')


def qa(n, lvl, kind, question, answer, more=''):
    """A practice or interview question: the question is visible, the answer expands."""
    extra = f'<div style="margin-top: 10px;">{more}</div>' if more else ''
    return (f'<div style="border: 1px solid {BORDER}; border-radius: 14px; padding: 14px 18px; margin: 12px 0; background: #fffdf9;">'
            f'<div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 6px;">'
            f'<strong style="color: {RUST_DARK};">Q{n}</strong>{level(lvl)}'
            f'<span style="font-size: 12.5px; color: {MUTED};">{kind}</span></div>'
            f'<div style="font-size: 15.5px; line-height: 1.65;">{question}</div>'
            f'<details style="margin-top: 8px;"><summary style="cursor: pointer; font-weight: 700; color: {RUST};">Show answer</summary>'
            f'<div style="font-size: 15px; line-height: 1.7; margin-top: 8px;">{answer}{extra}</div></details></div>')


def figure(svg, caption):
    return (f'<figure style="margin: 18px 0; background: #fffdf9; border: 1px solid {BORDER}; border-radius: 16px; padding: 14px;">'
            f'{svg}<figcaption style="font-size: 13.5px; color: {MUTED}; margin-top: 8px; line-height: 1.55;">{caption}</figcaption></figure>')


def svg(width, height, title, desc, body):
    """An accessible inline SVG that scales to the column width. ids are derived from the title (stable)."""
    k = zlib.crc32(title.encode()) % 10**8
    body = body.replace('url(#ah)', f'url(#ah{k})')
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-labelledby="t{k}" '
            f'style="width: 100%; height: auto; display: block; font-family: -apple-system, Segoe UI, sans-serif;">'
            f'<title id="t{k}">{html.escape(title)}</title><desc>{html.escape(desc)}</desc>'
            f'<defs><marker id="ah{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{RUST_DARK}"/></marker></defs>{body}</svg>')


def box(x, y, w, h, label, sub='', fill=CARD, stroke=BORDER, color=INK, size=14):
    t = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
         f'<text x="{x + w / 2}" y="{y + (h / 2 if not sub else h / 2 - 7) + 5}" text-anchor="middle" font-size="{size}" '
         f'font-weight="700" fill="{color}">{html.escape(label)}</text>')
    if sub:
        t += (f'<text x="{x + w / 2}" y="{y + h / 2 + 15}" text-anchor="middle" font-size="{size - 2.5}" '
              f'fill="{MUTED if color == INK else color}">{html.escape(sub)}</text>')
    return t


def arrow(x1, y1, x2, y2, label='', dash=False):
    d = ' stroke-dasharray="6 5"' if dash else ''
    t = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{RUST_DARK}" stroke-width="1.8" marker-end="url(#ah)"{d}/>'
    if label:
        t += (f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 7}" text-anchor="middle" font-size="12" '
              f'fill="{MUTED}">{html.escape(label)}</text>')
    return t


def text(x, y, s, size=12.5, color=MUTED, anchor='middle', weight='400'):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}">{html.escape(s)}</text>')


ARCH = 'Streaming%20Architecture%20Reference.html'
TROUBLE = 'Streaming%20Troubleshooting%20Reference.html'
INTERVIEW = 'Streaming%20Interview%20Reference.html'


def go_further(compare_id, compare_label, scenario_id, scenario_label):
    """Links from a technology page to the two cross-technology pages."""
    return callout('Go further', f'Compare: <a href="{ARCH}#{compare_id}">{compare_label}</a>. Build: <a href="{ARCH}#project-bank">six end-to-end projects</a>. '
                   f'Size: <a href="{ARCH}#capacity">capacity planning and cost</a>. Fix: <a href="{TROUBLE}#{scenario_id}">{scenario_label}</a>. Prepare: <a href="{INTERVIEW}">interview questions and practice</a>.', 'key')


__all__ = ['go_further', 'p', 'h3', 'ul', 'note', 'table', 'code', 'out', 'run_tested', 'recorded', 'callout', 'refs', 'qa', 'figure', 'svg',
           'box', 'arrow', 'text', 'level', 'badge', 'VERIFIED', 'RUST', 'RUST_DARK', 'CARD', 'BORDER', 'INK', 'MUTED']
