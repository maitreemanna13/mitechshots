"""Chapter: Business, technical and operational metadata; catalogues and glossaries (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/glossary (Python standard library, sqlite3).
All names and figures are illustrative. Harbour Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'metadata-catalogues-glossaries',
    'title': 'Metadata That Answers Questions: Technical, Business and Operational, Joined in a Catalogue',
    'description': 'Harvest technical metadata automatically, link it to a business glossary, add operational '
                   'metadata from job runs, and measure catalogue coverage and conflicts.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, sqlite3). Figures are illustrative.',
    'lab_minutes': 35,
    'prerequisites': ['Data ownership and stewardship (this module).', 'Metadata-driven data engineering (Module 8).'],
    'objectives': [
        'Distinguish technical, business and operational metadata.',
        'Harvest technical metadata from systems rather than typing it in.',
        'Link glossary terms to physical columns.',
        'Measure catalogue coverage and find glossary conflicts.',
        'Use operational metadata to tell users whether data can be trusted today.',
    ],
    'why': '<p>Harbour Bank has no central metadata. An analyst asked for "active customers" finds a column called <code>active_flag</code> in a table called <code>cust_daily</code>. There is no owner, no definition and no load date shown, and corporate banking uses a different meaning of "active". A catalogue fixes this only if it joins three kinds of metadata.</p>'
           '<p>The lab reads 19 columns straight from a SQLite database, then adds steward annotations and a six-term glossary. Coverage is low: 37% of columns have a description and 32% are linked to a term. It finds a conflict between "Active customer" (retail) and "Active client" (corporate), a term with no owner, and a term with no column. Operational metadata shows that <code>cust_daily</code> was last loaded 216 hours ago against a 24-hour SLA. The first search result for "active customer" is stale, unowned and contested.</p>',
    'roles': ['Data Architect', 'Data Steward', 'Platform Engineer', 'Data Analyst'],
    'outcomes': ['A metadata model with three layers.', 'A coverage dashboard.', 'A glossary conflict list.'],
    'concepts': {
        'simple': ul(
            '<strong>Technical metadata</strong>: what exists: tables, columns, types, files, partitions.',
            '<strong>Business metadata</strong>: what it means: definitions, owners, glossary terms, classifications.',
            '<strong>Operational metadata</strong>: what happened: load times, row counts, job status, quality results, lineage.',
            '<strong>A catalogue</strong> joins all three so people can find data and judge whether to trust it.'),
        'intermediate': '''
<p><strong>Harvest, do not type.</strong> Technical metadata changes with every deployment. Read it from the system: <code>information_schema</code>, Unity Catalog, the Glue Data Catalog, or (in the lab) SQLite\'s <code>PRAGMA table_info</code>. Hand-typed schemas are out of date within weeks.</p>
<p><strong>The glossary.</strong> A business term has a definition, an owner and a status (draft, approved, deprecated). Link terms to columns so a search for a business word finds physical data. In the lab, "Customer" maps to two columns and "Active client" maps to none.</p>
<p><strong>Coverage.</strong> Measure what share of tables have owners, what share of columns have descriptions, and what share are linked to terms. Start with critical data (next chapter); 100% coverage of everything is neither achievable nor useful.</p>''',
        'advanced': '''
<p><strong>Conflicting terms.</strong> Different units often define the same idea in different ways. Normalise synonyms (client means customer) and compare definitions. The fix is a decision, not a merge: either one definition wins, or both stay as different, clearly named terms ("active customer, 90-day transaction" and "active customer, open account"). The council from the operating-model chapter makes that decision.</p>
<p><strong>Operational metadata builds trust.</strong> A search result should show freshness, last row count, quality status and owner. <code>cust_daily</code> looks authoritative but is nine days old; without operational metadata, users cannot tell.</p>
<p><strong>Active metadata.</strong> Metadata can also drive action: a stale critical table raises an alert to its owner, a new column with a PII-like name is sent for classification, and a deprecated term warns the dashboards that use it.</p>''',
        'architect': '''
<p><strong>Metadata architecture.</strong> Harvest technical metadata from each platform (Unity Catalog, Glue, source databases). Hold business metadata in the catalogue and glossary. Collect operational metadata from orchestrators and quality tools, and lineage events using OpenLineage (two chapters on). Expose everything through search and an API.</p>
<p><strong>One system of record per kind.</strong> Unity Catalog owns technical metadata and tags for Databricks assets; a glossary may live in Unity Catalog, DataHub or another catalogue. Avoid two glossaries: sync one direction only.</p>
<p><strong>Make it part of delivery.</strong> A data product is not done until it has an owner, descriptions for key columns, glossary links and a freshness SLA. Check this in CI and block releases that leave critical columns undocumented.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'Three kinds of metadata, one catalogue',
         'caption': 'Search finds a column; the catalogue shows its meaning, owner and freshness together.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ly-t ly-d" class="dg">
<title id="ly-t">Metadata layers</title>
<desc id="ly-d">Technical metadata harvested from databases, business metadata from the glossary and stewards, and operational metadata from job runs all feed the catalogue, which serves search and alerts.</desc>
<rect class="dg-box" x="20" y="20" width="180" height="50"/><text class="dg-txt" x="30" y="42">technical</text><text class="dg-mut" x="30" y="60">harvested: tables, types</text>
<rect class="dg-box" x="20" y="80" width="180" height="50"/><text class="dg-txt" x="30" y="102">business</text><text class="dg-mut" x="30" y="120">glossary, owners</text>
<rect class="dg-box" x="20" y="140" width="180" height="50"/><text class="dg-txt" x="30" y="162">operational</text><text class="dg-mut" x="30" y="180">loads, quality, lineage</text>
<rect class="dg-acc" x="260" y="70" width="150" height="70"/><text class="dg-txt" x="290" y="100">catalogue</text><text class="dg-mut" x="280" y="120">joined by asset</text>
<rect class="dg-box" x="460" y="40" width="160" height="45"/><text class="dg-txt" x="475" y="67">search</text>
<rect class="dg-warn" x="460" y="125" width="160" height="45"/><text class="dg-txt" x="475" y="152">alerts to owners</text>
<line class="dg-line" x1="200" y1="45" x2="260" y2="90"/><line class="dg-line" x1="200" y1="105" x2="260" y2="105"/><line class="dg-line" x1="200" y1="165" x2="260" y2="120"/>
<line class="dg-line" x1="410" y1="95" x2="460" y2="62"/><line class="dg-line" x1="410" y1="115" x2="460" y2="147"/></svg>'''},
        {'id': 'search', 'title': 'What the search for "active customer" should show',
         'caption': 'From the lab: the only match is stale, unowned and contested.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="se-t se-d" class="dg">
<title id="se-t">Search result card</title>
<desc id="se-d">Result cust_daily.active_flag, term Active customer, definition transaction in the last 90 days, owner none, loaded 216 hours ago against a 24-hour SLA, conflict with corporate's Active client.</desc>
<rect class="dg-box" x="20" y="15" width="600" height="120"/>
<text class="dg-txt" x="40" y="42">cust_daily.active_flag</text>
<g class="dg-mut"><text x="40" y="68">term: Active customer (transaction in the last 90 days)</text><text x="40" y="92">owner: none</text><text x="40" y="116">conflicts with: Active client (corporate: any open account)</text></g>
<rect class="dg-warn" x="430" y="30" width="170" height="30"/><text class="dg-txt" x="442" y="50">STALE 216 h / 24 h</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a small catalogue from a real database, a glossary and job runs, then measure coverage and trust.',
        'setup': '<p>Python 3.10 or later; standard library only (sqlite3 is included).</p>',
        'steps': [
            '<strong>Run</strong> <code>python catalog_lab.py</code>. Which metric would you report to the CDO first?',
            '<strong>Add</strong> a column to the DDL. Does it appear without any other change? Why does that matter?',
            '<strong>Link</strong> "Active client" to a column and give "Customer segment" an owner. Re-run.',
            '<strong>Add</strong> the synonym "clients" and a term "Clients". Is it caught?',
            '<strong>Write</strong> the release rule that would have stopped <code>cust_daily</code> shipping without an owner.',
        ],
        'code': [
            tested('catalog.py: harvest, glossary, operational metadata', 'glossary/catalog.py'),
            tested('catalog_lab.py', 'glossary/catalog_lab.py', 'glossary/catalog_lab'),
            tested('test_catalog.py', 'glossary/test_catalog.py'),
        ],
        'verify': ul('19 columns harvested from 4 tables.', 'Coverage: 3/4 tables owned, 37% described, 32% linked.', 'One conflict: Active customer against Active client.', 'cust_daily stale: 216 hours against a 24-hour SLA.'),
        'extend': ul('Harvest from a Delta table with <code>DESCRIBE TABLE</code> on Databricks Free Edition.', 'Add quality status to the search card.'),
    },
    'scenarios': [
        {'id': 'sc-stale', 'title': 'The authoritative-looking table', 'industry': 'Banking', 'kind': 'Trust', 'context': 'Analyst used cust_daily for a board figure.', 'architecture': 'Warehouse with no catalogue.', 'volume': '1.2 M rows.',
         'problem': 'Figure nine days out of date.', 'symptoms': ul('Count disagreed with retail.'), 'impact': 'Board pack corrected.',
         'investigation': ol('Checked load history.'), 'root_cause': 'No operational metadata visible.', 'mitigation': 'Freshness shown on search results.',
         'solution': 'Show freshness, owner and quality status on every catalogue entry; alert owners of stale critical tables.',
         'steps': ol('Collect job runs.', 'Join to assets.', 'Display and alert.'), 'code': snippet('Rule', '''age_hours > sla_hours -> STALE, alert owner''', 'text'),
         'alternatives': ul('Deprecate the table.'), 'tradeoffs': 'Integration work.', 'validation': 'No stale critical tables used.', 'monitoring': 'Freshness.',
         'interview': '"Operational metadata tells you whether to trust data today."'},
        {'id': 'sc-handtyped', 'title': 'The hand-typed data dictionary', 'industry': 'Banking', 'kind': 'Technical metadata', 'context': 'A wiki of table definitions.', 'architecture': 'Wiki.', 'volume': '400 tables.',
         'problem': 'Columns missing and renamed.', 'symptoms': ul('Queries fail against documented columns.'), 'impact': 'Nobody trusts the wiki.',
         'investigation': ol('Compared wiki with information_schema.'), 'root_cause': 'Manual maintenance.', 'mitigation': 'Harvested automatically.',
         'solution': 'Harvest technical metadata nightly; keep only business annotations manual.',
         'steps': ol('Connect harvesters.', 'Migrate annotations.', 'Retire wiki.'), 'code': snippet('Harvest', '''SELECT table_name, column_name, data_type FROM information_schema.columns''', 'sql'),
         'alternatives': ul('Generate docs from dbt.'), 'tradeoffs': 'Harvester per platform.', 'validation': 'Zero drift.', 'monitoring': 'Harvest job.',
         'interview': '"Harvest what machines know; ask people only what they know."'},
        {'id': 'sc-active', 'title': 'Two meanings of active', 'industry': 'Banking', 'kind': 'Glossary', 'context': 'Retail and corporate both define active.', 'architecture': 'Glossary.', 'volume': '2 terms.',
         'problem': 'Different figures.', 'symptoms': ul('Similar term names.'), 'impact': 'Confusion.',
         'investigation': ol('Normalised synonyms.'), 'root_cause': 'No shared decision.', 'mitigation': 'Council review.',
         'solution': 'Either one definition wins or both are renamed to say what they measure.',
         'steps': ol('Detect.', 'Decide.', 'Rename or deprecate.'), 'code': snippet('Detect', '''key = ' '.join(synonyms.get(w, w) for w in term.lower().split())''', 'python'),
         'alternatives': ul('Qualified names.'), 'tradeoffs': 'Change for one unit.', 'validation': 'One meaning per name.', 'monitoring': 'New-term review.',
         'interview': '"A conflict is a decision to make, not a merge to run."'},
    ],
    'questions': [
        Q(1, 'E', 'kinds', 'Conceptual', 'Name the three kinds of metadata with an example of each.', 'What, meaning, events.', 'Technical (column types), business (definition and owner), operational (last load time, row count, job status).', 'Foundations.', 'Social metadata.', 'Treating metadata as only schemas.', 'Three kinds.'),
        Q(2, 'E', 'harvest', 'Multiple choice', 'How should technical metadata be maintained?', 'Automate.', 'Harvested from the systems themselves, on a schedule.', 'Accuracy.', 'Wiki.', 'Hand typing.', 'Harvested.', '#concepts',
          options=['Harvested automatically from the systems', 'Typed into a wiki by engineers', 'Emailed by owners each quarter', 'Not maintained'], answer=0),
        Q(3, 'E', 'glossary', 'Conceptual', 'What does a glossary term need?', 'Fields.', 'Definition, owner, status, and links to the columns that hold it.', 'Glossary.', 'Examples.', 'Definitions without owners.', 'Definition, owner, status, links.'),
        Q(4, 'E', 'operational', 'Conceptual', 'Why show operational metadata on search results?', 'Trust.', 'So users can see whether data is fresh, complete and passing quality checks before they use it.', 'Trust.', 'Separate dashboard.', 'Hiding freshness.', 'Trust today.'),
        Q(5, 'I', 'coverage', 'Scenario', '7 of 19 columns are described and 6 linked. What target do you set?', 'Prioritise.', 'Aim for full coverage of critical data elements first, not all columns; report coverage for critical and other columns separately.', 'Focus.', 'Blanket 80%.', 'Chasing 100% of everything.', 'Critical first.', '#lab'),
        Q(6, 'I', 'conflict', 'Scenario', 'Retail and corporate define "active" differently. What do you do?', 'Decide.', 'Take it to the council: either one definition wins, or both are renamed to say what they measure and linked to the right columns.', 'Glossary.', 'Keep both silently.', 'Merging definitions.', 'Decision, not merge.', '#concepts'),
        Q(7, 'I', 'stale', 'Scenario', 'A table was loaded 216 hours ago with a 24-hour SLA. What should the catalogue do?', 'Active metadata.', 'Mark it stale on search results and alert its owner; if it has no owner, raise a severity-1 register finding.', 'Operations.', 'Nothing.', 'Silent staleness.', 'Flag and alert.', '#lab'),
        Q(8, 'I', 'sql', 'SQL', 'Write a query that lists columns and types for schema "retail" from information_schema.', 'information_schema.', "SELECT table_name, column_name, data_type\nFROM information_schema.columns\nWHERE table_schema = 'retail'\nORDER BY table_name, ordinal_position;", 'Harvest.', 'DESCRIBE TABLE.', 'Typing schemas by hand.', 'Query information_schema.', '#concepts',
          output='table_name | column_name | data_type\naccount    | account_id  | bigint\naccount    | balance     | decimal(18,2)\n...'),
        Q(9, 'A', 'active', 'Scenario', 'Which active-metadata actions would you build first?', 'Value.', 'Stale critical table alerts, new PII-like columns sent for classification, and warnings on dashboards using deprecated terms.', 'Automation.', 'Weekly reports.', 'Passive catalogue.', 'Alerts that drive action.', '#concepts'),
        Q(10, 'A', 'record', 'Scenario', 'Two catalogues both hold a glossary. What is the risk and fix?', 'System of record.', 'Definitions drift. Choose one system of record per kind of metadata and sync one way only.', 'Architecture.', 'Bidirectional sync.', 'Two writable glossaries.', 'One system of record.', '#concepts'),
        Q(11, 'A', 'ci', 'Configuration', 'How do you stop undocumented data products being released?', 'CI check.', 'A CI check fails the release if critical columns lack descriptions or term links, or the product lacks an owner or freshness SLA.', 'Delivery.', 'Manual review.', 'Documenting after release.', 'Block in CI.', '#concepts'),
        Q(12, 'A', 'debug', 'Debugging', 'The harvester shows no columns for a new table. What do you check?', 'Pipeline.', 'Harvest schedule and scope, permissions of the harvester account on the new schema, and whether the table is in a catalogue the harvester reads.', 'Operations.', 'Manual entry.', 'Typing it in.', 'Scope and permissions.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s metadata architecture.', 'Layers.', 'Harvesters per platform into the catalogue; Unity Catalog for Databricks assets and tags; one glossary with council-approved shared terms; operational metadata from orchestrator and quality tools; OpenLineage events; search and API; active alerts; coverage dashboard focused on critical data.', 'Synthesis.', 'Single vendor.', 'Catalogue as a one-off project.', 'Three layers joined.', '#concepts'),
        Q(14, 'X', 'value', 'Open-ended', 'How do you show a catalogue is worth its cost?', 'Outcomes.', 'Measure time to find trusted data, questions answered by search instead of people, incidents caused by stale or misunderstood data, and coverage of critical data.', 'Value.', 'Number of assets.', 'Counting entries.', 'Outcome measures.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which catalogue options fit a Databricks-on-AWS bank?', 'Fit.', 'Unity Catalog for Databricks assets; Glue Data Catalog for AWS-native services; an enterprise catalogue (open source DataHub or OpenMetadata, or a commercial one) to span other platforms and host the glossary. Choose by sources to harvest and who maintains it.', 'Tooling.', 'Build your own.', 'Choosing by features list.', 'Fit to sources.', '#concepts'),
    ],
    'mistakes': [
        M('Hand-typed data dictionaries', 'Quick start.', 'Drift within weeks.', 'Harvest automatically.', 'Very small estates.'),
        M('Catalogue without operational metadata', 'Simpler.', 'Users trust stale data.', 'Show freshness and quality.', 'None.'),
        M('Merging conflicting definitions', 'Avoids argument.', 'Vague terms.', 'Decide or rename.', 'None.'),
        M('Chasing 100% coverage', 'Clear target.', 'Effort on unimportant data.', 'Critical data first.', 'Small estates.')],
    'decision': {'intro': 'Where does each kind of metadata come from?', 'rows': [
        ('Tables, columns, types', 'Harvested from platforms', 'Always current.'),
        ('Definitions, owners', 'Stewards in the catalogue', 'Only people know.'),
        ('Loads, quality, lineage', 'Orchestrator, quality tools, OpenLineage', 'Events.'),
        ('Classifications', 'Scanners plus steward review', 'Scale with checks.')]},
    'assessment': {
        'quiz': [
            Z('Cols', 'Columns harvested in the lab?', ['19', '7', '4', '6'], 'Four tables.'),
            Z('Desc', 'Share of columns described?', ['37%', '32%', '75%', '100%'], '7 of 19.'),
            Z('Conf', 'Which terms conflict?', ['Active customer and Active client', 'Customer and Transaction', 'Account balance and Customer', 'None'], 'Synonyms.'),
            Z('Stale', 'Which table is stale?', ['cust_daily', 'txn', 'customer', 'account'], '216 hours.'),
            Z('Op', 'Load time is which kind of metadata?', ['Operational', 'Technical', 'Business', 'Reference'], 'Events.'),
            Z('Harv', 'How does the lab read columns?', ['PRAGMA table_info', 'A wiki', 'A CSV file', 'Typed lists'], 'From the database.')],
        'assignment': '<p>For one domain you know, harvest technical metadata, write ten glossary terms with owners, link them to columns, add freshness SLAs, and report coverage and conflicts with recommendations.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: harvest 2, glossary 3, operational metadata 2, findings 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Technical, business, operational.', 'Harvest, do not type.', 'Link terms to columns.', 'Show freshness on search.', 'Conflicts need decisions.', 'Critical data first.'],
        'terms': [('Technical metadata', 'Structure: tables, columns, types.'), ('Business metadata', 'Meaning: definitions, owners.'), ('Operational metadata', 'Events: loads, quality, lineage.'), ('Glossary', 'Approved business terms.'), ('Active metadata', 'Metadata that triggers action.')],
        'configs': [('DDL', 'catalog.py', 'Database schema'), ('GLOSSARY', 'catalog.py', 'Terms'), ('RUNS', 'catalog.py', 'Job runs and SLAs')],
        'practices': ['Harvest nightly.', 'One system of record per kind.', 'Owners on every term.', 'Block undocumented releases.'],
        'talking': ['Harvest what machines know.', 'Operational metadata tells you whether to trust data today.', 'A conflict is a decision to make.']},
    'references': [
        {'title': 'Databricks: what is Unity Catalog?', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/', 'version': 'current', 'note': 'Catalogue and tags.'},
        {'title': 'AWS Glue Data Catalog', 'url': 'https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html', 'version': 'current', 'note': 'Harvesting with crawlers.'},
        {'title': 'SQLite: PRAGMA table_info', 'url': 'https://www.sqlite.org/pragma.html#pragma_table_info', 'version': '3.x', 'note': 'Used in the lab.'}],
}
