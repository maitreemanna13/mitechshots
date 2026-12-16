"""Chapter: Lake Formation and governance on AWS: LF-tags, column and row security, sharing and audit (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_governance (boto3 against moto for
Lake Formation and Glue; access evaluation and row filters modelled in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'lake-formation-governance',
    'title': 'Lake Formation and Governance: LF-Tags, Column and Row Security, Sharing and Audit',
    'description': 'Governing an AWS lake with Lake Formation tags, column and row security, cross-account '
                   'sharing, and checks that catch untagged PII.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Service behaviour checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 45,
    'prerequisites': ['AWS analytics and databases (this module).', 'Data governance and privacy (Module 8).'],
    'objectives': [
        'Explain how Lake Formation permissions sit on top of the Glue Data Catalog and S3.',
        'Design an LF-tag ontology and tag-based grants for domains and sensitivity.',
        'Apply column-level and row-level security, and show what each role sees.',
        'Catch untagged sensitive columns before they leak through inherited tags.',
        'Share data across accounts and audit who can read what.',
    ],
    'why': '<p>Calder Mutual granted access table by table. With 15 roles and 40 tables, the grant list reached hundreds of entries, and every new table waited days for access. Worse, a new <code>phone</code> column appeared in the claims table and analysts could read it at once: nobody had classified it.</p>'
           '<p>The lab writes a tag-based policy through the Lake Formation API (boto3 against moto) and evaluates it. Analysts read 5 of 7 claims columns and never the two PII columns; claims operations read all 7 but only the 4 of 8 rows in their region; marketing sees only one policies column. When the untagged <code>phone</code> column arrives it inherits the table\'s <code>internal</code> tag and analysts can read it, until a check flags it and it is tagged <code>pii</code>.</p>',
    'roles': ['Data Architect', 'Data Governance Lead', 'Platform Engineer'],
    'outcomes': ['A tag ontology.', 'A grant model.', 'A tagging-on-arrival check.'],
    'concepts': {
        'simple': ul(
            '<strong>Glue Data Catalog</strong>: the list of databases, tables and columns over files in S3.',
            '<strong>Lake Formation</strong>: grants on catalog objects (database, table, column, row) that engines such as Athena, Redshift Spectrum, EMR and Glue enforce.',
            '<strong>LF-tags</strong>: labels such as <code>domain=claims</code> or <code>sensitivity=pii</code> on databases, tables and columns; grants can target tags instead of named tables.',
            '<strong>Data filters</strong>: limit which rows and columns a role sees in a table.',
            '<strong>Audit</strong>: CloudTrail records data access and permission changes.'),
        'intermediate': '''
<p><strong>Registering locations.</strong> You register S3 paths with Lake Formation so it can hand integrated engines temporary credentials for the data. Engines check Lake Formation grants before reading. Hybrid access mode lets you move tables to Lake Formation permissions gradually while others stay on IAM policies.</p>
<p><strong>Tags inherit.</strong> A table inherits its database\'s tags and a column inherits its table\'s, unless a lower level sets its own value for the same key. In the lab the claims table is <code>sensitivity=internal</code>; <code>customer_name</code> and <code>ni_number</code> are overridden to <code>pii</code>; <code>region</code> and <code>status</code> to <code>public</code>.</p>
<p><strong>Tag policies match on every key.</strong> A grant such as <code>domain in (claims, policy) and sensitivity in (public, internal)</code> covers every column whose tags satisfy both. Marketing\'s policy, <code>domain=policy and sensitivity=public</code>, gives it exactly one column.</p>''',
        'advanced': '''
<p><strong>Row and cell security.</strong> Data cell filters combine a row filter expression (for example <code>region = 'UK-North'</code>) with included or excluded columns. In the lab, claims operations see PII but only for their 4 of 8 rows. Keep filter expressions simple and test them; they run on every query.</p>
<p><strong>Inheritance is also a risk.</strong> A new column inherits the table\'s tag. If that tag allows wide access, an unclassified personal column is readable on arrival. The lab\'s check flags column names that look personal but are not tagged <code>pii</code>; in production combine name rules with content scanning (Amazon Macie for S3 objects) and make tagging part of the schema change review.</p>
<p><strong>Grant scale.</strong> Named-resource grants grow with roles times tables (600 for 15 roles and 40 tables, an assumption in the lab); tag policies grow with roles and tag combinations (about 60), and a new table needs only its tags.</p>''',
        'architect': '''
<p><strong>Close the side doors.</strong> Lake Formation protects reads through integrated engines. A role with direct <code>s3:GetObject</code> on the bucket can bypass it. Restrict direct S3 access with bucket policies and IAM, and give pipelines their own roles.</p>
<p><strong>Ontology first.</strong> Keep a small, stable set of tag keys owned by governance (domain, sensitivity, maybe residency), with values defined centrally. Producers tag; governance owns grants to tags.</p>
<p><strong>Cross-account and mesh.</strong> Share catalog resources to consumer accounts (through AWS RAM) and let each account grant locally; with tags, a consumer account receives everything matching its expression. Business catalogs (Amazon DataZone, now part of SageMaker Unified Studio) add publishing and subscription workflows on top.</p>
<p><strong>Audit and review.</strong> Export grants regularly, compare with intended policy, and review access quarterly. CloudTrail logs Lake Formation credential vending and permission changes.</p>''',
    },
    'diagrams': [
        {'id': 'tags', 'title': 'Tag inheritance and who sees what',
         'caption': 'From the lab: claims table tags, column overrides, and the columns each role reads.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="tg-t tg-d" class="dg">
<title id="tg-t">LF-tag access on the claims table</title>
<desc id="tg-d">The claims table carries domain claims and sensitivity internal. Columns customer_name and ni_number are overridden to pii; region and status to public; the rest inherit internal. The analyst policy allows public and internal and reads five columns. Claims operations allows pii too and reads all seven, filtered to UK-North rows. Marketing has domain policy only and cannot read claims.</desc>
<rect class="dg-box" x="10" y="14" width="620" height="34" rx="6"/><text class="dg-txt" x="20" y="36">silver.claims · domain=claims · sensitivity=internal</text>
<rect class="dg-box" x="10" y="60" width="140" height="30" rx="4"/><rect class="dg-box" x="160" y="60" width="140" height="30" rx="4"/><rect class="dg-warn" x="310" y="60" width="150" height="30" rx="4"/><rect class="dg-acc" x="470" y="60" width="160" height="30" rx="4"/>
<g class="dg-txt"><text x="18" y="80">claim_id, policy_id</text><text x="168" y="80">amount</text><text x="318" y="80">customer_name, ni_number</text><text x="478" y="80">region, status</text></g>
<g class="dg-mut"><text x="18" y="104">internal</text><text x="168" y="104">internal</text><text x="318" y="104">pii</text><text x="478" y="104">public</text></g>
<g class="dg-txt"><text x="10" y="140">analyst</text><text x="10" y="172">claims-ops</text><text x="10" y="204">marketing</text></g>
<g class="dg-mut"><text x="120" y="140">public + internal → 5 of 7 columns, all rows</text><text x="120" y="172">+ pii → 7 of 7 columns, 4 of 8 rows (region = UK-North)</text><text x="120" y="204">domain = policy → no access to claims</text></g></svg>'''},
        {'id': 'leak', 'title': 'An untagged column inherits access',
         'caption': 'From the lab. Tag on arrival, before the column is queryable.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="lk-t lk-d" class="dg">
<title id="lk-t">New column leak and fix</title>
<desc id="lk-d">A phone column is added without a tag and inherits sensitivity internal, so the analyst can read it. The PII check flags phone. After it is tagged pii the analyst can no longer read it.</desc>
<rect class="dg-box" x="10" y="40" width="170" height="50" rx="6"/><rect class="dg-warn" x="230" y="40" width="170" height="50" rx="6"/><rect class="dg-acc" x="450" y="40" width="180" height="50" rx="6"/>
<g class="dg-line"><line x1="180" y1="65" x2="230" y2="65"/><line x1="400" y1="65" x2="450" y2="65"/></g>
<g class="dg-txt"><text x="20" y="62">phone column added</text><text x="240" y="62">inherits internal</text><text x="460" y="62">check flags, tag pii</text></g>
<g class="dg-mut"><text x="20" y="80">no tag set</text><text x="240" y="80">analyst can read it</text><text x="460" y="80">analyst loses access</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Write an LF-tag policy with boto3 against moto, evaluate column and row access per role, and catch an untagged PII column.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[glue,lakeformation]==5.2.7" boto3</code>. No AWS account is used. moto stores tags and grants but does not enforce them, validate tag values, or implement data cell filters, so <code>governance.py</code> evaluates access in Python and models row filters. It also needs table tags set before column tags, which is good practice anyway.</p>',
        'steps': [
            '<strong>Run</strong> <code>python governance_lab.py</code>. Why can marketing read <code>product</code> but not <code>premium</code>?',
            '<strong>Add</strong> a <code>residency</code> tag key with values <code>uk</code> and <code>eu</code>, tag the tables, and require it in the analyst policy.',
            '<strong>Add</strong> a column <code>email</code> and confirm the check flags it.',
            '<strong>Change</strong> the claims table default to <code>sensitivity=pii</code>. What does this do to new columns, and to analysts?',
            '<strong>Write</strong> the row filter for a fraud role that sees all regions but only claims above 1,000.',
            '<strong>List</strong> the grants with <code>list_permissions</code> and compare them with <code>GRANTS</code> as an audit.',
        ],
        'code': [
            tested('governance.py: policy, evaluation and PII check', 'aws_governance/governance.py'),
            tested('aws_local.py: boto3 against moto', 'aws_governance/aws_local.py'),
            tested('governance_lab.py', 'aws_governance/governance_lab.py', 'aws_governance/governance_lab'),
            tested('test_governance.py', 'aws_governance/test_governance.py'),
        ],
        'verify': ul('Analyst reads 5 claims columns, no PII.', 'Claims operations read 4 of 8 rows.', 'Marketing reads only product.', 'phone leaks until tagged pii.'),
        'extend': ul('Flag suspects by sampling values (patterns for phone numbers and NI numbers), not only names.', 'Model cross-account sharing: a consumer account receiving everything tagged domain=policy.'),
    },
    'scenarios': [
        {'id': 'sc-grants', 'title': 'Hundreds of named grants', 'industry': 'Insurance', 'kind': 'Grant model', 'context': 'Access was granted per role per table.', 'architecture': 'Lake Formation named-resource grants.', 'volume': '15 roles, 40 tables.',
         'problem': 'New tables waited days for access; grants drifted.', 'symptoms': ul('Access tickets for every new table.'), 'impact': 'Slow delivery and unclear access.',
         'investigation': ol('Exported grants; found inconsistent column lists.'), 'root_cause': 'Grants tied to names, not meaning.', 'mitigation': 'Template grants.',
         'solution': 'LF-tag ontology (domain, sensitivity); producers tag; roles granted to tag expressions.',
         'steps': ol('Define tags.', 'Tag existing tables.', 'Replace grants.', 'Remove named grants.'), 'code': snippet('Tag-based grant (illustrative CLI)', '''aws lakeformation grant-permissions \\
  --principal DataLakePrincipalIdentifier=arn:aws:iam::111122223333:role/analyst \\
  --permissions SELECT DESCRIBE \\
  --resource '{"LFTagPolicy":{"ResourceType":"TABLE","Expression":[
      {"TagKey":"domain","TagValues":["claims","policy"]},
      {"TagKey":"sensitivity","TagValues":["public","internal"]}]}}' ''', 'bash', 'untested'),
         'alternatives': ul('Named grants for a few special tables.'), 'tradeoffs': 'Tag quality becomes critical.', 'validation': 'Role-by-role access diff before and after.', 'monitoring': 'Grant export comparison.',
         'interview': '"Grant to meaning, not to names."'},
        {'id': 'sc-leak', 'title': 'The phone column nobody classified', 'industry': 'Insurance', 'kind': 'Classification', 'context': 'A producer added a column to the claims table.', 'architecture': 'Tag inheritance from the table.', 'volume': 'One column.',
         'problem': 'Analysts could read phone numbers.', 'symptoms': ul('PII in analyst query results.'), 'impact': 'Privacy incident review.',
         'investigation': ol('Checked the column\'s effective tags.'), 'root_cause': 'Inherited internal tag; no tagging on arrival.', 'mitigation': 'Tagged the column pii.',
         'solution': 'Schema changes run a PII check (names and sampled values); new columns default to restrictive tags until classified.',
         'steps': ol('Add the check to CI for schema changes.', 'Scan existing columns.', 'Alert on new suspects.'), 'code': snippet('Check', '''suspects = pii_suspects(lf, glue, "claims")
assert not suspects, f"classify before release: {suspects}"''', 'python'),
         'alternatives': ul('Default the table to pii and open columns explicitly.'), 'tradeoffs': 'Restrictive defaults slow new columns.', 'validation': 'Test with a planted column.', 'monitoring': 'Daily suspect report.',
         'interview': '"Inheritance makes the default the policy."'},
        {'id': 'sc-bypass', 'title': 'Access that bypassed Lake Formation', 'industry': 'Retail', 'kind': 'Side door', 'context': 'A data science role had broad S3 read on the lake bucket.', 'architecture': 'Lake Formation for Athena; IAM for S3.', 'volume': 'Illustrative.',
         'problem': 'The role read PII files directly from S3.', 'symptoms': ul('S3 GetObject in CloudTrail on PII paths.'), 'impact': 'Policy bypass.',
         'investigation': ol('Reviewed IAM policies with S3 access.'), 'root_cause': 'Direct S3 permissions alongside Lake Formation.', 'mitigation': 'Removed s3:GetObject from the role.',
         'solution': 'Only pipeline roles and Lake Formation\'s registered role read the bucket; people use integrated engines.',
         'steps': ol('Inventory S3 access.', 'Tighten bucket policy.', 'Monitor GetObject.'), 'code': snippet('Rule', '''people  -> Athena / Redshift / EMR -> Lake Formation checks
S3 read -> pipeline roles and the registered role only''', 'text'),
         'alternatives': ul('S3 Access Grants for file-level use cases.'), 'tradeoffs': 'Some tools need engine access set up.', 'validation': 'Attempted direct read is denied.', 'monitoring': 'CloudTrail data events.',
         'interview': '"Lake Formation guards the front door; close the S3 side door."'},
    ],
    'questions': [
        Q(1, 'E', 'lf', 'Conceptual', 'What does Lake Formation add to the Glue Data Catalog?', 'Permissions.', 'Fine-grained grants on databases, tables, columns and rows, enforced by integrated engines.', 'Central access control.', 'IAM-only access.', 'Treating it as storage.', 'Grants on catalog objects.'),
        Q(2, 'E', 'tag', 'Multiple choice', 'What do LF-tags let you grant to?', 'Labels.', 'Any resource whose tags match an expression.', 'Scales with new tables.', 'Named resources.', 'Tagging without governance.', 'Tag expressions.', '#concepts',
          options=['Resources matching a tag expression', 'Only S3 buckets', 'IAM users only', 'Only databases'], answer=0),
        Q(3, 'E', 'inherit', 'Conceptual', 'How does a column get its tags?', 'Inheritance.', 'It inherits the table\'s tags (which inherit the database\'s) unless it sets its own value for the same key.', 'Override per key.', 'Explicit tags everywhere.', 'Assuming no inheritance.', 'From its table.'),
        Q(4, 'E', 'row', 'Conceptual', 'What does a data cell filter do?', 'Rows and columns.', 'Restricts the rows (by expression) and columns a principal sees in one table.', 'Fine-grained security.', 'Views.', 'Copies per audience.', 'Row and column limits.'),
        Q(5, 'I', 'match', 'Scenario', 'A policy says domain in (policy) and sensitivity in (public). Which policies columns match: product (public), premium (internal), postcode (pii)?', 'Every key.', 'Only product.', 'All keys must match.', 'A second policy.', 'Matching any key.', 'product.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the function that checks whether a tag expression matches a column\'s tags.', 'All keys.', "def matches(expr, tags):\n    return all(tags.get(k) in values for k, values in expr.items())", 'Conjunction of keys.', 'Set logic.', 'any() instead of all().', 'all keys match.', '#lab',
          output='False for pii against a public-only policy.'),
        Q(7, 'I', 'leak', 'Scenario', 'A new column appears and analysts can read it at once. Why, and what is the fix?', 'Inheritance.', 'It inherited a permissive table tag; tag on arrival with a PII check, or default tables to restrictive tags.', 'Restrictive defaults.', 'Manual review.', 'Waiting for complaints.', 'Tag on arrival.', '#lab'),
        Q(8, 'I', 'bypass', 'Scenario', 'Why can a role still read PII after Lake Formation is set up?', 'Side door.', 'It has direct S3 permissions; Lake Formation protects integrated engines, so remove direct S3 reads.', 'Close side doors.', 'S3 Access Grants.', 'Trusting LF alone.', 'Direct S3 access.', '#scenarios'),
        Q(9, 'A', 'ontology', 'Architecture design', 'Design an LF-tag ontology for a multi-domain lake.', 'Few keys.', 'domain (owner), sensitivity (public, internal, confidential, pii), optionally residency; central values; producers tag, governance grants.', 'Stable, small.', 'Per-team tags.', 'Dozens of keys.', 'Domain and sensitivity.', '#concepts'),
        Q(10, 'A', 'share', 'Scenario', 'How do you share claims data with an analytics account?', 'Cross-account.', 'Share catalog resources or tag policies to the account (via RAM), then grant locally there; data stays in place.', 'No copies.', 'Copy to the account.', 'Bucket-wide access.', 'Share and grant locally.', '#concepts'),
        Q(11, 'A', 'hybrid', 'Scenario', 'How do you move a lake from IAM-only access to Lake Formation without breaking jobs?', 'Gradual.', 'Hybrid access mode, table by table: opt in principals, test, then remove IAM paths.', 'Staged migration.', 'Big bang switch.', 'Removing IAM first.', 'Hybrid, staged.', '#concepts'),
        Q(12, 'A', 'audit', 'Scenario', 'How do you prove who can read PII?', 'Export and compare.', 'List permissions and tag assignments, evaluate effective access per role, compare with policy, and keep CloudTrail evidence of reads.', 'Evidence.', 'Access reviews.', 'Spreadsheets of intentions.', 'Evaluate effective access.', '#lab'),
        Q(13, 'X', 'mesh', 'Open-ended', 'How does Lake Formation support a data mesh?', 'Domains.', 'Domain accounts own data and tags; a central catalog or sharing connects them; consumers subscribe and grant locally; governance owns the ontology.', 'Federated governance.', 'One central account.', 'Copies per consumer.', 'Federated with shared tags.', '#concepts'),
        Q(14, 'X', 'default', 'Open-ended', 'Permissive or restrictive default table tags?', 'Trade-off.', 'Restrictive (pii) defaults are safe but slow new columns; permissive defaults need a reliable tagging-on-arrival check. Choose by data risk.', 'Risk-based.', 'Per-domain defaults.', 'Permissive without checks.', 'Risk decides.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Design governance for Calder Mutual\'s lake.', 'Complete.', 'Registered S3 locations; LF-tags domain and sensitivity; tag policies per role; data cell filters for regional teams; PII check on schema changes; no direct S3 reads for people; quarterly access reviews; CloudTrail audit.', 'End to end.', 'IAM only.', 'Named grants.', 'Tags, filters, checks, audit.', '#lab'),
    ],
    'mistakes': [
        M('Granting by table name', 'Familiar.', 'Grant sprawl.', 'Tag policies.', 'Few tables.'),
        M('No tagging on arrival', 'Producers move fast.', 'Inherited leaks.', 'Checks on schema change.', 'None.'),
        M('Leaving direct S3 access', 'Legacy jobs.', 'Bypass.', 'Restrict S3 to pipelines.', 'None.'),
        M('Too many tag keys', 'Precision.', 'Nobody tags correctly.', 'Small ontology.', 'None.')],
    'decision': {'intro': 'Which control for which need?', 'rows': [
        ('Many tables and roles', 'LF-tag policies', 'Scales.'),
        ('Hide columns', 'Column tags or filters', 'Column security.'),
        ('Hide rows', 'Data cell filters', 'Row security.'),
        ('Other accounts', 'Cross-account sharing', 'No copies.'),
        ('Find PII', 'Checks plus Macie', 'Classification.')]},
    'assessment': {
        'quiz': [
            Z('Cols', 'Claims columns the analyst reads?', ['5', '7', '2', '0'], 'No PII.'),
            Z('Rows', 'Rows claims-ops sees?', ['4 of 8', '8 of 8', '0', '2'], 'UK-North only.'),
            Z('Mkt', 'Columns marketing reads in policies?', ['product', 'all four', 'none', 'premium'], 'Public only.'),
            Z('Leak', 'Why could analysts read phone?', ['Inherited internal tag', 'A bug', 'A named grant', 'Row filter'], 'Inheritance.'),
            Z('Match', 'A tag policy matches when…', ['Every key matches', 'Any key matches', 'The table name matches', 'Always'], 'Conjunction.'),
            Z('Door', 'What bypasses Lake Formation?', ['Direct S3 permissions', 'Athena', 'Glue jobs via LF', 'Redshift Spectrum'], 'Side door.')],
        'assignment': '<p>Design an LF-tag ontology for a lake you know, tag at least two tables in moto, write tag policies for three roles, prove each role\'s columns and rows with tests, and add a PII check that fails on a planted untagged column.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: ontology 2, policies 3, tests 3, check 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Lake Formation grants on catalog objects.', 'Tags inherit database → table → column.', 'Policies match every key.', 'Data cell filters for rows.', 'Tag on arrival.', 'Close direct S3 access.'],
        'terms': [('LF-tag', 'A Lake Formation label used for grants.'), ('Data cell filter', 'Row and column restrictions on a table.'), ('Hybrid access mode', 'Lake Formation and IAM permissions side by side.'), ('Registered location', 'S3 path managed by Lake Formation.'), ('RAM', 'AWS Resource Access Manager for sharing.')],
        'configs': [('LFTagPolicy', 'grant_permissions', 'Tag-based grant'), ('TableWithColumns', 'add_lf_tags_to_resource', 'Column tags'), ('RowFilter', 'create_data_cells_filter', 'Row security')],
        'practices': ['Small central ontology.', 'Producers tag, governance grants.', 'PII checks on schema change.', 'Quarterly access review.'],
        'talking': ['Grant to meaning, not to names.', 'Inheritance makes the default the policy.', 'Close the S3 side door.']},
    'references': [
        {'title': 'AWS Lake Formation: tag-based access control', 'url': 'https://docs.aws.amazon.com/lake-formation/latest/dg/tag-based-access-control.html', 'version': 'current', 'note': 'LF-tags and policies.'},
        {'title': 'AWS Lake Formation: data filtering and cell-level security', 'url': 'https://docs.aws.amazon.com/lake-formation/latest/dg/data-filtering.html', 'version': 'current', 'note': 'Row and column filters.'},
        {'title': 'AWS Lake Formation: hybrid access mode', 'url': 'https://docs.aws.amazon.com/lake-formation/latest/dg/hybrid-access-mode.html', 'version': 'current', 'note': 'Gradual migration.'},
        {'title': 'AWS Lake Formation: cross-account data sharing', 'url': 'https://docs.aws.amazon.com/lake-formation/latest/dg/cross-account-permissions.html', 'version': 'current', 'note': 'Sharing.'},
        {'title': 'Amazon Macie user guide', 'url': 'https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html', 'version': 'current', 'note': 'Sensitive data discovery in S3.'}],
}
