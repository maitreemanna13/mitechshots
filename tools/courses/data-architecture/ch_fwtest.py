"""Chapter: testing the framework and documenting onboarding (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/fwtest. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'framework-testing-docs',
    'title': 'Testing the Framework and Documenting Onboarding',
    'description': 'Run one contract suite against every plug-in, protect generated code with golden files, and generate '
                   'onboarding documents that never go stale.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library: unittest, difflib).',
    'lab_minutes': 40,
    'prerequisites': ['Error handling, notifications and extensibility (this module).'],
    'objectives': [
        'Write contract tests once and run them against every plug-in.',
        'Use golden files to detect unintended changes in generated code.',
        'Know which layers of a framework need which tests.',
        'Generate onboarding documents from metadata.',
        'Detect stale documentation automatically.',
    ],
    'why': '<p>One framework now loads all of Calder Mutual\'s datasets. That is its strength and its risk: one bug in shared code breaks a hundred pipelines at once. Hand-written documentation had the opposite problem. Each dataset had a wiki page, and most were out of date.</p>'
           '<p>In the lab, four reader plug-ins face the same four contract checks. Two pass. One returns tuples instead of rows. One ignores its saved state and has the wrong error type, both invisible in a quick manual try. A golden file catches a template "improvement" that would have changed every generated query. The onboarding document is generated from metadata, and a check spots that the committed copy is missing a personal-data column.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A contract test suite for plug-ins.', 'Golden-file tests for generators.', 'Generated, checked documentation.'],
    'concepts': {
        'simple': ul(
            '<strong>Contract test</strong>: a test of the promises an interface makes, run against every implementation.',
            '<strong>Golden file</strong>: an approved copy of generated output that tests compare against.',
            '<strong>Regression</strong>: something that used to work and stopped working after a change.',
            '<strong>Generated documentation</strong>: documents produced from metadata instead of written by hand.',
            '<strong>Stale documentation</strong>: a document that no longer matches what it describes.'),
        'intermediate': '''
<p><strong>Test the framework in layers.</strong> Unit tests for each function (compilers, classifiers, rule engine). Contract tests for every plug-in. Golden-file tests for every generator. Metadata validation for the repository (the repository chapter\'s checks). End-to-end tests that run a small dataset through load, check, publish and reconcile. Each earlier lab in this module is an example of one layer.</p>
<p><strong>Contract tests catch quiet breakage.</strong> The lab\'s contract for readers says: return rows as dictionaries, all with the same keys; when given the saved state and nothing new arrived, return nothing; on a missing source raise the agreed error. <em>api_tuple</em> fails the first two; <em>forgetful</em> re-reads everything and raises KeyError instead of the agreed LookupError. Both would have "worked" in a demo.</p>
<p><strong>Write the contract once.</strong> Every new plug-in, from any team, runs the same checks in continuous integration. The checks become the interface\'s real documentation.</p>''',
        'advanced': '''
<p><strong>Golden files for generators.</strong> Generated SQL, DAG files and dbt YAML are compared with approved copies kept in the repository. When a template change alters output, the test fails and shows a diff, as the lab does for <code>SELECT</code> becoming <code>select distinct</code>. If the change is intended, a person regenerates the golden files with an explicit command and the diff is reviewed in the change request. Golden files turn "it looks fine" into a precise record of what changed for every dataset.</p>
<p><strong>Keep golden files small and many.</strong> One per representative dataset shape (full and incremental, with and without personal data, each source type) rather than one huge file. Deterministic generators, as in the DAG chapter, are a precondition.</p>
<p><strong>End-to-end tests on tiny data.</strong> A dozen rows per source type, with planted problems, run through the whole framework in seconds. The checks are the reconciliation and quality results, not just "no exception".</p>''',
        'architect': '''
<p><strong>Documentation is another generated output.</strong> Everything an onboarding document needs is already in metadata: owner, schedule, source, load type, dependencies, columns with meanings and personal-data flags, quality rules, rerun command. Generating it means it is complete and current by construction. Human-written parts, such as the business purpose, are stored as metadata fields too, so they live in one place.</p>
<p><strong>Check documentation in CI.</strong> Regenerate documents and compare with the committed copies; fail if they differ. In the lab the committed document lacks <code>claimant_email</code>, a personal-data column: exactly the kind of omission a privacy review would find months later.</p>
<p><strong>Two audiences.</strong> Dataset documents serve consumers: what is this data, who owns it, how fresh is it. Onboarding guides serve producers and engineers: how to add a source, which metadata to fill in, which checks will run, how to test locally. Write the onboarding guide by hand once, with steps that refer to the generated documents and to validation commands.</p>
<p><strong>Test what the business relies on.</strong> Coverage figures matter less than whether the promises in metadata (watermarks advance, rules block, deletes are detected, reruns are idempotent) each have a test that would fail if broken.</p>''',
    },
    'diagrams': [
        {'id': 'matrix', 'title': 'One contract, four plug-ins',
         'caption': 'From the lab. The two failing plug-ins would both pass a quick manual try.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ft-t ft-d" class="dg">
<title id="ft-t">Contract test results</title>
<desc id="ft-d">file and table pass all four checks. api_tuple fails returns dicts and same keys. forgetful fails resumes from state and clear error.</desc>
<g class="dg-txt"><text x="10" y="30">plug-in</text><text x="150" y="30">returns dicts</text><text x="275" y="30">same keys</text><text x="390" y="30">resumes</text><text x="510" y="30">clear error</text></g>
<g class="dg-mut"><text x="10" y="66">file</text><text x="10" y="102">table</text><text x="10" y="138">api_tuple</text><text x="10" y="174">forgetful</text></g>
<rect class="dg-acc" x="150" y="50" width="90" height="24" rx="3"/><rect class="dg-acc" x="270" y="50" width="90" height="24" rx="3"/><rect class="dg-acc" x="385" y="50" width="90" height="24" rx="3"/><rect class="dg-acc" x="505" y="50" width="90" height="24" rx="3"/>
<rect class="dg-acc" x="150" y="86" width="90" height="24" rx="3"/><rect class="dg-acc" x="270" y="86" width="90" height="24" rx="3"/><rect class="dg-acc" x="385" y="86" width="90" height="24" rx="3"/><rect class="dg-acc" x="505" y="86" width="90" height="24" rx="3"/>
<rect class="dg-warn" x="150" y="122" width="90" height="24" rx="3"/><rect class="dg-warn" x="270" y="122" width="90" height="24" rx="3"/><rect class="dg-acc" x="385" y="122" width="90" height="24" rx="3"/><rect class="dg-acc" x="505" y="122" width="90" height="24" rx="3"/>
<rect class="dg-acc" x="150" y="158" width="90" height="24" rx="3"/><rect class="dg-acc" x="270" y="158" width="90" height="24" rx="3"/><rect class="dg-warn" x="385" y="158" width="90" height="24" rx="3"/><rect class="dg-warn" x="505" y="158" width="90" height="24" rx="3"/>
<g class="dg-txt"><text x="180" y="67">pass</text><text x="300" y="67">pass</text><text x="415" y="67">pass</text><text x="535" y="67">pass</text><text x="180" y="103">pass</text><text x="300" y="103">pass</text><text x="415" y="103">pass</text><text x="535" y="103">pass</text><text x="182" y="139">fail</text><text x="302" y="139">fail</text><text x="415" y="139">pass</text><text x="535" y="139">pass</text><text x="180" y="175">pass</text><text x="300" y="175">pass</text><text x="417" y="175">fail</text><text x="537" y="175">fail</text></g></svg>'''},
        {'id': 'layers', 'title': 'Test layers of a metadata-driven framework',
         'caption': 'Each layer catches a different kind of mistake. Earlier labs in this module are examples of each.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="fl-t fl-d" class="dg">
<title id="fl-t">Test layers</title>
<desc id="fl-d">Five layers: unit tests for functions, contract tests for plug-ins, golden files for generators, metadata validation for the repository, and end-to-end runs on tiny data checked by reconciliation. Documentation checks compare generated documents with committed ones.</desc>
<rect class="dg-box" x="10" y="15" width="300" height="30" rx="4"/><rect class="dg-acc" x="10" y="52" width="300" height="30" rx="4"/><rect class="dg-acc" x="10" y="89" width="300" height="30" rx="4"/><rect class="dg-box" x="10" y="126" width="300" height="30" rx="4"/><rect class="dg-box" x="10" y="163" width="300" height="30" rx="4"/>
<rect class="dg-box" x="340" y="70" width="290" height="60" rx="6"/>
<g class="dg-txt"><text x="20" y="35">unit: compilers, classifiers</text><text x="20" y="72">contract: every plug-in</text><text x="20" y="109">golden files: every generator</text><text x="20" y="146">metadata validation</text><text x="20" y="183">end to end on tiny data</text><text x="352" y="94">documentation check</text></g>
<g class="dg-mut"><text x="352" y="116">regenerate and compare in CI</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run contract tests across plug-ins, catch a template change with a golden file, and generate and check onboarding documentation.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>contract.py</code>. Write down in one sentence what each check promises.',
            '<strong>Run</strong> <code>python fwtest_lab.py</code>. Which failures would a manual try have shown?',
            '<strong>Fix</strong> <code>ForgetfulReader</code> so it passes all four checks.',
            '<strong>Add a contract check</strong>: reading twice with the same state gives the same rows. Which readers pass?',
            '<strong>Change</strong> <code>onboarding_doc</code> to include the business purpose from a new metadata field, and update the stale check.',
            '<strong>Write a command</strong> that regenerates golden files on purpose, and explain who should run it and when.',
        ],
        'code': [
            tested('readers.py: four plug-ins', 'fwtest/readers.py'),
            tested('contract.py: shared checks', 'fwtest/contract.py'),
            tested('generate.py: SQL and documents from metadata', 'fwtest/generate.py'),
            tested('fwtest_lab.py', 'fwtest/fwtest_lab.py', 'fwtest/fwtest_lab'),
            tested('test_fwtest.py', 'fwtest/test_fwtest.py'),
        ],
        'verify': ul('file and table pass all checks; api_tuple fails 2; forgetful fails 2.', 'The golden file matches; the template change shows a one-line diff.', 'The stale check reports the missing claimant_email line.'),
        'extend': ul('Run the contract checks on the onboarding chapter\'s connectors.', 'Generate an HTML catalogue page per dataset from the same metadata.'),
    },
    'scenarios': [
        {'id': 'sc-shared-bug', 'title': 'One change, a hundred broken loads', 'industry': 'Insurance', 'kind': 'Regression', 'context': 'A template change added DISTINCT to all generated queries.', 'architecture': 'Shared generator.', 'volume': 'Illustrative.',
         'problem': 'Legitimate duplicate rows (two identical payments) disappeared.', 'symptoms': ul('Totals slightly low across many datasets.'), 'impact': 'Reconciliation breaks everywhere.',
         'investigation': ol('Traced to one template commit.'), 'root_cause': 'No test protected generated output.', 'mitigation': 'Reverted.',
         'solution': 'Golden files for representative datasets; template changes show diffs for review; regeneration is explicit.',
         'steps': ol('Choose representative datasets.', 'Store golden output.', 'Fail on difference.', 'Review regeneration.'), 'code': tested('Golden comparison', 'fwtest/fwtest_lab.py'),
         'alternatives': ul('Snapshot testing libraries.'), 'tradeoffs': 'Golden files to maintain.', 'validation': 'Template change fails CI.', 'monitoring': 'Golden updates per release.',
         'interview': '"Shared code needs shared protection."'},
        {'id': 'sc-plugin-state', 'title': 'The connector that read everything every night', 'industry': 'Retail', 'kind': 'Contract', 'context': 'A team added an API connector that ignored state.', 'architecture': 'Reader plug-ins.', 'volume': 'Illustrative.',
         'problem': 'Duplicated rows and rising API costs.', 'symptoms': ul('Same rows read each run.'), 'impact': 'Cleanup work.',
         'investigation': ol('Ran the connector twice with saved state.'), 'root_cause': 'No contract tests for plug-ins.', 'mitigation': 'Fixed the connector.',
         'solution': 'A shared contract suite runs for every plug-in in CI; registration requires it to pass.',
         'steps': ol('Write the contract.', 'Run for all plug-ins.', 'Block merges on failure.'), 'code': tested('Contract checks', 'fwtest/contract.py'),
         'alternatives': ul('Manual review of plug-ins.'), 'tradeoffs': 'Test data per source type.', 'validation': 'Broken plug-ins fail.', 'monitoring': 'Plug-in test results.',
         'interview': '"The contract is the real interface."'},
        {'id': 'sc-wiki', 'title': 'The wiki that described last year', 'industry': 'Banking', 'kind': 'Documentation', 'context': 'Each dataset had a hand-written page.', 'architecture': 'Wiki plus metadata repository.', 'volume': 'Illustrative.',
         'problem': 'A privacy review found personal-data columns missing from documentation.', 'symptoms': ul('Pages older than the columns.'), 'impact': 'A review finding.',
         'investigation': ol('Compared pages with metadata.'), 'root_cause': 'Two sources of truth.', 'mitigation': 'Manual updates.',
         'solution': 'Dataset pages are generated from metadata and checked in CI; free-text purpose lives in metadata too.',
         'steps': ol('Template.', 'Generate.', 'Compare in CI.', 'Retire the wiki pages.'), 'code': tested('Generated document', 'fwtest/generate.py'),
         'alternatives': ul('Data catalogue tools reading the repository.'), 'tradeoffs': 'Less free-form writing.', 'validation': 'Stale check passes.', 'monitoring': 'Datasets without descriptions.',
         'interview': '"If it can drift, generate it."'},
    ],
    'questions': [
        Q(1, 'E', 'contract', 'Conceptual', 'What is a contract test?', 'Promises.', 'A test of what an interface promises, written once and run against every implementation.', 'Same checks for every plug-in.', 'Consumer-driven contracts between services.', 'Testing only one implementation.', 'One contract, many implementations.'),
        Q(2, 'E', 'golden', 'Multiple choice', 'What does a golden-file test compare?', 'Approved output.', 'Generated output against an approved copy stored in the repository.', 'Detects unintended changes.', 'None.', 'Regenerating golden files automatically on every run.', 'Output versus approved.', '#concepts',
          options=['Generated output against an approved stored copy', 'Two databases', 'Test speed against a target', 'Source and target row counts'], answer=0),
        Q(3, 'E', 'stale', 'Conceptual', 'Why generate dataset documentation from metadata?', 'No drift.', 'Everything it describes is already in metadata, so generated documents are complete and current; hand-written pages drift.', 'One source of truth.', 'A catalogue tool reading metadata.', 'Maintaining wiki pages by hand.', 'Generate what can drift.'),
        Q(4, 'E', 'layers', 'Conceptual', 'Name four test layers for a metadata-driven framework.', 'Layers.', 'Unit tests for functions, contract tests for plug-ins, golden files for generators, metadata validation, and end-to-end runs on tiny data.', 'Each catches different mistakes.', 'Property-based tests.', 'Only end-to-end tests.', 'Unit, contract, golden, metadata, end to end.'),
        Q(5, 'I', 'sql', 'SQL', 'Using the repository\'s column_meta(dataset, column_name, description, is_personal), list datasets with any column lacking a description.', 'GROUP BY with filter.', "SELECT dataset, count(*) AS undescribed\nFROM column_meta\nWHERE description IS NULL OR trim(description) = ''\nGROUP BY dataset\nORDER BY undescribed DESC;", 'Documentation gaps as a query.', 'A rule in metadata validation.', 'Counting only NULLs, not blanks.', 'Find gaps before generating docs.', '#concepts',
          output="With rows ('claims','claim_id','claim key',0), ('claims','notes','',0), ('quotes','quote_id',NULL,0): one undescribed column each for claims and quotes (equal counts, so their order may vary)."),
        Q(6, 'I', 'coding', 'Coding', 'Write a contract check that a reader class returns nothing when given the state from a previous read and no new data exists.', 'Read twice.', 'def resumes_from_state(cls):\n    reader = cls(\'claims\')\n    _, state = reader.read(None)\n    again, _ = reader.read(state)\n    return again == []', 'State must be honoured.', 'Also check that new rows appear after state.', 'Only testing the first read.', 'Read, save, read again.', '#lab',
          output='True for FileReader and TableReader; False for ForgetfulReader, which returns all 3 rows again.'),
        Q(7, 'I', 'error-type', 'Debugging', 'A plug-in raises KeyError for a missing source; the contract asks for LookupError, and KeyError is a subclass of it. Why does the lab still fail it?', 'Agreed error.', 'The framework distinguishes "source missing" from programming errors such as a missing dictionary key. The lab requires the agreed error itself (not KeyError) so a bug is not mistaken for a configuration problem and routed wrongly.', 'Error types drive routing.', 'A framework-specific exception class.', 'Accepting any exception.', 'Errors are part of the contract.', '#lab'),
        Q(8, 'I', 'regen', 'Scenario', 'A template change is intended. How should golden files be updated?', 'Explicit and reviewed.', 'Run an explicit regeneration command, commit the new golden files with the template change, and review the diff, which shows the effect on each representative dataset.', 'Changes are visible.', 'Approval by a second person.', 'Tests that rewrite golden files silently.', 'Regenerate on purpose, review the diff.', '#lab'),
        Q(9, 'A', 'e2e', 'Architecture design', 'Design an end-to-end test for the framework.', 'Tiny data, real checks.', 'A dozen rows per source type with planted problems, run through onboarding, load, quality rules, publish and reconciliation in a temporary database; assert on audit rows, quarantine, reconciliation results and idempotent reruns. Runs in seconds in CI.', 'Tests the joins between parts.', 'A shared staging environment.', 'Only asserting no exceptions.', 'Small, complete, checked.', '#concepts'),
        Q(10, 'A', 'representative', 'Scenario', 'How do you choose datasets for golden files?', 'Shapes.', 'One per distinct shape: each source type, full and incremental, with and without personal data, with drift policies and rule types. Add a new one when a new shape appears.', 'Coverage of behaviour, not volume.', 'Golden files for all datasets.', 'One huge golden file.', 'One per shape.', '#concepts'),
        Q(11, 'A', 'two-docs', 'Scenario', 'What belongs in generated dataset documents and what in a hand-written onboarding guide?', 'Audiences.', 'Generated: per dataset facts from metadata for consumers. Hand-written: the process for producers and engineers, how to add a source, fill metadata, run validation and tests, written once and referring to generated pages.', 'Generate facts, write process.', 'A tutorial notebook.', 'Hand-writing per-dataset facts.', 'Facts generated, process written.', '#concepts'),
        Q(12, 'A', 'doc-ci', 'Technology selection', 'How do you keep generated documents and metadata in step?', 'CI check.', 'Regenerate in CI and fail if committed documents differ, or publish documents directly from the metadata release so there is no committed copy to drift.', 'Drift becomes impossible or visible.', 'A catalogue that reads metadata live.', 'Periodic manual refresh.', 'Compare or publish from source.', '#lab'),
        Q(13, 'X', 'promises', 'Architecture design', 'How do you decide what to test in a framework with hundreds of features?', 'Promises.', 'List the promises metadata makes (watermarks advance, rules block, deletes detected, reruns idempotent, alerts routed) and ensure each has a test that fails if broken. Prioritise promises whose failure is silent.', 'Silent failures first.', 'Risk-based testing.', 'Chasing coverage percentages.', 'Test the promises.', '#concepts'),
        Q(14, 'X', 'versions', 'Scenario', 'Plug-ins are built by several teams against different framework versions. How do contract tests help?', 'Versioned contracts.', 'Version the contract suite with the interface; each plug-in declares the interface version it supports; CI runs the matching suite; deprecations give notice before old versions are removed.', 'Compatibility made explicit.', 'One plug-in repository.', 'Breaking interfaces without notice.', 'Versioned interface, versioned tests.', '#concepts'),
        Q(15, 'X', 'test-data', 'Open-ended', 'Where should test data for the framework come from?', 'Synthetic.', 'Small synthetic datasets with planted problems, checked into the repository, never copies of production personal data. Add a case for each incident so it cannot recur.', 'Safe and reproducible.', 'Masked production samples with approval.', 'Copying production tables.', 'Synthetic, small, planted.', '#concepts'),
    ],
    'mistakes': [
        M('Testing plug-ins by hand', 'Quick demo works.', 'Quiet contract breaks in production.', 'Shared contract suite.', 'None.'),
        M('No golden files', 'Templates look fine.', 'One change alters every dataset.', 'Golden files with reviewed diffs.', 'Throwaway generators.'),
        M('Hand-written dataset pages', 'Flexible.', 'Stale, incomplete documentation.', 'Generate from metadata.', 'Business narrative, stored in metadata.'),
        M('Production data in tests', 'Realistic.', 'Privacy risk.', 'Synthetic data with planted problems.', 'Approved masked samples.')],
    'decision': {'intro': 'Which test for which part?', 'rows': [
        ('Functions and compilers', 'Unit tests', 'Fast and precise.'),
        ('Plug-ins from any team', 'Shared contract tests', 'Same promises everywhere.'),
        ('Generated SQL, DAGs, YAML', 'Golden files', 'Visible diffs.'),
        ('Metadata changes', 'Repository validation', 'Catch errors before running.'),
        ('Documentation', 'Generate and compare', 'Never stale.')]},
    'assessment': {
        'quiz': [
            Z('Pass', 'How many plug-ins passed every contract check?', ['2', '4', '1', '3'], 'file and table.'),
            Z('Tuple', 'Which checks did api_tuple fail?', ['returns dicts and same keys', 'resumes and clear error', 'all four', 'none'], 'Tuples are not dicts.'),
            Z('Forget', 'What did forgetful do with saved state?', ['Ignored it and re-read all rows', 'Used it correctly', 'Deleted it', 'Raised an error'], 'Hence duplicates.'),
            Z('Golden', 'What did the golden test catch?', ['SELECT changed to select distinct', 'A missing column', 'A slower query', 'Nothing'], 'A template change.'),
            Z('Stale', 'Which line was missing from the committed document?', ['The claimant_email row', 'The owner', 'The rerun command', 'The schedule'], 'A personal-data column.'),
            Z('Data', 'Where should framework test data come from?', ['Small synthetic sets with planted problems', 'Production copies', 'Random generators only', 'Nowhere'], 'Safe and reproducible.')],
        'assignment': '<p>Write a contract suite of five checks for an interface in a framework you know and run it against at least three implementations, one deliberately broken. Add golden-file tests for one generator and a generated documentation page with a stale check. Explain your test layers in half a page.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: contract suite 3, golden files 2, documentation with check 3, explanation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Contract tests once, run for every plug-in.', 'Golden files protect generators.', 'Regenerate golden files on purpose and review diffs.', 'Generate documentation from metadata.', 'Check for stale documents in CI.'],
        'terms': [('Contract test', 'Promises tested for all implementations.'), ('Golden file', 'Approved output copy.'), ('Regression', 'Something that stopped working.'), ('Generated documentation', 'Docs from metadata.'), ('Stale documentation', 'Docs that no longer match.')],
        'configs': [('golden datasets', 'one per shape', 'Representative'), ('contract version', 'per interface', 'Declared by plug-ins'), ('doc check', 'in CI', 'Fail on difference')],
        'practices': ['Add a test for every incident.', 'Use synthetic data.', 'Store business purpose in metadata.'],
        'talking': ['Shared code needs shared protection.', 'The contract is the real interface.', 'If it can drift, generate it.']},
    'references': [
        {'title': 'Python unittest', 'url': 'https://docs.python.org/3/library/unittest.html', 'version': '3.x', 'note': 'Test framework used in every lab, including subTest.'},
        {'title': 'Python difflib', 'url': 'https://docs.python.org/3/library/difflib.html', 'version': '3.x', 'note': 'Diffs for golden files and stale documents.'},
        {'title': 'Martin Fowler: Contract Test', 'url': 'https://martinfowler.com/bliki/ContractTest.html', 'version': 'article', 'note': 'The idea of testing promises at boundaries.'},
        {'title': 'Diátaxis documentation framework', 'url': 'https://diataxis.fr/', 'version': 'current', 'note': 'Separating reference, how-to and explanation.'}],
}
