"""Resource registry for the FAANG preparation hub: one entry per existing resource, reused by every collection, roadmap and path.

Entries are discovered from the built DSA and System Design pages (problems, chapters, case studies) and from the SQL and Python
practice folders, plus a hand-listed set of guide sections. Every entry points at an existing page and anchor; the build stops if a
collection names an id that is not here, and tools/check_links.py checks every address and anchor after the build.
"""
import html, os, re

LEVEL_MIN = {'Easy': 15, 'Medium': 25, 'Hard': 40}          # suggested time box per problem (a guide, not a measurement)
REG = {}


def add(rid, title, url, *, kind, topic, level='', minutes=0, roles=(), status='live', extra=None):
    assert rid not in REG, f'duplicate registry id {rid}'
    REG[rid] = dict(id=rid, title=title, url=url, kind=kind, topic=topic, level=level, minutes=minutes, roles=set(roles),
                    status=status, **(extra or {}))


def g(file, anchor=''):
    """Address of a guide page section, as the site writes it (spaces encoded)."""
    return file.replace(' ', '%20') + (f'#{anchor}' if anchor else '')


def _read(root, rel):
    p = os.path.join(root, rel)
    return open(p, encoding='utf-8').read() if os.path.exists(p) else ''


def _h1(page):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
    return html.unescape(re.sub(r'<[^>]+>', ' ', m.group(1))).split('  ')[0].strip() if m else ''


