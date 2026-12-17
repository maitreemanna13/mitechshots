"""Chapter: Lineage: table and column level, OpenLineage, DataHub and Unity Catalog (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/col_lineage (Python standard library).
All names and figures are illustrative. Harbour Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'lineage-openlineage-datahub',
    'title': 'Lineage You Can Use: Column Level, OpenLineage Events, DataHub and Unity Catalog',
    'description': 'Derive column-level lineage from SQL, emit OpenLineage-style events, and use the graph for '
                   'impact analysis, root-cause tracing and completeness checks.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Event shape follows the OpenLineage column lineage facet. Illustrative SQL.',
    'lab_minutes': 40,
    'prerequisites': ['Critical data elements (this module).', 'Metadata, catalogues and glossaries (this module).'],
    'objectives': [
        'Distinguish table-level from column-level, and direct from indirect lineage.',
        'Derive column lineage from SQL and express it as OpenLineage events.',
        'Trace a report figure back to its sources.',
        'Measure how much narrower column-level impact analysis is.',
        'Combine Unity Catalog, OpenLineage and DataHub in one lineage architecture.',
    ],
    'why': '<p>Harbour Bank cannot trace its large-exposures figure to its sources. Regulators ask the bank to show where each figure comes from. Engineers want to know what breaks before they change a source column. Both questions are lineage questions, and both need column level.</p>'
           '<p>The lab parses five SQL jobs into OpenLineage-style events. Tracing <code>total_exposure</code> upstream finds three source columns: balance, undrawn amount and FX rate. A change to <code>core.accounts.undrawn</code> affects 4 columns, where table-level lineage would flag 14. The graph also shows a real gap: card exposures are loaded into staging but never reach the mart, so the regulatory figure leaves out card limits.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Data Governance Lead', 'Risk Reporting Lead'],
    'outcomes': ['A lineage architecture.', 'Impact and upstream queries.', 'A completeness finding from lineage.'],
    'concepts': {
        'simple': ul(
            '<strong>Lineage</strong> records where data comes from and where it goes.',
            '<strong>Table level</strong>: table A feeds table B.',
            '<strong>Column level</strong>: column B.x is computed from A.y and A.z.',
            '<strong>Direct</strong> lineage is a value flowing into a column; <strong>indirect</strong> lineage is a column that influences which rows appear (joins, filters, grouping).'),
        'intermediate': '''
<p><strong>From SQL to lineage.</strong> Each output column\'s expression names its input columns. <code>a.balance + a.undrawn * 0.5 AS exposure</code> gives exposure two direct inputs, with a TRANSFORMATION subtype. <code>a.currency AS currency</code> is IDENTITY, and <code>SUM(...)</code> is AGGREGATION. Join keys, WHERE columns and GROUP BY columns are indirect: they change which rows contribute, not the values.</p>
<p><strong>OpenLineage.</strong> An open standard for lineage events. A job run emits a RunEvent with its inputs, outputs and facets. The <code>columnLineage</code> facet on an output dataset maps each field to its input fields with transformation types, and lists indirect inputs at dataset level. Spark, Airflow, dbt and others have OpenLineage integrations, and catalogues such as DataHub and Marquez consume the events.</p>
<p><strong>Collected, not drawn.</strong> Lineage drawn by hand in diagrams is wrong within a month. Collect it from the engines that run the jobs, every run.</p>''',
        'advanced': '''
<p><strong>Upstream: where does this number come from?</strong> Walk the graph from a report column to nodes with no further inputs. <code>reg.large_exposures.total_exposure</code> comes from <code>core.accounts.balance</code>, <code>core.accounts.undrawn</code> and <code>ref.fx_rates.rate</code>. That is the evidence a BCBS 239 review asks for, and it shows which CDEs need controls at each hop.</p>
<p><strong>Downstream: what breaks?</strong> Changing <code>undrawn</code> affects 4 columns at column level. Table-level lineage flags 14: every column of every table downstream of <code>core.accounts</code>. Over-reporting makes impact analysis noisy, so people stop reading it.</p>
<p><strong>Completeness.</strong> Lineage also finds data that goes nowhere. <code>stg.card_exposure</code> is written but never read, so card limits are missing from large exposures. No quality check on the report would find that, because every row that is present is correct.</p>''',
        'architect': '''
<p><strong>Unity Catalog lineage.</strong> On Databricks, Unity Catalog captures table and column lineage for queries and jobs that run on the platform, and shows it in Catalog Explorer and system tables. It covers Databricks workloads well. It does not cover systems outside Databricks.</p>
<p><strong>Across the estate.</strong> Emit OpenLineage events from orchestrators and engines outside Databricks, ingest Unity Catalog lineage and OpenLineage events into an enterprise catalogue such as DataHub, and join on dataset names. Agree a naming convention (namespace and name) early: lineage graphs break on mismatched names more than on anything else.</p>
<p><strong>Gaps to plan for.</strong> Stored procedures, spreadsheets, Python with dynamic SQL and manual uploads often emit nothing. List them, add events or wrappers for critical paths, and mark the rest as known gaps on the CDE inventory.</p>''',
    },
    'diagrams': [
        {'id': 'graph', 'title': 'Column lineage for total_exposure',
         'caption': 'From the lab: three source columns; card exposures stop in staging.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="lg-t lg-d" class="dg">
<title id="lg-t">Column lineage graph</title>
<desc id="lg-d">core.accounts balance and undrawn feed stg.exposure.exposure, which with ref.fx_rates.rate feeds mart exposure_gbp, which feeds reg.large_exposures.total_exposure and board KPIs. cards.balances feeds stg.card_exposure, which nothing reads.</desc>
<rect class="dg-box" x="10" y="20" width="140" height="30"/><text class="dg-txt" x="18" y="40">accounts.balance</text>
<rect class="dg-box" x="10" y="60" width="140" height="30"/><text class="dg-txt" x="18" y="80">accounts.undrawn</text>
<rect class="dg-box" x="10" y="120" width="140" height="30"/><text class="dg-txt" x="18" y="140">fx_rates.rate</text>
<rect class="dg-box" x="180" y="40" width="140" height="30"/><text class="dg-txt" x="188" y="60">stg exposure</text>
<rect class="dg-box" x="350" y="80" width="130" height="30"/><text class="dg-txt" x="358" y="100">mart exp_gbp</text>
<rect class="dg-acc" x="500" y="50" width="130" height="30"/><text class="dg-txt" x="508" y="70">total_exposure</text>
<rect class="dg-box" x="500" y="110" width="130" height="30"/><text class="dg-txt" x="508" y="130">board KPIs</text>
<rect class="dg-box" x="10" y="180" width="140" height="30"/><text class="dg-txt" x="18" y="200">cards.balances</text>
<rect class="dg-warn" x="180" y="180" width="160" height="30"/><text class="dg-txt" x="188" y="200">stg card: dead end</text>
<line class="dg-line" x1="150" y1="35" x2="180" y2="55"/><line class="dg-line" x1="150" y1="75" x2="180" y2="55"/><line class="dg-line" x1="320" y1="55" x2="350" y2="95"/><line class="dg-line" x1="150" y1="135" x2="350" y2="95"/>
<line class="dg-line" x1="480" y1="95" x2="500" y2="65"/><line class="dg-line" x1="480" y1="95" x2="500" y2="125"/><line class="dg-line" x1="150" y1="195" x2="180" y2="195"/></svg>'''},
        {'id': 'arch', 'title': 'Lineage across the estate',
         'caption': 'Unity Catalog for Databricks; OpenLineage for everything else; one catalogue joins them.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="la-t la-d" class="dg">
<title id="la-t">Lineage architecture</title>
<desc id="la-d">Databricks jobs produce Unity Catalog lineage; Airflow, dbt and Spark outside Databricks emit OpenLineage events; both flow into an enterprise catalogue such as DataHub, which serves impact analysis and regulatory traceability.</desc>
<rect class="dg-box" x="20" y="20" width="200" height="45"/><text class="dg-txt" x="30" y="47">Databricks: Unity Catalog</text>
<rect class="dg-box" x="20" y="95" width="200" height="45"/><text class="dg-txt" x="30" y="122">other engines: OpenLineage</text>
<rect class="dg-acc" x="270" y="55" width="160" height="50"/><text class="dg-txt" x="285" y="85">catalogue (DataHub)</text>
<rect class="dg-box" x="470" y="20" width="150" height="45"/><text class="dg-txt" x="480" y="47">impact analysis</text>
<rect class="dg-box" x="470" y="95" width="150" height="45"/><text class="dg-txt" x="480" y="122">traceability</text>
<line class="dg-line" x1="220" y1="42" x2="270" y2="75"/><line class="dg-line" x1="220" y1="117" x2="270" y2="85"/><line class="dg-line" x1="430" y1="75" x2="470" y2="42"/><line class="dg-line" x1="430" y1="85" x2="470" y2="117"/></svg>'''},
    ],
    'lab': {
        'goal': 'Derive column lineage from five SQL jobs, emit events, and answer upstream, impact and completeness questions.',
        'setup': '<p>Python 3.10 or later; standard library only. The parser handles a small SQL dialect for teaching; real lineage comes from the engines.</p>',
        'steps': [
            '<strong>Run</strong> <code>python lineage_lab.py</code>. Read the exposure_gbp event: which inputs are direct, which indirect?',
            '<strong>Add</strong> a <code>UNION ALL</code> of <code>stg.card_exposure</code> to the mart (as a new job reading it). Does the dead end disappear, and does total_exposure gain sources?',
            '<strong>Change</strong> a job to use <code>SELECT *</code>. What does the parser lose, and why do real tools need the engine\'s plan?',
            '<strong>Compare</strong> column-level and table-level impact for <code>ref.fx_rates.rate</code>.',
            '<strong>Write</strong> the lineage evidence for total_exposure as you would show it to a regulator.',
        ],
        'code': [
            tested('lineage.py: parser, events, traversal', 'col_lineage/lineage.py'),
            tested('lineage_lab.py', 'col_lineage/lineage_lab.py', 'col_lineage/lineage_lab'),
            tested('test_lineage.py', 'col_lineage/test_lineage.py'),
        ],
        'verify': ul('total_exposure sources: accounts.balance, accounts.undrawn, fx_rates.rate.', 'Changing undrawn: 4 columns at column level, 14 at table level.', 'stg.card_exposure is a dead end.'),
        'extend': ul('Post the events to a local Marquez with Docker (untested here).', 'Query Unity Catalog lineage system tables on Databricks Free Edition.'),
    },
    'scenarios': [
        {'id': 'sc-cards', 'title': 'The missing card limits', 'industry': 'Banking', 'kind': 'Completeness', 'context': 'Card exposures loaded to staging.', 'architecture': 'Lakehouse.', 'volume': 'All card limits.',
         'problem': 'Large exposures understated.', 'symptoms': ul('All quality checks green.'), 'impact': 'Regulatory misstatement.',
         'investigation': ol('Lineage dead-end check.'), 'root_cause': 'Mart never read card staging.', 'mitigation': 'Added cards to the mart.',
         'solution': 'Check lineage for dead ends and expected sources of each CDE.',
         'steps': ol('List dead ends.', 'Compare expected sources.', 'Fix.'), 'code': snippet('Check', '''written - read - reports -> dead ends''', 'text'),
         'alternatives': ul('Source-to-report reconciliation.'), 'tradeoffs': 'Needs complete lineage.', 'validation': 'Expected sources per CDE.', 'monitoring': 'Dead-end report.',
         'interview': '"Lineage finds the data that never arrives."'},
        {'id': 'sc-noise', 'title': 'Impact analysis nobody read', 'industry': 'Banking', 'kind': 'Change', 'context': 'Table-level lineage flagged everything.', 'architecture': 'Catalogue.', 'volume': '14 columns per change.',
         'problem': 'Engineers ignored impact reports.', 'symptoms': ul('Broken dashboard after a change.'), 'impact': 'Incident.',
         'investigation': ol('Compared table and column impact.'), 'root_cause': 'Too coarse.', 'mitigation': 'Column lineage.',
         'solution': 'Column-level impact in pull requests.',
         'steps': ol('Collect column lineage.', 'Run impact in CI.', 'Notify owners.'), 'code': snippet('Impact', '''walk(downstream, ('core.accounts', 'undrawn'))''', 'python'),
         'alternatives': ul('Manual review.'), 'tradeoffs': 'Parser coverage.', 'validation': 'Incidents after change.', 'monitoring': 'Coverage.',
         'interview': '"Coarse impact analysis gets ignored."'},
        {'id': 'sc-names', 'title': 'Two names for one table', 'industry': 'Banking', 'kind': 'Integration', 'context': 'Airflow and Databricks named the same table differently.', 'architecture': 'OpenLineage plus Unity Catalog.', 'volume': 'Hundreds of tables.',
         'problem': 'Broken lineage graph.', 'symptoms': ul('Isolated islands.'), 'impact': 'No end-to-end trace.',
         'investigation': ol('Compared namespaces.'), 'root_cause': 'No naming convention.', 'mitigation': 'Mapping table.',
         'solution': 'Agree dataset namespace and name conventions before collecting lineage.',
         'steps': ol('Define convention.', 'Configure emitters.', 'Validate joins.'), 'code': snippet('Name', '''namespace = 'harbour-bank'; name = '<catalog>.<schema>.<table>' ''', 'text'),
         'alternatives': ul('Alias mapping.'), 'tradeoffs': 'Upfront agreement.', 'validation': 'Connected graph.', 'monitoring': 'Orphan nodes.',
         'interview': '"Lineage breaks on names first."'},
    ],
    'questions': [
        Q(1, 'E', 'levels', 'Conceptual', 'What is the difference between table-level and column-level lineage?', 'Granularity.', 'Table level says table A feeds table B; column level says which input columns compute each output column.', 'Foundations.', 'Job-level lineage.', 'Assuming table level is enough.', 'Granularity.'),
        Q(2, 'E', 'indirect', 'Multiple choice', 'A column used only in a JOIN condition has which kind of lineage to the output?', 'Rows.', 'Indirect: it influences which rows appear, not the values.', 'Concepts.', 'Direct.', 'Ignoring join keys.', 'Indirect.', '#concepts',
          options=['Indirect', 'Direct identity', 'Direct aggregation', 'None'], answer=0),
        Q(3, 'E', 'openlineage', 'Conceptual', 'What is OpenLineage?', 'Standard.', 'An open standard for lineage events: jobs emit run events with inputs, outputs and facets such as column lineage.', 'Standards.', 'Proprietary APIs.', 'Thinking it is a product.', 'Open event standard.'),
        Q(4, 'E', 'collect', 'Conceptual', 'Why collect lineage from engines rather than draw it?', 'Accuracy.', 'Drawn lineage is wrong within weeks; collected lineage reflects what actually ran.', 'Accuracy.', 'Annual review.', 'Diagrams as truth.', 'Collected each run.'),
        Q(5, 'I', 'subtype', 'Scenario', 'Classify: a.currency AS currency; a.balance + a.undrawn * 0.5 AS exposure; SUM(m.exposure_gbp) AS total.', 'Subtypes.', 'IDENTITY; TRANSFORMATION; AGGREGATION.', 'Lineage.', 'One type.', 'Treating all as identity.', 'Three subtypes.', '#lab'),
        Q(6, 'I', 'impact', 'Scenario', 'Table-level lineage flags 14 columns for a change; column-level flags 4. Why does it matter?', 'Noise.', 'Over-reporting makes impact analysis noisy, so engineers ignore it; column level points at the 4 real consumers.', 'Change.', 'Manual review.', 'Coarse impact.', 'Precision.', '#lab'),
        Q(7, 'I', 'dead', 'Scenario', 'How can lineage find a completeness problem that quality checks miss?', 'Dead ends.', 'By finding tables written but never read, and comparing actual sources of a CDE with expected ones: card exposures never reached the mart.', 'Completeness.', 'Reconciliation.', 'Only checking rows present.', 'Dead ends.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write a function that returns all nodes reachable from start in an adjacency dict.', 'Traversal.', "def walk(edges, start):\n    seen, stack = set(), [start]\n    while stack:\n        for nxt in edges.get(stack.pop(), ()):\n            if nxt not in seen:\n                seen.add(nxt)\n                stack.append(nxt)\n    return seen", 'Graphs.', 'Recursive.', 'Infinite loops on cycles.', 'Depth-first walk.', '#lab',
          output="len(walk(down, ('core.accounts', 'undrawn'))) -> 4"),
        Q(9, 'A', 'uc', 'Scenario', 'Is Unity Catalog lineage enough for Harbour Bank?', 'Coverage.', 'For workloads on Databricks, largely yes; sources, other engines, stored procedures and spreadsheets need OpenLineage or other collection, joined in an enterprise catalogue.', 'Architecture.', 'Single vendor.', 'Assuming full coverage.', 'Not alone.', '#concepts'),
        Q(10, 'A', 'names', 'Scenario', 'The lineage graph is split into islands. Likely cause?', 'Naming.', 'Different tools name the same dataset differently; agree namespace and name conventions and configure emitters.', 'Integration.', 'Missing events.', 'Ignoring naming.', 'Naming mismatch.', '#concepts'),
        Q(11, 'A', 'select', 'Debugging', 'A job uses SELECT * and its column lineage is empty. Why, and what fixes it?', 'Plans.', 'A text parser cannot expand *; engine-based collection (Spark plan, Unity Catalog) resolves columns from the plan. Avoid * in governed pipelines.', 'Collection.', 'Manual mapping.', 'Parsing SQL text only.', 'Use engine plans.', '#lab'),
        Q(12, 'A', 'sql', 'SQL', 'Write a query on Unity Catalog lineage system tables listing upstream tables of reg.large_exposures.', 'System tables.', "SELECT DISTINCT source_table_full_name\nFROM system.access.table_lineage\nWHERE target_table_full_name = 'main.reg.large_exposures';", 'Platform.', 'Catalog Explorer.', 'Assuming lineage only in the UI.', 'Query system tables.', '#concepts',
          output='source_table_full_name\nmain.mart.counterparty_exposure'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s lineage architecture.', 'Coverage.', 'Unity Catalog for Databricks; OpenLineage from Airflow and other engines; ingestion into DataHub with a naming convention; CDE paths verified end to end; gaps listed; impact in CI; dead-end and expected-source checks.', 'Synthesis.', 'One tool.', 'Diagrams.', 'Collected and joined.', '#concepts'),
        Q(14, 'X', 'evidence', 'Open-ended', 'How do you present lineage to a regulator for one figure?', 'Evidence.', 'The path from source columns to the figure with transformations at each hop, controls on each CDE along the path, how lineage is collected, and known gaps with mitigations.', 'Regulation.', 'Screenshot.', 'A diagram without controls.', 'Path plus controls.', '#concepts'),
        Q(15, 'X', 'tools', 'Technology selection', 'Compare Unity Catalog lineage, OpenLineage with Marquez, and DataHub.', 'Roles.', 'Unity Catalog: automatic for Databricks workloads. OpenLineage: the event standard; Marquez is its reference store. DataHub: enterprise catalogue that ingests both and adds glossary and ownership.', 'Tooling.', 'Commercial catalogues.', 'Treating them as alternatives only.', 'Complementary.', '#concepts'),
    ],
    'mistakes': [
        M('Hand-drawn lineage', 'Quick.', 'Wrong within weeks.', 'Collect from engines.', 'Early design.'),
        M('Table level only', 'Easier.', 'Noisy impact.', 'Column level for CDEs.', 'Small estates.'),
        M('No naming convention', 'Each tool defaults.', 'Broken graph.', 'Agree names first.', 'None.'),
        M('Ignoring indirect lineage', 'Values only.', 'Filter changes missed.', 'Record joins and filters.', 'None.')],
    'decision': {'intro': 'Which lineage source?', 'rows': [
        ('Databricks jobs and queries', 'Unity Catalog lineage', 'Automatic.'),
        ('Airflow, dbt, Spark elsewhere', 'OpenLineage integrations', 'Standard events.'),
        ('Across all platforms', 'Enterprise catalogue (DataHub)', 'Joins sources.'),
        ('Stored procedures, spreadsheets', 'Wrappers or documented gaps', 'Often silent.')]},
    'assessment': {
        'quiz': [
            Z('Src', 'Source columns of total_exposure?', ['3', '1', '5', '14'], 'balance, undrawn, rate.'),
            Z('Col', 'Columns affected by changing undrawn (column level)?', ['4', '14', '1', '0'], 'Narrow.'),
            Z('Tab', 'Columns flagged at table level?', ['14', '4', '5', '9'], 'Every downstream column.'),
            Z('Dead', 'Which table is a dead end?', ['stg.card_exposure', 'stg.exposure', 'rpt.board_kpis', 'ref.groups'], 'Never read.'),
            Z('Ind', 'A WHERE column is which lineage?', ['Indirect (FILTER)', 'Direct identity', 'Aggregation', 'None'], 'Rows.'),
            Z('Agg', 'SUM(...) has which subtype?', ['AGGREGATION', 'IDENTITY', 'TRANSFORMATION', 'JOIN'], 'Aggregates.')],
        'assignment': '<p>Choose one regulatory or board figure. Trace it to its sources at column level, list controls at each hop, identify collection gaps, and design how lineage will be collected and joined across your platforms.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: trace 3, controls 2, gaps 2, architecture 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Column level for CDEs.', 'Direct and indirect.', 'Collect, do not draw.', 'OpenLineage events.', 'Agree names.', 'Look for dead ends.'],
        'terms': [('Direct lineage', 'Values flow into a column.'), ('Indirect lineage', 'Columns that select rows.'), ('RunEvent', 'OpenLineage event for a job run.'), ('Facet', 'Extra metadata on an event.'), ('Dead end', 'Data written but never read.')],
        'configs': [('JOBS', 'lineage.py', 'SQL jobs'), ('NS', 'lineage.py', 'Namespace'), ('AGGREGATES', 'lineage.py', 'Aggregation functions')],
        'practices': ['Avoid SELECT * in governed pipelines.', 'Impact in CI.', 'Expected sources per CDE.', 'List gaps.'],
        'talking': ['Lineage finds data that never arrives.', 'Coarse impact analysis gets ignored.', 'Lineage breaks on names first.']},
    'references': [
        {'title': 'OpenLineage: column level lineage dataset facet', 'url': 'https://openlineage.io/docs/spec/facets/dataset-facets/column_lineage_facet', 'version': 'current', 'note': 'Event format.'},
        {'title': 'Databricks: view data lineage using Unity Catalog', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage', 'version': 'current', 'note': 'Platform lineage.'},
        {'title': 'DataHub: lineage', 'url': 'https://docs.datahub.com/docs/features/feature-guides/lineage', 'version': 'current', 'note': 'Enterprise catalogue.'}],
}
