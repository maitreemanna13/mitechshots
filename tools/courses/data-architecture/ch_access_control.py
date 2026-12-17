"""Chapter: RBAC, ABAC, row-level and column-level security (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/access_policy (Python standard library,
sqlite3). All people and figures are invented. Harbour Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'access-control-rbac-abac',
    'title': 'Access Control That Scales: RBAC, ABAC, Row Filters and Column Masks',
    'description': 'See why role-based access explodes, write attribute-based row filters and column masks, '
                   'enforce them in SQL and verify them against an access matrix.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, sqlite3). Invented data.',
    'lab_minutes': 35,
    'prerequisites': ['Classification, masking, tokenisation and encryption (this module).', 'Lake Formation and cross-account data access (Module 11).'],
    'objectives': [
        'Explain RBAC and ABAC and when each fits.',
        'Calculate role explosion and avoid it.',
        'Write row filters and column masks driven by attributes and tags.',
        'Verify policies against an expected-access matrix.',
        'Run access reviews from the policies themselves.',
    ],
    'why': '<p>Harbour Bank operates in six regions and four business lines, with three clearance levels. Its access model is a role for each combination, and access requests take weeks. Analysts in one region can see another region\'s customers because a role was copied by mistake.</p>'
           '<p>The lab counts 72 roles for that model, and every new region adds 12 more. Three attribute-based policies replace them: a row filter by region and business line, column masks by clearance and tag, and a purpose rule for PII. The lab compiles them into one SQL view per user and checks them against 12 expected decisions, with no mismatches. It then answers "who can read email in clear?" from the policies. When one user changes job, a single attribute changes, and the expected-access matrix flags the new access for review.</p>',
    'roles': ['Security Architect', 'Data Architect', 'Platform Engineer', 'Data Owner'],
    'outcomes': ['An access model design.', 'Policies as code with tests.', 'An access review method.'],
    'concepts': {
        'simple': ul(
            '<strong>RBAC</strong>: permissions are granted to roles, and users get roles.',
            '<strong>ABAC</strong>: policies compare user attributes (region, clearance, purpose) with data attributes (tags, row values).',
            '<strong>Row-level security</strong>: users see only the rows they are allowed (row filter).',
            '<strong>Column-level security</strong>: users see some columns masked or hidden (column mask).'),
        'intermediate': '''
<p><strong>Role explosion.</strong> If access depends on region, line and clearance, RBAC needs a role for every combination: 6 × 4 × 3 = 72 roles, and 12 more per new region. People collect roles over time, and nobody can say why a user has a given role. Roles still work well for coarse permissions such as "can create jobs" or "can use this workspace".</p>
<p><strong>ABAC.</strong> Write the rule once: "users see rows in their regions and lines", "a column is shown in clear only if clearance is at least its tag", "PII is shown only for servicing or fraud purposes". User attributes come from the identity provider; data attributes come from classification tags. Adding a region adds nothing to the policies.</p>
<p><strong>Default deny.</strong> If an attribute is missing, the policy should deny. In the lab, a user with no region attribute would see no rows. Wildcards such as <code>*</code> for all regions must be granted explicitly and reviewed.</p>''',
        'advanced': '''
<p><strong>Enforce in the engine.</strong> Policies only work if every query goes through them. The lab compiles policies into SQL: a WHERE clause for the row filter and expressions in the SELECT list for the masks. Unity Catalog does the same with row filters and column masks attached to tables, and with tag-driven ABAC policies where available. Lake Formation uses LF-Tags and data filters. Do not rely on each dashboard to filter.</p>
<p><strong>Purpose as an attribute.</strong> Clearance says what a person may see; purpose says why they are looking. Lena (risk, all regions) has confidential clearance and sees every row with names masked. Even with PII clearance, the purpose rule would mask names, because risk analysis does not need them. This is data minimisation written as a policy.</p>
<p><strong>Verify policies like code.</strong> Keep an expected-access matrix (user, row, column, allowed) agreed with owners, and test the policies against it in CI. When tom moves to servicing, the matrix flags his new access to email so the owner can approve it or revert it.</p>''',
        'architect': '''
<p><strong>Layered model.</strong> RBAC for coarse platform rights: workspaces, compute, catalogue usage. ABAC for data: row filters and column masks driven by tags and identity attributes. Groups come from the identity provider (SCIM), never from local accounts. Service principals get the narrowest purpose.</p>
<p><strong>Access reviews from policy.</strong> Instead of reviewing role memberships one by one, ask the policy engine who can read each class of data, as the lab does for email. Owners review the answer each quarter and after reorganisations.</p>
<p><strong>Performance and correctness.</strong> Row filters run on every query: keep them simple (equality or IN on partition-friendly columns), use mapping tables for complex entitlements, and test plans. Masks must be applied to every path, including exports, shares and caches.</p>''',
    },
    'diagrams': [
        {'id': 'explosion', 'title': 'RBAC roles against ABAC policies',
         'caption': 'From the lab: 72 roles, growing with every new region, against three policies.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="ex-t ex-d" class="dg">
<title id="ex-t">Role explosion</title>
<desc id="ex-d">RBAC needs 6 regions times 4 lines times 3 clearances, 72 roles, and 12 more per region. ABAC uses three policies: row filter by region and line, column mask by clearance and tag, and PII by purpose.</desc>
<rect class="dg-warn" x="20" y="20" width="280" height="140"/><rect class="dg-acc" x="340" y="20" width="280" height="140"/>
<g class="dg-txt"><text x="35" y="45">RBAC</text><text x="355" y="45">ABAC</text></g>
<g class="dg-mut"><text x="35" y="75">6 x 4 x 3 = 72 roles</text><text x="35" y="100">+12 per new region</text><text x="35" y="125">role_uk_retail_pii ...</text><text x="35" y="150">grants pile up</text>
<text x="355" y="75">row filter: region, line</text><text x="355" y="100">mask: clearance vs tag</text><text x="355" y="125">PII only for purpose</text><text x="355" y="150">3 policies, any size</text></g></svg>'''},
        {'id': 'compile', 'title': 'Policy to SQL',
         'caption': 'Attributes and tags become a WHERE clause and masked expressions in each query.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Policy compiled to SQL</title>
<desc id="cp-d">User attributes from the identity provider and column tags from classification feed the policy engine, which produces SQL with a row filter and column masks, so every query returns only permitted values.</desc>
<rect class="dg-box" x="20" y="20" width="180" height="45"/><text class="dg-txt" x="30" y="47">user attributes (IdP)</text>
<rect class="dg-box" x="20" y="100" width="180" height="45"/><text class="dg-txt" x="30" y="127">column tags</text>
<rect class="dg-acc" x="250" y="55" width="140" height="55"/><text class="dg-txt" x="265" y="87">policy engine</text>
<rect class="dg-box" x="440" y="30" width="180" height="40"/><text class="dg-txt" x="450" y="55">WHERE region IN (..)</text>
<rect class="dg-box" x="440" y="95" width="180" height="40"/><text class="dg-txt" x="450" y="120">'***' AS email</text>
<line class="dg-line" x1="200" y1="42" x2="250" y2="75"/><line class="dg-line" x1="200" y1="122" x2="250" y2="95"/><line class="dg-line" x1="390" y1="75" x2="440" y2="50"/><line class="dg-line" x1="390" y1="95" x2="440" y2="115"/></svg>'''},
    ],
    'lab': {
        'goal': 'Replace 72 roles with three attribute-based policies, enforce them in SQL and verify them.',
        'setup': '<p>Python 3.10 or later; standard library only (sqlite3).</p>',
        'steps': [
            '<strong>Run</strong> <code>python policy_lab.py</code>. Read the SQL generated for sam. Which policy produced each part?',
            '<strong>Add</strong> a region <code>JP</code>. How many RBAC roles are added? How many policies change?',
            '<strong>Remove</strong> priya\'s <code>regions</code> attribute. What should happen? Make the code deny by default.',
            '<strong>Add</strong> an expected decision that fails, then change the policy until it passes.',
            '<strong>Write</strong> the quarterly access review for PII using <code>who_sees</code>.',
        ],
        'code': [
            tested('policy.py: roles, policies, SQL views, verification', 'access_policy/policy.py'),
            tested('policy_lab.py', 'access_policy/policy_lab.py', 'access_policy/policy_lab'),
            tested('test_policy.py', 'access_policy/test_policy.py'),
        ],
        'verify': ul('72 RBAC roles; 12 more per region.', '12 expected decisions, 0 mismatches.', 'Email readable in clear by priya (1 row) and fraud_bot (6 rows).', 'tom\'s move flags 1 change for review.'),
        'extend': ul('Write the same policies as Unity Catalog row filters and column masks on Databricks Free Edition.', 'Read user attributes from a mapping table instead of a dict.'),
    },
    'scenarios': [
        {'id': 'sc-copy', 'title': 'The copied role', 'industry': 'Banking', 'kind': 'RBAC', 'context': 'A role for Germany was copied from the UK role.', 'architecture': '72 roles.', 'volume': 'One copied role.',
         'problem': 'German analysts saw UK customers.', 'symptoms': ul('Access review missed it.'), 'impact': 'Data protection incident.',
         'investigation': ol('Compared role grants.'), 'root_cause': 'Manual role sprawl.', 'mitigation': 'Revoked.',
         'solution': 'ABAC row filter by region attribute; no per-region roles.',
         'steps': ol('Tag rows by region.', 'Write policy.', 'Remove roles.'), 'code': snippet('Filter', '''WHERE region IN (user regions)''', 'sql'),
         'alternatives': ul('Automated role generation.'), 'tradeoffs': 'Needs reliable attributes.', 'validation': 'Expected-access tests.', 'monitoring': 'Who-sees reports.',
         'interview': '"Write the rule once instead of 72 roles."'},
        {'id': 'sc-dashboard', 'title': 'Filtering in the dashboard', 'industry': 'Banking', 'kind': 'Enforcement', 'context': 'Region filter applied in BI tool.', 'architecture': 'Dashboards over shared tables.', 'volume': 'All regions.',
         'problem': 'Users queried tables directly.', 'symptoms': ul('Notebook queries bypassed filters.'), 'impact': 'Over-exposure.',
         'investigation': ol('Checked query paths.'), 'root_cause': 'Policy not in the engine.', 'mitigation': 'Row filter on table.',
         'solution': 'Enforce row filters and masks on the table so every path applies them.',
         'steps': ol('Attach filters.', 'Remove BI filters.', 'Test paths.'), 'code': snippet('Unity Catalog', '''ALTER TABLE accounts SET ROW FILTER region_filter ON (region);''', 'sql'),
         'alternatives': ul('Views only.'), 'tradeoffs': 'Query overhead.', 'validation': 'Test notebooks and exports.', 'monitoring': 'Audit logs.',
         'interview': '"If the engine does not enforce it, it is a suggestion."'},
        {'id': 'sc-mover', 'title': 'The mover', 'industry': 'Banking', 'kind': 'Review', 'context': 'Tom moved to servicing.', 'architecture': 'ABAC.', 'volume': '1 user.',
         'problem': 'New PII access appeared silently.', 'symptoms': ul('Attribute change only.'), 'impact': 'Unreviewed access.',
         'investigation': ol('Expected matrix flagged.'), 'root_cause': 'No review on attribute change.', 'mitigation': 'Owner approved.',
         'solution': 'Run the expected-access checks on every attribute change.',
         'steps': ol('Detect change.', 'Run checks.', 'Approve or revert.'), 'code': snippet('Check', '''check(db) -> [(user, row, column, expected, got)]''', 'python'),
         'alternatives': ul('Quarterly review only.'), 'tradeoffs': 'Review effort.', 'validation': 'Matrix coverage.', 'monitoring': 'Changes flagged.',
         'interview': '"Test access policies like code."'},
    ],
    'questions': [
        Q(1, 'E', 'rbac', 'Conceptual', 'What is the difference between RBAC and ABAC?', 'Roles versus attributes.', 'RBAC grants permissions to roles given to users; ABAC evaluates policies over user and data attributes at access time.', 'Foundations.', 'ACLs.', 'Thinking they are exclusive.', 'Roles versus attribute policies.'),
        Q(2, 'E', 'rls', 'Multiple choice', 'What does a row filter do?', 'Rows.', 'Limits which rows a user sees.', 'Concepts.', 'Masks columns.', 'Confusing with masks.', 'Limits rows.', '#concepts',
          options=['Limits the rows a user can see', 'Hides a column', 'Encrypts a table', 'Deletes rows'], answer=0),
        Q(3, 'E', 'mask', 'Conceptual', 'What does a column mask do?', 'Values.', 'Returns a masked or null value for a column unless the user meets the policy.', 'Concepts.', 'Views.', 'Dropping columns.', 'Masks values.'),
        Q(4, 'E', 'deny', 'Conceptual', 'Why should policies deny by default?', 'Missing data.', 'A missing or wrong attribute should lead to no access, not full access.', 'Safety.', 'Allow-lists.', 'Fail-open policies.', 'Fail closed.'),
        Q(5, 'I', 'explosion', 'Scenario', 'With 6 regions, 4 lines and 3 clearances, how many roles does RBAC need, and how many more for a seventh region?', 'Product.', '72 roles; 12 more per region.', 'Scaling.', 'Hierarchical roles.', 'Ignoring combinations.', '72, +12.', '#lab'),
        Q(6, 'I', 'purpose', 'Scenario', 'Lena has confidential clearance and a risk purpose. Why are names masked for her?', 'Purpose.', 'Names are PII; her clearance is below pii, and the purpose rule shows PII only for servicing or fraud.', 'Minimisation.', 'Role.', 'Clearance alone.', 'Clearance and purpose.', '#lab'),
        Q(7, 'I', 'engine', 'Scenario', 'Region filtering is done in dashboards. What is the risk?', 'Bypass.', 'Notebooks, exports and direct queries bypass it; enforce filters on the table in the engine.', 'Enforcement.', 'Views.', 'Trusting front ends.', 'Enforce in engine.', '#concepts'),
        Q(8, 'I', 'sql', 'SQL', 'Write a view that shows UK retail rows and masks email.', 'Filter and mask.', "CREATE VIEW v_priya AS\nSELECT account_id, region, line, balance, '***' AS email\nFROM accounts\nWHERE region IN ('UK') AND line IN ('retail');", 'SQL.', 'Row filter function.', 'Forgetting a filter.', 'WHERE plus mask.', '#lab',
          output='account_id | region | line   | balance | email\n1          | UK     | retail | 1200.0  | ***'),
        Q(9, 'A', 'uc', 'Configuration', 'Write a Unity Catalog row filter that limits rows to the user\'s region groups.', 'Function.', "CREATE FUNCTION region_filter(region STRING) RETURN\n  is_account_group_member('all_regions') OR is_account_group_member(concat('region_', lower(region)));\nALTER TABLE accounts SET ROW FILTER region_filter ON (region);", 'Platform.', 'Mapping table.', 'Filtering in BI.', 'Row filter function.', '#concepts'),
        Q(10, 'A', 'review', 'Scenario', 'How do you run an access review for PII with ABAC?', 'Policy query.', 'Ask the engine who can read each PII column in clear (who_sees), review with owners, and check changes against the expected matrix.', 'Review.', 'Role lists.', 'Reviewing role names only.', 'Query the policies.', '#lab'),
        Q(11, 'A', 'mapping', 'Scenario', 'Entitlements depend on a portfolio-to-desk mapping that changes weekly. How do you filter rows?', 'Mapping table.', 'A governed mapping table joined in the row filter (user to allowed portfolios), maintained by owners; keep the filter simple for performance.', 'Design.', 'Roles per portfolio.', 'Hard-coding lists.', 'Mapping table.', '#concepts'),
        Q(12, 'A', 'debug', 'Debugging', 'A user suddenly sees no rows. What do you check?', 'Attributes.', 'Their identity attributes or group memberships (SCIM sync), the filter function, and whether default deny triggered on a missing attribute.', 'Operations.', 'Grant admin.', 'Granting broad access to fix it.', 'Check attributes.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s access model.', 'Layers.', 'RBAC for platform rights; ABAC for data via tags and IdP attributes; row filters by region and line; masks by clearance and purpose; default deny; policies as code with an expected matrix in CI; who-sees reviews quarterly; audit logs.', 'Synthesis.', 'RBAC only.', 'Per-table grants.', 'RBAC plus ABAC.', '#concepts'),
        Q(14, 'X', 'tradeoff', 'Open-ended', 'When is RBAC better than ABAC?', 'Fit.', 'For coarse, stable permissions (workspace use, job creation, admin rights) and small estates; ABAC wins when access depends on several dimensions or changes often.', 'Judgement.', 'Hybrid.', 'One model for all.', 'Coarse versus fine.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'How do Unity Catalog and Lake Formation implement fine-grained access?', 'Services.', 'Unity Catalog: row filters, column masks, tags and ABAC policies where available. Lake Formation: LF-Tag based access and data filters for row and cell level, for AWS analytics services.', 'Tooling.', 'Custom proxies.', 'Assuming they share policies.', 'Native features per platform.', '#concepts'),
    ],
    'mistakes': [
        M('A role per combination', 'Familiar.', 'Role explosion.', 'ABAC for data.', 'Few dimensions.'),
        M('Filtering in dashboards', 'Easy.', 'Bypassed.', 'Enforce on tables.', 'None.'),
        M('Fail-open policies', 'Fewer tickets.', 'Missing attribute grants all.', 'Default deny.', 'None.'),
        M('Untested policies', 'Looks right.', 'Silent errors.', 'Expected-access matrix in CI.', 'None.')],
    'decision': {'intro': 'RBAC or ABAC?', 'rows': [
        ('Workspace and compute rights', 'RBAC (groups)', 'Coarse, stable.'),
        ('Rows by region or line', 'ABAC row filter', 'Many combinations.'),
        ('Sensitive columns', 'ABAC masks by tag', 'Follows classification.'),
        ('Complex, changing entitlements', 'Row filter with mapping table', 'Owner-maintained.')]},
    'assessment': {
        'quiz': [
            Z('Roles', 'RBAC roles in the lab?', ['72', '12', '3', '24'], '6 x 4 x 3.'),
            Z('Pol', 'ABAC policies in the lab?', ['3', '72', '1', '12'], 'Row, mask, purpose.'),
            Z('Mis', 'Mismatches against the expected matrix?', ['0', '1', '12', '3'], 'Policies hold.'),
            Z('Email', 'Who reads email in clear at first?', ['priya and fraud_bot', 'lena', 'everyone', 'tom'], 'Purpose rule.'),
            Z('Sam', 'What does sam see for balance?', ['NULL', 'Clear value', '***', 'Nothing: no rows'], 'Standard clearance.'),
            Z('Move', 'Changes flagged when tom moves?', ['1', '0', '72', '3'], 'Email on account 1.')],
        'assignment': '<p>For a dataset you know, list the access dimensions, count the RBAC roles needed, write ABAC policies, an expected-access matrix of at least ten decisions, and the access review process.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: dimensions 2, policies 3, matrix 3, review 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['RBAC explodes with dimensions.', 'ABAC: attributes and tags.', 'Row filters and masks in the engine.', 'Purpose limits PII.', 'Default deny.', 'Test against an expected matrix.'],
        'terms': [('RBAC', 'Role-based access control.'), ('ABAC', 'Attribute-based access control.'), ('Row filter', 'Limits rows per user.'), ('Column mask', 'Masks values per user.'), ('Purpose', 'Why a user accesses data.')],
        'configs': [('USERS', 'policy.py', 'User attributes'), ('COLUMNS', 'policy.py', 'Column tags'), ('EXPECTED', 'policy.py', 'Access matrix')],
        'practices': ['Groups from the IdP.', 'Policies as code.', 'Who-sees reviews.', 'Simple filters.'],
        'talking': ['Write the rule once instead of 72 roles.', 'If the engine does not enforce it, it is a suggestion.', 'Test access policies like code.']},
    'references': [
        {'title': 'Databricks: row filters and column masks', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks', 'version': 'current', 'note': 'Fine-grained access.'},
        {'title': 'AWS Lake Formation: tag-based access control', 'url': 'https://docs.aws.amazon.com/lake-formation/latest/dg/tag-based-access-control.html', 'version': 'current', 'note': 'LF-Tags.'},
        {'title': 'NIST SP 800-162: guide to attribute based access control', 'url': 'https://csrc.nist.gov/pubs/sp/800/162/upd2/final', 'version': '2019 update', 'note': 'ABAC definitions.'}],
}
