"""Role-based learning roadmaps. Content only: every link points at an existing guide section, question,
exercise or quiz (build_roadmaps.py checks each one and fails the build on a broken link).

A TOPIC is shared between roadmaps, so finishing it once counts everywhere.
Link kinds inside a topic:
  learn  guide sections to read            ask    interview questions
  do     hands-on exercises / calculators  prod   production scenarios and case studies
  check  knowledge assessments (quizzes, question sets)
A link is 'Guide File.html#anchor' or a site path such as 'practice/sql-exercises/join-fan-out/'.
"""

ADVSQL = 'Advanced SQL Reference.html'
SQLQ = 'SQL Interview Questions Reference.html'
DEQ = 'DE Interview Questions Reference.html'
PY = 'Python Reference.html'
PYDE = 'Python for Data Engineers Reference.html'
DBSYS = 'Database Systems Reference.html'
GIT = 'Git Reference.html'
DW = 'Data Warehouse Reference.html'
DWD = 'Data Warehousing Deep Dive Reference.html'
DM = 'Data Modelling Reference.html'
DMC = 'Data Modelling Case Studies Reference.html'
INC = 'Incremental Load Reference.html'
SPARK = 'Spark Databricks Reference.html'
DBXA = 'Databricks Advanced Reference.html'
DELTA = 'Delta Lake Reference.html'
ICE = 'Apache Iceberg Reference.html'
HUDI = 'Apache Hudi Reference.html'
DL = 'Data Lake Reference.html'
AF = 'Apache Airflow Reference.html'
DBT = 'dbt Reference.html'
STR = 'Streaming Kafka Kinesis Reference.html'
FLINK = 'PyFlink Reference.html'
AWS = 'AWS Reference.html'
REV = 'AWS Revision Sheet Reference.html'
S3 = 'AWS S3 Reference.html'
GLUE = 'AWS Glue Reference.html'
ATH = 'AWS Athena Reference.html'
RS = 'AWS Redshift Reference.html'
EMR = 'AWS EMR Reference.html'
LAMBDA = 'AWS Lambda Reference.html'
KIN = 'AWS Kinesis Reference.html'
MSK = 'AWS MSK Reference.html'
SQS = 'AWS SQS Reference.html'
SNS = 'AWS SNS EventBridge Reference.html'
SFN = 'AWS Step Functions Reference.html'
CFN = 'AWS CloudFormation Reference.html'
DMS = 'AWS DMS Reference.html'
RDS = 'AWS RDS Aurora Reference.html'
DDB = 'AWS DynamoDB Reference.html'
ADB = 'AWS Databases Reference.html'
MIG = 'AWS Migration Use Case 1 Reference.html'
CLOUD = 'Cloud Data Services Reference.html'
AZ = 'Azure Reference.html'
DEVOPS = 'DevOps Reference.html'
DO4DE = 'DevOps for Data Engineering Reference.html'
K8S = 'Kubernetes Reference.html'
ARCH = 'Data Architect Reference.html'
DAP = 'Data Architecture Patterns Reference.html'
SD = 'Data Engineering System Design Reference.html'
DSA = 'DSA for Data Engineers Reference.html'
GENAI = 'Generative AI Reference.html'
GAIDE = 'GenAI for Data Engineers Reference.html'
ML = 'Machine Learning Reference.html'
MLE = 'Machine Learning Engineering Reference.html'
MATH = 'Mathematics for AI Reference.html'
NLPG = 'NLP and Transformers Reference.html'
LLMG = 'LLM Engineering Reference.html'
RAGG = 'Vector Search and RAG Reference.html'
FTG = 'Fine-Tuning LLMs Reference.html'
AGG = 'Agentic AI and MCP Reference.html'
OPSG = 'MLOps and LLMOps Reference.html'
SECG = 'AI Security and Governance Reference.html'

SQLX = 'practice/sql-exercises/'
PYX = 'practice/python/exercises/'
QS = 'questions/sql/'


def T(title, hours, summary, learn, ask=(), do=(), prod=(), check=()):
    return dict(title=title, hours=hours, summary=summary, learn=list(learn), ask=list(ask), do=list(do),
                prod=list(prod), check=list(check))


def g(guide, *anchors):
    return [f'{guide}#{a}' for a in anchors]


