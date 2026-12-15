"""Builds functions.json (the PySpark function directory) from the installed PySpark's docstrings. Not part of the site build.

    python tools/sparkref/gen_functions.py      (run with the PySpark used for recording)

One-line descriptions come from the PySpark docstrings (Apache License 2.0); each entry links to its official page.
"""
import inspect, json, os, re
import pyspark
from pyspark.sql import functions as F, DataFrame, Column, DataFrameReader, DataFrameWriter, Window

DOC = 'https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/'

def first_line(obj):
    d = inspect.getdoc(obj) or ''
    para = d.split('\n\n')[0].replace('\n', ' ').strip()
    return re.sub(r':(?:func|class|meth|attr):`~?([^`]+)`', r'\1', re.sub(r'``([^`]+)``', r'\1', para))

def since(obj):
    m = re.search(r'\.\. versionadded:: ([\d.]+)', inspect.getdoc(obj) or '')
    return m.group(1) if m else ''

def entries(owner, prefix, kind, names):
    out = []
    for n in names:
        obj = getattr(owner, n)
        if n.startswith('_') or not callable(obj) or not first_line(obj) or 'deprecated' in first_line(obj).lower()[:40]:
            continue
        out.append({'name': n, 'kind': kind, 'what': first_line(obj)[:220], 'since': since(obj), 'url': f'{DOC}{prefix}{n}.html'})
    return out

fn_names = [n for n in F.__all__] if hasattr(F, '__all__') else dir(F)
items = entries(F, 'pyspark.sql.functions.', 'function', sorted(set(fn_names)))
for cls, pre, kind in ((DataFrame, 'pyspark.sql.DataFrame.', 'DataFrame'), (Column, 'pyspark.sql.Column.', 'Column'),
                       (DataFrameReader, 'pyspark.sql.DataFrameReader.', 'reader'), (DataFrameWriter, 'pyspark.sql.DataFrameWriter.', 'writer'),
                       (Window, 'pyspark.sql.Window.', 'Window')):
    items += entries(cls, pre, kind, sorted(n for n in dir(cls) if not n.startswith('_')))
json.dump({'pyspark': pyspark.__version__, 'items': items}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'functions.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
print(len(items), 'entries from PySpark', pyspark.__version__)
