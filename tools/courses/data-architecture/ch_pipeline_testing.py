"""Chapter: Testing data pipelines (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/pipeline_tests (Python standard library
with SQLite). All data is generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'testing-data-pipelines',
    'title': 'Testing Data Pipelines: Unit, Golden, Data, Contract, Property and Mutation Tests',
    'description': 'Test a pipeline at every layer, from unit and golden-file tests to data tests, contracts and '
                   'property tests, then use mutation testing to find gaps.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with SQLite (standard library). pytest, dbt and Hypothesis shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['CI/CD for data pipelines (this module).', 'Rule engines: Great Expectations and Soda (Module 14) helps.'],
    'objectives': [
        'Explain what each layer of pipeline testing catches, and what it misses.',
        'Write unit tests for transforms and golden-file tests for whole pipeline runs.',
        'Run data tests (not null, unique, accepted values, relationships) on loaded tables.',
        'Check a producer\'s data against a contract before deploying a consumer.',
        'Use property-based and mutation testing to judge how good the tests are.',
    ],
    'why': '<p>Kestrel Freight\'s delivery-SLA report had 92% test coverage, and still shipped a bug. A refactor changed <code>&lt;=</code> to <code>&lt;</code>, so shipments delivered exactly on the 3-day SLA counted as late. Every line was executed by a test, but no test checked the boundary. Coverage measures what runs, not what is checked.</p>'
           '<p>The lab tests one pipeline at six layers. Three unit tests pass. A golden-file test on 8 fixture shipments catches the boundary change as a difference on 4 November (2 on time becomes 1). Data tests on a bad batch flag a duplicate id, an unknown status, an unknown customer and a delivery before shipping. A contract test blocks a producer change that renamed <code>weight</code> and changed the date format. Five properties hold on 500 generated shipments. Finally, mutation testing shows the unit tests kill only 4 of 6 deliberate bugs, and two edge-case tests bring that to 6 of 6.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Platform Engineer', 'QA Engineer'],
    'outcomes': ['A layered test plan for a pipeline.', 'Reusable data and contract tests.', 'A way to measure test strength.'],
    'concepts': {
        'simple': ul(
            '<strong>Unit test</strong>: checks one small function with hand-made input.',
            '<strong>Golden-file test</strong>: runs the pipeline on a fixed input and compares with a saved, reviewed output.',
            '<strong>Data test</strong>: a query on real or loaded data that should return no bad rows.',
            '<strong>Contract test</strong>: checks that incoming data still has the columns and types we read.'),
        'intermediate': '''
<p><strong>Code tests and data tests are different.</strong> Code tests run in CI on fixtures, before deployment, and catch logic bugs. Data tests run in the pipeline on every batch, after deployment, and catch bad inputs. You need both. A perfect transform still produces wrong totals from a duplicated file.</p>
<p><strong>Unit tests.</strong> Keep transforms as pure functions (input in, output out, no I/O), so they are fast to test. Test the normal case, the edges (exactly on the SLA, very heavy parcels, lower-case status) and the failure cases.</p>
<p><strong>Golden files.</strong> A small, hand-picked fixture with known answers (the lab uses 8 shipments, including a return, a lost parcel and an in-transit one). The saved output is reviewed once, then any change shows up as a diff. Update the golden file only on purpose, in the same pull request as the logic change.</p>
<p><strong>Data tests.</strong> The standard set: <code>not_null</code>, <code>unique</code>, <code>accepted_values</code>, <code>relationships</code>, plus business rules such as "delivered on or after shipped". Each is a query that counts failing rows, so it scales to big tables.</p>''',
        'advanced': '''
<p><strong>Contracts.</strong> The consumer writes down what it reads (columns, types, nullability). In CI, the contract is checked against the producer\'s latest sample, or the producer checks it before releasing. Additive changes (new <code>carrier</code> column) are fine; removed or retyped columns block deployment.</p>
<p><strong>Property-based tests.</strong> Instead of hand-picking cases, generate hundreds of random inputs and check rules that must always hold: daily counts add up to the delivered total, on-time never exceeds count, rates stay between 0 and 1, input order does not matter. Libraries such as Hypothesis also shrink a failing input to the smallest example.</p>
<p><strong>Mutation testing.</strong> Change the code on purpose (<code>&lt;=</code> to <code>&lt;</code>, a wrong constant, a dropped filter) and rerun the tests. A mutant that survives shows a gap. The lab\'s unit tests run every statement of the transforms except one (<code>return None</code> for undelivered shipments), including both mutated boundary and constant lines, yet kill only 4 of 6 mutants. Tools such as mutmut automate this.</p>''',
        'architect': '''
<p><strong>A test strategy, not a pile of tests.</strong> Pull requests run unit, golden, contract and property tests (seconds). Merges run integration tests on a masked test environment (minutes). Every production batch runs data tests, which block, warn or quarantine depending on severity (Module 14).</p>
<p><strong>Fixtures as product.</strong> Keep fixtures small, readable and versioned next to the code. Add a row for every production bug, so it never comes back. Large realistic datasets belong in the test environment (chapter 6), not in the repository.</p>
<p><strong>Measuring quality.</strong> Line coverage is a floor, not a goal. Mutation score on critical transforms, the number of production incidents that tests should have caught, and time to run the suite are better signals.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'Where each test runs',
         'caption': 'Code tests run in CI before deployment; data tests run on every batch after deployment.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Test layers</title>
<desc id="tl-d">Pull request runs unit, golden, contract and property tests; merge runs integration tests in the test environment; every production batch runs data tests.</desc>
<rect class="dg-box" x="20" y="30" width="190" height="100"/><text class="dg-txt" x="30" y="52">pull request (seconds)</text>
<text class="dg-mut" x="30" y="74">unit, golden file</text><text class="dg-mut" x="30" y="92">contract, property</text><text class="dg-mut" x="30" y="110">mutation (nightly)</text>
<rect class="dg-box" x="230" y="30" width="180" height="100"/><text class="dg-txt" x="240" y="52">merge (minutes)</text>
<text class="dg-mut" x="240" y="74">integration on</text><text class="dg-mut" x="240" y="92">masked test data</text>
<rect class="dg-acc" x="430" y="30" width="190" height="100"/><text class="dg-txt" x="440" y="52">every batch (prod)</text>
<text class="dg-mut" x="440" y="74">data tests: block,</text><text class="dg-mut" x="440" y="92">warn or quarantine</text>
<g class="dg-line"><line x1="210" y1="80" x2="230" y2="80"/><line x1="410" y1="80" x2="430" y2="80"/></g>
<text class="dg-mut" x="20" y="155">before deployment: is the code right?   after deployment: is the data right?</text></svg>'''},
        {'id': 'mutation', 'title': 'Mutation score',
         'caption': 'Unit tests kill 4 of 6 mutants; two edge-case tests kill the rest.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="mu-t mu-d" class="dg">
<title id="mu-t">Mutation testing</title>
<desc id="mu-d">Six mutants of the transforms. Unit tests kill unit check, upper case, status filter and rate rounding; the boundary and conversion factor mutants survive until edge-case tests are added.</desc>
<rect class="dg-box" x="20" y="30" width="280" height="60"/><text class="dg-txt" x="30" y="52">unit tests: 4 / 6 killed</text><text class="dg-mut" x="30" y="72">survived: boundary, factor</text>
<rect class="dg-acc" x="340" y="30" width="280" height="60"/><text class="dg-txt" x="350" y="52">+ edge cases: 6 / 6</text><text class="dg-mut" x="350" y="72">exactly 3 days; 1,000 lb</text>
<g class="dg-line"><line x1="300" y1="60" x2="340" y2="60"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Test Kestrel Freight\'s delivery-SLA pipeline at six layers and measure the tests with mutants.',
        'setup': '<p>Python 3.10 or later; standard library only. The fixture and golden file are in <code>fixtures/</code>.</p>',
        'steps': [
            '<strong>Run</strong> <code>python pipeline_lab.py</code>. Which layer caught the boundary change?',
            '<strong>Add</strong> a mutant that swaps <code>shipped</code> and <code>delivered</code> in <code>transit_days</code>. Which tests kill it?',
            '<strong>Add</strong> a data test that fails when a DELIVERED shipment has no delivery date.',
            '<strong>Change</strong> the contract so that <code>carrier</code> is required. What happens to the old fixture?',
            '<strong>Add</strong> a property: the total on-time count never exceeds the number of DELIVERED shipments.',
        ],
        'code': [
            tested('transforms.py: the code under test', 'pipeline_tests/transforms.py'),
            tested('ptest.py: six layers of tests', 'pipeline_tests/ptest.py'),
            tested('pipeline_lab.py', 'pipeline_tests/pipeline_lab.py', 'pipeline_tests/pipeline_lab'),
            tested('test_ptest.py', 'pipeline_tests/test_ptest.py'),
        ],
        'verify': ul('Golden diff on 2026-11-04: [3, 2, 0.667] becomes [3, 1, 0.333].', 'Bad batch fails 4 data tests; contract blocks the deploy.', 'Mutation score: 4/6, then 6/6.'),
        'extend': ul('Port the unit tests to pytest and the data tests to dbt.', 'Run mutation testing nightly on the critical transforms only.'),
    },
    'scenarios': [
        {'id': 'sc-coverage', 'title': '92% coverage, wrong SLA', 'industry': 'Logistics', 'kind': 'Test gap', 'context': 'Refactor of the SLA logic.', 'architecture': 'Python transforms, CI.', 'volume': '40,000 shipments a day.',
         'problem': 'On-time rate dropped 9 points overnight.', 'symptoms': ul('No test failed.', 'Ops complained.'), 'impact': 'Carrier penalties disputed.',
         'investigation': ol('Diff of the refactor.', 'Mutation run.'), 'root_cause': 'No test exactly on the boundary.', 'mitigation': 'Revert.',
         'solution': 'Edge-case tests, a golden file, and nightly mutation testing on critical code.',
         'steps': ol('Add boundary test.', 'Add golden fixture.', 'Track mutation score.'),
         'code': snippet('pytest (untested)', '''import pytest
from transforms import on_time, normalise

@pytest.mark.parametrize('shipped, expected', [('2026-10-31', True), ('2026-10-30', True), ('2026-10-29', False)])
def test_on_time_boundary(shipped, expected):
    row = normalise({'shipment_id': 'S1', 'customer_id': 'C1', 'status': 'DELIVERED', 'weight': '1',
                     'unit': 'kg', 'shipped': shipped, 'delivered': '2026-11-02'})
    assert on_time(row, sla_days=3) is expected''', 'python', 'untested'),
         'alternatives': ul('Property tests around the boundary.'), 'tradeoffs': 'Mutation runs are slow.', 'validation': 'Mutant killed.', 'monitoring': 'Mutation score trend.',
         'interview': '"Coverage tells you what ran, not what was checked."'},
        {'id': 'sc-contract', 'title': 'Producer renamed a column', 'industry': 'Logistics', 'kind': 'Contract', 'context': 'Carrier feed team released v2.', 'architecture': 'CSV drop to S3.', 'volume': 'Hourly files.',
         'problem': 'Weights all null.', 'symptoms': ul('Null weight_kg.', 'Billing low.'), 'impact': 'Under-billing.',
         'investigation': ol('Compare headers.'), 'root_cause': 'weight renamed to weight_value.', 'mitigation': 'Map the column.',
         'solution': 'Consumer-owned contract checked in both teams\' CI.',
         'steps': ol('Write contract.', 'Share sample files.', 'Block breaking changes.'),
         'code': snippet('dbt model contract (untested)', '''models:
  - name: stg_shipments
    config:
      contract:
        enforced: true
    columns:
      - name: shipment_id
        data_type: varchar
        data_tests: [not_null, unique]
      - name: weight_kg
        data_type: double''', 'yaml', 'untested'),
         'alternatives': ul('Schema registry for event streams.'), 'tradeoffs': 'Coordination between teams.', 'validation': 'Breaking sample rejected.', 'monitoring': 'Contract failures.',
         'interview': '"Additive is fine; removed or retyped columns block the deploy."'},
        {'id': 'sc-prop', 'title': 'Totals that did not add up', 'industry': 'Logistics', 'kind': 'Property', 'context': 'Daily SLA table.', 'architecture': 'Batch.', 'volume': '30 days.',
         'problem': 'Daily counts exceeded delivered total.', 'symptoms': ul('Returns counted.'), 'impact': 'Inflated volumes.',
         'investigation': ol('Invariant check.'), 'root_cause': 'Filter on delivered date instead of status.', 'mitigation': 'Fix filter.',
         'solution': 'Property tests on generated data in CI.',
         'steps': ol('List invariants.', 'Generate inputs.', 'Run in CI.'),
         'code': snippet('Hypothesis (untested)', '''from hypothesis import given, strategies as st

@given(st.lists(shipments(), max_size=200))   # shipments() is a custom strategy
def test_counts_add_up(rows):
    out = daily_sla(rows)
    assert sum(n for n, _, _ in out.values()) == sum(r['status'] == 'DELIVERED' for r in rows)''', 'python', 'untested'),
         'alternatives': ul('More hand-written cases.'), 'tradeoffs': 'Generators take effort.', 'validation': 'Bug reproduced.', 'monitoring': 'Same checks as data tests in prod.',
         'interview': '"Invariants catch bugs nobody thought to write a case for."'},
    ],
    'questions': [
        Q(1, 'E', 'layers', 'Conceptual', 'What is the difference between a code test and a data test?', 'When and what.', 'Code tests check logic on fixtures in CI before deployment; data tests check real data on every batch after deployment.', 'Foundations.', 'Same thing.', 'Only one kind.', 'Both.'),
        Q(2, 'E', 'golden', 'Conceptual', 'What is a golden-file test?', 'Snapshot.', 'Run the pipeline on a fixed input and compare with a saved, reviewed output.', 'Testing.', 'Live data.', 'Updating the golden file blindly.', 'Reviewed snapshot.'),
        Q(3, 'E', 'dtests', 'Multiple choice', 'Which is not a standard data test?', 'dbt set.', 'line_coverage is a code metric, not a data test.', 'Data tests.', 'None.', 'Mixing levels.', 'Know the set.', '#concepts',
          options=['line_coverage', 'not_null', 'unique', 'relationships'], answer=0),
        Q(4, 'E', 'pure', 'Conceptual', 'Why keep transforms as pure functions?', 'Testability.', 'No I/O means fast, simple unit tests with hand-made inputs.', 'Design.', 'Spark everywhere.', 'Reading files inside transforms.', 'Pure functions.'),
        Q(5, 'I', 'boundary', 'Scenario', 'Tests pass with 92% coverage but a <= became <. Why?', 'Checks.', 'No test used a value exactly on the boundary; coverage counts executed lines, not checked behaviour.', 'Gaps.', 'More coverage.', 'Trusting coverage.', 'Edge cases.', '#lab'),
        Q(6, 'I', 'contract', 'Scenario', 'The producer adds carrier and renames weight. Which change blocks?', 'Breaking.', 'The rename (missing weight) blocks; the new carrier column is additive and allowed.', 'Contracts.', 'Both.', 'Blocking additions.', 'Breaking vs additive.', '#lab'),
        Q(7, 'I', 'sql', 'SQL', 'Write the unique test for shipment_id that counts duplicated ids.', 'GROUP BY.', "SELECT COUNT(*) FROM (\n  SELECT shipment_id FROM shipments\n  GROUP BY shipment_id HAVING COUNT(*) > 1\n);", 'Data tests.', 'DISTINCT compare.', 'Counting rows not ids.', 'Group and filter.', '#lab',
          output='1   -- the bad batch repeats S003'),
        Q(8, 'I', 'coding', 'Coding', 'Write a property check that daily counts add up to the delivered total.', 'Invariant.', "def counts_add_up(rows, out):\n    delivered = sum(r['status'] == 'DELIVERED' for r in rows)\n    return sum(n for n, _, _ in out.values()) == delivered", 'Properties.', 'Fixed cases.', 'Checking only one day.', 'Invariant.', '#lab',
          output='True on 500 generated shipments; False when the filter uses delivered date instead of status'),
        Q(9, 'A', 'mutation', 'Scenario', 'What does a surviving mutant tell you?', 'Gap.', 'The tests do not check that behaviour; add a test that fails on the mutant, or accept it if it is equivalent.', 'Mutation.', 'Code bug.', 'Chasing 100% blindly.', 'Gap in tests.', '#lab'),
        Q(10, 'A', 'golden-update', 'Scenario', 'A logic change makes the golden test fail. What do you do?', 'Review.', 'Check the diff is intended, update the golden file in the same pull request, and have the reviewer read the diff.', 'Process.', 'Delete the test.', 'Regenerating without review.', 'Reviewed update.', '#concepts'),
        Q(11, 'A', 'severity', 'Scenario', 'A data test fails in prod. Should the pipeline stop?', 'Severity.', 'Depends: block for broken keys or contracts, warn for minor issues, quarantine bad rows where partial loads are safe.', 'Operations.', 'Always stop.', 'Always continue.', 'Severity levels.', '#concepts'),
        Q(12, 'A', 'fixtures', 'Scenario', 'How do you keep fixtures useful over time?', 'Curate.', 'Small and readable, versioned with code, one row per past production bug, generated data for volume.', 'Fixtures.', 'Copy prod.', 'Huge fixtures.', 'Curated fixtures.', '#concepts'),
        Q(13, 'X', 'strategy', 'Architecture design', 'Design the test strategy for Kestrel\'s pipelines.', 'Layers.', 'PR: unit, golden, contract, property; nightly mutation on critical code; merge: integration on masked test data; prod: data tests with severity; every incident adds a fixture row and test.', 'Synthesis.', 'Only unit tests.', 'Only prod checks.', 'Layered.', '#concepts'),
        Q(14, 'X', 'metrics', 'Open-ended', 'How do you measure whether your tests are good?', 'Beyond coverage.', 'Mutation score on critical code, escaped defects, time to run, flakiness; coverage only as a floor.', 'Quality.', 'Coverage target.', 'Gaming coverage.', 'Mutation and escapes.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools would you use?', 'Stack.', 'pytest for unit and golden tests, Hypothesis for properties, mutmut for mutation, dbt tests and model contracts or Great Expectations for data tests, and the Databricks notebook testing guidance for notebook code.', 'Tooling.', 'One tool.', 'Notebooks without tests.', 'Right tool per layer.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting line coverage', 'Easy metric.', 'Unchecked behaviour.', 'Edge cases and mutation.', 'None.'),
        M('Only code tests', 'CI is green.', 'Bad data still loads.', 'Data tests per batch.', 'None.'),
        M('Regenerating golden files blindly', 'Saves time.', 'Bugs become the expected output.', 'Review the diff.', 'None.'),
        M('Huge fixtures copied from prod', 'Realistic.', 'Slow, unreadable, risky.', 'Small curated fixtures.', 'Test environment.')],
    'decision': {'intro': 'Which test for which risk?', 'rows': [
        ('Logic bug in a function', 'Unit test with edge cases', 'Fast.'),
        ('Unintended output change', 'Golden-file test', 'Whole pipeline.'),
        ('Bad input data', 'Data tests per batch', 'Real data.'),
        ('Upstream schema change', 'Contract test', 'Before deploy.'),
        ('Weak tests', 'Mutation testing', 'Measures tests.')]},
    'assessment': {
        'quiz': [
            Z('Gold', 'Which layer caught the <= change?', ['Golden file', 'Unit tests', 'Data tests', 'Contract'], 'Snapshot diff.'),
            Z('Bad', 'Data tests failed on the bad batch?', ['4', '1', '6', '0'], 'Dup, status, customer, dates.'),
            Z('Con', 'Breaking contract findings?', ['2', '1', '0', '3'], 'Missing weight, date format.'),
            Z('Prop', 'Generated shipments?', ['500', '8', '50', '5,000'], 'Seed 7.'),
            Z('Mut', 'Mutants killed by unit tests alone?', ['4 of 6', '6 of 6', '2 of 6', '0 of 6'], 'Boundary and factor survive.'),
            Z('Edge', 'Edge-case tests added?', ['2', '1', '4', '6'], 'Boundary, heavy parcel.')],
        'assignment': '<p>Write a test plan for one of your pipelines: unit tests and edges, a golden fixture, data tests with severities, a contract, two properties, and where mutation testing is worth running.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: unit and golden 3, data tests and contract 3, properties 2, mutation and metrics 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Code tests before deploy, data tests after.', 'Edges matter more than coverage.', 'Golden files: review every diff.', 'Contracts: additive ok, breaking blocks.', 'Properties on generated data.', 'Mutation score measures tests.'],
        'terms': [('Fixture', 'Small fixed input.'), ('Golden file', 'Reviewed expected output.'), ('Data test', 'Query counting bad rows.'), ('Contract', 'Columns and types a consumer relies on.'), ('Mutant', 'Deliberately broken code.')],
        'configs': [('UNIT / EDGE', 'ptest.py', 'Test suites'), ('DATA_TESTS', 'ptest.py', 'Data test queries'), ('CONTRACT', 'ptest.py', 'Expected columns'), ('MUTANTS', 'ptest.py', 'Deliberate bugs')],
        'practices': ['One fixture row per production bug.', 'Contracts in both teams\' CI.', 'Nightly mutation on critical code.', 'Severity per data test.'],
        'talking': ['Coverage is a floor.', 'Test the data as well as the code.', 'A surviving mutant is a missing test.']},
    'references': [
        {'title': 'dbt: data tests', 'url': 'https://docs.getdbt.com/docs/build/data-tests', 'version': 'current', 'note': 'not_null, unique, relationships.'},
        {'title': 'dbt: unit tests', 'url': 'https://docs.getdbt.com/docs/build/unit-tests', 'version': 'current', 'note': 'Testing SQL logic.'},
        {'title': 'dbt: model contracts', 'url': 'https://docs.getdbt.com/docs/mesh/govern/model-contracts', 'version': 'current', 'note': 'Enforced columns and types.'},
        {'title': 'Databricks: unit testing for notebooks', 'url': 'https://docs.databricks.com/aws/en/notebooks/testing', 'version': 'current', 'note': 'Testing notebook code.'},
        {'title': 'Hypothesis documentation', 'url': 'https://hypothesis.readthedocs.io/en/latest/', 'version': 'current', 'note': 'Property-based testing.'},
        {'title': 'mutmut documentation', 'url': 'https://mutmut.readthedocs.io/en/latest/', 'version': 'current', 'note': 'Mutation testing for Python.'},
        {'title': 'Python: unittest', 'url': 'https://docs.python.org/3/library/unittest.html', 'version': '3.x', 'note': 'Standard library tests.'}],
}
