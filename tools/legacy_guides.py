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

# the old one-page 'Databricks Advanced Reference.html', kept in full in the Databricks Advanced & Architecture guide
OLD_ADV = 'Databricks Advanced Reference.html'
DBXA = [
    ('platform-overview', 'The platform in one picture', 0, ['platform'], 'Control plane, compute plane, workspaces and Unity Catalog in one view.'),
    ('performance-layout', 'Performance and data layout notes', 2, ['performance'], 'File sizes, clustering, Photon and query tuning notes.'),
    ('unity-catalog-sharing', 'Unity Catalog, sharing and federation in practice', 4, ['unity-catalog', 'sharing'], 'Grants, row filters and masks, Delta Sharing, Lakehouse Federation and AI features.'),
    ('scd2-two-ways', 'SCD Type 2: Delta MERGE and AUTO CDC', 5, ['scd2'], 'SCD Type 2 written twice: with Delta MERGE and with Lakeflow AUTO CDC.'),
    ('lakeflow-pipelines', 'Lakeflow declarative pipelines notes', 5, ['lakeflow'], 'Streaming tables, materialized views, expectations and AUTO CDC.'),
    ('ingestion-streaming', 'Advanced ingestion and streaming notes', 6, ['ingestion-streaming'], 'Auto Loader at scale, Kafka, foreachBatch and streaming patterns.'),
    ('jobs-bundles-cicd', 'Jobs, bundles and CI/CD notes', 8, ['ops'], 'Jobs, bundles (formerly Asset Bundles) and deployment pipelines.'),
    ('study-map', 'Advanced study map and quick reference', 0, ['study-map', 'quick-reference'], 'A map of advanced topics and a one-table quick reference.'),
]
DBXA_BASE = 'databricks-advanced/in-depth/'
REDIRECTS_ADV = {c: f'{DBXA_BASE}{s}/' for s, _, _, cs, _ in DBXA for c in cs}
WANT = {OLD: REDIRECTS, OLD_ADV: REDIRECTS_ADV}

NS = None          # build_site's globals (recolor, add_h3_ids, GUIDE_PAL); set by build_site
_CACHE = {}
def chapters(ns, old=OLD):
    """chapter id -> dict(title, html, subs=[(id, text)], ids)"""
    if old not in _CACHE:
        import build_guides
        src = open(os.path.join(HERE, 'guides', old), encoding='utf-8').read()
        d = build_guides.convert(ns['add_h3_ids'](ns['recolor'](src, None, ns['GUIDE_PAL'])))
        out = {}
        for part in re.split(r'(?=<h2 id=")', d['body'])[1:]:
            m = re.match(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', part, re.S)
            strip = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()
            out[m.group(1)] = dict(title=re.sub(r'^\d+\.\s*', '', strip(m.group(2))), html=part.strip(),
                                   subs=[(i, strip(t)) for i, t in re.findall(r'<h3 id="([^"]+)"[^>]*>(.*?)</h3>', part, re.S)],
                                   ids=re.findall(r' id="([^"]+)"', part))
        assert set(out) == set(WANT[old]), (set(out) ^ set(WANT[old]))
        _CACHE[old] = out
    return _CACHE[old]

def old_headings(ns, old=OLD):
    """Every heading id of the old page (for quizzes and roadmaps that link to them)."""
    return [(c['title'], i) for i, c in chapters(ns, old).items()] + [(t, j) for c in chapters(ns, old).values() for j, t in c['subs']]

def body(ns, group, guide_name, guide_url, old=OLD):
    slug, title, _, cs, intro = group
    ch = chapters(ns, old)
    toc = [(ch[c]['title'], c) for c in cs]
    words = sum(len(re.sub(r'<[^>]+>', ' ', ch[c]['html']).split()) for c in cs)
    text = (f'<h1 class="display">{html.escape(title)}</h1>\n<p class="lead">{html.escape(intro)}</p>\n'
            f'<p class="py-where">This chapter comes from the earlier one-page {"Spark &amp; Databricks" if old == OLD else "Databricks Advanced"} guide and is kept in full '
            f'({round(words / 200)} min read). For the structured version with levels, practice and interview answers, start at <a href="{guide_url}">{guide_name}</a>.</p>\n'
            f'<article class="gd">{"".join(ch[c]["html"] for c in cs)}</article>')
    # previous and next chapter of the same old guide, in their order there
    for groups, base in ((SPARK, SPARK_BASE), (DBX, DBX_BASE), (DBXA, DBXA_BASE)):
        if group in groups:
            k = groups.index(group)
            prv, nxt = (groups[k - 1] if k else None), (groups[k + 1] if k + 1 < len(groups) else None)
            text += ('\n<nav class="py-pn" aria-label="Chapters">'
                     + (f'<a href="{base}{prv[0]}/"><small>Previous chapter</small>{html.escape(prv[1])}</a>' if prv else '<span></span>')
                     + (f'<a class="is-next" href="{base}{nxt[0]}/"><small>Next chapter</small>{html.escape(nxt[1])}</a>' if nxt else '<span></span>')
                     + '</nav>')
            break
    return text, toc, words

# ---------------------------------------------------------------- links: straight to the canonical lesson
# Old addresses keep working (the hub page script sends Spark%20Databricks%20Reference.html#id to the new page), but the
# site's own links should not take that detour. build_site.write() passes every file it writes through fix_links().
_ANCHORS = {}
def anchor_index():
    """old page -> {every id of the old page -> new page address}"""
    if not _ANCHORS:
        for old, redirects in WANT.items():
            idx = {}
            for c, info in chapters(NS, old).items():
                for i in [c] + info['ids']:
                    idx.setdefault(i, redirects[c])
            _ANCHORS[old] = idx
    return _ANCHORS

_OLD_LINK = re.compile(r'(/?)((?:Spark|Databricks)(?:%20| )(?:Databricks|Advanced)(?:%20| )Reference\.html)#([\w-]+)')
_FRAG = re.compile(r'(<a\b[^>]*?\shref=")#([\w-]+)"')
_SCRIPT = re.compile(r'(<script\b[^>]*>.*?</script>)', re.S)

def fix_links(name, text):
    """Links to an old one-page guide with #anchor -> the page that holds the anchor now. On pages with <base href="/">,
    href="#x" (which the browser resolves against the base, so to the home page) -> this page#x, or the page that holds x."""
    if NS is None or not name.endswith(('.html', '.js', '.json')):
        return text
    idx = anchor_index()
    def old(m):
        new = idx.get(m.group(2).replace('%20', ' '), {}).get(m.group(3))
        return f'{m.group(1)}{new}#{m.group(3)}' if new else m.group(0)
    if name.endswith('.html') and name.replace('%20', ' ') not in WANT:     # the old hubs keep their own redirect script
        text = _OLD_LINK.sub(old, text)
    elif name.endswith(('.js', '.json')):
        text = _OLD_LINK.sub(old, text)
    if name.endswith('.html') and '<base href="/">' in text[:3000] and name != 'index.html':
        page = name[:-len('index.html')] if name.endswith('/index.html') else name.replace(' ', '%20')
        parts = _SCRIPT.split(text)
        ids = set(re.findall(r'\sid="([^"]+)"', text))
        moved = {}
        for v in idx.values():
            for k, u in v.items():
                moved.setdefault(k, u)
        def frag(m):
            a = m.group(2)
            if a in ids:
                return f'{m.group(1)}{page}#{a}"'
            if a in moved:
                return f'{m.group(1)}{moved[a]}#{a}"'
            return m.group(0)
        text = ''.join(p if i % 2 else _FRAG.sub(frag, p) for i, p in enumerate(parts))
    return text
