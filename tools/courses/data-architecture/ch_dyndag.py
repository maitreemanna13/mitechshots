"""Chapter: dynamic Airflow DAGs and dbt integration (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/dyndag. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'dynamic-airflow-dbt',
    'title': 'Dynamic Airflow DAGs and dbt Integration',
    'description': 'Generate orchestration code and dbt sources, staging models and tests from one metadata table, and '
                   'check the generated files before they reach a scheduler.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Generated files follow the Apache Airflow 3 and current dbt documentation; '
                'they are parsed and inspected in the lab, not run on Airflow or dbt.',
    'lab_minutes': 45,
    'prerequisites': ['Restartability, idempotency and dependency management (this module). Basic Airflow and dbt concepts.'],
    'objectives': [
        'Generate one orchestration file per schedule group from dataset metadata.',
        'Turn dataset dependencies into task dependencies across datasets.',
        'Generate dbt sources, staging models and tests from the same metadata.',
        'Check generated code without the scheduler: parse it and compare its edges with metadata.',
        'Choose between generating files and building DAGs dynamically at parse time.',
    ],
    'why': '<p>Calder Mutual\'s framework could load, check and publish any dataset, but each still needed an Airflow DAG and a set of dbt files written by hand. Those hand-written files drifted from the metadata: a dependency added in the repository but not in the DAG, a test in the rule table but not in dbt.</p>'
           '<p>Generating them closes the gap. In the lab, four metadata rows produce eight files: two DAG files, dbt sources, schema tests and four staging models. The generated DAG is parsed without Airflow to prove its eleven edges match the metadata. A staging model is rendered and run on SQLite. Generating twice gives identical files, and one new dataset changes exactly four.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Platform Engineer'],
    'outcomes': ['A generator for DAG files.', 'Generated dbt sources, models and tests.', 'Checks that run in continuous integration.'],
    'concepts': {
        'simple': ul(
            '<strong>DAG</strong>: in Airflow, a set of tasks and the order between them, with a schedule.',
            '<strong>Code generation</strong>: writing source files from metadata with a program instead of by hand.',
            '<strong>dbt source</strong>: a declaration of a raw table dbt reads from.',
            '<strong>dbt staging model</strong>: a SELECT that cleans and renames one source, saved as a view or table.',
            '<strong>dbt data test</strong>: a declared check, such as unique or not_null, run by dbt.'),
        'intermediate': '''
<p><strong>One file per schedule group.</strong> Datasets that run on the same schedule go in one DAG: in the lab <em>nightly_core</em> (policies, claims, payments) and <em>hourly_quotes</em>. Each dataset gets three tasks, load, check and publish, calling the framework with the dataset name. A dbt task builds every model tagged with the group.</p>
<p><strong>Dependencies come from metadata.</strong> Claims and payments depend on policies, so the generator writes <code>publish_policies &gt;&gt; load_claims</code> and <code>publish_policies &gt;&gt; load_payments</code>. Nobody types these lines; when the repository changes, the DAG changes.</p>
<p><strong>dbt from the same rows.</strong> The generator writes <code>sources.yml</code> listing raw tables, a staging model per dataset using the column mappings (trim, upper), and <code>schema.yml</code> with tests derived from the quality metadata: unique, not_null, accepted_values and relationships. The test inputs sit under <code>arguments:</code>, as current dbt documentation requires.</p>''',
        'advanced': '''
<p><strong>Generate files, or build DAGs at parse time?</strong> Airflow can run a single Python file that reads metadata and creates many DAGs in a loop each time the scheduler parses it. That is quick to set up, but the metadata is read on every parse, a metadata outage breaks scheduling, and nobody can review what changed. Generating files in a build step gives plain, reviewable files in version control, a diff for every metadata change, and no repository access needed at parse time. The lab generates files.</p>
<p><strong>Check before deploying.</strong> Without installing Airflow, the lab parses each generated file with Python\'s <code>ast</code> module, lists task ids and follows every <code>&gt;&gt;</code> chain. It finds 10 tasks and 11 edges in the nightly file and confirms both cross-dataset edges. Real deployments add one more check: load the files with the Airflow version in use and fail the build on import errors.</p>
<p><strong>Determinism matters.</strong> Sort datasets and columns, avoid timestamps in generated text, and the same metadata gives byte-identical files. Then a diff shows only real changes: adding brokers touched the nightly DAG, sources, schema tests and one new model, and nothing else.</p>''',
        'architect': '''
<p><strong>Where generated code lives.</strong> Keep a generated folder in the repository, produced by continuous integration from the metadata version being released. Developers do not edit it; a header says so. Hand-written DAGs and models for special cases live elsewhere and are referenced by metadata, so the framework still knows they exist.</p>
<p><strong>Orchestrator and dbt boundaries.</strong> The orchestrator handles ingestion, checks and scheduling; dbt handles SQL transformations and their tests. One task per group running <code>dbt build --select tag:&lt;group&gt;</code> keeps the DAG small. If you need per-model visibility in the orchestrator, tools exist that expand a dbt project into tasks; weigh the extra parse cost.</p>
<p><strong>Versions change.</strong> Import paths moved between Airflow 2 and 3, and dbt moved test inputs under <code>arguments:</code>. A generator turns such migrations into one change in a template instead of edits to hundreds of files. Pin versions, and test the generator\'s output against each new version before upgrading.</p>
<p><strong>Avoid generating logic.</strong> Generated staging models do column-level cleaning only. Business logic stays in hand-written, reviewed dbt models that build on the staging layer. The previous chapters drew the same line for mappings.</p>''',
    },
    'diagrams': [
        {'id': 'generate', 'title': 'One metadata table, two tools',
         'caption': 'From the lab. Four dataset rows produce eight files.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="gd-t gd-d" class="dg">
<title id="gd-t">Generating orchestration and dbt files</title>
<desc id="gd-d">Dataset metadata with group, dependencies, columns and tests goes into a generator. It produces two DAG files for the orchestrator and, for dbt, sources.yml, schema.yml and four staging models. A check step parses the DAG files and renders a model.</desc>
<rect class="dg-box" x="10" y="60" width="150" height="80" rx="6"/>
<rect class="dg-acc" x="200" y="70" width="120" height="60" rx="6"/>
<rect class="dg-box" x="360" y="20" width="270" height="60" rx="6"/><rect class="dg-box" x="360" y="110" width="270" height="70" rx="6"/>
<g class="dg-line"><line x1="160" y1="100" x2="200" y2="100"/><line x1="320" y1="90" x2="360" y2="50"/><line x1="320" y1="110" x2="360" y2="145"/></g>
<g class="dg-txt"><text x="22" y="84">dataset metadata</text><text x="212" y="96">generator</text><text x="372" y="44">orchestrator: 2 DAG files</text><text x="372" y="134">dbt: 6 files</text></g>
<g class="dg-mut"><text x="22" y="106">group, depends_on</text><text x="22" y="124">columns, tests</text><text x="212" y="116">deterministic</text><text x="372" y="66">one per schedule group</text><text x="372" y="156">sources, schema tests,</text><text x="372" y="172">4 staging models</text></g></svg>'''},
        {'id': 'nightly', 'title': 'The generated nightly DAG',
         'caption': 'From the lab. The dashed line is the cross-dataset dependency: publish policies before loading claims and payments.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="gn-t gn-d" class="dg">
<title id="gn-t">Tasks and edges of nightly_core</title>
<desc id="gn-d">Policies load, check and publish. Publish policies leads to load claims and load payments. Each dataset runs load, check, publish. All three publish tasks lead to the dbt task for the group.</desc>
<g class="dg-line"><line x1="130" y1="40" x2="160" y2="40"/><line x1="260" y1="40" x2="290" y2="40"/><line x1="130" y1="100" x2="160" y2="100"/><line x1="260" y1="100" x2="290" y2="100"/><line x1="130" y1="160" x2="160" y2="160"/><line x1="260" y1="160" x2="290" y2="160"/>
<line x1="390" y1="40" x2="480" y2="95"/><line x1="390" y1="100" x2="480" y2="100"/><line x1="390" y1="160" x2="480" y2="105"/>
<polyline points="340,25 340,12 18,12 18,160 30,160" fill="none" stroke-dasharray="4 4"/><polyline points="18,100 30,100" fill="none" stroke-dasharray="4 4"/></g>
<rect class="dg-box" x="30" y="25" width="100" height="30" rx="4"/><rect class="dg-box" x="160" y="25" width="100" height="30" rx="4"/><rect class="dg-box" x="290" y="25" width="100" height="30" rx="4"/>
<rect class="dg-box" x="30" y="85" width="100" height="30" rx="4"/><rect class="dg-box" x="160" y="85" width="100" height="30" rx="4"/><rect class="dg-box" x="290" y="85" width="100" height="30" rx="4"/>
<rect class="dg-box" x="30" y="145" width="100" height="30" rx="4"/><rect class="dg-box" x="160" y="145" width="100" height="30" rx="4"/><rect class="dg-box" x="290" y="145" width="100" height="30" rx="4"/>
<rect class="dg-acc" x="480" y="85" width="150" height="30" rx="4"/>
<g class="dg-mut"><text x="38" y="45">load policies</text><text x="168" y="45">check</text><text x="298" y="45">publish</text><text x="38" y="105">load claims</text><text x="168" y="105">check</text><text x="298" y="105">publish</text><text x="38" y="165">load payments</text><text x="168" y="165">check</text><text x="298" y="165">publish</text></g>
<g class="dg-txt"><text x="490" y="105">dbt nightly_core</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Generate DAG and dbt files from metadata, inspect them without the tools, and show that changes produce small diffs.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Airflow and dbt are not needed: the lab parses and renders the generated files itself.</p>',
        'steps': [
            '<strong>Read</strong> <code>meta.py</code>: groups, dependencies, column mappings and tests.',
            '<strong>Run</strong> <code>python dyndag_lab.py</code> and read the generated nightly DAG.',
            '<strong>Check part 3</strong>: why 11 edges? Count them from the file.',
            '<strong>Make quotes depend on policies.</strong> They are in different groups. What does the generator do, and what should it do?',
            '<strong>Add a test</strong> <code>not_null</code> on claims.status and confirm only <code>schema.yml</code> changes.',
            '<strong>If you have Airflow and dbt</strong> in a separate environment, write the files to disk and try them. Treat that as your own, untested-here step.',
        ],
        'code': [
            tested('meta.py: dataset metadata', 'dyndag/meta.py'),
            tested('generate.py: DAG and dbt generator', 'dyndag/generate.py'),
            tested('inspect_dag.py: parse without Airflow', 'dyndag/inspect_dag.py'),
            tested('dyndag_lab.py', 'dyndag/dyndag_lab.py', 'dyndag/dyndag_lab'),
            tested('test_dyndag.py', 'dyndag/test_dyndag.py'),
        ],
        'verify': ul('8 files from 4 rows.', 'Nightly DAG: 10 tasks, 11 edges, two cross-dataset edges from policies.', 'Rendered stg_claims returns (C-1, P-1, OPEN) and (C-2, P-2, CLOSED).', 'Regeneration identical; brokers changes 4 files.'),
        'extend': ul('Make the generator report dependencies that cross groups, and decide how to handle them.', 'Generate a README per group listing datasets and owners.'),
    },
    'scenarios': [
        {'id': 'sc-drift', 'title': 'The DAG that forgot a dependency', 'industry': 'Insurance', 'kind': 'Consistency', 'context': 'DAGs were written by hand from metadata.', 'architecture': 'Repository plus hand-written DAG files.', 'volume': 'Illustrative.',
         'problem': 'Claims loaded before policies on some nights.', 'symptoms': ul('Orphan claims in the morning.', 'The dependency existed in metadata only.'), 'impact': 'Reference rule failures and reruns.',
         'investigation': ol('Compared DAG edges with metadata dependencies.'), 'root_cause': 'Two sources of truth.', 'mitigation': 'Edge added by hand.',
         'solution': 'DAG files are generated from metadata in continuous integration, and a check compares parsed edges with metadata before deployment.',
         'steps': ol('Write the generator.', 'Parse and compare in CI.', 'Block hand edits.'), 'code': tested('Edge inspection', 'dyndag/inspect_dag.py'),
         'alternatives': ul('Parse-time dynamic DAGs.'), 'tradeoffs': 'A build step.', 'validation': 'Edges equal metadata.', 'monitoring': 'CI failures.',
         'interview': '"If it can be derived, derive it."'},
        {'id': 'sc-parse', 'title': 'The scheduler that could not reach the repository', 'industry': 'Retail', 'kind': 'Parse-time generation', 'context': 'One Python file built every DAG from a database query at parse time.', 'architecture': 'Dynamic DAG factory.', 'volume': 'Illustrative.',
         'problem': 'During a database maintenance window all DAGs disappeared.', 'symptoms': ul('Import errors in the scheduler.', 'No runs.'), 'impact': 'Missed loads.',
         'investigation': ol('Traced import errors to the query.'), 'root_cause': 'Scheduling depended on the repository at parse time.', 'mitigation': 'Restored the database.',
         'solution': 'DAG files are generated at release time and committed; the scheduler reads plain files only.',
         'steps': ol('Generate in CI.', 'Commit files.', 'Remove runtime queries.'), 'code': snippet('Parse-time factory (pattern to avoid for large platforms)', '''# untested sketch: runs on every scheduler parse
for row in read_metadata():          # a database call on every parse
    globals()[row.group] = build_dag(row)''', 'python', 'untested'),
         'alternatives': ul('Cache metadata in a local file.'), 'tradeoffs': 'Changes need a release.', 'validation': 'Scheduler works with the repository offline.', 'monitoring': 'Parse time and errors.',
         'interview': '"Scheduling should not depend on a query."'},
        {'id': 'sc-upgrade', 'title': 'Upgrading three hundred DAG files', 'industry': 'Banking', 'kind': 'Migration', 'context': 'An orchestrator major version moved import paths.', 'architecture': 'Generated DAG files.', 'volume': 'Illustrative.',
         'problem': 'Every DAG needed new imports.', 'symptoms': ul('Deprecation warnings.'), 'impact': 'A planned upgrade.',
         'investigation': ol('Checked where imports came from: one template.'), 'root_cause': 'Version change.', 'mitigation': 'None needed.',
         'solution': 'The template\'s imports were changed once, all files regenerated, parsed against the new version in CI and deployed together.',
         'steps': ol('Update template.', 'Regenerate.', 'Test against the new version.', 'Deploy.'), 'code': tested('Generator template', 'dyndag/generate.py'),
         'alternatives': ul('Automated code rewriting tools.'), 'tradeoffs': 'None worth mentioning.', 'validation': 'All files import cleanly.', 'monitoring': 'Import errors after deploy.',
         'interview': '"One template change instead of three hundred edits."'},
    ],
    'questions': [
        Q(1, 'E', 'dag', 'Conceptual', 'What is a DAG in Airflow?', 'Tasks and order.', 'A set of tasks with dependencies between them that form no cycle, plus a schedule.', 'The unit Airflow schedules.', 'Assets or dataset triggers.', 'Thinking a DAG is one task.', 'Tasks, edges, schedule.'),
        Q(2, 'E', 'why-gen', 'Multiple choice', 'Why generate DAG files from metadata?', 'Single truth.', 'So dependencies and datasets in the repository and the scheduler can never disagree.', 'Derived, not copied.', 'None.', 'Generating and then editing by hand.', 'One source of truth.', '#concepts',
          options=['So the scheduler always matches the metadata', 'To make DAGs run faster', 'Because Airflow requires it', 'To avoid version control'], answer=0),
        Q(3, 'E', 'source', 'Conceptual', 'What is a dbt source and why generate it?', 'Raw table.', 'A declaration of a raw table dbt reads. Generating sources from metadata keeps the list of raw tables in step with what the framework loads.', 'No forgotten tables.', 'Hand-written sources for special cases.', 'Hard-coding table names in models.', 'Declare what you read.'),
        Q(4, 'E', 'header', 'Conceptual', 'Why put a "GENERATED, do not edit" header in generated files?', 'Edits lost.', 'Hand edits are overwritten at the next generation. The header tells people to change metadata or the template instead.', 'Protects changes.', 'CI check that files equal generator output.', 'Editing generated files.', 'Change the source, not the output.'),
        Q(5, 'I', 'sql', 'SQL', 'Write the dbt staging model for quotes with quote_id = trim(quote_ref) and channel = upper(trim(channel)), tagged hourly_quotes.', 'config and source.', "{{ config(tags=['hourly_quotes']) }}\nSELECT\n    trim(quote_ref) AS quote_id,\n    upper(trim(channel)) AS channel\nFROM {{ source('calder', 'quotes') }}", 'Tags let a DAG task select the group.', 'A macro for the cleaning functions.', 'Referencing raw tables by name.', 'Generated staging from mappings.', '#lab',
          output="Rendered on SQLite with source() replaced by raw_quotes, (' Q-1 ', 'web ') becomes ('Q-1', 'WEB')."),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that, given datasets with name and depends_on in the same group, returns the cross-dataset edge lines "publish_A >> load_B".', 'Loop dependencies.', "def cross_edges(datasets):\n    names = {d['name'] for d in datasets}\n    return [f\"publish_{up} >> load_{d['name']}\"\n            for d in sorted(datasets, key=lambda d: d['name'])\n            for up in d['depends_on'] if up in names]", 'Only dependencies inside the group become edges.', 'Cross-group sensors or dataset triggers.', 'Silently dropping cross-group dependencies.', 'Edges from depends_on.', '#lab',
          output="For policies, claims (depends on policies) and payments (depends on policies): ['publish_policies >> load_claims', 'publish_policies >> load_payments']."),
        Q(7, 'I', 'ast', 'Debugging', 'How can CI check generated DAG files when the CI image has no Airflow?', 'Parse.', 'Parse them with Python\'s ast module, list task ids and >> chains, and compare with metadata. Add an import check in an environment with the target Airflow version before release.', 'Structure without runtime.', 'A container with Airflow for import tests.', 'Deploying unchecked files.', 'Parse, compare, then import.', '#lab'),
        Q(8, 'I', 'deterministic', 'Scenario', 'Every regeneration shows changes in all files although metadata did not change. Why, and how do you fix it?', 'Ordering, timestamps.', 'The generator includes timestamps or iterates in unstable order. Sort datasets, columns and tests, and leave times out of generated text.', 'Diffs should mean something.', 'Normalise output with a formatter.', 'Writing generation time into files.', 'Same input, same bytes.', '#lab'),
        Q(9, 'A', 'parse-time', 'Technology selection', 'Generate files at release time or create DAGs dynamically at parse time?', 'Review and resilience.', 'Generating files gives reviewable diffs, no repository dependency at parse time and stable parse cost. Parse-time factories are quicker to start but depend on metadata access on every parse and hide changes. For large platforms prefer generated files.', 'Plain files are robust.', 'A cached metadata file read at parse time.', 'Database queries at parse time.', 'Generate, commit, deploy.', '#concepts'),
        Q(10, 'A', 'dbt-granularity', 'Architecture design', 'One orchestrator task per dbt group, or one task per dbt model?', 'Visibility versus overhead.', 'One task per group keeps DAGs small and lets dbt order models; per-model tasks give retries and visibility per model at higher parse and scheduling cost. Start with groups; expand only where needed.', 'dbt already orders models.', 'Tools that expand dbt projects into tasks.', 'Duplicating dbt\'s graph by hand.', 'Group first.', '#concepts'),
        Q(11, 'A', 'cross-group', 'Scenario', 'A dataset in the hourly group depends on one in the nightly group. How do you express that?', 'Not an edge.', 'Not as a task edge in one file. Use data-aware scheduling or a check on the upstream checkpoint for the right business date, and make the generator report such dependencies explicitly.', 'Groups are separate DAGs.', 'Merge groups.', 'Silently ignoring the dependency.', 'Cross-group means wait on data.', '#lab'),
        Q(12, 'A', 'tests', 'Scenario', 'Quality rules exist in the framework\'s table and as dbt tests. How do you avoid two versions?', 'Generate.', 'Make the rule table the source and generate dbt tests from it, as the lab does for unique, not_null, accepted_values and relationships. Rules dbt cannot express stay in the framework\'s engine.', 'One place to change.', 'Make dbt the source and read its manifest.', 'Maintaining both by hand.', 'Generate tests from rules.', '#lab'),
        Q(13, 'X', 'upgrade', 'Architecture design', 'Plan an orchestrator major-version upgrade for a platform with generated DAGs.', 'Template.', 'Update the template imports and options, regenerate, parse and import against the new version in CI, run a subset in a staging environment, then deploy all files together with the new version. Keep the old template until rollback is no longer needed.', 'Generation makes migrations cheap.', 'Run both versions side by side.', 'Editing files one by one.', 'Change the template once.', '#concepts'),
        Q(14, 'X', 'special', 'Open-ended', 'Some pipelines need custom logic that does not fit the template. How do you keep them in the framework?', 'Reference.', 'Write them by hand in a separate folder, register them in metadata with owner and dependencies, and have generated DAGs depend on them by name. The framework still knows about them for lineage, audit and impact analysis.', 'Exceptions recorded, not hidden.', 'Template extension points.', 'Bypassing metadata for special cases.', 'Hand-written, still registered.', '#concepts'),
        Q(15, 'X', 'ci', 'Scenario', 'What should continuous integration check for a metadata change before release?', 'Whole chain.', 'Metadata validation (repository checks), regeneration with a diff for review, parsing and edge comparison, import against the pinned Airflow version, dbt parse or compile, and rendered models run on sample data.', 'Catch errors before the scheduler.', 'A staging deployment.', 'Validating only the YAML syntax.', 'Validate, generate, parse, compile.', '#concepts'),
    ],
    'mistakes': [
        M('Hand-written copies of metadata', 'Quick at first.', 'DAGs and metadata disagree.', 'Generate from metadata.', 'One-off pipelines, registered.'),
        M('Parse-time database queries', 'No build step.', 'Scheduling fails with the repository.', 'Generate files at release.', 'Small teams with cached metadata.'),
        M('Non-deterministic output', 'Timestamps feel useful.', 'Every file changes every time.', 'Sorted, timeless output.', 'None.'),
        M('Generating business logic', 'Everything from metadata.', 'Unreadable models.', 'Generate staging; write logic by hand.', 'Simple derivations.')],
    'decision': {'intro': 'How should orchestration be produced?', 'rows': [
        ('Many similar datasets', 'Generated DAG files per group', 'Consistent and reviewable.'),
        ('Few pipelines', 'Hand-written, registered in metadata', 'A generator is overhead.'),
        ('Quick prototype', 'Parse-time factory with cached metadata', 'Fast to start.'),
        ('dbt transformations', 'One task per group', 'dbt orders models itself.'),
        ('Cross-group needs', 'Data-aware waiting', 'Not task edges.')]},
    'assessment': {
        'quiz': [
            Z('Files', 'How many files did four metadata rows produce?', ['8', '4', '2', '12'], 'Two DAGs and six dbt files.'),
            Z('Edges', 'How many edges did the parsed nightly DAG have?', ['11', '10', '9', '13'], 'Chains plus two cross edges.'),
            Z('Cross', 'Which task precedes load_claims?', ['publish_policies', 'check_claims', 'dbt_nightly_core', 'load_payments'], 'From depends_on.'),
            Z('Args', 'Where does current dbt expect test inputs such as values?', ['Under arguments:', 'At top level', 'In config:', 'In the SQL'], 'Per the dbt docs.'),
            Z('Diff', 'How many files changed when brokers was added?', ['4', '1', '8', '2'], 'DAG, sources, schema, new model.'),
            Z('Check', 'How did the lab check DAG files without Airflow?', ['Parsed them with ast', 'Ran them', 'Read them by eye', 'It did not'], 'Structure only.')],
        'assignment': '<p>Define metadata for six datasets in two schedule groups with dependencies and tests. Write a generator for DAG files and dbt files, a CI check that parses DAGs and compares edges with metadata, and show the diff when one dataset is added. Explain how you handle a cross-group dependency.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: metadata 2, generator 3, CI check 3, cross-group design 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One DAG file per schedule group.', 'Dependencies become edges.', 'dbt sources, staging and tests from the same rows.', 'Parse and compare in CI.', 'Deterministic output, small diffs.'],
        'terms': [('DAG', 'Tasks, edges, schedule.'), ('Code generation', 'Files written from metadata.'), ('dbt source', 'A declared raw table.'), ('Staging model', 'Cleaned copy of a source.'), ('Data test', 'A declared dbt check.')],
        'configs': [('group', 'schedule group per dataset', 'One DAG each'), ('depends_on', 'datasets', 'Edges or waits'), ('tests', 'from rule table', 'Generated into schema.yml')],
        'practices': ['Commit generated files.', 'Pin tool versions.', 'Register hand-written exceptions.'],
        'talking': ['If it can be derived, derive it.', 'Scheduling should not depend on a query.', 'One template change instead of three hundred edits.']},
    'references': [
        {'title': 'Apache Airflow: DAGs', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html', 'version': 'stable', 'note': 'DAG definition and current import paths.'},
        {'title': 'Apache Airflow: dynamic DAG generation', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/howto/dynamic-dag-generation.html', 'version': 'stable', 'note': 'Parse-time and generated approaches.'},
        {'title': 'dbt: data tests', 'url': 'https://docs.getdbt.com/docs/build/data-tests', 'version': 'current', 'note': 'Generic tests and the arguments property.'},
        {'title': 'Python ast module', 'url': 'https://docs.python.org/3/library/ast.html', 'version': '3.x', 'note': 'Parsing generated code without running it.'}],
}
