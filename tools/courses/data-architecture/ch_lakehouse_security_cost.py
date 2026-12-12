"""Chapter: Lakehouse Security and Cost (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks documentation on secrets, storage credentials and external locations, compute policies
and the billing system tables; explanations, code, examples and diagrams are original. Databricks is not used by this
course's tests: the lab is a tested cost analysis over records shaped like system.billing.usage in
tools/course_code/billing_model, with invented records and prices.
"""

CHAPTER = {
    'slug': 'lakehouse-security-cost',
    'title': 'Lakehouse Security and Cost Control',
    'description': 'Securing a Databricks lakehouse (identities, secrets, storage access) and controlling its cost '
                   'with tags, compute policies and billing system tables.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-12',
    'reviewed': '2026-12-11',
    'versions': 'Databricks documentation as of December 2026. Model tested with Python 3.10.',
    'lab_minutes': 40,
    'prerequisites': ['Unity Catalog and Databricks Compute and Workspaces (this module).'],
    'objectives': [
        'Design identities for people and automation with least privilege.',
        'Keep credentials out of code with secrets, storage credentials and external locations.',
        'Attribute cost to teams and jobs with tags and system.billing.usage.',
        'Handle billing corrections (retractions and restatements) correctly.',
        'Use compute policies to make the cheap, safe choice the default.',
    ],
    'why': '<p>Security and cost are both governance of the same platform, and both fail the same way: a little '
           'at a time, through defaults nobody reviewed. A token pasted into a notebook, an untagged cluster, a '
           'scheduled job left on interactive compute.</p>'
           '<p>The lab answers three cost questions over records shaped like the documented billing table: the '
           'true total once a correction arrives, cost by team, and how much one scheduled job loses by running on '
           'all-purpose compute.</p>',
    'roles': ['Platform Engineer', 'Data Architect', 'FinOps'],
    'outcomes': ['A tested cost analysis over billing records.', 'A security baseline for a workspace.',
                 'A compute policy and tagging standard.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Identities</strong>: people sign in through the identity provider; automation runs as <em>service
principals</em>, not as a person.</li>
<li><strong>Secrets</strong>: credentials stored in secret scopes and read at run time with
<code>dbutils.secrets.get</code>, never written in code.</li>
<li><strong>Storage access</strong>: Unity Catalog <em>storage credentials</em> hold cloud credentials;
<em>external locations</em> pair a credential with a path and are governed by grants.</li>
<li><strong>Cost</strong>: usage is measured in DBUs and recorded in <code>system.billing.usage</code>; prices are in
<code>system.billing.list_prices</code>.</li>
</ul>''',
        'intermediate': '''
<p><strong>Billing records</strong> carry <code>usage_date</code>, <code>sku_name</code>,
<code>usage_quantity</code>, <code>custom_tags</code>, <code>usage_metadata</code> (job, cluster or warehouse ids)
and <code>record_type</code>. A correction arrives as a <code>RETRACTION</code> (negative quantity) plus a
<code>RESTATEMENT</code>, so totals must add every record. In the lab the true total is 678.00; counting only
ORIGINAL rows gives 682.50.</p>
<p><strong>Tags</strong> on compute flow into <code>custom_tags</code>. In the lab, 14.6% of cost has no team tag
and cannot be attributed: a compute policy that requires the tag fixes that.</p>
<p><strong>Compute type matters</strong>. Job j-207 used 620 DBU on all-purpose compute, costing 341.00 at the lab's
invented prices against 93.00 at the jobs compute price.</p>''',
        'advanced': '''
<p><strong>Compute policies</strong> limit what users can create: required tags, maximum size, allowed node types,
auto-termination and which runtime. Policies turn standards into defaults instead of review comments.</p>
<p><strong>Secrets in practice</strong>: one scope per application or environment, access granted to groups or
service principals, rotation without code changes. Output redaction in notebooks is a convenience, not a security
boundary: code that can read a secret can leak it, so control who can run that code.</p>
<p><strong>Data access paths</strong>: prefer Unity Catalog managed tables and external locations over cloud keys in
cluster configuration, so every read goes through grants and audit.</p>''',
        'architect': '''
<p><strong>A security baseline</strong>: single sign-on and groups from the identity provider; service principals
for every scheduled job; secrets for every credential; Unity Catalog for all data access; least-privilege grants
reviewed quarterly; and audit logs retained and queried.</p>
<p><strong>A cost baseline</strong>: required tags (team, product, environment) through policies; jobs on jobs or
serverless compute, never all-purpose; auto-termination on interactive compute; a weekly report from
<code>system.billing.usage</code> by tag and by job; and an owner for every untagged cost.</p>
<p><strong>Security and cost meet</strong> in policies and service principals: the same controls that stop risky
configurations also stop expensive ones.</p>''',
    },
    'diagrams': [
        {
            'id': 'access-path',
            'title': 'Governed access to cloud storage',
            'caption': 'Jobs run as service principals; credentials live in Unity Catalog and secret scopes, not in '
                       'code.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ap-t ap-d" class="dg">
<title id="ap-t">Access path</title>
<desc id="ap-d">A scheduled job runs as a service principal. It reads tables through Unity Catalog, which uses a storage credential and external location to reach cloud storage. API keys for other systems come from a secret scope.</desc>
<g class="dg-box"><rect x="10" y="60" width="140" height="50" rx="4"/><rect x="500" y="60" width="130" height="50" rx="4"/><rect x="200" y="120" width="190" height="40" rx="4"/></g>
<rect class="dg-acc" x="200" y="20" width="250" height="80" rx="4"/>
<g class="dg-txt"><text x="20" y="82">job as service</text><text x="20" y="100">principal</text><text x="212" y="44">Unity Catalog</text><text x="510" y="90">cloud storage</text><text x="212" y="145">secret scope</text></g>
<g class="dg-mut"><text x="212" y="66">grants + audit</text><text x="212" y="86">storage credential + location</text></g>
<g class="dg-line"><line x1="150" y1="80" x2="200" y2="60"/><line x1="450" y1="60" x2="500" y2="80"/><line x1="150" y1="100" x2="200" y2="140"/></g>
</svg>''',
        },
        {
            'id': 'corrections',
            'title': 'A billing correction',
            'caption': 'From the lab: 410 DBU retracted and 380 restated; only the sum of all three is right.',
            'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="co-t co-d" class="dg">
<title id="co-t">Retraction and restatement</title>
<desc id="co-d">An ORIGINAL record of 410 DBU, a RETRACTION of minus 410 and a RESTATEMENT of 380 add up to 380. Summing only ORIGINAL rows gives 410.</desc>
<g class="dg-box"><rect x="10" y="40" width="140" height="50" rx="4"/></g>
<rect class="dg-warn" x="170" y="40" width="140" height="50" rx="4"/>
<rect class="dg-acc" x="330" y="40" width="140" height="50" rx="4"/>
<rect class="dg-box" x="500" y="40" width="130" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="64">ORIGINAL</text><text x="182" y="64">RETRACTION</text><text x="342" y="64">RESTATEMENT</text><text x="512" y="64">sum</text></g>
<g class="dg-mut"><text x="22" y="82">410</text><text x="182" y="82">-410</text><text x="342" y="82">380</text><text x="512" y="82">380</text></g>
<g class="dg-mut"><text x="10" y="125">Summing ORIGINAL only would report 410.</text></g>
</svg>''',
        },
        {
            'id': 'by-team',
            'title': 'Cost by team tag',
            'caption': 'From the lab, at invented prices: a seventh of the cost has no owner.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="bt-t bt-d" class="dg">
<title id="bt-t">Cost by team</title>
<desc id="bt-d">Bar lengths: risk 396.00, 58.4 percent; payments 183.00, 27.0 percent; untagged 99.00, 14.6 percent.</desc>
<g class="dg-acc"><rect x="130" y="15" width="350" height="30" rx="3"/><rect x="130" y="60" width="162" height="30" rx="3"/></g>
<rect class="dg-warn" x="130" y="105" width="88" height="30" rx="3"/>
<g class="dg-txt"><text x="10" y="35">risk</text><text x="10" y="80">payments</text><text x="10" y="125">untagged</text></g>
<g class="dg-mut"><text x="490" y="35">396.00 (58.4%)</text><text x="302" y="80">183.00 (27.0%)</text><text x="228" y="125">99.00 (14.6%)</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Answer three cost questions over billing-shaped records, including a correction.',
        'setup': '<p>Python 3.10 or later. Records, SKU names and prices are invented for the exercise. '
                 'Part 2 also needs Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>USAGE</code> in <code>billing_lab.py</code>, including the retraction and '
            'restatement.',
            '<strong>Predict</strong> the total with and without the correction.',
            '<strong>Run</strong> <code>python billing_lab.py</code> and compare.',
            '<strong>Add</strong> a <code>by_job</code> function and report cost per job.',
            '<strong>Run</strong> <code>python -m unittest test_billing.py</code>.',
            '<strong>Part 2, build the cost pipeline</strong>: run <code>python usage_lab.py</code>. Daily exports are merged by record id, so repeats and reruns are harmless, corrections change an earlier day, and days over budget list the jobs behind them. Add a gold table and replace only the days that changed.',
        ],
        'code': [
            {'title': 'billing.py', 'lang': 'python', 'status': 'tested', 'file': 'billing_model/billing.py'},
            {'title': 'billing_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'billing_model/billing_lab.py',
             'output': 'billing_model/billing_lab'},
            {'title': 'test_billing.py', 'lang': 'python', 'status': 'tested',
             'file': 'billing_model/test_billing.py'},
            {'title': 'Part 2, usage_lab.py: a cost pipeline on Delta', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/usage_lab.py',
             'output': 'lakehouse_pipeline/usage_lab'},
            {'title': 'The same questions in Databricks SQL', 'lang': 'sql', 'status': 'illustrative',
             'src': '''-- Cost by team tag for last month, list prices
SELECT u.custom_tags['team'] AS team,
       sum(u.usage_quantity * p.pricing.default) AS list_cost
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.cloud = p.cloud
 AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_date >= date_trunc('month', add_months(current_date(), -1))
  AND u.usage_date <  date_trunc('month', current_date())
GROUP BY 1 ORDER BY list_cost DESC;'''},
        ],
        'verify': '''<ul>
<li>Total 678.00 with every record; 682.50 with ORIGINAL only.</li>
<li>untagged 99.00 (14.6%), payments 183.00 (27.0%), risk 396.00 (58.4%).</li>
<li>j-207: 620 DBU, 341.00 on all-purpose, 93.00 at the jobs price.</li>
<li>Part 2: 3 new records, then 4, then 0 on the rerun; payments on 1 March changes from 60.00 to 54.00 after the correction.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a weekly trend per team and flag a rise of more than 20%.</li>
<li>Report clusters with no auto-termination from a list of cluster configurations.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-token',
            'title': 'A token in a notebook',
            'industry': 'Fintech', 'kind': 'Security incident',
            'context': 'A notebook contained an API token for a payment provider.',
            'architecture': 'Notebook shared in a team folder and committed to a repository.',
            'volume': 'Not applicable.',
            'problem': 'The token was visible to everyone with access to the folder or repository.',
            'symptoms': '<ul><li>Secret scanner alert on the repository.</li></ul>',
            'impact': 'Token rotation and a security review.',
            'investigation': '<ol><li>Searched notebooks and history for other tokens.</li></ol>',
            'root_cause': 'No secrets standard.',
            'mitigation': 'Rotated the token.',
            'solution': 'A secret scope per application, read at run time; scanners on repositories.',
            'steps': '<ol><li>Rotate.</li><li>Secret scope.</li><li>Scanning.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Read at run time',
                     'src': 'token = dbutils.secrets.get(scope="payments-prod", key="provider-token")'},
            'alternatives': '<ul><li>Service credentials in Unity Catalog where supported.</li></ul>',
            'tradeoffs': 'Scope management.',
            'validation': 'Scanners clean.',
            'monitoring': 'Secret access in audit logs.',
            'interview': '"Credentials live in secret scopes; code reads them at run time."',
        },
        {
            'id': 'sc-untagged',
            'title': 'A seventh of the bill had no owner',
            'industry': 'Media', 'kind': 'Cost',
            'context': 'Finance asked each team to explain its Databricks cost.',
            'architecture': 'Tags optional on compute.',
            'volume': 'Illustrative (lab figures).',
            'problem': 'Untagged cost could not be attributed.',
            'symptoms': '<ul><li>(untagged) row in cost reports.</li></ul>',
            'impact': 'Disputed charge-back.',
            'investigation': '<ol><li>Grouped untagged usage by cluster id.</li></ol>',
            'root_cause': 'Policies did not require tags.',
            'mitigation': 'Tagged known clusters by hand.',
            'solution': 'Compute policies requiring team and environment tags.',
            'steps': '<ol><li>Policy.</li><li>Weekly report.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s report',
                     'src': '(untagged)      99.00   14.6%'},
            'alternatives': '<ul><li>Workspace per team.</li></ul>',
            'tradeoffs': 'Less freedom when creating compute.',
            'validation': 'Untagged share near zero.',
            'monitoring': 'Untagged cost weekly.',
            'interview': '"Required tags through policies make cost attributable."',
        },
        {
            'id': 'sc-allpurpose',
            'title': 'A scheduled job on the shared cluster',
            'industry': 'Insurance', 'kind': 'Cost',
            'context': 'A nightly job was pointed at a shared interactive cluster during development and never '
                       'moved.',
            'architecture': 'Job on all-purpose compute.',
            'volume': 'Illustrative (lab figures).',
            'problem': 'All-purpose rates for a scheduled workload.',
            'symptoms': '<ul><li>job_id on all-purpose SKU usage.</li></ul>',
            'impact': '341.00 against 93.00 in the lab.',
            'investigation': '<ol><li>Queried usage with job_id and an all-purpose SKU.</li></ol>',
            'root_cause': 'No check on job compute type.',
            'mitigation': 'Moved the job to jobs compute.',
            'solution': 'A weekly query for job usage on all-purpose SKUs and a policy preventing it.',
            'steps': '<ol><li>Move job.</li><li>Weekly check.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Find them',
                     'src': "SELECT usage_metadata.job_id, sum(usage_quantity) AS dbus FROM system.billing.usage\n"
                            "WHERE usage_metadata.job_id IS NOT NULL AND sku_name LIKE '%ALL_PURPOSE%'\n"
                            "GROUP BY 1;"},
            'alternatives': '<ul><li>Serverless jobs.</li></ul>',
            'tradeoffs': 'None.',
            'validation': 'Query returns no rows.',
            'monitoring': 'Weekly.',
            'interview': '"Jobs belong on jobs or serverless compute."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['identity'], 'format': 'Conceptual',
         'q': 'Which identity should a scheduled job run as?', 'hint': 'Automation.',
         'solution': 'A service principal.', 'why': 'Not tied to a person.', 'alternatives': 'Not applicable.',
         'mistakes': 'Running as an employee.', 'interview': 'Service principals for automation.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['secrets'], 'format': 'Multiple choice',
         'q': 'Where should an API token live?', 'options': ['In a secret scope', 'In the notebook',
                                                              'In a table', 'In the job name'],
         'answer': 0, 'hint': 'Secrets.', 'solution': 'In a secret scope.', 'why': 'Kept out of code.',
         'alternatives': 'Not applicable.', 'mistakes': 'Pasting tokens.', 'interview': 'Secret scopes.',
         'related': ['#scenarios']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['billing'], 'format': 'Conceptual',
         'q': 'Which system table records usage?', 'hint': 'Billing schema.', 'solution': 'system.billing.usage.',
         'why': 'Documented.', 'alternatives': 'Not applicable.', 'mistakes': 'Using invoices only.',
         'interview': 'Billing system tables.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['tags'], 'format': 'Conceptual',
         'q': 'How do compute tags reach billing data?', 'hint': 'Column.', 'solution': 'In custom_tags.',
         'why': 'Attribution.', 'alternatives': 'Not applicable.', 'mistakes': 'Untagged compute.',
         'interview': 'custom_tags.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'What does this print with billing.py?', 'hint': 'Corrections.',
         'solution': "from billing import total\n"
                     "p = {'S': 1.0}\n"
                     "r = [{'sku_name': 'S', 'usage_quantity': 20, 'record_type': 'ORIGINAL'},\n"
                     "     {'sku_name': 'S', 'usage_quantity': -20, 'record_type': 'RETRACTION'},\n"
                     "     {'sku_name': 'S', 'usage_quantity': 18, 'record_type': 'RESTATEMENT'}]\n"
                     "print(total(r, p), total(r, p, only_original=True))",
         'output': '18.0 20.0', 'why': 'Add every record.', 'alternatives': 'Not applicable.',
         'mistakes': 'Filtering ORIGINAL.', 'interview': 'Sum all record types.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['storage'], 'format': 'Conceptual',
         'q': 'What is an external location?', 'hint': 'Credential plus path.',
         'solution': 'A Unity Catalog object pairing a storage credential with a cloud path, governed by grants.',
         'why': 'No keys in clusters.', 'alternatives': 'Cluster keys (avoid).', 'mistakes': 'Keys in config.',
         'interview': 'Governed storage access.', 'related': ['#diagrams']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['policies'], 'format': 'Configuration',
         'q': 'What would you put in a compute policy for analysts?', 'hint': 'Defaults.',
         'solution': 'Required team and environment tags, a maximum size, auto-termination and an approved '
                     'runtime.',
         'why': 'Standards as defaults.', 'alternatives': 'Reviews.', 'mistakes': 'No policy.',
         'interview': 'Policies make defaults.', 'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['cost'], 'format': 'Scenario',
         'q': 'A job appears under an all-purpose SKU. What do you do?', 'hint': 'Lab section 3.',
         'solution': 'Move it to jobs or serverless compute and add a weekly check.', 'why': 'Cheaper rate.',
         'alternatives': 'Not applicable.', 'mistakes': 'Ignoring it.', 'interview': 'Jobs off all-purpose.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['redaction'], 'format': 'Scenario',
         'q': 'Is notebook output redaction enough to protect secrets?', 'hint': 'Who runs code.',
         'solution': 'No. Code that can read a secret can transform or send it; control who can run code with '
                     'access to the scope.',
         'why': 'Redaction is a convenience.', 'alternatives': 'Not applicable.', 'mistakes': 'Relying on it.',
         'interview': 'Control access, not output.', 'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['sql'], 'format': 'SQL',
         'q': 'Write a query for DBUs by team tag.', 'hint': 'custom_tags.',
         'solution': "SELECT custom_tags['team'] AS team, sum(usage_quantity) AS dbus FROM system.billing.usage "
                     "GROUP BY 1;",
         'output': 'One row per team value, with NULL for untagged usage.', 'why': 'Attribution.',
         'alternatives': 'Join list_prices for cost.', 'mistakes': 'Excluding corrections.',
         'interview': 'Tags drive charge-back.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['prices'], 'format': 'Technology selection',
         'q': 'Where do prices for a cost report come from?', 'hint': 'Two sources.',
         'solution': 'system.billing.list_prices for list prices, or your contract for negotiated rates.',
         'why': 'Usage is in DBUs.', 'alternatives': 'Not applicable.', 'mistakes': 'Hard-coded prices.',
         'interview': 'List prices or contract.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['identity'], 'format': 'Architecture design',
         'q': 'Design identities for a team of ten engineers and twenty jobs.', 'hint': 'Groups and principals.',
         'solution': 'Engineers in an identity-provider group; one service principal per application or domain '
                     'running its jobs; grants to the group and principals only.',
         'why': 'Least privilege, clear ownership.', 'alternatives': 'Shared user.', 'mistakes': 'Personal '
                                                                                                  'tokens in jobs.',
         'interview': 'Groups and service principals.', 'related': ['lakehouse-databricks/unity-catalog']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['baseline'], 'format': 'Open-ended',
         'q': 'Write a security and cost baseline for a new workspace.', 'hint': 'Architect concepts.',
         'solution': 'SSO and groups, service principals, secrets, Unity Catalog access only, quarterly grant '
                     'review, audit retention; required tags, jobs off all-purpose, auto-termination, weekly cost '
                     'report.',
         'why': 'Defaults decide outcomes.', 'alternatives': 'Ad hoc.', 'mistakes': 'No baseline.',
         'interview': 'Baselines as policies.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['finops'], 'format': 'Scenario',
         'q': 'Monthly cost rose 30%. How do you explain it?', 'hint': 'Group by.',
         'solution': 'Compare usage by SKU, tag and job between months, check for new all-purpose job usage and '
                     'untagged growth, and confirm corrections are included.',
         'why': 'Attribution first.', 'alternatives': 'Not applicable.', 'mistakes': 'Guessing.',
         'interview': 'Break it down.', 'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['tradeoff'], 'format': 'Architecture design',
         'q': 'Where do security and cost controls overlap?', 'hint': 'Policies.',
         'solution': 'Compute policies and service principals: they constrain configurations (size, runtime, '
                     'tags, access) for both risk and spend.',
         'why': 'One mechanism.', 'alternatives': 'Separate processes.', 'mistakes': 'Treating them apart.',
         'interview': 'Policies serve both.', 'related': ['lakehouse-databricks/databricks-compute']},
    ],
    'mistakes': [
        {'title': 'Credentials in code', 'why': 'Copied and leaked.', 'detect': 'Scanner alerts.',
         'instead': 'Secret scopes.', 'caveat': 'None.'},
        {'title': 'Summing ORIGINAL records only', 'why': 'Misses corrections.', 'detect': 'Mismatch with '
                                                                                             'invoice.',
         'instead': 'Sum every record.', 'caveat': 'None.'},
        {'title': 'Optional tags', 'why': 'Unattributable cost.', 'detect': 'Untagged share.',
         'instead': 'Policies.', 'caveat': 'None.'},
        {'title': 'Jobs on all-purpose compute', 'why': 'Higher rate.', 'detect': 'job_id on all-purpose SKUs.',
         'instead': 'Jobs or serverless.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Security and cost choices.',
        'rows': [
            ('Scheduled automation', 'Service principal', 'Not a person.'),
            ('API credentials', 'Secret scope', 'Out of code.'),
            ('Cloud storage access', 'Storage credential and external location', 'Governed.'),
            ('Cost attribution', 'Required tags via policy', 'Every cost has an owner.'),
            ('Scheduled jobs', 'Jobs or serverless compute', 'Lower rate.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Corrections appear as:', 'options': ['RETRACTION and RESTATEMENT', 'Deleted rows',
                                                        'New SKUs', 'Tags'],
             'answer': 0, 'explain': 'record_type.', 'topic': 'Billing'},
            {'q': 'Prices are in:', 'options': ['system.billing.list_prices', 'custom_tags', 'usage_metadata',
                                                'Audit logs'],
             'answer': 0, 'explain': 'Documented table.', 'topic': 'Billing'},
            {'q': 'Jobs should run as:', 'options': ['Service principals', 'Admins', 'Interns', 'Anonymous'],
             'answer': 0, 'explain': 'Automation identity.', 'topic': 'Identity'},
            {'q': 'Compute policies can:', 'options': ['Require tags and limit size', 'Change prices',
                                                       'Grant SELECT', 'Delete tables'],
             'answer': 0, 'explain': 'Policy controls.', 'topic': 'Policies'},
            {'q': 'An external location pairs:', 'options': ['A credential and a path', 'Two tables',
                                                             'A job and a cluster', 'A tag and a price'],
             'answer': 0, 'explain': 'Governed storage.', 'topic': 'Storage'},
            {'q': 'Notebook output redaction is:', 'options': ['A convenience, not a boundary',
                                                               'Full protection', 'Encryption', 'Audit'],
             'answer': 0, 'explain': 'Control access.', 'topic': 'Secrets'},
        ],
        'assignment': '<p>Write a security and cost baseline for a workspace, a compute policy for analysts, and '
                      'extend the billing model with weekly trends per team, with tests.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: baseline 4, model 3, tests 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Service principals for automation.', 'Secrets in scopes.', 'Storage via UC credentials and '
                                                                              'locations.',
                  'Sum every billing record.', 'Tags through policies.', 'Jobs off all-purpose.'],
        'terms': [('DBU', 'Databricks unit of usage.'), ('Service principal', 'Identity for automation.'),
                  ('Secret scope', 'Store for credentials.'), ('External location', 'Credential plus path.'),
                  ('Compute policy', 'Limits on compute creation.'), ('RESTATEMENT', 'Corrected usage record.')],
        'configs': [('custom_tags', '-', 'Attribution'), ('record_type', 'ORIGINAL', 'Corrections'),
                    ('Auto-termination', 'Policy', 'Idle cost'), ('Secret scope ACLs', '-', 'Who reads secrets')],
        'practices': ['Weekly cost report.', 'Quarterly grant review.', 'Required tags.', 'Secret scanning.'],
        'talking': ['Defaults decide outcomes.', 'Every cost has an owner.', 'Control access, not output.'],
    },
    'references': [
        {'title': 'Databricks documentation: Billable usage system table reference',
         'url': 'https://docs.databricks.com/aws/en/admin/system-tables/billing', 'version': 'current',
         'note': 'Columns and record types.'},
        {'title': 'Databricks documentation: Pricing system table reference',
         'url': 'https://docs.databricks.com/aws/en/admin/system-tables/pricing', 'version': 'current',
         'note': 'list_prices.'},
        {'title': 'Databricks documentation: Secret management',
         'url': 'https://docs.databricks.com/aws/en/security/secrets/', 'version': 'current',
         'note': 'Secret scopes and access.'},
        {'title': 'Databricks documentation: Compute policies',
         'url': 'https://docs.databricks.com/aws/en/admin/clusters/policies', 'version': 'current',
         'note': 'Policy definitions.'},
        {'title': 'Databricks documentation: Connect to cloud object storage using Unity Catalog',
         'url': 'https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/', 'version': 'current',
         'note': 'Storage credentials and external locations.'},
    ],
}
