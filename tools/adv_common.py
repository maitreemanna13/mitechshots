"""Shared helpers for the Advanced Data Engineering cards.

Every SQL example runs in DuckDB and every Python example runs in a fresh namespace when the page is built;
the real output is embedded in the page. A failing example raises and stops the build, so nothing untested ships.
"""
import contextlib, html, io, textwrap, datetime, decimal
from docmerge import p, h3, pre, table, ul, note, tiles, code
from architect_modelling import summary

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (works on any machine)

def say(text):
    return summary([text])

def nw(x):
    return f'<span style="white-space: nowrap;">{x}</span>'

def link(f, text=None):
    return f'<a href="{f}" style="color: #a93366; font-weight: 700;">{text or f.replace(" Reference.html", "")}</a>'

def deep(f, text=None):
    return note(f'Deep dive: the {link(f, text)} guide covers this in more depth.')

def untested(x='Configuration example'):
    return note(f'{x}: follows the official syntax but was not executed here, because it needs a live cloud account or service.')

def out(text, label='Output'):
    return ('<div style="font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #94506f; margin: 10px 0 4px;">'
            + label + '</div>'
            '<pre style="background: #f4dde5; color: #2b1e25; padding: 14px 20px; border-radius: 14px; font-size: 13.5px; '
            'overflow-x: auto; line-height: 1.6; margin-top: 0;">' + html.escape(text.rstrip('\n')).replace('{{', '{<span></span>{') + '</pre>')

def _fmt(v):
    if v is None:
        return 'NULL'
    if isinstance(v, float):
        return f'{v:,.2f}' if abs(v) >= 1000 else (f'{v:.4f}'.rstrip('0').rstrip('.') if v != int(v) else f'{v:.1f}')
    if isinstance(v, decimal.Decimal):
        return f'{v:,.2f}'
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(_fmt(x) for x in v) + ']'
    return str(v)

# ------------------------------------------------------------------ SQL (DuckDB)
class SQL:
    """One DuckDB database per page. setup() creates tables; q() shows a query and its real result."""
    def __init__(self):
        import duckdb
        self.con = duckdb.connect()

    def setup(self, ddl, show=False):
        self.con.execute(ddl)
        return pre(ddl) if show else ''

    def rows(self, query):
        cur = self.con.execute(query)
        cols = [d[0] for d in cur.description]
        return cols, cur.fetchall()

    def q(self, query, max_rows=12, show_sql=True):
        cols, rows = self.rows(query)
        shown = rows[:max_rows]
        tbl = table([html.escape(c) for c in cols], [[html.escape(_fmt(v)) for v in r] for r in shown]) if shown else out('(no rows)', 'Result')
        more = note(f'{len(rows) - max_rows} more rows not shown.') if len(rows) > max_rows else ''
        return (pre(query) if show_sql else '') + '<div style="margin-top: 10px;"></div>' + tbl + more

    def scalar(self, query):
        return self.con.execute(query).fetchone()[0]

# ------------------------------------------------------------------ Python
_SHARED = {}

def run(src, ns=None):
    """Execute src; return captured stdout. Raises on error."""
    src = textwrap.dedent(src).strip('\n')
    buf = io.StringIO()
    g = ns if ns is not None else {'__name__': '__adv__'}
    with contextlib.redirect_stdout(buf):
        exec(compile(src, '<example>', 'exec'), g)
    return buf.getvalue()

def py(src, ns=None, show_output=True, label='Output'):
    """Show code and its real output."""
    src = textwrap.dedent(src).strip('\n')
    o = run(src, ns)
    return pre(src) + (out(o, label) if show_output and o.strip() else '')

def py_shared(key):
    """A namespace shared across several examples on one page (e.g. a running project)."""
    return _SHARED.setdefault(key, {'__name__': '__adv__'})

def fig_img(fig, alt):
    """Embed a matplotlib figure as a PNG."""
    import base64
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=90, bbox_inches='tight')
    data = base64.b64encode(buf.getvalue()).decode()
    return (f'<img src="data:image/png;base64,{data}" alt="{html.escape(alt)}" '
            'style="max-width: 100%; height: auto; border-radius: 14px; border: 1px solid #ecc8d4; margin: 12px 0;">')

# ------------------------------------------------------------------ PySpark (runs in the Spark 3.5 + Delta environment)
SPARK_PY = 'C:/Users/MAITRE~1/AppData/Local/Temp/claude/c--Users-Maitree-Manna-mitechshots/89711c06-cebf-4739-80e9-e4ca9caf77ca/scratchpad/sparkenv/Scripts/python.exe'
SPARK_PREAMBLE = '''
import os, shutil, stat, tempfile, warnings
warnings.filterwarnings("ignore")
from pyspark.sql import SparkSession, functions as F, Window
from delta import configure_spark_with_delta_pip
_wh = tempfile.mkdtemp()
_b = (SparkSession.builder.master("local[2]").appName("adv")
      .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false")
      .config("spark.sql.shuffle.partitions", "4")
      .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
      .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
      .config("spark.sql.warehouse.dir", _wh.replace(os.sep, "/")))
spark = configure_spark_with_delta_pip(_b).getOrCreate()
spark.sparkContext.setLogLevel("OFF")
'''

def spark_py(src, label='Output'):
    """Show PySpark code and its real output (run in a separate Spark process)."""
    import subprocess, os
    src = textwrap.dedent(src).strip('\n')
    env = dict(os.environ, PYSPARK_PYTHON=SPARK_PY, PYTHONIOENCODING='utf-8')
    r = subprocess.run([SPARK_PY, '-c', SPARK_PREAMBLE + '\n' + src + '\nspark.stop()\n'],
                       capture_output=True, text=True, env=env, timeout=600)
    if r.returncode != 0:
        raise RuntimeError('Spark example failed:\n' + r.stderr[-3000:])
    noise = (':: loading settings', 'SUCCESS: The process with PID')
    text = '\n'.join(l for l in r.stdout.splitlines() if not l.startswith(noise))
    return pre(src) + out(text, label)
