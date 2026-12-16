"""Chapter: Cloud security for data platforms: IAM, SCPs, bucket policies, KMS and secrets (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_security (boto3 against moto for IAM
and KMS; policy evaluation modelled in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cloud-security-iam-kms',
    'title': 'Cloud Security for Data Platforms: IAM, SCPs, Bucket Policies, KMS and Secrets',
    'description': 'How AWS decides allow or deny, scoping roles to prefixes, enforcing TLS and KMS with bucket '
                   'policies, and envelope encryption done right.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7, cryptography 41 or later. Behaviour checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 45,
    'prerequisites': ['Lake Formation and governance (this module).', 'Security and privacy for data (Module 8).'],
    'objectives': [
        'Trace how AWS combines SCPs, identity policies and resource policies into a decision.',
        'Scope a pipeline role to the prefixes and keys it needs, and find unused permissions.',
        'Enforce TLS and KMS encryption with a bucket policy.',
        'Explain envelope encryption, encryption context and why per-record KMS calls fail at scale.',
        'Keep secrets out of code and rotate them.',
    ],
    'why': '<p>Calder Mutual\'s ingest job ran with an administrator role "to get it working". A typo in a cleanup script deleted a day of raw claims; the role was allowed to. A review also found an older job writing objects without KMS encryption, and a library that encrypted each record with its own KMS call, which throttled at month end.</p>'
           '<p>The lab evaluates eight requests against an SCP, two identity policies and a bucket policy. The scoped ingest role can write claims over TLS with KMS; the same write fails with the wrong encryption header, without TLS, outside its prefix, or from the wrong Region; delete is never allowed. Envelope encryption with KMS on moto encrypts 1,000 records with one KMS call instead of 1,000; the wrong encryption context and a single flipped bit are both rejected.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Security Engineer'],
    'outcomes': ['A policy evaluation method.', 'A scoped role template.', 'An encryption design.'],
    'concepts': {
        'simple': ul(
            '<strong>IAM roles</strong>: identities that jobs and people assume to get temporary credentials; prefer them to long-lived keys.',
            '<strong>Policies</strong>: JSON statements that allow or deny actions on resources, optionally under conditions.',
            '<strong>Explicit deny wins</strong>: any matching Deny beats any Allow; with no Allow the answer is deny.',
            '<strong>KMS</strong>: managed keys that encrypt data keys; the data keys encrypt your data.',
            '<strong>Secrets Manager</strong>: stores database passwords and API keys and can rotate them.'),
        'intermediate': '''
<p><strong>The decision.</strong> For a request in one account, AWS gathers the applicable policies: service control policies (SCPs) from AWS Organizations, the caller\'s identity policies, the resource\'s policy (such as a bucket policy), and others such as permission boundaries and session policies. Any explicit Deny ends it. SCPs and boundaries must also allow the action; they never grant on their own. Then an Allow in an identity or resource policy grants access. The lab shows each path: allow, explicit deny from the bucket policy, explicit deny from the SCP, and implicit deny.</p>
<p><strong>Scope by prefix and action.</strong> The ingest role may <code>PutObject</code> only under <code>calder-raw/claims/</code>; writing to <code>policies/</code> or deleting anything is implicitly denied. Access logs then show what a role really uses: the lab finds <code>s3:ListBucket</code> granted but unused for 30 days, a candidate to remove. IAM Access Analyzer reports unused access in real accounts.</p>''',
        'advanced': '''
<p><strong>Bucket policies as guardrails.</strong> Deny any request where <code>aws:SecureTransport</code> is false, and deny <code>PutObject</code> unless <code>s3:x-amz-server-side-encryption</code> is <code>aws:kms</code> (or set default bucket encryption and rely on it). Since January 2023 S3 encrypts new objects with SSE-S3 by default; use SSE-KMS where you need key-level access control and audit.</p>
<p><strong>Envelope encryption.</strong> KMS returns a data key twice: in plaintext (used locally, then discarded) and wrapped under the KMS key (stored with the data). The lab encrypts 1,000 records with AES-256-GCM using one <code>GenerateDataKey</code> call. Calling KMS per record took 1,000 calls; at 50 million records a day that averages about 579 requests a second before any peak, with per-request charges and shared request quotas. S3 Bucket Keys cut KMS calls for SSE-KMS in the same way.</p>
<p><strong>Encryption context.</strong> Non-secret key-value pairs (dataset, day) bound to the ciphertext: decrypting needs the same context, and it appears in CloudTrail. The lab\'s decrypt with the wrong context fails with <code>InvalidCiphertextException</code>.</p>''',
        'architect': '''
<p><strong>Layered controls.</strong> Organisation guardrails (SCPs: allowed Regions, no disabling of CloudTrail, no public buckets), account baselines (Block Public Access, default encryption), resource policies on sensitive buckets and keys, and narrow roles per pipeline. Each layer catches what another misses.</p>
<p><strong>Keys follow data ownership.</strong> One customer-managed key per domain and sensitivity level, with key policies naming who may use and who may administer. Separating key use from data access means a leaked S3 permission alone does not expose SSE-KMS objects.</p>
<p><strong>Rotation.</strong> KMS automatic rotation (yearly by default, configurable) keeps earlier key material so old data still decrypts. Secrets Manager rotates database credentials with a rotation function; applications fetch secrets at run time and cache them briefly.</p>
<p><strong>Region-deny SCPs need exceptions</strong> for global services such as IAM and Organizations; test them in a sandbox account before applying.</p>''',
    },
    'diagrams': [
        {'id': 'eval', 'title': 'How a request is decided',
         'caption': 'Simplified single-account evaluation used in the lab.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ev-t ev-d" class="dg">
<title id="ev-t">Policy evaluation</title>
<desc id="ev-d">A request is checked for any explicit deny in the SCP, identity or bucket policy, which denies it. Otherwise the SCP must allow it, or it is denied. Then an allow in the identity or bucket policy grants it; with no allow it is implicitly denied.</desc>
<rect class="dg-box" x="10" y="70" width="110" height="50" rx="6"/><rect class="dg-box" x="160" y="70" width="130" height="50" rx="6"/><rect class="dg-box" x="330" y="70" width="120" height="50" rx="6"/><rect class="dg-box" x="490" y="70" width="140" height="50" rx="6"/>
<rect class="dg-warn" x="160" y="150" width="130" height="34" rx="6"/><rect class="dg-warn" x="330" y="150" width="120" height="34" rx="6"/><rect class="dg-warn" x="490" y="150" width="140" height="34" rx="6"/><rect class="dg-acc" x="490" y="14" width="140" height="34" rx="6"/>
<g class="dg-line"><line x1="120" y1="95" x2="160" y2="95"/><line x1="290" y1="95" x2="330" y2="95"/><line x1="450" y1="95" x2="490" y2="95"/><line x1="225" y1="120" x2="225" y2="150"/><line x1="390" y1="120" x2="390" y2="150"/><line x1="560" y1="120" x2="560" y2="150"/><line x1="560" y1="70" x2="560" y2="48"/></g>
<g class="dg-txt"><text x="20" y="99">request</text><text x="170" y="92">any explicit</text><text x="170" y="108">Deny?</text><text x="340" y="92">SCP allows?</text><text x="500" y="92">identity or</text><text x="500" y="108">bucket Allow?</text>
<text x="170" y="172">DENY (yes)</text><text x="340" y="172">DENY (no)</text><text x="500" y="172">implicit DENY</text><text x="500" y="36">ALLOW</text></g></svg>'''},
        {'id': 'envelope', 'title': 'Envelope encryption',
         'caption': 'From the lab: one KMS call per file, not per record.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="en-t en-d" class="dg">
<title id="en-t">Envelope encryption flow</title>
<desc id="en-d">The job calls KMS GenerateDataKey with an encryption context and receives a plaintext data key and a wrapped copy. It encrypts 1,000 records locally with AES-GCM, stores the ciphertext with the wrapped key, and discards the plaintext key. Decryption sends the wrapped key and the same context to KMS.</desc>
<rect class="dg-acc" x="10" y="20" width="150" height="50" rx="6"/><rect class="dg-box" x="230" y="20" width="170" height="50" rx="6"/><rect class="dg-box" x="470" y="20" width="160" height="50" rx="6"/>
<g class="dg-line"><line x1="160" y1="45" x2="230" y2="45"/><line x1="400" y1="45" x2="470" y2="45"/></g>
<g class="dg-txt"><text x="20" y="42">KMS key</text><text x="240" y="42">data key (plaintext)</text><text x="480" y="42">AES-GCM, 1,000</text><text x="480" y="60">records locally</text></g>
<g class="dg-mut"><text x="20" y="60">GenerateDataKey</text><text x="240" y="60">+ wrapped copy</text></g>
<rect class="dg-box" x="230" y="100" width="400" height="44" rx="6"/><line class="dg-line" x1="550" y1="70" x2="550" y2="100"/>
<text class="dg-txt" x="240" y="126">file = ciphertext + wrapped key + context; plaintext key discarded</text>
<text class="dg-mut" x="10" y="160">1 KMS call per file · per-record encryption took 1,000 calls</text></svg>'''},
    ],
    'lab': {
        'goal': 'Decide eight requests against layered policies, encrypt with KMS envelope encryption on moto, and find unused permissions.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[iam,kms]==5.2.7" boto3</code> (moto brings <code>cryptography</code>). No AWS account is used. moto validates policy syntax and enforces KMS encryption context, but it does not evaluate IAM authorization, so <code>policy.py</code> models a simplified evaluation.</p>',
        'steps': [
            '<strong>Run</strong> <code>python security_lab.py</code>. For each DENY, name the layer that stopped it.',
            '<strong>Add</strong> a statement to the ingest role allowing <code>s3:*</code> on the bucket. Which decisions change, and which guardrails still hold?',
            '<strong>Add</strong> an SCP statement denying <code>s3:DeleteObject</code> on <code>calder-raw/*</code> for everyone except a break-glass role.',
            '<strong>Encrypt</strong> two files with different contexts and confirm each decrypts only with its own.',
            '<strong>Remove</strong> the unused permission and re-run the decisions.',
            '<strong>Write</strong> the key policy roles for the claims key: administrators, encrypters, decrypters.',
        ],
        'code': [
            tested('policy.py: simplified evaluator and unused-access review', 'aws_security/policy.py'),
            tested('envelope.py: KMS data keys and AES-GCM', 'aws_security/envelope.py'),
            tested('aws_local.py: boto3 against moto', 'aws_security/aws_local.py'),
            tested('security_lab.py', 'aws_security/security_lab.py', 'aws_security/security_lab'),
            tested('test_security.py', 'aws_security/test_security.py'),
        ],
        'verify': ul('2 ALLOW and 6 DENY decisions with reasons.', '1 KMS call per file; 1,000 per record.', 'Wrong context and a flipped bit both fail.', 's3:ListBucket reported unused.'),
        'extend': ul('Model permission boundaries in the evaluator.', 'Add a Secrets Manager secret in moto and a function that fetches and caches it.'),
    },
    'scenarios': [
        {'id': 'sc-admin', 'title': 'The admin role that deleted a day', 'industry': 'Insurance', 'kind': 'Least privilege', 'context': 'An ingest job ran with administrator access.', 'architecture': 'One role for all pipeline steps.', 'volume': 'One day of raw claims.',
         'problem': 'A cleanup bug deleted raw data.', 'symptoms': ul('DeleteObject in CloudTrail from the ingest role.'), 'impact': 'Restore from versions; a lost morning.',
         'investigation': ol('Listed actions the role had versus used.'), 'root_cause': 'Broad permissions.', 'mitigation': 'Restored object versions.',
         'solution': 'Per-step roles scoped to prefixes and actions; DeleteObject denied by SCP on raw except a break-glass role; versioning and Object Lock on raw.',
         'steps': ol('Split roles.', 'Scope.', 'Add guardrails.', 'Review unused access.'), 'code': snippet('Scoped statement', '''{"Sid": "WriteClaims", "Effect": "Allow", "Action": "s3:PutObject",
 "Resource": "arn:aws:s3:::calder-raw/claims/*"}''', 'json'),
         'alternatives': ul('Permission boundaries for team-created roles.'), 'tradeoffs': 'More roles to manage.', 'validation': 'Denied delete in a test.', 'monitoring': 'Access Analyzer unused access.',
         'interview': '"A role should only be able to do what its job does."'},
        {'id': 'sc-kms', 'title': 'KMS throttling at month end', 'industry': 'Insurance', 'kind': 'Encryption design', 'context': 'A library encrypted each record with a KMS Encrypt call.', 'architecture': 'Field encryption in a streaming job.', 'volume': 'Tens of millions of records a day.',
         'problem': 'ThrottlingException from KMS at peaks.', 'symptoms': ul('KMS request rate tracking record rate.'), 'impact': 'Delayed pipeline; KMS charges.',
         'investigation': ol('Counted KMS calls per record.'), 'root_cause': 'Direct KMS encryption per record.', 'mitigation': 'Raised quota temporarily.',
         'solution': 'Envelope encryption: one data key per file or batch, cached briefly; S3 Bucket Keys for SSE-KMS.',
         'steps': ol('Batch data keys.', 'Cache with limits.', 'Load-test.'), 'code': snippet('Envelope pattern', '''dk = kms.generate_data_key(KeyId=key, KeySpec="AES_256", EncryptionContext=ctx)
body = AESGCM(dk["Plaintext"]).encrypt(nonce, data, None)
store(body, nonce, dk["CiphertextBlob"], ctx)''', 'python'),
         'alternatives': ul('AWS Encryption SDK with data key caching.'), 'tradeoffs': 'Key cache lifetime versus calls.', 'validation': 'KMS calls per file.', 'monitoring': 'KMS throttles and request counts.',
         'interview': '"KMS wraps keys; your code encrypts data."'},
        {'id': 'sc-secret', 'title': 'A password in a notebook', 'industry': 'Retail', 'kind': 'Secrets', 'context': 'A database password sat in a shared notebook.', 'architecture': 'Notebook to Aurora.', 'volume': 'Illustrative.',
         'problem': 'Credential exposure.', 'symptoms': ul('Secret scanner alert.'), 'impact': 'Emergency rotation.',
         'investigation': ol('Searched repositories and notebooks.'), 'root_cause': 'Secrets in code.', 'mitigation': 'Rotated the password.',
         'solution': 'Secrets Manager with rotation; roles fetch secrets at run time; IAM database authentication where supported.',
         'steps': ol('Move secrets.', 'Enable rotation.', 'Scan for secrets in CI.'), 'code': snippet('Fetch at run time (illustrative)', '''secret = secrets.get_secret_value(SecretId="calder/aurora/reporting")
creds = json.loads(secret["SecretString"])''', 'python', 'untested'),
         'alternatives': ul('Parameter Store SecureString for simple cases.'), 'tradeoffs': 'A runtime dependency.', 'validation': 'Rotation test.', 'monitoring': 'Secret access in CloudTrail.',
         'interview': '"Secrets live in a vault, not in code."'},
    ],
    'questions': [
        Q(1, 'E', 'deny', 'Conceptual', 'What happens when one policy allows and another explicitly denies?', 'Deny wins.', 'The explicit deny wins.', 'Guardrails hold.', 'Permission boundaries.', 'Expecting allow to win.', 'Deny.'),
        Q(2, 'E', 'role', 'Multiple choice', 'What should a pipeline use to access AWS?', 'Temporary.', 'An IAM role with temporary credentials.', 'No long-lived keys.', 'Access keys in config.', 'Root credentials.', 'A role.', '#concepts',
          options=['An IAM role', 'Root user keys', 'A shared IAM user', 'An access key in code'], answer=0),
        Q(3, 'E', 'scp', 'Conceptual', 'Can an SCP grant access?', 'Filter.', 'No; SCPs only limit what accounts can do; an identity or resource policy must still allow.', 'Guardrails.', 'Boundaries.', 'Treating SCPs as grants.', 'Limit only.'),
        Q(4, 'E', 'envelope', 'Conceptual', 'What is envelope encryption?', 'Two keys.', 'Encrypt data with a data key; encrypt the data key with a KMS key; store the wrapped key with the data.', 'Scales.', 'Direct KMS Encrypt for small secrets.', 'KMS per record.', 'Data key wrapped by KMS.'),
        Q(5, 'I', 'config', 'Configuration', 'Write a bucket policy statement that denies non-TLS requests.', 'SecureTransport.', '{"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",\n "Resource": ["arn:aws:s3:::calder-raw", "arn:aws:s3:::calder-raw/*"],\n "Condition": {"Bool": {"aws:SecureTransport": "false"}}}', 'Transport guardrail.', 'TLS version conditions.', 'Allow-only policies.', 'Deny when false.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Encrypt a list of records with one KMS call using boto3 and AES-GCM.', 'Data key.', "dk = kms.generate_data_key(KeyId=key, KeySpec='AES_256', EncryptionContext=ctx)\nnonce = os.urandom(12)\nbody = AESGCM(dk['Plaintext']).encrypt(nonce, json.dumps(rows).encode(), None)\nblob = {'key': dk['CiphertextBlob'], 'nonce': nonce, 'body': body}", 'Envelope pattern.', 'Encryption SDK.', 'Reusing nonces.', 'One data key per file.', '#lab',
          output='1 KMS call for 1,000 records in the lab.'),
        Q(7, 'I', 'implicit', 'Debugging', 'The ingest role gets AccessDenied writing to calder-raw/policies/. No policy denies it. Why?', 'Implicit.', 'Nothing allows it: the role is scoped to claims/*; implicit deny.', 'Scope.', 'Add a statement if intended.', 'Looking for a deny.', 'Implicit deny.', '#lab'),
        Q(8, 'I', 'context', 'Scenario', 'What does encryption context add?', 'Binding.', 'Non-secret pairs bound to the ciphertext: decrypt needs the same values, they appear in CloudTrail, and key policies can condition on them.', 'Integrity and audit.', 'Separate keys.', 'Putting secrets in context.', 'Bound, audited pairs.', '#lab'),
        Q(9, 'A', 'kmsscale', 'Scenario', 'A job encrypts 50 million records a day with KMS Encrypt per record. What is wrong?', 'Calls.', 'About 579 KMS requests a second on average, more at peaks; throttling and cost. Use envelope encryption with batched data keys.', 'Batch.', 'Quota increase.', 'Per-record KMS.', 'Envelope, batched.', '#lab'),
        Q(10, 'A', 'unused', 'Scenario', 'How do you move a role towards least privilege safely?', 'Evidence.', 'Compare granted actions with those used over a period (Access Analyzer, CloudTrail), remove unused ones, test, and monitor denials.', 'Data-driven.', 'Policy generation from logs.', 'Guessing.', 'Use logs.', '#lab'),
        Q(11, 'A', 'keyowner', 'Architecture design', 'How many KMS keys for a lake with three domains and two sensitivity levels?', 'Ownership.', 'Typically one per domain and sensitivity (six), so key policies follow ownership and a key compromise or revocation is contained.', 'Blast radius.', 'One key per dataset.', 'One key for everything.', 'Per domain and level.', '#concepts'),
        Q(12, 'A', 'region', 'Scenario', 'An SCP denying all Regions except eu-west-2 breaks IAM changes. Why?', 'Global services.', 'IAM and some services are global and resolve to us-east-1; region-deny SCPs must exempt them.', 'Test SCPs.', 'NotAction exemptions.', 'Applying untested SCPs.', 'Exempt global services.', '#concepts'),
        Q(13, 'X', 'layers', 'Open-ended', 'Design layered security for a data platform on AWS.', 'Layers.', 'SCP guardrails, account baselines (Block Public Access, default encryption, CloudTrail), resource policies on buckets and keys, scoped roles per pipeline, Lake Formation for people, secrets in a vault, and regular unused-access reviews.', 'Defence in depth.', 'Single perimeter.', 'Relying on one layer.', 'Layers.', '#concepts'),
        Q(14, 'X', 'sse', 'Open-ended', 'SSE-S3 or SSE-KMS for the lake?', 'Control.', 'SSE-S3 is default and simple; SSE-KMS adds key policies, separation of duties and audit at the cost of KMS requests (reduce with Bucket Keys). Use KMS for sensitive data.', 'Fit to sensitivity.', 'Client-side encryption.', 'KMS without Bucket Keys at scale.', 'KMS for sensitive.', '#concepts'),
        Q(15, 'X', 'breakglass', 'Open-ended', 'How do you allow emergency deletes while blocking routine ones?', 'Break glass.', 'SCP or bucket policy deny with an exception for a break-glass role that needs approval, MFA and alerts; versioning or Object Lock as backstop.', 'Controlled exceptions.', 'Manual approval only.', 'Shared admin.', 'Break-glass role.', '#scenarios'),
    ],
    'mistakes': [
        M('Admin roles for pipelines', 'Fast start.', 'Large blast radius.', 'Scoped roles.', 'Sandboxes.'),
        M('KMS per record', 'Simple API.', 'Throttling and cost.', 'Envelope encryption.', 'Tiny volumes.'),
        M('Secrets in code', 'Convenient.', 'Leaks.', 'Secrets Manager.', 'None.'),
        M('Untested region SCPs', 'Good intent.', 'Broken global services.', 'Exemptions and tests.', 'None.')],
    'decision': {'intro': 'Which control for which risk?', 'rows': [
        ('Account-wide limits', 'SCPs', 'Guardrails.'),
        ('Who a job can be', 'Scoped IAM roles', 'Least privilege.'),
        ('Bucket rules (TLS, encryption)', 'Bucket policy', 'Resource guardrails.'),
        ('Key access and audit', 'KMS key policies', 'Separation of duties.'),
        ('Credentials', 'Secrets Manager', 'Rotation.')]},
    'assessment': {
        'quiz': [
            Z('Win', 'Which wins: Allow or explicit Deny?', ['Explicit Deny', 'Allow', 'The newer one', 'The identity policy'], 'Always deny.'),
            Z('Allow', 'How many of the 8 lab requests were allowed?', ['2', '4', '6', '8'], 'Two.'),
            Z('Calls', 'KMS calls to encrypt 1,000 records as one file?', ['1', '1,000', '2', '10'], 'One data key.'),
            Z('Ctx', 'Decrypt with the wrong encryption context gives…', ['InvalidCiphertextException', 'Success', 'AccessDenied', 'Throttling'], 'From the lab.'),
            Z('SCP', 'Can an SCP grant permissions?', ['No', 'Yes', 'Only in the root', 'Only for S3'], 'Limits only.'),
            Z('Unused', 'Which permission was unused?', ['s3:ListBucket', 's3:PutObject', 'kms:Decrypt', 's3:GetObject'], 'From the log.')],
        'assignment': '<p>For one pipeline, write its roles, bucket policy and key policy; prove with the lab evaluator that each needed request is allowed and that delete, wrong prefix, no TLS and no KMS are denied; implement envelope encryption with a context and tests for wrong context and tampering; list unused permissions from a sample log.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: policies 3, decision tests 3, encryption 3, review 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Explicit deny > allow > implicit deny.', 'SCPs limit, never grant.', 'Scope roles to prefixes and actions.', 'Bucket policies enforce TLS and KMS.', 'Envelope encryption: one KMS call per file.', 'Encryption context must match.'],
        'terms': [('SCP', 'Service control policy in AWS Organizations.'), ('Permission boundary', 'The maximum permissions a role can have.'), ('Data key', 'The key that encrypts data, wrapped by KMS.'), ('Encryption context', 'Pairs bound to ciphertext.'), ('Bucket Key', 'S3 feature reducing KMS calls for SSE-KMS.')],
        'configs': [('aws:SecureTransport', 'Bucket policy condition', 'Require TLS'), ('s3:x-amz-server-side-encryption', 'Bucket policy condition', 'Require SSE-KMS'), ('EnableKeyRotation', 'KMS', 'Automatic rotation')],
        'practices': ['One role per pipeline step.', 'Review unused access quarterly.', 'Keys per domain and sensitivity.', 'Secrets fetched at run time.'],
        'talking': ['A role should only do what its job does.', 'KMS wraps keys; your code encrypts data.', 'Secrets live in a vault.']},
    'references': [
        {'title': 'IAM: policy evaluation logic', 'url': 'https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html', 'version': 'current', 'note': 'How decisions are made.'},
        {'title': 'AWS Organizations: service control policies', 'url': 'https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html', 'version': 'current', 'note': 'Guardrails.'},
        {'title': 'AWS KMS: concepts (envelope encryption, encryption context)', 'url': 'https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html', 'version': 'current', 'note': 'Data keys and context.'},
        {'title': 'Amazon S3: Bucket Keys', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html', 'version': 'current', 'note': 'Fewer KMS calls.'},
        {'title': 'IAM Access Analyzer: unused access', 'url': 'https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-findings.html', 'version': 'current', 'note': 'Least privilege.'},
        {'title': 'AWS Secrets Manager: rotation', 'url': 'https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html', 'version': 'current', 'note': 'Rotating secrets.'}],
}
