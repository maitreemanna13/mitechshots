"""Which lesson a quiz question links to: one table for the whole site.

quizbank.public() asks resolve() for three links per question:
- art: "Read detailed explanation", the lesson that explains the answer;
- rev: "Revise this concept", the wider topic (for AWS: the exam task the question tests);
- sim: "Practice similar questions" when a page exists for it (AWS: the service quiz); otherwise the quiz page runs
  a short practice quiz on the same topic (route #similar-<question id>).

A question keeps the specific section its author gave it. The rules below fill in questions that have no link, or only
a whole-guide link without a section. tools/check_links.py checks every address in the quiz banks, anchors included.
"""
import os, re

AWS = None          # build_awscert.Site, set by build_site before the quiz bank is built (service guide addresses)
DBX = None          # build_dbxcert.Site, the same for the Databricks course questions (feature guide addresses)

# (techs or None for any, pattern on question + options + code, address, title). First match wins.
RULES = [
    (None, r'expectation.{0,200}(metric|monitor|event log|count)|(metric|monitor|event log).{0,200}expectation',
     'databricks/lakeflow/#event-log', 'Lakeflow: the pipeline event log'),
    (None, r'\bexpectations?\b|ON VIOLATION', 'databricks/lakeflow/#expectations', 'Lakeflow: expectations'),
    (None, r'auto ?loader|cloudFiles', 'databricks/ingestion/auto-loader/', 'Auto Loader'),
    (None, r'\bSCD ?(type ?)?2\b|slowly changing dimension', 'databricks-advanced/cdc/scd/#scd2', 'SCD Type 2: implementation'),
    (None, r'AUTO CDC|APPLY CHANGES|change data capture|\bCDC\b', 'databricks-advanced/cdc/scd/#scd-types', 'CDC and slowly changing dimensions'),
    ({'pyspark', 'databricks', 'data-architecture'}, r'\bskew', 'spark/performance/skew-aqe/', 'Data skew and Adaptive Query Execution'),
    ({'pyspark', 'databricks'}, r'\bAQE\b|adaptive query', 'spark/performance/skew-aqe/#aqe', 'Adaptive Query Execution'),
    ({'sql'}, r'window function|ROW_NUMBER|\bRANK\s*\(|DENSE_RANK|\bLAG\s*\(|\bLEAD\s*\(|OVER\s*\(', 'SQL%20Interview%20Questions%20Reference.html#windows', 'SQL window functions'),
    ({'pyspark', 'databricks'}, r'Window\.partitionBy|window function|row_number|\blag\(|\blead\(', 'spark/pyspark-api/windows/', 'PySpark window functions'),
    ({'aws'}, r'(S3|bucket).{0,160}(encrypt|SSE-|KMS)|(encrypt|SSE-|KMS).{0,160}(S3|bucket)', 'AWS%20S3%20Reference.html#security', 'Amazon S3: security and encryption'),
    ({'databricks'}, r'liquid clustering|CLUSTER BY', 'Spark%20Databricks%20Reference.html#liquid-clustering', 'Liquid clustering'),
    ({'databricks'}, r'\bVACUUM\b|\bOPTIMIZE\b|predictive optimi', 'databricks/in-depth/table-maintenance/', 'Table maintenance: OPTIMIZE and VACUUM'),
    ({'databricks'}, r'COPY INTO', 'databricks/ingestion/#copy-into', 'COPY INTO'),
    ({'databricks'}, r'Unity Catalog|\bGRANT\b|row filter|column mask', 'databricks/unity-catalog/', 'Unity Catalog'),
    ({'databricks'}, r'asset bundle|\bbundles?\b|databricks\.yml', 'databricks/workflows/', 'Lakeflow Jobs and bundles'),
]
EXAM = {'AWS Solutions Architect Associate': 'certifications/aws-solutions-architect-associate/',
        'AWS Solutions Architect Professional': 'certifications/aws-solutions-architect-professional/',
        'Databricks Data Engineer Associate': 'certifications/databricks-data-engineer-associate/',
        'Databricks Data Engineer Professional': 'certifications/databricks-data-engineer-professional/'}
# course homes that keep an older checklist numbering: revise on the Learn by Domain page (one section per domain, #d1) instead
BY_DOMAIN = {'Databricks Data Engineer Associate', 'Databricks Data Engineer Professional'}
# the wider topic for "Revise this concept" when a question has no exam task
TECH_HOME = {'python': ('Python%20Reference.html', 'Python guide'), 'sql': ('SQL%20Interview%20Questions%20Reference.html', 'SQL guide'),
             'pyspark': ('Apache%20Spark%20Reference.html', 'Apache Spark guide'), 'databricks': ('Spark%20Databricks%20Reference.html', 'Databricks & Delta Lake guide'),
             'kafka': ('Streaming%20Kafka%20Kinesis%20Reference.html', 'Kafka and Kinesis guide'), 'airflow': ('Apache%20Airflow%20Reference.html', 'Airflow guide'),
             'data-architecture': ('Data%20Architect%20Reference.html', 'Data architecture guide'), 'generative-ai': ('Generative%20AI%20Reference.html', 'Generative AI guide'),
             'aws': ('AWS%20Reference.html', 'AWS guide')}


def _text(q):
    return ' '.join([q.get('q') or '', ' '.join(map(str, q.get('options') or [])), q.get('code') or ''])


def _generic(art):
    """no link, or a link to a whole guide without a section"""
    return not art or ('#' not in art['u'] and art['u'].endswith('.html'))


def resolve(q, art):
    """(art, rev, sim) for one question record of the bank; art is what quizbank computed from the question's own link."""
    tech, text = q.get('tech'), _text(q)
    if _generic(art):
        for techs, pat, u, t in RULES:
            if (techs is None or tech in techs) and re.search(pat, text, re.I | re.S):
                art = {'u': u, 't': t}
                break
    svc = q.get('svc') or []
    site = {'aws': AWS, 'databricks': DBX}.get(tech)
    if site is not None and _generic(art):
        for sid in svc:
            if sid in site.svc:
                s = site.svc[sid]
                art = {'u': site.svc_url(sid), 't': s.get('name') or sid}
                break
    rev = None
    cert = next((c for c in q.get('certs') or [] if c in EXAM), None)
    exam = EXAM.get(cert)
    if exam and q.get('task'):
        task = '.'.join(str(q['task']).split('.')[:2])        # Professional questions name a skill (1.1.3); the page has one section per task (t-d1.1)
        u = f'{exam}learn/#d{task.split(".")[0]}' if cert in BY_DOMAIN else f'{exam}#t-d{task}'
        rev = {'u': u, 't': f'{(q.get("domain") or "Exam task").strip()} (task {task})'}
    elif tech in TECH_HOME:
        rev = {'u': TECH_HOME[tech][0], 't': TECH_HOME[tech][1]}
    if rev and art and rev['u'] == art['u']:
        rev = None
    sim = None
    if exam and svc:
        sim = f'{exam}quizzes/?svc={svc[0]}#quiz-modes'
    return art, rev, sim
