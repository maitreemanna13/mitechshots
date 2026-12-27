"""Chapter: Capstone 4, legacy Hadoop to cloud lakehouse migration (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/capstone_migration (Python standard library).
Inventory, costs and rows are generated and fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-hadoop-migration',
    'title': 'Capstone 4: Legacy Hadoop to Cloud Lakehouse Migration',
    'description': 'Plan a Hadoop-to-lakehouse migration: classify the estate, choose wave order, avoid reverse bridges '
                   'and validate row by row.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only; design applies to Hive or Spark on Hadoop moving to Delta, Iceberg or a warehouse.',
    'lab_minutes': 45,
    'prerequisites': ['Capstone guide.', 'Lakehouse, migration and cost modules.'],
    'objectives': [
        'Write the brief, requirements and architecture for a Hadoop-to-lakehouse migration.',
        'Classify an estate into retire, lift and refactor using usage and lineage.',
        'Compare wave orders by duration, reverse-sync bridges, dual-run storage and time to first value.',
        'Validate migrated tables with checksums, not only counts and sums.',
        'Recognise the classic migration defects: time zones, decimal scale and empty strings.',
    ],
    'why': '<p>Many organisations still run critical reporting on Hadoop clusters that are expensive to keep, hard to staff and near the end of support. Migrating them is less about copying files than about order, coexistence and proof: which datasets move first, how the two platforms stay consistent meanwhile, and how you prove each table is identical before switching consumers.</p>'
           '<p>The lab works through an estate of 36 Hive datasets (107.4 TB). Three are retired because nothing uses them. Moving by team finishes first marts in month 1 but needs 22 reverse-sync bridges and costs 447.9k in bridges and dual running. Moving by dependency layer needs no bridges and costs 179.7k, but the first mart arrives in month 5. Validation of a migrated table then shows why counts and sums are not enough: they agree, while timestamps are shifted an hour, 50 amounts lost their decimal scale and 101 empty strings became NULL.</p>',
    'roles': ['Data Architect', 'Migration Lead', 'Lead Data Engineer', 'Platform Engineering Manager'],
    'outcomes': ['A capstone submission with all eleven deliverables.', 'A defended wave plan.', 'A validation suite for cutover.'],
    'concepts': {
        'simple': ul(
            '<strong>Retire, lift, refactor</strong>: delete what nobody uses, move simple jobs as they are, rewrite jobs that depend on legacy features such as custom UDFs.',
            '<strong>Wave</strong>: a group of datasets moved together in one period.',
            '<strong>Dual running</strong>: keeping a dataset in both platforms until all its consumers have moved.',
            '<strong>Reverse-sync bridge</strong>: copying a dataset from the cloud back to Hadoop because a consumer still on Hadoop needs it.',
            '<strong>Checksum validation</strong>: comparing a fingerprint of every value, so row-level differences are caught.'),
        'intermediate': '''
<p><strong>The brief.</strong> An insurer runs 36 key datasets on a Hadoop cluster whose support ends in 12 months. Move them to a cloud lakehouse in under nine months, keep reports running throughout, and prove every table matches before consumers switch.</p>
<p><strong>Classify with usage and lineage.</strong> A dataset unused for 90 days whose consumers are also retired can go; retiring marts first lets their unused sources follow. Jobs with two or more custom UDFs are refactored and take twice the effort.</p>
<p><strong>Wave order matters.</strong> All three orders took seven months. Moving by team created 22 places where a migrated consumer needed a dataset still on Hadoop, or the reverse; each needs a bridge. Moving upstream layers first needs none, at the price of more dual-run storage and later business value.</p>''',
        'advanced': '''
<p><strong>The value trade-off.</strong> Layer order delays the first business-facing mart to month 5. A common compromise is lineage slices: move one mart together with exactly the upstream datasets it needs, then the next. That keeps bridges low and shows value early; the capstone asks you to implement and compare it.</p>
<p><strong>Validation beyond aggregates.</strong> Counts and sums agreed on the defective copy. Checksums found three columns different: timestamps read as local time and written as UTC (one hour shift), decimals passed through floating point (12.50 became 12.5, which breaks string comparisons and fixed-width exports), and empty strings turned into NULL (which changes filters and counts).</p>
<p><strong>Cutover criteria.</strong> All checks pass for N consecutive daily loads; consumers tested on the new tables; rollback path known; Hadoop copy made read-only, then retired after the agreed period.</p>''',
        'architect': '''
<p><strong>Architecture.</strong> Inventory from the Hive metastore and query logs; lineage from job definitions; a migration factory that converts jobs, copies data and runs validation; a cutover board that switches consumers wave by wave; decommissioning with archive.</p>
<p><strong>Cost model.</strong> Dual-run storage (here 0.6k per TB-month), bridge build and run (15k each), the migration team and the Hadoop exit date. Plans differ by more than 2× on the cost that the plan itself controls.</p>
<p><strong>Key decisions for the ADRs.</strong> Wave order; table format and catalog; how UDFs are replaced; validation thresholds and the number of clean days before cutover.</p>''',
    },
    'diagrams': [
        {'id': 'factory', 'title': 'Migration factory',
         'caption': 'Inventory to decommissioning, wave by wave.',
         'svg': '''<svg viewBox="0 0 660 140" role="img" aria-labelledby="hm-t hm-d" class="dg">
<title id="hm-t">Migration factory</title>
<desc id="hm-d">Inventory and lineage feed classification into retire, lift and refactor. Wave planning orders the work. Each wave is converted and copied, validated with counts, sums and checksums, then consumers cut over and the Hadoop copy is retired.</desc>
<rect class="dg-box" x="10" y="20" width="100" height="50"/><text class="dg-txt" x="18" y="50">inventory</text>
<rect class="dg-box" x="120" y="20" width="100" height="50"/><text class="dg-txt" x="128" y="50">classify</text>
<rect class="dg-box" x="230" y="20" width="100" height="50"/><text class="dg-txt" x="238" y="50">wave plan</text>
<rect class="dg-box" x="340" y="20" width="100" height="50"/><text class="dg-txt" x="348" y="50">convert</text>
<rect class="dg-acc" x="450" y="20" width="100" height="50"/><text class="dg-txt" x="458" y="50">validate</text>
<rect class="dg-box" x="560" y="20" width="90" height="50"/><text class="dg-txt" x="566" y="50">cut over</text>
<line class="dg-line" x1="110" y1="45" x2="120" y2="45"/><line class="dg-line" x1="220" y1="45" x2="230" y2="45"/><line class="dg-line" x1="330" y1="45" x2="340" y2="45"/><line class="dg-line" x1="440" y1="45" x2="450" y2="45"/><line class="dg-line" x1="550" y1="45" x2="560" y2="45"/>
<text class="dg-mut" x="120" y="100">retire 3, lift 26, refactor 7</text><text class="dg-mut" x="400" y="100">counts, sums, checksums</text></svg>'''},
        {'id': 'orders', 'title': 'Three wave orders',
         'caption': 'Bridges, cost and first value, from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="ho-t ho-d" class="dg">
<title id="ho-t">Wave order comparison</title>
<desc id="ho-d">By team: 22 bridges, 447.9 thousand, first mart month 1. Biggest first: 11 bridges, 378.4 thousand, month 3. By dependency layer: 0 bridges, 179.7 thousand, month 5. All take seven months.</desc>
<rect class="dg-box" x="10" y="10" width="200" height="110"/><text class="dg-txt" x="20" y="36">by team</text><text class="dg-mut" x="20" y="62">22 bridges, 447.9k</text><text class="dg-mut" x="20" y="86">first mart: month 1</text>
<rect class="dg-box" x="230" y="10" width="200" height="110"/><text class="dg-txt" x="240" y="36">biggest first</text><text class="dg-mut" x="240" y="62">11 bridges, 378.4k</text><text class="dg-mut" x="240" y="86">first mart: month 3</text>
<rect class="dg-acc" x="450" y="10" width="200" height="110"/><text class="dg-txt" x="460" y="36">by layer</text><text class="dg-mut" x="460" y="62">0 bridges, 179.7k</text><text class="dg-mut" x="460" y="86">first mart: month 5</text></svg>'''},
    ],
    'lab': {
        'goal': 'Classify a Hive estate, compare wave plans by bridges, dual-run cost and time to first value, and validate a migrated table with checksums.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>migrate.py</code> generates 36 datasets in three layers with lineage, size, usage and UDF counts; classifies them; plans waves under a monthly capacity; and validates a source table against a migrated copy with typical defects.</p>',
        'steps': [
            '<strong>Run</strong> <code>python migrate_lab.py</code> and explain why the cheapest plan delivers value last.',
            '<strong>Add</strong> a "lineage slices" strategy: each mart with its upstream datasets. Compare all four.',
            '<strong>Change</strong> the bridge cost to 5k. Does the best plan change?',
            '<strong>Add</strong> a check for maximum string length per column.',
        ],
        'code': [
            tested('migrate.py: classify, plan, validate', 'capstone_migration/migrate.py'),
            tested('migrate_lab.py', 'capstone_migration/migrate_lab.py', 'capstone_migration/migrate_lab'),
            tested('test_migrate.py', 'capstone_migration/test_migrate.py'),
            snippet('Checksum comparison in Spark SQL (untested)', '''-- run on both platforms, compare results
SELECT count(*)                                         AS row_count,
       sum(amount)                                      AS sum_amount,
       sum(CASE WHEN country IS NULL THEN 1 ELSE 0 END) AS null_country,
       sum(CASE WHEN country = '' THEN 1 ELSE 0 END)    AS empty_country,
       sum(crc32(cast(ts AS STRING)))                   AS ck_ts,
       sum(crc32(cast(amount AS STRING)))               AS ck_amount,
       sum(crc32(coalesce(country, '<null>')))          AS ck_country
FROM sales.transactions WHERE dt = '2026-12-01';''', 'sql', 'untested'),
        ],
        'verify': ul('Retire 3 (m04, r04, s01), lift 26, refactor 7.', 'By team 22 bridges 447.9k; by layer 0 bridges 179.7k; first mart month 1 vs 5.', 'Count and sum agree; ts, amount and country checksums differ; 50 amounts lost scale.', 'After fixes 9/9 checks pass.'),
        'extend': ul('Require N clean days before cutover and simulate a failing day.', 'Add query-log evidence to the retire decision.'),
    },
    'scenarios': [
        {'id': 'sc-bridges', 'title': 'The plan that needed 22 bridges', 'industry': 'Insurance', 'kind': 'Planning', 'context': 'Teams wanted to migrate their own datasets in turn.', 'architecture': 'Hadoop to lakehouse.', 'volume': '36 datasets, 107 TB.',
         'problem': 'Team order broke lineage across platforms.', 'symptoms': ul('Consumers on one platform, producers on the other.'), 'impact': '330k of bridges.',
         'investigation': ol('Count cross-platform edges per plan.'), 'root_cause': 'Order ignored lineage.', 'mitigation': 'Plan by lineage.',
         'solution': 'Layer order or lineage slices; teams contribute across slices.',
         'steps': ol('Lineage graph.', 'Compare plans.', 'Agree with teams.'),
         'code': snippet('Cross-platform edges (untested)', '''SELECT e.producer, e.consumer
FROM lineage_edges e
JOIN plan p ON p.dataset = e.producer
JOIN plan c ON c.dataset = e.consumer
WHERE c.wave < p.wave;  -- consumer moves first: needs a bridge''', 'sql', 'untested'),
         'alternatives': ul('Accept bridges for early value.'), 'tradeoffs': 'Later value.', 'validation': '0 bridges.', 'monitoring': 'Plan dashboard.',
         'interview': '"Plan the order from lineage, not from the org chart."'},
        {'id': 'sc-tz', 'title': 'The one-hour shift', 'industry': 'Insurance', 'kind': 'Validation', 'context': 'Counts and totals matched after migration.', 'architecture': 'Validation.', 'volume': '5,000 rows in the lab.',
         'problem': 'Daily reports split events at the wrong midnight.', 'symptoms': ul('Small day-level differences.'), 'impact': 'Wrong daily figures.',
         'investigation': ol('Checksum per column.', 'Compare min and max.'), 'root_cause': 'Timestamps read as local time, written as UTC.', 'mitigation': 'Hold cutover.',
         'solution': 'Set the session time zone explicitly; add checksum validation to every table.',
         'steps': ol('Find column.', 'Fix reader.', 'Re-validate.'),
         'code': snippet('Spark time zone setting (untested)', '''spark.conf.set("spark.sql.session.timeZone", "UTC")''', 'python', 'untested'),
         'alternatives': ul('Shift in views.'), 'tradeoffs': 'Rewrite data.', 'validation': 'Checksums match.', 'monitoring': 'Daily validation.',
         'interview': '"Counts and sums can agree while every timestamp is wrong."'},
        {'id': 'sc-retire', 'title': 'Moving data nobody reads', 'industry': 'Insurance', 'kind': 'Scope', 'context': 'Plan included every table.', 'architecture': 'Inventory.', 'volume': '3 datasets.',
         'problem': 'Effort spent on unused data.', 'symptoms': ul('Zero queries in 90 days.'), 'impact': 'Wasted capacity.',
         'investigation': ol('Query logs.', 'Lineage of consumers.'), 'root_cause': 'No usage data in planning.', 'mitigation': 'Archive.',
         'solution': 'Retire datasets with no use and no live consumers; archive cheaply; confirm with owners.',
         'steps': ol('Usage.', 'Owner sign-off.', 'Archive.'),
         'code': snippet('Unused tables (untested)', '''SELECT t.table_name
FROM metastore_tables t
LEFT JOIN query_log q ON q.table_name = t.table_name AND q.ts >= current_date - 90
GROUP BY t.table_name HAVING count(q.ts) = 0;''', 'sql', 'untested'),
         'alternatives': ul('Move everything.'), 'tradeoffs': 'Rare restores.', 'validation': 'Owner approval.', 'monitoring': 'Archive access.',
         'interview': '"The cheapest table to migrate is the one you retire."'},
    ],
    'questions': [
        Q(1, 'E', 'classes', 'Conceptual', 'What do retire, lift and refactor mean?', 'Three paths.', 'Delete unused; move as is; rewrite jobs relying on legacy features.', 'Foundations.', 'Move all.', 'No classification.', 'Classes.'),
        Q(2, 'E', 'bridge', 'Conceptual', 'What is a reverse-sync bridge?', 'Back to Hadoop.', 'A copy from cloud back to Hadoop because a consumer there still needs it.', 'Coexistence.', 'A network link.', 'Ignoring coexistence.', 'Bridge.'),
        Q(3, 'E', 'validate', 'Multiple choice', 'Counts and sums match. Is the table proven identical?', 'No.', 'No: checksums can still find shifted timestamps, lost scale and NULL changes.', 'Validation.', 'Yes.', 'Aggregates only.', 'Checksums.', '#lab',
          options=['No, compare checksums too', 'Yes, counts and sums are enough', 'Yes, if row counts match', 'Only if file sizes match'], answer=0),
        Q(4, 'E', 'dual', 'Conceptual', 'Why does dual running cost money?', 'Two copies.', 'Data and jobs run on both platforms until all consumers move.', 'Cost.', 'It is free.', 'Ignoring coexistence cost.', 'Dual.'),
        Q(5, 'I', 'orders', 'Scenario', 'Compare the three wave orders.', 'Trade-offs.', 'Team: 22 bridges, 447.9k, value month 1. Biggest: 11, 378.4k, month 3. Layer: 0, 179.7k, month 5.', 'Planning.', 'All same.', 'Ignoring bridges.', 'Compare.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Count bridges in a plan.', 'Edges.', "bridges = sum(1 for i in items if i['name'] in when for d in i['deps']\n              if d in when and when[i['name']] < when[d])", 'Planning.', 'Count datasets.', 'Ignoring lineage.', 'Edges.', '#lab',
          output='   by dependency layer         7        0               299.5    179.7                 5'),
        Q(7, 'I', 'defects', 'Conceptual', 'Name three classic migration defects.', 'Defects.', 'Time zone shifts, decimal scale or precision loss, empty strings becoming NULL.', 'Validation.', 'None.', 'Trusting copies.', 'Three.'),
        Q(8, 'I', 'retire', 'Scenario', 'Why retire marts before their sources?', 'Order.', 'A source is retirable only if its consumers are retired too.', 'Scope.', 'Any order.', 'Breaking consumers.', 'Order.', '#lab'),
        Q(9, 'A', 'slices', 'Architecture design', 'Design a lineage-slice strategy.', 'Slices.', 'Move a mart and exactly its upstream needs together; few bridges, early value; shared sources move with the first slice.', 'Planning.', 'By team.', 'No value early.', 'Slices.', '#concepts'),
        Q(10, 'A', 'cutover', 'Configuration', 'Define cutover criteria for a wave.', 'Gates.', 'All checks pass for N consecutive loads, consumers tested, rollback ready, Hadoop copy read-only.', 'Operations.', 'One good day.', 'No rollback.', 'Criteria.', '#concepts'),
        Q(11, 'A', 'udf', 'Scenario', 'A job uses four Hive UDFs. Plan it.', 'Refactor.', 'Replace with built-in functions or tested Python/SQL functions; compare outputs with checksums; double effort.', 'Migration.', 'Copy jars.', 'Untested rewrites.', 'Refactor.', '#lab'),
        Q(12, 'A', 'scale', 'Scenario', 'Why does 12.50 becoming 12.5 matter if sums agree?', 'Contracts.', 'Fixed-width exports, string comparisons, hashes and regulatory files depend on scale.', 'Validation.', 'It does not.', 'Float types.', 'DECIMAL.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the full migration programme.', 'End to end.', 'Inventory and lineage, classification, wave plan, factory, validation, cutover board, decommissioning, cost tracking.', 'Synthesis.', 'Lift and shift all.', 'No validation.', 'Design.', '#concepts'),
        Q(14, 'X', 'cost', 'Architecture design', 'Estimate the migration cost with ranges.', 'Ranges.', 'Team effort by class, dual-run storage, bridges, Hadoop extension risk; P50 and P80.', 'TCO.', 'Single number.', 'Ignoring coexistence.', 'Range.', '#scenarios'),
        Q(15, 'X', 'present', 'Open-ended', 'Present the plan to the CIO.', 'Executive.', 'Answer first: seven months, no bridges, 180k coexistence cost, first value month 5 or earlier with slices; ask to approve the order.', 'Communication.', 'Technology tour.', 'No ask.', 'Pitch.', '#concepts'),
    ],
    'mistakes': [
        M('Migrating everything', 'Simple scope.', 'Wasted effort.', 'Retire unused.', 'Regulatory retention.'),
        M('Wave order by team', 'Organisational.', 'Bridges.', 'Order by lineage.', 'Isolated domains.'),
        M('Counts and sums only', 'Quick.', 'Hidden row-level defects.', 'Checksums per column.', 'None.'),
        M('Floating point for money', 'Default types.', 'Lost scale.', 'DECIMAL end to end.', 'None.'),
        M('Implicit time zones', 'Defaults.', 'Shifted timestamps.', 'Explicit UTC.', 'None.'),
        M('No rollback plan', 'Optimism.', 'Stuck cutovers.', 'Read-only Hadoop copy until signed off.', 'None.')],
    'decision': {'intro': 'Key design choices for the capstone.', 'rows': [
        ('Wave order', 'Lineage layers or slices', 'Few bridges.'),
        ('Scope', 'Retire unused with owner sign-off', 'Less work.'),
        ('Validation', 'Counts, sums, nulls, ranges, checksums', 'Row-level proof.'),
        ('Cutover', 'N clean days and rollback', 'Safe switch.')]},
    'assessment': {
        'quiz': [
            Z('Retire', 'How many datasets were retired?', ['3', '7', '26', '0'], 'Unused.'),
            Z('Bridges', 'Bridges in the by-team plan?', ['22', '11', '0', '7'], 'Lineage ignored.'),
            Z('Cheapest', 'Cheapest plan cost?', ['179.7k', '378.4k', '447.9k', '120k'], 'Layer order.'),
            Z('First', 'First mart month in layer order?', ['5', '1', '3', '7'], 'Value later.'),
            Z('Scale', 'Amounts that lost scale?', ['50', '101', '0', '5,000'], 'Float round trip.'),
            Z('Checks', 'Checks passing after fixes?', ['9/9', '6/9', '3/9', '8/9'], 'All pass.')],
        'assignment': '<p>Submit the full capstone with the eleven deliverables. Use the lab as your planning and validation core; add the lineage-slice strategy, an architecture diagram, ADRs for wave order, table format and validation thresholds, a security design (access mapping from Ranger or Sentry policies), a cost range, a cutover runbook and a CIO presentation.</p>',
        'scoring': '<p>Use the capstone rubric (weights to 100, five gates). Quiz: 4 of 6 to pass.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Classify: retire, lift, refactor.', 'Order by lineage.', 'Count bridges and dual-run cost.', 'Show value early with slices.', 'Validate with checksums.', 'Explicit time zones, DECIMAL, empty strings.'],
        'terms': [('Wave', 'Group moved together.'), ('Bridge', 'Reverse sync.'), ('Dual running', 'Both platforms.'), ('Checksum', 'Value fingerprint.'), ('Cutover', 'Switching consumers.')],
        'configs': [('CAPACITY', 'migrate.py', 'Datasets a month'), ('DUAL_RUN_COST', 'migrate.py', '0.6k per TB-month'), ('BRIDGE_COST', 'migrate.py', '15k each'), ('validate', 'migrate.py', 'Checks')],
        'practices': ['Use query logs to scope.', 'Plan from lineage.', 'Validate daily until cutover.', 'Keep Hadoop read-only until sign-off.'],
        'talking': ['Plan from lineage, not the org chart.', 'Counts and sums can lie.', 'Retire before you migrate.']},
    'references': [
        {'title': 'Delta Lake: CONVERT TO DELTA', 'url': 'https://docs.delta.io/latest/delta-utility.html#convert-a-parquet-table-to-a-delta-table', 'version': 'current', 'note': 'In-place conversion.'},
        {'title': 'Apache Iceberg: table migration', 'url': 'https://iceberg.apache.org/docs/latest/table-migration/', 'version': 'latest', 'note': 'Snapshot and migrate procedures.'},
        {'title': 'AWS Prescriptive Guidance: migrating Hadoop workloads', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/migration-hadoop-to-amazon-emr/welcome.html', 'version': 'current', 'note': 'Assessment and planning.'},
        {'title': 'Spark SQL: datetime patterns and session time zone', 'url': 'https://spark.apache.org/docs/latest/sql-ref-datetime-pattern.html', 'version': 'latest', 'note': 'Time zone handling.'}],
}
