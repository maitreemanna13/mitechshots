"""Chapter: data fabric and data virtualisation (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/fabric_virtual. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'data-fabric-virtualisation',
    'title': 'Data Fabric and Data Virtualisation',
    'description': 'Answer one question across two systems without copying, count the rows each plan moves, and see what metadata, '
                   'freshness and outages mean.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library only). Pushdown ideas as in federated engines such as Trino.',
    'lab_minutes': 45,
    'prerequisites': ['Data mesh and data contracts (this module). Basic SQL joins.'],
    'objectives': [
        'Tell data fabric, data virtualisation and data mesh apart.',
        'Explain filter pushdown and semi-join pushdown, and why they matter.',
        'Compare a virtual answer with a copy on freshness, source load and availability.',
        'Use metadata to find personal data and the views a source change would break.',
        'Decide when virtualisation is the right tool and when a copy is.',
    ],
    'why': '<p>Meridale\'s finance team wants revenue from Irish customers. Customers live in the CRM, invoices in billing, and building a pipeline takes six weeks. A virtualisation product promises the answer today, without copying anything. That promise is true, with conditions.</p>'
           '<p>In the lab one question is answered four ways. The answer is the same each time, but the number of rows moved ranges from 12,000 to 101. A dashboard turns one question into 240 queries a day on the billing system. And when billing is down, the virtual answer is gone while last night\'s copy still answers. A data fabric adds metadata on top: it finds the e-mail column and the two views that break when the CRM renames a column.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Data Engineer', 'Head of Data'],
    'outcomes': ['A clear use for virtualisation and a clear limit.', 'A way to estimate source load before going live.', 'Metadata that warns before a change breaks reports.'],
    'concepts': {
        'simple': ul(
            '<strong>Data virtualisation</strong>: a layer that answers queries by reading the source systems at query time, without copying the data first.',
            '<strong>Federated query</strong>: one query that reads from several systems and combines the results.',
            '<strong>Pushdown</strong>: sending a filter or calculation to the source, so that less data crosses the network.',
            '<strong>Data fabric</strong>: an architecture that connects many data sources through shared metadata, so that data can be found, governed and integrated. Virtualisation is one of its tools.',
            '<strong>Active metadata</strong>: metadata that is collected automatically and used to act, for example to mark personal data or warn of a breaking change.'),
        'intermediate': '''
<p><strong>Four plans for one question.</strong> Without pushdown the layer pulls all 2,000 customers and 10,000 invoices: 12,000 rows. Pushing the country filter to the CRM brings 100 customers, but still all invoices: 10,100. Sending the 100 customer numbers to billing and letting billing add up the amounts brings 100 rows and 1 sum: 101. The answer, 51,502 pence, is the same each time.</p>
<p><strong>Pushdown depends on the source.</strong> A database can filter and sum. A file store or a simple API may not, and then the layer must pull everything. Before you promise fast answers, check what each connector can push down, and read the plan of the query.</p>
<p><strong>Fabric versus mesh.</strong> Both deal with data spread over many places. A mesh is an organisational idea: domains own data products. A fabric is a technical idea: shared metadata and integration services connect sources, whoever owns them. They can be combined: a fabric can be the platform under a mesh.</p>''',
        'advanced': '''
<p><strong>Freshness, load and availability.</strong> The virtual answer includes an invoice added a minute ago, and the copy from last night does not: 56,502 against 51,502. That is the main advantage. The cost is that every question reaches the source. A dashboard that refreshes every two minutes for eight hours sends 240 queries to billing, a system built for invoicing, not reporting. And when billing is down for maintenance, the virtual answer fails, while the copy still answers with last night\'s figure.</p>
<p><strong>Caching is a copy with a timer.</strong> Most virtualisation products can cache results. That reduces load, and brings back staleness. Decide the acceptable age for each view, and say it on the dashboard.</p>
<p><strong>Metadata that acts.</strong> The catalogue in the lab reads the sources' own descriptions and marks e-mail as personal. When the CRM renames country to country_code, a comparison with the views shows that irish_revenue and mailing_list will break, before anyone opens a report. Real products collect much more: query logs, lineage, usage, quality scores. The value lies in using it to warn and to enforce, not only to list.</p>''',
        'architect': '''
<p><strong>Good uses of virtualisation.</strong> Questions that need current data and are asked rarely. Exploring a new source before building a pipeline. Combining a small reference table with a large store. Giving a single access point with one set of permissions over many systems. Hiding a migration: the view stays while the source behind it changes.</p>
<p><strong>Poor uses.</strong> Heavy, repeated reporting on operational systems. Joins of two large tables in different systems with no pushdown. History, because most sources keep only the current state. Anything that must work when a source is down.</p>
<p><strong>Ask four questions per view.</strong> How fresh must it be? How often will it be asked? What can each source push down? What happens when a source is down? If the answers are "a day", "often", "little" and "it must still work", copy the data.</p>
<p><strong>Be careful with "fabric" as a product.</strong> Vendors use the word for very different things. Judge what you are offered by the capabilities you need: catalogue, lineage, access control across sources, federated query, integration. Most organisations build a fabric from several tools, and a catalogue with good metadata is often the most valuable first part.</p>''',
    },
    'diagrams': [
        {'id': 'plans', 'title': 'Rows moved for the same answer',
         'caption': 'From the lab: revenue from Irish customers. The answer is 51,502 pence each time.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="fp-t fp-d" class="dg">
<title id="fp-t">Three query plans across two systems</title>
<desc id="fp-d">Without pushdown, 12,000 rows move. With the country filter pushed to the CRM, 10,100 rows move. With the customer numbers sent to billing and the sum calculated there, 101 rows move.</desc>
<g class="dg-box"><rect x="10" y="20" width="205" height="160" rx="4"/></g><rect class="dg-warn" x="225" y="30" width="400" height="38" rx="4"/><rect class="dg-warn" x="225" y="80" width="340" height="38" rx="4"/><rect class="dg-acc" x="225" y="130" width="40" height="38" rx="4"/>
<g class="dg-txt"><text x="22" y="46">CRM: 2,000 customers</text><text x="22" y="70">100 in Ireland</text><text x="22" y="110">billing: 10,000 invoices</text><text x="22" y="150">one question</text><text x="237" y="54">no pushdown: 12,000 rows</text><text x="237" y="104">filter pushed: 10,100 rows</text><text x="280" y="154">filter and keys pushed: 101 rows</text></g></svg>'''},
        {'id': 'tradeoff', 'title': 'Virtual answer or copy',
         'caption': 'From the lab: the same question with a new invoice, a busy dashboard and a source outage.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="vc-t vc-d" class="dg">
<title id="vc-t">Virtual answer compared with a nightly copy</title>
<desc id="vc-d">The virtual answer is current, 56,502 pence, puts 240 queries a day on billing and fails when billing is down. The copy from last night shows 51,502 pence, puts no load on billing during the day and still answers during the outage.</desc>
<rect class="dg-acc" x="10" y="15" width="300" height="170" rx="4"/><rect class="dg-box" x="330" y="15" width="300" height="170" rx="4"/>
<g class="dg-txt"><text x="22" y="40">virtual, read at query time</text><text x="342" y="40">copy from last night</text></g>
<g class="dg-mut"><text x="22" y="72">current: 56,502</text><text x="22" y="102">240 queries a day on billing</text><text x="22" y="132">billing down: no answer</text><text x="22" y="162">no pipeline to build</text><text x="342" y="72">a day old: 51,502</text><text x="342" y="102">no load during the day</text><text x="342" y="132">billing down: still answers</text><text x="342" y="162">pipeline to build and run</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Answer one question across two systems in four ways, and compare rows moved, freshness, source load and availability.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>sources.py</code>. Each source counts the rows it sends and the queries it receives.',
            '<strong>Run</strong> <code>python fabric_lab.py</code>. Why is the answer the same in part 1 while the rows moved differ so much?',
            '<strong>Semi-join pushdown</strong> sends 100 customer numbers to billing. In which direction do these move, and when would the list be too long?',
            '<strong>Part 3</strong>: who pays for 240 queries a day? Ask how the billing team would feel about it.',
            '<strong>Part 4</strong>: what would you show on the dashboard while billing is down?',
            '<strong>Part 5</strong>: add a phone column to the CRM. Does the catalogue mark it? Add a view that uses it, then rename the column.',
        ],
        'code': [
            tested('sources.py: two systems behind connectors', 'fabric_virtual/sources.py'),
            tested('layer.py: query plans, copy and catalogue', 'fabric_virtual/layer.py'),
            tested('fabric_lab.py', 'fabric_virtual/fabric_lab.py', 'fabric_virtual/fabric_lab'),
            tested('test_fabric.py', 'fabric_virtual/test_fabric.py'),
        ],
        'verify': ul('All three plans answer 51,502.', 'Rows moved: 12,000, 10,100 and 101.', 'After a new invoice: virtual 56,502, copy 51,502.', 'The rename breaks irish_revenue and mailing_list, not invoice_count.'),
        'extend': ul('Add a cache with a maximum age, and count queries and stale answers for different ages.', 'Write the views into the catalogue as lineage and draw who depends on which column.'),
    },
    'scenarios': [
        {'id': 'sc-month-end', 'title': 'The month-end slowdown', 'industry': 'Retail', 'kind': 'Source load', 'context': 'Finance dashboards read billing through a virtual layer.', 'architecture': 'Virtual views over the billing database, no cache.', 'volume': 'Illustrative.',
         'problem': 'At month end, invoicing ran slowly.', 'symptoms': ul('The billing database was busy with long reads.', 'The reads came from the virtual layer.'), 'impact': 'Invoices went out a day late.',
         'investigation': ol('Read the query log of billing.', 'Found dashboards refreshing every two minutes, each joining invoices with customers.'), 'root_cause': 'Repeated reporting ran on an operational system.', 'mitigation': 'Cached the views for one hour at month end.',
         'solution': 'Invoices are copied every hour into the warehouse. The virtual layer now reads the copy for dashboards and the source only for single, current lookups.',
         'steps': ol('Count queries per view.', 'Agree an acceptable age.', 'Copy what is read often.', 'Keep virtual access for rare, current questions.'), 'code': snippet('Queries per view in the last day', '''SELECT view_name, count(*) AS queries, sum(rows_read) AS rows_read
FROM virtual_query_log
WHERE started_at >= now() - INTERVAL '1' DAY
GROUP BY view_name
ORDER BY queries DESC;'''),
         'alternatives': ul('A read replica of billing.', 'Change data capture into the warehouse.'), 'tradeoffs': 'Dashboards are up to an hour old.', 'validation': 'Load on billing at the next month end.', 'monitoring': 'Source queries per hour by view.',
         'interview': '"The dashboard was fast because billing did the work."'},
        {'id': 'sc-no-pushdown', 'title': 'The join that pulled a table', 'industry': 'Telecoms', 'kind': 'Pushdown', 'context': 'A view joined call records in a file store with a customer table in a database.', 'architecture': 'Federated query engine over object storage and a database.', 'volume': 'Illustrative.',
         'problem': 'One query took hours and filled the engine memory.', 'symptoms': ul('The plan showed a full scan of call records.', 'The filter on the customer segment was applied at the end.'), 'impact': 'Other users waited.',
         'investigation': ol('Read the query plan.', 'Saw that the filter could not be pushed into the files because they were not partitioned by segment.'), 'root_cause': 'The plan assumed pushdown that the source could not do.', 'mitigation': 'Limited the view to one month.',
         'solution': 'Call records were stored in a table format with partitions by date, and the view requires a date filter. The engine can now skip most files.',
         'steps': ol('Read the plan before going live.', 'Check what each connector can push down.', 'Store large sources so filters can be applied.', 'Require filters on large views.'), 'code': tested('Three plans and their rows', 'fabric_virtual/layer.py'),
         'alternatives': ul('A nightly aggregate of call records.'), 'tradeoffs': 'Users must give a date range.', 'validation': 'Rows read before and after.', 'monitoring': 'Rows read per query.',
         'interview': '"We assumed the filter went to the data. It came back with the data."'},
        {'id': 'sc-rename', 'title': 'The rename a catalogue caught', 'industry': 'Banking', 'kind': 'Active metadata', 'context': 'A catalogue scanned all sources every night.', 'architecture': 'Catalogue with lineage over virtual views and pipelines.', 'volume': 'Illustrative.',
         'problem': 'A source team planned to rename a column used by 14 reports.', 'symptoms': ul('The change was in a release note.'), 'impact': 'None, because it was caught.',
         'investigation': ol('The nightly scan of the test system found the new name.', 'Lineage listed the views and reports using the old one.'), 'root_cause': 'Nothing failed. The point is that metadata was used to act.', 'mitigation': 'The release waited a week.',
         'solution': 'The catalogue compares the test system with production every night and sends the owners of affected views a list before the release.',
         'steps': ol('Scan test and production.', 'Compare columns.', 'Follow lineage to views and reports.', 'Tell the owners.'), 'code': tested('Views broken by a change', 'fabric_virtual/layer.py'),
         'alternatives': ul('Data contracts for the source.'), 'tradeoffs': 'Scans add some load on test systems.', 'validation': 'Rename a column in test and check the warning.', 'monitoring': 'Warnings per release.',
         'interview': '"Metadata that only describes is a list. Metadata that warns is a fabric."'},
    ],
    'questions': [
        Q(1, 'E', 'virtualisation', 'Conceptual', 'What is data virtualisation?', 'Copy or not?', 'A layer that answers queries by reading the source systems at query time, so that users see one set of views without the data being copied first.', 'It trades building pipelines for load and dependence on the sources.', 'None needed.', 'Thinking no data moves: it moves at query time.', 'Read where it lives, when asked.'),
        Q(2, 'E', 'pushdown', 'Multiple choice', 'What does filter pushdown do?', 'Where does the filter run?', 'It runs the filter in the source, so fewer rows are sent.', 'Less data crosses the network.', 'None needed.', 'Assuming every source can do it.', 'Filter where the data is.', '#lab',
          options=['It runs the filter in the source, so fewer rows are sent', 'It copies the source first', 'It caches results', 'It encrypts the filter'], answer=0),
        Q(3, 'E', 'fabric-mesh', 'Conceptual', 'How is a data fabric different from a data mesh?', 'Technology or organisation?', 'A fabric is a technical architecture that connects sources through shared metadata and integration services. A mesh is an organisational model in which domains own data products. A fabric can serve as the platform of a mesh.', 'They answer different questions.', 'None needed.', 'Treating them as rival products.', 'Fabric connects, mesh assigns ownership.'),
        Q(4, 'E', 'fresh', 'Conceptual', 'What is the main advantage of a virtual answer over a nightly copy?', 'Time.', 'It is current: it includes changes made a moment ago, and there is no pipeline to build first.', 'Freshness and speed of delivery.', 'Change data capture can also give fresh copies.', 'Ignoring the cost to the source.', 'Current, without a pipeline.'),
        Q(5, 'I', 'rows', 'Scenario', 'A virtual query joins 2,000 customers in one system with 10,000 invoices in another. How can it move only about 100 rows?', 'Send the keys.', 'Push the country filter to the customer system, send the matching customer numbers to the invoice system, and let it calculate the sum. Only the matching keys and one result move.', 'Each step reduces what moves.', 'Copy the small table next to the large one.', 'Pulling both tables and joining in the layer.', 'Filter first, send keys, sum at source.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'virtual_query_log(view_name, started_at, rows_read). Find the three views with the most queries in the last day, with their rows read.', 'Group and limit.', "SELECT view_name, count(*) AS queries, sum(rows_read) AS rows_read\nFROM virtual_query_log\nWHERE started_at >= datetime('now', '-1 day')\nGROUP BY view_name\nORDER BY queries DESC\nLIMIT 3;", 'Frequent views are candidates for a copy or cache.', 'Use the source database log instead.', 'Looking only at slow queries, not frequent ones.', 'Count before you copy.', '#scenarios',
          output="With 240 queries of 1 row for irish_revenue and 2 queries of 50 rows for mailing_list in the last day: ('irish_revenue', 240, 240) and ('mailing_list', 2, 100)."),
        Q(7, 'I', 'coding', 'Coding', 'views maps a view name to the list of columns it uses, and existing is a set of columns. Return the views that would break, with their missing columns.', 'Filter twice.', "def broken_by(views, existing):\n    return {v: [c for c in cols if c not in existing]\n            for v, cols in views.items() if any(c not in existing for c in cols)}", 'Lineage plus the current columns gives the impact.', 'A query on the catalogue tables.', 'Only checking views by name.', 'Compare uses with what exists.', '#lab',
          output="broken_by({'a': ['x', 'y'], 'b': ['x']}, {'x'}) returns {'a': ['y']}."),
        Q(8, 'I', 'outage', 'Scenario', 'The billing system is down for four hours of maintenance. What happens to virtual reports and what do you do about it?', 'No source, no answer.', 'Virtual reports that read billing fail. Either cache with a visible age, or serve those reports from a copy. Tell users which reports depend on which source, and plan maintenance with them.', 'Virtual views share the availability of their sources.', 'A read replica that stays up.', 'Promising reports that cannot fail.', 'A view is only as available as its sources.', '#lab'),
        Q(9, 'A', 'choose', 'Architecture design', 'Finance wants five dashboards on billing, refreshed every two minutes. Virtual or copied? Explain.', 'Four questions.', 'Copied. They are read often, they need history and trends, billing should not carry reporting load, and they should work when billing is down. Hourly or change-data-capture copies are fresh enough for most finance views. Keep virtual access for rare lookups of single current invoices.', 'Frequency and availability decide.', 'A cache with a short age.', 'Choosing by what is fastest to build.', 'Often read means copy.', '#concepts'),
        Q(10, 'A', 'plan', 'Debugging', 'A federated query is slow and the engine runs out of memory. What do you look at first?', 'Read the plan.', 'The query plan: which filters and joins were pushed to each source, and how many rows each scan returned. Usually one source returned far more rows than needed because it could not filter, or the join ran in the engine on two large inputs.', 'The plan shows where the rows come from.', 'Partition the large source so filters apply.', 'Adding memory first.', 'Find the scan that returned too much.', '#scenarios'),
        Q(11, 'A', 'metadata', 'Scenario', 'What would make a catalogue "active" rather than a list?', 'It acts.', 'It collects metadata automatically and uses it: marks personal data and applies access rules, warns owners of views before a source change breaks them, flags data that nobody reads, shows quality results where people search.', 'Value lies in action, not description.', 'Data contracts for the most important sources.', 'Measuring the number of catalogued tables.', 'Metadata that warns and enforces.', '#concepts'),
        Q(12, 'A', 'security', 'Technology selection', 'A virtual layer offers one access point to 30 systems. What are the security benefits and risks?', 'One door.', 'Benefits: one place to apply permissions, masking and auditing across systems. Risks: one place that can reach everything; its service accounts often have broad rights in each source; a mistake exposes all of them. Use pass-through identity where possible, least privilege per source and full audit.', 'A single door must be well guarded.', 'Separate layers per sensitivity level.', 'One powerful service account for all sources.', 'One door, guarded well.', '#concepts'),
        Q(13, 'X', 'migration', 'Architecture design', 'How could virtualisation help move reports from an old warehouse to a lakehouse?', 'Keep the names.', 'Put views with the old names in the virtual layer. At first they read the old warehouse. Move one subject area at a time to the lakehouse and point its views there, comparing results before switching. Reports do not change, and the old system can be switched off when no view reads it.', 'The layer hides where data lives.', 'Rewrite all reports at once.', 'Leaving the layer in place forever with no owner.', 'Same names, moving source.', '#concepts'),
        Q(14, 'X', 'vendor', 'Open-ended', 'A vendor offers a "data fabric" that will "connect all your data with no movement". How do you assess the claim?', 'Ask for specifics.', 'Ask which capabilities it provides: catalogue, lineage, access control, federated query, integration. Test pushdown with our real sources and our largest joins. Measure source load for a realistic dashboard. Ask what happens when a source is down. "No movement" usually means movement at query time.', 'Claims must be tested against real workloads.', 'A short proof of concept with our hardest query.', 'Judging by the demo data.', 'Test with our sources and our worst query.', '#concepts'),
        Q(15, 'X', 'combine', 'Open-ended', 'Describe a sensible combination of copies and virtualisation for an organisation with 50 sources.', 'Each where it fits.', 'Copy the sources behind frequent reporting, history and machine learning into the lakehouse, with contracts. Use virtualisation for rare current lookups, for exploring new sources before a pipeline is worth it, and to keep names stable during migrations. Put one catalogue over both, with lineage and access rules.', 'Neither alone fits all needs.', 'Copy everything and accept the pipelines.', 'Choosing one style for all 50 sources.', 'Copy the frequent, virtualise the rare, catalogue all.', '#concepts'),
    ],
    'mistakes': [
        M('Reporting on operational systems', 'It is quick to set up.', 'Source systems slow down.', 'Copy what is read often.', 'Rare, single lookups.'),
        M('Assuming pushdown', 'Plans are not read.', 'Queries pull whole tables.', 'Read the plan; check connector abilities.', 'Small tables.'),
        M('Forgetting outages', 'Sources are usually up.', 'Reports fail with their source.', 'Cache or copy what must stay available.', 'Views where a failure is acceptable.'),
        M('A catalogue as a list', 'Filling it looks like progress.', 'Nobody uses it, it ages.', 'Use metadata to warn and enforce.', 'None.')],
    'decision': {'intro': 'Virtual or copied?', 'rows': [
        ('Rare question that needs current data', 'Virtual', 'Fresh, little load.'),
        ('Dashboard refreshed every few minutes', 'Copy or cache', 'Protects the source.'),
        ('History and trends', 'Copy', 'Sources keep the current state.'),
        ('Must work during source outages', 'Copy', 'Virtual shares the outage.'),
        ('Exploring a new source', 'Virtual first', 'Build a pipeline when it is used.')]},
    'assessment': {
        'quiz': [
            Z('Rows', 'How many rows did semi-join pushdown move in the lab?', ['101', '12,000', '10,100', '0'], '100 customer numbers and one sum.'),
            Z('Answer', 'Why did all plans give the same answer?', ['Pushdown changes where work happens, not the result', 'They used the same cache', 'The copy was used', 'By chance'], 'Only the place of the work differs.'),
            Z('Fresh', 'After a new invoice, what did the copy show?', ['The old total, 51,502', 'The new total', 'An error', 'Nothing'], 'It was made last night.'),
            Z('Load', 'How many queries did the dashboard send to billing in a working day?', ['240', '1', '30', '8'], 'Every two minutes for eight hours.'),
            Z('Outage', 'With billing down, which still answered?', ['The copy', 'The virtual view', 'Both', 'Neither'], 'The copy does not need billing.'),
            Z('Fabric', 'What is a data fabric mainly about?', ['Connecting sources through shared metadata and integration services', 'Domain ownership', 'One big database', 'Streaming only'], 'Metadata is its core.')],
        'assignment': '<p>Choose two systems you know that are often combined. Build small versions of them, answer one question in at least three ways, and count rows and queries. Estimate the source load of a realistic dashboard. Decide for three views whether they should be virtual or copied, using freshness, frequency, pushdown and availability, and add a catalogue check that finds personal data and the views a rename would break.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: working plans with counts 3, load estimate 2, decisions with reasons 3, metadata check 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Virtual means data moves at query time.', 'Filter first, send keys, sum at the source.', 'Often read means copy.', 'A view is as available as its sources.', 'Metadata should warn and enforce.'],
        'terms': [('Data virtualisation', 'Answering queries from sources at query time.'), ('Federated query', 'One query over several systems.'), ('Pushdown', 'Work sent to the source.'), ('Data fabric', 'Sources connected through shared metadata.'), ('Active metadata', 'Metadata used to act.')],
        'configs': [('Plan check', 'rows returned per source scan', 'Before going live'), ('Cache age', 'per view, shown to users', 'A copy with a timer'), ('Catalogue scan', 'nightly, test and production', 'Warns before release')],
        'practices': ['Count queries per view.', 'Read plans for large joins.', 'Show the age of cached answers.'],
        'talking': ['The dashboard was fast because billing did the work.', 'We assumed the filter went to the data. It came back with the data.', 'Metadata that only describes is a list. Metadata that warns is a fabric.']},
    'references': [
        {'title': 'Trino documentation: pushdown', 'url': 'https://trino.io/docs/current/optimizer/pushdown.html', 'version': 'current', 'note': 'Which operations a federated engine can send to connectors.'},
        {'title': 'Trino documentation: connectors', 'url': 'https://trino.io/docs/current/connector.html', 'version': 'current', 'note': 'One engine, many sources, each with its own abilities.'},
        {'title': 'Data Mesh Principles and Logical Architecture (Zhamak Dehghani)', 'url': 'https://martinfowler.com/articles/data-mesh-principles.html', 'version': '2020', 'note': 'For the difference between an organisational and a technical answer.'}],
}
