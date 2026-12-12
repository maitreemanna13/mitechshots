"""Chapter: Unity Catalog (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks documentation on Unity Catalog privileges, row filters and column masks, and managed and
external tables; explanations, code, examples and diagrams are original. Databricks is not used by this course's
tests: the lab is a tested model of the documented access rules in tools/course_code/uc_model, and Databricks SQL is
marked illustrative.
"""

CHAPTER = {
    'slug': 'unity-catalog',
    'title': 'Unity Catalog: Governance, Access and Lineage',
    'description': 'Unity Catalog privileges and inheritance, the USE privileges, row filters and column masks, '
                   'managed against external tables, UNDROP and audit.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-12',
    'reviewed': '2026-12-11',
    'versions': 'Databricks documentation as of December 2026. Model tested with Python 3.10.',
    'lab_minutes': 40,
    'prerequisites': ['Databricks Compute and Workspaces (this module).'],
    'objectives': [
        'Describe the Unity Catalog object hierarchy and how privileges are inherited.',
        'Explain why USE CATALOG and USE SCHEMA are needed but do not give access to data.',
        'Design row filters and column masks driven by group membership.',
        'Explain what DROP does to managed and external tables and how UNDROP works.',
        'Use audit and lineage to answer who read what and where data came from.',
    ],
    'why': '<p>Governance mistakes are quiet. A grant at the wrong level exposes every future table in a schema; a '
           'missing USE SCHEMA produces a confusing denial; a dropped managed table takes its files with it. Unity '
           'Catalog has clear rules for all of these, and they are worth knowing exactly.</p>'
           '<p>The lab models the rules on four users and a payments table: who can read it, what a new table '
           'inherits, how a row filter and a card mask change what each person sees, and what happens to files '
           'after DROP and UNDROP.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A tested model of Unity Catalog access rules.', 'A grant design for a domain catalog.',
                 'A row-filter and masking pattern.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Unity Catalog</strong> is Databricks' governance layer: one place for permissions, audit and lineage
across workspaces.</li>
<li><strong>Hierarchy</strong>: metastore, then <em>catalog</em>, then <em>schema</em>, then tables, views, volumes,
functions and models. Names have three parts: <code>catalog.schema.table</code>.</li>
<li><strong>Privileges</strong> are granted to users, groups or service principals, preferably groups.</li>
<li><strong>Inheritance</strong>: a privilege granted on a catalog or schema applies to the objects inside it, now
and in future.</li>
</ul>''',
        'intermediate': '''
<p><strong>Reading a table needs three things</strong>: <code>USE CATALOG</code> on the catalog,
<code>USE SCHEMA</code> on the schema and <code>SELECT</code> on the table (directly or inherited). The USE
privileges let a principal reach objects but do not give access to data. In the lab, <code>dev</code> has SELECT on
the payments table but is denied with "missing USE CATALOG on prod, USE SCHEMA on prod.finance".</p>
<p><strong>Grant level matters.</strong> Analysts were granted SELECT on the schema, so they could read a new
<code>refunds</code> table straight away. The fraud team was granted SELECT on one table, so it was denied on
refunds. Schema-level grants are convenient and broad; table-level grants are precise and need upkeep.</p>
<p><strong>Row filters and column masks</strong> are SQL functions attached to a table and evaluated at query time.
In the lab a filter shows EU analysts EU rows and US analysts US rows, and a mask shows the fraud team full card
numbers and everyone else the last four digits. One table, three views of it, no copies.</p>''',
        'advanced': '''
<p><strong>Managed and external tables.</strong> Unity Catalog manages the storage of managed tables. Dropping one
makes it recoverable with <code>UNDROP</code> for 7 days by default; after that its files are purged
asynchronously. Dropping an external table removes only the metadata and leaves the files where they are. In the
lab, a managed table dropped on day 10 survives the purge on day 15 and is removed on day 18, after which UNDROP
fails.</p>
<p><strong>Managed tables are the default choice</strong>: they get UNDROP and are eligible for predictive
optimisation. External tables suit data that other systems also write or that must live at a fixed path.</p>
<p><strong>Audit and lineage.</strong> Access is recorded in audit system tables, and Unity Catalog captures
table- and column-level lineage from queries and jobs, so you can answer "who read the card column last month" and
"which dashboards depend on this table" without guesswork.</p>''',
        'architect': '''
<p><strong>A grant design that scales</strong>: catalogs per environment or domain (<code>prod</code>,
<code>dev</code>, or <code>finance</code>, <code>marketing</code>), schemas per layer or product; privileges granted
only to groups from the identity provider; schema-level SELECT for consumer groups of a whole data product;
table-level grants for sensitive exceptions; and ownership held by groups or service principals, not people.</p>
<p><strong>Sensitive data</strong>: prefer row filters and masks on the source table to copies with columns removed,
so there is one table to govern; put the policy logic in shared functions; and test the policies with the same
discipline as pipeline code (the lab's assertions are an example). When the same rule must cover many tables,
Databricks recommends ABAC policies, which attach at catalog or schema level and apply through governed tags,
instead of setting filters table by table.</p>
<p><strong>Review regularly</strong>: query grants and audit logs to find unused or overly broad privileges.</p>''',
    },
    'diagrams': [
        {
            'id': 'hierarchy',
            'title': 'The object hierarchy and inherited grants',
            'caption': 'SELECT on prod.finance covers payments and any table created there later.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="hi-t hi-d" class="dg">
<title id="hi-t">Unity Catalog hierarchy</title>
<desc id="hi-d">A metastore contains catalog prod, which contains schema finance, which contains tables payments and refunds. A SELECT grant on the schema is inherited by both tables. USE CATALOG and USE SCHEMA are needed to reach them.</desc>
<g class="dg-box"><rect x="10" y="20" width="140" height="44" rx="4"/><rect x="180" y="20" width="140" height="44" rx="4"/></g>
<rect class="dg-acc" x="350" y="20" width="140" height="44" rx="4"/>
<g class="dg-box"><rect x="350" y="110" width="130" height="40" rx="4"/><rect x="500" y="110" width="130" height="40" rx="4"/></g>
<g class="dg-txt"><text x="22" y="47">metastore</text><text x="192" y="47">catalog prod</text><text x="362" y="47">schema finance</text>
<text x="362" y="135">payments</text><text x="512" y="135">refunds (new)</text></g>
<g class="dg-mut"><text x="192" y="84">USE CATALOG</text><text x="362" y="84">USE SCHEMA, SELECT</text>
<text x="350" y="178">SELECT inherited by both tables</text></g>
<g class="dg-line"><line x1="150" y1="42" x2="180" y2="42"/><line x1="320" y1="42" x2="350" y2="42"/><line x1="415" y1="64" x2="415" y2="110"/><line x1="470" y1="64" x2="560" y2="110"/></g>
</svg>''',
        },
        {
            'id': 'policies',
            'title': 'One table, three views',
            'caption': 'From the lab: a region row filter and a card mask evaluated per user at query time.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="po-t po-d" class="dg">
<title id="po-t">Row filter and column mask results</title>
<desc id="po-d">The payments table has three rows. Ana, an EU analyst, sees two EU rows with masked cards. Ben, a US analyst, sees one US row with a masked card. Cara, in the fraud team, sees all three rows with full card numbers.</desc>
<rect class="dg-box" x="10" y="55" width="150" height="60" rx="4"/>
<g class="dg-txt"><text x="22" y="80">payments</text></g><g class="dg-mut"><text x="22" y="100">3 rows, full cards</text></g>
<g class="dg-acc"><rect x="230" y="10" width="400" height="40" rx="3"/><rect x="230" y="65" width="400" height="40" rx="3"/></g>
<rect class="dg-warn" x="230" y="120" width="400" height="40" rx="3"/>
<g class="dg-txt"><text x="242" y="35">ana (eu_staff): 2 EU rows, ****1111</text>
<text x="242" y="90">ben (us_staff): 1 US row, ****0004</text>
<text x="242" y="145">cara (fraud_team): 3 rows, full numbers</text></g>
<g class="dg-line"><line x1="160" y1="85" x2="230" y2="30"/><line x1="160" y1="85" x2="230" y2="85"/><line x1="160" y1="85" x2="230" y2="140"/></g>
</svg>''',
        },
        {
            'id': 'drop',
            'title': 'DROP, UNDROP and purge for a managed table',
            'caption': 'From the lab: dropped on day 10, still recoverable on day 15, purged by day 18.',
            'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="dr-t dr-d" class="dg">
<title id="dr-t">Managed table drop timeline</title>
<desc id="dr-d">A timeline from day 10 to day 18. The table is dropped on day 10. Until day 17 it can be restored with UNDROP. On day 18 the purge has removed its files and UNDROP fails. An external table drop leaves the files in place.</desc>
<line class="dg-line" x1="20" y1="60" x2="620" y2="60"/>
<rect class="dg-acc" x="60" y="40" width="420" height="40" rx="3"/>
<rect class="dg-warn" x="490" y="40" width="130" height="40" rx="3"/>
<g class="dg-txt"><text x="72" y="65">day 10 DROP: UNDROP possible (7 days)</text><text x="500" y="65">day 18 purged</text></g>
<g class="dg-mut"><text x="20" y="110">External table: DROP removes metadata only; files stay at their location.</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Predict who can read what under Unity Catalog rules, then check against a tested model.',
        'setup': '<p>Python 3.10 or later. No Databricks account needed. '
                 'Part 2 also needs Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>build()</code> in <code>uc_lab.py</code>: four users, their groups and the '
            'grants.',
            '<strong>Predict</strong> who can read payments, who can read the new refunds table, and what each '
            'user sees after the row filter and mask.',
            '<strong>Run</strong> <code>python uc_lab.py</code> and compare.',
            '<strong>Change</strong> the fraud team\'s grant to the schema and run again: what changes in section '
            '2?',
            '<strong>Run</strong> <code>python -m unittest test_catalog.py</code>.',
            '<strong>Part 2, publish a governed product</strong>: run <code>python governed_lab.py</code>. A release check finds an email column before access is granted, keys are pseudonymised, and an erasure request is applied to every layer. Add a phone column and make the check catch it.',
        ],
        'code': [
            {'title': 'catalog.py', 'lang': 'python', 'status': 'tested', 'file': 'uc_model/catalog.py'},
            {'title': 'uc_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'uc_model/uc_lab.py',
             'output': 'uc_model/uc_lab'},
            {'title': 'test_catalog.py', 'lang': 'python', 'status': 'tested', 'file': 'uc_model/test_catalog.py'},
            {'title': 'Part 2, governed_lab.py: publish a governed data product', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/governed_lab.py',
             'output': 'lakehouse_pipeline/governed_lab'},
            {'title': 'The same policies in Databricks SQL', 'lang': 'sql', 'status': 'illustrative',
             'src': '''GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA ON SCHEMA prod.finance TO `analysts`;
GRANT SELECT ON SCHEMA prod.finance TO `analysts`;

CREATE FUNCTION prod.finance.region_filter(region STRING)
RETURN is_account_group_member('fraud_team')
    OR is_account_group_member(lower(region) || '_staff');
ALTER TABLE prod.finance.payments SET ROW FILTER prod.finance.region_filter ON (region);

CREATE FUNCTION prod.finance.card_mask(card STRING)
RETURN CASE WHEN is_account_group_member('fraud_team') THEN card
            ELSE concat(repeat('*', length(card) - 4), right(card, 4)) END;
ALTER TABLE prod.finance.payments ALTER COLUMN card SET MASK prod.finance.card_mask;'''},
        ],
        'verify': '''<ul>
<li>dev is denied for missing USE CATALOG and USE SCHEMA despite having SELECT.</li>
<li>ana reads the new refunds table (schema grant); cara is denied (table grant).</li>
<li>After the policies: ana 2 rows, ben 1 row, both masked; cara 3 rows unmasked.</li>
<li>External drop keeps files; managed drop is undone on day 3; purge removes it by day 18.</li>
<li>Audit: 9 attempts, 7 allowed, 2 denied.</li>
<li>Part 2: the check reports contact until it is masked; after the erasure 2 customers remain, and time travel still shows the old row until VACUUM.</li>
</ul>''',
        'extend': '''<ul>
<li>Add ownership to the model: owners can grant privileges on their objects.</li>
<li>Write a report from <code>m.grants</code> listing every principal that can read the card column unmasked.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-future-tables',
            'title': 'A sensitive table nobody meant to share',
            'industry': 'Healthcare', 'kind': 'Security incident',
            'context': 'A schema of reporting tables was shared with a wide analyst group.',
            'architecture': 'SELECT granted on the schema.',
            'volume': 'Illustrative.',
            'problem': 'A new table with patient identifiers was created in the same schema.',
            'symptoms': '<ul><li>Audit showed analysts querying it within a day.</li></ul>',
            'impact': 'Unintended access to sensitive data.',
            'investigation': '<ol><li>Checked grants: schema-level SELECT inherited.</li></ol>',
            'root_cause': 'Schema-level grants apply to future tables; the new table landed in a shared schema.',
            'mitigation': 'Moved the table to a restricted schema.',
            'solution': 'Separate schemas by sensitivity, masks on identifier columns, and a review step for new '
                        'tables in shared schemas.',
            'steps': '<ol><li>Restricted schema.</li><li>Masks.</li><li>Creation review.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s inheritance trace',
                     'src': 'ana  : 1 rows [(9, \'US\', \'4000000000000002\')]   # schema grant covers new table'},
            'alternatives': '<ul><li>Table-level grants only.</li></ul>',
            'tradeoffs': 'More schemas.',
            'validation': 'Audit shows no unexpected readers.',
            'monitoring': 'New tables in shared schemas.',
            'interview': '"Schema grants include tomorrow\'s tables; design schemas by sensitivity."',
        },
        {
            'id': 'sc-use-schema',
            'title': 'Granted SELECT but still denied',
            'industry': 'Retail', 'kind': 'Support',
            'context': 'An engineer was granted SELECT on one table and could not query it.',
            'architecture': 'Table-level grant only.',
            'volume': 'Illustrative.',
            'problem': 'Permission denied.',
            'symptoms': '<ul><li>Error naming USE CATALOG or USE SCHEMA.</li></ul>',
            'impact': 'Delays and support tickets.',
            'investigation': '<ol><li>Checked grants on the parents.</li></ol>',
            'root_cause': 'Reading needs USE CATALOG and USE SCHEMA as well as SELECT.',
            'mitigation': 'Granted USE privileges.',
            'solution': 'Grant templates that always pair USE privileges with data privileges, to groups.',
            'steps': '<ol><li>Template.</li><li>Groups.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s denial',
                     'src': 'dev   [\'engineers\']: denied (missing USE CATALOG on prod, USE SCHEMA on '
                            'prod.finance)'},
            'alternatives': '<ul><li>Not applicable.</li></ul>',
            'tradeoffs': 'None.',
            'validation': 'No repeat tickets.',
            'monitoring': 'Denied attempts in audit.',
            'interview': '"Three privileges to read: USE CATALOG, USE SCHEMA, SELECT."',
        },
        {
            'id': 'sc-drop',
            'title': 'The table dropped on a Friday',
            'industry': 'Logistics', 'kind': 'Recovery',
            'context': 'A clean-up script dropped a managed table by mistake.',
            'architecture': 'Managed tables in Unity Catalog.',
            'volume': 'Illustrative.',
            'problem': 'A production table disappeared.',
            'symptoms': '<ul><li>Table not found errors in Monday\'s jobs.</li></ul>',
            'impact': 'Jobs failed until recovery.',
            'investigation': '<ol><li>Audit showed the DROP.</li><li>Checked the recovery window.</li></ol>',
            'root_cause': 'An over-broad clean-up script with owner privileges.',
            'mitigation': 'UNDROP within the window.',
            'solution': 'UNDROP, then restricted the script\'s privileges and added a dry-run mode.',
            'steps': '<ol><li>UNDROP.</li><li>Least privilege.</li><li>Dry run.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Recover',
                     'src': 'SHOW TABLES DROPPED IN prod.ops;\nUNDROP TABLE prod.ops.shipments;'},
            'alternatives': '<ul><li>Restore from a copy.</li></ul>',
            'tradeoffs': 'None.',
            'validation': 'Jobs green.',
            'monitoring': 'DROP events in audit.',
            'interview': '"Managed tables can be undropped for 7 days by default; external drops keep files."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['hierarchy'], 'format': 'Conceptual',
         'q': 'What are the three parts of a Unity Catalog table name?',
         'hint': 'Hierarchy.', 'solution': 'catalog.schema.table.', 'why': 'Namespace.',
         'alternatives': 'Not applicable.', 'mistakes': 'Two-part names.', 'interview': 'Three levels.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['use'], 'format': 'Multiple choice',
         'q': 'Which privileges are needed to read a table?',
         'options': ['SELECT only', 'USE CATALOG, USE SCHEMA and SELECT', 'USE SCHEMA only', 'MODIFY'],
         'answer': 1, 'hint': 'Lab section 1.', 'solution': 'USE CATALOG, USE SCHEMA and SELECT.',
         'why': 'USE privileges reach; SELECT reads.', 'alternatives': 'Not applicable.',
         'mistakes': 'SELECT alone.', 'interview': 'Three privileges.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['inheritance'], 'format': 'Conceptual',
         'q': 'Does SELECT on a schema cover tables created later?',
         'hint': 'Inheritance.', 'solution': 'Yes.', 'why': 'Privileges are inherited.',
         'alternatives': 'Table grants.', 'mistakes': 'Assuming only existing tables.',
         'interview': 'Future tables too.', 'related': ['#scenarios']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['drop'], 'format': 'Conceptual',
         'q': 'What happens to the files when an external table is dropped?',
         'hint': 'Lab section 4.', 'solution': 'They stay; only metadata is removed.', 'why': 'Storage not managed.',
         'alternatives': 'Managed tables.', 'mistakes': 'Expecting deletion.', 'interview': 'Metadata only.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'With catalog.py, what does this print?',
         'hint': 'Scopes.',
         'solution': "from catalog import Metastore\nm = Metastore(); m.add_user('u', 'g'); "
                     "m.grant('SELECT', 'c.s', 'g')\nprint(m.has('u', 'SELECT', 'c.s.t'), "
                     "m.has('u', 'SELECT', 'c.x.t'))",
         'output': 'True False', 'why': 'Inherited only within c.s.', 'alternatives': 'Catalog-level grant.',
         'mistakes': 'Thinking grants spread sideways.', 'interview': 'Down the tree only.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['policies'], 'format': 'Conceptual',
         'q': 'When are row filters and column masks applied?',
         'hint': 'Query time.', 'solution': 'At query time, per user, as SQL functions attached to the table.',
         'why': 'One table, many views.', 'alternatives': 'Copies per audience.', 'mistakes': 'Copies.',
         'interview': 'Policy at read time.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['undrop'], 'format': 'Scenario',
         'q': 'A managed table was dropped 5 days ago. Can you recover it?',
         'hint': 'Default window.', 'solution': 'Yes, with UNDROP, if the default 7-day window applies.',
         'why': 'Recovery window.', 'alternatives': 'Backups.', 'mistakes': 'Waiting.',
         'interview': '7 days by default.', 'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['groups'], 'format': 'Configuration',
         'q': 'Why grant to groups rather than users?',
         'hint': 'Joiners and leavers.', 'solution': 'Access follows group membership from the identity provider, '
                                                     'so joiners and leavers need no grant changes and reviews are '
                                                     'simpler.',
         'why': 'Manageable.', 'alternatives': 'User grants.', 'mistakes': 'Per-user grants.',
         'interview': 'Groups always.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design catalogs and schemas for three domains and two environments.',
         'hint': 'Architect concepts.', 'solution': 'Catalogs per environment or per domain-environment pair; schemas '
                                                    'per layer or product; group-only grants; sensitive tables in '
                                                    'restricted schemas with masks.',
         'why': 'Clear boundaries.', 'alternatives': 'One catalog.', 'mistakes': 'Mixed sensitivity schemas.',
         'interview': 'Boundaries by sensitivity.', 'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['masks'], 'format': 'SQL',
         'q': 'Write a mask showing the last four digits except for the fraud team.',
         'hint': 'is_account_group_member.',
         'solution': "CREATE FUNCTION card_mask(card STRING) RETURN CASE WHEN is_account_group_member('fraud_team') "
                     "THEN card ELSE concat(repeat('*', length(card) - 4), right(card, 4)) END;",
         'output': 'For a member of another group, 4111111111111111 is returned as ************1111.',
         'why': 'Group-driven policy.', 'alternatives': 'Views.', 'mistakes': 'Hard-coded users.',
         'interview': 'Policy functions.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['managed'], 'format': 'Technology selection',
         'q': 'Managed or external for a new silver table only Databricks writes?',
         'hint': 'Features.', 'solution': 'Managed: UNDROP, predictive optimisation and simpler storage '
                                          'management.',
         'why': 'Defaults that help.', 'alternatives': 'External for shared paths.',
         'mistakes': 'External by habit.', 'interview': 'Managed by default.',
         'related': ['lakehouse-databricks/lakehouse-ops-monitoring']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['audit'], 'format': 'Scenario',
         'q': 'How do you find who read a sensitive table last month?',
         'hint': 'System tables.', 'solution': 'Query the audit system table for access events on that table, '
                                               'filtered by date.',
         'why': 'Recorded centrally.', 'alternatives': 'Not applicable.', 'mistakes': 'Asking around.',
         'interview': 'Audit tables.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['review'], 'format': 'Open-ended',
         'q': 'Design a quarterly access review.',
         'hint': 'Grants and audit.', 'solution': 'List grants by principal and securable; join with audit to find '
                                                  'unused privileges; flag schema-level grants on sensitive schemas; '
                                                  'remove or justify each.',
         'why': 'Least privilege over time.', 'alternatives': 'Ad hoc.', 'mistakes': 'Never revoking.',
         'interview': 'Use plus grants.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['policies'], 'format': 'Debugging',
         'q': 'An EU analyst sees no rows after a row filter was added. What do you check?',
         'hint': 'Group names.', 'solution': 'The filter\'s logic against the user\'s actual groups (for example a '
                                             'group named differently from the filter\'s expectation) and whether '
                                             'the region values match the case the filter uses.',
         'why': 'Filters fail closed.', 'alternatives': 'Not applicable.', 'mistakes': 'Removing the filter.',
         'interview': 'Test policies like code.', 'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['lineage'], 'format': 'Architecture design',
         'q': 'How would you use lineage before changing a column?',
         'hint': 'Downstream.', 'solution': 'Find downstream tables, views, jobs and dashboards that use the column; '
                                           'notify owners; change with a deprecation period.',
         'why': 'Impact known up front.', 'alternatives': 'Change and see.', 'mistakes': 'Breaking dashboards.',
         'interview': 'Lineage before change.', 'related': ['lakehouse-databricks/schema-evolution-cdf']},
    ],
    'mistakes': [
        {'title': 'Schema grants on mixed-sensitivity schemas', 'why': 'Future tables inherit.',
         'detect': 'Unexpected readers.', 'instead': 'Schemas by sensitivity.', 'caveat': 'None.'},
        {'title': 'Forgetting USE privileges', 'why': 'SELECT alone is denied.', 'detect': 'Denials.',
         'instead': 'Grant templates.', 'caveat': 'None.'},
        {'title': 'Granting to individuals', 'why': 'Unmanageable.', 'detect': 'Many user grants.',
         'instead': 'Groups.', 'caveat': 'None.'},
        {'title': 'Copies instead of masks', 'why': 'Many tables to govern.', 'detect': 'Duplicated tables.',
         'instead': 'Row filters and masks.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Governance choices.',
        'rows': [
            ('Consumers of a whole data product', 'Schema-level SELECT', 'Future tables included.'),
            ('Sensitive single table', 'Table-level grant', 'Precise.'),
            ('Per-region visibility', 'Row filter', 'One table.'),
            ('Card or ID columns', 'Column mask', 'One table.'),
            ('Only Databricks writes', 'Managed table', 'UNDROP and optimisation.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'USE SCHEMA gives access to data:', 'options': ['No', 'Yes', 'Only views', 'Only managed tables'],
             'answer': 0, 'explain': 'It lets you reach objects.', 'topic': 'Privileges'},
            {'q': 'A schema-level SELECT applies to:', 'options': ['Current and future tables', 'Current only',
                                                                   'None', 'Views only'],
             'answer': 0, 'explain': 'Inheritance.', 'topic': 'Inheritance'},
            {'q': 'Dropping an external table:', 'options': ['Keeps files', 'Deletes files', 'Moves files',
                                                             'Locks files'],
             'answer': 0, 'explain': 'Metadata only.', 'topic': 'Lifecycle'},
            {'q': 'Default UNDROP window:', 'options': ['7 days', '1 day', '30 days', 'None'],
             'answer': 0, 'explain': 'Documented default.', 'topic': 'Lifecycle'},
            {'q': 'Column masks are applied:', 'options': ['At query time', 'At write time', 'Nightly', 'Never'],
             'answer': 0, 'explain': 'Policy functions.', 'topic': 'Policies'},
            {'q': 'Grants should go to:', 'options': ['Groups', 'Individuals', 'Notebooks', 'Clusters'],
             'answer': 0, 'explain': 'Manageable.', 'topic': 'Design'},
        ],
        'assignment': '<p>Design catalogs, schemas, groups and grants for a finance and a marketing domain, with one '
                      'sensitive table using a filter and a mask; extend the model with ownership and check your '
                      'design with tests.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: design 4, model 3, tests 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['catalog.schema.table.', 'Read = USE CATALOG + USE SCHEMA + SELECT.',
                  'Grants inherit down, including future objects.', 'Filters and masks at query time.',
                  'Managed DROP: UNDROP for 7 days by default.', 'External DROP: files stay.'],
        'terms': [('Securable', 'An object privileges apply to.'), ('Principal', 'User, group or service '
                                                                                  'principal.'),
                  ('Row filter', 'Function deciding visible rows.'), ('Column mask', 'Function transforming a '
                                                                                     'column.'),
                  ('UNDROP', 'Restore a dropped managed table.'), ('Lineage', 'Captured data flow.')],
        'configs': [('GRANT ... ON SCHEMA', '-', 'Broad grant'), ('SET ROW FILTER', '-', 'Row policy'),
                    ('SET MASK', '-', 'Column policy'), ('UNDROP TABLE', '7-day window', 'Recovery')],
        'practices': ['Groups only.', 'Schemas by sensitivity.', 'Masks over copies.', 'Quarterly reviews.'],
        'talking': ['Three privileges to read.', 'Schema grants include future tables.',
                    'Managed tables by default.'],
    },
    'references': [
        {'title': 'Databricks documentation: Unity Catalog privileges and securable objects',
         'url': 'https://docs.databricks.com/en/data-governance/unity-catalog/manage-privileges/privileges.html',
         'version': 'current', 'note': 'Inheritance and the USE privileges.'},
        {'title': 'Databricks documentation: Row filters and column masks',
         'url': 'https://docs.databricks.com/en/tables/row-and-column-filters.html', 'version': 'current',
         'note': 'Policy functions and syntax.'},
        {'title': 'Databricks documentation: UNDROP TABLE',
         'url': 'https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-ddl-undrop-table.html',
         'version': 'current', 'note': 'Recovery window for managed tables.'},
    ],
}
