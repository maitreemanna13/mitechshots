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
      desc='A seven-module path from advanced SQL and Python through warehousing, modelling case studies, tools, cloud, DevOps, DSA, system design and GenAI systems, every topic explained with tested examples.',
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
      tagline='Maths, machine learning, deep learning and NLP',
      desc='Python for data work, the maths behind AI, machine learning from first models to production, and deep learning through to transformers and a GPT trained from scratch.',
      icon='chart',
      pal=dict(page='#f2fbf7', card='#dff5ea', border='#b9e8d0', accent='#047857', heading='#065f46', kicker='#05744f',
               pillbg='#d6f2e3', pilltext='#064e3b', codebg='#0d2a22', desk='#ddf3e8', g1='#047857', g2='#0e7490')),
 dict(slug='gen-ai', key='genai', name='Generative AI', short='Gen AI',
      tagline='LLMs, prompting, RAG and AI engineering',
      desc='How LLMs work and how to build with them: prompting, structured outputs, agents and MCP, embeddings and vector search, RAG, fine-tuning, MLOps and LLMOps, AI security and governance, evaluation and cost control.',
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
 ('Apache Spark Reference.html', 'Apache Spark &amp; PySpark', 'Spark internals, the PySpark API, Spark SQL, performance tuning, cluster sizing, Structured Streaming, production troubleshooting, coding practice, interview questions, projects and cheat sheets.', ['PySpark', 'Tuning', 'Interview'], ['data-engineering']),
 ('Spark Databricks Reference.html', 'Databricks &amp; Delta Lake', 'Complete Lakehouse &amp; Data Engineering Reference. Master Databricks, Delta Lake, Unity Catalog, Auto Loader, Lakeflow, workflows and production data pipelines through concise explanations and practical examples.', ['Databricks', 'Delta Lake', 'Unity Catalog'], ['data-engineering']),
 ('Databricks Advanced Reference.html', 'Databricks Advanced &amp; Architecture', 'Enterprise Architecture, Optimization &amp; Production Engineering. Delta internals, performance, cost, governance, CDC and SCD, streaming, security, CI/CD, production incidents and system design for senior engineers and architects.', ['Databricks', 'Architecture', 'Delta internals'], ['data-engineering']),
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
from ml_cards import ML_GUIDES      # Data Science & ML guides written for the GenAI Engineering masterclass
GUIDES += ML_GUIDES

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
 # technology icons for guide cards on the track pages
 'flame': '<path d="M12 22c4 0 7-2.7 7-6.6 0-3.4-2.4-5.6-4-7.4-.4 2-1.4 3.2-2.6 3.6C13 8 11.6 4.6 9 2c.2 3.6-4 6.4-4 11.2C5 18.6 8 22 12 22z"/>',
 'wave': '<path d="M2 8c2.5-2 5-2 7.5 0s5 2 7.5 0 3.5-1.5 5-1"/><path d="M2 13c2.5-2 5-2 7.5 0s5 2 7.5 0 3.5-1.5 5-1"/><path d="M2 18c2.5-2 5-2 7.5 0s5 2 7.5 0 3.5-1.5 5-1"/>',
 'flow': '<rect x="3" y="3" width="6" height="6" rx="1.5"/><rect x="15" y="15" width="6" height="6" rx="1.5"/><path d="M9 6h4a3 3 0 0 1 3 3v6"/>',
 'table': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M10 4v16"/>',
 'box': '<path d="M12 2l9 5v10l-9 5-9-5V7z"/><path d="M3 7l9 5 9-5M12 12v10"/>',
 'branch': '<circle cx="6" cy="5" r="2.5"/><circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="8" r="2.5"/><path d="M6 7.5v9M18 10.5c0 4-6 3.5-11 6.5"/>',
 'brain': '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a2 2 0 0 0-3-1z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/>',
 'sigma': '<path d="M18 5H6l6 7-6 7h12"/>',
 'server': '<rect x="3" y="3" width="18" height="7" rx="2"/><rect x="3" y="14" width="18" height="7" rx="2"/><path d="M7 6.5h.01M7 17.5h.01"/>',
 'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
 'shuffle': '<path d="M3 7h13l-3-3M21 17H8l3 3"/>',
 'compass': '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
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
    // acronyms and their names find each other: "uc" finds Unity Catalog, "scd type 2" finds SCD2 (same list as the learning pages)
    var AL = [['scd2', 'scd 2', 'scd type 2', 'type 2 scd', 'slowly changing dimension type 2', 'slowly changing dimension', 'slowly changing dimensions'],
      ['aqe', 'adaptive query execution'], ['uc', 'unity catalog'],
      ['dlt', 'delta live tables', 'lakeflow spark declarative pipelines', 'lakeflow declarative pipelines', 'spark declarative pipelines', 'declarative pipelines', 'sdp'],
      ['cdc', 'change data capture'], ['cdf', 'change data feed'], ['oom', 'out of memory', 'outofmemory', 'outofmemoryerror'],
      ['de', 'data engineering', 'data engineer'], ['k8s', 'kubernetes'], ['rag', 'retrieval augmented generation']];
    var rest = ' ' + q + ' ', groups = [];
    AL.forEach(function (g) {
      g.slice().sort(function (a, b) { return b.length - a.length; }).some(function (v) {
        var i = rest.indexOf(' ' + v + ' '); if (i < 0) return false;
        groups.push(g); rest = rest.slice(0, i) + ' ' + rest.slice(i + v.length + 1); return true;
      });
    });
    var words = rest.trim().split(/\\s+/).filter(Boolean).map(function (w) {
      var src = w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
      return { src: src, re: new RegExp('(^|[^a-z0-9])' + src) };
    }).concat(groups.map(function (g) { var src = '(?:' + g.join('|') + ')'; return { src: src, re: new RegExp('(^|[^a-z0-9])' + src + '(?![a-z0-9])') }; }));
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

GUIDE_JS = ''      # assets/guide.js: the shared parts below; the guide pages themselves need no script of their own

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
    '.mt-signin { font: 700 12px/1 "DM Sans", system-ui, sans-serif; letter-spacing: .12em; text-transform: uppercase; padding: 10px 16px; border-radius: 999px; border: 1.5px solid var(--rust, #a9471f); background: transparent; color: var(--rust, #a9471f); cursor: pointer; white-space: nowrap; }',
    '.mt-signin:hover, .mt-signin:focus-visible { background: var(--rust, #a9471f); color: var(--on-accent, #fff); outline: none; }',
    '.mt-wall { position: fixed; inset: 0; z-index: 2500; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(43,33,23,.72); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); font-family: "DM Sans", system-ui, sans-serif; }',
    '.mt-wall-card { background: var(--paper, #fcf8f2); color: var(--ink, #2f2619); border-radius: 26px; max-width: 440px; width: 100%; padding: 34px 32px 26px; box-shadow: 0 24px 60px rgba(43,33,23,.35); text-align: center; border: 1px solid var(--line, #e3d3bd); }',
    '.mt-wall-badge { display: inline-block; background: var(--lav, #dccfe8); color: var(--plum, #5e4580); font-weight: 700; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; padding: 6px 12px; border-radius: 999px; }',
    '.mt-wall h2 { font-family: "Fraunces", Georgia, serif; font-weight: 800; font-size: 30px; line-height: 1.1; margin: 16px 0 10px; color: var(--ink, #2f2619); }',
    '.mt-wall p { font-size: 16px; line-height: 1.6; color: var(--muted, #66594a); margin: 0 0 22px; }',
    '.mt-wall-actions { display: grid; gap: 10px; }',
    '.mt-wall-actions button { font: 700 15px/1 "DM Sans", system-ui, sans-serif; padding: 15px 18px; border-radius: 999px; cursor: pointer; }',
    '.mt-wall-primary { background: var(--rust, #a9471f); color: var(--on-accent, #fff); border: 1.5px solid var(--rust, #a9471f); }',
    '.mt-wall-primary:hover, .mt-wall-primary:focus-visible { background: var(--rust-dark, #8a3716); outline: none; }',
    '.mt-wall-secondary { background: transparent; color: var(--ink, #2f2619); border: 1.5px solid var(--line, #e3d3bd); }',
    '.mt-wall-secondary:hover, .mt-wall-secondary:focus-visible { border-color: var(--rust, #a9471f); outline: none; }',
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

  // Clerk draws its own dialogs, so it gets the colours of the current theme
  function look() {
    var d = document.documentElement.getAttribute('data-theme') === 'dark';
    return {
      variables: {
        colorPrimary: d ? '#f0a37c' : '#a9471f', colorText: d ? '#f2e8da' : '#2f2619', colorTextSecondary: d ? '#c2b19c' : '#66594a',
        colorBackground: d ? '#251d16' : '#fcf8f2', colorInputBackground: d ? '#1f1812' : '#ffffff', colorInputText: d ? '#f2e8da' : '#2f2619',
        colorNeutral: d ? '#f2e8da' : '#000000', colorTextOnPrimaryBackground: d ? '#2b1408' : '#ffffff',
        fontFamily: '"DM Sans", system-ui, sans-serif', borderRadius: '12px' },
      elements: { modalBackdrop: { zIndex: 3000 } }      // above the wall
    };
  }
  document.addEventListener('mt:theme', function () {
    try { if (window.Clerk && window.Clerk.loaded && window.Clerk.__unstable__updateProps) window.Clerk.__unstable__updateProps({ appearance: look() }); } catch (e) {}
  });

  var base = 'https://' + fapi + '/npm/';
  load(base + '@clerk/ui@1/dist/ui.browser.js')
    .then(function () { return load(base + '@clerk/clerk-js@6/dist/clerk.browser.js', { 'data-clerk-publishable-key': C.key }); })
    .then(function () { return window.Clerk.load({
        ui: { ClerkUI: window.__internal_ClerkUICtor },
        appearance: look()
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
SITE_CSS += guide_ui.CSS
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
import build_sparkref
import build_dbxref, legacy_guides
import build_sysdesign
legacy_guides.NS = globals()       # the old Spark & Databricks page is split into 'In depth' chapters with the helpers of this file
STATIC_HUBS = {build_pyref.HUB: build_pyref, build_sparkref.HUB: build_sparkref, **build_dbxref.HUBS, build_sysdesign.HUB: build_sysdesign}   # guides built from tools/, not from a template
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
# the design system: tokens, themes and learning pages (tools/design_system.py)
import design_system
SITE_CSS = design_system.site_css(SITE_CSS)
SITE_JS += design_system.LEARN_JS
GUIDE_JS += design_system.LEARN_JS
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

def head(title, desc, extra='', page='', ld_html='', share=None, guide=None):
    """guide: the GUIDES row of a study guide (article metadata). share: give the page a share card even though it is not public yet (scheduled pages, noindex until published)."""
    public = 'noindex' not in extra and 'http-equiv="refresh"' not in extra
    canonical = (f'<link rel="canonical" href="{BASE_URL}{page}">\n'
                 + (social_meta(guide[1], guide[2], page, 'article') + guide_ld(guide) if guide else
                    social_meta(title, desc, page, share_on=public if share is None else share)) + ld_html)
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
{design_system.THEME_HEAD}<link href="{FONTS_URL}" rel="stylesheet">
<link rel="stylesheet" href="assets/site.css?v={ASSET_V}">
<link rel="icon" href="{FAVICON}">
{canonical}{extra}{ANALYTICS}
{auth_tags(guide[0] if guide else None)}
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
    tools = tools.replace('<button type="button" class="menu-btn', design_system.HEADER_TOGGLE + '<button type="button" class="menu-btn', 1)
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container">
    <a class="brand" href="index.html" aria-label="{SITE} home">{brand()}</a>
    {nav}
    {tools}
    {user_slot()}
  </div>
</header>"""

def footer(guide=False):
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
<script src="assets/{"guide" if guide else "site"}.js?v={ASSET_V}" defer></script>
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

# Ordered groups for tracks whose guides are shared with other tracks (a guide's own group field, g[5], is used otherwise).
# Order = suggested learning order; it sets the track page, guide numbering, "Start learning" and My learning.
TRACK_GROUPS = {
    'data-engineering': [
        ('Foundations', ['Python Reference.html', 'Hadoop HDFS Reference.html']),
        ('Spark &amp; Databricks', ['Apache Spark Reference.html', 'Spark Databricks Reference.html', 'Databricks Advanced Reference.html']),
        ('Warehousing &amp; Modelling', ['Data Warehouse Reference.html', 'Data Modelling Reference.html', 'dbt Reference.html']),
        ('Data Lakes &amp; Table Formats', ['Data Lake Reference.html', 'Delta Lake Reference.html', 'Apache Iceberg Reference.html', 'Apache Hudi Reference.html']),
        ('Pipelines &amp; Orchestration', ['Incremental Load Reference.html', 'Apache Airflow Reference.html']),
        ('Streaming', ['Streaming Kafka Kinesis Reference.html', 'PyFlink Reference.html', 'Streaming Architecture Reference.html',
                       'Streaming Troubleshooting Reference.html', 'Streaming Interview Reference.html']),
        ('NoSQL Databases', ['MongoDB Reference.html']),
        ('Architecture', ['Data Architecture Patterns Reference.html', 'Data Architect Reference.html']),
    ],
    'data-science': [
        ('Foundations', ['Python Reference.html', 'Mathematics for AI Reference.html', 'Machine Learning Reference.html']),
        ('Machine learning engineering', ['Machine Learning Engineering Reference.html']),
        ('Deep learning', ['Deep Learning Reference.html', 'NLP and Transformers Reference.html']),
    ],
    'gen-ai': [
        ('Foundations', ['Generative AI Reference.html']),
        ('LLM engineering in depth', ['LLM Engineering Reference.html', 'Vector Search and RAG Reference.html', 'Fine-Tuning LLMs Reference.html']),
        ('Agents, operations and security', ['Agentic AI and MCP Reference.html', 'MLOps and LLMOps Reference.html', 'AI Security and Governance Reference.html']),
        ('Advanced: from the Advanced Data Engineering track', ['GenAI for Data Engineers Reference.html']),
    ],
}

def guides_for(slug):
    gs = [g for g in GUIDES if slug in g[4]]
    if slug in TRACK_GROUPS:
        order = [f for _, fs in TRACK_GROUPS[slug] for f in fs]
        assert sorted(order) == sorted(g[0] for g in gs), (slug, 'TRACK_GROUPS must list every guide of the track exactly once',
                                                          sorted(set(order) ^ {g[0] for g in gs}))
        gs.sort(key=lambda g: order.index(g[0]))
    return gs

def group_of(slug, g):
    for name, fs in TRACK_GROUPS.get(slug, []):
        if g[0] in fs:
            return name
    return g[5] if len(g) > 5 else ''

# guides whose card also links to their part of the Practice page
PRACTICE_LINK = {f: ('practice/python/', 'Practise Python') for f in ('Python for Data Engineers Reference.html', 'Python Reference.html')}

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

GUIDE_MIN = {}      # guide file -> reading time in minutes (filled in by build_guides)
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
          <div class="search-box">{icon("search")}<input id="guide-search" type="search" placeholder="Search topics: SCD2, skew, RAG…" autocomplete="off" role="combobox" aria-autocomplete="list" aria-controls="search-results" aria-expanded="false"><kbd>/</kbd></div>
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
    """[guide index, heading text, anchor] for every h2/h3 with an id in every guide (ids added by add_h3_ids)."""
    rows = []
    for gi, g in enumerate(GUIDES):
        if g[0] in STATIC_HUBS:             # static page, no template to read
            rows += [[gi, txt, hid] for txt, hid in STATIC_HUBS[g[0]].hub_headings()]
            continue
        _, _, tpl = load(os.path.join(ROOT, g[0]))
        body = add_h3_ids(tpl[tpl.index('<doc-page'):])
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
    paths = {'questions/sql/', 'roadmaps/', 'challenges/', 'certifications/', 'quizzes/mixed/', 'faang-interview-preparation/'} |         {f'roadmaps/{r["slug"]}/' for r in _rms} | {f'quizzes/{x["slug"]}/' for x in _qb.TECHS}
    return interview_hub.render({(GUIDES[gi][0], a) for gi, _, a in section_index()}, {g[0] for g in GUIDES}, paths, url)

# icon for a guide card on a track page: the first keyword found in the guide's file name (lower case) wins
GUIDE_ICONS = [
    ('spark', 'flame'), ('databricks', 'flame'), ('streaming', 'wave'), ('kafka', 'wave'), ('kinesis', 'wave'), ('flink', 'wave'),
    ('msk', 'wave'), ('sqs', 'chat'), ('sns', 'chat'), ('airflow', 'flow'), ('step functions', 'flow'), ('incremental', 'flow'),
    ('glue', 'flow'), ('dms', 'shuffle'), ('file transfer', 'shuffle'), ('migration', 'shuffle'), ('warehous', 'table'),
    ('redshift', 'table'), ('athena', 'search'), ('modelling', 'table'), ('dbt', 'table'), ('sql', 'table'), ('lake', 'layers'),
    ('iceberg', 'layers'), ('hudi', 'layers'), ('hadoop', 'server'), ('emr', 'server'), ('database', 'database'),
    ('mongodb', 'database'), ('rds', 'database'), ('dynamodb', 'database'), ('s3', 'database'), ('lambda', 'bolt'),
    ('cloudformation', 'code'), ('kubernetes', 'box'), ('jenkins', 'gear'), ('git', 'branch'), ('devops', 'gear'),
    ('mathematics', 'sigma'), ('deep learning', 'brain'), ('nlp', 'brain'), ('machine learning', 'brain'),
    ('genai', 'sparkle'), ('generative', 'sparkle'), ('dsa', 'code'), ('python', 'code'), ('system design', 'compass'),
    ('architect', 'compass'), ('tools', 'gear'), ('cloud', 'cloud'), ('aws', 'cloud'), ('azure', 'cloud'),
]
CARD_TONES = ('peach', 'lav', 'rose', 'sand')
TRACK_CARD_CSS = ('sysdesign/sysdesign.css', 'faang/faang.css')   # the shared card styles (dsa-card, sd-* tones, fg-foot)

def asset_version(rel):
    """Cache-busting version of a stylesheet under tools/ (the build copies it to assets/)."""
    return hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), rel), encoding='utf-8').read().encode('utf-8')).hexdigest()[:10]

def guide_icon(f):
    n = f.lower()
    return next((ic for k, ic in GUIDE_ICONS if k in n), 'book')

def track_dcard(n, g):
    """One guide on a track page in the shared card design: icon, title, summary, topics, then counts read from the guide and level."""
    f, title, desc, topics = g[:4]
    st = build_guides.STATS[f]
    meta = ' · '.join([f'{st["chapters"]} chapters'] + ([f'{st["questions"]} questions'] if st['questions'] > 1 else []) + [f'{st["minutes"]} min', guide_level(f)])
    more = PRACTICE_LINK.get(f)
    tone = CARD_TONES[(n - 1) % len(CARD_TONES)]
    return (f'<li><a class="dsa-card sd-{tone}" href="{url(f)}" data-guide="{html.escape(f)}">{icon(guide_icon(f), 24)}<strong>{title}</strong>'
            f'<span>{desc}</span><span class="tr-chips">{"".join(f"<i>{c}</i>" for c in topics)}</span><small class="fg-foot">{meta}</small></a>'
            + (f'<a class="tr-more" href="{more[0]}">{more[1]}</a>' if more else '') + '</li>')

def track_card(n, g):
    """One guide on a track page: number, title, summary, counts from the guide itself, level."""
    f, title, desc, topics = g[:4]
    st = build_guides.STATS[f]
    meta = ' · '.join([f'{st["chapters"]} chapters'] + ([f'{st["questions"]} questions'] if st['questions'] > 1 else []) + [f'{st["minutes"]} min', guide_level(f)])
    more = PRACTICE_LINK.get(f)
    return (f'<li><a href="{url(f)}" data-guide="{html.escape(f)}"><strong><span>{n}</span> {title}</strong><span>{desc}</span>'
            f'<span class="tr-chips">{"".join(f"<i>{c}</i>" for c in topics)}</span><small>{meta}</small></a>'
            + (f'<a class="tr-more" href="{more[0]}">{more[1]}</a>' if more else '') + '</li>')

MASTERCLASS_NOTE = ('<p class="tr-mc"><strong>New:</strong> these guides are part of the <a href="genai-engineering/">GenAI &amp; Applied AI '
                    'Engineering Masterclass</a>, a beginner-to-FAANG path with role-based plans and progress by module.</p>')

def build_track(t):
    gs, page = guides_for(t['slug']), f'{t["slug"]}.html'
    new_cards = t['slug'] != 'interview-prep'   # the Interview Prep page keeps its own list layout
    card_css = ''.join(f'<link rel="stylesheet" href="assets/{os.path.basename(p)}?v={asset_version(p)}">\n' for p in TRACK_CARD_CSS) if new_cards else ''
    groups = []
    for g in gs:
        name = group_of(t['slug'], g)
        if name not in [n for n, _ in groups]:
            groups.append((name, []))
        next(lst for n, lst in groups if n == name).append(g)
    n, cards = 0, ''
    for name, items in groups:
        rows = ''
        for g in items:
            n += 1
            rows += track_dcard(n, g) if new_cards else track_card(n, g)
        cards += (f'<h3 class="tr-group">{name}</h3>' if len(groups) > 1 else '') + (
            f'<ul class="dsa-cards tr-dcards">{rows}</ul>' if new_cards else f'<ul class="py-cards tr-cards">{rows}</ul>')
    st = [build_guides.STATS[g[0]] for g in gs]
    total = lambda k: sum(x[k] for x in st)
    stats = [f'{len(gs)} guides', f'{total("chapters"):,} chapters', f'{total("code"):,} code examples', f'{total("questions"):,} questions', f'about {round(total("minutes") / 60)} hours of reading']
    second = ('questions/sql/', 'SQL question bank') if t['slug'] == 'interview-prep' else ('roadmaps/', 'Learning roadmaps')
    extra = (interview_hub_html() + QBANK_BANNER).replace('<div class="container">', '<div>') if t['slug'] == 'interview-prep' else ''
    return head(f'{t["name"]} study guides · {SITE}', html.unescape(t['desc']), card_css, page=page,
                ld_html=ld(breadcrumb_ld([('Home', ''), (t['name'], page)]))) + f"""
<body class="py-page" data-track="{t["key"]}">
{header(t["slug"])}
<main id="main" class="py tr">
  <div class="container">
    {design_system.crumbs([('Home', 'index.html'), (t['name'], page)])}
    {design_system.tabs([(o['name'], f'{o["slug"]}.html') for o in TRACKS], 'Learning tracks', TRACKS.index(t))}
    {design_system.toolbar(topics=False)}
    <h1 class="display">{t["name"]} <span>Learning track</span></h1>
    <p class="lead">{t["desc"]}</p>
    <div class="py-jump"><a class="btn btn-rust" href="{url(gs[0][0])}">Start learning</a><a class="btn btn-line" href="{second[0]}">{second[1]}</a></div>
    <div class="gd-stats">{"".join(f"<span>{x}</span>" for x in stats)}</div>
    {MASTERCLASS_NOTE if t['slug'] in ('gen-ai', 'data-science') else ''}
    {extra}
    <section id="guides"><h2 class="display">{len(gs)} guide{"s" if len(gs) != 1 else ""}</h2>
      <p>Each guide is a complete reference with explanations, code and diagrams.</p>
      {cards}
    </section>
  </div>
</main>
{footer()}"""

# ---------------------------------------------------------------- study guides: sources in tools/guides/, pages by tools/build_guides.py
ALL_PALETTES = [PINK] + [t['pal'] for t in TRACKS] + [GUIDE_PAL]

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

# ---------------------------------------------------------------- write everything
import page_frame
page_frame.NS = globals()
def write(name, text):
    text = page_frame.frame(name, text)           # the shared learning layout, for pages with a breadcrumb
    text = legacy_guides.fix_links(name, text)    # links straight to the canonical lesson, and #x links that work with <base href="/">
    p = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text)

import build_guides
LEARN_INDEX = []       # rows of the search box on learning pages: {t: title, k: where, u: address, w: more words}
for g in GUIDES:
    if g[0] in STATIC_HUBS:
        GUIDE_MIN[g[0]] = STATIC_HUBS[g[0]].hub_minutes()
        continue
    GUIDE_MIN[g[0]], _rows = build_guides.build(globals(), g, design_system.INDEX)
    LEARN_INDEX += _rows
print('wrote', len(GUIDES), 'guides')
for _k, _n in build_guides.LEFT.items():
    print('  style without a class:', _n, *_k)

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
import build_awscert                             # AWS Solutions Architect courses (tools/awscert/, tools/build_awscert.py)
AWS_SITE = build_awscert.prepare(globals())
import topic_links; topic_links.AWS = AWS_SITE      # quiz questions link to AWS service guides (tools/topic_links.py)
import build_dbxcert                             # Databricks Data Engineer courses (tools/dbxcert/, tools/build_dbxcert.py)
DBX_SITE = build_dbxcert.prepare(globals())
topic_links.DBX = DBX_SITE                          # and Databricks course questions to the feature guides
from quizbank_pyspark import QUESTIONS as _QB_PYSPARK
from quizbank_streaming import KAFKA as _QB_KAFKA, AIRFLOW as _QB_AIRFLOW
from quizbank_design import ARCHITECTURE as _QB_ARCH, GENAI as _QB_GENAI
from quizbank_sql_dbx import SQL as _QB_SQL, DATABRICKS as _QB_DBX
_QB_SRC = {'sql-fundamentals': 'tools/quiz_sql.py', 'databricks-data-engineer-associate': 'tools/cert_practice.py',
           'aws-data-engineer-associate': 'tools/cert_practice.py'}
QBANK = quizbank.build_bank([SQL_QUIZ] + PYTHON_SETS + CERT_SETS,
                            {'sql': _QB_SQL, 'pyspark': _QB_PYSPARK, 'databricks': _QB_DBX + build_dbxcert.bank_records(DBX_SITE), 'kafka': _QB_KAFKA,
                             'airflow': _QB_AIRFLOW, 'data-architecture': _QB_ARCH, 'generative-ai': _QB_GENAI,
                             'aws': build_awscert.bank_records(AWS_SITE)},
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
AWPAGES, _awsearch = build_awscert.build(globals())
QPAGES = QPAGES + AWPAGES
QSEARCH += _awsearch
DBPAGES, _dbsearch = build_dbxcert.build(globals())
QPAGES = QPAGES + DBPAGES
QSEARCH += _dbsearch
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
build_guides.STATS[build_pyref.HUB] = dict(build_pyref.STATS, minutes=build_pyref.hub_minutes())
# Apache Spark guide (tools/sparkref/, tools/build_sparkref.py)
SPPAGES, _spsearch = build_sparkref.build(globals())
QPAGES = QPAGES + SPPAGES
QSEARCH += _spsearch
build_guides.STATS[build_sparkref.HUB] = dict(build_sparkref.STATS, minutes=build_sparkref.hub_minutes())
# Databricks guides (tools/dbxref/, tools/dbxadv/, tools/build_dbxref.py)
DBPAGES, _dbsearch = build_dbxref.build(globals())
QPAGES = QPAGES + DBPAGES
QSEARCH += _dbsearch
for _g in build_dbxref.GUIDES:
    build_guides.STATS[_g.HUB] = dict(_g.STATS, minutes=_g.hub_minutes())
# DSA learning tracks (tools/dsaref/, tools/build_dsaref.py): pages beside the DSA guide
import build_dsaref
DSPAGES, _dssearch = build_dsaref.build(globals())
QPAGES = QPAGES + DSPAGES
QSEARCH += _dssearch
# System Design track (tools/sysdesign/, tools/build_sysdesign.py): a static hub and one page per track
SDPAGES, _sdsearch = build_sysdesign.build(globals())
QPAGES = QPAGES + SDPAGES
QSEARCH += _sdsearch
build_guides.STATS[build_sysdesign.HUB] = dict(build_sysdesign.STATS)
# FAANG interview preparation hub (tools/faang/, tools/build_faang.py): curates the DSA, system design and guide material above
import build_faang
FGPAGES, _fgsearch = build_faang.build(globals())
QPAGES = QPAGES + FGPAGES
QSEARCH += _fgsearch
# GenAI & Applied AI Engineering masterclass (tools/genai/, tools/build_genai.py): orders the Data Science & ML and GenAI guides into a path
import build_genai
GEPAGES, _gesearch = build_genai.build(globals())
QPAGES = QPAGES + GEPAGES
QSEARCH += _gesearch
_seen = set()
for _r in search_index():                       # guides, questions, practice, courses: one row each, before the sections
    _u = _r['url']
    if _u not in _seen:
        _seen.add(_u)
        LEARN_INDEX.insert(len(_seen) - 1, {'t': re.sub(r'<[^>]+>', '', html.unescape(_r['title'])), 'k': _r['track'], 'u': _u,
                                            'w': html.unescape(' '.join(_r['topics']) if isinstance(_r['topics'], (list, tuple)) else str(_r['topics'] or ''))})
for _p, _c in SHARE_CARDS.items():              # roadmaps, quizzes, certifications, courses and tracks
    if _p and _p not in _seen and 'tech-shots/' not in _p and 'daily' not in _p:
        _seen.add(_p)
        LEARN_INDEX.append({'t': html.unescape(_c['title']), 'k': _c['cat'], 'u': _p, 'w': ''})
write(design_system.INDEX, json.dumps(LEARN_INDEX, ensure_ascii=False, separators=(',', ':')))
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

# Lesson pages: "N min read · Updated <date>" under the title, from the same content dates as the sitemap. It sits in an
# <aside>, which content_dates.words() leaves out, so showing the date does not change the date.
_LESSON = re.compile(r'(python/(?!practice/)[^/]+/|spark/[^/]+/[^/]+/|databricks(-advanced)?/[^/]+/([^/]+/)?|certifications/aws-architect/services/[^/]+/|'
                     r'certifications/aws-solutions-architect-[a-z]+/learn/[^/]+/([^/]+/)?)$')
_n_meta = 0
for _pg in _sm_pages:
    if not _LESSON.match(_pg):
        continue
    _f = os.path.join(ROOT, _built_file(_pg))
    _s = open(_f, encoding='utf-8').read()
    if 'class="ls-meta"' in _s or '</h1>' not in _s:
        continue
    _mins = max(1, round(len(content_dates.words(_s).split()) / 200))
    _d = datetime.date.fromisoformat(_dates.get(_pg, _built_file(_pg)))
    _main = _s[_s.find('<main'):]
    _bits = ([] if re.search(r'\b\d+\s*min read', _main[:_main.find('</h1>') + 3000]) else [f'{_mins} min read']) + \
        [f'Updated <time datetime="{_d.isoformat()}">{_d.day} {_d.strftime("%b %Y")}</time>']
    _i = _s.find('</h1>', _s.find('<main')) + len('</h1>')
    _s = _s[:_i] + f'\n<aside class="ls-meta" aria-label="About this page">{" · ".join(_bits)}</aside>' + _s[_i:]
    open(_f, 'w', encoding='utf-8', newline='\n').write(_s)
    _n_meta += 1
print('lesson meta line on', _n_meta, 'pages')
# /tools/ holds the build scripts (public on GitHub Pages, but not pages for search results); no page loads anything from it.
# /admin/ is not disallowed: it carries noindex, and Google has to fetch a page to see its noindex (a blocked URL can still be
# indexed from links). It is only a sign-in screen; its data comes from the authenticated API.
write('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /CHANGELOG.md\n\nSitemap: {BASE_URL}sitemap.xml\n')
print('wrote home, tracks, assets, sitemap (%d urls);' % len(_sm_pages), q, 'interview questions;',
      len(QPAGES) - len(PPAGES) - len(RPAGES) - len(CPAGES) - 1, 'question pages;', len(PPAGES), 'practice pages;', len(RPAGES), 'roadmap pages;', len(CPAGES), 'challenge pages')
