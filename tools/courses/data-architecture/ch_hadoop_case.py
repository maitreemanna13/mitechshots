"""Chapter: Case study, from Hadoop to a cloud lakehouse (Module 4).

A composite, fictional organisation; its figures are planning assumptions and are labelled as such. Original
explanations, examples and diagrams. Tested code: tools/course_code/hadoop_migration (delta-spark 3.2.0).
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'hadoop-lakehouse-case-study',
    'title': 'Case Study: From Hadoop to a Cloud Lakehouse',
    'description': 'Plan and prove a Hadoop migration: inventory, waves, data copy, CONVERT or CTAS, reconciliation, dual '
                   'running, cut-over and rollback.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'PySpark 3.5.0, Delta Lake 3.2.0, Python 3.10.',
    'lab_minutes': 60,
    'prerequisites': ['The earlier chapters of this module.'],
    'objectives': [
        'Turn a Hadoop estate into an inventory that decides what moves, changes or stops.',
        'Order a migration in waves by dependency, value and risk.',
        'Choose between copying tables and converting them in place.',
        'Prove a migrated table is correct with counts, sums and checksums per partition.',
        'Plan dual running, cut-over and rollback with exit criteria.',
    ],
    'why': '<p>Moving the files is the easy part of a Hadoop migration. The hard parts are knowing what is still used, keeping two '
           'systems consistent for weeks, and persuading the business that the new numbers are right. Projects fail at the '
           'evidence, not at the copy.</p>'
           '<p>This case study follows a fictional insurer, Northfield, from inventory to switch-off. The lab does the technical '
           'core on a small table: two ways to reach Delta, reconciliation per partition, a load that silently lost rows, and a '
           'dual-write day. The organisation and its planning figures are invented for teaching.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Engineering Manager'],
    'outcomes': ['A migration plan template with waves and exit criteria.', 'A reusable reconciliation job.',
                 'A cut-over and rollback runbook.'],
    'concepts': {
        'simple': ul(
            '<strong>What maps to what</strong>: HDFS to object storage; Hive tables to Delta or Iceberg tables; Hive metastore to a '
            'governed catalogue; YARN queues to separate job clusters; Oozie to a workflow tool; Ranger policies to catalogue '
            'grants.',
            '<strong>Lift and shift</strong> moves jobs as they are. <strong>Re-platform</strong> changes storage and engine but keeps '
            'the logic. <strong>Redesign</strong> changes the logic too.',
            '<strong>Reconciliation</strong> compares old and new results and records the evidence.',
            '<strong>Dual running</strong> keeps both systems loading the same data until the new one is trusted.'),
        'intermediate': '''
<p><strong>Northfield's starting point (assumed).</strong> 1,400 Hive tables, 620 Oozie jobs, one shared cluster, and nobody who
knows all of it. Query and audit logs for 90 days show that about a third of the tables are never read. Those are archived, not
migrated. This is the cheapest saving in the project.</p>
<p><strong>Copy or convert?</strong> <code>CREATE TABLE ... AS SELECT</code> writes new files: you can fix file sizes, types and
partitioning on the way. <code>CONVERT TO DELTA</code> keeps the Parquet files and adds a log: quick, but you inherit their
layout. In the lab both match the source in every partition.</p>
<p><strong>A trap the lab hit.</strong> The folder names <code>dt=2026-03-01</code> look like text, but Spark reads the partition
column as a DATE. Converting with <code>dt STRING</code> gives a table whose keys never equal the original's. Compare schemas,
partition columns included, before comparing data.</p>''',
        'advanced': '''
<p><strong>Evidence in three levels.</strong> Row counts catch missing loads. Sums catch wrong values. A checksum over every row
catches a changed value that leaves both alone. The lab computes all three per partition, so a mismatch points to a day: the
broken load shows 1,000 rows against 998 for 2 March, and nothing else.</p>
<p><strong>Make checksums comparable.</strong> Cast every column to one agreed text form first. Decimal scale, timestamp zone, trailing
spaces and NULL handling differ between engines. <code>concat_ws</code> skips NULLs, so <code>('a', NULL, 'b')</code> and
<code>('a', 'b')</code> give the same text: wrap columns in <code>coalesce</code> with a marker when they can be NULL.</p>
<p><strong>Differences that are not errors.</strong> Hive and Spark round, cast and sort NULLs differently. Agree a list of accepted
differences with the data owner, in writing, or every run will restart the argument.</p>''',
        'architect': '''
<p><strong>Waves.</strong> Wave 0 builds the platform: network, identities, catalogue, deployment, monitoring and the
reconciliation job. Wave 1 moves one useful domain from source to report. Later waves follow dependencies. Regulatory and
finance data go late, after the method is proven, and never at quarter end.</p>
<p><strong>Direction of sync.</strong> During migration one system must own each table. Others read a copy. Writing the same table
from both sides is how numbers start to differ with no one able to say which is right.</p>
<p><strong>The business case.</strong> Savings arrive when the old cluster is switched off, not when tables are copied. Plan for a
period of paying twice, and make switch-off a milestone with an owner. Include retraining, and the cost controls from the
earlier chapter, because a cloud bill has no natural ceiling.</p>''',
    },
    'diagrams': [
        {'id': 'mapping', 'title': 'From Hadoop parts to lakehouse parts',
         'caption': 'Every component needs an answer, not only the storage.',
         'svg': '''<svg viewBox="0 0 640 250" role="img" aria-labelledby="mp-t mp-d" class="dg">
<title id="mp-t">Component mapping</title>
<desc id="mp-d">HDFS to object storage. Hive tables to Delta or Iceberg tables. Hive metastore and Ranger to a governed catalogue. YARN to job clusters. Oozie to a workflow service.</desc>
<g class="dg-box"><rect x="10" y="10" width="240" height="36" rx="3"/><rect x="10" y="56" width="240" height="36" rx="3"/><rect x="10" y="102" width="240" height="36" rx="3"/><rect x="10" y="148" width="240" height="36" rx="3"/><rect x="10" y="194" width="240" height="36" rx="3"/></g>
<g class="dg-acc"><rect x="350" y="10" width="280" height="36" rx="3"/><rect x="350" y="56" width="280" height="36" rx="3"/><rect x="350" y="102" width="280" height="36" rx="3"/><rect x="350" y="148" width="280" height="36" rx="3"/><rect x="350" y="194" width="280" height="36" rx="3"/></g>
<g class="dg-txt"><text x="20" y="33">HDFS</text><text x="20" y="79">Hive tables</text><text x="20" y="125">metastore and Ranger</text><text x="20" y="171">YARN queues</text><text x="20" y="217">Oozie</text>
<text x="360" y="33">object storage</text><text x="360" y="79">Delta or Iceberg tables</text><text x="360" y="125">catalogue with grants</text><text x="360" y="171">a cluster per job</text><text x="360" y="217">workflow service</text></g>
<g class="dg-line"><line x1="250" y1="28" x2="350" y2="28"/><line x1="250" y1="74" x2="350" y2="74"/><line x1="250" y1="120" x2="350" y2="120"/><line x1="250" y1="166" x2="350" y2="166"/><line x1="250" y1="212" x2="350" y2="212"/></g></svg>'''},
        {'id': 'phases', 'title': 'One table\'s path to cut-over',
         'caption': 'Each arrow has an exit criterion. The old table stays readable until the last one.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="pc-t pc-d" class="dg">
<title id="pc-t">Phases of a table migration</title>
<desc id="pc-d">Copy history, reconcile, dual run, cut over, and switch off. A mismatch sends the table back to copy.</desc>
<g class="dg-box"><rect x="10" y="25" width="110" height="60" rx="4"/><rect x="138" y="25" width="110" height="60" rx="4"/></g><g class="dg-acc"><rect x="266" y="25" width="110" height="60" rx="4"/><rect x="394" y="25" width="110" height="60" rx="4"/></g><rect class="dg-warn" x="522" y="25" width="108" height="60" rx="4"/>
<g class="dg-txt"><text x="20" y="50">1. copy</text><text x="148" y="50">2. reconcile</text><text x="276" y="50">3. dual run</text><text x="404" y="50">4. cut over</text><text x="532" y="50">5. turn off</text></g>
<g class="dg-mut"><text x="20" y="71">history</text><text x="148" y="71">per partition</text><text x="276" y="71">n clean days</text><text x="404" y="71">move readers</text><text x="532" y="71">after a wait</text></g>
<g class="dg-line"><line x1="120" y1="55" x2="138" y2="55"/><line x1="248" y1="55" x2="266" y2="55"/><line x1="376" y1="55" x2="394" y2="55"/><line x1="504" y1="55" x2="522" y2="55"/></g></svg>'''},
        {'id': 'evidence', 'title': 'What each check can see',
         'caption': 'Run all three per partition; the cost is one scan.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ev-t ev-d" class="dg">
<title id="ev-t">Strength of checks</title>
<desc id="ev-d">Count catches missing and extra rows. Sum catches changed amounts. Checksum catches any changed value, such as an account number.</desc>
<g class="dg-box"><rect x="10" y="10" width="620" height="42" rx="3"/><rect x="10" y="62" width="620" height="42" rx="3"/></g><rect class="dg-acc" x="10" y="114" width="620" height="42" rx="3"/>
<g class="dg-txt"><text x="22" y="36">count(*)</text><text x="22" y="88">sum(amount)</text><text x="22" y="140">sum(crc32(row))</text></g>
<g class="dg-mut"><text x="190" y="36">missing or extra rows</text><text x="190" y="88">also amounts that changed</text><text x="190" y="140">also any other column, such as the account</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Migrate a Hive-style table, prove it is correct, catch a bad load and decide on cut-over.',
        'setup': '<p>Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>. A local folder stands in for the '
                 'HDFS export.</p>',
        'steps': [
            '<strong>Run</strong> <code>python migrate_lab.py</code>.',
            '<strong>Read</strong> <code>profile</code> and <code>compare</code>: count, sum and checksum per partition.',
            '<strong>Break it quietly</strong>: change one account in the copy with an UPDATE. Which of the three checks notices?',
            '<strong>Change</strong> the CONVERT statement to <code>dt STRING</code> and explain the failure.',
            '<strong>Write</strong> the evidence to a Delta table: table, partition, old and new values, result, run time.',
            '<strong>Draft</strong> the cut-over runbook from the template.',
        ],
        'code': [
            tested('migrate_lab.py', 'hadoop_migration/migrate_lab.py', 'hadoop_migration/migrate_lab'),
            snippet('Copy from HDFS to object storage', '''# first pass, then repeat with -update to copy only what changed
hadoop distcp hdfs://namenode/warehouse/payments s3a://northfield-raw/hive/payments
hadoop distcp -update hdfs://namenode/warehouse/payments s3a://northfield-raw/hive/payments''', 'bash', 'untested'),
            snippet('Cut-over runbook template', '''# Cut-over: <table or domain>      Owner: <name>      Date: <date>
## Go only if
- [ ] reconciliation clean for <n> consecutive days, evidence linked
- [ ] every reader listed and tested against the new table
- [ ] monitoring and on-call in place for the new job
## Steps
1. Stop the old job. 2. Final sync and reconcile. 3. Repoint readers. 4. Make the old table read-only.
## Roll back if <condition>, decided by <name>, before <time>
1. Repoint readers to the old table. 2. Restart the old job. 3. Replay the days since step 1.
## Switch off the old table on <date>, after <n> clean days''', 'markdown'),
        ],
        'verify': ul('Both the copy and the converted table report no differing partitions.',
                     'The broken load is reported for 2026-03-02 only: 1,000 rows against 998.',
                     'After the dual-write day the two systems agree and the lab prints that it is ready to cut over.'),
        'extend': ul('Make the checksum safe for NULLs and prove it with a test row.',
                     'Run the reconciliation for a list of tables and stop at the first failure per table.'),
    },
    'scenarios': [
        {'id': 'sc-unused', 'title': 'Migrating tables that nobody read', 'industry': 'Insurance', 'kind': 'Planning',
         'context': 'The first plan copied every Hive table.', 'architecture': 'Shared Hadoop cluster.',
         'volume': 'Planning assumption: 1,400 tables.', 'problem': 'The estimate was twice the budget.',
         'symptoms': ul('No owner for many tables.'), 'impact': 'The project nearly stopped.',
         'investigation': ol('Joined the table list with 90 days of query and audit logs.', 'Asked owners about year-end use.'),
         'root_cause': 'Scope was set by storage, not by use.', 'mitigation': 'Paused copying.',
         'solution': 'Archived unused tables with an index and a retrieval process; migrated the rest by domain.',
         'steps': ol('Inventory.', 'Classify: move, change, archive.', 'Confirm with owners.'),
         'code': snippet('Classify by use', "SELECT t.name, t.size_gb, max(q.day) AS last_read, count(DISTINCT q.user) AS readers\n"
                         "FROM tables t LEFT JOIN query_log q ON q.table = t.name GROUP BY t.name, t.size_gb;"),
         'alternatives': ul('Copy everything to cheap storage first.'), 'tradeoffs': 'A yearly job may be missed: ask owners.',
         'validation': 'Restored two archived tables as a test.', 'monitoring': 'Requests for archived tables.',
         'interview': '"The fastest table to migrate is the one you do not."'},
        {'id': 'sc-mismatch', 'title': 'The totals matched and the customers did not', 'industry': 'Insurance', 'kind': 'Data quality',
         'context': 'A policy table passed on counts and premium totals.', 'architecture': 'CTAS into Delta.',
         'volume': 'Illustrative.', 'problem': 'A service team found wrong policy numbers.',
         'symptoms': ul('Missing leading zeros.'), 'impact': 'The wave was rolled back.',
         'investigation': ol('Compared row checksums, then columns.'),
         'root_cause': 'A text column was cast to a number in the new job.', 'mitigation': 'Rolled readers back.',
         'solution': 'Schema comparison and row checksums became required checks.',
         'steps': ol('Fix the cast.', 'Add the checks.', 'Run the wave again.'),
         'code': snippet('Checksum that is safe for NULLs', "sum(crc32(concat_ws('|', coalesce(policy_no, '~'), coalesce(CAST(premium AS "
                         "STRING), '~'))))"),
         'alternatives': ul('EXCEPT in both directions for small tables.'), 'tradeoffs': 'Columns need an agreed text form.',
         'validation': 'A changed leading zero now fails the check.', 'monitoring': 'Failed checks per wave.',
         'interview': '"Counts and sums are necessary, not sufficient."'},
        {'id': 'sc-never-off', 'title': 'The cluster that was never switched off', 'industry': 'Retail', 'kind': 'Programme',
         'context': 'All priority tables had moved a year earlier.', 'architecture': 'Both platforms running.',
         'volume': 'Not applicable.', 'problem': 'Costs were higher than before.',
         'symptoms': ul('A few jobs still read HDFS.'), 'impact': 'The business case failed.',
         'investigation': ol('Listed remaining readers from audit logs.'),
         'root_cause': 'Switch-off had no owner or date.', 'mitigation': 'Shrank the old cluster.',
         'solution': 'A dated switch-off per domain, read-only first, then a short outage test before the end.',
         'steps': ol('Name an owner.', 'Read-only.', 'Outage test.', 'Switch off.'),
         'code': snippet('Definition of done', 'Done = readers moved, old job removed, old table read-only, deletion date agreed', 'text'),
         'alternatives': ul('Freeze the old platform for archive use.'), 'tradeoffs': 'Late surprises for unknown users.',
         'validation': 'One week with the old cluster stopped.', 'monitoring': 'Reads on the old platform.',
         'interview': '"Savings start at switch-off, not at cut-over."'},
    ],
    'questions': [
        Q(1, 'E', 'mapping', 'Conceptual', 'What replaces HDFS, the Hive metastore and YARN in a cloud lakehouse?', 'Three parts.',
          'Object storage, a governed catalogue, and separate compute per job.', 'Storage and compute are decoupled.',
          'A managed Hadoop service.', 'Mapping only the storage.', 'Map every component.', '#diagrams'),
        Q(2, 'E', 'reconcile', 'Conceptual', 'Why compare per partition rather than per table?', 'Where is it wrong?',
          'A mismatch points to one day and only that day is reloaded.', 'Two errors can also cancel out in a total.',
          'Per key range when there are no partitions.', 'Comparing grand totals.', 'Small units, quick diagnosis.', '#lab'),
        Q(3, 'E', 'convert', 'Multiple choice', 'CONVERT TO DELTA on a Parquet table:', 'Log only.',
          'Keeps the data files and adds a transaction log.', 'No data is rewritten.', 'CTAS to change the layout.',
          'Expecting better file sizes.', 'Quick, but inherits the layout.', '#lab',
          options=['Rewrites all files', 'Keeps the files and adds a log', 'Copies to a new folder', 'Needs a new schema'], answer=1),
        Q(4, 'E', 'dual', 'Conceptual', 'What is dual running?', 'Both, for a while.',
          'Both systems load the same data until the new one has been shown to agree.', 'It gives evidence and a way back.',
          'A short freeze for small systems.', 'Letting both write the same table.', 'Parallel, compared, time-limited.'),
        Q(5, 'I', 'sql', 'SQL', 'Profile a table per day with count, sum and an order-independent checksum.', 'sum of crc32.',
          "SELECT dt, count(*) AS n, sum(amount) AS total,\n       sum(crc32(concat_ws('|', id, account, amount))) AS checksum\n"
          "FROM payments GROUP BY dt ORDER BY dt;", 'Adding row hashes does not depend on row order.', 'EXCEPT both ways.',
          'Hashing a sorted list, which is costly.', 'One scan, three checks.', '#lab',
          output='One row per day; in the lab each day has 1000 rows, for example amount 47865.00 for 2026-03-01.'),
        Q(6, 'I', 'null', 'Debugging', 'Two different rows give the same concat_ws text. How?', 'NULL.',
          'concat_ws skips NULLs, so (a, NULL, b) equals (a, b). Use coalesce with a marker.', 'Position is lost.',
          'to_json of a struct.', 'Trusting the checksum blindly.', 'Encode NULLs explicitly.', '#concepts'),
        Q(7, 'I', 'types', 'Debugging', 'After CONVERT with dt STRING, no partition key matches the source. Why?', 'Inference.',
          'Spark infers DATE for the source\'s partition column, so a date is compared with text.',
          'Partition types come from the folder values.', 'Switch off partition type inference and use STRING in both.',
          'Looking for missing data.', 'Compare schemas first.', '#lab'),
        Q(8, 'I', 'inventory', 'Scenario', 'A table has had no reads for 90 days. Do you drop it from scope?', 'Year end.',
          'Archive it after its owner confirms it has no yearly or regulatory use.', 'Logs miss rare jobs.',
          'Keep it read-only in cheap storage.', 'Deleting on logs alone.', 'Logs propose, owners confirm.', '#scenarios'),
        Q(9, 'A', 'choice', 'Technology selection', 'CTAS or CONVERT for a large table with thousands of tiny files?', 'Layout.',
          'CTAS, or CONVERT followed by OPTIMIZE, because conversion keeps the tiny files.', 'You pay for the rewrite either way.',
          'Convert first to meet a date, compact later.', 'Converting and stopping there.', 'Convert for speed, copy for layout.',
          'lakehouse-databricks/optimize-vacuum-clustering'),
        Q(10, 'A', 'waves', 'Architecture design', 'How do you choose the first domain to migrate?', 'Useful and safe.',
          'One with real users, few dependencies, a willing owner and no regulatory deadline, taken from source to report.',
          'It proves the method and shows value.', 'A technical pilot.', 'The biggest or the most critical one.',
          'Valuable, contained, owned.', '#concepts'),
        Q(11, 'A', 'sync', 'Scenario', 'During migration both platforms update the customer table. What goes wrong?', 'Owner.',
          'They diverge and nobody can say which is right. Give each table one writer and replicate one way.',
          'Conflicts have no resolution rule.', 'Move all writers of that table together.', 'Two-way sync.',
          'One owner per table.', '#concepts'),
        Q(12, 'A', 'differences', 'Scenario', 'A report differs by a few pence between Hive and Spark. What do you do?', 'Accepted list.',
          'Find the cause (often rounding or type), fix it or record it as an accepted difference signed by the owner.',
          'Unexplained differences destroy trust.', 'Use decimals end to end.', 'Ignoring small differences.',
          'Explain or fix, never ignore.'),
        Q(13, 'X', 'rollback', 'Architecture design', 'Design the rollback for a cut-over.', 'Before you start.',
          'Old table read-only and current up to the switch, a trigger condition and a named decider, a time limit, and a way to '
          'replay days written only to the new side.', 'Without replay, rollback loses data.', 'Keep loading the old side for a while.',
          'Writing it on the night.', 'A rollback is only real if it is tested.', '#lab'),
        Q(14, 'X', 'cost', 'Open-ended', 'The sponsor expects savings in month three. What do you say?', 'Paying twice.',
          'Costs rise first because both platforms run. Savings begin when domains are switched off, so show dates for those.',
          'Fixed cluster cost stays until it ends.', 'Shrink the old cluster after each wave.', 'Promising early savings.',
          'Savings follow switch-off.', 'lakehouse-databricks/lakehouse-security-cost'),
        Q(15, 'X', 'strategy', 'Architecture design', 'Lift and shift, re-platform or redesign for 620 Oozie jobs?', 'Classify.',
          'Retire the unused, re-platform most with one tested pattern, redesign only those whose logic is the problem, and lift '
          'and shift where a deadline forces it.', 'Effort goes where it pays.', 'Redesign everything.',
          'One strategy for all.', 'Retire, re-platform, then redesign a few.', '#concepts'),
    ],
    'mistakes': [
        M('Copying everything', 'It avoids decisions.', 'Tables with no reads in the new platform.', 'Inventory by use first.',
          'A data centre closing next month.'),
        M('Counts as the only check', 'They are quick.', 'Users find wrong values.', 'Count, sum and checksum per partition.',
          'Low-value logs.'),
        M('Two-way synchronisation', 'Teams move at different speeds.', 'Differences with no owner.', 'One writer per table.', 'None.'),
        M('No date for switch-off', 'The new platform works.', 'Two bills a year later.', 'Owner and date per domain.',
          'Legal archive needs.')],
    'decision': {'intro': 'Choices that come up for every table.', 'rows': [
        ('No reads and no owner need', 'Archive', 'Least work.'),
        ('Good layout, deadline close', 'CONVERT TO DELTA', 'No rewrite.'),
        ('Small files or wrong types', 'CTAS into a new table', 'Fix it on the way.'),
        ('Important figures', 'Dual running with daily reconciliation', 'Evidence before the switch.'),
        ('Logic itself is wrong', 'Redesign after the move', 'Do not change logic and platform together.')]},
    'assessment': {
        'quiz': [
            Z('Evidence', 'Which check notices one changed account number?', ['Checksum per row', 'Row count', 'Sum of amounts',
              'Table size'], 'Counts and sums stay equal.'),
            Z('Conversion', 'CONVERT TO DELTA inherits:', ['The existing file sizes', 'A new partition scheme', 'Compaction',
              'Nothing'], 'Files are kept as they are.'),
            Z('Planning', 'Inventory should be based first on:', ['Use', 'Size', 'Age', 'Name'], 'Unused tables need not move.'),
            Z('Sync', 'While both platforms run, each table should have:', ['One writer', 'Two writers', 'No readers', 'No backup'],
              'A single owner of the truth.'),
            Z('Cost', 'Savings usually begin when:', ['The old cluster is switched off', 'The first table is copied',
              'Dual running starts', 'The catalogue is created'], 'Until then you pay twice.'),
            Z('Change control', 'Changing business logic during the move is risky because:', ['You cannot tell which change caused a '
              'difference', 'Spark forbids it', 'Delta cannot store it', 'It is slower'], 'Change one thing at a time.')],
        'assignment': '<p>Write a migration plan for Northfield: inventory rules, four waves with reasons, reconciliation policy with '
                      'accepted differences, one cut-over runbook and a cost timeline that shows the double-running period. Extend '
                      'the lab to write its evidence to a table.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: plan 4, runbook 3, evidence table 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['Migrate what is used.', 'Map every component.', 'Copy to fix layout, convert for speed.',
                  'Count, sum, checksum, per partition.', 'One writer per table.', 'Savings start at switch-off.'],
        'terms': [('Wave', 'A group of domains moved together.'), ('Dual running', 'Both systems load and are compared.'),
                  ('Cut-over', 'Readers move to the new system.'), ('Accepted difference', 'A documented, signed mismatch.'),
                  ('CTAS', 'Create a table from a query.')],
        'configs': [('spark.sql.sources.partitionColumnTypeInference.enabled', 'true', 'Why dt becomes a DATE'),
                    ('distcp -update', 'off', 'Copy only changed files'),
                    ('CONVERT ... NO STATISTICS', 'off', 'Faster conversion, less skipping')],
        'practices': ['Compare schemas before data.', 'Store reconciliation evidence.', 'Test the rollback.'],
        'talking': ['Projects fail at the evidence, not at the copy.', 'The fastest table to migrate is the one you do not.',
                    'Do not change logic and platform together.']},
    'references': [
        {'title': 'Delta Lake documentation: Table utility commands (CONVERT TO DELTA)',
         'url': 'https://docs.delta.io/latest/delta-utility.html', 'version': 'latest', 'note': 'In-place conversion and its options.'},
        {'title': 'Delta Lake documentation: Migration guide', 'url': 'https://docs.delta.io/latest/porting.html', 'version': 'latest',
         'note': 'Moving existing workloads.'},
        {'title': 'Apache Hadoop: DistCp guide', 'url': 'https://hadoop.apache.org/docs/stable/hadoop-distcp/DistCp.html',
         'version': 'stable', 'note': 'Copy, update and compare behaviour.'}],
}