# ---------------------------------------------------------------- hand-listed guide sections (title, file, anchor, topic)
GUIDE_SECTIONS = [
    # DSA guide (one page)
    ('dsag:intro', 'What data engineering interviews expect', 'DSA for Data Engineers Reference.html', 'dsa-intro', 'DSA'),
    ('dsag:complexity', 'Time and space complexity', 'DSA for Data Engineers Reference.html', 'dsa-complexity', 'DSA'),
    ('dsag:arrays', 'Arrays', 'DSA for Data Engineers Reference.html', 'dsa-arrays', 'DSA'),
    ('dsag:strings', 'Strings', 'DSA for Data Engineers Reference.html', 'dsa-strings', 'DSA'),
    ('dsag:binary-search', 'Binary search', 'DSA for Data Engineers Reference.html', 'dsa-binary-search', 'DSA'),
    ('dsag:recursion', 'Recursion', 'DSA for Data Engineers Reference.html', 'dsa-recursion', 'DSA'),
    ('dsag:backtracking', 'Backtracking', 'DSA for Data Engineers Reference.html', 'dsa-backtracking', 'DSA'),
    ('dsag:sorting', 'Sorting', 'DSA for Data Engineers Reference.html', 'dsa-sorting', 'DSA'),
    ('dsag:two-pointers', 'Two pointers', 'DSA for Data Engineers Reference.html', 'dsa-two-pointers', 'DSA'),
    ('dsag:hashing', 'Hashing', 'DSA for Data Engineers Reference.html', 'dsa-hashing', 'DSA'),
    ('dsag:stacks-queues', 'Stacks and queues', 'DSA for Data Engineers Reference.html', 'dsa-stacks-queues', 'DSA'),
    ('dsag:linked-lists', 'Linked lists', 'DSA for Data Engineers Reference.html', 'dsa-linked-lists', 'DSA'),
    ('dsag:trees', 'Binary trees', 'DSA for Data Engineers Reference.html', 'dsa-trees', 'DSA'),
    ('dsag:dp', 'Dynamic programming', 'DSA for Data Engineers Reference.html', 'dsa-dp', 'DSA'),
    ('dsag:graphs', 'Graphs', 'DSA for Data Engineers Reference.html', 'dsa-graphs', 'DSA'),
    # SQL
    ('sqli:joins', 'SQL interview: joins', 'SQL Interview Questions Reference.html', 'joins', 'SQL'),
    ('sqli:hierarchies', 'SQL interview: self-joins and hierarchies', 'SQL Interview Questions Reference.html', 'hierarchies', 'SQL'),
    ('sqli:nulls', 'SQL interview: NULL traps', 'SQL Interview Questions Reference.html', 'nulls', 'SQL'),
    ('sqli:aggregation', 'SQL interview: aggregation and GROUP BY', 'SQL Interview Questions Reference.html', 'aggregation', 'SQL'),
    ('sqli:windows', 'SQL interview: window functions', 'SQL Interview Questions Reference.html', 'windows', 'SQL'),
    ('sqli:subqueries', 'SQL interview: subqueries and CTEs', 'SQL Interview Questions Reference.html', 'subqueries', 'SQL'),
    ('sqli:types', 'SQL interview: dates, types and strings', 'SQL Interview Questions Reference.html', 'types', 'SQL'),
    ('sqli:ordering', 'SQL interview: ordering, pagination and set operations', 'SQL Interview Questions Reference.html', 'ordering', 'SQL'),
    ('sqli:dml', 'SQL interview: UPDATE, DELETE and MERGE', 'SQL Interview Questions Reference.html', 'dml', 'SQL'),
    ('sqli:performance', 'SQL interview: performance and query plans', 'SQL Interview Questions Reference.html', 'performance', 'SQL'),
    ('sqli:puzzles', 'SQL interview: classic puzzles', 'SQL Interview Questions Reference.html', 'puzzles', 'SQL'),
    ('asql:select', 'How SQL really runs', 'Advanced SQL Reference.html', 'sql-select', 'SQL'),
    ('asql:joins', 'Advanced SQL: joins', 'Advanced SQL Reference.html', 'sql-joins', 'SQL'),
    ('asql:grouping', 'Advanced SQL: sorting and grouping', 'Advanced SQL Reference.html', 'sql-grouping', 'SQL'),
    ('asql:aggregation', 'Advanced SQL: aggregation', 'Advanced SQL Reference.html', 'sql-aggregation', 'SQL'),
    ('asql:ctes', 'Advanced SQL: common table expressions', 'Advanced SQL Reference.html', 'sql-ctes', 'SQL'),
    ('asql:subqueries', 'Advanced SQL: subqueries', 'Advanced SQL Reference.html', 'sql-subqueries', 'SQL'),
    ('asql:windows', 'Advanced SQL: window functions', 'Advanced SQL Reference.html', 'sql-windows', 'SQL'),
    ('asql:recursive', 'Advanced SQL: recursive CTEs', 'Advanced SQL Reference.html', 'sql-recursive', 'SQL'),
    ('asql:performance', 'Writing fast SQL', 'Advanced SQL Reference.html', 'sql-performance', 'SQL'),
    ('dwh:scd', 'Slowly changing dimensions', 'Data Warehouse Reference.html', 'scd', 'Data modelling'),
    ('dwh:scd2-spark', 'SCD Type 2 with Spark', 'Data Warehouse Reference.html', 'scd2-spark', 'Data modelling'),
    ('dwh:schema', 'Star and snowflake schemas', 'Data Warehouse Reference.html', 'schema', 'Data modelling'),
    ('dwh:modelling-faq', 'Modelling interview questions', 'Data Warehouse Reference.html', 'modelling-faq', 'Data modelling'),
    ('dm:faq', 'Data modelling interview questions', 'Data Modelling Reference.html', 'faq', 'Data modelling'),
    ('dmc:method', 'How to approach a modelling case study', 'Data Modelling Case Studies Reference.html', 'cases-method', 'Data modelling'),
    ('dmc:ecommerce', 'Modelling case: e-commerce platform', 'Data Modelling Case Studies Reference.html', 'case-ecommerce', 'Data modelling'),
    ('dmc:streaming', 'Modelling case: video streaming service', 'Data Modelling Case Studies Reference.html', 'case-streaming', 'Data modelling'),
    ('dmc:cab', 'Modelling case: cab booking platform', 'Data Modelling Case Studies Reference.html', 'case-cab', 'Data modelling'),
    ('dmc:banking', 'Modelling case: banking system', 'Data Modelling Case Studies Reference.html', 'case-banking', 'Data modelling'),
    # Python
    ('pyr:data-structures', 'Python data structures', 'Python Reference.html', 'data-structures', 'Python'),
    ('pyr:functions', 'Functions and comprehensions', 'Python Reference.html', 'functions', 'Python'),
    ('pyr:oop-faq', 'Python OOP interview questions', 'Python Reference.html', 'oop-faq', 'Python'),
    ('pyr:advanced', 'Decorators, generators and context managers', 'Python Reference.html', 'advanced', 'Python'),
    # DE interview questions
    ('deq:spark', 'Interview: Spark and Databricks', 'DE Interview Questions Reference.html', 'spark', 'Spark'),
    ('deq:streaming', 'Interview: Kafka and Kinesis', 'DE Interview Questions Reference.html', 'streaming', 'Streaming'),
    ('deq:aws', 'Interview: AWS and data lakes', 'DE Interview Questions Reference.html', 'aws', 'AWS'),
    ('deq:modeling', 'Interview: data modelling and warehousing', 'DE Interview Questions Reference.html', 'modeling', 'Data modelling'),
    ('deq:pipelines', 'Interview: pipelines, incremental load and orchestration', 'DE Interview Questions Reference.html', 'pipelines', 'Pipelines'),
    ('deq:governance', 'Interview: governance and compliance', 'DE Interview Questions Reference.html', 'governance', 'Governance'),
    ('deq:design', 'Interview: scenario and system design', 'DE Interview Questions Reference.html', 'design', 'System design'),
    ('deq:roles', 'Role-specific preparation', 'DE Interview Questions Reference.html', 'roles', 'Interview'),
    ('deq:behavioral', 'Behavioural questions (short set)', 'DE Interview Questions Reference.html', 'behavioral', 'Behavioural'),
    # Streaming, architecture, cloud
    ('sk:kafka-internals', 'Kafka internals: storage and replication', 'Streaming Kafka Kinesis Reference.html', 'kafka-internals', 'Kafka'),
    ('sk:kafka-semantics', 'Kafka delivery semantics', 'Streaming Kafka Kinesis Reference.html', 'kafka-semantics', 'Kafka'),
    ('sk:kafka-partitioning', 'Kafka partitioning and scaling', 'Streaming Kafka Kinesis Reference.html', 'kafka-partitioning', 'Kafka'),
    ('sk:kinesis', 'Amazon Kinesis and Firehose', 'Streaming Kafka Kinesis Reference.html', 'kinesis', 'Kinesis'),
    ('sk:compare', 'Kinesis versus Kafka', 'Streaming Kafka Kinesis Reference.html', 'compare', 'Streaming'),
    ('sk:watermarks', 'Watermarks in Flink and Spark', 'Streaming Kafka Kinesis Reference.html', 'watermarks', 'Streaming'),
    ('sa:choose', 'How to choose a streaming technology', 'Streaming Architecture Reference.html', 'choose', 'Streaming'),
    ('sa:guarantees', 'Checkpoints and exactly-once compared', 'Streaming Architecture Reference.html', 'compare-guarantees', 'Streaming'),
    ('sa:project-bank', 'Streaming project: real-time banking transactions', 'Streaming Architecture Reference.html', 'project-bank', 'Streaming'),
    ('sa:project-fraud','Streaming project: real-time fraud detection', 'Streaming Architecture Reference.html', 'project-fraud', 'Streaming'),
    ('sa:project-cdc', 'Streaming project: database CDC', 'Streaming Architecture Reference.html', 'project-cdc', 'Streaming'),
    ('sa:project-iot', 'Streaming project: IoT streaming platform', 'Streaming Architecture Reference.html', 'project-iot', 'Streaming'),
    ('sa:project-aws', 'Streaming project: AWS-native real-time analytics', 'Streaming Architecture Reference.html', 'project-aws', 'Streaming'),
    ('sa:capacity', 'Streaming capacity planning', 'Streaming Architecture Reference.html', 'capacity', 'Streaming'),
    ('si:quick-revision', 'Streaming quick revision', 'Streaming Interview Reference.html', 'quick-revision', 'Streaming'),
    ('si:senior', 'Streaming interview: senior data engineer', 'Streaming Interview Reference.html', 'interview-senior', 'Streaming'),
    ('si:architect', 'Streaming interview: data architect', 'Streaming Interview Reference.html', 'interview-architect', 'Streaming'),
    ('st:find', 'Streaming incidents: find your scenario', 'Streaming Troubleshooting Reference.html', 'find-scenario', 'Troubleshooting'),
    ('desd:video', 'Design: video streaming analytics', 'Data Engineering System Design Reference.html', 'sd-streaming-video', 'System design'),
    ('desd:ride', 'Design: ride-hailing real-time platform', 'Data Engineering System Design Reference.html', 'sd-ride-hailing', 'System design'),
    ('desd:method', 'A method for data system design interviews', 'Data Engineering System Design Reference.html', 'sd-method', 'System design'),
    ('dap:choosing', 'Choosing an architecture pattern', 'Data Architecture Patterns Reference.html', 'choosing', 'Architecture'),
    ('dap:medallion', 'Medallion architecture', 'Data Architecture Patterns Reference.html', 'medallion', 'Architecture'),
    ('dap:platforms', 'Warehouse, lake and lakehouse', 'Data Architecture Patterns Reference.html', 'platforms', 'Architecture'),
    ('dap:mesh', 'Data mesh and data fabric', 'Data Architecture Patterns Reference.html', 'mesh', 'Architecture'),
    ('dap:faq', 'Architecture patterns interview questions', 'Data Architecture Patterns Reference.html', 'faq', 'Architecture'),
    ('da:governance', 'Data governance', 'Data Architect Reference.html', 'governance', 'Governance'),
    ('da:lineage', 'Data lineage', 'Data Architect Reference.html', 'lineage', 'Governance'),
    ('da:enterprise-lineage', 'Building enterprise lineage', 'Data Architect Reference.html', 'enterprise-lineage', 'Governance'),
    ('da:quality', 'Data quality', 'Data Architect Reference.html', 'quality', 'Data quality'),
    ('da:security', 'Data security', 'Data Architect Reference.html', 'security', 'Security'),
    ('da:privacy', 'Data privacy', 'Data Architect Reference.html', 'privacy', 'Security'),
    ('da:selection', 'Choosing technology', 'Data Architect Reference.html', 'selection', 'Architecture'),
    ('da:impl-lakehouse', 'Implementing a lakehouse', 'Data Architect Reference.html', 'impl-lakehouse', 'Architecture'),
    ('da:impl-mesh', 'Implementing a data mesh', 'Data Architect Reference.html', 'impl-mesh', 'Architecture'),
    ('da:modernise', 'Modernising legacy systems', 'Data Architect Reference.html', 'modernise', 'Architecture'),
    ('da:mdm', 'Master data management', 'Data Architect Reference.html', 'mdm', 'Architecture'),
    ('da:design-questions', 'Architecture design interview questions', 'Data Architect Reference.html', 'design-questions', 'Architecture'),
    ('da:tradeoffs', 'Scenario-based trade-off questions', 'Data Architect Reference.html', 'tradeoffs', 'Architecture'),
    ('da:project-questions', 'Project walkthrough questions', 'Data Architect Reference.html', 'project-questions', 'Architecture'),
    ('da:mistakes', 'Common architecture mistakes', 'Data Architect Reference.html', 'mistakes', 'Architecture'),
    ('inc:cdc', 'Change data capture', 'Incremental Load Reference.html', 'cdc', 'Pipelines'),
    ('inc:merge', 'Merge and upsert', 'Incremental Load Reference.html', 'merge', 'Pipelines'),
    ('inc:backfill', 'Backfill and reprocessing', 'Incremental Load Reference.html', 'backfill', 'Pipelines'),
    ('inc:semantics', 'Delivery semantics and idempotency', 'Incremental Load Reference.html', 'semantics', 'Pipelines'),
    ('aws:waf', 'AWS Well-Architected Framework', 'AWS Reference.html', 'waf', 'AWS'),
    ('aws:de-services', 'AWS services for data engineering', 'AWS Reference.html', 'de-services', 'AWS'),
    ('aws:economics', 'Cloud economics', 'AWS Reference.html', 'economics', 'AWS'),
    ('awsm:interview', 'AWS migration case: interview-ready summary', 'AWS Migration Use Case 1 Reference.html', 'interview', 'AWS'),
    ('awsm:dr', 'AWS migration case: disaster recovery', 'AWS Migration Use Case 1 Reference.html', 'dr', 'AWS'),
    ('awsm:cutover', 'AWS migration case: cutover and rollback', 'AWS Migration Use Case 1 Reference.html', 'cutover', 'AWS'),
    ('genai:rag', 'RAG for data engineers', 'GenAI for Data Engineers Reference.html', 'ai-rag', 'GenAI'),
    ('genai:embeddings', 'Embeddings and vector databases', 'GenAI for Data Engineers Reference.html', 'ai-embeddings', 'GenAI'),
    ('genai:agents', 'Tool use and function calling', 'GenAI for Data Engineers Reference.html', 'ai-agents', 'GenAI'),
    ('genai:agent-design', 'Designing simple, dependable agents', 'GenAI for Data Engineers Reference.html', 'ai-agent-design', 'GenAI'),
    ('genai:failures', 'LLM failure modes', 'GenAI for Data Engineers Reference.html', 'ai-failures', 'GenAI'),
    ('mle:compare', 'ML algorithm comparison and model selection', 'Machine Learning Engineering Reference.html', 'ml-compare', 'ML'),
    ('nlp:attention', 'Self-attention, explained and implemented', 'NLP and Transformers Reference.html', 'nlp-attention', 'ML'),
    ('dl:troubleshooting', 'Troubleshooting neural network training', 'Deep Learning Reference.html', 'dl-troubleshooting', 'ML'),
    ('llm:structured', 'Structured outputs and validation, measured', 'LLM Engineering Reference.html', 'llm-structured', 'GenAI'),
    ('rag:eval', 'Evaluating RAG: retrieval metrics and answer checks', 'Vector Search and RAG Reference.html', 'rag-eval', 'GenAI'),
    ('ft:lora', 'Fine-tuning with LoRA, before and after', 'Fine-Tuning LLMs Reference.html', 'ft-train', 'GenAI'),
    ('ag:mcp', 'Building an MCP server and client', 'Agentic AI and MCP Reference.html', 'mcp-build', 'GenAI'),
    ('ops:gate', 'Evaluation gates in CI', 'MLOps and LLMOps Reference.html', 'ops-eval-gate', 'GenAI'),
    ('sec:injection', 'Prompt injection, measured', 'AI Security and Governance Reference.html', 'sec-injection', 'GenAI'),
    ('mle:production', 'Production ML: serving, drift and retraining', 'Machine Learning Engineering Reference.html', 'ml-production', 'ML'),
]

