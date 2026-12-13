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
 dict(slug='advanced-data-engineering', key='adv', name='Advanced Data Engineering', short='Advanced DE',
      tagline='A complete programme: SQL to GenAI, with tested examples',
      desc='A six-module path from advanced SQL and Python through warehousing, modelling case studies, tools, cloud, DevOps, DSA and GenAI systems, every topic explained with tested examples.',
      icon='layers',
      pal=dict(page='#f2f8f7', card='#e0efec', border='#c3e0da', accent='#2c5a55', heading='#23514c', kicker='#2f6b64',
               pillbg='#d8ece8', pilltext='#1f4a45', codebg='#10241f', desk='#e8f3f1', g1='#2f6b64', g2='#6d28d9')),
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
INK, MUTED = '#2f2619', '#66594a'
PINK_NEUTRALS = {'#2b1e25': INK, '#5e4a55': MUTED, '#1f1a2e': INK, '#4b4760': MUTED}
TOKENS = ['page', 'card', 'border', 'accent', 'heading', 'kicker', 'pillbg', 'pilltext', 'codebg', 'desk']

# ---------------------------------------------------------------- design system (warm natural palette)
FONTS_URL = ('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700'
             '&family=Fraunces:opsz,wght,SOFT@9..144,600..800,0..100&display=swap')
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' "
           "fill='%23a9471f'/%3E%3Ctext x='16' y='23' font-family='Georgia' font-weight='700' font-size='19' fill='%23f6ede1' "
           "text-anchor='middle'%3EM%3C/text%3E%3C/svg%3E")
# tile colour, accessible accent text, light tint for each track
DESIGN = {'de': ('#c25b2f', '#9a3f1a', '#f6e1d5'), 'cloud': ('#6b7a3a', '#4e5a22', '#e7ebd5'),
          'ds': ('#e2b547', '#7a5a0c', '#f7ebc8'), 'genai': ('#a68bc9', '#5e4580', '#ece3f4'),
          'devops': ('#d9774f', '#9a4424', '#f7e2d8'), 'interview': ('#8e5a3c', '#7a4127', '#f1e2d8'),
          'adv': ('#3f7a74', '#2c5a55', '#dcebe8')}
# one palette for every guide page, so all text pages look the same
GUIDE_PAL = dict(page='#fcf8f1', card='#efe3d2', border='#e3d3bd', accent='#a9471f', heading='#8a3716', kicker='#a9471e',
                 pillbg='#e7dcf0', pilltext='#5e4580', codebg='#2b2117', desk='#f6ede1')

