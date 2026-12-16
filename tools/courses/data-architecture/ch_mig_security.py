"""Chapter: Security and compliance during migration (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/mig_security (Python standard library;
all data synthetic). Not legal advice. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'migration-security-compliance',
    'title': 'Security and Compliance During Migration: Personal Data, Tokens, Residency and Evidence',
    'description': 'Finding personal data before it moves, tokenising it so joins still work, and checking '
                   'residency and encryption with evidence auditors accept.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (hashlib, hmac, re). Synthetic data only. Not legal advice: confirm obligations with your privacy and legal teams.',
    'lab_minutes': 35,
    'prerequisites': ['Cutover planning and rollback (this module).', 'Cloud security: IAM, KMS and Secrets Manager (Module 11).'],
    'objectives': [
        'Discover personal data by value patterns and by review before migration.',
        'Tokenise identifiers with a keyed function so joins still work.',
        'Explain why plain hashes of low-entropy identifiers are not protection.',
        'Check residency, encryption at rest and in transit for every dataset that moves.',
        'Produce evidence that the migration kept controls in place.',
    ],
    'why': '<p>Calder Mutual\'s migration team planned to copy production data into a development workspace to test conversions, with customer references "anonymised" by SHA-256. Marketing events were going to a US region by default.</p>'
           '<p>The lab scans a synthetic customer table and finds email, phone and card columns, with 100% of values matching. Customer reference and birth year need review by name, because patterns cannot judge them. Keyed tokens keep all 1,500 claim-to-customer joins. Tokens made with a different key join none, which is why key rotation re-tokenises everything together. A dictionary attack recovers all 500 plain SHA-256 references from 90,000 candidates in about a second; keyed tokens give the attacker nothing. Pre-migration control checks block 3 of 6 datasets: one for residency, one for a missing customer-managed key, one for TLS turned off.</p>',
    'roles': ['Data Architect', 'Security Architect', 'Data Protection Officer', 'Data Engineer'],
    'outcomes': ['A PII inventory.', 'A tokenisation design.', 'Control evidence per dataset.'],
    'concepts': {
        'simple': ul(
            '<strong>Know what moves</strong>: find personal and sensitive data before copying anything.',
            '<strong>Tokenise</strong>: replace identifiers with tokens; with the same key, the same value gives the same token, so joins still work.',
            '<strong>Hashing is not anonymising</strong>: small ID spaces can be hashed in full and looked up.',
            '<strong>Controls travel with the data</strong>: region, encryption and access must be right before the first byte moves.'),
        'intermediate': '''
<p><strong>Discovery.</strong> Combine value patterns (emails, phone numbers, card numbers that pass the Luhn check) with column-name review and owner input. Patterns miss identifiers such as customer references and quasi-identifiers such as birth year and postcode, which identify people in combination. Tools such as Amazon Macie and Unity Catalog data classification help; owners still decide.</p>
<p><strong>Keyed tokens.</strong> HMAC-SHA-256 with a secret key from a key management service gives deterministic tokens: joins and group-bys still work, and without the key nobody can rebuild the mapping. Rotating the key changes every token, so all tables must be re-tokenised together, or a versioned key used.</p>''',
        'advanced': '''
<p><strong>Plain hashes fail.</strong> A five-digit reference has 90,000 possible values; hashing them all takes about a second. Dates of birth, phone numbers and national identifiers are similarly small spaces. Under GDPR, hashed or tokenised data is still personal data if anyone can re-identify it (pseudonymisation); treat it accordingly.</p>
<p><strong>Non-production copies.</strong> Test conversions on synthetic or tokenised data where possible; when real data is needed, use a controlled environment with the same controls as production, time-limited access and logging.</p>
<p><strong>In flight.</strong> Migration tools hold credentials and see all data: use least-privilege roles, private connectivity, TLS, and temporary staging buckets encrypted with customer-managed keys and deleted after use.</p>''',
        'architect': '''
<p><strong>Controls as checks, not documents.</strong> Express residency, encryption and access rules as automated checks over the migration manifest (the lab checks six datasets), run them before each wave, and keep the results as evidence.</p>
<p><strong>Evidence for auditors.</strong> Keep the PII inventory, data protection impact assessment where required, control check results per wave, access logs of migration roles, and deletion evidence for staging copies and decommissioned systems.</p>
<p><strong>Do not lose controls in translation.</strong> Row-level security, masking and grants on the legacy database must be recreated (Unity Catalog row filters and column masks, Lake Formation permissions) and tested before users move.</p>''',
    },
    'diagrams': [
        {'id': 'tokens', 'title': 'Keyed tokens keep joins',
         'caption': 'From the lab: 1,500 joins before and after; a different key joins none.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tk-t tk-d" class="dg">
<title id="tk-t">Tokenisation</title>
<desc id="tk-d">Customer reference 14111 becomes the same token in customers and claims using one key, so 1,500 claims still join. With a different key, zero join. Plain SHA-256 references were all recovered by a dictionary attack.</desc>
<rect class="dg-box" x="10" y="20" width="180" height="60" rx="6"/><rect class="dg-acc" x="230" y="20" width="180" height="60" rx="6"/><rect class="dg-box" x="450" y="20" width="180" height="60" rx="6"/>
<g class="dg-txt"><text x="20" y="45">customers.ref 14111</text><text x="240" y="45">HMAC with KMS key</text><text x="460" y="45">claims.ref 14111</text></g>
<g class="dg-mut"><text x="20" y="65">→ tok_67be533d…</text><text x="240" y="65">same input, same token</text><text x="460" y="65">→ tok_67be533d…</text></g>
<g class="dg-line"><line x1="190" y1="50" x2="230" y2="50"/><line x1="410" y1="50" x2="450" y2="50"/></g>
<text class="dg-mut" x="10" y="115">joins: 1,500 before, 1,500 after · different key: 0</text>
<text class="dg-mut" x="10" y="145">plain SHA-256 of 5-digit refs: 500 of 500 recovered by dictionary attack</text></svg>'''},
        {'id': 'controls', 'title': 'Control checks before each wave',
         'caption': 'Three of six datasets blocked until fixed.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cc-t cc-d" class="dg">
<title id="cc-t">Control checks</title>
<desc id="cc-d">Claims, customers and reference rates pass. Marketing events fail residency, call recordings fail encryption at rest, broker extract fails encryption in transit.</desc>
<g class="dg-mut"><text x="10" y="35">claims</text><text x="10" y="62">customers</text><text x="10" y="89">reference rates</text><text x="10" y="116">marketing events</text><text x="10" y="143">call recordings</text><text x="10" y="170">broker extract</text></g>
<g class="dg-txt"><text x="200" y="35">pass</text><text x="200" y="62">pass</text><text x="200" y="89">pass</text><text x="200" y="116">residency: us-east-1</text><text x="200" y="143">no customer-managed key</text><text x="200" y="170">TLS off</text></g>
<rect class="dg-warn" x="190" y="100" width="6" height="78"/></svg>'''},
    ],
    'lab': {
        'goal': 'Scan for personal data, tokenise it, test an attack, and check controls before migrating.',
        'setup': '<p>Python 3.10 or later; standard library only. All data is synthetic; the key is a demo value.</p>',
        'steps': [
            '<strong>Run</strong> <code>python secure_lab.py</code>. Which columns would you add to the PII inventory by review?',
            '<strong>Add</strong> a pattern for UK postcodes and a synthetic postcode column. Is a postcode personal data on its own?',
            '<strong>Salt</strong> the plain hash with a fixed public salt. Does the dictionary attack still work? Why?',
            '<strong>Implement</strong> key versioning: prefix tokens with the key version and support two versions during rotation.',
            '<strong>Add</strong> a control: personal data must not go to a dataset without an owner.',
            '<strong>List</strong> the evidence you would hand an auditor after the first wave.',
        ],
        'code': [
            tested('secure.py: scan, tokens, attack, controls', 'mig_security/secure.py'),
            tested('secure_lab.py', 'mig_security/secure_lab.py', 'mig_security/secure_lab'),
            tested('test_secure.py', 'mig_security/test_secure.py'),
        ],
        'verify': ul('Email, phone and card found at 100%.', '1,500 joins before and after tokenisation.', '500 of 500 plain hashes recovered; 0 tokens.', '3 of 6 datasets blocked.'),
        'extend': ul('Measure re-identification risk from birth year, segment and postcode combined (k-anonymity).', 'Write the control checks as a CI step over a YAML manifest.'),
    },
    'scenarios': [
        {'id': 'sc-hash', 'title': '"Anonymised" by hashing', 'industry': 'Insurance', 'kind': 'Privacy', 'context': 'Dev copies with hashed customer references.', 'architecture': 'Migration test environment.', 'volume': 'Full customer base.',
         'problem': 'Hashes reversible.', 'symptoms': ul('Security review found a lookup table.'), 'impact': 'Personal data in dev.',
         'investigation': ol('Tested a dictionary attack.'), 'root_cause': 'Small ID space, no key.', 'mitigation': 'Deleted copies.',
         'solution': 'Synthetic data for tests; keyed tokens with KMS keys where real joins are needed.',
         'steps': ol('Delete.', 'Tokenise with key.', 'Restrict access.'), 'code': snippet('Token', '''hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:16]''', 'python'),
         'alternatives': ul('Format-preserving encryption.'), 'tradeoffs': 'Key management.', 'validation': 'Attack test.', 'monitoring': 'Key access logs.',
         'interview': '"Hashing is not anonymising."'},
        {'id': 'sc-region', 'title': 'Data in the wrong region', 'industry': 'Retail', 'kind': 'Residency', 'context': 'Default region in a pipeline template.', 'architecture': 'Multi-region cloud.', 'volume': 'Marketing events.',
         'problem': 'Personal data stored outside allowed regions.', 'symptoms': ul('Found in audit.'), 'impact': 'Compliance breach.',
         'investigation': ol('Checked bucket regions.'), 'root_cause': 'No pre-migration check.', 'mitigation': 'Moved and deleted.',
         'solution': 'Automated residency checks over the manifest; organisation-level region guardrails.',
         'steps': ol('Manifest.', 'Check.', 'Guardrail.'), 'code': snippet('Check', '''if personal and region not in ALLOWED: block''', 'python'),
         'alternatives': ul('Service control policies denying regions.'), 'tradeoffs': 'Less flexibility.', 'validation': 'Check results.', 'monitoring': 'Config rules.',
         'interview': '"Controls travel with the data."'},
        {'id': 'sc-rls', 'title': 'Row security left behind', 'industry': 'Banking', 'kind': 'Access', 'context': 'Legacy views restricted branches to their rows.', 'architecture': 'Oracle VPD to Delta.', 'volume': 'Illustrative.',
         'problem': 'All users saw all branches.', 'symptoms': ul('User report.'), 'impact': 'Access breach.',
         'investigation': ol('Compared access.'), 'root_cause': 'Policies not migrated.', 'mitigation': 'Revoked access.',
         'solution': 'Inventory and recreate row and column controls (row filters, masks) and test before users move.',
         'steps': ol('Inventory.', 'Recreate.', 'Test as users.'), 'code': snippet('Unity Catalog (untested)', '''ALTER TABLE accounts SET ROW FILTER branch_filter ON (branch_id)''', 'sql'),
         'alternatives': ul('Views per group.'), 'tradeoffs': 'Effort.', 'validation': 'Access tests.', 'monitoring': 'Audit logs.',
         'interview': '"Recreate controls before users move."'},
    ],
    'questions': [
        Q(1, 'E', 'find', 'Conceptual', 'How do you find personal data before migrating?', 'Two ways.', 'Value patterns plus column review with owners; tools help, owners decide.', 'Inventory.', 'Macie, classification.', 'Patterns only.', 'Patterns and review.'),
        Q(2, 'E', 'hash', 'Multiple choice', 'Why is SHA-256 of a 5-digit ID not protection?', 'Small space.', 'All 90,000 candidates can be hashed and looked up in about a second.', 'Entropy.', 'Keyed tokens.', 'Trusting hashes.', 'Small space.', '#lab',
          options=['The space of inputs is tiny', 'SHA-256 is broken', 'Hashes are too long', 'It is protection'], answer=0),
        Q(3, 'E', 'token', 'Conceptual', 'Why use deterministic tokens?', 'Joins.', 'The same input gives the same token, so joins and group-bys still work.', 'Utility.', 'Random tokens with vault.', 'Random per row.', 'Joins work.'),
        Q(4, 'E', 'luhn', 'Conceptual', 'Why check Luhn for card numbers?', 'False positives.', 'It filters out long digit strings that are not card numbers.', 'Precision.', 'BIN ranges.', 'Digits only.', 'Fewer false positives.'),
        Q(5, 'I', 'coding', 'Coding', 'Write a keyed token function.', 'HMAC.', "import hmac, hashlib\ndef token(value, key):\n    return 'tok_' + hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:16]", 'Keyed.', 'FPE.', 'Plain hash.', 'HMAC-SHA-256.', '#lab',
          output="token('14111', key) -> 'tok_…' identical in every table"),
        Q(6, 'I', 'rotate', 'Scenario', 'You rotate the token key for claims only. What breaks?', 'Joins.', 'Claims no longer join to customers (0 of 1,500 in the lab); re-tokenise all tables together or version keys.', 'Rotation.', 'Versioned keys.', 'Partial rotation.', 'Joins break.', '#lab'),
        Q(7, 'I', 'quasi', 'Scenario', 'Birth year and postcode are not flagged. Should they be?', 'Combination.', 'Yes, as quasi-identifiers: in combination they can identify people.', 'Risk.', 'k-anonymity checks.', 'Patterns only.', 'Quasi-identifiers.', '#concepts'),
        Q(8, 'I', 'dev', 'Scenario', 'Engineers want production data to test conversions. Approach?', 'Minimise.', 'Synthetic or tokenised data first; if real data is needed, a controlled environment with production controls, time limits and logging.', 'Least data.', 'Masked subsets.', 'Copying prod to dev.', 'Synthetic first.', '#concepts'),
        Q(9, 'A', 'pseudo', 'Scenario', 'Is tokenised data still personal data under GDPR?', 'Re-identification.', 'Yes, if re-identification is possible (pseudonymisation); it reduces risk but keeps obligations.', 'Law.', 'Anonymisation proper.', 'Treating as anonymous.', 'Still personal.', '#concepts'),
        Q(10, 'A', 'flight', 'Scenario', 'How do you secure the migration pipeline itself?', 'In flight.', 'Least-privilege roles, private connectivity, TLS, encrypted temporary staging with customer keys, deletion after use, logged access.', 'Pipeline.', 'Separate account.', 'Broad admin roles.', 'Lock down the pipeline.', '#concepts'),
        Q(11, 'A', 'rls', 'Configuration', 'Recreate an Oracle VPD branch policy on Databricks.', 'Row filter.', 'A Unity Catalog row filter function on branch_id, mapped to groups, tested as users.', 'Access.', 'Dynamic views.', 'Forgetting it.', 'Row filter.', '#concepts'),
        Q(12, 'A', 'residency', 'Scenario', 'How do you prevent personal data reaching a disallowed region?', 'Two layers.', 'Pre-migration manifest checks and organisation guardrails denying other regions.', 'Prevention.', 'Config rules.', 'Manual review.', 'Checks and guardrails.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design security and compliance for Calder Mutual\'s migration.', 'Complete.', 'PII inventory by scan and review; keyed tokens in non-production; KMS keys; private connectivity; least-privilege migration roles; automated residency and encryption checks per wave; recreated row and column controls; evidence pack; deletion of staging and legacy copies.', 'Plan.', 'Vendor-led.', 'Documents only.', 'Automated controls and evidence.', '#lab'),
        Q(14, 'X', 'evidence', 'Open-ended', 'What evidence would you give an auditor?', 'Proof.', 'PII inventory, DPIA where required, control check results per wave, access logs of migration roles, key management records, deletion evidence.', 'Audit.', 'Screenshots.', 'Verbal assurance.', 'Inventory, checks, logs, deletion.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'HMAC tokens, format-preserving encryption or a token vault?', 'Needs.', 'HMAC for joinable pseudonyms without reversal; FPE when formats must be kept and authorised reversal is needed; a vault when reversal must be tightly controlled and audited.', 'Choice.', 'Masking.', 'One method for all.', 'By need for reversal and format.', '#concepts'),
    ],
    'mistakes': [
        M('Hashing as anonymisation', 'Looks secure.', 'Re-identification.', 'Keyed tokens.', 'High-entropy values.'),
        M('Production data in dev', 'Realistic tests.', 'Exposure.', 'Synthetic or tokenised.', 'Controlled environment.'),
        M('Controls as documents', 'Familiar.', 'Gaps.', 'Automated checks.', 'None.'),
        M('Forgetting row-level controls', 'Hidden in views.', 'Access breach.', 'Inventory and recreate.', 'No legacy controls.')],
    'decision': {'intro': 'How to protect each kind of data?', 'rows': [
        ('Identifiers needed for joins', 'Keyed deterministic tokens', 'Utility.'),
        ('Card numbers', 'Tokenise or exclude', 'PCI scope.'),
        ('Free text', 'Exclude or scan and redact', 'Unknown content.'),
        ('Test environments', 'Synthetic data', 'No exposure.')]},
    'assessment': {
        'quiz': [
            Z('Found', 'Columns found by patterns?', ['Email, phone, card', 'All seven', 'customer_ref only', 'None'], 'Patterns.'),
            Z('Joins', 'Joins after tokenisation?', ['1,500', '0', '500', '1,494'], 'Same key.'),
            Z('Key', 'Joins with a different key?', ['0', '1,500', '750', '500'], 'Rotation.'),
            Z('Attack', 'Plain hashes recovered?', ['500 of 500', '0', '250', '90,000'], 'Small space.'),
            Z('Blocked', 'Datasets blocked by control checks?', ['3 of 6', '0', '6 of 6', '1 of 6'], 'Fix first.'),
            Z('Region', 'Why was marketing events blocked?', ['Personal data to us-east-1', 'No TLS', 'No key', 'No owner'], 'Residency.')],
        'assignment': '<p>For one wave of your migration, produce a PII inventory (scan plus review), a tokenisation design including key management and rotation, automated control checks over a manifest, and the evidence list for audit.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: inventory 2, tokenisation 3, checks 3, evidence 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Find personal data first.', 'Keyed tokens keep joins.', 'Plain hashes of small spaces are reversible.', 'Rotate keys everywhere at once.', 'Automate residency and encryption checks.', 'Recreate row and column controls.'],
        'terms': [('PII', 'Personally identifiable information.'), ('Tokenisation', 'Replacing values with tokens.'), ('HMAC', 'Keyed hash.'), ('Pseudonymisation', 'Re-identifiable with extra information.'), ('Residency', 'Where data may be stored.')],
        'configs': [('PATTERNS', 'secure.py', 'Detection rules'), ('DATASETS', 'secure.py', 'Migration manifest'), ('ALLOWED_REGIONS_FOR_PERSONAL_DATA', 'secure.py', 'Residency')],
        'practices': ['Keys in KMS.', 'Delete staging copies.', 'Test access as users.', 'Evidence per wave.'],
        'talking': ['Hashing is not anonymising.', 'Controls travel with the data.', 'Recreate controls before users move.']},
    'references': [
        {'title': 'ICO: pseudonymisation guidance', 'url': 'https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/pseudonymisation/', 'version': 'current', 'note': 'UK GDPR view.'},
        {'title': 'Python hmac module', 'url': 'https://docs.python.org/3/library/hmac.html', 'version': '3.10+', 'note': 'Lab tokens.'},
        {'title': 'Databricks: row filters and column masks', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks', 'version': 'current', 'note': 'Recreating controls.'},
        {'title': 'Amazon Macie', 'url': 'https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html', 'version': 'current', 'note': 'Sensitive data discovery.'}],
}