# site pages (title, path, topic)
SITE_PAGES = [
    ('page:dsa-hub', 'DSA for Data Engineers (hub)', 'dsa/', 'DSA'),
    ('page:dsa-faang', 'DSA track: FAANG coding', 'dsa/faang-coding/', 'DSA'),
    ('page:dsa-classical', 'DSA track: classical algorithms', 'dsa/classical/', 'DSA'),
    ('page:dsa-distributed', 'DSA track: distributed algorithms', 'dsa/distributed/', 'DSA'),
    ('page:dsa-internals', 'DSA track: platform internals', 'dsa/platform-internals/', 'DSA'),
    ('page:sd-hub', 'System Design (hub)', 'System%20Design%20Reference.html', 'System design'),
    ('page:sql-bank', 'SQL question bank', 'questions/sql/', 'SQL'),
    ('page:sql-playground', 'SQL playground', 'practice/sql-exercises/', 'SQL'),
    ('page:sql-quiz', 'SQL quiz', 'quizzes/sql/', 'SQL'),
    ('page:py-practice', 'Python practice home', 'practice/python/', 'Python'),
    ('page:py-exercises', 'Python exercises (run in the browser)', 'practice/python/exercises/', 'Python'),
    ('page:py-interview', 'Python interview questions by role', 'python/interview/', 'Python'),
    ('page:py-cheats', 'Python cheat sheets', 'python/cheat-sheets/', 'Python'),
    ('page:py-collections', 'Python collections module', 'python/collections/', 'Python'),
    ('page:py-dsa', 'Python for DSA', 'python/dsa/', 'Python'),
    ('page:py-concurrency', 'Python concurrency', 'python/concurrency/', 'Python'),
    ('page:py-quiz', 'Python quiz', 'quizzes/python/', 'Python'),
    ('page:pyspark-quiz', 'PySpark quiz', 'quizzes/pyspark/', 'PySpark'),
    ('page:spark-interview', 'Spark interview questions', 'spark/interview/', 'Spark'),
    ('page:spark-cheats', 'Spark cheat sheets', 'spark/cheat-sheets/', 'Spark'),
    ('page:spark-shuffle', 'Spark internals: shuffle', 'spark/internals/shuffle/', 'Spark'),
    ('page:spark-execution', 'Spark internals: job execution', 'spark/internals/job-execution/', 'Spark'),
    ('page:spark-memory', 'Spark internals: memory', 'spark/internals/memory/', 'Spark'),
    ('page:spark-catalyst', 'Spark internals: Catalyst and Tungsten', 'spark/internals/catalyst-tungsten/', 'Spark'),
    ('page:spark-skew', 'Spark performance: skew and AQE', 'spark/performance/skew-aqe/', 'Spark'),
    ('page:spark-joins', 'Spark performance: joins', 'spark/performance/joins/', 'Spark'),
    ('page:spark-sizing', 'Spark cluster sizing', 'spark/cluster-sizing/', 'Spark'),
    ('page:spark-ui', 'Troubleshooting with the Spark UI', 'spark/troubleshooting/spark-ui/', 'Spark'),
    ('page:spark-windows', 'PySpark window functions', 'spark/pyspark-api/windows/', 'PySpark'),
    ('page:spark-practice-adv', 'PySpark practice: advanced', 'spark/practice/advanced/', 'PySpark'),
    ('page:spark-practice-prod', 'PySpark practice: production', 'spark/practice/production/', 'PySpark'),
    ('page:spark-tune-1tb', 'Spark project: tune a 1 TB job', 'spark/projects/tune-1tb/', 'Spark'),
    ('page:spark-c360', 'Spark project: customer 360', 'spark/projects/customer-360/', 'Spark'),
    ('page:spark-metadata-etl', 'Spark project: metadata-driven ETL', 'spark/projects/metadata-etl/', 'Spark'),
    ('page:spark-dq', 'Spark project: data quality framework', 'spark/projects/data-quality/', 'Spark'),
    ('page:spark-recon', 'Spark project: reconciliation', 'spark/projects/reconciliation/', 'Spark'),
    ('page:spark-cdc', 'Spark project: CDC incremental load', 'spark/projects/cdc-incremental/', 'Spark'),
    ('page:dbx-interview', 'Databricks interview questions', 'databricks/interview/', 'Databricks'),
    ('page:dbx-cheats', 'Databricks cheat sheets', 'databricks/cheat-sheets/', 'Databricks'),
    ('page:dbx-architecture', 'Databricks architecture', 'databricks/architecture/', 'Databricks'),
    ('page:dbx-uc', 'Unity Catalog', 'databricks/unity-catalog/', 'Databricks'),
    ('page:challenges', 'Production challenges archive', 'challenges/#archive', 'Troubleshooting'),
    ('page:mixed-quiz', 'Mixed technical quiz (timed mode)', 'quizzes/mixed/', 'Quiz'),
    ('page:weekly', 'Weekly challenge: 20 harder questions, timed', 'quizzes/mixed/#weekly', 'Quiz'),
    ('page:arch-quiz', 'Data architecture quiz', 'quizzes/data-architecture/', 'Quiz'),
    ('page:aws-quiz', 'AWS quiz', 'quizzes/aws/', 'Quiz'),
    ('page:kafka-quiz', 'Kafka quiz', 'quizzes/kafka/', 'Quiz'),
    ('page:certs', 'Certification centre', 'certifications/', 'Certification'),
    ('page:aws-saa', 'AWS Solutions Architect Associate course', 'certifications/aws-solutions-architect-associate/', 'Certification'),
    ('page:dbx-dep', 'Databricks Data Engineer Professional course', 'certifications/databricks-data-engineer-professional/', 'Certification'),
    ('page:interview-hub', 'Interview prep by category', 'interview-prep.html', 'Interview'),
    ('page:my-learning', 'My learning dashboard', 'my-learning.html', 'Progress'),
    ('page:rm-de', 'Roadmap: Data Engineer', 'roadmaps/data-engineer/', 'Roadmap'),
    ('page:rm-sde', 'Roadmap: Senior Data Engineer', 'roadmaps/senior-data-engineer/', 'Roadmap'),
    ('page:rm-da', 'Roadmap: Data Architect', 'roadmaps/data-architect/', 'Roadmap'),
    ('page:rm-dem', 'Roadmap: Data Engineering Manager', 'roadmaps/data-engineering-manager/', 'Roadmap'),
    ('page:rm-genai', 'Roadmap: Generative AI Engineer', 'roadmaps/generative-ai-engineer/', 'Roadmap'),
    ('page:genai-mc', 'GenAI & Applied AI Engineering Masterclass', 'genai-engineering/', 'GenAI'),
]


