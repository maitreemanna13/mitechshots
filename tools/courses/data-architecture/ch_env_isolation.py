"""Chapter: Environment isolation: development, test and production (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/env_isolation (Python standard library
with SQLite). All data is generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'environments-isolation',
    'title': 'Environment Isolation: Development, Test and Production Without Leaks',
    'description': 'Separate dev, test and prod with per-environment config, schema parity checks, masked test '
                   'subsets, scoped identities and scans for leaked prod data.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with SQLite (standard library). Unity Catalog bindings shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Automating Databricks deployments (this module).', 'Data protection: classification, masking and tokenisation (Module 13) helps.'],
    'objectives': [
        'Choose isolation boundaries: accounts, workspaces, catalogs and identities per environment.',
        'Drive environment differences through configuration, and find hard-coded environment names.',
        'Check schema parity so that a change tested in test behaves the same in prod.',
        'Build realistic test data from prod by subsetting with referential integrity and masking personal data.',
        'Check access grants and scan lower environments for production personal data.',
    ],
    'why': '<p>Kestrel Freight\'s "dev" read prod tables to get realistic data, a CI identity for dev could write to prod, and a debugging session left 25 real customer emails in a dev table. Nothing failed, but one bad deploy or one leaked laptop could have hurt customers. Environment isolation lets people move fast in dev without risk to prod.</p>'
           '<p>The lab gives each environment its own SQLite database. Config is resolved per environment, and a code scan finds two hard-coded <code>kestrel_prod</code> references. A parity check finds a dev column typed TEXT where prod has REAL. Test data takes 20 of 400 customers with all 183 of their shipments: no orphans, emails masked, and an identical rebuild with the same key. The grant check flags engineers reading prod and the dev CI identity writing to prod. A scan of dev finds the 25 copied prod emails without moving any prod values.</p>',
    'roles': ['Data Platform Engineer', 'Data Engineer', 'Security Engineer', 'Data Architect'],
    'outcomes': ['An isolation design.', 'A safe test-data process.', 'Automated checks for leaks and grants.'],
    'concepts': {
        'simple': ul(
            '<strong>Dev</strong> is for building, <strong>test</strong> (or staging) for proving, <strong>prod</strong> for real users.',
            '<strong>Isolation</strong> means a mistake in one environment cannot change or expose another.',
            '<strong>Promote code, not data</strong>: the same code moves up; each environment has its own data.',
            '<strong>Configuration</strong>, not code edits, says which catalog, size and alert address each environment uses.'),
        'intermediate': '''
<p><strong>Boundaries.</strong> From strongest to weakest: separate cloud accounts, separate workspaces, separate catalogs in one metastore, separate schemas. Kestrel puts prod in its own AWS account and workspace. Dev and test share an account but have separate catalogs, and workspace-catalog binding stops the dev workspace from even seeing the prod catalog.</p>
<p><strong>Configuration per environment.</strong> One base config plus small overlays: catalog <code>kestrel_{env}</code>, workers 1, 2 and 6, alerts to dev or on-call, schedules paused outside prod. Code reads the config, so the same commit runs everywhere. A simple scan finds <code>kestrel_prod</code> written into a SQL model and an export path, both of which would make dev read or write prod.</p>
<p><strong>Schema parity.</strong> If test has a different schema from prod, a passing test proves little. Compare tables, columns and types against prod after each deployment. Dev may run ahead (a new <code>loyalty_tier</code> column), but a type difference (<code>weight_kg</code> TEXT against REAL) is a bug waiting to happen.</p>''',
        'advanced': '''
<p><strong>Test data from prod, safely.</strong> Subset by an entity (customers), then take everything linked to it (all their shipments), so that joins behave as in prod. Mask personal fields with a keyed hash (HMAC): the same email always maps to the same token, which keeps joins working, but the token cannot be reversed without the key. Generalise quasi-identifiers (postcode to its outward part). Use a fixed seed and key, so the test set is reproducible.</p>
<p><strong>Identities per environment.</strong> One CI service principal per environment, each able to write only its own environment. Engineers get full rights in dev, read in test, and only metadata in prod, with break-glass access for incidents that is time-limited and logged.</p>
<p><strong>Leak detection without leaking.</strong> To check dev for prod emails, compare keyed hashes rather than copying prod values into the scanner. Run the scan on schedule across lower environments and alert on any match. The lab finds 25 matches in <code>customers.email</code>.</p>''',
        'architect': '''
<p><strong>Cost against isolation.</strong> Separate accounts per environment cost more effort (networking, identity, duplicated platform resources) but give the cleanest blast radius. Most regulated teams isolate prod fully, and share infrastructure between dev and test with catalog-level separation.</p>
<p><strong>Ephemeral environments.</strong> Short-lived per-branch environments (a bundle dev copy plus a cloned subset of test data) let reviewers run the change. Shallow clones or zero-copy clones keep them cheap. Tear them down automatically.</p>
<p><strong>Promotion path.</strong> The same artefact, the same schema migration scripts and config overlays move dev -> test -> prod (chapters 2 and 5). Schema changes are applied by migrations, never by hand, so that parity holds.</p>''',
    },
    'diagrams': [
        {'id': 'bounds', 'title': 'Kestrel Freight\'s environment boundaries',
         'caption': 'Prod in its own account and workspace; dev and test share an account with separate catalogs.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="eb-t eb-d" class="dg">
<title id="eb-t">Environment boundaries</title>
<desc id="eb-d">Non-prod account with dev and test workspaces and catalogs; prod account with prod workspace and catalog. Each has its own CI service principal. Code is promoted left to right; data is not.</desc>
<rect class="dg-box" x="20" y="20" width="360" height="130"/><text class="dg-txt" x="30" y="40">non-prod account</text>
<rect class="dg-box" x="40" y="55" width="150" height="70"/><text class="dg-txt" x="50" y="78">dev</text><text class="dg-mut" x="50" y="98">kestrel_dev</text><text class="dg-mut" x="50" y="114">sp-ci-dev</text>
<rect class="dg-box" x="210" y="55" width="150" height="70"/><text class="dg-txt" x="220" y="78">test</text><text class="dg-mut" x="220" y="98">kestrel_test</text><text class="dg-mut" x="220" y="114">sp-ci-test</text>
<rect class="dg-acc" x="420" y="20" width="200" height="130"/><text class="dg-txt" x="430" y="40">prod account</text>
<rect class="dg-box" x="440" y="55" width="160" height="70"/><text class="dg-txt" x="450" y="78">prod</text><text class="dg-mut" x="450" y="98">kestrel_prod</text><text class="dg-mut" x="450" y="114">sp-ci-prod</text>
<text class="dg-mut" x="20" y="172">code is promoted dev -> test -> prod; data is not</text></svg>'''},
        {'id': 'subset', 'title': 'Masked subset with integrity',
         'caption': '20 of 400 customers, all 183 of their shipments, no orphans, emails masked with a keyed hash.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="ms-t ms-d" class="dg">
<title id="ms-t">Building test data</title>
<desc id="ms-d">Prod customers 400 and shipments 3000; sample 5 percent of customers; take all their shipments; mask name and email with HMAC; generalise postcode; test has 20 customers and 183 shipments.</desc>
<rect class="dg-box" x="20" y="35" width="160" height="45"/><text class="dg-txt" x="30" y="62">prod 400 / 3,000</text>
<rect class="dg-box" x="230" y="35" width="180" height="45"/><text class="dg-txt" x="240" y="55">sample customers</text><text class="dg-mut" x="240" y="72">+ all their shipments</text>
<rect class="dg-acc" x="460" y="35" width="160" height="45"/><text class="dg-txt" x="470" y="55">test 20 / 183</text><text class="dg-mut" x="470" y="72">HMAC masked</text>
<g class="dg-line"><line x1="180" y1="57" x2="230" y2="57"/><line x1="410" y1="57" x2="460" y2="57"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Configure three environments, check parity, build masked test data, check grants and scan for leaks.',
        'setup': '<p>Python 3.10 or later; standard library only (SQLite in memory).</p>',
        'steps': [
            '<strong>Run</strong> <code>python envs_lab.py</code>. Which finding would hurt prod first?',
            '<strong>Fix</strong> the two hard-coded names so that the code reads the catalog and bucket from config.',
            '<strong>Change</strong> the subset to sample shipments instead of customers. What happens to orphans and joins?',
            '<strong>Explain</strong> why the leak scan hashes both sides with a key, instead of copying prod emails into the scanner.',
            '<strong>Add</strong> a phone-number column to customers and extend masking and the leak scan to cover it.',
        ],
        'code': [
            tested('envs.py: config, parity, test data, access, leak scan', 'env_isolation/envs.py'),
            tested('envs_lab.py', 'env_isolation/envs_lab.py', 'env_isolation/envs_lab'),
            tested('test_envs.py', 'env_isolation/test_envs.py'),
        ],
        'verify': ul('Two hard-coded prod names found.', 'Parity: dev weight_kg TEXT vs prod REAL; test matches prod.', 'Test: 20 customers, 183 shipments, 0 orphans, 0 leaks; dev: 25 leaked emails.'),
        'extend': ul('Add a schema migration that brings dev\'s type back in line.', 'Build an ephemeral per-branch environment and tear it down.'),
    },
    'scenarios': [
        {'id': 'sc-binding', 'title': 'Dev could see prod', 'industry': 'Logistics', 'kind': 'Isolation', 'context': 'One metastore, three workspaces.', 'architecture': 'Unity Catalog.', 'volume': '3 catalogs.',
         'problem': 'Dev notebooks queried prod.', 'symptoms': ul('Prod tables in dev queries.'), 'impact': 'Exposure and accidental writes.',
         'investigation': ol('Grants and query history.'), 'root_cause': 'Catalogs visible from every workspace.', 'mitigation': 'Revoke grants.',
         'solution': 'Bind the prod catalog to the prod workspace only; per-env service principals.',
         'steps': ol('Bind catalogs.', 'Scope identities.'),
         'code': snippet('Unity Catalog (untested)', '''-- make kestrel_prod reachable only from workspaces it is bound to (binding set in admin settings or API)
ALTER CATALOG kestrel_prod SET ISOLATION MODE ISOLATED;
GRANT USE CATALOG, SELECT ON CATALOG kestrel_test TO `grp-data-engineers`;''', 'sql', 'untested'),
         'alternatives': ul('Separate metastores per region and account.'), 'tradeoffs': 'Admin overhead.', 'validation': 'Query from dev fails.', 'monitoring': 'Cross-env access attempts.',
         'interview': '"Dev should not be able to see prod, let alone write to it."'},
        {'id': 'sc-testdata', 'title': 'Test data nobody trusted', 'industry': 'Logistics', 'kind': 'Test data', 'context': 'Random 1% of shipments.', 'architecture': 'Nightly copy.', 'volume': '1% sample.',
         'problem': 'Joins empty in test.', 'symptoms': ul('Orphan shipments.', 'Tests pass on empty joins.'), 'impact': 'Bugs reach prod.',
         'investigation': ol('Orphan counts.'), 'root_cause': 'Sampling the child table.', 'mitigation': 'Entity subset.',
         'solution': 'Subset by entity with all related rows; keyed masking; reproducible seed.',
         'steps': ol('Choose entity.', 'Follow keys.', 'Mask.'), 'code': snippet('Subset', '''keep = sample(customers, 5%); copy customers in keep; copy shipments where customer_id in keep''', 'text'),
         'alternatives': ul('Synthetic data generators.'), 'tradeoffs': 'Rare cases may be missed.', 'validation': 'Orphan count zero.', 'monitoring': 'Test data freshness.',
         'interview': '"Subset by entity so joins behave like prod."'},
        {'id': 'sc-leak', 'title': '25 emails in dev', 'industry': 'Logistics', 'kind': 'Data leak', 'context': 'Debugging a customer issue.', 'architecture': 'Dev catalog.', 'volume': '25 rows.',
         'problem': 'Prod personal data in dev.', 'symptoms': ul('Leak scan match.'), 'impact': 'Privacy breach risk.',
         'investigation': ol('Leak scan.', 'Audit log.'), 'root_cause': 'Manual copy.', 'mitigation': 'Rows deleted, incident logged.',
         'solution': 'Scheduled keyed-hash scans; no prod read for engineers; break-glass with logging.',
         'steps': ol('Scan.', 'Alert.', 'Restrict.'), 'code': snippet('Scan', '''prod_hashes = {hmac(key, email) for email in prod.customers}
hits = [col for col in dev_columns if any(hmac(key, v) in prod_hashes for v in col)]''', 'python', 'illustrative'),
         'alternatives': ul('DLP scanning tools such as Amazon Macie.'), 'tradeoffs': 'Scan cost.', 'validation': 'Seeded leak found.', 'monitoring': 'Matches per scan.',
         'interview': '"Scan for leaks with keyed hashes, never by copying prod values."'},
    ],
    'questions': [
        Q(1, 'E', 'why', 'Conceptual', 'Why isolate environments?', 'Blast radius.', 'So mistakes or experiments in dev and test cannot change or expose prod.', 'Foundations.', 'Tidiness.', 'Shared everything.', 'Contain mistakes.'),
        Q(2, 'E', 'promote', 'Multiple choice', 'What moves between environments?', 'Code.', 'Code, configuration overlays and migrations; not data.', 'Promotion.', 'Data.', 'Copying prod data down.', 'Code not data.', '#concepts',
          options=['Code and configuration', 'Production data', 'Credentials', 'Notebook outputs'], answer=0),
        Q(3, 'E', 'config', 'Conceptual', 'How should code know which catalog to use?', 'Config.', 'From environment configuration, never hard-coded names.', 'Config.', 'Hard-code.', 'kestrel_prod in SQL.', 'Config.'),
        Q(4, 'E', 'mask', 'Conceptual', 'Why mask with a keyed hash rather than random values?', 'Consistency.', 'The same input maps to the same token, so joins still work, and it cannot be reversed without the key.', 'Masking.', 'Random.', 'Plain hashes guessable.', 'HMAC.'),
        Q(5, 'I', 'parity', 'Scenario', 'Test has weight_kg as TEXT and prod as REAL. Why does it matter?', 'Behaviour.', 'Sorting, comparisons and casts behave differently, so passing tests do not prove prod behaviour; fix with a migration.', 'Parity.', 'It doesn\'t.', 'Manual schema edits.', 'Migrations.', '#lab'),
        Q(6, 'I', 'subset', 'Scenario', 'Why sample customers and take all their shipments?', 'Integrity.', 'Sampling child rows leaves orphans and empty joins; entity subsets keep relationships intact.', 'Test data.', 'Random rows.', 'Orphans.', 'Entity subset.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a keyed masking function.', 'HMAC.', "import hmac, hashlib\ndef mask(value, key):\n    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:12]", 'Masking.', 'sha256 alone.', 'Unkeyed hashes.', 'HMAC.', '#lab',
          output="mask('ana.shah0@mail.example', b'test-env-key') -> 'e1747f7504f1' (the same every run)"),
        Q(8, 'I', 'sql', 'SQL', 'Count shipments whose customer is missing in test.', 'Anti-join.', "SELECT COUNT(*)\nFROM shipments s LEFT JOIN customers c USING (customer_id)\nWHERE c.customer_id IS NULL;", 'Integrity.', 'NOT IN.', 'Ignoring orphans.', 'Left join.', '#lab',
          output='0'),
        Q(9, 'A', 'ci', 'Scenario', 'The dev CI identity can write to prod. What do you change?', 'Scope.', 'One CI identity per environment, each with write only to its own environment; prod identity used only by the prod deploy job.', 'Identity.', 'Shared identity.', 'One SP for all.', 'Per-env identities.', '#lab'),
        Q(10, 'A', 'eng', 'Scenario', 'Engineers want prod access to debug. What do you offer?', 'Alternatives.', 'Masked test data, metadata and logs in prod, and time-limited, logged break-glass access when needed.', 'Access.', 'Permanent read.', 'Standing prod access.', 'Break-glass.', '#concepts'),
        Q(11, 'A', 'ephemeral', 'Scenario', 'How do you give each pull request a realistic environment cheaply?', 'Ephemeral.', 'Per-branch bundle deployment plus a shallow or zero-copy clone of test data; automatic teardown.', 'Environments.', 'Shared dev.', 'Long-lived copies.', 'Clone and tear down.', '#concepts'),
        Q(12, 'A', 'levels', 'Scenario', 'Accounts, workspaces or catalogs: which boundary for prod?', 'Strength.', 'Separate account and workspace for prod in regulated settings; catalog separation is enough between dev and test.', 'Design.', 'Schemas only.', 'Same workspace for all.', 'Strongest for prod.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design environment isolation for Kestrel Freight.', 'Components.', 'Prod account and workspace; non-prod account with dev and test catalogs; catalog-workspace binding; per-env CI identities; config overlays; migrations for schema; parity checks after deploy; masked entity subsets for test; leak scans; break-glass; ephemeral PR environments.', 'Synthesis.', 'One workspace.', 'Prod data in dev.', 'Boundaries plus checks.', '#concepts'),
        Q(14, 'X', 'synthetic', 'Open-ended', 'Masked prod subsets or synthetic data?', 'Trade-off.', 'Subsets keep real distributions and edge cases but carry residual risk; synthetic is safe but may miss real quirks. Many teams use masked subsets in test and synthetic in dev and CI.', 'Test data.', 'Prod copies.', 'One answer.', 'Both, by environment.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Unity Catalog catalogs, workspace bindings and grants; service principals; Delta shallow clone for ephemeral data; AWS Organizations for accounts; Amazon Macie for PII discovery in S3; bundles for per-env deploys.', 'Tooling.', 'One workspace.', 'Manual copies.', 'Catalog plus accounts.', '#concepts'),
    ],
    'mistakes': [
        M('Dev reads prod', 'Realistic data.', 'Exposure and accidents.', 'Masked test data.', 'Metadata only.'),
        M('Hard-coded environment names', 'Quick.', 'Wrong environment at runtime.', 'Config overlays.', 'None.'),
        M('Sampling child tables', 'Simple.', 'Orphans and empty joins.', 'Entity subsets.', 'Single-table tests.'),
        M('One CI identity for all', 'Fewer secrets.', 'Dev pipeline can break prod.', 'Per-env identities.', 'None.')],
    'decision': {'intro': 'Which control for which risk?', 'rows': [
        ('Wrong environment used', 'Config and code scan', 'Hard-coding.'),
        ('Tests unlike prod', 'Schema parity and entity subsets', 'False confidence.'),
        ('Cross-environment writes', 'Per-env identities and bindings', 'Blast radius.'),
        ('Personal data in lower envs', 'Masking and leak scans', 'Privacy.')]},
    'assessment': {
        'quiz': [
            Z('Hard', 'Hard-coded prod names found?', ['2', '0', '4', '1'], 'Scan.'),
            Z('Par', 'Parity finding?', ['weight_kg TEXT vs REAL', 'missing table', 'none', 'extra index'], 'Type drift.'),
            Z('Sub', 'Test subset?', ['20 customers, 183 shipments', '400 / 3000', '5 / 50', '20 / 3000'], '5%.'),
            Z('Orph', 'Orphan shipments in test?', ['0', '183', '20', '17'], 'Entity subset.'),
            Z('Grant', 'Grant violations?', ['2', '0', '1', '8'], 'Engineers and dev CI.'),
            Z('Leak', 'Emails found in dev?', ['25', '0', '400', '20'], 'Copied rows.')],
        'assignment': '<p>Design environment isolation for a platform you know: boundaries, identities, configuration, schema promotion, test data process, access policy and leak detection.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: boundaries and identities 3, config and parity 2, test data 3, leak detection 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Promote code, not data.', 'Config overlays per env.', 'Parity after every deploy.', 'Entity subsets, keyed masking.', 'Per-env identities.', 'Keyed-hash leak scans.'],
        'terms': [('Isolation boundary', 'Account, workspace, catalog or schema.'), ('Config overlay', 'Per-env values over a base.'), ('Schema parity', 'Same schema across envs.'), ('HMAC masking', 'Keyed, consistent token.'), ('Break-glass', 'Logged emergency access.')],
        'configs': [('OVERLAY', 'envs.py', 'Per-env config'), ('share', 'envs.py', '5% of customers'), ('GRANTS', 'envs.py', 'Access to check')],
        'practices': ['Bind prod catalog to prod workspace.', 'Migrations, not manual DDL.', 'Scheduled leak scans.', 'Ephemeral PR environments.'],
        'talking': ['Dev should not see prod.', 'Subset by entity.', 'Scan for leaks with keyed hashes.']},
    'references': [
        {'title': 'Databricks: Unity Catalog best practices', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices', 'version': 'current', 'note': 'Environments and catalogs.'},
        {'title': 'Databricks: workspace-catalog binding', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/workspace-catalog-binding', 'version': 'current', 'note': 'Isolating catalogs.'},
        {'title': 'AWS: organizing your AWS environment using multiple accounts', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html', 'version': 'current', 'note': 'Account boundaries.'},
        {'title': 'Python: hmac module', 'url': 'https://docs.python.org/3/library/hmac.html', 'version': '3.x', 'note': 'Keyed hashing.'}],
}
