"""Chapter: Classification, masking, tokenisation and encryption (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/classify (Python, cryptography, boto3
against moto's in-memory AWS; no AWS account is used). All data is invented. Harbour Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'classification-masking-tokenisation',
    'title': 'Classify, Then Protect: Masking, Tokenisation and Envelope Encryption by Role and Class',
    'description': 'Classify columns from names and values, mask by role, tokenise card numbers so joins still '
                   'work, and use KMS envelope encryption with crypto-shredding.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10, cryptography 41+, boto3 with moto 5 (in-memory AWS KMS). Invented data. Not legal advice.',
    'lab_minutes': 40,
    'prerequisites': ['Cloud security: IAM, KMS and Secrets Manager (Module 11).', 'Security and compliance during migration (Module 12).'],
    'objectives': [
        'Define a classification scheme and classify columns automatically, with steward review.',
        'Measure a classifier\'s precision and recall.',
        'Choose between masking, hashing, tokenisation and encryption for each class and role.',
        'Tokenise card numbers so joins and format checks keep working.',
        'Use envelope encryption and crypto-shredding.',
    ],
    'why': '<p>Harbour Bank stores card numbers, contact details and balances across hundreds of tables. Every analyst sees everything, because nobody knows which columns are sensitive. Protection starts with classification. Then each role should see only what it needs.</p>'
           '<p>The lab classifies ten columns. Name rules alone miss card numbers hidden in a column called <code>ref2</code> and an email inside free-text notes, so recall is 71.4%. Value rules alone, using a Luhn check for cards, miss the balance column. Together they find every sensitive column, with one false positive for a steward to clear. The same row is then shown four ways (analyst, support agent, fraud investigator, marketing). Card numbers get vault tokens that keep the last four digits and pass the Luhn check. Records are encrypted with a KMS data key. Disabling the key makes every copy unreadable.</p>',
    'roles': ['Data Architect', 'Security Architect', 'Data Steward', 'Platform Engineer'],
    'outcomes': ['A classification scheme and scanner design.', 'A role-by-class protection matrix.', 'An encryption and key design.'],
    'concepts': {
        'simple': ul(
            '<strong>Classification</strong>: labelling data by sensitivity, for example PUBLIC, INTERNAL, CONFIDENTIAL, PII, PCI.',
            '<strong>Masking</strong>: hiding all or part of a value when it is shown (<code>************1486</code>).',
            '<strong>Tokenisation</strong>: replacing a value with a token; only a vault can map it back.',
            '<strong>Encryption</strong>: making stored data unreadable without a key.'),
        'intermediate': '''
<p><strong>Classify with names and values.</strong> Column names are easy to scan but unreliable: <code>ref2</code> held card numbers, and <code>phone_type</code> holds only "mobile" or "landline". Values catch what names miss. A Luhn check separates real card numbers from 16-digit order IDs, and patterns find emails inside free text. Combine both, then have stewards confirm. A false positive costs a review; a false negative leaves data exposed.</p>
<p><strong>Treatments.</strong> <em>Null</em>: the role sees nothing. <em>Partial</em>: enough to recognise (<code>as****om</code>). <em>Keyed hash</em> (HMAC): the same input always gives the same output, so joins work, but it cannot be reversed or guessed without the key. A plain SHA-256 of an email can be reversed by guessing (Module 12). <em>Token</em>: reversible only through the vault. <em>Clear</em>: for roles with a need.</p>
<p><strong>Policy by role and class.</strong> Write it as a matrix, not per column: analysts get hashed PII and tokenised cards, support agents partial values, fraud investigators clear values with logging, and marketing nothing sensitive.</p>''',
        'advanced': '''
<p><strong>Tokens that fit.</strong> Downstream systems often check format: 16 digits, a valid Luhn digit, the last four for display. The lab\'s vault tokens keep length and last four digits and pass Luhn, and they start with 9 so they cannot be mistaken for issued card numbers. They are deterministic, so the same card always gets the same token and joins work. Systems that hold only tokens can fall outside much of the PCI DSS scope. Your assessor decides how much.</p>
<p><strong>Envelope encryption.</strong> KMS creates a data key and returns it twice: in plaintext and encrypted under a KMS key. Data is encrypted locally with the plaintext key (AES-256-GCM in the lab), and the plaintext key is then discarded. Only the encrypted data key is stored with the data. Decrypting needs a KMS call, which IAM controls and CloudTrail logs.</p>
<p><strong>Crypto-shredding.</strong> To erase data you cannot find everywhere (backups, replicas, old snapshots), encrypt it under a dedicated key and destroy the key. In the lab, decryption is refused once the key is disabled. Real KMS also blocks a key that is pending deletion and destroys it after the waiting period. The lab does not show that step, because moto does not enforce the pending-deletion state. Use one key per tenant or per retention class if you plan to shred.</p>''',
        'architect': '''
<p><strong>On Databricks.</strong> Tag classified columns in Unity Catalog, attach column masks (SQL functions that return a masked value unless the user is in an allowed group) and row filters, and use attribute-based policies that apply masks by tag where available. Masks then follow the data into every query, notebook and dashboard.</p>
<p><strong>On AWS.</strong> S3 with SSE-KMS and a customer-managed key per domain or classification; key policies that separate key administrators from key users; Macie to scan S3 for sensitive data; Lake Formation tag-based access for services outside Databricks.</p>
<p><strong>Choose by need.</strong> If nobody needs the value, drop it or null it. If a role needs to join but never to see, use a keyed hash. If some process must recover the original (payments, investigations), tokenise with a vault. Encryption at rest is the baseline under everything. It protects against stolen disks and buckets, not against users with access.</p>''',
    },
    'diagrams': [
        {'id': 'matrix', 'title': 'One row, four roles',
         'caption': 'From the lab: the policy matrix decides what each role sees for each classification.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="mx-t mx-d" class="dg">
<title id="mx-t">Masking by role</title>
<desc id="mx-d">Analyst sees hashed email, tokenised card and clear balance. Support agent sees partial email and last four card digits. Fraud investigator sees clear values. Marketing sees no sensitive values.</desc>
<g class="dg-txt"><text x="20" y="30">role</text><text x="190" y="30">email (PII)</text><text x="360" y="30">card (PCI)</text><text x="520" y="30">balance</text></g>
<g class="dg-mut"><text x="20" y="65">analyst</text><text x="190" y="65">keyed hash</text><text x="360" y="65">vault token</text><text x="520" y="65">clear</text>
<text x="20" y="100">support agent</text><text x="190" y="100">as****om</text><text x="360" y="100">****1486</text><text x="520" y="100">clear</text>
<text x="20" y="135">fraud investigator</text><text x="190" y="135">clear, logged</text><text x="360" y="135">clear, logged</text><text x="520" y="135">clear</text>
<text x="20" y="170">marketing</text><text x="190" y="170">null</text><text x="360" y="170">null</text><text x="520" y="170">null</text></g>
<line class="dg-line" x1="20" y1="42" x2="620" y2="42"/></svg>'''},
        {'id': 'envelope', 'title': 'Envelope encryption and crypto-shredding',
         'caption': 'Only the encrypted data key is stored; destroying the KMS key makes every copy unreadable.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="en-t en-d" class="dg">
<title id="en-t">Envelope encryption</title>
<desc id="en-d">The KMS key encrypts a data key. The data key encrypts records with AES-GCM. The stored object holds the encrypted data key and ciphertexts. Disabling or deleting the KMS key prevents the data key being decrypted, so data, replicas and backups become unreadable.</desc>
<rect class="dg-acc" x="20" y="20" width="160" height="50"/><text class="dg-txt" x="35" y="50">KMS key</text>
<rect class="dg-box" x="230" y="20" width="160" height="50"/><text class="dg-txt" x="245" y="50">data key</text>
<rect class="dg-box" x="440" y="20" width="180" height="50"/><text class="dg-txt" x="455" y="50">AES-GCM records</text>
<rect class="dg-box" x="230" y="110" width="390" height="50"/><text class="dg-txt" x="245" y="140">stored: encrypted data key + ciphertexts (and backups)</text>
<rect class="dg-warn" x="20" y="110" width="160" height="50"/><text class="dg-txt" x="35" y="140">disable or delete</text>
<line class="dg-line" x1="180" y1="45" x2="230" y2="45"/><line class="dg-line" x1="390" y1="45" x2="440" y2="45"/><line class="dg-line" x1="530" y1="70" x2="530" y2="110"/><line class="dg-line" x1="100" y1="70" x2="100" y2="110"/></svg>'''},
    ],
    'lab': {
        'goal': 'Classify columns, mask a row for four roles, tokenise card numbers and encrypt records with KMS in moto.',
        'setup': '<p>Python 3.10 or later with <code>pip install boto3 "moto[kms]" cryptography</code>. Everything runs in memory; no AWS account, credentials or network are used.</p>',
        'steps': [
            '<strong>Run</strong> <code>python protect_lab.py</code>. Which classifier mistake is worse, and why?',
            '<strong>Add</strong> a column <code>iban</code> with sample values and a value rule for it.',
            '<strong>Change</strong> the analyst\'s PII treatment to plain SHA-256. Why is that weaker than the keyed hash?',
            '<strong>Tokenise</strong> the same card in two vaults. Do the tokens match? What does that mean for joins across systems?',
            '<strong>Design</strong> keys for crypto-shredding: one key per what?',
        ],
        'code': [
            tested('protect.py: classify, mask, tokenise, encrypt', 'classify/protect.py'),
            tested('protect_lab.py', 'classify/protect_lab.py', 'classify/protect_lab'),
            tested('test_protect.py', 'classify/test_protect.py'),
            tested('aws_local.py: moto setup', 'classify/aws_local.py'),
        ],
        'verify': ul('Names only: recall 71.4%; names and values: recall 100%, precision 87.5%.', 'Card token keeps length and last four and passes Luhn.', 'Decrypt refused after the key is disabled.'),
        'extend': ul('Write the masks as Unity Catalog column-mask functions on Databricks Free Edition.', 'Add key versions to tokens to support rotation.'),
    },
    'scenarios': [
        {'id': 'sc-ref2', 'title': 'Card numbers in ref2', 'industry': 'Banking', 'kind': 'Classification', 'context': 'A legacy column named ref2.', 'architecture': 'Name-based scanner.', 'volume': '3 million rows.',
         'problem': 'Card numbers visible to analysts.', 'symptoms': ul('Scanner reported no PCI data.'), 'impact': 'PCI DSS finding.',
         'investigation': ol('Sampled values with Luhn check.'), 'root_cause': 'Names only.', 'mitigation': 'Masked immediately.',
         'solution': 'Classify from values as well as names; stewards confirm.',
         'steps': ol('Value rules.', 'Luhn check.', 'Steward review.'), 'code': snippet('Rule', '''sum(luhn_ok(v) for v in sample) >= 2 -> PCI''', 'python'),
         'alternatives': ul('Macie for S3.'), 'tradeoffs': 'Scanning cost.', 'validation': 'Recall on labelled set.', 'monitoring': 'New columns scanned.',
         'interview': '"Names lie; values tell."'},
        {'id': 'sc-hash', 'title': 'The reversible hash', 'industry': 'Banking', 'kind': 'Masking', 'context': 'Emails hashed with SHA-256 for analysts.', 'architecture': 'Analytics views.', 'volume': '1 million emails.',
         'problem': 'Hashes reversed by guessing likely emails.', 'symptoms': ul('Researcher matched hashes.'), 'impact': 'Privacy incident.',
         'investigation': ol('Tested dictionary attack.'), 'root_cause': 'Unkeyed hash.', 'mitigation': 'Keyed HMAC.',
         'solution': 'HMAC with a secret key held in a secrets manager; rotate with versioning.',
         'steps': ol('Replace hash.', 'Store key safely.', 'Version.'), 'code': snippet('HMAC', '''hmac.new(key, value.encode(), hashlib.sha256).hexdigest()''', 'python'),
         'alternatives': ul('Tokenisation.'), 'tradeoffs': 'Key management.', 'validation': 'Attack test.', 'monitoring': 'Key access.',
         'interview': '"A plain hash of guessable data is not anonymisation."'},
        {'id': 'sc-shred', 'title': 'Erasing a tenant', 'industry': 'Banking', 'kind': 'Encryption', 'context': 'A white-label partner ended its contract.', 'architecture': 'Shared lakehouse.', 'volume': 'Partner data plus 35 days of backups.',
         'problem': 'Data scattered in backups.', 'symptoms': ul('Deletion requests cannot reach backups.'), 'impact': 'Contract breach.',
         'investigation': ol('Checked key design.'), 'root_cause': 'Shared key.', 'mitigation': 'Manual purge.',
         'solution': 'One KMS key per tenant; shred by scheduling key deletion.',
         'steps': ol('Key per tenant.', 'Disable.', 'Schedule deletion.'), 'code': snippet('Shred', '''kms.disable_key(KeyId=k); kms.schedule_key_deletion(KeyId=k, PendingWindowInDays=7)''', 'python'),
         'alternatives': ul('Separate buckets.'), 'tradeoffs': 'More keys.', 'validation': 'Decrypt fails.', 'monitoring': 'Key states.',
         'interview': '"Destroy the key, and every copy is gone."'},
    ],
    'questions': [
        Q(1, 'E', 'classes', 'Conceptual', 'Give an example classification scheme for a bank.', 'Levels.', 'PUBLIC, INTERNAL, CONFIDENTIAL, plus special categories such as PII and PCI that carry extra rules.', 'Foundations.', 'Numeric tiers.', 'Too many classes.', 'Few clear classes.'),
        Q(2, 'E', 'tokenvsenc', 'Multiple choice', 'What reverses a vault token?', 'Vault.', 'Only the token vault mapping.', 'Concepts.', 'A key.', 'Confusing with encryption.', 'The vault.', '#concepts',
          options=['The token vault', 'Any AES key', 'A hash table of guesses', 'Nothing can'], answer=0),
        Q(3, 'E', 'mask', 'Conceptual', 'What does partial masking show?', 'Recognise.', 'Enough to recognise a value without revealing it, for example the last four card digits.', 'Masking.', 'Null.', 'Showing too much.', 'Part of the value.'),
        Q(4, 'E', 'rest', 'Conceptual', 'What does encryption at rest protect against, and what not?', 'Threats.', 'Stolen disks, buckets or backups; not users who are allowed to read the data.', 'Scope.', 'Field-level encryption.', 'Treating it as access control.', 'Media, not users.'),
        Q(5, 'I', 'names', 'Scenario', 'Why did name rules miss two sensitive columns in the lab?', 'Names.', 'ref2 held card numbers and notes held an email; names do not describe content. Value rules found both.', 'Classification.', 'Better names.', 'Trusting names.', 'Values needed.', '#lab'),
        Q(6, 'I', 'hash', 'Scenario', 'Why use HMAC instead of SHA-256 for analysts\' email column?', 'Guessing.', 'A plain hash of a guessable value can be reversed by hashing candidates; HMAC needs the secret key.', 'Masking.', 'Tokens.', 'Plain hashes.', 'Keyed hash.', '#concepts'),
        Q(7, 'I', 'format', 'Scenario', 'Why should a card token keep length, last four and a valid Luhn digit?', 'Compatibility.', 'Downstream systems validate format and display the last four; format-compatible tokens avoid changes, and starting with 9 avoids collisions with issued numbers.', 'Tokenisation.', 'Random strings.', 'Breaking validators.', 'Fits existing systems.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write a Luhn check.', 'Double alternate digits.', "def luhn_ok(s):\n    total = 0\n    for i, d in enumerate(int(c) for c in reversed(s)):\n        if i % 2:\n            d = d * 2 - 9 if d > 4 else d * 2\n        total += d\n    return total % 10 == 0", 'Validation.', 'Library.', 'Doubling the wrong digits.', 'Sum mod 10.', '#lab',
          output="luhn_ok('4539578763621486') -> True\nluhn_ok('1000000000000001') -> False"),
        Q(9, 'A', 'uc', 'SQL', 'Write a Unity Catalog column mask that shows the last four card digits unless the user is in fraud_investigators.', 'Mask function.', "CREATE FUNCTION mask_pan(pan STRING) RETURN\n  CASE WHEN is_account_group_member('fraud_investigators') THEN pan\n       ELSE concat(repeat('*', length(pan) - 4), right(pan, 4)) END;\nALTER TABLE cards ALTER COLUMN pan SET MASK mask_pan;", 'Platform.', 'Views.', 'Masking in each report.', 'Column mask.', '#concepts',
          output='analyst: ************1486\nfraud investigator: 4539578763621486'),
        Q(10, 'A', 'envelope', 'Scenario', 'Why not send every record to KMS to encrypt?', 'Envelope.', 'KMS calls have size limits, latency and cost; envelope encryption uses one data key locally for many records and stores it encrypted, with KMS controlling and logging its use.', 'Encryption.', 'Client-side keys.', 'Calling KMS per record.', 'Envelope.', '#concepts'),
        Q(11, 'A', 'shred', 'Scenario', 'How do you erase one tenant\'s data, including backups?', 'Keys.', 'Encrypt each tenant\'s data under its own KMS key; disable and schedule deletion of the key. Every copy becomes unreadable.', 'Erasure.', 'Purge backups.', 'Shared keys.', 'Crypto-shredding.', '#concepts'),
        Q(12, 'A', 'choose', 'Scenario', 'Analysts need to count distinct customers by email but never see emails. Which treatment?', 'Join without seeing.', 'Keyed hash (HMAC): deterministic for counting and joins, not reversible without the key.', 'Selection.', 'Tokens.', 'Clear values.', 'HMAC.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s data protection architecture.', 'Layers.', 'Classification scheme; scanners on names and values with steward review; tags in Unity Catalog; role-by-class policy matrix implemented as column masks and row filters; vault tokens for PANs; HMAC for joinable PII; SSE-KMS with keys per domain; tenant keys for shredding; Macie on S3; audit of clear-value access.', 'Synthesis.', 'Encryption only.', 'Column-by-column rules.', 'Classify, then protect.', '#concepts'),
        Q(14, 'X', 'scope', 'Open-ended', 'How can tokenisation reduce PCI DSS scope?', 'Scope.', 'Systems holding only tokens, with no access to the vault or detokenisation, may be out of much of the scope; the vault and detokenising systems stay in scope. Your QSA decides.', 'Compliance.', 'Encryption.', 'Assuming tokens remove all scope.', 'Fewer systems in scope.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which services implement these controls on AWS and Databricks?', 'Stack.', 'Unity Catalog tags, column masks, row filters and attribute-based policies; AWS KMS customer-managed keys; Secrets Manager for HMAC keys; Macie for S3 discovery; a tokenisation service or vault; CloudTrail and audit logs.', 'Tooling.', 'Third-party DSPM.', 'One tool for all.', 'Layered services.', '#concepts'),
    ],
    'mistakes': [
        M('Classifying by names only', 'Cheap.', 'Hidden sensitive data.', 'Values plus names plus review.', 'Well-named estates.'),
        M('Plain hashes as anonymisation', 'Looks irreversible.', 'Guessable values reversed.', 'HMAC or tokens.', 'Random high-entropy values.'),
        M('Masking per report', 'Quick.', 'Inconsistent and leaky.', 'Masks on the column, by policy.', 'None.'),
        M('One key for everything', 'Simple.', 'Cannot shred selectively.', 'Keys per domain or tenant.', 'Small single-tenant estates.')],
    'decision': {'intro': 'Which treatment?', 'rows': [
        ('Nobody needs the value', 'Drop or null', 'Least data.'),
        ('Join or count without seeing', 'Keyed hash', 'Deterministic, irreversible.'),
        ('Some process must recover it', 'Vault token', 'Reversible under control.'),
        ('All stored data', 'Encryption at rest with KMS', 'Baseline.')]},
    'assessment': {
        'quiz': [
            Z('Rec', 'Recall with names only?', ['71.4%', '100%', '85.7%', '50%'], 'Missed ref2 and notes.'),
            Z('Both', 'Recall with names and values?', ['100%', '87.5%', '71.4%', '85.7%'], 'All found.'),
            Z('FP', 'Which column is a false positive?', ['phone_type', 'ref2', 'balance', 'notes'], 'Name contains phone.'),
            Z('Tok', 'What does the card token keep?', ['Length, last four, valid Luhn', 'The first six digits', 'Nothing', 'The issuer'], 'Format-compatible.'),
            Z('Env', 'What is stored with the data?', ['The encrypted data key', 'The plaintext data key', 'The KMS key', 'Nothing'], 'Envelope.'),
            Z('Shred', 'What happens after the key is disabled?', ['Decrypt is refused', 'Data is deleted', 'Nothing', 'Key rotates'], 'DisabledException.')],
        'assignment': '<p>For a dataset you know, define classes, classify each column with evidence, write the role-by-class matrix, choose treatments with reasons, and design keys (including shredding) and audit.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: classification 3, matrix 2, treatments 3, keys and audit 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Classify by names and values.', 'Stewards confirm.', 'Policy by role and class.', 'HMAC, not plain hash.', 'Format-compatible tokens.', 'Envelope encryption; shred by key.'],
        'terms': [('Classification', 'Sensitivity label.'), ('Column mask', 'Function applied when a column is read.'), ('Vault token', 'Substitute value reversible only via the vault.'), ('Data key', 'Key that encrypts data, itself encrypted by KMS.'), ('Crypto-shredding', 'Erasing data by destroying its key.')],
        'configs': [('NAME_RULES', 'protect.py', 'Name patterns'), ('POLICY', 'protect.py', 'Role by class'), ('KeySpec', 'generate_data_key', 'AES_256')],
        'practices': ['Scan new columns automatically.', 'Keys in a secrets manager.', 'Log clear-value access.', 'Separate key admins and users.'],
        'talking': ['Names lie; values tell.', 'A plain hash of guessable data is not anonymisation.', 'Destroy the key and every copy is gone.']},
    'references': [
        {'title': 'Databricks: row filters and column masks', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks', 'version': 'current', 'note': 'Masks in Unity Catalog.'},
        {'title': 'AWS KMS: envelope encryption', 'url': 'https://docs.aws.amazon.com/kms/latest/developerguide/kms-cryptography.html#enveloping', 'version': 'current', 'note': 'Data keys.'},
        {'title': 'PCI Security Standards Council: tokenization guidelines', 'url': 'https://www.pcisecuritystandards.org/documents/Tokenization_Guidelines_Info_Supplement.pdf', 'version': '2011', 'note': 'Scope considerations.'}],
}