# sections of the FAANG hub itself (written by build_faang.py; check_links verifies the anchors)
FAANG_SECTIONS = [
    ('fg:star', 'The STAR method', 'faang-interview-preparation/behavioral/#star'),
    ('fg:stories', 'Build your story bank', 'faang-interview-preparation/behavioral/#stories'),
    ('fg:bq', 'Behavioural question bank', 'faang-interview-preparation/behavioral/#questions'),
    ('fg:lp', 'Amazon Leadership Principles', 'faang-interview-preparation/behavioral/#amazon-lps'),
    ('fg:senior', 'Senior, staff and principal topics', 'faang-interview-preparation/leadership/#topics'),
    ('fg:scenarios', 'Staff and principal scenarios', 'faang-interview-preparation/leadership/#scenarios'),
    ('fg:companies', 'Company-wise preparation', 'faang-interview-preparation/companies/'),
    ('fg:roles', 'Role-based preparation', 'faang-interview-preparation/roles/'),
    ('fg:mocks', 'Mock interview plans', 'faang-interview-preparation/mock-interviews/'),
    ('fg:readiness', 'Readiness self-assessment', 'faang-interview-preparation/revision/#readiness'),
    ('fg:revision', 'Quick revision hub', 'faang-interview-preparation/revision/'),
    ('fg:essentials', 'FAANG Essentials coding collection', 'faang-interview-preparation/coding/#essentials'),
    ('fg:sql', 'SQL interview path', 'faang-interview-preparation/sql-python/#sql-beginner'),
]