TOPICS = {
    # ------------------------------------------------------------------ SQL
    'sql-basics': T(
        'SQL foundations: joins, grouping and NULLs', 8,
        'Read and write the queries every data job starts with, and avoid the join and NULL traps that give wrong totals.',
        g(ADVSQL, 'sql-select', 'sql-joins', 'sql-grouping', 'sql-aggregation') + g(SQLQ, 'nulls'),
        ask=[QS + 'not-in-with-null/', QS + 'join-fan-out-double-counting/'],
        do=[SQLX + 'customers-without-orders/', SQLX + 'find-duplicate-emails/', SQLX + 'paid-orders-per-customer/',
            SQLX + 'join-fan-out/'],
        check=['practice/sql-fundamentals-quiz/']),
    'sql-windows': T(
        'Window functions, CTEs and subqueries', 8,
        'Rank, deduplicate, run totals and compare rows over time: the patterns behind most SQL interview questions.',
        g(ADVSQL, 'sql-ctes', 'sql-subqueries', 'sql-windows', 'sql-recursive') + g(SQLQ, 'windows'),
        ask=[QS + 'row-number-vs-rank-vs-dense-rank/', QS + 'filter-on-window-function/', QS + 'last-value-window-frame-trap/',
             QS + 'top-n-per-group-with-ties/', QS + 'nth-highest-distinct-salary/'],
        do=[SQLX + 'running-total-by-day/', SQLX + 'top-earner-per-department/', SQLX + 'second-highest-salary/',
            SQLX + 'keep-latest-row-per-key/', SQLX + 'month-over-month-growth/', SQLX + 'login-streaks/'],
        prod=[QS + 'remove-duplicates-keep-latest/', QS + 'gaps-and-islands-consecutive-days/',
              QS + 'running-total-and-moving-average/', QS + 'month-over-month-growth/']),
    'sql-performance': T(
        'Fast SQL and query plans', 5,
        'Understand how an engine runs a query, read a plan and rewrite slow predicates so indexes and pruning work.',
        g(ADVSQL, 'sql-performance') + g(SQLQ, 'performance') + g(DBSYS, 'db-architecture'),
        ask=[QS + 'sargable-predicates-and-indexes/'] + g(SQLQ, 'puzzles'),
        check=g(DEQ, 'sql')),

    # ------------------------------------------------------------------ Python
    'python-core': T(
        'Python for data work', 10,
        'Core syntax, data structures, functions, files and errors, written the way data engineers use them.',
        g(PY, 'basics', 'data-structures', 'functions', 'files-errors') + g(PYDE, 'py-refresher'),
        do=[PYX + 'word-count/', PYX + 'flatten-nested-list/', PYX + 'balanced-brackets/'],
        check=['practice/python/python-fundamentals/']),
    'python-de': T(
        'Python for pipelines', 8,
        'Batching, deduplication, JSON and CSV handling, time zones, generators and tests for pipeline code.',
        g(PYDE, 'py-functional', 'py-modules') + g(PY, 'advanced', 'typing', 'env-test', 'boto3'),
        ask=g(DEQ, 'python'),
        do=[PYX + 'chunk-into-batches/', PYX + 'flatten-json/', PYX + 'csv-totals/', PYX + 'dedupe-latest-record/',
            PYX + 'daily-totals-utc/', PYX + 'sessionize-events/'],
        check=['practice/python/python-for-data-engineers/']),
    'python-oop': T(
        'Object-oriented Python', 6,
        'Classes, encapsulation, inheritance and polymorphism, and when they make pipeline code easier to change.',
        g(PY, 'oop', 'encapsulation', 'abstraction', 'inheritance', 'polymorphism', 'composition', 'oop-pipeline')
        + g(PYDE, 'py-oop'),
        ask=g(PY, 'oop-faq'),
        check=['practice/python/python-oop-advanced/']),
    'pandas': T(
        'NumPy and pandas', 6,
        'Vectorised arrays, DataFrames, joins and group-bys for analysis-sized data, and when to move to Spark.',
        g(PYDE, 'py-numpy', 'py-pandas') + g(PY, 'pandas') + g(SPARK, 'pandas-to-pyspark'),
        prod=g(PYDE, 'py-project'),
        check=['practice/python/numpy-pandas/']),
    'dsa': T(
        'Data structures and algorithms for interviews', 12,
        'Complexity, hashing, two pointers, sorting, trees, graphs and dynamic programming at the level DE interviews ask.',
        g(DSA, 'dsa-intro', 'dsa-complexity', 'dsa-arrays', 'dsa-strings', 'dsa-hashing', 'dsa-two-pointers',
          'dsa-binary-search', 'dsa-sorting', 'dsa-stacks-queues', 'dsa-trees', 'dsa-graphs', 'dsa-dp'),
        do=[PYX + 'merge-intervals/', PYX + 'balanced-brackets/', PYX + 'flatten-nested-list/']),

    # ------------------------------------------------------------------ foundations
    'db-fundamentals': T(
        'How databases work', 6,
        'Database types, ACID, isolation levels, normalisation and when to denormalise.',
        g(DBSYS, 'db-intro', 'db-types', 'db-acid', 'db-isolation', 'db-er', 'db-normalisation', 'db-denormalisation'),
        ask=g(DW, 'modelling-faq')),
    'git-cli': T(
        'Git and working in a team', 4,
        'Everyday Git, merge versus rebase, undoing mistakes and pull requests for data projects.',
        g(GIT, 'concepts', 'everyday', 'merge-rebase', 'undo', 'prs', 'hygiene'),
        ask=g(GIT, 'faq')),
    'dwh-modelling': T(
        'Data warehousing and dimensional modelling', 10,
        'OLTP versus OLAP, facts and dimensions, star and snowflake schemas and slowly changing dimensions.',
        g(DWD, 'dw-oltp-olap', 'dw-architecture', 'dw-facts-dims', 'dw-star-snowflake', 'dw-scd') + g(DW, 'fact-types', 'conformed')
        + g(DM, 'levels', 'dimensional'),
        ask=g(DW, 'modelling-faq') + g(DM, 'faq') + g(DEQ, 'modeling'),
        do=g(DW, 'schema-exercises'),
        prod=g(DMC, 'cases-method', 'case-ecommerce', 'case-banking')),
    'etl-incremental': T(
        'ETL, ELT and incremental loading', 8,
        'Watermarks, change data capture, idempotent merges, late data and safe backfills.',
        g(DWD, 'dw-elt') + g(INC, 'full-vs-incr', 'watermark', 'cdc', 'semantics', 'merge', 'backfill'),
        ask=g(DEQ, 'pipelines'),
        prod=g(INC, 'design', 'monitoring')),

    # ------------------------------------------------------------------ Spark and Databricks
    'spark-core': T(
        'Apache Spark fundamentals', 12,
        'DataFrames, joins, aggregations, reading and writing data, partitioning and what happens on spark-submit.',
        g(SPARK, 'creating', 'columns', 'filter-drop', 'agg-join', 'io', 'partitioning', 'sql-fn', 'architecture', 'submit-flow'),
        ask=g(DEQ, 'spark')),
    'spark-perf': T(
        'Spark performance and cluster sizing', 10,
        'Shuffles, skew and salting, partition tuning, memory and caching, and sizing a cluster for 10 GB to 1 TB.',
        g(SPARK, 'tuning', 'partition-optimization', 'memory', 'gc', 'udfs', 'cluster-sizing', 'cores'),
        ask=g(SPARK, 'docs-qa'),
        do=['practice/spark-cluster-sizing/']),
    'delta': T(
        'Delta Lake and open table formats', 8,
        'MERGE, time travel, schema evolution and table maintenance, and how Delta compares with Iceberg and Hudi.',
        g(DELTA, 'what', 'merge', 'time-travel', 'schema', 'optimize', 'cdf') + g(ICE, 'what') + g(HUDI, 'compare'),
        ask=g(DELTA, 'faq') + g(DEQ, 'delta-deep'),
        prod=g(SPARK, 'table-maintenance')),
    'databricks-platform': T(
        'The Databricks platform and Unity Catalog', 8,
        'Workspaces, compute, notebooks, Auto Loader and governing data with Unity Catalog.',
        g(DBXA, 'platform', 'unity-catalog') + g(SPARK, 'databricks', 'components', 'notebooks', 'autoloader'),
        ask=g(DEQ, 'databricks'),
        check=['practice/certification/databricks-data-engineer-associate/']),
    'databricks-pipelines': T(
        'Pipelines and streaming on Databricks', 8,
        'Lakeflow declarative pipelines, Structured Streaming, incremental ingestion and SCD Type 2.',
        g(DBXA, 'lakeflow', 'ingestion-streaming', 'scd2') + g(SPARK, 'ingestion', 'streaming', 'lakeflow'),
        prod=g(DBXA, 'scd2')),
    'databricks-prod': T(
        'Production Databricks', 8,
        'Asset bundles, jobs, CI/CD, environments, liquid clustering and keeping tables fast.',
        g(DBXA, 'ops', 'performance') + g(SPARK, 'bundles', 'environments', 'liquid-clustering', 'vscode'),
        prod=g(SPARK, 'prod-setup'),
        check=g(DBXA, 'study-map')),

    # ------------------------------------------------------------------ orchestration, transformation, streaming
    'airflow': T(
        'Orchestration with Airflow', 8,
        'DAGs, scheduling and catch-up, operators and sensors, retries and running Airflow in production.',
        g(AF, 'what', 'architecture', 'first-dag', 'scheduling', 'operators', 'control-flow', 'integrations', 'reliability', 'deploy'),
        ask=g(AF, 'faq'),
        prod=g(AF, 'practices')),
    'dbt': T(
        'Transformations with dbt', 6,
        'Sources, staging, snapshots, incremental models, tests and CI/CD for dbt on Databricks.',
        g(DBT, 'what', 'how', 'sources', 'snapshots', 'dims', 'incremental', 'tests'),
        ask=g(DBT, 'faq'),
        prod=g(DBT, 'usecase', 'cicd')),
    'streaming': T(
        'Streaming with Kafka and Kinesis', 10,
        'Topics and shards, offsets and delivery guarantees, scaling, lag monitoring and watermarks.',
        g(STR, 'concepts', 'kafka') + g(KIN, 'family') + g(STR, 'compare', 'offsets', 'scaling', 'monitoring', 'watermarks', 'kappa'),
        ask=g(DEQ, 'streaming'),
        prod=g(STR, 'lambda', 'kafka-engineer')),
    'flink': T(
        'Stateful stream processing with Flink', 6,
        'Event time, watermarks, state, checkpoints and exactly-once sinks with PyFlink.',
        g(FLINK, 'what', 'architecture', 'time', 'state', 'connectors', 'vs-spark'),
        ask=g(FLINK, 'faq'),
        prod=g(FLINK, 'datastream')),

    # ------------------------------------------------------------------ AWS and other clouds
    'aws-core': T(
        'AWS foundations for data engineers', 10,
        'Compute, storage, IAM, networking, global infrastructure and which service fits which job.',
        g(AWS, 'compute', 'storage', 'iam', 'networking', 'infra', 'economics', 'de-services') + g(REV, 'requirement-map', 'confusable'),
        ask=g(REV, 'rapid-fire') + g(DEQ, 'aws')),
    'aws-lake': T(
        'A data lake on S3, Glue and Athena', 12,
        'Lake layout on S3, the Glue Data Catalog and ETL jobs, incremental processing and fast, cheap Athena queries.',
        g(S3, 'layout', 'classes', 'security', 'performance') + g(GLUE, 'catalog', 'etl', 'incremental', 'lakehouse')
        + g(ATH, 'tables', 'performance') + g(DL, 'architecture', 'lakeformation'),
        ask=g(GLUE, 'faq') + g(ATH, 'faq') + g(DEQ, 'aws-processing'),
        check=['practice/certification/aws-data-engineer-associate/']),
    'aws-warehouse': T(
        'Redshift, EMR and serverless processing', 10,
        'Redshift table design and loading, EMR and EMR Serverless for Spark, and Lambda for event-driven work.',
        g(RS, 'what', 'design', 'loading', 'merge', 'performance') + g(EMR, 'architecture', 'serverless', 'tuning')
        + g(LAMBDA, 'invocation', 'reliability'),
        ask=g(RS, 'faq') + g(DEQ, 'aws-warehouse'),
        prod=g(LAMBDA, 's3-trigger') + g(AWS, 'lambda-long')),
    'aws-events': T(
        'Event-driven pipelines on AWS', 8,
        'Kinesis, Firehose, SQS, SNS, EventBridge, MSK and Step Functions, and when to use each.',
        g(KIN, 'streams', 'firehose') + g(SQS, 'patterns', 'dlq') + g(SNS, 'fanout', 'eventbridge', 'compare')
        + g(MSK, 'what') + g(SFN, 'pipeline', 'errors', 'map'),
        ask=g(SNS, 'faq') + g(SFN, 'faq'),
        prod=g(SFN, 'pipeline')),
    'aws-ops': T(
        'Security, monitoring, IaC and cost on AWS', 8,
        'Encryption and access control, CloudWatch and CloudTrail, CloudFormation and CDK, cost control and DR.',
        g(CLOUD, 'cloud-aws-security') + g(CFN, 'what', 'template', 'deploy', 'cdk') + g(AWS, 'waf', 'monitoring') + g(REV, 'cost', 'dr'),
        ask=g(DEQ, 'aws-security', 'aws-ops')),
    'aws-sa-design': T(
        'Designing resilient, high-performing AWS architectures', 10,
        'Well-Architected trade-offs, high availability, choosing databases, decoupling and disaster recovery.',
        g(AWS, 'waf', 'networking', 'databases') + g(REV, 'networking', 'databases', 'dr', 'numbers')
        + g(RDS, 'ha', 'aurora') + g(DDB, 'modeling') + g(ADB, 'choose'),
        ask=g(AWS, 'exam') + g(RDS, 'faq') + g(DDB, 'faq'),
        check=g(REV, 'rapid-fire')),
    'aws-migration': T(
        'Case study: migrating a data centre to AWS', 6,
        'A full migration: the 7 Rs, landing zone, hybrid networking, DMS, the data platform, cutover and DR.',
        g(MIG, 'scenario', 'architecture', 'journey', 'network', 'databases', 'data-platform') + g(DMS, 'what', 'source'),
        ask=g(MIG, 'interview') + g(DEQ, 'aws-migration'),
        prod=g(MIG, 'cutover', 'dr') + g(AWS, 'sas-migration')),
    'multi-cloud': T(
        'Azure and Google Cloud equivalents', 8,
        'ADLS, Data Factory, Synapse, Fabric, BigQuery and Dataflow, mapped to the AWS services you know.',
        g(CLOUD, 'cloud-map', 'cloud-gcp', 'cloud-azure') + g(AZ, 'fundamentals', 'adls', 'adf', 'databricks', 'fabric', 'mapping'),
        ask=g(AZ, 'faq'),
        prod=g(AZ, 'architecture')),

    # ------------------------------------------------------------------ DevOps and operations
    'devops-data': T(
        'DevOps for data: CI/CD, Docker and Terraform', 8,
        'Build, test and release data code through a pipeline, with containers and infrastructure as code.',
        g(DEVOPS, 'cicd', 'docker', 'iac', 'releases', 'testing') + g(DO4DE, 'devops-why', 'devops-cicd', 'devops-terraform'),
        ask=g(DEVOPS, 'faq'),
        prod=g(DEVOPS, 'dataops')),
    'k8s': T(
        'Containers and Kubernetes', 6,
        'Pods, deployments, jobs and CronJobs, Spark on Kubernetes and troubleshooting on EKS.',
        g(K8S, 'what', 'objects', 'deployment', 'resources', 'jobs', 'spark', 'troubleshooting'),
        prod=g(K8S, 'eks')),
    'quality': T(
        'Data quality, testing and observability', 6,
        'Quality checks and KPIs, pipeline monitoring, alerting and observability.',
        g(ARCH, 'quality', 'dq-kpis', 'observability') + g(INC, 'monitoring') + g(DEVOPS, 'observability') + g(GLUE, 'dq'),
        prod=g(SNS, 'alerts')),
    'governance': T(
        'Governance, security, privacy and lineage', 8,
        'Catalogs and metadata, classification, privacy, access control and lineage across systems.',
        g(ARCH, 'governance', 'metadata', 'classification', 'privacy', 'security', 'lineage', 'central-governance')
        + g(DL, 'governance-arch'),
        ask=g(DEQ, 'governance'),
        prod=g(DL, 'compliance') + g(ARCH, 'enterprise-lineage')),

    # ------------------------------------------------------------------ architecture and design
    'arch-patterns': T(
        'Architecture patterns', 8,
        'Lambda, kappa, medallion, lakehouse, data mesh, CDC and serving patterns, and how to choose between them.',
        g(DAP, 'choosing', 'lambda', 'kappa', 'medallion', 'platforms', 'mesh', 'cdc', 'etl', 'serving'),
        ask=g(ARCH, 'tradeoffs'),
        prod=g(DAP, 'reference'),
        check=g(DAP, 'faq')),
    'system-design': T(
        'Data engineering system design', 10,
        'A repeatable method for design rounds, with worked designs for streaming analytics and ride-hailing.',
        g(SD, 'sd-batch-stream', 'sd-framework', 'sd-reliability', 'sd-method'),
        ask=g(DEQ, 'design'),
        do=['practice/spark-cluster-sizing/'],
        prod=g(SD, 'sd-streaming-video', 'sd-ride-hailing')),
    'lakehouse-arch': T(
        'Lakehouse architecture on Databricks', 10,
        'Medallion layers, table formats, Unity Catalog design, sharing and federation, and implementing a lakehouse end to end.',
        g(DAP, 'medallion', 'platforms') + g(DL, 'lakehouse', 'build-lakehouse', 'unity-catalog') + g(ARCH, 'medallion', 'table-formats', 'impl-lakehouse')
        + g(DBXA, 'platform', 'sharing'),
        ask=g(DEQ, 'databricks', 'delta-deep'),
        prod=g(ARCH, 'project-iceberg') + g(DL, 'poc'),
        check=['practice/certification/databricks-data-engineer-associate/']),
    'arch-enterprise': T(
        'Enterprise data architecture', 12,
        'The architect role, platform styles, table formats, integration, reliability, scale, the semantic layer and MDM.',
        g(ARCH, 'role', 'platform', 'styles', 'table-formats', 'integration', 'compatibility', 'reliability',
          'scalability', 'event-driven', 'semantic', 'mdm', 'resilience'),
        ask=g(ARCH, 'faq')),
    'arch-implement': T(
        'Implementing lakes, warehouses, lakehouses and mesh', 10,
        'Step-by-step implementations, modernising legacy systems and a full retailer roadmap.',
        g(ARCH, 'impl-lake', 'impl-dwh', 'impl-lakehouse', 'impl-mesh', 'modernise', 'mistakes'),
        prod=g(ARCH, 'roadmap', 'project-iceberg')),
    'arch-interview': T(
        'Architecture interviews: design and trade-offs', 6,
        'Project walkthroughs, design questions and scenario trade-offs, answered the way architects are assessed.',
        g(DMC, 'cases-method') + g(ARCH, 'modelling-challenges', 'fact-joins'),
        ask=g(ARCH, 'project-questions', 'design-questions', 'tradeoffs'),
        prod=g(DMC, 'case-cab', 'case-streaming', 'case-hospital')),
    'tech-strategy': T(
        'Platform strategy, cost and technology choice', 6,
        'Choosing technology, cost and lifecycle, resilience and turning a strategy into a phased plan.',
        g(ARCH, 'selection', 'resilience', 'ai') + g(AWS, 'economics') + g(REV, 'cost') + g(DAP, 'choosing'),
        prod=g(ARCH, 'roadmap', 'modernise')),
    'delivery': T(
        'Leading delivery: standards, reviews and releases', 6,
        'Branching strategy, code review, release strategies, DataOps and team-wide engineering standards.',
        g(GIT, 'strategies', 'prs') + g(DEVOPS, 'releases', 'dataops') + g(AF, 'practices') + g(DBT, 'cicd'),
        ask=g(DEQ, 'roles')),
    'behavioural': T(
        'Behavioural and role-specific interviews', 4,
        'Ownership, conflict, failure and impact stories, and what each seniority level is assessed on.',
        g(DEQ, 'roles', 'behavioral'),
        ask=g(DEQ, 'behavioral')),

    # ------------------------------------------------------------------ AI
    'ml-basics': T(
        'Machine learning essentials', 8,
        'Regression, classification, evaluation, feature engineering and deploying models.',
        g(ML, 'foundations', 'regression', 'classification', 'evaluation', 'features', 'deployment')
        + g(MLE, 'ml-splits', 'ml-trees', 'ml-evaluation') + g(MATH, 'similarity', 'gradient-descent'),
        ask=g(MLE, 'ml-interview'),
        prod=g(MLE, 'ml-production')),
    'genai-basics': T(
        'How LLMs work, and prompting', 6,
        'Tokens, context and cost, prompting for data work, calling a model from Python and its failure modes.',
        g(GENAI, 'what', 'prompting', 'api') + g(GAIDE, 'ai-llm-basics', 'ai-prompting', 'ai-failures')
        + g(NLPG, 'nlp-tokenisers', 'nlp-attention', 'nlp-decoding')),
    'genai-structured': T(
        'Structured outputs, tool use and agents', 8,
        'JSON and function calling for pipelines, tools and agents, and designing agent systems that stay dependable.',
        g(GENAI, 'extraction', 'tools') + g(GAIDE, 'ai-structured', 'ai-agents', 'ai-workflows', 'ai-agent-design')
        + g(LLMG, 'llm-structured', 'llm-tools') + g(AGG, 'agents-langgraph', 'mcp-concepts', 'mcp-build', 'agents-eval'),
        ask=g(AGG, 'agents-interview'),
        prod=g(GAIDE, 'ai-workflows') + g(AGG, 'agents-production')),
    'genai-rag': T(
        'Embeddings, vector search and RAG', 10,
        'Embeddings, chunking and indexing, semantic search pipelines and retrieval-augmented generation.',
        g(GENAI, 'embeddings', 'rag') + g(GAIDE, 'ai-embeddings', 'ai-chunking', 'ai-search-pipeline', 'ai-rag')
        + g(RAGG, 'rag-chunking', 'rag-hybrid', 'rag-rerank', 'rag-eval'),
        ask=g(RAGG, 'rag-interview'),
        prod=g(GENAI, 'data-eng')),
    'genai-prod': T(
        'GenAI in production: evaluation, safety and cost', 8,
        'Evaluating outputs, guardrails, caching and cost control, and GenAI on cloud data platforms.',
        g(GENAI, 'eval', 'cost', 'platforms') + g(ARCH, 'ai') + g(LLMG, 'llm-eval', 'llm-reliability', 'llm-serving') + g(FTG, 'ft-when')
        + g(OPSG, 'ops-tracing', 'ops-eval-gate', 'ops-cost') + g(SECG, 'sec-injection', 'sec-owasp'),
        ask=g(GENAI, 'faq') + g(LLMG, 'llm-interview') + g(OPSG, 'ops-interview') + g(SECG, 'sec-interview'),
        prod=g(DBXA, 'sharing')),
}


