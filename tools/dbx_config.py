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

EST = (
    '<section class="dx-est" id="cost-estimator" aria-labelledby="cost-estimator-h" hidden><h2 id="cost-estimator-h">Cost estimator</h2>'
    '<p>Enter prices from <strong>your own</strong> price list or cloud bill. The starting values are placeholders to show the arithmetic, '
    'not Databricks or AWS prices. Saved in this browser only.</p>'
    '<form><fieldset>'
    '<label>Cloud provider<select name="cloud"><option>AWS</option><option>Azure</option><option>Google Cloud</option></select></label>'
    '<label>Compute type<select name="compute"><option value="jobs">Jobs compute (classic)</option><option value="allpurpose">All-purpose (classic)</option>'
    '<option value="sqlclassic">SQL warehouse (classic or pro)</option><option value="serverless">Serverless jobs or notebooks</option>'
    '<option value="sqlserverless">Serverless SQL warehouse</option></select><small>Serverless prices include the machines, so infrastructure is not added.</small></label>'
    '<label data-classic>Worker count<input name="workers" type="number" min="0" step="1" value="4"></label>'
    '<label data-classic>Driver instance cost per hour<input name="driver" type="number" min="0" step="0.01" value="1"><small>Cloud VM price (EC2 on AWS)</small></label>'
    '<label data-classic>Worker instance cost per hour<input name="worker" type="number" min="0" step="0.01" value="1"></label>'
    '<label>DBU rate (price per DBU)<input name="dbu" type="number" min="0" step="0.01" value="0.5"><small>From your Databricks contract or pricing page</small></label>'
    '<label>DBUs consumed per hour<input name="dbuhr" type="number" min="0" step="0.1" value="10"><small>Whole cluster or warehouse; see system.billing.usage</small></label>'
    '<label>Runtime per run (minutes)<input name="runtime" type="number" min="0" step="1" value="60"></label>'
    '<label>Runs per day<input name="runs" type="number" min="0" step="1" value="1"></label>'
    '<label>Days per month<input name="days" type="number" min="0" max="31" step="1" value="30"></label>'
    '<label>Data processed per run (TB)<input name="tb" type="number" min="0" step="0.1" value="1"></label>'
    '<label>Currency<select name="currency"><option>USD</option><option>INR</option><option>EUR</option><option>GBP</option></select><small>No conversion: enter prices in this currency</small></label>'
    '</fieldset><p><button type="button" class="py-act dx-reset">Reset to placeholders</button></p></form>'
    '<output aria-live="polite"></output>'
    '<p><small>Not included: storage, network transfer, NAT gateways, and discounts or committed-use pricing. '
    'Check real spend in <code>system.billing.usage</code> joined with <code>system.billing.list_prices</code>.</small></p></section>'
)

DBXA = dict(
    on=True, key='dbxa', store='mt_dbxa_v1', dir='dbxadv', date='2026-12-15',
    hub='Databricks Advanced Reference.html', hub_slug='architecture', base='databricks-advanced/',
    name='Databricks Advanced &amp; Architecture', short='Databricks Advanced', sub='Enterprise Architecture, Optimization & Production Engineering',
    title_tail='Architecture, Optimization and Production Engineering',
    intro=('Internals, architecture decisions, trade-offs, cost, governance and production troubleshooting for senior data engineers, '
           'technical leads and architects. Basics are in <a href="Spark%20Databricks%20Reference.html">Databricks &amp; Delta Lake</a>; '
           'Spark itself in <a href="Apache%20Spark%20Reference.html">Apache Spark &amp; PySpark</a>.'),
    search='Search architecture, tuning, incidents, case studies and questions ( / )',
    tabs=[('Enterprise Lakehouse Architecture', ''), ('Delta Lake Internals', 'delta-internals/'), ('Performance Optimization', 'performance/'),
          ('Compute Sizing and Cost', 'cost/'), ('Advanced Unity Catalog and Governance', 'governance/'), ('CDC, SCD and Incremental', 'cdc/'),
          ('Advanced Streaming', 'streaming/'), ('Security and Networking', 'security/'), ('CI/CD and DevOps', 'cicd/'),
          ('Production Troubleshooting', 'troubleshooting/'), ('System Design and Case Studies', 'case-studies/'),
          ('Advanced Interview Questions', 'interview/'), ('Cheat Sheets', 'cheat-sheets/')],
    special={'troubleshooting': 9, 'cases': 10, 'interview': 11, 'cheats': 12},
    after_reading=('troubleshooting/', 'Production troubleshooting'),
    iv_title='Advanced Databricks interview questions', more_label='Detailed explanation', thirty='thirty-minutes',
    hub_buttons=[('Production troubleshooting', 'databricks-advanced/troubleshooting/'), ('Case studies', 'databricks-advanced/case-studies/'),
                 ('Cost estimator', 'databricks-advanced/cost/#cost-estimator'), ('Advanced in 30 minutes', 'databricks-advanced/cheat-sheets/#thirty-minutes')],
    paths=[['You are', 'Read', 'Then'],
           ['A data engineer moving to senior', 'Delta Lake Internals → Performance Optimization → CDC, SCD and Incremental', 'Production Troubleshooting, then the matching interview questions'],
           ['A technical lead or architect', 'Enterprise Lakehouse Architecture → Governance → Security and Networking', 'System Design and Case Studies'],
           ['Responsible for cost', 'Compute Sizing and Cost → Performance Optimization', 'The cost estimator with your own prices'],
           ['Preparing for a senior interview', 'Advanced Interview Questions, then the topics they link to', 'The Senior interview preparation sheet'],
           ['New to Databricks', 'Start with the Databricks &amp; Delta Lake guide', 'Then come back here']],
    inserts={'cost': (EST, 'Cost estimator', 'cost-estimator')},
    legacy=legacy_guides.DBXA, legacy_base=legacy_guides.DBXA_BASE, legacy_file=legacy_guides.OLD_ADV,
)

CONFIGS = [DBX, DBXA]