def build(root, sd_tracks, sd_track_url):
    """Fill REG from the built site. Returns REG."""
    REG.clear()
    for rid, title, u in FAANG_SECTIONS:
        add(rid, title, u, kind='page', topic='FAANG preparation')
    for rid, title, file, anchor, topic in GUIDE_SECTIONS:
        add(rid, title, g(file, anchor), kind='guide', topic=topic)
    for rid, title, path, topic in SITE_PAGES:
        add(rid, title, path, kind='page', topic=topic)

    # DSA: chapters and problems, read from the built DSA track pages
    for track in ('classical', 'distributed', 'faang-coding', 'platform-internals'):
        page = _read(root, f'dsa/{track}/index.html')
        assert page, f'dsa/{track}/ must be built before the FAANG hub'
        for cid, title in re.findall(r'<section class="py-topic" id="([^"]+)"><div class="py-thead"><h2>\d+\. ([^<]+)</h2>', page):
            kind = 'mock' if cid.startswith('mock-') else 'chapter'
            add(f'dsa:{cid}', html.unescape(title), f'dsa/{track}/#{cid}', kind=kind, topic='DSA')
        for pid, title, level, pattern in re.findall(
                r'<div class="dsa-prob" id="([^"]+)"><h3>[A-Z0-9-]+\. ([^<]+)</h3><div class="dsa-pmeta"><span class="lvl[^"]*">([^<]+)</span><span class="py-chip">([^<]+)</span>', page):
            add(f'p:{pid}', html.unescape(title), f'dsa/{track}/#{pid}', kind='problem', topic='DSA', level=level,
                minutes=LEVEL_MIN[level], extra=dict(pattern=html.unescape(pattern), code=pid.upper()))

    # System Design: chapters, case studies, LLD problems, questions, scenarios, mocks, exercises
    for t in sd_tracks:
        base = sd_track_url(t)
        for c in t['chapters']:
            kind = 'case' if c['id'].startswith('sd-case-') else 'chapter'
            add(f'sd:{c["id"]}', c['title'].replace('Case Study: ', ''), f'{base}#{c["id"]}', kind=kind, topic='System design',
                level=c['level'])
            for cls, kind2, pre in (('sd-lld', 'lld', 'LLD'), ('sp-inc sd-iq', 'question', 'Q'), ('sp-inc sd-inc', 'scenario', 'T'),
                                    ('sp-inc sd-mock', 'mock', 'M'), ('sd-ex', 'exercise', 'C')):
                for oid, title in re.findall(r'<(?:div|details) class="' + cls + r'" id="([^"]+)"[^>]*>(?:<summary>)?<(?:h3|strong)>[A-Z]*-?\d+\. (.*?)</(?:h3|strong)>', c['html']):
                    add(f'sd:{oid}', html.unescape(re.sub(r'<[^>]+>', '', title)), f'{base}#{oid}', kind=kind2, topic='System design')

    # SQL question bank, SQL playground and Python exercises: one page each
    for folder, kind, topic, pre in (('questions/sql', 'question', 'SQL', 'sqlq'), ('practice/sql-exercises', 'exercise', 'SQL', 'sqlx'),
                                     ('practice/python/exercises', 'exercise', 'Python', 'pyx')):
        for slug in sorted(os.listdir(os.path.join(root, folder))):
            page = _read(root, f'{folder}/{slug}/index.html')
            if page:
                add(f'{pre}:{slug}', _h1(page) or slug.replace('-', ' '), f'{folder}/{slug}/', kind=kind, topic=topic)
    return REG


def get(rid):
    assert rid in REG, f'FAANG hub: unknown resource id {rid!r}'
    return REG[rid]


def link(rid, label=None):
    r = get(rid)
    return f'[{label or r["title"]}]({r["url"]})'
