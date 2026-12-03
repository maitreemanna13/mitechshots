"""Build the MiTechShots site: static home + track pages, shared CSS/JS, and track-themed guide pages.

Run:  python build_site.py <repo root>
Safe to rerun: guide pages are re-themed from whatever palette they currently use.
"""
import sys, re, json, html, os
from docmerge import load, save

ROOT = sys.argv[1]
SITE = 'MiTechShots'
ANALYTICS = ('<script>window.goatcounter = { endpoint: "https://mitechshots.goatcounter.com/count" };</script>\n'
             '<script async src="https://gc.zgo.at/count.js"></script>')

# ---------------------------------------------------------------- tracks
# g1/g2: banner gradient (white text passes AA on both stops); the rest theme the guide pages.
TRACKS = [
 dict(slug='data-engineering', key='de', name='Data Engineering', short='Data Eng.',
      tagline='Pipelines, Spark, streaming, lakehouses and warehouses',
      desc='Build reliable batch and streaming pipelines: Hadoop and Spark, Kafka and Flink, data warehouses and lakes, and the Delta, Iceberg and Hudi table formats.',
      icon='database',
      pal=dict(page='#f7f5ff', card='#efeafe', border='#ddd3fc', accent='#6d28d9', heading='#5b21b6', kicker='#7c3aed',
               pillbg='#e9e2ff', pilltext='#4c1d95', codebg='#1e1338', desk='#ece6ff', g1='#6d28d9', g2='#be185d')),
 dict(slug='cloud', key='cloud', name='Cloud Platforms', short='Cloud',
      tagline='AWS and Azure services for data teams',
      desc='Storage, compute, orchestration, security and governance on AWS and Azure, with service maps and reference architectures.',
      icon='cloud',
      pal=dict(page='#f3f9ff', card='#e3f1fd', border='#c4e1fa', accent='#0369a1', heading='#0c4a6e', kicker='#075985',
               pillbg='#dbeefc', pilltext='#0a4f76', codebg='#0b2238', desk='#e2f0fc', g1='#0369a1', g2='#4338ca')),
 dict(slug='data-science', key='ds', name='Data Science &amp; ML', short='Data Science',
      tagline='Python, machine learning and deep learning',
      desc='Python for data work and the core of machine learning: regression, classification, clustering, model evaluation and neural networks.',
      icon='chart',
      pal=dict(page='#f2fbf7', card='#dff5ea', border='#b9e8d0', accent='#047857', heading='#065f46', kicker='#05744f',
               pillbg='#d6f2e3', pilltext='#064e3b', codebg='#0d2a22', desk='#ddf3e8', g1='#047857', g2='#0e7490')),
 dict(slug='gen-ai', key='genai', name='Generative AI', short='Gen AI',
      tagline='LLMs, prompting, RAG and AI engineering',
      desc='How LLMs work and how to build with them: prompting, structured extraction, tool use and agents, embeddings, RAG, evaluation and cost control.',
      icon='sparkle',
      pal=dict(page='#fdf5ff', card='#f8e5fc', border='#efc8f7', accent='#a21caf', heading='#86198f', kicker='#9d1aa8',
               pillbg='#f5dcfb', pilltext='#701a75', codebg='#2b0f30', desk='#f6e1fb', g1='#a21caf', g2='#c2410c')),
 dict(slug='devops', key='devops', name='DevOps', short='DevOps',
      tagline='Git, CI/CD, containers and Kubernetes',
      desc='Ship data platforms like software: Git workflows, Jenkins and CI/CD, Docker, Terraform, Kubernetes and observability.',
      icon='gear',
      pal=dict(page='#fff8f1', card='#ffeddc', border='#fcd3ad', accent='#b23c0a', heading='#9a3412', kicker='#a8390c',
               pillbg='#ffe5cc', pilltext='#7c2d12', codebg='#2d1608', desk='#ffead6', g1='#c2410c', g2='#a16207')),
 dict(slug='interview-prep', key='interview', name='Interview Prep', short='Interviews',
      tagline='Hundreds of questions with model answers',
      desc='Practise for data engineering interviews: SQL puzzles and traps, Spark, streaming, cloud, governance, system design and behavioural rounds.',
      icon='chat',
      pal=dict(page='#fff5f6', card='#ffe6ea', border='#fec8d1', accent='#be123c', heading='#9f1239', kicker='#b3123a',
               pillbg='#ffdde3', pilltext='#881337', codebg='#2e0a14', desk='#ffe2e7', g1='#be123c', g2='#7e22ce')),
]
TRACK = {t['slug']: t for t in TRACKS}

# The pink palette all generator scripts emit, so rebuilt pages can be re-themed.
PINK = dict(page='#fbf1f4', card='#f7e1e8', border='#ecc8d4', accent='#a93366', heading='#9d2f5e', kicker='#94506f',
            pillbg='#f3d9e4', pilltext='#7c2a52', codebg='#3a2030', desk='#f4dde5')
INK, MUTED = '#1f1a2e', '#4b4760'
PINK_NEUTRALS = {'#2b1e25': INK, '#5e4a55': MUTED}
TOKENS = ['page', 'card', 'border', 'accent', 'heading', 'kicker', 'pillbg', 'pilltext', 'codebg', 'desk']

