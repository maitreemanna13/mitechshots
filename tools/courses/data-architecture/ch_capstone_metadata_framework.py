"""Chapter: Capstone 3, metadata-driven enterprise ingestion framework (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/metadata_framework (Python standard library, SQLite).
Data is generated and fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-metadata-framework',
    'title': 'Capstone 3: Metadata-Driven Enterprise Ingestion Framework',
    'description': 'Build one generic ingestion engine driven by configuration: load modes, quality rules, schema drift '
                   'policy and an audit trail.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10 with sqlite3 (standard library); design applies to Spark, Databricks or any warehouse.',
    'lab_minutes': 45,
    'prerequisites': ['Capstone guide.', 'Ingestion, data quality and governance modules.'],
    'objectives': [
        'Write the brief, requirements and architecture for a metadata-driven ingestion framework.',
        'Describe sources by configuration: columns, key, load mode, watermark, rules and drift policy.',
        'Implement full, incremental and merge loads that are safe to re-run.',
        'Quarantine rule failures and record every run in an audit table.',
        'Handle schema drift by policy, and onboard a new source with configuration only.',
    ],
    'why': '<p>Large organisations ingest hundreds of sources. Writing a bespoke pipeline for each one means hundreds of slightly different scripts, each with its own bugs, logging and quality checks. A metadata-driven framework turns onboarding into writing configuration and reviewing it, while one tested engine does the work.</p>'
           '<p>The lab loads five sources over two days with one engine on SQLite. Day 1 reads 1,250 rows, loads 1,248 and quarantines two bad ones. On day 2, orders re-send a day of overlap and still produce no duplicates (739 rows); customers gain a <code>segment</code> column, which their policy allows; products are fully refreshed and drop to 78; payments gain a <code>currency</code> column, which their policy forbids, so the run fails safely with the reason in the audit table. Approving the column in configuration and rerunning loads 249 payments. A sixth source is onboarded without touching the engine.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Data Platform Engineer', 'Head of Data Engineering'],
    'outcomes': ['A capstone submission with all eleven deliverables.', 'A working configuration-driven engine.', 'An onboarding process for new sources.'],
    'concepts': {
        'simple': ul(
            '<strong>Metadata-driven</strong>: the pipeline reads a description of each source and acts on it, instead of having code written per source.',
            '<strong>Load mode</strong>: full (replace everything), incremental (only new rows since a watermark) or merge (insert or update by key).',
            '<strong>Watermark</strong>: the highest value seen in a column such as a date, used to pick up only newer rows next time.',
            '<strong>Schema drift</strong>: a source adding, removing or changing columns without warning.',
            '<strong>Audit table</strong>: one row per run with counts, status, watermark and notes.'),
        'intermediate': '''
<p><strong>The brief.</strong> A retailer has 140 sources ingested by 90 different scripts. Onboarding a source takes three weeks; failures are found by analysts. Build a framework where a source is onboarded by a reviewed configuration file in two days, every run is audited, and bad data never reaches curated tables silently.</p>
<p><strong>Safe re-runs.</strong> All modes write by key, so a re-sent day replaces rows instead of duplicating them. Incremental loads keep rows at or after the last successful watermark, which tolerates an overlap; the key makes the overlap harmless.</p>
<p><strong>Quarantine.</strong> Rule failures (a negative amount, an unknown payment method, a missing name) go to a quarantine table with the rule that failed. Counts appear in the audit table for every run.</p>''',
        'advanced': '''
<p><strong>Drift policy per source.</strong> "allow_new" adds new columns as nullable and notes it; "fail" stops the run and records the difference. Removed columns always fail. The policy belongs in configuration because the risk differs: a new customer attribute is harmless; a new currency column on payments changes the meaning of amounts.</p>
<p><strong>Configuration is code.</strong> Configurations live in version control, are validated against a schema, reviewed by the source owner and the platform team, and deployed by CI. Changing a rule is a pull request with a reason.</p>
<p><strong>Where frameworks go wrong.</strong> Configuration that grows into a programming language; special cases bolted into the engine; no tests for the engine itself. Keep the engine small and tested, and push true special cases into separate, documented plugins.</p>''',
        'architect': '''
<p><strong>Architecture.</strong> A configuration repository feeds a validated metadata store. An orchestrator creates one task per source from metadata. The engine reads, validates, applies rules, loads by mode and writes the audit and quarantine tables. Dashboards read the audit table; alerts fire on failures and quarantine spikes.</p>
<p><strong>Ownership.</strong> Each source has a named owner in its configuration, who receives quarantine reports and approves drift. The platform team owns the engine.</p>
<p><strong>Key decisions for the ADRs.</strong> Configuration format and validation; default drift policy; quarantine versus fail thresholds; whether the engine generates code or interprets metadata at run time.</p>''',
    },
    'diagrams': [
        {'id': 'engine', 'title': 'Configuration-driven ingestion',
         'caption': 'One engine, many sources, every run audited.',
         'svg': '''<svg viewBox="0 0 660 150" role="img" aria-labelledby="mf-t mf-d" class="dg">
<title id="mf-t">Metadata-driven framework</title>
<desc id="mf-d">Reviewed configuration files feed a metadata store. The orchestrator creates a task per source. The generic engine checks schema drift, applies quality rules, loads by mode and writes the target tables, a quarantine table and an audit table.</desc>
<rect class="dg-box" x="10" y="20" width="110" height="50"/><text class="dg-txt" x="20" y="50">config repo</text>
<rect class="dg-box" x="140" y="20" width="110" height="50"/><text class="dg-txt" x="150" y="50">metadata</text>
<rect class="dg-box" x="270" y="20" width="110" height="50"/><text class="dg-txt" x="280" y="50">orchestrator</text>
<rect class="dg-acc" x="400" y="20" width="110" height="50"/><text class="dg-txt" x="410" y="50">engine</text>
<rect class="dg-box" x="530" y="10" width="120" height="30"/><text class="dg-mut" x="540" y="30">target tables</text>
<rect class="dg-box" x="530" y="50" width="120" height="30"/><text class="dg-mut" x="540" y="70">quarantine</text>
<rect class="dg-box" x="530" y="90" width="120" height="30"/><text class="dg-mut" x="540" y="110">audit</text>
<line class="dg-line" x1="120" y1="45" x2="140" y2="45"/><line class="dg-line" x1="250" y1="45" x2="270" y2="45"/><line class="dg-line" x1="380" y1="45" x2="400" y2="45"/><line class="dg-line" x1="510" y1="40" x2="530" y2="25"/><line class="dg-line" x1="510" y1="45" x2="530" y2="65"/><line class="dg-line" x1="510" y1="55" x2="530" y2="105"/></svg>'''},
        {'id': 'day2', 'title': 'Day 2 outcomes',
         'caption': 'One engine, five different results, from the lab.',
         'svg': '''<svg viewBox="0 0 660 120" role="img" aria-labelledby="m2-t m2-d" class="dg">
<title id="m2-t">Day 2 results by source</title>
<desc id="m2-d">Customers: new segment column added, one row quarantined. Orders: overlap re-sent, no duplicates, 739 rows. Products: full refresh, 78 rows, brand column added. Payments: new currency column, policy fail, run failed safely. Stores: one new row.</desc>
<rect class="dg-box" x="10" y="20" width="120" height="80"/><text class="dg-txt" x="18" y="42">customers</text><text class="dg-mut" x="18" y="66">+segment</text><text class="dg-mut" x="18" y="86">1 quarantined</text>
<rect class="dg-box" x="140" y="20" width="120" height="80"/><text class="dg-txt" x="148" y="42">orders</text><text class="dg-mut" x="148" y="66">overlap safe</text><text class="dg-mut" x="148" y="86">739 rows</text>
<rect class="dg-box" x="270" y="20" width="120" height="80"/><text class="dg-txt" x="278" y="42">products</text><text class="dg-mut" x="278" y="66">full refresh</text><text class="dg-mut" x="278" y="86">78 rows</text>
<rect class="dg-acc" x="400" y="20" width="120" height="80"/><text class="dg-txt" x="408" y="42">payments</text><text class="dg-mut" x="408" y="66">+currency</text><text class="dg-mut" x="408" y="86">failed safely</text>
<rect class="dg-box" x="530" y="20" width="120" height="80"/><text class="dg-txt" x="538" y="42">stores</text><text class="dg-mut" x="538" y="66">1 new row</text><text class="dg-mut" x="538" y="86">21 rows</text></svg>'''},
    ],
    'lab': {
        'goal': 'Load five configured sources over two days with one engine, handle overlap, drift and bad rows, and onboard a sixth source with configuration only.',
        'setup': '<p>Python 3.10 or later with the standard library <code>sqlite3</code> module. <code>framework.py</code> holds the source configurations, a data generator for two days, and the engine with drift checks, type casting, quality rules, load modes, quarantine and audit.</p>',
        'steps': [
            '<strong>Run</strong> <code>python framework_lab.py</code> and read the audit table for each day.',
            '<strong>Change</strong> the customers drift policy to "fail" and rerun. What does the audit say?',
            '<strong>Add</strong> a <code>unique</code> rule type and use it on product titles.',
            '<strong>Add</strong> a quarantine threshold: fail the run if more than 5% of rows are quarantined.',
        ],
        'code': [
            tested('framework.py: configuration and engine', 'metadata_framework/framework.py'),
            tested('framework_lab.py', 'metadata_framework/framework_lab.py', 'metadata_framework/framework_lab'),
            tested('test_framework.py', 'metadata_framework/test_framework.py'),
            snippet('Source configuration as YAML (untested)', '''name: payments
owner: payments-data@company.example
columns: {payment_id: int, order_id: int, method: text, paid_at: text, currency: text}
key: payment_id
mode: incremental
watermark: paid_at
drift: fail
rules:
  - [in_set, method, [card, bank, wallet]]
  - [in_set, currency, [GBP, EUR, USD]]''', 'yaml', 'untested'),
        ],
        'verify': ul('Day 1: orders 499 loaded, 1 quarantined; payments 449, 1 quarantined.', 'Day 2: orders 490 read, 739 rows, 0 duplicates; products 78 rows.', 'Payments fail on drift (+currency); after approval 249 loaded, 698 rows.', 'Returns onboarded: 25 rows, engine unchanged.'),
        'extend': ul('Validate configurations against a schema in CI.', 'Generate a data contract document from each configuration.'),
    },
    'scenarios': [
        {'id': 'sc-onboard', 'title': 'Three weeks to onboard a source', 'industry': 'Retail', 'kind': 'Productivity', 'context': '140 sources, 90 scripts.', 'architecture': 'Bespoke pipelines.', 'volume': '140 sources.',
         'problem': 'Each source needed new code, tests and logging.', 'symptoms': ul('Backlog of requests.', 'Inconsistent quality checks.'), 'impact': 'Slow analytics.',
         'investigation': ol('Group scripts by pattern.', 'Count special cases.'), 'root_cause': 'No shared engine.', 'mitigation': 'Templates.',
         'solution': 'Generic engine plus reviewed configuration; onboarding in two days.',
         'steps': ol('Build engine.', 'Migrate common patterns.', 'Keep plugins for true special cases.'),
         'code': snippet('Onboarding checklist (untested)', '''1. Source owner fills the configuration template.
2. CI validates it against the schema.
3. Platform team reviews key, mode, rules and drift policy.
4. Run on a sample in the test environment; check the audit row.
5. Merge; the orchestrator schedules it.''', 'text', 'untested'),
         'alternatives': ul('Buy an ingestion tool.'), 'tradeoffs': 'Engine must be excellent.', 'validation': 'Onboarding time.', 'monitoring': 'Audit table.',
         'interview': '"Onboarding a source should be a reviewed configuration, not new code."'},
        {'id': 'sc-drift', 'title': 'A new currency column', 'industry': 'Retail', 'kind': 'Schema drift', 'context': 'Payments started sending currency.', 'architecture': 'Framework.', 'volume': '249 rows.',
         'problem': 'Amounts now meant different things.', 'symptoms': ul('Run failed with drift note.'), 'impact': 'Delay of one run.',
         'investigation': ol('Read audit note.', 'Ask the source owner.'), 'root_cause': 'Unannounced change.', 'mitigation': 'Fail policy.',
         'solution': 'Approve the column with a rule, rerun; downstream converts currency.',
         'steps': ol('Fail safely.', 'Approve.', 'Rerun.'),
         'code': snippet('Audit query (untested)', '''SELECT run, source, status, note FROM audit
WHERE status = 'failed' ORDER BY run DESC;''', 'sql', 'untested'),
         'alternatives': ul('Allow all drift.'), 'tradeoffs': 'One delayed run.', 'validation': 'Rerun ok.', 'monitoring': 'Drift alerts.',
         'interview': '"Drift policy depends on what the column could change."'},
        {'id': 'sc-rerun', 'title': 'The re-sent day', 'industry': 'Retail', 'kind': 'Idempotency', 'context': 'Orders re-sent the previous day.', 'architecture': 'Incremental load.', 'volume': '250 overlapping rows.',
         'problem': 'An append load would duplicate them.', 'symptoms': ul('None, with keyed writes.'), 'impact': 'Avoided double revenue.',
         'investigation': ol('Count duplicates.'), 'root_cause': 'Source resends for safety.', 'mitigation': 'Key on order id.',
         'solution': 'Keyed writes and an inclusive watermark: overlap is harmless.',
         'steps': ol('Key.', 'Inclusive watermark.', 'Duplicate check.'),
         'code': snippet('Duplicate check (untested)', '''SELECT count(*) - count(DISTINCT order_id) AS duplicates FROM orders;''', 'sql', 'untested'),
         'alternatives': ul('Exclusive watermark.'), 'tradeoffs': 'Rewrites overlap rows.', 'validation': '0 duplicates.', 'monitoring': 'Daily check.',
         'interview': '"Every load must be safe to re-run."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is a metadata-driven framework?', 'Configuration.', 'One engine reads source descriptions and loads each source; no code per source.', 'Foundations.', 'Script per source.', 'Copy-paste pipelines.', 'Engine.'),
        Q(2, 'E', 'modes', 'Conceptual', 'Name three load modes.', 'Modes.', 'Full, incremental by watermark, merge by key.', 'Loading.', 'Append only.', 'One mode.', 'Modes.'),
        Q(3, 'E', 'drift', 'Multiple choice', 'Payments gain a currency column; policy is fail. What happens?', 'Policy.', 'The run fails safely and the audit records the difference.', 'Drift.', 'Column dropped.', 'Silent change.', 'Fail.', '#lab',
          options=['Run fails with an audit note', 'Column silently ignored', 'Column added automatically', 'Whole platform stops'], answer=0),
        Q(4, 'E', 'audit', 'Conceptual', 'What does the audit table record?', 'Runs.', 'Source, status, rows read, loaded, quarantined, rows after, watermark, note.', 'Operations.', 'Errors only.', 'No audit.', 'Audit.'),
        Q(5, 'I', 'overlap', 'Scenario', 'Why did the re-sent day not duplicate orders?', 'Key.', 'Inclusive watermark plus keyed writes replace rows.', 'Idempotency.', 'Luck.', 'Append loads.', 'Key.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Check one quality rule against a row.', 'Rules.', "def check(rule, row):\n    kind, col = rule[0], rule[1]\n    v = row.get(col)\n    if kind == 'not_null':\n        return v not in (None, '')\n    if kind == 'range':\n        return v is not None and rule[2] <= v <= rule[3]\n    if kind == 'in_set':\n        return v in rule[2]\n    raise ValueError(kind)", 'Quality.', 'Hard-coded checks.', 'Unknown rules ignored.', 'Function.', '#lab',
          output='   payments  failed       0       0      0     -  2026-12-02 schema drift: +currency --; policy fail'),
        Q(7, 'I', 'full', 'Conceptual', 'When is a full load right?', 'Small reference data.', 'Small tables that can be replaced whole, where deletions must be reflected, such as products.', 'Loading.', 'Always.', 'Full loads of large tables.', 'Full.'),
        Q(8, 'I', 'onboard', 'Scenario', 'How was the sixth source onboarded?', 'Config.', 'One configuration entry; the engine was unchanged.', 'Productivity.', 'New code.', 'Special-casing.', 'Config.', '#lab'),
        Q(9, 'A', 'policy', 'Scenario', 'Choose drift policies for customers and payments.', 'Risk.', 'Customers allow new nullable attributes; payments fail because new columns can change the meaning of amounts.', 'Design.', 'Same for all.', 'Allow everything.', 'Per source.', '#lab'),
        Q(10, 'A', 'configcode', 'Configuration', 'How do you govern configuration changes?', 'Code.', 'Version control, schema validation in CI, owner and platform review, audit of deployments.', 'Governance.', 'Edit in production.', 'Unreviewed changes.', 'PRs.', '#concepts'),
        Q(11, 'A', 'threshold', 'Scenario', 'When should quarantine fail a run?', 'Threshold.', 'When quarantined rows exceed a set share (for example 5%), signalling a systemic issue rather than a few bad rows.', 'Quality.', 'Never.', 'Loading mostly bad data.', 'Threshold.', '#concepts'),
        Q(12, 'A', 'pitfalls', 'Scenario', 'The configuration now has loops and conditionals. What went wrong?', 'Creep.', 'Configuration became a language; move special cases to tested plugins and keep configuration declarative.', 'Design.', 'Nothing.', 'Inner-platform effect.', 'Plugins.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the framework for 140 sources.', 'End to end.', 'Config repo, validation, metadata store, orchestrator tasks, engine, quarantine, audit, dashboards, owners, plugins.', 'Synthesis.', 'Scripts.', 'No audit.', 'Design.', '#concepts'),
        Q(14, 'X', 'adr', 'Architecture design', 'Generate code or interpret metadata at run time?', 'ADR.', 'Interpretation: one tested engine, instant changes; generation: readable code per source, harder upgrades. Prefer interpretation with plugins.', 'Decisions.', 'Either without reasons.', 'No ADR.', 'ADR.', '#scenarios'),
        Q(15, 'X', 'present', 'Open-ended', 'Present the capstone to the head of data engineering.', 'Executive.', 'Answer first: onboarding from three weeks to two days, every run audited, drift caught; ask for owners per source.', 'Communication.', 'Code tour.', 'No ask.', 'Pitch.', '#concepts'),
    ],
    'mistakes': [
        M('A script per source', 'Fast at first.', 'Inconsistent, slow onboarding.', 'Generic engine.', 'True special cases.'),
        M('Append-only incremental loads', 'Simple.', 'Duplicates on re-send.', 'Keyed writes.', 'Immutable event logs with dedupe.'),
        M('One drift policy for all', 'Simple.', 'Wrong risk.', 'Per-source policy.', 'None.'),
        M('Silent rule failures', 'Clean tables.', 'Lost rows.', 'Quarantine and audit.', 'None.'),
        M('Configuration as a language', 'Flexible.', 'Untestable.', 'Plugins.', 'None.'),
        M('No owner per source', 'Platform owns all.', 'Nobody fixes data.', 'Owner in config.', 'None.')],
    'decision': {'intro': 'Key design choices for the capstone.', 'rows': [
        ('Load mode', 'Merge or incremental by key; full for small reference', 'Safe re-runs.'),
        ('Drift', 'Per-source policy', 'Risk differs.'),
        ('Bad rows', 'Quarantine plus threshold', 'Visible and bounded.'),
        ('Engine style', 'Interpret metadata, plugins for special cases', 'One tested engine.')]},
    'assessment': {
        'quiz': [
            Z('Orders', 'Orders rows after day 2?', ['739', '989', '499', '490'], 'No duplicates.'),
            Z('Payments', 'Why did payments fail on day 2?', ['New column with fail policy', 'Bad rows', 'Duplicate keys', 'Timeout'], 'Drift.'),
            Z('Products', 'Products rows after the full refresh?', ['78', '80', '83', '75'], 'Removed rows.'),
            Z('Quarantine', 'Rows quarantined on day 1?', ['2', '0', '1', '3'], 'Orders and payments.'),
            Z('Rerun', 'Payments loaded after approval?', ['249', '698', '0', '450'], 'Rerun.'),
            Z('Onboard', 'What did onboarding returns need?', ['Configuration only', 'Engine changes', 'A new script', 'A new database'], 'Metadata.')],
        'assignment': '<p>Submit the full capstone with the eleven deliverables. Use the lab engine as the core; add an architecture diagram, ADRs for engine style, drift defaults and quarantine thresholds, a configuration schema, a security design (secrets, access per source), a cost range, an onboarding runbook and a presentation.</p>',
        'scoring': '<p>Use the capstone rubric (weights to 100, five gates). Quiz: 4 of 6 to pass.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One engine, many configurations.', 'Every load safe to re-run.', 'Drift policy per source.', 'Quarantine and audit every run.', 'Configuration is code.', 'Plugins for special cases.'],
        'terms': [('Metadata-driven', 'Configuration controls loading.'), ('Watermark', 'Last value loaded.'), ('Drift', 'Unannounced schema change.'), ('Quarantine', 'Held bad rows.'), ('Audit', 'Run record.')],
        'configs': [('SOURCES', 'framework.py', 'Source configurations'), ('mode', 'framework.py', 'full, incremental, merge'), ('drift', 'framework.py', 'allow_new or fail'), ('rules', 'framework.py', 'Quality rules')],
        'practices': ['Validate configuration in CI.', 'Name an owner per source.', 'Alert on quarantine spikes.', 'Test the engine thoroughly.'],
        'talking': ['Onboarding is a reviewed configuration.', 'Every load is safe to re-run.', 'Drift policy follows risk.']},
    'references': [
        {'title': 'Databricks: Auto Loader schema evolution', 'url': 'https://docs.databricks.com/en/ingestion/cloud-object-storage/auto-loader/schema.html', 'version': 'current', 'note': 'Drift handling modes.'},
        {'title': 'Python sqlite3 documentation', 'url': 'https://docs.python.org/3/library/sqlite3.html', 'version': '3.12', 'note': 'Lab database.'},
        {'title': 'Data Contract Specification', 'url': 'https://datacontract.com/', 'version': 'current', 'note': 'Describing sources as contracts.'},
        {'title': 'Azure Data Factory: metadata-driven copy', 'url': 'https://learn.microsoft.com/en-us/azure/data-factory/copy-data-tool-metadata-driven', 'version': 'current', 'note': 'A vendor example of the pattern.'}],
}