def R(slug, title, role, desc, intro, prereqs, levels, related):
    return dict(slug=slug, title=title, role=role, desc=desc, intro=intro, prereqs=prereqs, levels=levels, related=related)


B, I, A = 'Beginner', 'Intermediate', 'Advanced'

ROADMAPS = [
    R('junior-data-engineer', 'Junior Data Engineer roadmap', 'Junior Data Engineer',
      'A free, step-by-step roadmap to your first data engineering job: SQL, Python, Git, data modelling, AWS basics, Spark and Airflow, with exercises and quizzes.',
      'Start here if you are new to data engineering or moving from analysis or software. You will learn to query, '
      'model and move data, then build your first Spark and Airflow pipelines.',
      ['Comfortable using a computer and a spreadsheet', 'No programming experience needed: the Python topic starts from the basics'],
      [(B, ['python-core', 'sql-basics', 'git-cli', 'db-fundamentals']),
       (I, ['sql-windows', 'python-de', 'dwh-modelling', 'aws-core']),
       (A, ['spark-core', 'etl-incremental', 'airflow'])],
      ['data-engineer', 'cloud-data-engineer']),
    R('data-engineer', 'Data Engineer roadmap', 'Data Engineer',
      'A free data engineer roadmap: advanced SQL, Python pipelines, dimensional modelling, Spark, Delta Lake, Airflow, dbt, streaming and system design.',
      'For engineers who can write SQL and Python and want to build and run production pipelines end to end: '
      'batch and streaming, lakehouse tables, orchestration, testing and design interviews.',
      ['SQL joins and grouping', 'Python basics', 'Or finish the Junior Data Engineer roadmap first'],
      [(B, ['sql-windows', 'python-de', 'dwh-modelling', 'git-cli']),
       (I, ['spark-core', 'etl-incremental', 'delta', 'airflow', 'dbt', 'aws-lake']),
       (A, ['spark-perf', 'streaming', 'quality', 'devops-data', 'system-design'])],
      ['junior-data-engineer', 'senior-data-engineer', 'databricks-data-engineer']),
    R('senior-data-engineer', 'Senior Data Engineer roadmap', 'Senior Data Engineer',
      'A free senior data engineer roadmap: SQL and Spark performance, streaming, production Databricks, data quality, governance, architecture patterns and system design.',
      'For data engineers moving to senior: you own performance, reliability and design decisions, and you are '
      'interviewed on trade-offs, not just syntax.',
      ['Two or more years building pipelines', 'Spark, SQL and Python in production', 'Or finish the Data Engineer roadmap first'],
      [(B, ['sql-performance', 'python-oop', 'spark-perf']),
       (I, ['streaming', 'delta', 'databricks-prod', 'quality', 'devops-data']),
       (A, ['arch-patterns', 'system-design', 'governance', 'flink', 'dsa'])],
      ['data-engineer', 'lead-data-engineer', 'data-architect']),
    R('lead-data-engineer', 'Lead Data Engineer roadmap', 'Lead Data Engineer',
      'A free lead data engineer roadmap: architecture patterns, quality and observability, engineering standards, governance, platform strategy and design interviews.',
      'For senior engineers who lead a team or a platform: setting standards, reviewing designs, planning '
      'delivery and choosing technology.',
      ['Senior-level hands-on experience', 'Or finish the Senior Data Engineer roadmap first'],
      [(B, ['arch-patterns', 'quality', 'devops-data']),
       (I, ['system-design', 'governance', 'databricks-prod', 'delivery']),
       (A, ['arch-enterprise', 'tech-strategy', 'arch-interview', 'behavioural'])],
      ['senior-data-engineer', 'data-architect', 'data-engineering-manager']),
    R('data-architect', 'Data Architect roadmap', 'Data Architect',
      'A free data architect roadmap: database and warehouse design, architecture patterns, governance, enterprise architecture, implementations, migration and architecture interviews.',
      'For engineers moving into architecture: designing platforms that last, governing them, and explaining '
      'trade-offs to engineers and leadership.',
      ['Hands-on data engineering experience', 'Data modelling basics'],
      [(B, ['db-fundamentals', 'dwh-modelling', 'arch-patterns']),
       (I, ['governance', 'quality', 'arch-enterprise', 'system-design']),
       (A, ['arch-implement', 'aws-migration', 'tech-strategy', 'arch-interview'])],
      ['lead-data-engineer', 'cloud-architect', 'databricks-architect']),
    R('data-engineering-manager', 'Data Engineering Manager roadmap', 'Data Engineering Manager',
      'A free data engineering manager roadmap: the technical depth managers need in architecture, quality, governance, delivery, platform strategy and interviews.',
      'For leads moving into management: the technical judgement to review designs, plan platforms and '
      'run delivery, plus the behavioural interview rounds.',
      ['Experience leading engineers or projects', 'Working knowledge of data pipelines'],
      [(B, ['arch-patterns', 'delivery', 'quality']),
       (I, ['system-design', 'governance', 'tech-strategy']),
       (A, ['arch-enterprise', 'aws-migration', 'behavioural'])],
      ['lead-data-engineer', 'data-architect']),
    R('aws-solutions-architect', 'AWS Solutions Architect roadmap', 'AWS Solutions Architect',
      'A free AWS solutions architect roadmap for data platforms: core services, data lakes, Redshift and EMR, event-driven design, security, resilient architectures and migration.',
      'For engineers designing on AWS: picking services, making them secure, resilient and cost-effective, '
      'and preparing for solutions architect interviews.',
      ['Basic networking and Linux', 'Some cloud or data experience helps'],
      [(B, ['aws-core', 'aws-lake']),
       (I, ['aws-warehouse', 'aws-events', 'aws-ops', 'aws-sa-design']),
       (A, ['aws-migration', 'arch-patterns', 'system-design'])],
      ['cloud-data-engineer', 'cloud-architect', 'data-architect']),
    R('cloud-architect', 'Cloud Architect roadmap', 'Cloud Architect',
      'A free cloud architect roadmap for data platforms: AWS foundations, Azure and Google Cloud equivalents, resilient design, security, IaC, governance, migration and platform strategy.',
      'For engineers and architects who design cloud data platforms: choosing services across AWS, Azure and Google Cloud, '
      'making them secure, resilient and cost-effective, and planning migrations.',
      ['Hands-on experience with at least one cloud', 'Networking and security basics', 'Or finish the Cloud Data Engineer roadmap first'],
      [(B, ['aws-core', 'multi-cloud', 'arch-patterns']),
       (I, ['aws-sa-design', 'aws-ops', 'governance', 'devops-data']),
       (A, ['aws-migration', 'arch-implement', 'system-design', 'tech-strategy'])],
      ['aws-solutions-architect', 'data-architect', 'cloud-data-engineer']),
    R('databricks-data-engineer', 'Databricks Data Engineer roadmap', 'Databricks Data Engineer',
      'A free Databricks data engineer roadmap: Spark, Delta Lake, Unity Catalog, Lakeflow pipelines, streaming, performance and production deployment with bundles.',
      'For engineers building on Databricks: from Spark and Delta basics to governed, production '
      'pipelines, with practice for the Data Engineer Associate exam.',
      ['SQL and Python basics'],
      [(B, ['sql-windows', 'python-de', 'spark-core']),
       (I, ['delta', 'databricks-platform', 'databricks-pipelines', 'spark-perf']),
       (A, ['databricks-prod', 'quality', 'governance'])],
      ['data-engineer', 'senior-data-engineer', 'databricks-architect']),
    R('databricks-architect', 'Databricks Architect roadmap', 'Databricks Architect',
      'A free Databricks architect roadmap: lakehouse design, Delta Lake, Unity Catalog governance, Lakeflow pipelines, performance, production deployment and platform strategy.',
      'For senior engineers designing Databricks platforms: lakehouse layers, governance with Unity Catalog, '
      'performance and cost at scale, and production standards for many teams.',
      ['Hands-on Spark and Databricks experience', 'Or finish the Databricks Data Engineer roadmap first'],
      [(B, ['databricks-platform', 'delta', 'arch-patterns']),
       (I, ['lakehouse-arch', 'databricks-pipelines', 'spark-perf', 'governance']),
       (A, ['databricks-prod', 'quality', 'system-design', 'tech-strategy'])],
      ['databricks-data-engineer', 'data-architect', 'cloud-architect']),
    R('cloud-data-engineer', 'Cloud Data Engineer roadmap', 'Cloud Data Engineer',
      'A free cloud data engineer roadmap: AWS foundations, S3 data lakes, Glue, Athena, Redshift, EMR, event-driven pipelines, Azure and GCP equivalents, DevOps and Kubernetes.',
      'For data engineers working on cloud platforms: building lakes and warehouses on AWS, mapping them to '
      'Azure and Google Cloud, and running them with CI/CD and infrastructure as code.',
      ['SQL and Python basics', 'Or finish the Junior Data Engineer roadmap first'],
      [(B, ['aws-core', 'python-de', 'sql-windows']),
       (I, ['aws-lake', 'aws-warehouse', 'aws-events', 'multi-cloud']),
       (A, ['aws-ops', 'devops-data', 'k8s', 'aws-migration'])],
      ['aws-solutions-architect', 'data-engineer']),
    R('generative-ai-engineer', 'Generative AI Engineer roadmap', 'Generative AI Engineer',
      'A free generative AI engineer roadmap: Python, LLM fundamentals, prompting, structured outputs, agents, embeddings, RAG, evaluation and running GenAI in production.',
      'For engineers building LLM features and pipelines: from calling a model to retrieval, agents, '
      'evaluation and cost control, without paid courses.',
      ['Python basics', 'Comfortable calling an HTTP API'],
      [(B, ['python-core', 'python-de', 'genai-basics']),
       (I, ['genai-structured', 'genai-rag', 'ml-basics']),
       (A, ['genai-prod', 'system-design', 'devops-data'])],
      ['data-engineer', 'cloud-data-engineer']),
]