# ---------------------------------------------------------------- guides (tracks: first one sets the page theme)
GUIDES = [
 ('Hadoop HDFS Reference.html', 'Hadoop &amp; HDFS', 'Big data fundamentals, HDFS architecture, replication and fault tolerance, Hive and its evolution.', ['HDFS', 'YARN', 'Hive'], ['data-engineering']),
 ('Spark Databricks Reference.html', 'Spark &amp; Databricks', 'DataFrames, joins, tuning and salting, cluster sizing, Delta, Auto Loader, Lakeflow and production Databricks.', ['PySpark', 'Databricks', 'Tuning'], ['data-engineering']),
 ('Streaming Kafka Kinesis Reference.html', 'Kafka &amp; Kinesis', 'Topics, partitions and offsets, NiFi, Lambda vs Kappa, watermarks and the Kafka engineer role.', ['Kafka', 'Kinesis', 'NiFi'], ['data-engineering']),
 ('Data Architecture Patterns Reference.html', 'Data Architecture Patterns', 'Lambda vs Kappa with worked examples, medallion, lakehouse, data mesh, CDC and outbox, streaming reliability and reference architectures.', ['Lambda', 'Kappa', 'Data Mesh'], ['data-engineering']),
 ('Data Architect Reference.html', 'Enterprise Data Architect', 'Architecture styles, table formats, governance, security and lineage across clouds, plus implementing lakes, warehouses, lakehouses and data mesh, and modernising legacy systems.', ['Architecture', 'Governance', 'Modernisation'], ['data-engineering']),
 ('PyFlink Reference.html', 'PyFlink', 'Flink SQL and the DataStream API in Python, state, checkpoints, watermarks and deployment.', ['Flink', 'Streaming', 'State'], ['data-engineering']),
 ('Apache Airflow Reference.html', 'Apache Airflow', 'Workflows as code: DAGs, TaskFlow, scheduling and data intervals, sensors, XCom, dynamic tasks, assets and orchestrating Spark and Databricks.', ['Airflow', 'DAGs', 'Orchestration'], ['data-engineering']),
 ('Data Warehouse Reference.html', 'Data Warehouse', 'OLTP vs OLAP, star schemas, SCDs, normal forms, cardinality and Redshift SQL.', ['Modelling', 'SCD2', 'Redshift'], ['data-engineering']),
 ('Data Modelling Reference.html', 'Data Modelling', 'Conceptual to physical models, star schemas, building a model in erwin, and running its DDL with PySpark on Databricks.', ['Modelling', 'erwin', 'DDL'], ['data-engineering']),
 ('dbt Reference.html', 'dbt', 'SQL transformations with tests and lineage: models, snapshots, incremental loads, contracts, and running dbt on Databricks with an end-to-end retail use case.', ['dbt', 'ELT', 'Databricks'], ['data-engineering']),
 ('Data Lake Reference.html', 'Data Lake', 'Lake architecture, Lake Formation, lakehouse on Databricks, Unity Catalog, governance and compliance.', ['Lakehouse', 'Governance', 'Unity Catalog'], ['data-engineering']),
 ('Incremental Load Reference.html', 'Incremental Load', 'Watermarks, CDC, file-based ingestion and merge/upsert patterns.', ['CDC', 'Watermarks', 'MERGE'], ['data-engineering']),
 ('Delta Lake Reference.html', 'Delta Lake', 'Transaction log, MERGE, time travel, schema evolution, OPTIMIZE/VACUUM and Change Data Feed.', ['Delta', 'ACID', 'Time travel'], ['data-engineering']),
 ('Apache Iceberg Reference.html', 'Apache Iceberg', 'Metadata layers, catalogs, hidden partitioning, branches, CoW vs MoR and Iceberg on AWS.', ['Iceberg', 'Catalogs', 'Athena'], ['data-engineering']),
 ('Apache Hudi Reference.html', 'Apache Hudi', 'CoW vs MoR, upserts, incremental queries, indexing, and a Delta vs Iceberg vs Hudi comparison.', ['Hudi', 'Upserts', 'CDC'], ['data-engineering']),
 ('MongoDB Reference.html', 'MongoDB', 'Document model, mongosh commands, aggregation pipeline, indexes and the Spark connector.', ['NoSQL', 'Aggregation', 'Indexes'], ['data-engineering']),
 ('AWS Reference.html', 'AWS Overview', 'Compute, storage, IAM, networking, SAS-to-AWS migration, the data services map and exam notes.', ['AWS', 'IAM', 'Architecture'], ['cloud'], 'Overviews'),
 ('Azure Reference.html', 'Azure', 'ADLS Gen2, Data Factory, Azure Databricks, Synapse, Fabric, Event Hubs, Cosmos DB and Bicep.', ['ADF', 'ADLS', 'Fabric'], ['cloud'], 'Overviews'),
 ('AWS S3 Reference.html', 'Amazon S3', 'Data-lake layout, CLI and boto3, storage classes and lifecycle, bucket policies and encryption, Object Lock, events and performance.', ['S3', 'Lifecycle', 'Security'], ['cloud'], 'Storage &amp; Transfer'),
 ('AWS File Transfer Reference.html', 'AWS File Transfer', 'Transfer Family SFTP/FTPS/AS2 for partners, DataSync migrations, Storage Gateway, offline and accelerated transfer.', ['SFTP', 'DataSync', 'Partners'], ['cloud'], 'Storage &amp; Transfer'),
 ('AWS DMS Reference.html', 'AWS DMS', 'Full load and CDC from databases, source prerequisites, table mappings, CDC to S3 and MERGE into lake tables.', ['CDC', 'Migration', 'Replication'], ['cloud'], 'Storage &amp; Transfer'),
 ('AWS Glue Reference.html', 'AWS Glue', 'Data Catalog, crawlers, a full PySpark job, bookmarks, Iceberg writes, parallel JDBC, Data Quality and tuning.', ['Glue', 'Catalog', 'ETL'], ['cloud'], 'Processing &amp; ETL'),
 ('AWS EMR Reference.html', 'Amazon EMR', 'EMR on EC2, Serverless and EKS, node types and fleets, clusters and steps, Glue Catalog, tuning and security.', ['EMR', 'Spark', 'Serverless'], ['cloud'], 'Processing &amp; ETL'),
 ('AWS Lambda Reference.html', 'AWS Lambda', 'Limits, invocation models, S3/SQS/Kinesis handlers, packaging, secrets and VPC, idempotency and anti-patterns.', ['Lambda', 'Serverless', 'Events'], ['cloud'], 'Processing &amp; ETL'),
 ('AWS Athena Reference.html', 'Amazon Athena', 'Tables, partition projection, CTAS/UNLOAD, Iceberg tables, cost optimisation, Python access and troubleshooting.', ['Athena', 'SQL', 'Iceberg'], ['cloud'], 'Analytics &amp; Warehousing'),
 ('AWS Redshift Reference.html', 'Amazon Redshift', 'Architecture, dist and sort keys, COPY/UNLOAD, MERGE and SCD2, Spectrum, zero-ETL, streaming ingestion and the Data API.', ['Redshift', 'Warehouse', 'MERGE'], ['cloud'], 'Analytics &amp; Warehousing'),
 ('AWS RDS Aurora Reference.html', 'Amazon RDS &amp; Aurora', 'Engines, Multi-AZ and replicas, Aurora architecture, security, extracting for the lake and CDC prerequisites.', ['RDS', 'Aurora', 'PostgreSQL'], ['cloud'], 'Databases'),
 ('AWS DynamoDB Reference.html', 'Amazon DynamoDB', 'Keys and capacity, access-pattern modelling, conditional writes and watermarks, streams, exports and TTL.', ['DynamoDB', 'NoSQL', 'Streams'], ['cloud'], 'Databases'),
 ('AWS Databases Reference.html', 'Other AWS Databases', 'DocumentDB, ElastiCache and MemoryDB, Neptune, Timestream, Keyspaces, OpenSearch, and how to choose.', ['Graph', 'Cache', 'Search'], ['cloud'], 'Databases'),
 ('AWS Kinesis Reference.html', 'Amazon Kinesis', 'Data Streams shards, producers and consumers, Firehose delivery with dynamic partitioning and Parquet conversion.', ['Kinesis', 'Firehose', 'Streaming'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS MSK Reference.html', 'Amazon MSK', 'Managed Kafka options, IAM authentication, Python and Spark clients, MSK Connect and operations.', ['Kafka', 'MSK', 'IAM'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS SQS Reference.html', 'Amazon SQS', 'Standard vs FIFO, visibility timeout, producers and consumers, DLQs and redrive, Lambda integration and patterns.', ['SQS', 'Queues', 'DLQ'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS SNS EventBridge Reference.html', 'Amazon SNS &amp; EventBridge', 'Fan-out with filter policies, pipeline alerting, EventBridge rules, Scheduler and Pipes, messaging comparison.', ['SNS', 'EventBridge', 'Alerts'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS Step Functions Reference.html', 'AWS Step Functions', 'A full ETL state machine, .sync and callbacks, data passing, Map and Distributed Map, retries and monitoring.', ['Orchestration', 'ASL', 'Workflows'], ['cloud'], 'Orchestration &amp; IaC'),
 ('AWS CloudFormation Reference.html', 'AWS CloudFormation', 'Templates and change sets, a full data-lake stack, intrinsic functions, safe deployments, CDK and SAM.', ['IaC', 'CDK', 'Templates'], ['cloud'], 'Orchestration &amp; IaC'),
 ('Python Reference.html', 'Python', 'Core language, data structures, OOP in depth (encapsulation, abstraction, inheritance, polymorphism), files and pandas.', ['Python', 'OOP', 'pandas'], ['data-science', 'data-engineering']),
 ('Machine Learning Reference.html', 'Machine &amp; Deep Learning', 'Regression, classification, clustering, model evaluation and neural networks.', ['scikit-learn', 'Evaluation', 'Neural nets'], ['data-science']),
 ('Generative AI Reference.html', 'Generative AI', 'LLMs, prompting, structured extraction, tool use and agents, embeddings, RAG, evaluation and cost.', ['LLMs', 'RAG', 'Agents'], ['gen-ai']),
 ('Kubernetes Reference.html', 'Kubernetes', 'Architecture, kubectl, EKS pods and logs, scaling and probes, CronJobs, Spark on Kubernetes, Helm.', ['kubectl', 'EKS', 'Helm'], ['devops']),
 ('Jenkins Reference.html', 'Jenkins', 'Declarative pipelines, a PySpark Jenkinsfile, credentials, agents and shared libraries.', ['CI/CD', 'Pipelines', 'Groovy'], ['devops']),
 ('Git Reference.html', 'Git', 'Everyday commands, merge vs rebase, undoing mistakes, branching strategies and PRs.', ['Git', 'Branching', 'PRs'], ['devops']),
 ('DevOps Reference.html', 'DevOps', 'CI/CD, Docker, Terraform, release strategies, pipeline testing, observability and DevSecOps.', ['Docker', 'Terraform', 'CI/CD'], ['devops']),
 ('SQL Interview Questions Reference.html', 'SQL Interview Questions', 'Joins, self-joins and hierarchies, NULL traps, window functions, DML, performance and classic puzzles.', ['SQL', 'Windows', 'Puzzles'], ['interview-prep']),
 ('DE Interview Questions Reference.html', 'DE Interview Questions', 'Spark, streaming, AWS, Azure, Databricks, governance, system design and behavioural questions.', ['Spark', 'Cloud', 'Design'], ['interview-prep']),
]

def url(f):
    return f.replace(' ', '%20')

def esc_attr(s):
    return html.escape(html.unescape(s), quote=True)

# ---------------------------------------------------------------- icons (24x24 stroke icons)
ICONS = {
 'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
 'cloud': '<path d="M7 18h10a4 4 0 0 0 .6-7.96A6 6 0 0 0 6.1 9.5 4.25 4.25 0 0 0 7 18z"/>',
 'chart': '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
 'sparkle': '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
 'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
 'chat': '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/><path d="M9 11h.01M12 11h.01M15 11h.01"/>',
 'search': '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
 'arrow': '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
 'menu': '<path d="M4 6h16M4 12h16M4 18h16"/>',
}
def icon(name, size=24, cls='icon'):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')

# ---------------------------------------------------------------- shared CSS
def track_css_vars():
    out = []
    for t in TRACKS:
        p = t['pal']
        out.append(f'[data-track="{t["key"]}"] {{ --t1: {p["g1"]}; --t2: {p["g2"]}; --tint: {p["card"]}; '
                   f'--tint-strong: {p["border"]}; --accent: {p["accent"]}; --accent-dark: {p["heading"]}; }}')
    return '\n'.join(out)

SITE_CSS = '''/* MiTechShots site styles (generated by build_site.py) */
:root {
  --ink: #1f1a2e; --muted: #4b4760; --line: #e7e3f0; --bg: #fbfaff; --white: #ffffff;
  --brand1: #6d28d9; --brand2: #c026d3; --brand3: #c2410c;
  --radius: 20px; --shadow: 0 1px 2px rgba(31,26,46,.06), 0 8px 24px rgba(31,26,46,.06);
  --t1: #6d28d9; --t2: #be185d; --tint: #efeafe; --tint-strong: #ddd3fc; --accent: #6d28d9; --accent-dark: #5b21b6;
}
''' + track_css_vars() + '''
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; font-family: 'Figtree', system-ui, sans-serif; color: var(--ink); background: var(--bg); line-height: 1.6; }
a { color: var(--accent); }
img, svg { flex-shrink: 0; }
.container { width: min(1180px, 100% - 32px); margin-inline: auto; }
.display { font-family: 'Caprasimo', Georgia, serif; font-weight: 400; letter-spacing: .005em; }
.skip { position: absolute; left: -999px; top: 8px; background: var(--white); padding: 8px 14px; border-radius: 8px; z-index: 100; }
.skip:focus { left: 8px; }
:focus-visible { outline: 3px solid var(--brand2); outline-offset: 3px; border-radius: 8px; }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } *, *::before, *::after { animation: none !important; transition: none !important; } }

/* header */
.site-header { position: sticky; top: 0; z-index: 50; background: rgba(255,255,255,.97); backdrop-filter: saturate(1.4) blur(12px); border-bottom: 1px solid var(--line); }
.site-header .container { display: flex; align-items: center; gap: 16px; min-height: 64px; }
.brand { display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--ink); font-weight: 800; font-size: 20px; }
.brand-mark { width: 34px; height: 34px; border-radius: 10px; background: linear-gradient(135deg, var(--brand1), var(--brand2) 55%, var(--brand3)); display: grid; place-items: center; color: #fff; font-family: 'Caprasimo', serif; font-size: 19px; }
.brand-name span { background: linear-gradient(90deg, var(--brand1), var(--brand2), var(--brand3)); -webkit-background-clip: text; background-clip: text; color: transparent; }
.nav { margin-left: auto; display: flex; gap: 4px; }
.nav a { text-decoration: none; color: var(--muted); font-weight: 600; font-size: 15px; padding: 8px 12px; border-radius: 999px; }
.nav a:hover { color: var(--ink); background: #f1eefa; }
.nav a[aria-current="page"] { color: #fff; background: linear-gradient(135deg, var(--t1), var(--t2)); }
.menu-btn { display: none; margin-left: auto; background: none; border: 1px solid var(--line); border-radius: 10px; padding: 8px; color: var(--ink); cursor: pointer; }
@media (max-width: 960px) {
  .menu-btn { display: inline-flex; }
  .nav { display: none; position: absolute; top: 64px; left: 0; right: 0; flex-direction: column; background: #fff; padding: 12px 16px 18px; border-bottom: 1px solid var(--line); box-shadow: var(--shadow); }
  .nav.open { display: flex; }
  .nav a { padding: 12px 14px; }
}

/* hero */
.hero { position: relative; overflow: hidden; color: #fff; background: linear-gradient(120deg, var(--brand1) 0%, var(--brand2) 52%, var(--brand3) 100%); }
.hero::before, .hero::after { content: ""; position: absolute; border-radius: 50%; filter: blur(2px); opacity: .22; background: #fff; }
.hero::before { width: 420px; height: 420px; right: -120px; top: -160px; }
.hero::after { width: 260px; height: 260px; left: -90px; bottom: -120px; }
.hero .container { position: relative; padding: 84px 0 72px; }
.eyebrow { display: inline-flex; align-items: center; gap: 8px; background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.35); padding: 6px 14px; border-radius: 999px; font-weight: 700; font-size: 13px; letter-spacing: .06em; text-transform: uppercase; }
.hero h1 { font-size: clamp(38px, 6vw, 64px); line-height: 1.05; margin: 18px 0 16px; max-width: 820px; }
.hero p.lead { font-size: clamp(17px, 2vw, 20px); max-width: 640px; margin: 0 0 30px; color: #fff; opacity: .95; }
.stats { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 28px; }
.stat { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3); border-radius: 16px; padding: 12px 18px; }
.stat strong { display: block; font-size: 26px; line-height: 1.1; }
.stat span { font-size: 14px; opacity: .95; }

/* search */
.search { position: relative; max-width: 620px; }
.search label { position: absolute; left: -9999px; }
.search-box { display: flex; align-items: center; gap: 10px; background: #fff; border-radius: 16px; padding: 6px 6px 6px 16px; box-shadow: 0 12px 30px rgba(31,26,46,.25); color: var(--muted); }
.search-box input { flex: 1; border: 0; outline: none; font: inherit; font-size: 17px; color: var(--ink); padding: 12px 0; min-width: 0; background: transparent; }
.search-box kbd { font: 600 12px 'Figtree', sans-serif; color: var(--muted); border: 1px solid var(--line); border-radius: 6px; padding: 3px 7px; margin-right: 8px; }
@media (max-width: 700px) { .search-box kbd { display: none; } }
.results { position: absolute; top: calc(100% + 8px); left: 0; right: 0; background: #fff; color: var(--ink); border-radius: 16px; box-shadow: 0 18px 40px rgba(31,26,46,.22); padding: 8px; list-style: none; margin: 0; max-height: 420px; overflow: auto; z-index: 20; }
.results[hidden] { display: none; }
.results a { display: flex; gap: 12px; align-items: flex-start; padding: 10px 12px; border-radius: 12px; text-decoration: none; color: var(--ink); }
.results a:hover, .results a.active { background: #f4f1fd; }
.results .dot { width: 10px; height: 10px; border-radius: 50%; margin-top: 8px; background: linear-gradient(135deg, var(--t1), var(--t2)); }
.results strong { display: block; }
.results small { color: var(--muted); }
.results .empty { padding: 12px; color: var(--muted); }

/* sections */
.section { padding: 72px 0; }
.section-head { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 12px; margin-bottom: 28px; }
.section-head h2 { font-size: clamp(28px, 4vw, 40px); margin: 0; }
.section-head p { margin: 6px 0 0; color: var(--muted); max-width: 620px; }

/* track tiles */
.tracks { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; }
@media (max-width: 400px) { .tracks { grid-template-columns: 1fr; } }
.track-tile { position: relative; overflow: hidden; display: flex; flex-direction: column; gap: 10px; min-height: 230px; padding: 26px; border-radius: 24px; color: #fff; text-decoration: none; background: linear-gradient(135deg, var(--t1), var(--t2)); box-shadow: var(--shadow); transition: transform .18s ease, box-shadow .18s ease; }
.track-tile::after { content: ""; position: absolute; right: -60px; bottom: -60px; width: 200px; height: 200px; border-radius: 50%; background: rgba(255,255,255,.14); }
.track-tile:hover { transform: translateY(-4px); box-shadow: 0 18px 36px rgba(31,26,46,.18); }
.track-tile .tile-icon { width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center; background: rgba(255,255,255,.2); }
.track-tile h3 { font-size: 26px; margin: 6px 0 0; }
.track-tile p { margin: 0; opacity: .95; }
.track-tile .meta { margin-top: auto; display: flex; align-items: center; justify-content: space-between; font-weight: 700; position: relative; z-index: 1; }
.pill-count { background: rgba(255,255,255,.22); border-radius: 999px; padding: 4px 12px; font-size: 14px; }

/* guide cards */
.guides { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; }
@media (max-width: 380px) { .guides { grid-template-columns: 1fr; } }
.guide-card { position: relative; display: flex; flex-direction: column; gap: 10px; padding: 22px 22px 20px; background: #fff; border: 1px solid var(--line); border-radius: var(--radius); text-decoration: none; color: var(--ink); box-shadow: var(--shadow); transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease; overflow: hidden; }
.guide-card::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 5px; background: linear-gradient(90deg, var(--t1), var(--t2)); }
.guide-card:hover { transform: translateY(-3px); border-color: var(--tint-strong); box-shadow: 0 14px 30px rgba(31,26,46,.12); }
.guide-card .tag { align-self: flex-start; font-size: 12px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--accent-dark); background: var(--tint); padding: 4px 10px; border-radius: 999px; }
.guide-card h3 { font-size: 22px; margin: 2px 0 0; }
.guide-card p { margin: 0; color: var(--muted); font-size: 15px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 6px; }
.chip { font-size: 12.5px; font-weight: 600; color: var(--accent-dark); background: var(--tint); border-radius: 8px; padding: 3px 9px; }
.group-title { font-size: 24px; margin: 36px 0 14px; color: var(--accent-dark); }
.group-title:first-child { margin-top: 0; }
.read { display: inline-flex; align-items: center; gap: 6px; font-weight: 700; color: var(--accent); font-size: 14.5px; }

/* call-to-action band */
.cta { border-radius: 28px; padding: 40px; color: #fff; background: linear-gradient(120deg, #be123c, #7e22ce); display: grid; grid-template-columns: 1.4fr 1fr; gap: 24px; align-items: center; }
.cta h2 { font-size: clamp(26px, 3.5vw, 38px); margin: 0 0 8px; }
.cta p { margin: 0; opacity: .95; }
.cta .btns { display: flex; flex-wrap: wrap; gap: 12px; justify-content: flex-end; }
@media (max-width: 760px) { .cta { grid-template-columns: 1fr; padding: 28px; } .cta .btns { justify-content: flex-start; } }
.btn { display: inline-flex; align-items: center; gap: 8px; padding: 13px 20px; border-radius: 14px; font-weight: 700; text-decoration: none; }
.btn-light { background: #fff; color: #9f1239; }
.btn-ghost { color: #fff; border: 2px solid rgba(255,255,255,.7); }

/* track page */
.track-hero { color: #fff; background: linear-gradient(120deg, var(--t1), var(--t2)); position: relative; overflow: hidden; }
.track-hero::after { content: ""; position: absolute; right: -100px; top: -100px; width: 360px; height: 360px; border-radius: 50%; background: rgba(255,255,255,.14); }
.track-hero .container { position: relative; padding: 48px 0 56px; }
.crumbs { display: flex; gap: 8px; font-size: 14px; font-weight: 600; margin-bottom: 18px; }
.crumbs a { color: #fff; }
.track-hero h1 { font-size: clamp(36px, 5.5vw, 56px); margin: 10px 0 12px; line-height: 1.08; }
.track-hero p { max-width: 680px; font-size: 18px; margin: 0; opacity: .96; }
.track-hero .tile-icon { width: 60px; height: 60px; border-radius: 18px; display: grid; place-items: center; background: rgba(255,255,255,.2); }
.other-tracks { display: flex; flex-wrap: wrap; gap: 10px; }
.other-tracks a { display: inline-flex; align-items: center; gap: 8px; padding: 10px 16px; border-radius: 999px; text-decoration: none; color: #fff; font-weight: 700; background: linear-gradient(135deg, var(--t1), var(--t2)); }

/* footer */
.site-footer { background: #17132a; color: #d9d4ee; padding: 48px 0 32px; margin-top: 40px; }
.site-footer .grid { display: grid; grid-template-columns: 1.4fr repeat(2, 1fr); gap: 28px; }
.site-footer a { color: #f3efff; text-decoration: none; }
.site-footer a:hover { text-decoration: underline; }
.site-footer h4 { color: #fff; margin: 0 0 10px; font-size: 15px; letter-spacing: .04em; text-transform: uppercase; }
.site-footer ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 6px; }
.site-footer .brand { color: #fff; }
.site-footer small { display: block; margin-top: 28px; color: #b3add0; }
@media (max-width: 700px) { .site-footer .grid { grid-template-columns: 1fr; } }
'''

SITE_JS = '''// MiTechShots site script (generated by build_site.py)
(function () {
  var btn = document.querySelector('.menu-btn');
  var nav = document.getElementById('site-nav');
  if (btn && nav) {
    btn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  var input = document.getElementById('guide-search');
  var list = document.getElementById('search-results');
  if (!input || !list || !window.MT_GUIDES) return;
  var active = -1;

  function norm(s) { return s.toLowerCase(); }
  function render(q) {
    q = norm(q.trim());
    list.innerHTML = '';
    active = -1;
    if (!q) { list.hidden = true; input.setAttribute('aria-expanded', 'false'); return; }
    // every query word must match the start of a word in the guide (so "rag" finds RAG, not "storage")
    var words = q.split(/\\s+/).map(function (w) {
      return new RegExp('(^|[^a-z0-9])' + w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&'));
    });
    var hits = window.MT_GUIDES.filter(function (g) {
      var hay = norm(g.title + ' ' + g.desc + ' ' + g.topics.join(' ') + ' ' + g.track);
      return words.every(function (re) { return re.test(hay); });
    }).slice(0, 8);
    if (!hits.length) {
      list.innerHTML = '<li class="empty">No guides match "' + q.replace(/[<>&"]/g, '') + '"</li>';
    } else {
      hits.forEach(function (g) {
        var li = document.createElement('li');
        li.setAttribute('data-track', g.key);
        li.innerHTML = '<a href="' + g.url + '"><span class="dot"></span><span><strong></strong><small></small></span></a>';
        li.querySelector('strong').textContent = g.title;
        li.querySelector('small').textContent = g.track + ' \\u00b7 ' + g.desc;
        list.appendChild(li);
      });
    }
    list.hidden = false;
    input.setAttribute('aria-expanded', 'true');
  }
  function move(d) {
    var links = list.querySelectorAll('a');
    if (!links.length) return;
    if (active >= 0) links[active].classList.remove('active');
    active = (active + d + links.length) % links.length;
    links[active].classList.add('active');
    links[active].scrollIntoView({ block: 'nearest' });
  }
  input.addEventListener('input', function () { render(input.value); });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') { e.preventDefault(); move(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
    else if (e.key === 'Enter') {
      var links = list.querySelectorAll('a');
      if (links.length) { e.preventDefault(); (links[active >= 0 ? active : 0]).click(); }
    } else if (e.key === 'Escape') { input.value = ''; render(''); }
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.search')) { list.hidden = true; input.setAttribute('aria-expanded', 'false'); }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== input && !/input|textarea/i.test(document.activeElement.tagName)) {
      e.preventDefault(); input.focus();
    }
  });
})();
'''

# ---------------------------------------------------------------- page chrome
BASE_URL = 'https://mitechshots.com/'

def head(title, desc, extra='', page=''):
    canonical = f'<link rel="canonical" href="{BASE_URL}{page}">\n'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{esc_attr(desc)}">
<meta name="theme-color" content="#6d28d9">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Caprasimo&family=Figtree:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%236d28d9'/%3E%3Cstop offset='.55' stop-color='%23c026d3'/%3E%3Cstop offset='1' stop-color='%23c2410c'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='32' height='32' rx='9' fill='url(%23g)'/%3E%3Ctext x='16' y='22' font-family='Georgia' font-size='17' fill='white' text-anchor='middle'%3EM%3C/text%3E%3C/svg%3E">
{canonical}{extra}{ANALYTICS}
</head>'''

def header(current=None):
    cur = ' aria-current="page"'
    links = ''.join(
        f'<a href="{t["slug"]}.html" data-track="{t["key"]}"{cur if t["slug"] == current else ""}>{t["short"]}</a>'
        for t in TRACKS)
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container">
    <a class="brand" href="index.html" aria-label="{SITE} home"><span class="brand-mark">M</span><span class="brand-name"><span>{SITE}</span></span></a>
    <button class="menu-btn" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">{icon("menu")}</button>
    <nav class="nav" id="site-nav" aria-label="Tracks">{links}</nav>
  </div>
</header>'''

def footer():
    tr = ''.join(f'<li><a href="{t["slug"]}.html">{t["name"]}</a></li>' for t in TRACKS)
    pop = ''.join(f'<li><a href="{url(f)}">{title}</a></li>' for f, title, *_ in
                  [g for g in GUIDES if g[0] in ('SQL Interview Questions Reference.html', 'Spark Databricks Reference.html',
                                                  'Delta Lake Reference.html', 'Generative AI Reference.html', 'Kubernetes Reference.html')])
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="grid">
      <div>
        <a class="brand" href="index.html"><span class="brand-mark">M</span><span>{SITE}</span></a>
        <p>Free, practical study guides for data engineering, cloud, data science, generative AI and DevOps, with interview questions and worked examples.</p>
      </div>
      <div><h4>Tracks</h4><ul>{tr}</ul></div>
      <div><h4>Popular guides</h4><ul>{pop}</ul></div>
    </div>
    <small>© 2026 {SITE} · Built for learners preparing for data and AI roles.</small>
  </div>
</footer>
<script src="assets/site.js" defer></script>
</body>
</html>
'''

def guides_for(slug):
    return [g for g in GUIDES if slug in g[4]]

def guide_card(g, show_track=True):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    chips = ''.join(f'<span class="chip">{c}</span>' for c in topics)
    tag = f'<span class="tag">{t["name"]}</span>' if show_track else ''
    return (f'<a class="guide-card" data-track="{t["key"]}" href="{url(f)}">{tag}<h3 class="display">{title}</h3>'
            f'<p>{desc}</p><div class="chips">{chips}</div><span class="read">Read guide {icon("arrow", 18)}</span></a>')

def track_tile(t):
    n = len(guides_for(t['slug']))
    return (f'<a class="track-tile" data-track="{t["key"]}" href="{t["slug"]}.html"><span class="tile-icon">{icon(t["icon"], 28)}</span>'
            f'<h3 class="display">{t["name"]}</h3><p>{t["tagline"]}</p>'
            f'<span class="meta"><span class="pill-count">{n} guide{"s" if n != 1 else ""}</span>{icon("arrow")}</span></a>')

# ---------------------------------------------------------------- home page
def count_questions():
    total = 0
    for f in ('SQL Interview Questions Reference.html', 'DE Interview Questions Reference.html'):
        s, m, t = load(os.path.join(ROOT, f))
        total += len(re.findall(r'>Q\d+\.</span>', t))
    return total

def build_home(qcount):
    featured = ['SQL Interview Questions Reference.html', 'Spark Databricks Reference.html', 'Delta Lake Reference.html',
                'Generative AI Reference.html', 'Azure Reference.html', 'Kubernetes Reference.html']
    feat = ''.join(guide_card(g) for f in featured for g in GUIDES if g[0] == f)
    tiles = ''.join(track_tile(t) for t in TRACKS)
    return head(f'{SITE} · Data Engineering, Cloud &amp; AI Study Guides',
                'Practical study guides and interview prep for data engineering, cloud, data science, generative AI and DevOps.') + f'''
<body>
{header()}
<main id="main">
  <section class="hero">
    <div class="container">
      <span class="eyebrow">{icon("sparkle", 16)} Study guides · Interview prep</span>
      <h1 class="display">Learn data engineering, cloud &amp; AI the practical way.</h1>
      <p class="lead">Free reference guides with real code, architecture patterns and hundreds of interview questions, organised into six learning tracks.</p>
      <div class="search" role="search">
        <label for="guide-search">Search guides</label>
        <div class="search-box">{icon("search")}<input id="guide-search" type="search" placeholder="Search guides: Spark, RAG, SCD2, Kubernetes…" autocomplete="off" aria-controls="search-results" aria-expanded="false"><kbd>/</kbd></div>
        <ul class="results" id="search-results" hidden></ul>
      </div>
      <div class="stats">
        <div class="stat"><strong>{len(GUIDES)}</strong><span>in-depth guides</span></div>
        <div class="stat"><strong>{qcount}+</strong><span>interview questions</span></div>
        <div class="stat"><strong>{len(TRACKS)}</strong><span>learning tracks</span></div>
      </div>
    </div>
  </section>

  <section class="section" id="tracks">
    <div class="container">
      <div class="section-head"><div><h2 class="display">Explore by track</h2><p>Pick a track to see every guide in it, from fundamentals to production patterns.</p></div></div>
      <div class="tracks">{tiles}</div>
    </div>
  </section>

  <section class="section" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><h2 class="display">Popular guides</h2><p>Good places to start, whichever role you are preparing for.</p></div></div>
      <div class="guides">{feat}</div>
    </div>
  </section>

  <section class="section" style="padding-top: 0;">
    <div class="container">
      <div class="cta">
        <div><h2 class="display">Preparing for an interview?</h2><p>Work through {qcount}+ questions with model answers: SQL traps and puzzles, Spark, streaming, cloud, governance and system design.</p></div>
        <div class="btns"><a class="btn btn-light" href="interview-prep.html">Start practising {icon("arrow", 18)}</a><a class="btn btn-ghost" href="SQL%20Interview%20Questions%20Reference.html">SQL questions</a></div>
      </div>
    </div>
  </section>
</main>
<script>window.MT_GUIDES = {json.dumps(search_index(), ensure_ascii=False)};</script>
{footer()}'''

def search_index():
    out = []
    for f, title, desc, topics, tracks in (g[:5] for g in GUIDES):
        t = TRACK[tracks[0]]
        out.append(dict(title=html.unescape(title), desc=html.unescape(desc), topics=topics, url=url(f),
                        track=html.unescape(t['name']), key=t['key']))
    return out

# ---------------------------------------------------------------- track pages
def build_track(t):
    gs = guides_for(t['slug'])
    groups = []                                   # optional sub-sections, in first-seen order
    for g in gs:
        name = g[5] if len(g) > 5 else ''
        if name not in [n for n, _ in groups]:
            groups.append((name, []))
        next(lst for n, lst in groups if n == name).append(g)
    if len(groups) > 1:
        cards = ''.join(
            f'<h3 class="display group-title">{name}</h3>'
            f'<div class="guides">{"".join(guide_card(g, show_track=False) for g in items)}</div>'
            for name, items in groups)
    else:
        cards = '<div class="guides">' + ''.join(guide_card(g, show_track=False) for g in gs) + '</div>'
    others = ''.join(f'<a data-track="{o["key"]}" href="{o["slug"]}.html">{icon(o["icon"], 18)}{o["name"]}</a>'
                     for o in TRACKS if o is not t)
    return head(f'{t["name"]} · {SITE}', html.unescape(t['desc']), page=f'{t["slug"]}.html') + f'''
<body data-track="{t["key"]}">
{header(t["slug"])}
<main id="main">
  <section class="track-hero">
    <div class="container">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>{t["name"]}</span></nav>
      <span class="tile-icon">{icon(t["icon"], 30)}</span>
      <h1 class="display">{t["name"]}</h1>
      <p>{t["desc"]}</p>
    </div>
  </section>
  <section class="section">
    <div class="container">
      <div class="section-head"><div><h2 class="display">{len(gs)} guide{"s" if len(gs) != 1 else ""} in this track</h2><p>Each guide is a complete reference with explanations, code and diagrams.</p></div></div>
      {cards}
    </div>
  </section>
  <section class="section" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><h2 class="display">Explore other tracks</h2></div></div>
      <div class="other-tracks">{others}</div>
    </div>
  </section>
</main>
{footer()}'''

# ---------------------------------------------------------------- guide pages (bundled)
def guide_css(t):
    p = t['pal']
    nav_links = ''.join(f'<a href="{o["slug"]}.html">{o["short"]}</a>' for o in TRACKS)
    css = f'''  <style id="ux-theme">
    html {{ scroll-behavior: smooth; }}
    body {{ margin: 0; background: {p["desk"]}; }}
    doc-page {{ background: linear-gradient(180deg, {p["page"]} 0%, {p["desk"]} 100%); font-family: 'Figtree', sans-serif; color: {INK}; padding-top: 96px; }}
    h2[id], h3 {{ scroll-margin-top: 84px; }}
    ::selection {{ background: {p["border"]}; color: {INK}; }}
    a:focus-visible {{ outline: 3px solid {p["accent"]}; outline-offset: 3px; border-radius: 6px; }}
    .mt-nav {{ position: fixed; top: 0; left: 0; right: 0; z-index: 1000; min-height: 48px; box-sizing: border-box; display: flex; align-items: center; gap: 14px; padding: 10px 20px; background: linear-gradient(120deg, {p["g1"]}, {p["g2"]}); color: #fff; font-family: 'Figtree', sans-serif; box-shadow: 0 2px 12px rgba(31,26,46,.18); }}
    .mt-nav a {{ color: #fff; text-decoration: none; }}
    .mt-nav .mt-brand {{ display: inline-flex; align-items: center; gap: 8px; font-weight: 800; font-size: 17px; white-space: nowrap; }}
    .mt-nav .mt-mark {{ width: 28px; height: 28px; border-radius: 8px; background: rgba(255,255,255,.22); display: grid; place-items: center; font-family: 'Caprasimo', serif; }}
    .mt-nav .mt-links {{ display: flex; gap: 4px; margin-left: auto; overflow-x: auto; scrollbar-width: none; }}
    .mt-nav .mt-links a {{ padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 14px; white-space: nowrap; }}
    .mt-nav .mt-links a:hover, .mt-nav .mt-links a[aria-current="page"] {{ background: rgba(255,255,255,.22); }}
    doc-page td {{ overflow-wrap: anywhere; }}
    doc-page td code {{ overflow-wrap: break-word; }}
    @media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
    @media screen and (min-width: 761px) {{
      doc-page > * {{ max-width: 6.7in; box-sizing: border-box; }}
    }}
    @media screen and (max-width: 760px) {{
      doc-page {{ min-width: 0; padding: 60px 8px 12px; --doc-page-w: 100%; --doc-page-margin: 22px; }}
      [style*="grid-template-columns: repeat(2"], [style*="grid-template-columns: repeat(3"] {{ grid-template-columns: 1fr !important; }}
      h1 {{ font-size: 34px !important; }}
      doc-page > * {{ max-width: calc(100vw - 60px); box-sizing: border-box; }}
      doc-page p, doc-page li {{ overflow-wrap: anywhere; }}
      doc-page pre {{ max-width: calc(100vw - 60px); }}
      doc-page table {{ display: block; overflow-x: auto; max-width: calc(100vw - 60px); }}
      .mt-nav {{ padding: 8px 12px; min-height: 44px; }}
    }}
    @media print {{ doc-page {{ background: none; }} .mt-nav {{ display: none; }} }}
  </style>
'''
    return css

def guide_nav(t):
    cur = ' aria-current="page"'
    links = ''.join(f'<a href="{o["slug"]}.html"{cur if o is t else ""}>{o["short"]}</a>' for o in TRACKS)
    return (f'<header id="mt-nav" class="mt-nav"><a class="mt-brand" href="index.html"><span class="mt-mark">M</span>{SITE}</a>'
            f'<nav class="mt-links" aria-label="Tracks">{links}</nav></header>\n')

ALL_PALETTES = [PINK] + [t['pal'] for t in TRACKS]
RUNTIME_CAMEL_RE = re.compile(r'(\s)([a-z]+[A-Z][A-Za-z0-9]*)(\s*=)')   # same pattern the page runtime uses

def detect_palette(text):
    for pal in ALL_PALETTES:
        if pal['accent'] in text and pal['card'] in text:
            return pal
    raise ValueError('unknown palette')

def recolor(text, src, dst):
    # Map every known palette (not just the detected one) so pages mixing old and new content convert fully.
    mapping = dict(PINK_NEUTRALS)
    for pal in ALL_PALETTES:
        for k in TOKENS:
            h = pal[k].lower()
            assert mapping.get(h, dst[k]) == dst[k] or h in PINK_NEUTRALS, f'{h} used by two palette roles'
            mapping[h] = dst[k]
    pat = re.compile('|'.join(re.escape(h) for h in sorted(mapping, key=len, reverse=True)), re.I)
    return pat.sub(lambda m: mapping[m.group(0).lower()], text)

def theme_guide(g):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    path = os.path.join(ROOT, f)
    s, m, tpl = load(path)
    src = None                      # recolor maps every known palette, so no detection is needed
    tpl = recolor(tpl, src, t['pal'])
    # repair camelCase names the original page generator mangled (e.g. sc-camel-infer-schema → inferSchema)
    tpl = re.sub(r'sc-camel-([a-z0-9]+(?:-[a-z0-9]+)*)',
                 lambda mm: re.sub(r'-([a-z0-9])', lambda c: c.group(1).upper(), mm.group(1)), tpl)
    # The page runtime rewrites "<space>camelCase=" anywhere in the HTML (meant for attributes), which
    # mangles code like `header=True, inferSchema=True`. An empty span after the space stops the match.
    tpl = re.sub(r'(<pre[^>]*>)(.*?)(</pre>)',
                 lambda mm: mm.group(1) + RUNTIME_CAMEL_RE.sub(r'\1<span></span>\2\3', mm.group(2)) + mm.group(3),
                 tpl, flags=re.S)
    # stylesheet + nav
    tpl = re.sub(r'  <style id="ux-theme">.*?</style>\n', '', tpl, flags=re.S)
    tpl = tpl.replace('</helmet>', guide_css(t) + '</helmet>', 1)
    tpl = re.sub(r'<header id="mt-nav".*?</header>\n', '', tpl, flags=re.S)
    tpl = tpl.replace('<doc-page', guide_nav(t) + '<doc-page', 1)
    # back link → track page, kicker → track name
    tpl, n = re.subn(r'(<a href=")[^"]*(" style="display: inline-block; text-decoration: none;[^"]*">)← [^<]*(</a>)',
                     lambda mm: f'{mm.group(1)}{t["slug"]}.html{mm.group(2)}← {t["name"]}{mm.group(3)}', tpl, count=1)
    assert n == 1, f
    tpl = re.sub(r'(margin-bottom: 8px;">)[^<]*(</div>\s*<h1)', lambda mm: f'{mm.group(1)}{t["name"]}{mm.group(2)}', tpl, count=1)
    # the page script swaps in this template as the whole document, so it needs its own title and description
    tpl = re.sub(r'\n<title>[^<]*</title>\n<meta name="description" content="[^"]*">', '', tpl)
    tpl = tpl.replace('<meta charset="utf-8">',
                      f'<meta charset="utf-8">\n<title>{html.escape(html.unescape(title) + " · " + SITE)}</title>\n'
                      f'<meta name="description" content="{esc_attr(desc)}">', 1)
    save(path, s, m, tpl)
    # outside the template: loader colours and the document title
    s2 = open(path, encoding='utf-8').read()
    m2 = re.search(r'<script type="__bundler/template">.*?</script>', s2, re.S)
    outer_a, outer_b = recolor(s2[:m2.start()], src, t['pal']), recolor(s2[m2.end():], src, t['pal'])
    page_title = f'{html.unescape(title)} · {SITE}'
    outer_a = re.sub(r'<title>.*?</title>', f'<title>{html.escape(page_title)}</title>', outer_a, count=1)
    if '<meta name="description"' not in outer_a:
        outer_a = outer_a.replace('</title>', f'</title>\n  <meta name="description" content="{esc_attr(desc)}">', 1)
    else:
        outer_a = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc_attr(desc)}">', outer_a, count=1)
    # canonical URL
    outer_a = re.sub(r'\n  <link rel="canonical" href="[^"]*">', '', outer_a)
    outer_a = outer_a.replace('</title>', f'</title>\n  <link rel="canonical" href="{BASE_URL}{url(f)}">', 1)
    # a plain-HTML copy of the article for crawlers; the page script replaces the whole document on load
    outer_a = re.sub(r'\n<article id="mt-static".*?</article>', '', outer_a, flags=re.S)
    outer_a = re.sub(r'(<div id="__bundler_loading">.*?</div>)',
                     lambda mm: mm.group(1) + '\n' + static_article(tpl, t, title), outer_a, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8', newline='').write(outer_a + s2[m2.start():m2.end()] + outer_b)


def static_article(tpl, t, title):
    """Strip the guide's content down to semantic HTML (no styles, real table tags) for crawlers."""
    start = tpl.index('>', tpl.index('<doc-page')) + 1
    body = tpl[start:tpl.rindex('</doc-page>')]
    body = re.sub(r'sc-raw-(table|thead|tbody|tfoot|tr|td|th)', r'\1', body)
    body = re.sub(r'\s(style|data-[a-z-]+)="[^"]*"', '', body)
    body = body.replace('<span></span>', '')
    nav = (f'<nav><a href="index.html">{SITE} home</a> · <a href="{t["slug"]}.html">{t["name"]}</a></nav>')
    return f'<article id="mt-static">\n{nav}\n{body}\n</article>'

# ---------------------------------------------------------------- write everything
def write(name, text):
    p = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text)

for g in GUIDES:
    assert os.path.exists(os.path.join(ROOT, g[0])), g[0]
    theme_guide(g)
print('themed', len(GUIDES), 'guides')

q = count_questions()
write('assets/site.css', SITE_CSS)
write('assets/site.js', SITE_JS)
write('index.html', build_home(q))
for t in TRACKS:
    write(t['slug'] + '.html', build_track(t))
write('Reference Docs Index.html', head(f'{SITE}', 'Moved to the new home page.',
      '<meta http-equiv="refresh" content="0; url=index.html">\n<link rel="canonical" href="index.html">\n') +
      '\n<body><p>This page has moved. <a href="index.html">Go to the MiTechShots home page</a>.</p></body>\n</html>\n')
import datetime
today = datetime.date.today().isoformat()
pages = [''] + [f"{t['slug']}.html" for t in TRACKS] + [url(g[0]) for g in GUIDES]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n'
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{BASE_URL}{pg}</loc><lastmod>{today}</lastmod></url>\n' for pg in pages)
      + '</urlset>\n')
write('robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}sitemap.xml\n')
print('wrote home, tracks, assets, sitemap (%d urls);' % len(pages), q, 'interview questions')
