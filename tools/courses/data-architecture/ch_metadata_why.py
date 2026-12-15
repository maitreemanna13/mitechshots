"""Chapter: why metadata-driven, generic frameworks versus bespoke pipelines (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/metadata_why. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'why-metadata-driven',
    'title': 'Why Metadata-Driven: Generic Frameworks versus Bespoke Pipelines',
    'description': 'Load six sources with six hand-written pipelines and with one generic loader, count where changes must be made, '
                   'and see where frameworks go wrong.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 35,
    'prerequisites': ['Python functions and SQL INSERT. Medallion architecture (Module 7) helps.'],
    'objectives': [
        'Explain what "metadata-driven" means for data pipelines.',
        'Show how copied pipelines drift apart, with evidence from code.',
        'Count where a change must be made in each approach.',
        'Recognise when a framework grows too many flags, and what to do instead.',
        'Decide when a bespoke pipeline is still the right choice.',
    ],
    'why': '<p>Calder Mutual, an insurer, loads data from about 100 source systems. Over ten years each was given its own pipeline, usually by copying the last one and changing a few lines. Today a simple request ("add a load timestamp to every table") is a project of several weeks, and nobody can say which pipelines trim text, which write an audit row and which do neither.</p>'
           '<p>A metadata-driven framework turns this around: one tested loader, and a table that describes each source. This chapter shows why that helps, with six sources and real code, and also where it goes wrong: when every special case becomes another yes/no flag, a framework can be harder to test than the pipelines it replaced.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer', 'Engineering Manager'],
    'outcomes': ['Evidence for or against a framework, from your own code.', 'A rule for what goes into metadata and what into code.', 'A first generic loader.'],
    'concepts': {
        'simple': ul(
            '<strong>Metadata</strong>: data that describes other data or processes: source names, columns, keys, schedules, rules.',
            '<strong>Bespoke pipeline</strong>: code written for one source.',
            '<strong>Metadata-driven framework</strong>: generic code that reads a description of each source from a table or file and acts on it.',
            '<strong>Configuration drift</strong>: copies of the same logic that slowly become different.',
            '<strong>Extension point</strong>: a planned place where special code can be plugged in without changing the framework.'),
        'intermediate': '''
<p><strong>What drift looks like.</strong> In the lab six bespoke functions load six sources. Two forgot to trim text, so three names carry stray spaces. One never writes an audit row. No single function is wrong in an obvious way, and no review would see all six together. The generic loader trims and audits every table because there is only one place where that happens.</p>
<p><strong>Count the places.</strong> The bespoke code creates tables in 6 places and writes the audit in 5. The framework does each in 1. A rule such as "add a load timestamp" or "fix a bug in the insert" is one change instead of six, and with 100 sources one instead of 100.</p>
<p><strong>Adding a source.</strong> The seventh source in the lab is one metadata row. It is trimmed and audited at once, because it uses the same tested code. That is the main promise: new sources become configuration, not development.</p>''',
        'advanced': '''
<p><strong>The flag trap.</strong> Real sources differ: date formats, decimal commas, header rows, encodings, paging APIs, XML. If each difference becomes a yes/no flag on one loader, the combinations grow fast: 3 flags give 8 combinations, 12 give 4,096. Nobody tests 4,096 paths, so some combinations break in production. Split the work into a few reader plug-ins instead, one per kind of source, each with its own small set of options: 12 options spread over 4 readers give 32 combinations to test.</p>
<p><strong>Metadata says what, code says how.</strong> Good metadata names things and chooses between tested behaviours: which source, which key, which reader, which quality rules. It should not hold code: SQL fragments, expressions and hooks in metadata are untested programs hidden in a table. When a source needs truly special logic, write it as a plug-in with tests, and let metadata choose it by name.</p>
<p><strong>The framework is a product.</strong> It needs an owner, versions, tests, documentation and a way to roll out changes safely, because one bug now affects every source. That is the price of "one place".</p>''',
        'architect': '''
<p><strong>When it pays.</strong> Many sources that are similar in shape (tables, files, topics), loaded in similar ways, by a team that also has to keep them running. That describes most ingestion and much of the bronze-to-silver work. It pays less for business transformations, where each model has its own logic and a tool such as dbt already gives structure.</p>
<p><strong>When bespoke is right.</strong> A handful of sources; one source so unusual that generalising it would distort the framework; a short-lived migration; a proof of concept. Write these as plain, tested code, and do not force them into metadata.</p>
<p><strong>Start from what exists.</strong> Before building, compare your existing pipelines: what do they share, where have they drifted, which differences are real? The answer tells you the first readers and the first metadata columns. Build the framework for the common 80% and leave the rest bespoke until a pattern appears in three or more sources.</p>
<p><strong>Measure the benefit.</strong> Time to onboard a source, number of places a common change touches, share of sources with audit and quality checks, incidents caused by framework changes. If onboarding still takes weeks, the framework has moved the work, not removed it.</p>''',
    },
    'diagrams': [
        {'id': 'shape', 'title': 'Six pipelines or one loader and six rows',
         'caption': 'From the lab: copied code drifted; the generic loader treats every source the same way.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="mw-t mw-d" class="dg">
<title id="mw-t">Bespoke pipelines compared with a metadata-driven loader</title>
<desc id="mw-d">Left: six separate pipelines, two without trimming and one without audit. Right: one loader that reads six metadata rows; every table is trimmed and audited, and a seventh source is one more row.</desc>
<rect class="dg-warn" x="10" y="20" width="300" height="175" rx="4"/><rect class="dg-acc" x="330" y="20" width="300" height="175" rx="4"/>
<g class="dg-txt"><text x="22" y="44">bespoke: 6 pipelines</text><text x="342" y="44">metadata-driven: 1 loader</text></g>
<g class="dg-box"><rect x="22" y="58" width="85" height="28" rx="3"/><rect x="117" y="58" width="85" height="28" rx="3"/><rect x="212" y="58" width="85" height="28" rx="3"/><rect x="22" y="96" width="85" height="28" rx="3"/><rect x="117" y="96" width="85" height="28" rx="3"/><rect x="212" y="96" width="85" height="28" rx="3"/><rect x="342" y="58" width="120" height="66" rx="3"/><rect x="480" y="58" width="138" height="66" rx="3"/></g>
<g class="dg-mut"><text x="30" y="77">policies</text><text x="125" y="77">claims</text><text x="220" y="77">brokers</text><text x="30" y="115">payments</text><text x="125" y="115">agents</text><text x="220" y="115">regions</text><text x="352" y="86">load()</text><text x="352" y="106">tested once</text><text x="490" y="80">6 metadata rows</text><text x="490" y="100">+1 row: products</text><text x="22" y="150">no trim: brokers, regions</text><text x="22" y="172">no audit: payments</text><text x="342" y="150">all trimmed</text><text x="342" y="172">all audited</text></g>
<g class="dg-line"><line x1="462" y1="91" x2="480" y2="91"/></g></svg>'''},
        {'id': 'flags', 'title': 'Flags multiply, plug-ins add',
         'caption': 'From the lab: the same 12 options as flags on one loader, or spread over four reader plug-ins.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="fl-t fl-d" class="dg">
<title id="fl-t">Combinations to test</title>
<desc id="fl-d">Three yes/no flags on one loader give 8 combinations, six give 64, twelve give 4,096. The same twelve options split over four reader plug-ins of three options each give 32 combinations.</desc>
<g class="dg-txt"><text x="10" y="34">3 flags</text><text x="10" y="68">6 flags</text><text x="10" y="102">12 flags</text><text x="10" y="146">4 plug-ins x 3</text></g>
<rect class="dg-box" x="130" y="22" width="6" height="16"/><rect class="dg-box" x="130" y="56" width="12" height="16"/><rect class="dg-warn" x="130" y="90" width="480" height="16"/><rect class="dg-acc" x="130" y="134" width="8" height="16"/>
<g class="dg-mut"><text x="146" y="35">8</text><text x="152" y="69">64</text><text x="520" y="124">4,096</text><text x="148" y="147">32</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Load six sources with bespoke code and with one generic loader, and measure drift and places to change.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>bespoke.py</code> as if you had inherited it. Which differences between the six functions are deliberate?',
            '<strong>Read</strong> <code>framework.py</code>. What does a metadata row contain, and what does it not?',
            '<strong>Run</strong> <code>python why_lab.py</code>. Which bespoke drift would you notice first in production?',
            '<strong>Add a load timestamp</strong> to every table in both versions. Count the lines you changed.',
            '<strong>Add an eighth source</strong> that uses a decimal comma. Would you add a flag or a reader? Why?',
            '<strong>Write down</strong> three kinds of source at your work that a single loader could not handle well.',
        ],
        'code': [
            tested('sources.py: seven source extracts', 'metadata_why/sources.py'),
            tested('bespoke.py: six copied pipelines', 'metadata_why/bespoke.py'),
            tested('framework.py: one loader and its metadata', 'metadata_why/framework.py'),
            tested('why_lab.py', 'metadata_why/why_lab.py', 'metadata_why/why_lab'),
            tested('test_why.py', 'metadata_why/test_why.py'),
        ],
        'verify': ul('Both approaches load the same number of rows per table.', 'Bespoke: 5 of 6 tables audited, 3 names with stray spaces; framework: 6 of 6, none.', 'Bespoke creates tables in 6 places and audits in 5; the framework in 1 each.', 'The seventh source is audited and trimmed with one metadata row.'),
        'extend': ul('Move the metadata into a SQLite table and read it from there.', 'Add a reader plug-in for JSON lines and let the metadata choose it by name.'),
    },
    'scenarios': [
        {'id': 'sc-timestamp', 'title': 'A load timestamp that took six weeks', 'industry': 'Insurance', 'kind': 'Maintenance', 'context': 'Auditors asked for a load timestamp on every table.', 'architecture': 'About 100 bespoke pipelines in three languages.', 'volume': 'Illustrative.',
         'problem': 'The change took six weeks and still missed tables.', 'symptoms': ul('Each pipeline built tables differently.', 'Some were owned by people who had left.'), 'impact': 'An audit finding stayed open.',
         'investigation': ol('Searched all code for table creation: 140 places.'), 'root_cause': 'The same responsibility was repeated in every pipeline.', 'mitigation': 'Added the column in a view layer.',
         'solution': 'A generic loader for the 80 similar sources, with load timestamp, audit and trimming in one place. The remaining 20 stay bespoke but call the same audit function.',
         'steps': ol('Find shared behaviour.', 'Build one loader for it.', 'Migrate similar sources.', 'Share helpers with the rest.'), 'code': tested('One loader', 'metadata_why/framework.py'),
         'alternatives': ul('A shared library without metadata.'), 'tradeoffs': 'A framework bug now affects 80 sources.', 'validation': 'One change, all tables.', 'monitoring': 'Sources not using the framework.',
         'interview': '"The request was one line. The code had it in 140 places."'},
        {'id': 'sc-flags', 'title': 'The loader with 40 flags', 'industry': 'Banking', 'kind': 'Framework design', 'context': 'A framework had grown for five years.', 'architecture': 'One loader with 40 options in a configuration table.', 'volume': 'Illustrative.',
         'problem': 'Small changes broke unrelated sources.', 'symptoms': ul('Options interacted in unexpected ways.', 'Tests covered a fraction of combinations.'), 'impact': 'Teams were afraid to change the framework.',
         'investigation': ol('Grouped options by kind of source.', 'Found most options applied to only one kind.'), 'root_cause': 'Every special case had been added as a flag on one loader.', 'mitigation': 'Froze the framework.',
         'solution': 'Five reader plug-ins (delimited files, JSON, database tables, APIs, topics), each with its own options and tests. Metadata chooses the reader by name.',
         'steps': ol('Group options by source kind.', 'Split into readers.', 'Test each reader alone.', 'Choose the reader in metadata.'), 'code': snippet('Choosing a reader by name', '''READERS = {'delimited': read_delimited, 'json_lines': read_json_lines, 'table': read_table}

def read(meta):
    return READERS[meta['reader']](**meta['reader_options'])''', 'python'),
         'alternatives': ul('Separate small frameworks per source kind.'), 'tradeoffs': 'More modules to maintain.', 'validation': 'Tests per reader pass alone.', 'monitoring': 'Options per reader.',
         'interview': '"Forty flags meant nobody knew what the loader did."'},
        {'id': 'sc-hidden-code', 'title': 'SQL in a metadata column', 'industry': 'Retail', 'kind': 'Metadata misuse', 'context': 'A framework let each source define a "custom_sql" column.', 'architecture': 'Free SQL stored in metadata and run by the loader.', 'volume': 'Illustrative.',
         'problem': 'A metadata edit deleted a production table.', 'symptoms': ul('The change was made in a table, without review.'), 'impact': 'A day of reloading.',
         'investigation': ol('Read the metadata history: an edit with a DELETE statement.'), 'root_cause': 'Code was stored as data, outside review and tests.', 'mitigation': 'Restored from backup.',
         'solution': 'Free code was removed from metadata. Special logic is a tested plug-in in the code repository, chosen by name in metadata, and metadata changes go through review like code.',
         'steps': ol('Find code in metadata.', 'Move it into tested plug-ins.', 'Allow names, not code.', 'Review metadata changes.'), 'code': tested('A loader with no code in metadata', 'metadata_why/framework.py'),
         'alternatives': ul('Allow SQL but run it with read-only rights.'), 'tradeoffs': 'Special cases take a release.', 'validation': 'No metadata column can run statements.', 'monitoring': 'Metadata edits without review.',
         'interview': '"We had hidden a program in a table."'},
    ],
    'questions': [
        Q(1, 'E', 'definition', 'Conceptual', 'What is a metadata-driven pipeline framework?', 'Code plus description.', 'Generic, tested code that reads a description of each source (name, key, reader, rules) from a table or file and loads it accordingly, instead of one pipeline per source.', 'Differences live in data, behaviour in code.', 'None needed.', 'Thinking it means no code.', 'One loader, many descriptions.'),
        Q(2, 'E', 'drift', 'Multiple choice', 'What is configuration drift between copied pipelines?', 'Copies change.', 'Copies of the same logic slowly become different.', 'Each copy is edited separately.', 'None needed.', 'Assuming copies stay the same.', 'Copies diverge.', '#lab',
          options=['Copies of the same logic slowly become different', 'A change in the source schema', 'A slow pipeline', 'A broken schedule'], answer=0),
        Q(3, 'E', 'new-source', 'Conceptual', 'Why is a new source cheaper in a framework?', 'Reuse.', 'It is one metadata row that uses code already tested on other sources, so it gets audit, trimming and checks at once.', 'No new code to write or review.', 'None needed.', 'Expecting every new source to fit.', 'Configure, do not develop.', '#lab'),
        Q(4, 'E', 'bespoke', 'Conceptual', 'When is a bespoke pipeline the better choice?', 'Few or unusual.', 'When there are only a few sources, when a source is so unusual that generalising would distort the framework, or for short-lived work such as a migration or proof of concept.', 'Frameworks pay with repetition.', 'None needed.', 'Forcing every source into the framework.', 'Generalise what repeats.'),
        Q(5, 'I', 'places', 'Scenario', 'Auditors want a load timestamp on every table. How many changes are needed with 100 bespoke pipelines, and with a framework?', 'Count places.', 'With bespoke pipelines, one per place that creates or writes tables, at least 100 and often more. With a framework, one change in the loader, released and tested once.', 'Shared behaviour belongs in one place.', 'A view layer as a quick fix.', 'Underestimating places in old code.', 'One rule, one place.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'audit(target, row_count) and metadata(target). List targets in metadata that wrote no audit row.', 'Anti-join.', 'SELECT m.target\nFROM metadata m\nLEFT JOIN audit a ON a.target = m.target\nWHERE a.target IS NULL\nORDER BY m.target;', 'Shows sources that skipped a shared step.', 'NOT EXISTS.', 'An inner join, which hides the missing ones.', 'Find what did not happen.', '#lab',
          output="With the bespoke run: ('payments',)."),
        Q(7, 'I', 'coding', 'Coding', 'Write a generic function that loads rows into a table named in metadata, trimming every text value and adding a loaded_by column.', 'Build the SQL from metadata.', "def load(con, meta, head, rows):\n    cols = head + ['loaded_by']\n    con.execute(f\"CREATE TABLE IF NOT EXISTS {meta['target']} ({', '.join(cols)})\")\n    con.executemany(\n        f\"INSERT INTO {meta['target']} VALUES ({', '.join('?' * len(cols))})\",\n        [[v.strip() for v in r] + ['framework'] for r in rows])", 'Behaviour is the same for every source.', 'Validate target names against a list before using them in SQL.', 'Building SQL from untrusted names without checks.', 'Same code, any source.', '#lab',
          output="load(con, {'target': 't'}, ['id', 'name'], [['1', ' Ann ']]) creates t with ('1', 'Ann', 'framework')."),
        Q(8, 'I', 'flags', 'Debugging', 'A framework change for one source broke three others. What do you suspect?', 'Shared options.', 'Options on one loader that interact: the change altered a path used by other combinations. Check which flags those sources set, and whether tests cover their combinations. Consider splitting the loader into readers.', 'Flags couple sources together.', 'Test each source configuration in CI.', 'Adding another flag to fix it.', 'Combinations hide coupling.', '#concepts'),
        Q(9, 'A', 'what-in-metadata', 'Architecture design', 'What belongs in metadata, and what belongs in code?', 'What versus how.', 'Metadata: names, keys, schedules, choices between tested behaviours (reader, load type, rules) and their parameters. Code: how readers, loaders and checks work, and any special logic as tested plug-ins. No free SQL, expressions or hooks in metadata.', 'Code is reviewed and tested; data often is not.', 'Allow small expressions from a safe, limited language.', 'Storing programs in tables.', 'Metadata says what, code says how.', '#concepts'),
        Q(10, 'A', 'start', 'Scenario', 'You inherit 60 bespoke pipelines. How do you decide whether to build a framework?', 'Compare first.', 'Compare them: what they share, where they drifted, which differences are real. Count places that common changes touch and time to onboard a source. If most are similar, build for the common part first and migrate in groups; keep unusual ones bespoke.', 'Evidence from existing code.', 'A shared library first.', 'Rewriting all 60 at once.', 'Measure, then generalise the common part.', '#concepts'),
        Q(11, 'A', 'product', 'Scenario', 'Why must a framework be treated as a product?', 'One bug, many sources.', 'Every source depends on it, so it needs an owner, versioning, automated tests across source kinds, release notes and a safe way to roll out changes, such as testing on a few sources first.', 'Concentrated code concentrates risk.', 'Pin framework versions per source.', 'Changing it like a script.', 'One place to fix means one place to break.', '#concepts'),
        Q(12, 'A', 'measure', 'Open-ended', 'How do you show the framework is worth it after a year?', 'Before and after.', 'Time to onboard a source; places a common change touches; share of sources with audit and quality checks; incidents caused by framework changes; effort spent on running pipelines. Compare with the year before.', 'Benefits must be visible.', 'Survey the engineers.', 'Counting sources onboarded only.', 'Faster, safer, more consistent.', '#concepts'),
        Q(13, 'X', 'tools', 'Technology selection', 'Many platforms offer metadata-driven features (for example copy tasks driven by control tables, or declarative pipeline tools). Build or use them?', 'Fit and exit.', 'Use them where they cover your sources and rules, because they are maintained for you. Build where you need behaviour they lack, or portability across platforms. In both cases keep the metadata in a format you own, so that you can move.', 'Tools change; your metadata should survive them.', 'Combine: tool for ingestion, own framework for rules.', 'Building everything by default.', 'Own the metadata, rent the engine where it fits.', '#concepts'),
        Q(14, 'X', 'org', 'Open-ended', 'Source teams fear that a central framework will slow them down. How do you answer?', 'Self-service.', 'Make onboarding self-service: a documented metadata template, validation that explains mistakes, and a test run they can start themselves. Offer plug-in points for special needs with a clear review path. Measure and publish onboarding time.', 'A framework should speed teams up.', 'Embed framework engineers with teams.', 'Requiring a ticket for every row.', 'Faster for them, or they will go around it.', '#concepts'),
        Q(15, 'X', 'limits', 'Open-ended', 'What are the main risks of a metadata-driven approach?', 'Concentration and complexity.', 'A single bug affects all sources; flags multiply untested combinations; code hidden in metadata escapes review; metadata itself can drift without validation; and teams may lose understanding of what a pipeline does. Each has a remedy: tests, plug-ins, review and validation.', 'Knowing the risks lets you design against them.', 'None needed.', 'Selling it as risk-free.', 'Concentrated benefit, concentrated risk.', '#concepts'),
    ],
    'mistakes': [
        M('A flag for every exception', 'It is quick.', 'Untested combinations.', 'Reader plug-ins.', 'A few truly global options.'),
        M('Code in metadata', 'It avoids a release.', 'Unreviewed changes break production.', 'Plug-ins chosen by name.', 'A safe, limited expression language.'),
        M('Framework without tests', 'It worked for the first sources.', 'One change breaks many.', 'Test every source kind in CI.', 'None.'),
        M('Forcing unusual sources in', 'One way for all.', 'Framework distorted by one source.', 'Leave it bespoke.', 'When three sources share the pattern.')],
    'decision': {'intro': 'Framework or bespoke?', 'rows': [
        ('Many similar sources', 'Framework', 'Repetition pays for it.'),
        ('One very unusual source', 'Bespoke, tested', 'Keeps the framework simple.'),
        ('A new special case', 'Plug-in chosen by name', 'Not a new flag.'),
        ('Business transformations', 'Modelling tool such as dbt', 'Logic differs per model.'),
        ('Short-lived migration', 'Bespoke', 'Not worth generalising.')]},
    'assessment': {
        'quiz': [
            Z('Drift', 'How many bespoke tables were audited in the lab?', ['5 of 6', '6 of 6', '0 of 6', '3 of 6'], 'payments never wrote an audit row.'),
            Z('Places', 'How many places create tables in the bespoke code?', ['6', '1', '2', '0'], 'One per function.'),
            Z('New source', 'What did the seventh source need in the framework?', ['One metadata row', 'A new function', 'A new flag', 'A new table of rules'], 'It reused tested code.'),
            Z('Flags', 'How many combinations do 12 yes/no flags allow?', ['4,096', '12', '144', '32'], 'Two to the power of twelve.'),
            Z('Plug-ins', 'What did splitting 12 options over 4 readers give?', ['32 combinations', '4,096', '12', '48'], 'Four times eight.'),
            Z('Metadata', 'Which should NOT be stored in metadata?', ['Free SQL that the loader runs', 'The key column', 'The reader name', 'The target table'], 'Code belongs in reviewed, tested code.')],
        'assignment': '<p>Take three to six pipelines from your work, or write small ones. Compare them: list shared steps and drift. Build a generic loader and metadata for them, with the same results. Count the places a common change touches before and after. Add one unusual source as a plug-in, and write half a page on what you would keep bespoke and why.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: comparison with evidence 3, working loader 3, places counted 2, plug-in and judgement 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Copies drift; one loader does not.', 'One rule, one place.', 'Flags multiply, plug-ins add.', 'Metadata says what, code says how.', 'The framework is a product.'],
        'terms': [('Metadata', 'Data describing data or processes.'), ('Bespoke pipeline', 'Code for one source.'), ('Framework', 'Generic code driven by metadata.'), ('Drift', 'Copies becoming different.'), ('Extension point', 'A planned place for special code.')],
        'configs': [('Metadata row', 'source, target, key, reader', 'No code'), ('Reader', 'one per source kind', 'Own options and tests'), ('Rollout', 'test on a few sources first', 'Framework changes')],
        'practices': ['Compare existing pipelines before building.', 'Test every source kind in CI.', 'Review metadata changes like code.'],
        'talking': ['The request was one line. The code had it in 140 places.', 'Forty flags meant nobody knew what the loader did.', 'We had hidden a program in a table.']},
    'references': [
        {'title': 'Metadata-driven copy task (Azure Data Factory)', 'url': 'https://learn.microsoft.com/en-us/azure/data-factory/copy-data-tool-metadata-driven', 'version': 'current', 'note': 'A vendor example of pipelines driven by a control table.'},
        {'title': 'Dynamic DAG generation (Apache Airflow)', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/howto/dynamic-dag-generation.html', 'version': 'stable', 'note': 'Generating pipelines from configuration, with its cautions.'},
        {'title': 'The Twelve-Factor App: Config', 'url': 'https://12factor.net/config', 'version': 'current', 'note': 'Separating configuration from code, the general principle.'}],
}
