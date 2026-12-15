"""Settings of the two Databricks guides (tools/build_dbxref.py). 'on': built and linked; a guide that is off keeps its old page."""
import legacy_guides

DBX = dict(
    on=True, key='dbx', store='mt_dbx_v1', dir='dbxref', date='2026-12-15',
    hub='Spark Databricks Reference.html', hub_slug='quick-reference', base='databricks/',
    name='Databricks &amp; Delta Lake', short='Databricks', sub='Complete Lakehouse & Data Engineering Reference',
    title_tail='Lakehouse and Data Engineering Reference',
    intro=('Master Databricks, Delta Lake, Unity Catalog, Auto Loader, Lakeflow, workflows and production data pipelines through concise '
           'explanations and practical examples. Spark itself is covered in the <a href="Apache%20Spark%20Reference.html">Apache Spark &amp; PySpark</a> guide.'),
    search='Search Databricks topics, commands, errors and questions ( / )',
    tabs=[('Quick Reference', ''), ('Compute', 'compute/'), ('Delta Lake', 'delta-lake/'), ('Unity Catalog', 'unity-catalog/'),
          ('Data Ingestion', 'ingestion/'), ('Lakeflow', 'lakeflow/'), ('Workflows and Orchestration', 'workflows/'), ('Databricks SQL', 'sql/'),
          ('Hands-on Practice', 'practice/'), ('Interview Questions', 'interview/'), ('Cheat Sheets', 'cheat-sheets/')],
    special={'practice': 8, 'interview': 9, 'cheats': 10},
    after_reading=('practice/', 'Hands-on practice'),
    iv_title='Databricks and Delta Lake interview questions', more_label='Detailed explanation', thirty='thirty-minutes',
    hub_buttons=[('Hands-on practice', 'databricks/practice/'), ('Interview questions', 'databricks/interview/'), ('Databricks in 30 minutes', 'databricks/cheat-sheets/#thirty-minutes')],
    paths=[['You are', 'Read', 'Then'],
           ['New to Databricks', 'Quick Reference → Compute → Delta Lake → Unity Catalog', 'Beginner exercises, then the Databricks in 30 minutes sheet'],
           ['A data engineer building pipelines', 'Data Ingestion → Lakeflow → Workflows and Orchestration', 'Intermediate exercises and the ingestion and Lakeflow sheets'],
           ['Preparing for an interview', 'Interview Questions (filter by level), then the topics they link to', 'Revision mode on the interview page'],
           ['Moving to production or architecture', 'The Databricks Advanced &amp; Architecture guide', 'Its incidents, case studies and cost estimator']],
    legacy=legacy_guides.DBX, legacy_base=legacy_guides.DBX_BASE,
)

DBXA = dict(
    on=False, key='dbxa', store='mt_dbxa_v1', dir='dbxadv', date='2026-12-15',
    hub='Databricks Advanced Reference.html', hub_slug='architecture', base='databricks-advanced/',
    name='Databricks Advanced &amp; Architecture', short='Databricks Advanced', sub='Enterprise Architecture, Optimization & Production Engineering',
    title_tail='Architecture, Optimization and Production Engineering',
    intro='', search='Search architecture, tuning, incidents, case studies and questions ( / )',
    tabs=[('Enterprise Lakehouse Architecture', ''), ('Delta Lake Internals', 'delta-internals/'), ('Performance Optimization', 'performance/'),
          ('Compute Sizing and Cost', 'cost/'), ('Advanced Unity Catalog and Governance', 'governance/'), ('CDC, SCD and Incremental', 'cdc/'),
          ('Advanced Streaming', 'streaming/'), ('Security and Networking', 'security/'), ('CI/CD and DevOps', 'cicd/'),
          ('Production Troubleshooting', 'troubleshooting/'), ('System Design and Case Studies', 'case-studies/'),
          ('Advanced Interview Questions', 'interview/'), ('Cheat Sheets', 'cheat-sheets/')],
    special={'troubleshooting': 9, 'cases': 10, 'interview': 11, 'cheats': 12},
    after_reading=('troubleshooting/', 'Production troubleshooting'),
    iv_title='Advanced Databricks interview questions', more_label='Detailed explanation', thirty='thirty-minutes',
    hub_buttons=[], paths=[['You are', 'Read', 'Then']],
)

CONFIGS = [DBX, DBXA]
