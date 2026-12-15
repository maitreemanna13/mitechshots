"""The chapters of the old one-page guide 'Spark Databricks Reference.html', kept word for word as 'In depth' pages.

Spark chapters move to the Apache Spark guide (spark/in-depth/...), Databricks chapters to the Databricks & Delta Lake guide
(databricks/in-depth/...). Every heading keeps its old id, so a link to the old page with #anchor is sent to the same heading
(REDIRECTS: chapter id -> new page; the hub page script adds the #anchor).
"""
import html, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = 'Spark Databricks Reference.html'

# (slug, title, tab, chapters, one-line intro)
SPARK = [
    ('dataframe-basics', 'DataFrame basics in depth', 2, ['creating', 'columns', 'filter-drop', 'agg-join', 'partitioning', 'sql-fn', 'udfs'],
     'Creating DataFrames, columns, filters, aggregations and joins, partitioning, SQL functions and UDFs.'),
    ('pandas-to-pyspark', 'Moving pandas jobs to PySpark', 2, ['pandas-to-pyspark'], 'How to port a pandas job to PySpark, step by step.'),
    ('reading-writing', 'Reading and writing data in depth', 2, ['io'], 'Formats, options, schemas, partitioned writes and save modes.'),
    ('architecture-submit', 'Architecture and spark-submit end to end', 1, ['architecture', 'submit-flow'], 'What runs where, and what happens from spark-submit to the last task.'),
    ('memory-gc', 'Memory, caching and garbage collection in depth', 1, ['memory', 'gc'], 'Executor memory, caching, and tuning the JVM garbage collector.'),
    ('tuning-partitions', 'Performance tuning and partition optimisation in depth', 4, ['tuning', 'partition-optimization'], 'Skew, salting, shuffle partitions, AQE and file sizes.'),
    ('tuning-docs-qa', 'Tuning questions from the official docs', 4, ['docs-qa'], 'Questions and answers drawn from the Spark tuning documentation.'),
    ('sizing-cores', 'Sizing a cluster, cores and parallelism', 5, ['cluster-sizing', 'cores'], 'From data size to tasks, cores, memory and instances: 10 GB, 100 GB and 1 TB.'),
    ('streaming-basics', 'Structured Streaming basics', 6, ['streaming'], 'A first streaming query from Kafka to Delta.'),
]
DBX = [
    ('platform-notes', 'Databricks platform notes', 0, ['databricks', 'components', 'flink-databricks'], 'The platform components, and how Databricks compares with Flink.'),
    ('notebooks-ide', 'Notebooks and VS Code', 0, ['notebooks', 'vscode'], 'Working in Databricks notebooks, and developing locally in VS Code.'),
    ('delta-notes', 'Delta Lake and liquid clustering notes', 2, ['delta', 'liquid-clustering'], 'Delta basics and liquid clustering.'),
    ('table-maintenance', 'Table maintenance: OPTIMIZE, VACUUM and predictive optimization', 2, ['table-maintenance'], 'Compaction, file clean-up and automatic maintenance in depth.'),
    ('ingestion-notes', 'Incremental ingestion and Auto Loader notes', 4, ['ingestion', 'autoloader'], 'COPY INTO, Auto Loader options and file discovery.'),
    ('lakeflow-notes', 'Lakeflow notes', 5, ['lakeflow'], 'Lakeflow Connect, Spark Declarative Pipelines and Jobs.'),
    ('bundles-environments', 'Bundles, production setup and environments', 6, ['bundles', 'prod-setup', 'environments'], 'Bundles and job scheduling, a production workspace setup, and dev/test/preprod/prod.'),
]
SPARK_BASE, DBX_BASE = 'spark/in-depth/', 'databricks/in-depth/'
REDIRECTS = dict({c: f'{SPARK_BASE}{s}/' for s, _, _, cs, _ in SPARK for c in cs}, **{c: f'{DBX_BASE}{s}/' for s, _, _, cs, _ in DBX for c in cs})

NS = None          # build_site's globals (recolor, add_h3_ids, GUIDE_PAL); set by build_site
_CACHE = {}
def chapters(ns):
    """chapter id -> dict(title, html, subs=[(id, text)], ids)"""
    if 'c' not in _CACHE:
        import build_guides
        src = open(os.path.join(HERE, 'guides', OLD), encoding='utf-8').read()
        d = build_guides.convert(ns['add_h3_ids'](ns['recolor'](src, None, ns['GUIDE_PAL'])))
        out = {}
        for part in re.split(r'(?=<h2 id=")', d['body'])[1:]:
            m = re.match(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', part, re.S)
            strip = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()
            out[m.group(1)] = dict(title=re.sub(r'^\d+\.\s*', '', strip(m.group(2))), html=part.strip(),
                                   subs=[(i, strip(t)) for i, t in re.findall(r'<h3 id="([^"]+)"[^>]*>(.*?)</h3>', part, re.S)],
                                   ids=re.findall(r' id="([^"]+)"', part))
        assert set(out) == set(REDIRECTS), (set(out) ^ set(REDIRECTS))
        _CACHE['c'] = out
    return _CACHE['c']

def old_headings(ns):
    """Every heading id of the old page (for quizzes and roadmaps that link to them)."""
    return [(c['title'], i) for i, c in chapters(ns).items()] + [(t, j) for c in chapters(ns).values() for j, t in c['subs']]

def body(ns, group, guide_name, guide_url):
    slug, title, _, cs, intro = group
    ch = chapters(ns)
    toc = [(ch[c]['title'], c) for c in cs]
    words = sum(len(re.sub(r'<[^>]+>', ' ', ch[c]['html']).split()) for c in cs)
    text = (f'<h1 class="display">{html.escape(title)}</h1>\n<p class="lead">{html.escape(intro)}</p>\n'
            f'<p class="py-where">This chapter comes from the earlier one-page Spark &amp; Databricks guide and is kept in full '
            f'({round(words / 200)} min read). For the structured version with levels, practice and interview answers, start at <a href="{guide_url}">{guide_name}</a>.</p>\n'
            f'<article class="gd">{"".join(ch[c]["html"] for c in cs)}</article>')
    return text, toc, words