# ---------------------------------------------------------------- guides (tracks: first one sets the page theme)
GUIDES = [
 ('Hadoop HDFS Reference.html', 'Hadoop &amp; HDFS', 'Big data fundamentals, HDFS architecture, replication and fault tolerance, Hive and its evolution.', ['HDFS', 'YARN', 'Hive'], ['data-engineering']),
 ('Spark Databricks Reference.html', 'Spark &amp; Databricks', 'DataFrames, joins, tuning and salting, cluster sizing, Delta, Auto Loader, Lakeflow and production Databricks.', ['PySpark', 'Databricks', 'Tuning'], ['data-engineering']),
 ('Databricks Advanced Reference.html', 'Databricks Advanced', 'Unity Catalog grants, row filters and masks, SCD Type 2 with Delta MERGE and Lakeflow AUTO CDC, declarative pipelines, streaming, performance, Asset Bundles and a quick-reference table.', ['Unity Catalog', 'SCD2', 'Lakeflow'], ['data-engineering']),
 ('Streaming Kafka Kinesis Reference.html', 'Apache Kafka &amp; Stream Processing', 'Kafka internals, producers and consumers with verified defaults, delivery guarantees, security, Connect, Debezium CDC and Spark Structured Streaming.', ['Kafka', 'Spark', 'CDC'], ['data-engineering']),
 ('Data Architecture Patterns Reference.html', 'Data Architecture Patterns', 'Lambda vs Kappa with worked examples, medallion, lakehouse, data mesh, CDC and outbox, streaming reliability and reference architectures.', ['Lambda', 'Kappa', 'Data Mesh'], ['data-engineering']),
 ('Data Architect Reference.html', 'Enterprise Data Architect', 'Architecture styles, table formats, governance, security and lineage across clouds, plus implementing lakes, warehouses, lakehouses and data mesh, and modernising legacy systems.', ['Architecture', 'Governance', 'Modernisation'], ['data-engineering']),
 ('PyFlink Reference.html', 'PyFlink', 'Flink architecture, PyFlink and Flink SQL with Kafka, eight sink connectors, fraud and session use cases, checkpoints, savepoints, and Flink vs Spark.', ['Flink', 'Streaming', 'State'], ['data-engineering']),
 ('Streaming Architecture Reference.html', 'Streaming Architecture', 'Fourteen comparisons such as Kafka vs Kinesis and Spark vs Flink, six end-to-end streaming projects with code, and capacity planning with AWS costs.', ['Architecture', 'Projects', 'Sizing'], ['data-engineering']),
 ('Streaming Troubleshooting Reference.html', 'Streaming Troubleshooting', '35 simulated production incidents for Kafka, Spark, Flink, Kinesis and Firehose: symptoms, logs, root cause, fix, prevention and an interview-ready answer.', ['Scenarios', 'Kafka', 'Flink'], ['data-engineering']),
 ('Streaming Interview Reference.html', 'Streaming Interview Questions', 'Kafka, Flink, Spark streaming, Kinesis and Firehose interview questions for six roles, practice sets with explained answers, coding exercises and quick revision.', ['Interview', 'Practice', 'Kafka'], ['data-engineering']),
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
 ('AWS Revision Sheet Reference.html', 'AWS Services Revision Sheet', 'Every major AWS service for architect and senior data engineer interviews: use, expert tip, confusable pairs, key numbers, reference architectures and rapid-fire questions.', ['Revision', 'Interviews', 'AWS'], ['cloud'], 'Overviews'),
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
 ('AWS Kinesis Reference.html', 'Amazon Kinesis', 'Data Streams shards, limits and capacity modes, boto3 producers and consumers, Firehose delivery, Lambda transforms, dynamic partitioning and Parquet.', ['Kinesis', 'Firehose', 'Streaming'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS MSK Reference.html', 'Amazon MSK', 'Managed Kafka options, IAM authentication, Python and Spark clients, MSK Connect and operations.', ['Kafka', 'MSK', 'IAM'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS SQS Reference.html', 'Amazon SQS', 'Standard vs FIFO, visibility timeout, producers and consumers, DLQs and redrive, Lambda integration and patterns.', ['SQS', 'Queues', 'DLQ'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS SNS EventBridge Reference.html', 'Amazon SNS &amp; EventBridge', 'Fan-out with filter policies, pipeline alerting, EventBridge rules, Scheduler and Pipes, messaging comparison.', ['SNS', 'EventBridge', 'Alerts'], ['cloud'], 'Streaming &amp; Messaging'),
 ('AWS Step Functions Reference.html', 'AWS Step Functions', 'A full ETL state machine, .sync and callbacks, data passing, Map and Distributed Map, retries and monitoring.', ['Orchestration', 'ASL', 'Workflows'], ['cloud'], 'Orchestration &amp; IaC'),
 ('AWS CloudFormation Reference.html', 'AWS CloudFormation', 'Templates and change sets, a full data-lake stack, intrinsic functions, safe deployments, CDK and SAM.', ['IaC', 'CDK', 'Templates'], ['cloud'], 'Orchestration &amp; IaC'),
 ('AWS Migration Use Case 1 Reference.html', 'AWS Migration Use Case 1', 'A full data-centre migration to AWS: 7 Rs, landing zone, Direct Connect and VPN, EC2, Lambda, DMS, Redshift and EMR, security, CI/CD, cutover and multi-region DR, with architecture diagrams.', ['Migration', 'DMS', 'DR'], ['cloud'], 'Use Cases'),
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

from adv_cards import ADV_GUIDES
GUIDES += ADV_GUIDES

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
 'code': '<path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/>',
 'check': '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16.5 9"/>',
 'layers': '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
 'book': '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/><path d="M9 7h6"/>',
 'badge': '<circle cx="12" cy="9" r="6"/><path d="M8.5 14L7 22l5-3 5 3-1.5-8"/>',
}
def icon(name, size=24, cls='icon'):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')

# ---------------------------------------------------------------- shared CSS
def track_css_vars():
    return '\n'.join(f'[data-track="{k}"] {{ --tile: {v[0]}; --accent: {v[1]}; --tint: {v[2]}; }}' for k, v in DESIGN.items())

SITE_CSS = """/* MiTechShots site styles (generated by build_site.py) */
:root {
  --cream: #f6ede1; --paper: #fcf8f2; --sand: #efe3d2; --line: #e3d3bd;
  --ink: #2f2619; --muted: #66594a; --rust: #a9471f; --rust-dark: #8a3716;
  --clay: #e07b5a; --lav: #dccfe8; --lav-soft: #ece4f3; --plum: #5e4580;
  --mustard: #f2c14e; --olive: #59632c; --coffee: #2b2117;
  --radius: 22px; --shadow: 0 1px 2px rgba(47,38,25,.06), 0 10px 30px rgba(47,38,25,.07);
  --serif: 'Fraunces', Georgia, serif; --sans: 'DM Sans', system-ui, sans-serif;
  --tile: #c25b2f; --accent: #9a3f1a; --tint: #f6e1d5;
}
""" + track_css_vars() + """
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; font-family: var(--sans); font-size: 17px; color: var(--ink); background: var(--cream); line-height: 1.6; }
a { color: var(--rust); }
img, svg { flex-shrink: 0; }
.container { width: min(1360px, 100% - 48px); margin-inline: auto; }
.display { font-family: var(--serif); font-weight: 800; letter-spacing: -.015em; font-variation-settings: "SOFT" 100, "opsz" 96; }
.kicker { display: inline-block; font-size: 13px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--rust); }
.wave { display: block; width: 120px; height: 14px; color: var(--lav); margin: 14px 0 0; }
.wave.rust { color: var(--clay); }
.skip { position: absolute; left: -999px; top: 8px; background: var(--paper); padding: 8px 14px; border-radius: 8px; z-index: 100; }
.skip:focus { left: 8px; }
:focus-visible { outline: 3px solid var(--rust); outline-offset: 3px; border-radius: 8px; }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } *, *::before, *::after { animation: none !important; transition: none !important; } }

/* header */
.site-header { position: sticky; top: 0; z-index: 50; background: rgba(246,237,225,.96); backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }
.site-header .container { display: flex; align-items: center; gap: 24px; min-height: 68px; }
.brand { display: inline-flex; flex-direction: column; align-items: flex-start; line-height: 1; text-decoration: none; color: var(--ink); }
.brand-name { font-family: var(--serif); font-weight: 800; font-size: 28px; letter-spacing: -.02em; font-variation-settings: "SOFT" 100; }
.brand-name b { color: var(--rust); font-weight: 800; }
.brand-sub { font-size: 10.5px; font-weight: 700; letter-spacing: .28em; text-transform: uppercase; color: var(--muted); margin-top: 5px; }
/* the main navigation (.mn-*) is NAV_CSS in site_nav.py */

/* buttons */
.btn { display: inline-flex; align-items: center; gap: 10px; padding: 15px 24px; border-radius: 999px; font-weight: 700; font-size: 13px; letter-spacing: .12em; text-transform: uppercase; text-decoration: none; transition: transform .15s ease, background .15s ease; }
.btn:hover { transform: translateY(-1px); }
.btn-rust { background: var(--rust); color: #fff; }
.btn-rust:hover { background: var(--rust-dark); }
.btn-line { border: 2px solid currentColor; color: var(--ink); }
.btn-cream { background: var(--cream); color: var(--rust-dark); }
.circle-btn { width: 38px; height: 38px; border-radius: 50%; display: grid; place-items: center; background: var(--lav); color: var(--plum); }

/* hero */
.hero { padding: 28px 0 0; }
.hero-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 36px; align-items: center; }
.hero-copy { padding: 8px 0 28px; display: flex; flex-direction: column; justify-content: center; }
.hero h1 { font-size: clamp(40px, 4.6vw, 66px); line-height: 1; margin: 12px 0 0; text-wrap: balance; }
.hero .lead { font-size: 18px; max-width: 560px; margin: 16px 0 22px; color: var(--muted); }
.hero-actions { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 18px; }
.stats { display: flex; flex-wrap: wrap; gap: 28px; margin-top: 24px; padding-top: 18px; border-top: 1px solid var(--line); }
.stat strong { display: block; font-family: var(--serif); font-size: 30px; line-height: 1; font-weight: 800; }
.stat span { font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
.hero-art { position: relative; min-height: 400px; border-radius: 200px 32px 32px 32px; background: var(--rust); overflow: hidden; }
.hero-art::before { content: ""; position: absolute; inset: 0; background: repeating-linear-gradient(0deg, rgba(255,255,255,.07) 0 2px, transparent 2px 64px), repeating-linear-gradient(90deg, rgba(255,255,255,.07) 0 2px, transparent 2px 64px); }
.hero-art .plinth { display: none; position: absolute; left: 50%; bottom: 34px; transform: translateX(-50%); width: 300px; height: 56px; border-radius: 50%; background: #a597b8; box-shadow: inset 0 -12px 0 rgba(0,0,0,.12); }
.code-card { position: absolute; left: 50%; top: 58px; transform: translateX(-50%) rotate(-3deg); width: min(430px, 80%); background: var(--paper); border-radius: 22px; box-shadow: 0 24px 50px rgba(43,33,23,.35); overflow: hidden; }
.code-card .bar { display: flex; gap: 7px; padding: 14px 18px; background: var(--sand); }
.code-card .bar i { width: 11px; height: 11px; border-radius: 50%; background: var(--clay); }
.code-card .bar i:nth-child(2) { background: var(--mustard); } .code-card .bar i:nth-child(3) { background: var(--olive); }
.code-card pre { margin: 0; padding: 16px 20px 18px; font: 500 13.5px/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; color: var(--ink); white-space: pre; overflow: hidden; }
.code-card .k { color: var(--rust); font-weight: 700; } .code-card .s { color: var(--olive); } .code-card .c { color: #9a8a74; }
.note-chip { position: absolute; display: inline-flex; align-items: center; gap: 8px; background: var(--paper); color: var(--ink); border-radius: 999px; padding: 10px 16px; font-weight: 700; font-size: 14px; box-shadow: 0 10px 24px rgba(43,33,23,.25); }
.note-chip svg { color: var(--olive); }
.badge { position: absolute; width: 124px; height: 124px; border-radius: 50%; background: var(--mustard); color: var(--ink); display: grid; place-items: center; box-shadow: 0 10px 24px rgba(43,33,23,.22); }
.badge svg.ring { position: absolute; inset: 0; animation: spin 26s linear infinite; }
.badge .mid { color: var(--plum); }
@keyframes spin { to { transform: rotate(360deg); } }

/* search */
.search { position: relative; max-width: 600px; }
.search label { position: absolute; left: -9999px; }
.search-box { display: flex; align-items: center; gap: 12px; background: var(--paper); border: 1.5px solid var(--line); border-radius: 999px; padding: 6px 8px 6px 20px; color: var(--muted); box-shadow: var(--shadow); }
.search-box input { flex: 1; border: 0; outline: none; font: inherit; font-size: 17px; color: var(--ink); padding: 12px 0; min-width: 0; background: transparent; }
.search-box kbd { font: 700 12px var(--sans); color: var(--muted); border: 1px solid var(--line); border-radius: 6px; padding: 3px 8px; margin-right: 8px; }
@media (max-width: 700px) { .search-box kbd { display: none; } }
.results { position: absolute; top: calc(100% + 8px); left: 0; right: 0; background: var(--paper); color: var(--ink); border: 1px solid var(--line); border-radius: 20px; box-shadow: 0 18px 40px rgba(47,38,25,.18); padding: 8px; list-style: none; margin: 0; max-height: 420px; overflow: auto; z-index: 20; }
.results[hidden] { display: none; }
.results a { display: flex; gap: 12px; align-items: flex-start; padding: 10px 12px; border-radius: 14px; text-decoration: none; color: var(--ink); }
.results a:hover, .results a.active { background: var(--sand); }
.results .dot { width: 10px; height: 10px; border-radius: 50%; margin-top: 8px; background: var(--tile); }
.results strong { display: block; }
.results small { color: var(--muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.results .empty { padding: 12px; color: var(--muted); }
/* question bank */
.qa-wrap { max-width: 900px; padding-top: 28px; padding-bottom: 56px; }
.qa .crumbs { display: flex; flex-wrap: wrap; gap: 8px; font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin-bottom: 18px; }
.qa .crumbs a { color: var(--rust); text-decoration: none; }
.qa .crumbs a:hover { text-decoration: underline; }
.qa-meta { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }
.qa-topic { font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.lvl { display: inline-block; flex-shrink: 0; font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 4px 10px; border-radius: 999px; }
.lvl-1 { background: #e7ebd5; color: var(--olive); }
.lvl-2 { background: var(--mustard); color: var(--ink); }
.lvl-3 { background: var(--rust); color: #fff; }
.lvl-4 { background: var(--plum); color: #fff; }
.qa-title { font-size: clamp(30px, 3.4vw, 44px); line-height: 1.1; margin: 0 0 26px; text-wrap: balance; }
.qa h2 { font-family: var(--serif); font-size: 26px; margin: 40px 0 12px; }
.qa h3 { font-size: 17px; margin: 26px 0 10px; }
.qa p, .qa li { font-size: 17px; line-height: 1.7; }
.qa ul { padding-left: 22px; }
.qa li { margin-bottom: 8px; }
.qa code { font: 500 .88em ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background: var(--sand); padding: 1px 6px; border-radius: 6px; }
.qa-scenario { background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--plum); border-radius: 16px; padding: 4px 24px 8px; }
.qa-scenario h2 { font-size: 13px; font-family: var(--sans); font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--plum); margin: 16px 0 4px; }
.qa-answer { margin-top: 22px; background: var(--lav-soft); border-radius: 16px; padding: 0 24px; }
.qa-answer summary { cursor: pointer; display: flex; flex-wrap: wrap; align-items: baseline; gap: 12px; padding: 16px 0; font-weight: 700; list-style: none; }
.qa-answer summary::-webkit-details-marker { display: none; }
.qa-answer summary span { font-size: 13px; letter-spacing: .12em; text-transform: uppercase; color: var(--plum); }
.qa-answer summary span::before { content: "+ "; }
.qa-answer[open] summary span::before { content: "− "; }
.qa-answer summary small { font-weight: 500; color: var(--muted); font-size: 14px; }
.qa-answer[open] summary small { display: none; }
.qa-answer p { margin: 0 0 18px; }
.qa-note { color: var(--muted); font-size: 15px !important; }
.qa-code, .qa-out { position: relative; margin: 10px 0 14px; }
.qa-code pre { margin: 0; background: var(--coffee); color: #fcf8f1; padding: 30px 22px 18px; border-radius: 16px; overflow-x: auto; font: 500 14px/1.65 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.qa-code code { background: none; padding: 0; font: inherit; }
.qa-code .k { color: var(--mustard); } .qa-code .s { color: var(--clay); } .qa-code .c { color: #9a8a74; }
.qa-lang { position: absolute; top: 9px; left: 22px; font-size: 10.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #9a8a74; }
.qa-out .qa-lang { position: static; display: block; margin-bottom: 6px; color: var(--muted); }
.qa-out pre { margin: 0; background: var(--paper); border: 1px solid var(--line); border-radius: 12px; padding: 12px 18px; overflow-x: auto; font: 500 14px/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.qa-error pre { border-left: 4px solid var(--rust); }
.qa-table { overflow-x: auto; border: 1px solid var(--line); border-radius: 12px; }
.qa-table table { border-collapse: collapse; width: 100%; font-size: 14.5px; }
.qa-table th { background: var(--lav-soft); text-align: left; font-size: 12px; letter-spacing: .06em; padding: 8px 14px; white-space: nowrap; }
.qa-table td { padding: 7px 14px; border-top: 1px solid var(--line); font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; white-space: nowrap; }
.qa-table tr:nth-child(even) td { background: var(--paper); }
.qa-copy { position: absolute; top: 8px; right: 10px; font: 700 11px var(--sans); letter-spacing: .1em; text-transform: uppercase; color: #fcf8f1; background: var(--coffee); border: 1px solid rgba(252,248,241,.35); border-radius: 999px; padding: 5px 12px; cursor: pointer; }
.qa-copy:hover, .qa-copy:focus-visible { border-color: #fcf8f1; }
.qa-data { margin: 8px 0 4px; }
.qa-data summary { cursor: pointer; font-weight: 700; color: var(--rust); }
.qa-mistakes li::marker { color: var(--rust); }
.qa-rels { display: grid; gap: 10px; }
.qa-rel { display: flex; gap: 12px; align-items: baseline; padding: 14px 18px; background: var(--paper); border: 1px solid var(--line); border-radius: 14px; text-decoration: none; color: var(--ink); }
.qa-rel:hover { border-color: var(--rust); }
.qa-rel strong { font-weight: 600; }
.qa-guide { margin-top: 36px; color: var(--muted); }
.qa-guide a, .qa p a { color: var(--rust); }
.qa-pns { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 24px; }
.qa-pn { display: block; padding: 14px 18px; border: 1px solid var(--line); border-radius: 14px; text-decoration: none; color: var(--ink); font-weight: 600; line-height: 1.4; }
.qa-pn small { display: block; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
.qa-pn:hover { border-color: var(--rust); }
.qa-next { text-align: right; }
.qa-filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 22px 0 8px; }
.qa-filter { font: 700 12px var(--sans); letter-spacing: .1em; text-transform: uppercase; padding: 9px 16px; border-radius: 999px; border: 1.5px solid var(--line); background: var(--paper); color: var(--ink); cursor: pointer; }
.qa-filter[aria-pressed="true"] { background: var(--rust); border-color: var(--rust); color: #fff; }
.qa-group h2 { margin-top: 34px; }
.qa-list { list-style: none; padding: 0 !important; margin: 0; display: grid; gap: 8px; }
.qa-list li { margin: 0; }
.qa-list a { display: flex; gap: 14px; align-items: baseline; padding: 14px 18px; background: var(--paper); border: 1px solid var(--line); border-radius: 14px; text-decoration: none; color: var(--ink); font-weight: 600; }
.qa-list a:hover { border-color: var(--rust); }
.qa-list .lvl { min-width: 104px; text-align: center; }
@media (max-width: 700px) {
  .qa-pns { grid-template-columns: 1fr; } .qa-next { text-align: left; }
  .qa-list a, .qa-rel { flex-direction: column; gap: 8px; } .qa-list .lvl { min-width: 0; }
  .qa p, .qa li { font-size: 16px; }
}
.results .group { padding: 10px 12px 4px; font-size: 11.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); }
.results mark { background: #f3d98b; color: inherit; border-radius: 3px; padding: 0 1px; }


/* sections */
.section { padding: 52px 0; }
.section-split { display: grid; grid-template-columns: minmax(230px, 270px) 1fr; gap: 36px; align-items: start; }
.section-intro h2 { font-size: clamp(30px, 2.8vw, 42px); line-height: 1.04; margin: 10px 0 0; }
.section-intro p { color: var(--muted); margin: 22px 0 22px; }
.text-link { font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--ink); text-underline-offset: 6px; }
.section-head { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 16px; margin-bottom: 22px; }
.section-head h2 { font-size: clamp(30px, 2.8vw, 42px); line-height: 1.04; margin: 8px 0 0; }
.section-head p { margin: 10px 0 0; color: var(--muted); max-width: 620px; }

/* track cards */
.tracks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.track-card { display: flex; flex-direction: column; background: var(--paper); border-radius: var(--radius); overflow: hidden; text-decoration: none; color: var(--ink); box-shadow: var(--shadow); transition: transform .18s ease, box-shadow .18s ease; }
.track-card:hover { transform: translateY(-4px); box-shadow: 0 20px 40px rgba(47,38,25,.14); }
.track-card .art { position: relative; height: 120px; background: var(--tile); display: grid; place-items: center; color: rgba(255,255,255,.95); overflow: hidden; }
.track-card .art::before { content: ""; position: absolute; width: 230px; height: 230px; border-radius: 50%; background: rgba(255,255,255,.12); right: -60px; top: -80px; }
.track-card .art::after { content: ""; position: absolute; width: 120px; height: 120px; border-radius: 50%; background: rgba(255,255,255,.1); left: -30px; bottom: -40px; }
.track-card .art svg { width: 54px; height: 54px; position: relative; }
.track-card .body { padding: 16px 20px 18px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
.track-card h3 { margin: 0; font-size: 14px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
.track-card p { margin: 0; color: var(--muted); font-size: 15.5px; }
.track-card .foot { display: flex; align-items: center; justify-content: space-between; margin-top: auto; padding-top: 14px; font-weight: 700; }
.count { font-size: 12.5px; letter-spacing: .1em; text-transform: uppercase; color: var(--accent); }

/* guide cards */
.guides { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 18px; }
.guide-card { position: relative; display: flex; flex-direction: column; gap: 10px; padding: 0 0 22px; background: var(--paper); border-radius: var(--radius); text-decoration: none; color: var(--ink); box-shadow: var(--shadow); overflow: hidden; transition: transform .16s ease, box-shadow .16s ease; }
.guide-card:hover { transform: translateY(-3px); box-shadow: 0 18px 36px rgba(47,38,25,.14); }
.guide-card .strip { height: 10px; background: var(--tile); }
.guide-card .inner { padding: 14px 22px 0; display: flex; flex-direction: column; gap: 10px; flex: 1; }
.guide-card .tag { align-self: flex-start; font-size: 11.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.guide-card h3 { font-size: 23px; line-height: 1.12; margin: 0; }
.guide-card p { margin: 0; color: var(--muted); font-size: 15.5px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 8px; }
.chip { font-size: 12.5px; font-weight: 700; color: var(--accent); background: var(--tint); border-radius: 999px; padding: 4px 11px; }
.gc-two .gc-main { color: inherit; text-decoration: none; }
.gc-two .gc-main::after { content: ""; position: absolute; inset: 0; }
.gc-two:has(.gc-main:focus-visible) { outline: 3px solid var(--rust); outline-offset: 3px; }
.gc-practise { position: relative; z-index: 1; align-self: flex-start; margin: 4px 22px 0; padding: 6px 0; font-size: 15px; font-weight: 700; color: var(--rust); text-underline-offset: 3px; }
.guide-card .foot { display: flex; align-items: center; justify-content: space-between; padding: 14px 22px 0; }
.read { font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--ink); }
.group-title { font-size: 30px; margin: 46px 0 18px; }
.group-title:first-child { margin-top: 0; }

/* story band */
.story { display: grid; grid-template-columns: 1.1fr 1fr 0.8fr; gap: 0; border-radius: 26px; overflow: hidden; }
.story-copy { background: var(--rust); color: #fff; padding: 36px 36px; display: flex; flex-direction: column; justify-content: center; }
.story-copy .kicker { color: #ffe8c9; }
.story-copy h2 { font-size: clamp(28px, 2.6vw, 40px); line-height: 1.04; margin: 10px 0 12px; }
.story-copy p { margin: 0 0 28px; opacity: .95; }
.story-stats { background: var(--sand); padding: 30px 32px; display: grid; gap: 14px; align-content: center; }
.story-stats div { border-bottom: 1px solid var(--line); padding-bottom: 12px; }
.story-stats div:last-child { border-bottom: 0; }
.story-stats strong { display: block; font-family: var(--serif); font-size: 34px; line-height: 1; }
.story-stats span { color: var(--muted); font-size: 15px; }
.story-badge { position: relative; background: var(--lav); display: grid; place-items: center; padding: 40px; }
.story-badge .badge { position: relative; width: 170px; height: 170px; background: transparent; box-shadow: none; color: var(--plum); }
.story-badge small { position: absolute; bottom: 28px; left: 0; right: 0; text-align: center; font-weight: 700; font-size: 12.5px; letter-spacing: .12em; text-transform: uppercase; color: var(--plum); }

/* track page */
.track-hero { padding: 24px 0 0; }
.crumbs { display: flex; gap: 8px; font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; margin-bottom: 18px; color: var(--muted); }
.crumbs a { color: var(--ink); }
.track-hero h1 { font-size: clamp(40px, 4.6vw, 66px); line-height: 1; margin: 10px 0 0; }
.track-hero p.lead { max-width: 620px; font-size: 18px; margin: 14px 0 0; color: var(--muted); }
.track-hero .hero-art { min-height: 260px; background: var(--tile); border-radius: 130px 28px 28px 28px; }
.track-hero .big-icon { position: absolute; inset: 0; display: grid; place-items: center; color: rgba(255,255,255,.95); }
.track-hero .big-icon svg { width: 110px; height: 110px; }
.other-tracks { display: flex; flex-wrap: wrap; gap: 12px; }
.other-tracks a { display: inline-flex; align-items: center; gap: 10px; padding: 12px 20px; border-radius: 999px; text-decoration: none; color: var(--ink); font-weight: 700; font-size: 13px; letter-spacing: .1em; text-transform: uppercase; background: var(--paper); box-shadow: var(--shadow); }
.other-tracks a span { width: 12px; height: 12px; border-radius: 50%; background: var(--tile); }

/* footer */
.site-footer { background: var(--sand); color: var(--ink); padding: 44px 0 24px; margin-top: 20px; border-top: 1px solid var(--line); }
.site-footer .grid { display: grid; grid-template-columns: 1.5fr 1fr 1fr 1fr; gap: 34px; }
.site-footer p { color: var(--muted); max-width: 360px; }
.site-footer a { color: var(--ink); text-decoration: none; }
.site-footer a:hover { color: var(--rust); text-decoration: underline; }
.site-footer h4 { margin: 0 0 14px; font-size: 12.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--rust); }
.site-footer ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.site-footer small { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px; margin-top: 40px; padding-top: 20px; border-top: 1px solid var(--line); color: var(--muted); font-size: 13px; letter-spacing: .06em; }

/* responsive */
@media (max-width: 1100px) {
  .tracks { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .section-split { grid-template-columns: 1fr; }
  .story { grid-template-columns: 1fr 1fr; } .story-badge { grid-column: 1 / -1; min-height: 280px; }
  .site-footer .grid { grid-template-columns: 1fr 1fr; }
}
@media (max-width: 900px) {
  .hero-grid { grid-template-columns: 1fr; }
  .hero-copy { padding: 24px 0 8px; }
  .hero-art { min-height: 440px; border-radius: 160px 28px 28px 28px; }
  .track-hero .hero-art { min-height: 260px; }
  .story { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .container { width: min(1360px, 100% - 32px); }
  .tracks { grid-template-columns: 1fr; }
  .site-footer .grid { grid-template-columns: 1fr; }
  .hero-art { min-height: 380px; }
  .code-card { top: 60px; } .code-card pre { font-size: 12.5px; padding: 16px; }
  .hero-art .plinth { width: 240px; }
  .section { padding: 60px 0; }
  .story-copy, .story-stats { padding: 36px 26px; }
}
"""

HOME_CSS = r'''
/* home page: narrower, centred content; 4-column tracks; compact guide cards; recently published */
.home main .container { width: min(1240px, 100% - 48px); }
.tracks-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.home .track-card p { font-size: 16px; line-height: 1.5; }
.home .section-head p { font-size: 17.5px; }
.home .chip { font-size: 13px; }
.gc-compact { gap: 6px; padding-bottom: 18px; }
.gc-compact .inner { gap: 8px; padding-top: 12px; }
.gc-compact h3 { font-size: 21px; line-height: 1.15; }
.gc-compact p { font-size: 16px; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.gc-top { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
.gc-top time { font-size: 13px; font-weight: 600; color: var(--muted); white-space: nowrap; }
.gc-meta { font-size: 14px; font-weight: 700; color: var(--ink); margin-top: auto; padding-top: 4px; }
.gc-compact .foot { padding-top: 8px; }
.recent-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
@media (max-width: 1100px) { .tracks-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .recent-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 600px) { .home main .container { width: min(1240px, 100% - 32px); } .tracks-4, .recent-grid { grid-template-columns: 1fr; } }
'''

SITE_JS = '''// MiTechShots site script (generated by build_site.py)
(function () {
  // the menu (dropdowns and the phone menu) is in NAV_JS, from site_nav.py

  // question pages: copy buttons on code blocks
  Array.prototype.forEach.call(document.querySelectorAll('.qa-code'), function (box) {
    var pre = box.querySelector('pre');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'qa-copy'; b.textContent = 'Copy';
    b.setAttribute('aria-label', 'Copy code to clipboard');
    b.addEventListener('click', function () {
      var text = pre.innerText.replace(/\\s+$/, '') + '\\n';
      function done(ok) { b.textContent = ok ? 'Copied' : 'Press Ctrl+C'; setTimeout(function () { b.textContent = 'Copy'; }, 1600); }
      function fallback() {
        var r = document.createRange(); r.selectNodeContents(pre);
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        var ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
        if (ok) sel.removeAllRanges();
        done(ok);
      }
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function () { done(true); }, fallback);
      else fallback();
    });
    box.appendChild(b);
  });

  // question hub: filter by level
  var filters = document.querySelectorAll('.qa-filter');
  Array.prototype.forEach.call(filters, function (btn) {
    btn.addEventListener('click', function () {
      var lv = btn.getAttribute('data-level');
      Array.prototype.forEach.call(filters, function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
      Array.prototype.forEach.call(document.querySelectorAll('.qa-list li'), function (li) {
        li.hidden = !!lv && li.getAttribute('data-level') !== lv;
      });
      Array.prototype.forEach.call(document.querySelectorAll('.qa-group'), function (g) {
        g.hidden = !g.querySelector('.qa-list li:not([hidden])');
      });
    });
  });

  var input = document.getElementById('guide-search');
  var list = document.getElementById('search-results');
  if (!input || !list || !window.MT_GUIDES) return;
  var active = -1;

  function norm(s) { return s.toLowerCase(); }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function mark(text, words) {
    var re = new RegExp('(^|[^a-z0-9])(' + words.map(function (w) { return w.src; }).join('|') + ')', 'gi');
    var out = '', last = 0, m;
    while ((m = re.exec(text))) {
      var st = m.index + m[1].length;
      out += esc(text.slice(last, st)) + '<mark>' + esc(m[2]) + '</mark>';
      last = st + m[2].length;
      if (!m[0].length) re.lastIndex++;
    }
    return out + esc(text.slice(last));
  }
  function heading(t) { var li = document.createElement('li'); li.className = 'group'; li.textContent = t; list.appendChild(li); }
  function item(key, href, title, sub, words) {
    var li = document.createElement('li');
    li.setAttribute('data-track', key);
    li.innerHTML = '<a href="' + href + '"><span class="dot"></span><span><strong>' + mark(title, words) +
                   '</strong><small>' + mark(sub, words) + '</small></span></a>';
    list.appendChild(li);
  }
  function render(q) {
    q = norm(q.trim());
    list.innerHTML = '';
    active = -1;
    if (!q) { list.hidden = true; input.setAttribute('aria-expanded', 'false'); return; }
    // every query word must match the start of a word (so "rag" finds RAG, not "storage")
    var words = q.split(/\\s+/).map(function (w) {
      var src = w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
      return { src: src, re: new RegExp('(^|[^a-z0-9])' + src) };
    });
    function all(hay) { return words.every(function (w) { return w.re.test(hay); }); }
    var G = window.MT_GUIDES;
    function hit(g) { return all(norm(g.title + ' ' + g.desc + ' ' + g.topics.join(' ') + ' ' + g.track)); }
    var hits = G.filter(function (g) { return !g.q && hit(g); }).slice(0, 5);
    var qhits = G.filter(function (g) { return g.q && hit(g); }).slice(0, 5);
    // sections: all words must match the heading or its guide's title, and at least one the heading itself
    var secs = [];
    (window.MT_SECTIONS || []).forEach(function (r) {
      var g = G[r[0]], h = norm(r[1]).replace(/scd type (\d)/g, 'scd$1 scd type $1');
      if (!all(h + ' ' + norm(g.title + ' ' + g.track))) return;
      var own = words.filter(function (w) { return w.re.test(h); }).length;
      if (own) secs.push({ r: r, g: g, score: own * 10 - (r[2].indexOf('--') > 0 ? 1 : 0) });
    });
    secs.sort(function (a, b) { return b.score - a.score; });
    secs = secs.slice(0, 8);
    if (!hits.length && !qhits.length && !secs.length) {
      list.innerHTML = '<li class="empty">Nothing matches "' + esc(q) + '"</li>';
    } else {
      if (hits.length) heading('Guides');
      hits.forEach(function (g) { item(g.key, g.url, g.title, g.track + ' · ' + g.desc, words); });
      if (qhits.length) heading('Questions');
      qhits.forEach(function (g) { item(g.key, g.url, g.title, g.track + ' \u00b7 ' + g.desc, words); });
      if (secs.length) heading('Sections');
      secs.forEach(function (x) { item(x.g.key, x.g.url + '#' + x.r[2], x.r[1], x.g.title + ' · ' + x.g.track, words); });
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

GUIDE_JS = r'''(function () {
  // The page runtime renders the guide after this script may already have run, so wait for the contents box.
  var NAV = 96, tries = 0;
  function ready() {
    if (document.getElementById('mt-toc') || tries++ > 60) init(); else setTimeout(ready, 100);
  }
  function init() {
    deepLink();
    spy();
    copyButtons(); fixFrame(); wideTables(); tocFilter();
    // the page runtime may re-render once more after load; repeat for any new elements
    setTimeout(function () { copyButtons(); fixFrame(); wideTables(); tocFilter(); }, 1200);
    setTimeout(function () { copyButtons(); fixFrame(); wideTables(); tocFilter(); }, 3000);
  }

  // long guides: a filter box above the contents links (no effect on guides with fewer than 12 sections)
  function tocFilter() {
    var toc = document.getElementById('mt-toc');
    if (!toc || toc.querySelector('.mt-toc-filter')) return;
    var links = Array.prototype.filter.call(toc.querySelectorAll('a[href^="#"]'), function (a) { return a.parentNode.tagName !== 'LI'; });
    if (links.length < 12 || !links[0].parentNode) return;
    var list = links[0].parentNode;
    var input = document.createElement('input');
    input.type = 'search'; input.className = 'mt-toc-filter';
    input.placeholder = 'Filter ' + links.length + ' sections';
    input.setAttribute('aria-label', 'Filter the contents');
    var none = document.createElement('div');
    none.className = 'mt-toc-none'; none.textContent = 'No matching sections'; none.hidden = true;
    none.setAttribute('role', 'status');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase(), shown = 0;
      Array.prototype.forEach.call(links, function (a) {
        var hit = !q || a.textContent.toLowerCase().indexOf(q) !== -1;
        if (a.mtFilter) hit = a.mtFilter(q, hit);   // a chapter also matches by its subsections (guide_ui.py)
        (a.mtRow || a).style.display = hit ? '' : 'none';
        if (hit) shown++;
      });
      none.hidden = shown > 0;
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') {   // jump to the first match
        var first = Array.prototype.filter.call(links, function (a) { return (a.mtRow || a).style.display !== 'none'; })[0];
        if (first) { e.preventDefault(); first.click(); }
      } else if (e.key === 'Escape') { input.value = ''; input.dispatchEvent(new Event('input')); }
    });
    list.parentNode.insertBefore(input, list);
    list.parentNode.insertBefore(none, list);
  }

  // a table wider than the column (many columns of sample data) scrolls sideways on its own
  function wideTables() {
    Array.prototype.filter.call(document.querySelectorAll('doc-page table'), function (t) {
      var parent = t.parentNode;
      if (!parent || (parent.classList && parent.classList.contains('mt-scroll-x'))) return false;
      // the visible column is the sheet's .fit box inside doc-page's shadow root, not doc-page itself
      var dp = document.querySelector('doc-page');
      var fit = dp && dp.shadowRoot && dp.shadowRoot.querySelector('.fit');
      var col = parent === dp && fit ? fit : parent;
      return t.getBoundingClientRect().width > col.getBoundingClientRect().width + 1;
    }).forEach(function (t) {      // measured first, changed afterwards
      var parent = t.parentNode;
      var wrap = document.createElement('div');
      wrap.className = 'mt-scroll-x';
      wrap.style.overflowX = 'auto';
      wrap.style.maxWidth = '100%';
      parent.insertBefore(wrap, t);
      wrap.appendChild(t);
    });
  }

  // The page runtime lays the sheet out with a table inside doc-page's shadow root. With automatic table
  // layout one long code line widens the whole sheet and the page scrolls sideways; fixed layout keeps the
  // sheet at the page width and lets the code block scroll on its own.
  function fixFrame() {
    var dp = document.querySelector('doc-page');
    var sr = dp && dp.shadowRoot;
    if (!sr || sr.getElementById('mt-frame-fix')) return;
    var st = document.createElement('style');
    st.id = 'mt-frame-fix';
    st.textContent = 'table.frame { table-layout: fixed; width: 100%; }';
    sr.appendChild(st);
  }

  // a Copy button on every code block
  function copyButtons() {
    var made = [];
    Array.prototype.forEach.call(document.querySelectorAll('doc-page pre'), function (pre) {
      var parent = pre.parentNode;
      if (!parent || (parent.classList && parent.classList.contains('mt-code'))) return;
      var wrap = document.createElement('div');
      wrap.className = 'mt-code';
      parent.insertBefore(wrap, pre);
      wrap.appendChild(pre);
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'mt-copy'; b.textContent = 'Copy';
      b.setAttribute('aria-label', 'Copy code to clipboard');
      made.push([b, pre]);
      b.addEventListener('click', function () {
        var text = pre.innerText.replace(/\s+$/, '') + '\n';
        function done(ok) { b.textContent = ok ? 'Copied' : 'Press Ctrl+C'; setTimeout(function () { b.textContent = 'Copy'; }, 1600); }
        function fallback() {
          var r = document.createRange(); r.selectNodeContents(pre);
          var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
          var ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
          if (ok) sel.removeAllRanges();
          done(ok);
        }
        if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(function () { done(true); }, fallback);
        else fallback();
      });
      wrap.appendChild(b);
    });
    // read every position first, then write: mixing the two makes the browser lay out the whole page once per block
    made.map(function (m) { return m[1].offsetTop; }).forEach(function (y, i) { made[i][0].style.top = (y + 10) + 'px'; });
  }

  // deep link (e.g. from site search): scroll to the heading, re-check while late fonts/images shift the layout
  function deepLink() {
    var userMoved = false;
    ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(function (e) {
      window.addEventListener(e, function () { userMoved = true; }, { passive: true, once: true });
    });
    var flashed = null;
    function go(fresh) {
      var id = decodeURIComponent(location.hash.slice(1));
      var el = id && document.getElementById(id);
      if (!el) return;
      window.scrollTo(0, el.getBoundingClientRect().top + window.pageYOffset - NAV);
      if (fresh || el !== flashed) {   // the runtime may have re-rendered the heading since the last pass
        flashed = el;
        el.classList.add('mt-flash'); setTimeout(function () { el.classList.remove('mt-flash'); }, 2400);
      }
    }
    go(true);
    [300, 900, 1800, 3000].forEach(function (t) { setTimeout(function () { if (!userMoved) go(false); }, t); });
    window.addEventListener('hashchange', function () { go(true); });
  }

  // scrollspy: highlight the contents link of the section being read
  function spy() {
    var toc, links, heads, current = null, ticking = false;
    function collect() {   // re-read if the page runtime has re-rendered the contents box
      toc = document.getElementById('mt-toc');
      links = {}; heads = [];
      if (!toc) return;
      Array.prototype.forEach.call(toc.querySelectorAll('a[href^="#"]'), function (a) {
        if (a.parentNode.tagName === 'LI') return;   // subsections (guide_ui.py): follow chapters only
        var h = document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
        if (h) { links[h.id] = a; heads.push(h); }
      });
    }
    function update() {
      ticking = false;
      if (!toc || !document.body.contains(toc) || (heads[0] && !document.body.contains(heads[0]))) { collect(); current = null; }
      if (!heads.length) return;
      var y = Math.max(NAV + 40, window.innerHeight * 0.3), pick = null;
      for (var i = 0; i < heads.length; i++) {
        if (heads[i].getBoundingClientRect().top <= y) pick = heads[i]; else break;
      }
      var a = pick ? links[pick.id] : null;
      if (a === current) return;
      if (current) { current.classList.remove('mt-active'); current.removeAttribute('aria-current'); }
      current = a;
      if (!a) return;
      a.classList.add('mt-active'); a.setAttribute('aria-current', 'location');
      // keep the active link visible inside the sticky sidebar without moving the page
      if (toc.scrollHeight > toc.clientHeight + 4 && getComputedStyle(toc).position === 'fixed') {
        var top = a.offsetTop, h = toc.clientHeight;
        if (top < toc.scrollTop + 40 || top > toc.scrollTop + h - 60) toc.scrollTop = top - h / 3;
      }
    }
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; setTimeout(update, 60); } }, { passive: true });
    collect(); update(); setTimeout(update, 1000);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
})();
'''

import hashlib
# a content hash in asset URLs makes browsers fetch new CSS and JS after every change
# ---------------------------------------------------------------- sign-in (Clerk)
# Paste the publishable key from the Clerk dashboard (API keys page). It is public and safe in HTML.
# Leave it empty to switch sign-in off everywhere: pages then behave exactly as before.
CLERK_PUBLISHABLE_KEY = 'pk_test_aHVtb3JvdXMtamVubmV0LTI5MTEuY2xlcmsuYWNjb3VudHMuZGV2JA'
# 0 = every guide is open to everyone (sign-in is optional). A number N brings back the old wall after N guides.
FREE_GUIDES = 0

AUTH_JS = r"""/* MiTechShots sign-in: optional Clerk session in the header. If C.free is set, reading needs an account after that many guides. */
(function () {
  var C = window.MT_AUTH || {};
  if (!C.key || window.__mtAuth) return;
  window.__mtAuth = true;
  var FREE = C.free || 0, LS = 'mt_guides_read';

  // 1. count distinct guides read on this device; the first FREE stay free forever
  var seen = [];
  try { seen = JSON.parse(localStorage.getItem(LS)) || []; } catch (e) {}
  var over = false;
  if (C.guide) {
    if (seen.indexOf(C.guide) < 0) {
      seen.push(C.guide);
      try { localStorage.setItem(LS, JSON.stringify(seen)); } catch (e) {}
    }
    over = FREE > 0 && seen.indexOf(C.guide) >= FREE;
  }

  // 2. styles
  var css = document.createElement('style');
  css.textContent = [
    '#mt-user { display: flex; align-items: center; flex-shrink: 0; min-height: 36px; }',
    '.mt-signin { font: 700 12px/1 "DM Sans", system-ui, sans-serif; letter-spacing: .12em; text-transform: uppercase; padding: 10px 16px; border-radius: 999px; border: 1.5px solid #a9471f; background: transparent; color: #a9471f; cursor: pointer; white-space: nowrap; }',
    '.mt-signin:hover, .mt-signin:focus-visible { background: #a9471f; color: #fff; outline: none; }',
    '.mt-wall { position: fixed; inset: 0; z-index: 2500; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(43,33,23,.72); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); font-family: "DM Sans", system-ui, sans-serif; }',
    '.mt-wall-card { background: #fcf8f2; color: #2f2619; border-radius: 26px; max-width: 440px; width: 100%; padding: 34px 32px 26px; box-shadow: 0 24px 60px rgba(43,33,23,.35); text-align: center; border: 1px solid #e3d3bd; }',
    '.mt-wall-badge { display: inline-block; background: #dccfe8; color: #5e4580; font-weight: 700; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; padding: 6px 12px; border-radius: 999px; }',
    '.mt-wall h2 { font-family: "Fraunces", Georgia, serif; font-weight: 800; font-size: 30px; line-height: 1.1; margin: 16px 0 10px; color: #2f2619; }',
    '.mt-wall p { font-size: 16px; line-height: 1.6; color: #66594a; margin: 0 0 22px; }',
    '.mt-wall-actions { display: grid; gap: 10px; }',
    '.mt-wall-actions button { font: 700 15px/1 "DM Sans", system-ui, sans-serif; padding: 15px 18px; border-radius: 999px; cursor: pointer; }',
    '.mt-wall-primary { background: #a9471f; color: #fff; border: 1.5px solid #a9471f; }',
    '.mt-wall-primary:hover, .mt-wall-primary:focus-visible { background: #8a3716; outline: none; }',
    '.mt-wall-secondary { background: transparent; color: #2f2619; border: 1.5px solid #e3d3bd; }',
    '.mt-wall-secondary:hover, .mt-wall-secondary:focus-visible { border-color: #a9471f; outline: none; }',
    '.mt-wall-actions button[disabled] { opacity: .55; cursor: wait; }'
  ].join('\n');
  document.head.appendChild(css);

  // 3. load Clerk from its Frontend API host, which is encoded in the publishable key
  var fapi;
  try { fapi = atob(C.key.split('_')[2]).replace(/\$$/, ''); } catch (e) { return; }
  function load(src, attrs) {
    return new Promise(function (ok, fail) {
      var el = document.createElement('script');
      el.src = src; el.async = true; el.crossOrigin = 'anonymous';
      for (var k in attrs || {}) el.setAttribute(k, attrs[k]);
      el.onload = ok; el.onerror = fail;
      document.head.appendChild(el);
    });
  }
  function slot() { return document.getElementById('mt-user'); }
  var here = function () { return location.href; };

  function renderUser() {
    var el = slot(); if (!el) return;
    if (el.__mounted) { try { window.Clerk.unmountUserButton(el); } catch (e) {} el.__mounted = false; }
    el.innerHTML = '';
    if (window.Clerk.user) {
      window.Clerk.mountUserButton(el, { afterSignOutUrl: here() });
      el.__mounted = true;
    } else {
      var b = document.createElement('button');
      b.className = 'mt-signin'; b.type = 'button'; b.textContent = 'Sign in';
      b.onclick = function () { window.Clerk.openSignIn({ fallbackRedirectUrl: here(), signUpFallbackRedirectUrl: here() }); };
      el.appendChild(b);
    }
  }

  // The wall cannot be dismissed: after the free guides, reading needs an account.
  var HINT = 'mt_signed_in', wall = null, clerkReady = false, clerkFailed = false;
  function setHint(v) { try { v ? localStorage.setItem(HINT, '1') : localStorage.removeItem(HINT); } catch (e) {} }
  function hint() { try { return localStorage.getItem(HINT) === '1'; } catch (e) { return false; } }
  function trapKeys(e) {
    if (!wall) return;
    if (e.key === 'Escape') { e.preventDefault(); return; }
    if (e.key === 'Tab') {
      var b = wall.querySelectorAll('button'); if (!b.length) return;
      var first = b[0], last = b[b.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      else if (!wall.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    }
  }
  function closeWall() {
    if (!wall) return;
    wall.remove(); wall = null;
    document.documentElement.style.overflow = '';
    document.removeEventListener('keydown', trapKeys, true);
  }
  function renderWall() {
    if (!wall) return;
    var msg = clerkFailed
      ? '<p>Sign-in could not load. Please check your connection or turn off any blocker for this site, then reload the page.</p>' +
        '<div class="mt-wall-actions"><button type="button" class="mt-wall-primary" data-act="reload">Reload page</button></div>'
      : '<p>You have read your ' + FREE + ' free guides. Sign in or create a free account to keep reading every guide, with tested code and interview questions.</p>' +
        '<div class="mt-wall-actions">' +
        '<button type="button" class="mt-wall-primary" data-act="up"' + (clerkReady ? '' : ' disabled') + '>Create free account</button>' +
        '<button type="button" class="mt-wall-secondary" data-act="in"' + (clerkReady ? '' : ' disabled') + '>I already have an account</button>' +
        '</div>';
    wall.innerHTML =
      '<div class="mt-wall-card" role="dialog" aria-modal="true" aria-labelledby="mt-wall-title">' +
      '<span class="mt-wall-badge">Free account</span>' +
      '<h2 id="mt-wall-title">Sign in to keep learning</h2>' + msg + '</div>';
    var f = wall.querySelector('button:not([disabled])'); if (f) f.focus();
  }
  function showWall() {
    if (!wall) {
      wall = document.createElement('div');
      wall.className = 'mt-wall';
      wall.addEventListener('click', function (e) {
        var act = e.target.getAttribute && e.target.getAttribute('data-act');
        if (act === 'reload') return location.reload();
        if (!clerkReady) return;
        var opts = { fallbackRedirectUrl: here(), signUpFallbackRedirectUrl: here(), signInFallbackRedirectUrl: here() };
        if (act === 'up') window.Clerk.openSignUp(opts);
        if (act === 'in') window.Clerk.openSignIn(opts);
      });
      document.body.appendChild(wall);
      document.documentElement.style.overflow = 'hidden';
      document.addEventListener('keydown', trapKeys, true);
    }
    renderWall();
  }
  // show at once for likely signed-out visitors, so the guide is never readable while Clerk loads
  if (over && !hint()) {
    if (document.body) showWall(); else document.addEventListener('DOMContentLoaded', showWall);
  }

  function start() {
    clerkReady = true;
    renderUser();
    var signedIn = !!window.Clerk.user;
    setHint(signedIn);
    if (over && !signedIn) showWall(); else closeWall();
    window.Clerk.addListener(function (r) {
      var isIn = !!(r && r.user);
      if (isIn === signedIn) return;
      signedIn = isIn; setHint(isIn); renderUser();
      if (isIn) closeWall(); else if (over) showWall();
    });
  }

  var base = 'https://' + fapi + '/npm/';
  load(base + '@clerk/ui@1/dist/ui.browser.js')
    .then(function () { return load(base + '@clerk/clerk-js@6/dist/clerk.browser.js', { 'data-clerk-publishable-key': C.key }); })
    .then(function () { return window.Clerk.load({
        ui: { ClerkUI: window.__internal_ClerkUICtor },
        appearance: {
          variables: {
            colorPrimary: '#a9471f', colorText: '#2f2619', colorTextSecondary: '#66594a',
            colorBackground: '#fcf8f2', colorInputBackground: '#ffffff', colorInputText: '#2f2619',
            fontFamily: '"DM Sans", system-ui, sans-serif', borderRadius: '12px' },
          elements: { modalBackdrop: { zIndex: 3000 } }      // above the wall
        }
      }); })
    .then(start)
    .catch(function () { clerkFailed = true; if (over) showWall(); });
})();
"""

def auth_tags(guide_file=None):
    """Config plus loader. Empty when sign-in is switched off."""
    if not CLERK_PUBLISHABLE_KEY:
        return ''
    cfg = {'key': CLERK_PUBLISHABLE_KEY, 'free': FREE_GUIDES}
    if guide_file:
        cfg['guide'] = guide_file
    return (f'<script>window.MT_AUTH = {json.dumps(cfg)};</script>'
            f'<script src="assets/auth.js?v={ASSET_V}" defer></script>')

def user_slot():
    return '<div id="mt-user"></div>' if CLERK_PUBLISHABLE_KEY else ''

from progress_assets import PROGRESS_JS, PROGRESS_CSS, SITE_PROGRESS_JS, GUIDE_PROGRESS_JS
SITE_CSS += PROGRESS_CSS
SITE_JS += SITE_PROGRESS_JS
GUIDE_JS += GUIDE_PROGRESS_JS
import guide_ui
GUIDE_JS += guide_ui.JS
from build_practice import PRACTICE_JS, PRACTICE_CSS
SITE_CSS += PRACTICE_CSS
SITE_JS += PRACTICE_JS
from build_roadmaps import ROADMAP_JS, ROADMAP_CSS
SITE_CSS += ROADMAP_CSS
SITE_JS += ROADMAP_JS
from build_challenges import CHALLENGE_JS, CHALLENGE_CSS
SITE_CSS += CHALLENGE_CSS
SITE_JS += CHALLENGE_JS
from build_certs import CERT_JS, CERT_CSS
SITE_CSS += CERT_CSS
SITE_JS += CERT_JS
from build_quizzes import QUIZC_JS, QUIZC_CSS
SITE_CSS += QUIZC_CSS
SITE_JS += QUIZC_JS
from build_techshots import TECHSHOT_JS, TECHSHOT_CSS
SITE_CSS += TECHSHOT_CSS + HOME_CSS
SITE_JS += TECHSHOT_JS
import build_courses
import build_pyref
SITE_CSS += build_courses.COURSE_CSS
SITE_JS += build_courses.COURSE_JS
import interview_hub as _ih
SITE_CSS += _ih.CSS
import site_nav
SITE_CSS += site_nav.NAV_CSS
SITE_JS += site_nav.NAV_JS
GUIDE_JS += site_nav.NAV_JS
import share
SITE_CSS += share.SHARE_CSS + share.PROMOTE_CSS
SITE_JS += share.SHARE_JS + share.PROMOTE_JS
GUIDE_JS += share.SHARE_JS
import resume_promo
SITE_CSS += resume_promo.CSS + resume_promo.FOOTER_CSS
SITE_JS += resume_promo.js()
GUIDE_JS += resume_promo.js()
# readership analytics (views, engaged reads, public counts, Trending): tools/analytics.py, stored by tools/feedback-worker
import analytics, analytics_admin
SITE_JS += analytics.build_js(share.FEEDBACK_API)
GUIDE_JS += analytics.build_js(share.FEEDBACK_API)
SITE_CSS += analytics_admin.ADMIN_CSS
ASSET_V = hashlib.md5((SITE_CSS + SITE_JS + AUTH_JS + GUIDE_JS + PROGRESS_JS).encode('utf-8')).hexdigest()[:10]

def my_link(current=False):
    cur = ' aria-current="page"' if current else ''
    return (f'<a class="my-link" href="my-learning.html" title="My learning" aria-label="My learning"{cur}>'
            f'{icon("book", 20)}<span>My learning</span></a>')
SECTIONS_V = ASSET_V   # replaced with a content hash once the guides are themed

# ---------------------------------------------------------------- page chrome
BASE_URL = 'https://mitechshots.com/'

import subprocess, datetime
_GIT_DATES = {}
def git_date(f):
    """Last commit date of a file (YYYY-MM-DD); today for files not committed yet."""
    if f not in _GIT_DATES:
        try:
            d = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', f], cwd=ROOT,
                               capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception:
            d = ''
        _GIT_DATES[f] = d or datetime.date.today().isoformat()
    return _GIT_DATES[f]

SHARE_CARDS = {}        # page -> share.info(), for the social cards, the share buttons and the promotion page
TRACK_SLUGS = {t['slug'] for t in TRACKS}

def social_meta(title, desc, page, kind='website', share_on=True):
    """Open Graph + Twitter card tags. Public pages get their own 1200x630 card (assets/og/<key>.png, see share.py);
    private or redirect pages use the site-wide image and get no share buttons."""
    t, d = esc_attr(title), esc_attr(desc)
    if share_on:
        c = share.info(page, title, desc, TRACK_SLUGS)
        SHARE_CARDS[page] = c
        img, alt = f'{BASE_URL}{c["img"]}', esc_attr(f'{c["title"]}: {c["cat"]} on {SITE}')
        extra = f'<meta name="mt-share" content="{esc_attr(share.meta_json(c))}">\n'
    else:
        img, alt, extra = f'{BASE_URL}{OG_IMAGE}', OG_IMAGE_ALT, ''
    return (f'<meta property="og:type" content="{kind}">\n<meta property="og:site_name" content="{SITE}">\n'
            f'<meta property="og:title" content="{t}">\n<meta property="og:description" content="{d}">\n'
            f'<meta property="og:url" content="{BASE_URL}{page}">\n<meta property="og:locale" content="en_GB">\n'
            f'<meta property="og:image" content="{img}">\n<meta property="og:image:width" content="1200">\n'
            f'<meta property="og:image:height" content="630">\n<meta property="og:image:alt" content="{alt}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n<meta name="twitter:title" content="{t}">\n'
            f'<meta name="twitter:description" content="{d}">\n<meta name="twitter:image" content="{img}">\n'
            f'<meta name="twitter:image:alt" content="{alt}">\n' + extra)

OG_IMAGE = 'assets/og-image.png'
OG_IMAGE_ALT = 'MiTechShots: data engineering, cloud and AI study guides and interview practice'

def ld(obj):
    return ('<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')
            + '</script>\n')

ORG = {'@type': 'Organization', 'name': SITE, 'url': BASE_URL}

def breadcrumb_ld(items):
    """items: [(name, page)] from Home down to the current page."""
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': html.unescape(n), 'item': BASE_URL + p}
                                for i, (n, p) in enumerate(items)]}

_FIRST_DATES = {}
def guide_ld(g):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    page = url(f)
    if not _FIRST_DATES:
        _FIRST_DATES.update(guide_first_dates() or {'': ''})
    art = {'@context': 'https://schema.org', '@type': 'TechArticle', 'headline': html.unescape(title),
           'description': html.unescape(desc), 'url': BASE_URL + page, 'mainEntityOfPage': BASE_URL + page,
           'inLanguage': 'en', 'keywords': ', '.join(html.unescape(x) for x in topics),
           'author': ORG, 'publisher': ORG, 'isPartOf': {'@type': 'WebSite', 'name': SITE, 'url': BASE_URL}}
    if page in SHARE_CARDS:                 # social_meta() runs first and makes the card
        art['image'] = BASE_URL + SHARE_CARDS[page]['img']
    art['datePublished'] = _FIRST_DATES.get(f) or datetime.date.today().isoformat()
    if CLERK_PUBLISHABLE_KEY and FREE_GUIDES:
        # metered access (free guides, then a free account): tell search engines which part is gated
        art['isAccessibleForFree'] = False
        art['hasPart'] = {'@type': 'WebPageElement', 'isAccessibleForFree': False, 'cssSelector': '.mt-paywall'}
    crumbs = breadcrumb_ld([('Home', ''), (t['name'], f'{t["slug"]}.html'), (title, page)])
    return ld(art) + ld(crumbs)

TITLE_MAX, DESC_MAX = 65, 160      # about what Google shows before truncating

def seo_title(title):
    """The <title>: while it is too long, drop the middle ' · ' parts (category labels), keeping the page name and the
    site name. Social cards keep the full title."""
    parts = html.unescape(title).split(' · ')
    while len(' · '.join(parts)) > TITLE_MAX and len(parts) > 2:
        parts.pop(-2)
    # still well over: drop the site name too (Google shows the site name above the result anyway)
    if len(' · '.join(parts)) > TITLE_MAX + 5 and len(parts) == 2 and parts[-1] == SITE:
        parts.pop()
    return html.escape(' · '.join(parts), quote=False)

def seo_desc(desc):
    """The meta description, cut at a word boundary so it is not truncated mid-word in search results."""
    d = re.sub(r'\s+', ' ', html.unescape(desc)).strip()
    if len(d) <= DESC_MAX:
        return d
    d = d[:DESC_MAX - 1].rsplit(' ', 1)[0].rstrip(' ,;:·-–—')
    return d + '…'

def head(title, desc, extra='', page='', ld_html='', share=None):
    """share: give the page a share card even though it is not public yet (scheduled pages, noindex until published)."""
    public = 'noindex' not in extra and 'http-equiv="refresh"' not in extra
    canonical = (f'<link rel="canonical" href="{BASE_URL}{page}">\n'
                 + social_meta(title, desc, page, share_on=public if share is None else share) + ld_html)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{seo_title(title)}</title>
<meta name="description" content="{esc_attr(seo_desc(desc))}">
<meta name="theme-color" content="#f6ede1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{FONTS_URL}" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css?v={ASSET_V}">
<link rel="icon" href="{FAVICON}">
{canonical}{extra}{ANALYTICS}
{auth_tags()}
</head>"""

NAV_MID = {'de': 'Data Engineering', 'interview': 'Interview Prep'}

def nav_label(t):
    """Three spans; CSS shows the one that fits: full name in the phone menu, mid-length on wide screens, short otherwise."""
    mid = NAV_MID.get(t['key'], t['short'])
    return f'<span class="nl-f">{t["name"]}</span><span class="nl-m">{mid}</span><span class="nl-s">{t["short"]}</span>'

def brand():
    return '<span class="brand-name">MiTech<b>Shots</b></span><span class="brand-sub">Study guides</span>'

CHEV = ('<svg class="mn-chev" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
_NAV = []
def main_nav():
    """(nav, tools): the shared main navigation and the search / My learning / menu buttons. Built once."""
    if not _NAV:
        from roadmaps import ROADMAPS as _rms
        _NAV.extend(site_nav.render(site_nav.sections(TRACKS, {r['slug']: r for r in _rms}), icon, CHEV))
    return _NAV

def header(current=None):
    nav, tools = main_nav()
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container">
    <a class="brand" href="index.html" aria-label="{SITE} home">{brand()}</a>
    {nav}
    {tools}
    {user_slot()}
  </div>
</header>"""

def footer():
    tr = ''.join(f'<li><a href="{t["slug"]}.html">{t["name"]}</a></li>' for t in TRACKS)
    pop_files = ('SQL Interview Questions Reference.html', 'Spark Databricks Reference.html', 'Delta Lake Reference.html',
                 'Data Architect Reference.html', 'Generative AI Reference.html', 'Kubernetes Reference.html')
    pop = ''.join(f'<li><a href="{url(g[0])}">{g[1]}</a></li>' for f in pop_files for g in GUIDES if g[0] == f)
    start = ''.join(f'<li><a href="{url(f)}">{t}</a></li>' for f, t in (
        ('SQL Interview Questions Reference.html', 'SQL interview traps'),
        ('DE Interview Questions Reference.html', 'DE interview questions'),
        ('Data Modelling Reference.html', 'Data modelling'),
        ('dbt Reference.html', 'dbt on Databricks'))) + '<li><a href="courses/">Courses</a></li><li><a href="roadmaps/">Learning roadmaps</a></li><li><a href="challenges/">Daily tech challenge</a></li><li><a href="certifications/">Certification preparation</a></li><li><a href="quizzes/">Quiz centre</a></li><li><a href="interview-prep.html#hub">Interview prep by category</a></li><li><a href="questions/sql/">SQL question bank</a></li><li><a href="practice/">Practice: quizzes and calculators</a></li>'
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="grid">
      <div>
        <a class="brand" href="index.html">{brand()}</a>
        <p>Free, practical study guides for data engineering, cloud, data science, generative AI and DevOps, with tested code and interview questions.</p>
      </div>
      <div><h4>Tracks</h4><ul>{tr}</ul></div>
      <div><h4>Popular guides</h4><ul>{pop}</ul></div>
      <div><h4>Start here</h4><ul>{start}</ul></div>
    </div>
    {resume_promo.footer_html()}
    <small><span>© 2026 {SITE} · <a href="privacy/">Privacy</a></span><span>Built for learners preparing for data and AI roles</span></small>
  </div>
</footer>
<script src="assets/progress.js?v={ASSET_V}" defer></script>
<script src="assets/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""

WAVE = ('<svg class="wave" viewBox="0 0 120 14" aria-hidden="true"><path d="M2 8 Q 12 1 22 8 T 42 8 T 62 8 T 82 8 T 102 8 T 118 8" '
        'fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"/></svg>')

def ring_badge(text, size=150, mid_icon='sparkle', fill='currentColor'):
    r = size / 2 - 22
    return (f'<svg class="ring" viewBox="0 0 {size} {size}" aria-hidden="true"><defs><path id="ring{size}" d="M {size/2},{size/2} m -{r},0 '
            f'a {r},{r} 0 1,1 {2*r},0 a {r},{r} 0 1,1 -{2*r},0"/></defs><text font-family="DM Sans, sans-serif" font-weight="700" '
            f'font-size="{size/12:.1f}" fill="{fill}"><textPath href="#ring{size}" textLength="{6.2832 * r - 6:.0f}" lengthAdjust="spacing">{text}</textPath></text></svg>'
            f'<span class="mid">{icon(mid_icon, int(size/4.2))}</span>')

def guides_for(slug):
    return [g for g in GUIDES if slug in g[4]]

# guides whose card also links to their part of the Practice page
PRACTICE_LINK = {f: ('practice/#python', 'Practise Python') for f in ('Python for Data Engineers Reference.html', 'Python Reference.html')}

def with_practice(card, f):
    """Adds a second link to a guide card. Links cannot be nested, so the card becomes a div and the title link covers it."""
    if f not in PRACTICE_LINK:
        return card
    href, label = PRACTICE_LINK[f]
    card = re.sub(r'^<a class="guide-card([^"]*)"([^>]*?) href="([^"]*)">(.*)</a>$', r'<div class="guide-card gc-two\1"\2 data-href="\3">\4</div>', card, flags=re.S)
    main = re.search(r' data-href="([^"]*)"', card)
    card = card.replace(main.group(0), '', 1)
    card = re.sub(r'(<h3 class="display">)(.*?)(</h3>)', lambda m: f'{m.group(1)}<a class="gc-main" href="{main.group(1)}">{m.group(2)}</a>{m.group(3)}', card, count=1, flags=re.S)
    return card.replace('<span class="foot">', f'<a class="gc-practise" href="{href}">{label}</a><span class="foot">', 1)

def guide_card(g, show_track=True):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    chips = ''.join(f'<span class="chip">{c}</span>' for c in topics)
    tag = f'<span class="tag">{t["name"]}</span>' if show_track else ''
    return with_practice(f'<a class="guide-card" data-track="{t["key"]}" href="{url(f)}"><span class="strip"></span><span class="inner">{tag}'
            f'<h3 class="display">{title}</h3><p>{desc}</p><span class="chips">{chips}</span></span>'
            f'<span class="foot"><span class="read">Read guide</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>', f)

def track_tile(t):
    n = len(guides_for(t['slug']))
    return (f'<a class="track-card" data-track="{t["key"]}" href="{t["slug"]}.html"><span class="art">{icon(t["icon"], 76)}</span>'
            f'<span class="body"><h3>{t["name"]}</h3><p>{t["tagline"]}</p>'
            f'<span class="foot"><span class="count">{n} guide{"s" if n != 1 else ""}</span><span class="circle-btn">{icon("arrow", 18)}</span></span></span></a>')

# ---------------------------------------------------------------- home page
def count_questions():
    total = 0
    for f in ('SQL Interview Questions Reference.html', 'DE Interview Questions Reference.html'):
        s, m, t = load(os.path.join(ROOT, f))
        total += len(re.findall(r'>Q\d+\.</span>', t))
    return total

HERO_CODE = ('<span class="c"># the whole pipeline, tested</span>\n'
             'orders = spark.read.<span class="k">table</span>(<span class="s">"silver.orders"</span>)\n\n'
             'daily = (orders\n'
             '  .groupBy(<span class="s">"order_date"</span>, <span class="s">"city"</span>)\n'
             '  .agg(F.sum(<span class="s">"amount"</span>).alias(<span class="s">"revenue"</span>)))\n\n'
             '(daily.write\n'
             '  .mode(<span class="s">"overwrite"</span>)\n'
             '  .saveAsTable(<span class="s">"gold.daily_sales"</span>))')

GUIDE_MIN = {}      # guide file -> reading time in minutes (filled in by theme_guide)
# difficulty shown on the home page cards (an editorial label; anything not listed is Intermediate)
GUIDE_LEVEL_ADV = ('advanced', 'architect', 'system design', 'migration', 'hudi', 'iceberg', 'pyflink', 'kubernetes',
                   'case studies', 'dsa for', 'deep dive', 'genai for data engineers')
GUIDE_LEVEL_BEG = ('hadoop hdfs', 'python reference', 'git reference', 'data warehouse reference', 'aws reference',
                   'database systems', 'data engineering tools')

def guide_level(f):
    n = f.lower()
    if any(k in n for k in GUIDE_LEVEL_ADV):
        return 'Advanced'
    if any(k in n for k in GUIDE_LEVEL_BEG):
        return 'Beginner'
    return 'Intermediate'

def guide_first_dates():
    """First commit date of every guide (its real publication date); today for files not committed yet."""
    out = {}
    try:
        log = subprocess.run(['git', 'log', '--diff-filter=A', '--format=@%cs', '--name-only', '--', '*.html'], cwd=ROOT,
                             capture_output=True, text=True, timeout=60).stdout
        d = None
        for line in log.splitlines():
            if line.startswith('@'):
                d = line[1:]
            elif line.strip() and '/' not in line:
                out[line.strip()] = d          # newest first, so the last write is the first commit
    except Exception:
        pass
    return out

def short_date(d):
    x = datetime.date.fromisoformat(d)
    return f'{x.day} {x:%b %Y}'

def compact_card(href, key, tag, title, desc, meta, cta, date=None):
    when = f'<time datetime="{date}">{short_date(date)}</time>' if date else ''
    return (f'<a class="guide-card gc-compact" data-track="{key}" href="{href}"><span class="strip"></span><span class="inner">'
            f'<span class="gc-top"><span class="tag">{tag}</span>{when}</span>'
            f'<h3 class="display">{title}</h3><p>{desc}</p><span class="gc-meta">{meta}</span></span>'
            f'<span class="foot"><span class="read">{cta}</span><span class="circle-btn">{icon("arrow", 18)}</span></span></a>')

def guide_compact(g, date=None):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    m = GUIDE_MIN.get(f)
    return with_practice(compact_card(url(f), t['key'], t['name'], title, desc, (f'{m} min read · ' if m else '') + guide_level(f), 'Read guide', date), f)

def build_home(qcount):
    featured = ['SQL Interview Questions Reference.html', 'Spark Databricks Reference.html', 'Data Architect Reference.html',
                'Delta Lake Reference.html', 'dbt Reference.html', 'Data Modelling Reference.html',
                'Generative AI Reference.html', 'Kubernetes Reference.html', 'Apache Airflow Reference.html',
                'Data Engineering System Design Reference.html', 'AWS Glue Reference.html', 'Python for Data Engineers Reference.html']
    feat = ''.join(guide_compact(g) for f in featured for g in GUIDES if g[0] == f)
    n_cert = len(CERT_EXAMS)
    tiles = ''.join(track_tile(t) for t in TRACKS) + (
        f'<a class="track-card" data-track="cloud" href="certifications/"><span class="art">{icon("badge", 76)}</span>'
        f'<span class="body"><h3>Certifications</h3><p>Free study plans and practice for AWS and Databricks exams</p>'
        f'<span class="foot"><span class="count">{n_cert} exam{"s" if n_cert != 1 else ""}</span><span class="circle-btn">{icon("arrow", 18)}</span></span></span></a>')
    # recently published: guides by first commit date, plus published Tech Shot articles
    firsts = guide_first_dates()
    today_s = datetime.date.today().isoformat()
    rec = [(firsts.get(g[0]) or today_s, 1, i, guide_compact(g, firsts.get(g[0]) or today_s)) for i, g in enumerate(GUIDES)]
    rec += [(d, 2, 0, compact_card(u, 'interview', f'Tech Shot · {html.escape(tech)}', html.escape(title), html.escape(desc),
                                   f'{mins} min read · {lv}', 'Read article', d)) for d, title, u, tech, lv, mins, desc in TS_RECENT]
    recent = ''.join(r[3] for r in sorted(rec, key=lambda r: (r[0], r[1], r[2]), reverse=True)[:6])
    return head(f'{SITE} · Data Engineering, Cloud &amp; AI Study Guides',
                'Practical study guides and interview prep for data engineering, cloud, data science, generative AI and DevOps.',
                ld_html=ld({'@context': 'https://schema.org', '@type': 'WebSite', 'name': SITE, 'url': BASE_URL,
                            'publisher': ORG})) + f"""
<body class="home">
{header()}
<main id="main">
  <section class="hero">
    <div class="container hero-grid">
      <div class="hero-copy">
        <span class="kicker">Study guides · Interview prep</span>
        <h1 class="display">Learn data the practical way.</h1>
        {WAVE}
        <p class="lead">Free, in-depth guides with tested code, real architecture and hundreds of interview questions, across seven learning tracks.</p>
        <div class="search" role="search">
          <label for="guide-search">Search guides</label>
          <div class="search-box">{icon("search")}<input id="guide-search" type="search" placeholder="Search topics: SCD2, skew, RAG…" autocomplete="off" aria-controls="search-results" aria-expanded="false"><kbd>/</kbd></div>
          <ul class="results" id="search-results" hidden></ul>
        </div>
        <div class="hero-actions">
          <a class="btn btn-rust" href="#tracks">Explore tracks {icon("arrow", 18)}</a>
          <a class="btn btn-line" href="roadmaps/">Learning roadmaps</a>
        </div>
        <div class="stats">
          <div class="stat"><strong>{len(GUIDES)}</strong><span>Guides</span></div>
          <div class="stat"><strong>{qcount}+</strong><span>Questions</span></div>
          <div class="stat"><strong>{len(TRACKS)}</strong><span>Tracks</span></div>
        </div>
      </div>
      <div class="hero-art" aria-hidden="true">
        <div class="plinth"></div>
        <div class="code-card"><div class="bar"><i></i><i></i><i></i></div><pre>{HERO_CODE}</pre></div>
        <span class="note-chip" style="left: 5%; bottom: 22px;">{icon("check", 18)} Tested on real Spark</span>
        <span class="note-chip" style="right: 5%; bottom: 22px;">{icon("layers", 18)} Delta · Iceberg · dbt</span>
        <span class="badge" style="right: 20px; top: 18px;">{ring_badge("LEARN BY DOING · LEARN WITH CARE · ", 124)}</span>
      </div>
    </div>
  </section>
{TS_HOME}
{build_courses.home_card(COURSE_INFO, icon)}
  <section class="section" id="tracks" style="padding-top: 20px;">
    <div class="container">
      <div class="section-head"><div><span class="kicker">Our tracks</span><h2 class="display">Better learning, by track.</h2></div>
        <p>Each track gathers every guide on one subject, from fundamentals to the patterns used in production, plus free certification preparation.</p></div>
      <div class="tracks tracks-4">{tiles}</div>
    </div>
  </section>

  <section class="section" id="roadmaps" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><span class="kicker">Learning roadmaps</span><h2 class="display">Not sure where to start? Pick your role.</h2></div>
        <p>Step-by-step paths from beginner to advanced, built from the guides, questions and exercises on this site, with progress tracking.</p></div>
      <div class="rm-chips">{''.join(f'<a href="roadmaps/{r["slug"]}/">{r["role"]}</a>' for r in ROADMAPS)}<a class="rm-chip-all" href="roadmaps/">All roadmaps {icon("arrow", 16)}</a></div>
    </div>
  </section>

  <section class="section" id="recent" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><span class="kicker">New on MiTechShots</span><h2 class="display">Recently published</h2></div>
        <p>The newest guides and Tech Shot articles, by the date they were published.</p></div>
      <div class="recent-grid">{recent}</div>
    </div>
  </section>

  <section class="section" id="popular" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><span class="kicker">Start here</span><h2 class="display">Popular guides</h2></div>
        <p>Good places to start, whichever role you are preparing for.</p></div>
      <div class="slider">
        <div class="slider-head"><div class="rm-arrows"><button type="button" class="rm-prev" aria-label="Previous guides" disabled>←</button><button type="button" class="rm-next" aria-label="Next guides">→</button></div></div>
        <div class="guides slide-row" tabindex="0" aria-label="Popular guides, scroll sideways">{feat}</div>
      </div>
    </div>
  </section>

  <section class="section" style="padding-top: 0;">
    <div class="container">
      <div class="story">
        <div class="story-copy">
          <span class="kicker">Interview prep made simple</span>
          <h2 class="display">Every day is a good day to practise.</h2>
          <p>SQL traps and puzzles, Spark internals, streaming, cloud, governance and system design, each with a model answer.</p>
          <div><a class="btn btn-cream" href="interview-prep.html">Start practising {icon("arrow", 18)}</a></div>
        </div>
        <div class="story-stats">
          <div><strong>{qcount}+</strong><span>interview questions with answers</span></div>
          <div><strong>{len(GUIDES)}</strong><span>guides, most with tested code</span></div>
          <div><strong>Free</strong><span>every guide, quiz and roadmap, with no account needed</span></div>
        </div>
        <div class="story-badge"><span class="badge">{ring_badge("GOOD QUESTIONS · GOOD ANSWERS · ", 170, "chat")}</span><small>Practise a little every day</small></div>
      </div>
    </div>
  </section>
</main>
<script>window.MT_GUIDES = {json.dumps(search_index(), ensure_ascii=False)};</script>
<script src="assets/search-sections.js?v={SECTIONS_V}" defer></script>
{footer()}"""

QSEARCH = []   # question-bank entries, filled in before the home page is built

def search_index():
    out = []
    for f, title, desc, topics, tracks in (g[:5] for g in GUIDES):
        t = TRACK[tracks[0]]
        out.append(dict(title=html.unescape(title), desc=html.unescape(desc), topics=topics, url=url(f),
                        track=html.unescape(t['name']), key=t['key']))
    return out + QSEARCH   # guides first: MT_SECTIONS refers to guides by position

def strip_tags(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()

def section_index():
    """[guide index, heading text, anchor] for every h2/h3 with an id in every guide (ids added by theme_guide)."""
    rows = []
    for gi, g in enumerate(GUIDES):
        if g[0] == build_pyref.HUB:         # static page, no template to read
            rows += [[gi, txt, hid] for txt, hid in build_pyref.hub_headings()]
            continue
        _, _, tpl = load(os.path.join(ROOT, g[0]))
        body = tpl[tpl.index('<doc-page'):]
        body = re.sub(r'<div id="mt-toc".*?</div>\s*</div>', '', body, count=1, flags=re.S)
        for lvl, hid, txt in re.findall(r'<h([23]) id="([^"]+)"[^>]*>(.*?)</h\1>', body, re.S):
            txt = re.sub(r'^\d+[.)]\s*', '', strip_tags(txt))
            if txt:
                rows.append([gi, txt, hid])
    return rows

# ---------------------------------------------------------------- track pages
QBANK_BANNER = '''<section class="section" style="padding-bottom: 0;">
    <div class="container"><a class="qa-rel" href="questions/sql/" style="padding: 22px 26px;">
      <span class="lvl lvl-2">New</span><span><strong style="font-size: 19px;">SQL question bank</strong><br>
      <span style="color: var(--muted);">One page per question: scenario, interview answer, explanation, tested SQL,
      production notes and common mistakes.</span></span></a>
      <a class="qa-rel" href="practice/" style="padding: 22px 26px; margin-top: 12px;">
      <span class="lvl lvl-1">Practice</span><span><strong style="font-size: 19px;">Quizzes and calculators</strong><br>
      <span style="color: var(--muted);">Test yourself with the SQL fundamentals quiz, or size a Spark cluster with the formulas shown.</span></span></a></div>
  </section>'''

def interview_hub_html():
    import interview_hub
    from roadmaps import ROADMAPS as _rms
    import quizbank as _qb
    paths = {'questions/sql/', 'roadmaps/', 'challenges/', 'certifications/', 'quizzes/mixed/'} |         {f'roadmaps/{r["slug"]}/' for r in _rms} | {f'quizzes/{x["slug"]}/' for x in _qb.TECHS}
    return interview_hub.render({(GUIDES[gi][0], a) for gi, _, a in section_index()}, {g[0] for g in GUIDES}, paths, url)

def build_track(t):
    gs = guides_for(t['slug'])
    groups = []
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
    others = ''.join(f'<a data-track="{o["key"]}" href="{o["slug"]}.html"><span></span>{o["name"]}</a>'
                     for o in TRACKS if o is not t)
    return head(f'{t["name"]} study guides · {SITE}', html.unescape(t['desc']), page=f'{t["slug"]}.html',
                ld_html=ld(breadcrumb_ld([('Home', ''), (t['name'], f'{t["slug"]}.html')]))) + f"""
<body data-track="{t["key"]}">
{header(t["slug"])}
<main id="main">
  <section class="track-hero">
    <div class="container hero-grid">
      <div class="hero-copy">
        <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><span>{t["name"]}</span></nav>
        <span class="kicker">Learning track</span>
        <h1 class="display">{t["name"]}</h1>
        {WAVE}
        <p class="lead">{t["desc"]}</p>
        <div class="hero-actions"><a class="btn btn-rust" href="#guides">Browse {len(gs)} guides {icon("arrow", 18)}</a></div>
      </div>
      <div class="hero-art" aria-hidden="true">
        <span class="big-icon">{icon(t["icon"], 170)}</span>
        <span class="badge" style="right: 20px; top: 18px;">{ring_badge(t["short"].upper().replace(".", "") + " · STUDY GUIDES · ", 124)}</span>
      </div>
    </div>
  </section>
  {interview_hub_html() if t['slug'] == 'interview-prep' else ''}
  {QBANK_BANNER if t['slug'] == 'interview-prep' else ''}
  <section class="section" id="guides">
    <div class="container">
      <div class="section-head"><div><span class="kicker">In this track</span><h2 class="display">{len(gs)} guide{"s" if len(gs) != 1 else ""}</h2></div>
        <p>Each guide is a complete reference with explanations, code and diagrams.</p></div>
      {cards}
    </div>
  </section>
  <section class="section" style="padding-top: 0;">
    <div class="container">
      <div class="section-head"><div><span class="kicker">Keep going</span><h2 class="display">Explore other tracks</h2></div></div>
      <div class="other-tracks">{others}</div>
    </div>
  </section>
</main>
{footer()}"""

# ---------------------------------------------------------------- guide pages (bundled)
def guide_css(t):
    p = GUIDE_PAL
    css = f"""  <link href="{FONTS_URL}" rel="stylesheet">
  <style id="ux-theme">
    html {{ scroll-behavior: smooth; }}
    body {{ margin: 0; background: #f6ede1; }}
    doc-page {{ background: #f6ede1 !important; font-family: 'DM Sans', system-ui, sans-serif; color: #2f2619; padding-top: 104px; }}
    h2[id], h3 {{ scroll-margin-top: 96px; }}
    ::selection {{ background: #dccfe8; color: #2f2619; }}
    a:focus-visible {{ outline: 3px solid #a9471f; outline-offset: 3px; border-radius: 6px; }}

    /* top bar */
    .mt-nav {{ position: fixed; top: 0; left: 0; right: 0; z-index: 1000; min-height: 72px; box-sizing: border-box; display: flex; align-items: center; gap: 18px; padding: 10px 28px; background: rgba(246,237,225,.97); border-bottom: 1px solid #e3d3bd; color: #2f2619; font-family: 'DM Sans', sans-serif; }}
    .mt-nav a {{ color: #2f2619; text-decoration: none; }}
    .mt-nav .mt-brand {{ display: inline-flex; flex-direction: column; line-height: 1; white-space: nowrap; }}
    .mt-nav .mt-name {{ font-family: 'Fraunces', Georgia, serif; font-weight: 800; font-size: 25px; letter-spacing: -.02em; }}
    .mt-nav .mt-name b {{ color: #a9471f; }}
    .mt-nav .mt-sub {{ font-size: 10px; font-weight: 700; letter-spacing: .28em; text-transform: uppercase; color: #66594a; margin-top: 4px; }}
    /* the main navigation styles are NAV_CSS (site_nav.py), added at the end of this block */

    /* one consistent type scale for every guide */
    doc-page h1 {{ font-family: 'Fraunces', Georgia, serif !important; font-weight: 800 !important; font-size: clamp(42px, 4.4vw, 68px) !important; line-height: 1.02 !important; letter-spacing: -.02em; color: #2f2619 !important; font-variation-settings: "SOFT" 100, "opsz" 96; }}
    doc-page h1 + p {{ font-size: 20px !important; line-height: 1.6 !important; color: #66594a !important; max-width: 820px !important; }}
    doc-page h2 {{ font-family: 'Fraunces', Georgia, serif !important; font-weight: 700 !important; font-size: clamp(28px, 2.4vw, 38px) !important; line-height: 1.12 !important; letter-spacing: -.015em; color: #2f2619 !important; padding-top: 30px; border-top: 1.5px solid #e3d3bd; font-variation-settings: "SOFT" 100; }}
    doc-page h3 {{ font-family: 'Fraunces', Georgia, serif !important; font-weight: 700 !important; font-size: 23px !important; line-height: 1.25 !important; color: #8a3716 !important; }}
    doc-page p, doc-page li {{ font-size: 17px !important; line-height: 1.75 !important; color: #2f2619; }}
    doc-page p[style*="font-size: 15px"] {{ font-size: 15.5px !important; color: #66594a !important; padding: 12px 16px; background: #fbf4ea; border-left: 3px solid #e07b5a; border-radius: 0 12px 12px 0; }}
    doc-page a {{ color: #a9471f; }}
    doc-page pre {{ font-size: 14px !important; line-height: 1.7 !important; border-radius: 18px !important; }}
    doc-page code {{ font-size: 14px !important; }}
    doc-page table {{ font-size: 15px !important; border-radius: 14px; overflow: hidden; }}
    doc-page th {{ font-size: 12px !important; font-weight: 700 !important; letter-spacing: .1em; text-transform: uppercase; background: #ece4f3 !important; color: #2f2619 !important; }}
    doc-page td {{ overflow-wrap: anywhere; color: #2f2619; }}
    doc-page td code {{ overflow-wrap: break-word; }}
    doc-page tr:nth-child(even) td {{ background: #fbf6ee; }}
    #mt-toc {{ background: #fcf8f2 !important; border: 1.5px solid #e3d3bd; }}
    #mt-toc a {{ color: #2f2619; }}
    #mt-toc a:hover {{ color: #a9471f; }}
    #mt-toc a.mt-active {{ color: #a9471f; font-weight: 700; }}
    .mt-toc-filter {{ display: block; width: 100%; box-sizing: border-box; margin: 0 0 12px; padding: 8px 12px; font: 500 14px 'DM Sans', sans-serif; color: #2f2619; background: #fff; border: 1.5px solid #e3d3bd; border-radius: 10px; }}
    .mt-toc-filter:focus {{ outline: none; border-color: #a9471f; box-shadow: 0 0 0 3px rgba(169,71,31,.15); }}
    .mt-toc-none {{ font-size: 13.5px; color: #66594a; padding: 4px 8px; }}
    @media print {{ .mt-toc-filter, .mt-toc-none {{ display: none; }} }}
    .mt-code {{ position: relative; }}
    .mt-copy {{ position: absolute; right: 12px; z-index: 2; font: 700 11px 'DM Sans', sans-serif; letter-spacing: .1em; text-transform: uppercase; color: #fcf8f1; background: #2b2117; box-shadow: 0 0 0 6px #2b2117; border: 1px solid rgba(252,248,241,.35); border-radius: 999px; padding: 5px 12px; cursor: pointer; transition: opacity .15s; }}
    .mt-copy:hover, .mt-copy:focus-visible {{ border-color: #fcf8f1; }}
    @media (hover: hover) {{ .mt-copy {{ opacity: 0; }} .mt-code:hover .mt-copy, .mt-copy:focus-visible {{ opacity: 1; }} }}
    @media print {{ .mt-copy {{ display: none; }} }}
    doc-page h2[id], doc-page h3[id] {{ scroll-margin-top: 96px; }}
    .mt-flash {{ animation: mtflash 2.2s ease-out; border-radius: 8px; }}
    @keyframes mtflash {{ 0%, 40% {{ background: #f3d98b; box-shadow: 0 0 0 8px #f3d98b; }} 100% {{ background: transparent; box-shadow: 0 0 0 8px transparent; }} }}
    @media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}

    /* fill the screen: wide sheet, readable text, contents as a sticky sidebar */
    @media screen and (min-width: 761px) {{
      doc-page {{ padding: 104px 24px 48px; --doc-page-w: min(1240px, 100%) !important; --doc-page-margin: 64px !important; min-width: 0 !important; }}
      doc-page > * {{ max-width: none; box-sizing: border-box; }}
      doc-page > p, doc-page > ul, doc-page > ol {{ max-width: 900px; }}
    }}
    @media screen and (min-width: 1240px) {{
      doc-page {{ padding-left: 340px; }}
      #mt-toc {{ position: fixed; left: 24px; top: 96px; width: 292px; max-height: calc(100vh - 120px); overflow: auto; margin: 0 !important; padding: 22px 22px !important; z-index: 10; box-shadow: 0 10px 30px rgba(47,38,25,.08); }}
      #mt-toc > div:last-child {{ grid-template-columns: 1fr !important; gap: 4px !important; font-size: 14.5px !important; }}
      #mt-toc a {{ display: block; padding: 5px 8px; border-radius: 8px; }}
      #mt-toc a:hover {{ background: #efe3d2; }}
      #mt-toc a.mt-active {{ background: #efe3d2; box-shadow: inset 3px 0 0 #a9471f; }}
    }}
    @media screen and (max-width: 760px) {{
      doc-page {{ min-width: 0; padding: 72px 8px 12px; --doc-page-w: 100% !important; --doc-page-margin: 22px !important; }}
      [style*="grid-template-columns: repeat(2"], [style*="grid-template-columns: repeat(3"] {{ grid-template-columns: 1fr !important; }}
      doc-page h1 {{ font-size: 38px !important; }}
      doc-page > * {{ max-width: calc(100vw - 60px); box-sizing: border-box; }}
      doc-page p, doc-page li {{ overflow-wrap: anywhere; }}
      doc-page pre {{ max-width: calc(100vw - 60px); }}
      doc-page table {{ display: block; overflow-x: auto; max-width: calc(100vw - 60px); }}
      /* keep words whole on phones: the table scrolls sideways instead of splitting words */
      doc-page td, doc-page th {{ overflow-wrap: break-word; min-width: 96px; }}
      .mt-nav {{ padding: 8px 14px; min-height: 60px; }}
      .mt-nav .mt-name {{ font-size: 21px; }}
    }}
    @media print {{ doc-page {{ background: none; }} .mt-nav {{ display: none; }} #mt-toc {{ position: static; }} }}
  </style>
"""
    i = css.rindex('  </style>')
    return css[:i] + site_nav.NAV_CSS + share.SHARE_CSS + resume_promo.CSS + guide_ui.CSS + css[i:]

def guide_nav(t, f=''):
    nav, tools = main_nav()
    # The page runtime re-renders the document while it awaits the first external script, and any script tag
    # it reaches after that is orphaned and never runs. So guide.js is added to <head> by an inline loader
    # that runs before auth.js (the first external script).
    # progress.js before guide.js: async = false keeps dynamically added scripts in insertion order
    g = next((x for x in GUIDES if x[0] == f), None)
    page = json.dumps({'kind': 'guide', 'url': f, 'title': html.unescape(g[1]) if g else '', 'track': t['key']},
                      ensure_ascii=False).replace('</', '<\\/')
    loader = (f"<script>window.MT_PAGE = {page}; (function () {{ ['assets/progress.js?v={ASSET_V}', 'assets/guide.js?v={ASSET_V}']"
              f".forEach(function (src) {{ var s = document.createElement('script'); s.src = src; s.async = false; "
              f"document.head.appendChild(s); }}); }})();</script>")
    return (f'<header id="mt-nav" class="mt-nav"><a class="mt-brand" href="index.html"><span class="mt-name">MiTech<b>Shots</b></span>'
            f'<span class="mt-sub">Study guides</span></a>{nav}'
            f'{tools}{user_slot()}{loader}{auth_tags(f)}</header>\n')

ALL_PALETTES = [PINK] + [t['pal'] for t in TRACKS] + [GUIDE_PAL]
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

def slugify(x):
    return re.sub(r'[^a-z0-9]+', '-', strip_tags(x).lower()).strip('-')[:60] or 'section'

def add_h3_ids(tpl):
    """id="<parent h2 id>--<slug>" on each h3 that has none; stable across rebuilds."""
    out, parent, seen, pos = [], 'top', set(re.findall(r' id="([^"]+)"', tpl)), 0
    for m in re.finditer(r'<h([23])( id="([^"]+)")?([^>]*)>(.*?)</h\1>', tpl, re.S):
        own = m.group(3) or (re.search(r' id="([^"]+)"', m.group(4)) or [None, None])[1]
        if m.group(1) == '2':
            parent = own or parent
            continue
        if own:
            continue
        base = f'{parent}--{slugify(m.group(5))}'
        hid, n = base, 2
        while hid in seen:
            hid, n = f'{base}-{n}', n + 1
        seen.add(hid)
        out.append(tpl[pos:m.start()] + f'<h3 id="{hid}"{m.group(4)}>{m.group(5)}</h3>')
        pos = m.end()
    return ''.join(out) + tpl[pos:]

def theme_guide(g):
    f, title, desc, topics, tracks = g[:5]
    t = TRACK[tracks[0]]
    path = os.path.join(ROOT, f)
    s, m, tpl = load(path)
    src = None                      # recolor maps every known palette, so no detection is needed
    tpl = recolor(tpl, src, GUIDE_PAL)
    # mark the contents box so it can become a sidebar
    tpl = re.sub(r'<div(?: id="mt-toc")? (style="background: [^"]*; border-radius: 20px; padding: 24px 28px; margin-bottom: 48px;")>',
                 r'<div id="mt-toc" \1>', tpl, count=1)
    # repair camelCase names the original page generator mangled (e.g. sc-camel-infer-schema → inferSchema)
    tpl = re.sub(r'sc-camel-([a-z0-9]+(?:-[a-z0-9]+)*)',
                 lambda mm: re.sub(r'-([a-z0-9])', lambda c: c.group(1).upper(), mm.group(1)), tpl)
    # The page runtime rewrites "<space>camelCase=" anywhere in the HTML (meant for attributes), which
    # mangles code like `header=True, inferSchema=True`. An empty span after the space stops the match.
    tpl = re.sub(r'(<pre[^>]*>)(.*?)(</pre>)',
                 lambda mm: mm.group(1) + RUNTIME_CAMEL_RE.sub(r'\1<span></span>\2\3', mm.group(2)) + mm.group(3),
                 tpl, flags=re.S)
    tpl = add_h3_ids(tpl)
    # stylesheet + nav
    tpl = re.sub(r'  <style id="ux-theme">.*?</style>\n', '', tpl, flags=re.S)
    tpl = tpl.replace(f'  <link href="{FONTS_URL}" rel="stylesheet">\n', '')   # guide_css adds it back once
    tpl = tpl.replace('</helmet>', guide_css(t) + '</helmet>', 1)
    tpl = re.sub(r'<header id="mt-nav".*?</header>\n', '', tpl, flags=re.S)
    tpl = re.sub(r'<script src="assets/guide\.js[^"]*"></script>\n', '', tpl)
    tpl = tpl.replace('<doc-page', guide_nav(t, f) + '<doc-page', 1)
    # back link → track page, kicker → track name
    tpl, n = re.subn(r'(<a href=")[^"]*(" style="display: inline-block; text-decoration: none;[^"]*">)← [^<]*(</a>)',
                     lambda mm: f'{mm.group(1)}{t["slug"]}.html{mm.group(2)}← {t["name"]}{mm.group(3)}', tpl, count=1)
    assert n == 1, f
    # kicker above the title becomes the breadcrumb: Home / Track / Guide
    crumb_a = 'color: inherit; text-decoration: none;'
    crumbs = (f'<nav aria-label="Breadcrumb"><a href="index.html" style="{crumb_a}">Home</a>'
              f'<span aria-hidden="true" style="opacity: .5; margin: 0 8px;">/</span>'
              f'<a href="{t["slug"]}.html" style="{crumb_a}">{t["name"]}</a>'
              f'<span aria-hidden="true" style="opacity: .5; margin: 0 8px;">/</span>'
              f'<span aria-current="page" style="color: #66594a;">{title}</span></nav>')
    tpl = re.sub(r'(margin-bottom: 8px;">)(?:(?!</div>).)*?(</div>\s*<h1)', lambda mm: f'{mm.group(1)}{crumbs}{mm.group(2)}',
                 tpl, count=1, flags=re.S)
    # reading time and last update under the subtitle
    tpl = re.sub(r'\s*<div id="mt-meta"[^>]*>.*?</div>', '', tpl, count=1, flags=re.S)
    body_text = strip_tags(re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', tpl[tpl.index('<doc-page'):], flags=re.S))
    minutes = max(1, round(len(body_text.split()) / 200))
    GUIDE_MIN[g[0]] = minutes
    # (no "updated" date: it would come from git, and writing it into the page would change the page on every build)
    meta = (f'\n  <div id="mt-meta" style="font-size: 14px; font-weight: 500; color: #66594a; margin: -24px 0 36px;">'
            f'{minutes} min read</div>')
    tpl = re.sub(r'(<h1[^>]*>.*?</h1>\s*<p[^>]*>.*?</p>)', lambda mm: mm.group(1) + meta, tpl, count=1, flags=re.S)
    # the gated part, for the paywall structured data
    tpl = re.sub(r'<doc-page(?: class="mt-paywall")? ', '<doc-page class="mt-paywall" ' if FREE_GUIDES else '<doc-page ', tpl, count=1)
    # the page script swaps in this template as the whole document, so it needs its own title and description
    tpl = re.sub(r'\n<title>[^<]*</title>\n<meta name="description" content="[^"]*">', '', tpl)
    # each tag is inserted as "\n<tag>" and removed the same way, so rebuilding leaves the file unchanged
    tpl = re.sub(r'\n<meta (?:property="og:|name="twitter:|name="mt-share")[^>]*>', '', tpl)
    tpl = re.sub(r'\n<script type="application/ld\+json">.*?</script>', '', tpl, flags=re.S)
    tpl = tpl.replace('<html>', '<html lang="en">', 1)
    tags =''.join('\n' + line for line in (social_meta(title, desc, url(f), 'article') + guide_ld(g)).strip().split('\n'))
    tpl = tpl.replace('<meta charset="utf-8">',
                      f'<meta charset="utf-8">\n<title>{seo_title(html.escape(html.unescape(title) + " · " + SITE))}</title>\n'
                      f'<meta name="description" content="{esc_attr(seo_desc(desc))}">' + tags, 1)
    save(path, s, m, tpl)
    # outside the template: loader colours and the document title
    s2 = open(path, encoding='utf-8').read()
    m2 = re.search(r'<script type="__bundler/template">.*?</script>', s2, re.S)
    outer_a, outer_b = recolor(s2[:m2.start()], src, GUIDE_PAL), recolor(s2[m2.end():], src, GUIDE_PAL)
    outer_a = outer_a.replace('<html>', '<html lang="en">', 1)
    page_title = f'{html.unescape(title)} · {SITE}'
    outer_a = re.sub(r'<title>.*?</title>', f'<title>{seo_title(html.escape(page_title))}</title>', outer_a, count=1)
    if '<meta name="description"' not in outer_a:
        outer_a = outer_a.replace('</title>', f'</title>\n  <meta name="description" content="{esc_attr(seo_desc(desc))}">', 1)
    else:
        outer_a = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc_attr(seo_desc(desc))}">', outer_a, count=1)
    # mobile: the served document needs its own viewport tag (the template's only applies after the page script runs)
    outer_a = re.sub(r'\n  <meta name="viewport"[^>]*>', '', outer_a)
    outer_a = outer_a.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">', 1)
    # canonical URL
    outer_a = re.sub(r'\n  <link rel="canonical" href="[^"]*">', '', outer_a)
    outer_a = outer_a.replace('</title>', f'</title>\n  <link rel="canonical" href="{BASE_URL}{url(f)}">', 1)
    outer_a = re.sub(r'(?:\n  <meta (?:property="og:|name="twitter:|name="mt-share")[^>]*>)+', '', outer_a)
    outer_a = re.sub(r'\n  <script type="application/ld\+json">.*?</script>', '', outer_a, flags=re.S)
    head_tags = ''.join('\n  ' + line for line in (social_meta(title, desc, url(f), 'article') + guide_ld(g)).strip().split('\n'))
    outer_a = outer_a.replace(f'<link rel="canonical" href="{BASE_URL}{url(f)}">',
                              f'<link rel="canonical" href="{BASE_URL}{url(f)}">' + head_tags, 1)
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
    cls = ' class="mt-paywall"' if FREE_GUIDES else ''
    return f'<article id="mt-static"{cls}>\n{nav}\n{body}\n</article>'

# ---------------------------------------------------------------- write everything
def write(name, text):
    p = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text)

for g in GUIDES:
    assert os.path.exists(os.path.join(ROOT, g[0])), g[0]
    if g[0] == build_pyref.HUB:
        GUIDE_MIN[g[0]] = build_pyref.hub_minutes()
        continue
    theme_guide(g)
print('themed', len(GUIDES), 'guides')

q = count_questions()
_sections = 'window.MT_SECTIONS = ' + json.dumps(section_index(), ensure_ascii=False, separators=(',', ':')) + ';\n'
SECTIONS_V = hashlib.md5(_sections.encode('utf-8')).hexdigest()[:10]
write('assets/search-sections.js', _sections)
write('assets/guide.js', GUIDE_JS)
write('assets/site.css', SITE_CSS)
write('assets/site.js', SITE_JS)
write('assets/auth.js', AUTH_JS)
from qbank_sql import QUESTIONS as SQL_QUESTIONS
import build_questions
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qbank_sql_out.json'), encoding='utf-8') as _fh:
    _sql_out = json.load(_fh)
QPAGES, QSEARCH = build_questions.build(globals(), questions=SQL_QUESTIONS, outputs=_sql_out)
from quiz_sql import QUIZ as SQL_QUIZ
from exercises_sql import EXERCISES as SQL_EXERCISES
from cert_practice import CERT_SETS
from certs import EXAMS as CERT_EXAMS, PREP_SETS as CERT_PREP_SETS, CHECKED as CERT_CHECKED
ASSOC_CERT_SETS = [z for z in CERT_SETS if z not in CERT_PREP_SETS]   # practice sets with no study plan yet
CERT_SETS = CERT_SETS + [z for z in CERT_PREP_SETS if z not in CERT_SETS]
from quiz_python import PYTHON_SETS
from exercises_python import EXERCISES as PY_EXERCISES
import build_practice
PPAGES, _psearch = build_practice.build(globals(), quizzes=[SQL_QUIZ] + PYTHON_SETS + CERT_SETS, exercises=SQL_EXERCISES, py_exercises=PY_EXERCISES)
QSEARCH += _psearch
QPAGES += PPAGES
# learning roadmaps: link titles for every page a topic can point at
from roadmaps import ROADMAPS, TOPICS
import build_roadmaps
_titles = {f'questions/sql/{x["slug"]}/': re.sub(r'<[^>]+>', '', html.unescape(x['q'])) for x in SQL_QUESTIONS}
_quiz_keys, _ex_keys = {}, {}
for _z in [SQL_QUIZ] + PYTHON_SETS + CERT_SETS:
    _titles[build_practice.quiz_url(_z)] = html.unescape(_z['title']); _quiz_keys[build_practice.quiz_url(_z)] = _z['slug']
for _e in SQL_EXERCISES:
    _titles[build_practice.ex_url(_e)] = html.unescape(_e['title']); _ex_keys[build_practice.ex_url(_e)] = _e['slug']
for _e in PY_EXERCISES:
    _titles[build_practice.pyex_url(_e)] = html.unescape(_e['title']); _ex_keys[build_practice.pyex_url(_e)] = build_practice.pyex_key(_e)
_titles['practice/spark-cluster-sizing/'] = 'Spark cluster sizing calculator'
_sections = {(GUIDES[gi][0], a): html.unescape(t) for gi, t, a in section_index()}
RPAGES, RM_CATALOG, RM_TOPICS, RM_HOME = build_roadmaps.build(globals(), ROADMAPS, TOPICS, _sections, _titles, _quiz_keys, _ex_keys)
QPAGES = RPAGES + QPAGES
from challenges import CHALLENGES
import build_challenges
CPAGES, CH_CATALOG = build_challenges.build(globals(), CHALLENGES, _sections, _titles)
QPAGES = QPAGES + CPAGES
# quiz centre: one reusable question bank (existing practice sets + new questions), see tools/quizbank.py
import quizbank, build_quizzes
from quizbank_pyspark import QUESTIONS as _QB_PYSPARK
from quizbank_streaming import KAFKA as _QB_KAFKA, AIRFLOW as _QB_AIRFLOW
from quizbank_design import ARCHITECTURE as _QB_ARCH, GENAI as _QB_GENAI
from quizbank_sql_dbx import SQL as _QB_SQL, DATABRICKS as _QB_DBX
_QB_SRC = {'sql-fundamentals': 'tools/quiz_sql.py', 'databricks-data-engineer-associate': 'tools/cert_practice.py',
           'aws-data-engineer-associate': 'tools/cert_practice.py'}
QBANK = quizbank.build_bank([SQL_QUIZ] + PYTHON_SETS + CERT_SETS,
                            {'sql': _QB_SQL, 'pyspark': _QB_PYSPARK, 'databricks': _QB_DBX, 'kafka': _QB_KAFKA,
                             'airflow': _QB_AIRFLOW, 'data-architecture': _QB_ARCH, 'generative-ai': _QB_GENAI},
                            lambda z: git_date(_QB_SRC.get(z['slug'], z.get('source') or 'tools/certs.py')))
_qb_err = quizbank.validate(QBANK, _sections, {g[0] for g in GUIDES})
if _qb_err:
    raise SystemExit('Question bank errors:' + ''.join(chr(10) + '  ' + x for x in _qb_err))
_QB_RELATED = {}
for _z in [SQL_QUIZ] + PYTHON_SETS + CERT_SETS:
    _t = quizbank.SET_TECH.get(_z['slug'])
    if _t:
        _r = _QB_RELATED.setdefault(_t, {'sets': [], 'certs': []})
        _r['sets'].append((html.unescape(_z['title']).split(':')[0] + ' (fixed practice set)', build_practice.quiz_url(_z)))
for _e in CERT_EXAMS:
    _t = {'aws-solutions-architect-associate': 'aws', 'aws-solutions-architect-professional': 'aws',
          'databricks-data-engineer-associate': 'databricks', 'databricks-data-engineer-professional': 'databricks'}.get(_e['slug'])
    if _t:
        _QB_RELATED.setdefault(_t, {'sets': [], 'certs': []})['certs'].append((_e['short'] + ' study plan', f'certifications/{_e["slug"]}/'))
QZPAGES, QZ_CATALOG, QZ_FILES = build_quizzes.build(globals(), QBANK, _sections, {g[0]: g[1] for g in GUIDES}, _QB_RELATED)
QZ_TYPES = quizbank.TYPES
QPAGES = QPAGES + QZPAGES
import build_certs
XPAGES, CX_CATALOG = build_certs.build(globals(), CERT_EXAMS, _sections, CERT_PREP_SETS, ASSOC_CERT_SETS)
QPAGES = QPAGES + XPAGES
# Daily Tech Shot: data file, archive, day and article pages (tools/techshots.py, tools/build_techshots.py)
import build_techshots
TSPAGES, TS_SCHEDULED, TS_HOME, TS_RECENT = build_techshots.build(globals(), QBANK, _sections, {g[0]: g[1] for g in GUIDES},
                                                                  CHALLENGES, build_challenges.ch_url)
QPAGES = QPAGES + TSPAGES
# Courses (tools/course_catalog.py, tools/courses/, tools/build_courses.py): only indexable pages are returned
COPAGES, COURSE_INFO = build_courses.build(globals())
QPAGES = QPAGES + COPAGES
# Python reference (tools/pyref/, tools/build_pyref.py)
PYPAGES, _pysearch = build_pyref.build(globals())
QPAGES = QPAGES + PYPAGES
QSEARCH += _pysearch
write('index.html', build_home(q))
write('assets/progress.js', PROGRESS_JS)

def build_dashboard():
    """My learning: a static shell; site.js renders it from the browser's saved progress and this catalogue."""
    catalog = {
        'tracks': [{'key': t['key'], 'name': html.unescape(t['name']), 'slug': t['slug'],
                    'guides': [g[0] for g in guides_for(t['slug'])]} for t in TRACKS],
        'questions': [{'url': f'questions/sql/{x["slug"]}/', 'title': re.sub(r'<[^>]+>', '', html.unescape(x['q'])),
                       'level': x['level']} for x in SQL_QUESTIONS],
        'quizzes': [{'slug': z['slug'], 'title': z['title'], 'url': build_practice.quiz_url(z),
                     'total': len(z['questions']), 'cert': z in CERT_SETS} for z in [SQL_QUIZ] + PYTHON_SETS + CERT_SETS],
        'exercises': [{'slug': e['slug'], 'url': build_practice.ex_url(e), 'title': html.unescape(e['title'])} for e in SQL_EXERCISES],
        'roadmaps': RM_CATALOG,
        'challenges': CH_CATALOG,
        'certs': CX_CATALOG,
        'qz': [dict(c, file=QZ_FILES[c['slug']]) for c in QZ_CATALOG],
        'topics': RM_TOPICS,
        'pyexercises': [{'slug': build_practice.pyex_key(e), 'url': build_practice.pyex_url(e), 'title': e['title']} for e in PY_EXERCISES],
    }
    data = json.dumps(catalog, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return head(f'My learning · {SITE}', 'Your learning progress, roadmaps, goals, notes, bookmarks and streak on MiTechShots.',
                '<meta name="robots" content="noindex">\n', page='my-learning.html') + f"""
<body>
{header('my-learning')}
<main id="main" class="dash">
  <div class="container">
    <span class="kicker">Your progress</span>
    <h1 class="display">My learning</h1>
    <div id="mt-dashboard"><p class="dash-muted">Loading your progress…</p></div>
    <noscript><p>Your progress is saved in your browser and needs JavaScript to display.</p></noscript>
  </div>
</main>
<script>window.MT_CATALOG = {data};</script>
{footer()}"""

write('my-learning.html', build_dashboard())
for t in TRACKS:
    write(t['slug'] + '.html', build_track(t))
write('Reference Docs Index.html', head(f'{SITE}', 'Moved to the new home page.',
      '<meta http-equiv="refresh" content="0; url=index.html">\n') +
      '\n<body><p>This page has moved. <a href="index.html">Go to the MiTechShots home page</a>.</p></body>\n</html>\n')

def build_404():
    """GitHub Pages serves this for any missing URL, at that URL, so every link and asset path is made absolute."""
    links = ''.join(f'<li><a href="{t["slug"]}.html">{t["name"]}</a></li>' for t in TRACKS)
    doc = head(f'Page not found · {SITE}', 'This page does not exist. Find study guides, interview questions and practice on MiTechShots.',
               '<meta name="robots" content="noindex">\n', page='404.html') + f"""
<body>
{header()}
<main id="main" class="dash">
  <div class="container">
    <span class="kicker">Error 404</span>
    <h1 class="display">Page not found</h1>
    <p>The page you followed doesn't exist. It may have been moved, or the link may have a typo.</p>
    <div class="hero-actions">
      <a class="btn btn-rust" href="index.html">Go to the home page {icon("arrow", 18)}</a>
      <a class="btn btn-line" href="practice/">Practice</a>
      <a class="btn btn-line" href="interview-prep.html">Interview prep</a>
    </div>
    <h2>Browse by topic</h2>
    <ul>{links}</ul>
  </div>
</main>
{footer()}"""
    doc = re.sub(r'<link rel="canonical"[^>]*>\n', '', doc)
    return re.sub(r'(\s(?:href|src)=")(?!https?:|/|#|mailto:|data:|javascript:)', r'\1/', doc)

write('404.html', build_404())

# ---------------------------------------------------------------- sharing: promotion page, social cards, catalog
PROMOTE = 'promote/'
_share_pages = [''] + [f"{t['slug']}.html" for t in TRACKS] + [url(g[0]) for g in GUIDES] + [pg for pg, _ in QPAGES]
_share_src = dict(zip(_share_pages, ['index.html'] + [f"{t['slug']}.html" for t in TRACKS] + [g[0] for g in GUIDES] + [src for _, src in QPAGES]))
_missing = [pg for pg in _share_pages if pg not in SHARE_CARDS]
assert not _missing, 'pages without share metadata: ' + ', '.join(_missing[:10])
_cards = [SHARE_CARDS[pg] for pg in _share_pages]
share.render_cards(ROOT, _cards + [SHARE_CARDS[pg] for pg, _ in TS_SCHEDULED])   # scheduled Tech Shots: cards ready, not listed
# valid feedback content ids for the feedback API (tools/feedback-worker): id -> [content type, technology]
_GUIDE_MIN_URL = {url(f): m for f, m in GUIDE_MIN.items()}
def _page_minutes(pg):
    if pg in _GUIDE_MIN_URL:
        return _GUIDE_MIN_URL[pg]
    f = urllib.parse.unquote(pg)
    f = 'index.html' if not f else f + 'index.html' if f.endswith('/') else f
    try:
        t = open(os.path.join(ROOT, f), encoding='utf-8').read()
    except OSError:
        return 0
    m = re.search(r'<main\b.*?</main>', t, re.S)
    body = re.sub(r'<(script|style|template)\b[^>]*>.*?</\1>', ' ', m.group(0) if m else '', flags=re.S)
    return max(1, round(len(re.sub(r'<[^>]+>', ' ', body).split()) / 200)) if m else 0
import urllib.parse
_fb_ids = {('homepage' if c['key'] == 'home' else c['key']): [c['kind'], c['tech'], c['title'], c['page'] or './', _page_minutes(c['page'])]
           for c in _cards + [SHARE_CARDS[pg] for pg, _ in TS_SCHEDULED]}
write('assets/feedback-ids.json', json.dumps(_fb_ids, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
_cat = share.catalog(_cards, {pg: git_date(src) for pg, src in _share_src.items()})
write('assets/share-catalog.json', _cat)
_pm_doc = head(f'Content promotion · {SITE}', 'Share MiTechShots pages: preview cards, suggested posts and direct links.',
               '<meta name="robots" content="noindex">\n', page=PROMOTE) + \
    f'\n<body data-track="interview">\n{header()}{share.promote_body(len(_cards), hashlib.md5(_cat.encode("utf-8")).hexdigest()[:10])}\n{footer()}'
_pm_doc = _pm_doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{PROMOTE}#main"')
write(PROMOTE + 'index.html', _pm_doc)
def _plain_page(page, title, desc, body, extra=''):
    doc = head(title, desc, extra, page=page, share=False) + f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
    write(page + 'index.html', doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{page}#main"'))
_plain_page('privacy/', f'Privacy · {SITE}', 'What MiTechShots records, why, and how to turn counting off: anonymous view and reading counts, no adverts, no data sharing.',
            analytics_admin.privacy_body(SITE, bool(analytics.GA4_ID)))
_plain_page('admin/', f'Analytics · {SITE}', 'Private readership dashboard for the site administrator.',
            analytics_admin.admin_body(share.FEEDBACK_API), '<meta name="robots" content="noindex, nofollow">\n')
import datetime
today = datetime.date.today().isoformat()
pages = [''] + [f"{t['slug']}.html" for t in TRACKS] + [url(g[0]) for g in GUIDES]
# lastmod = the day the page's main content last changed (tools/content_dates.py), not the build or commit date:
# every build rewrites every file, so commit dates would tell Google that all pages change all the time.
import content_dates, urllib.parse
_dates = content_dates.Dates(ROOT)
def _built_file(pg):
    f = urllib.parse.unquote(pg)
    return 'index.html' if not f else f + 'index.html' if f.endswith('/') else f
_sm_pages = list(dict.fromkeys(pages + [pg for pg, _ in QPAGES] + ['privacy/']))
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n'
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{BASE_URL}{pg}</loc><lastmod>{_dates.get(pg, _built_file(pg))}</lastmod></url>\n'
                for pg in _sm_pages)
      + '</urlset>\n')
_dates.save()
# /tools/ holds the build scripts (public on GitHub Pages, but not pages for search results); no page loads anything from it.
# /admin/ is not disallowed: it carries noindex, and Google has to fetch a page to see its noindex (a blocked URL can still be
# indexed from links). It is only a sign-in screen; its data comes from the authenticated API.
write('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /CHANGELOG.md\n\nSitemap: {BASE_URL}sitemap.xml\n')
print('wrote home, tracks, assets, sitemap (%d urls);' % len(_sm_pages), q, 'interview questions;',
      len(QPAGES) - len(PPAGES) - len(RPAGES) - len(CPAGES) - 1, 'question pages;', len(PPAGES), 'practice pages;', len(RPAGES), 'roadmap pages;', len(CPAGES), 'challenge pages')
