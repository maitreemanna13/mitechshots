"""Chapter: Assessing a legacy data platform (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/legacy_assess (pure Python, generated
legacy estate). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'legacy-assessment',
    'title': 'Assessing a Legacy Data Platform: Inventory, Usage, Dialect Features and Effort',
    'description': 'Assessing a legacy warehouse from its own metadata: what exists, what is used, which SQL '
                   'features need rework, and an effort estimate you can defend.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). The SQL dialect patterns follow Oracle syntax; adapt them for Teradata, SQL Server or others.',
    'lab_minutes': 40,
    'prerequisites': ['Multi-account AWS case study (Module 11).', 'Data architecture fundamentals (Module 5).'],
    'objectives': [
        'Build an inventory of tables, jobs and consumers from system metadata rather than interviews alone.',
        'Use access history to find data and jobs that should be retired instead of migrated.',
        'Detect dialect features that need conversion work and weight them.',
        'Produce an effort estimate with stated assumptions, and say how to calibrate it.',
        'Present the assessment so it drives strategy and wave planning.',
    ],
    'why': '<p>Calder Mutual planned to move its on-premises warehouse to AWS and Databricks. The first estimate came from interviews: "about 50 TB, a few hundred jobs, maybe nine months". Nobody had checked which tables were still read, or how much of the SQL used features that do not exist in Spark.</p>'
           '<p>The lab assesses a generated estate of 120 tables and 60 ETL scripts from metadata. 48 tables (42% of the volume) have not been read for 180 days, and 11 are still loaded monthly although nobody reads them. 28 of 60 scripts did not run last month, and 7 of the 10 hardest scripts are among them. Counting only scripts that run cuts the conversion estimate from 435 to 205 hours. The heaviest live work comes from cursor loops, dynamic SQL and hierarchical queries.</p>',
    'roles': ['Data Architect', 'Migration Lead', 'Data Engineer'],
    'outcomes': ['An evidence-based inventory.', 'A retire list.', 'A calibrated effort model.'],
    'concepts': {
        'simple': ul(
            '<strong>Inventory</strong>: every table, view, job, report and feed, with owner, size and schedule.',
            '<strong>Usage</strong>: when each object was last read or run, and by whom.',
            '<strong>Dialect features</strong>: SQL constructs specific to the old platform, such as <code>CONNECT BY</code>, <code>ROWNUM</code> and <code>(+)</code> joins, that need rewriting.',
            '<strong>Complexity</strong>: how hard each job is to convert, from its features and size.',
            '<strong>Assessment report</strong>: the evidence that drives strategy, waves and budget.'),
        'intermediate': '''
<p><strong>Metadata first, interviews second.</strong> The system catalog lists tables and sizes; query and access logs (audit tables, query history) show what is read and by whom; the scheduler shows which jobs run. Interviews then explain why, and find what the logs miss: month-end and year-end jobs, regulatory extracts run once a year, and manual spreadsheets fed by exports. Check a full year of history before retiring anything.</p>
<p><strong>Do not migrate what nobody uses.</strong> In the lab, 42% of the volume has not been read for 180 days, and 11 tables are loaded every month for no reader. Each is a candidate to archive (to cheap storage with a retrieval path) or retire, decided with its owner. This is usually the cheapest saving in a migration.</p>''',
        'advanced': '''
<p><strong>Feature scanning.</strong> Scan the SQL and procedural code for constructs that need work, weight each by rework hours, and add a base per script. The lab\'s weights: a cursor loop 8 hours (redesign set-based), <code>CONNECT BY</code> 6, dynamic SQL 5, <code>MERGE</code> 2, <code>(+)</code> joins 1, <code>DECODE</code> 0.5. Regular expressions find candidates quickly but miss context; a SQL parser (for example sqlglot) is more reliable for transpiling and for lineage.</p>
<p><strong>Calibrate.</strong> The weights are guesses until a pilot converts a sample (say 10 scripts spread across complexity) and measures real hours. Re-fit the weights, then re-estimate. Report a range, not a point.</p>
<p><strong>Effort sits where use is.</strong> In the lab, 7 of the 10 hardest scripts did not run last month. Retiring them before converting saves more than any tool.</p>''',
        'architect': '''
<p><strong>Assessment shapes strategy.</strong> Volume and usage drive transfer and archive plans; dialect features and procedural code drive the choice between rehosting, replatforming and refactoring; dependencies drive waves (the next chapters).</p>
<p><strong>Look beyond SQL.</strong> Assess consumers (reports, extracts, APIs), security (roles, row-level rules), schedules and service levels, data quality rules buried in code, and operational knowledge held by a few people. These are the usual sources of surprises.</p>
<p><strong>Make it a living asset.</strong> Keep the inventory as data (a table with owners, status, wave, effort) and update it through the migration; it becomes the tracker and the decommissioning checklist.</p>
<p><strong>Present outcomes.</strong> Executives need volume to move, what will be retired, effort ranges, main risks, and what was not yet assessed.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'From estate to migration scope',
         'caption': 'From the lab: usage and run history shrink the scope before any conversion.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="lf-t lf-d" class="dg">
<title id="lf-t">Scope funnel</title>
<desc id="lf-d">The estate has 120 tables and 55,497 gigabytes. 48 tables, 42 percent of volume, are not read for 180 days and become archive or retire candidates. Of 60 scripts, 28 did not run last month. Conversion effort falls from 435 hours for all scripts to 205 hours for live scripts.</desc>
<rect class="dg-box" x="10" y="20" width="620" height="40" rx="6"/><rect class="dg-box" x="80" y="76" width="480" height="40" rx="6"/><rect class="dg-acc" x="150" y="132" width="340" height="40" rx="6"/>
<g class="dg-txt"><text x="20" y="45">estate: 120 tables, 55,497 GB, 60 scripts, 435 h if all converted</text>
<text x="90" y="101">minus 48 cold tables (42% of volume), 28 idle scripts</text><text x="160" y="157">scope: live work, about 205 h</text></g></svg>'''},
        {'id': 'features', 'title': 'Where the conversion hours go',
         'caption': 'From the lab: uses times assumed hours per use, all scripts.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ft-t ft-d" class="dg">
<title id="ft-t">Effort by dialect feature</title>
<desc id="ft-d">CONNECT BY 14 uses at 6 hours is 84 hours; dynamic SQL 16 at 5 is 80; cursor loops 9 at 8 is 72; MERGE 14 at 2 is 28; outer join syntax 23 at 1 is 23; ROWNUM 14 at 1 is 14; smaller items follow.</desc>
<g class="dg-mut"><text x="10" y="30">CONNECT BY</text><text x="10" y="58">dynamic SQL</text><text x="10" y="86">cursor loop</text><text x="10" y="114">MERGE</text><text x="10" y="142">(+) join</text><text x="10" y="170">ROWNUM</text></g>
<rect class="dg-warn" x="120" y="18" width="420" height="16"/><rect class="dg-warn" x="120" y="46" width="400" height="16"/><rect class="dg-warn" x="120" y="74" width="360" height="16"/><rect class="dg-box" x="120" y="102" width="140" height="16"/><rect class="dg-box" x="120" y="130" width="115" height="16"/><rect class="dg-box" x="120" y="158" width="70" height="16"/>
<g class="dg-txt"><text x="548" y="31">84 h</text><text x="528" y="59">80 h</text><text x="488" y="87">72 h</text><text x="268" y="115">28 h</text><text x="243" y="143">23 h</text><text x="198" y="171">14 h</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Assess a generated legacy estate: inventory, usage, dialect features and an effort estimate.',
        'setup': '<p>Python 3.10 or later; standard library only. The estate is generated with a fixed seed so results repeat. Effort weights are assumptions to calibrate with a pilot.</p>',
        'steps': [
            '<strong>Run</strong> <code>python assess_lab.py</code>. Which finding would change the budget most?',
            '<strong>Change</strong> the cold threshold from 180 to 365 days. How do volume and effort change, and what risk does the longer window cover?',
            '<strong>Add</strong> a feature pattern for <code>LISTAGG</code> or <code>MINUS</code> with a weight and advice.',
            '<strong>Find</strong> a regular-expression false positive or miss, and explain why a parser would handle it.',
            '<strong>Calibrate</strong>: assume a pilot took 1.5 times the estimated hours for cursor loops. Re-estimate.',
            '<strong>Write</strong> a one-page assessment summary for the steering group.',
        ],
        'code': [
            tested('assess.py: estate, features, effort, usage', 'legacy_assess/assess.py'),
            tested('assess_lab.py', 'legacy_assess/assess_lab.py', 'legacy_assess/assess_lab'),
            tested('test_assess.py', 'legacy_assess/test_assess.py'),
        ],
        'verify': ul('120 tables, 55,497 GB, 60 scripts.', '48 cold tables, 42% of volume; 11 write-only tables.', '435 h for all scripts, 205 h for live ones.', '7 of the 10 hardest scripts idle.'),
        'extend': ul('Parse the SQL with sqlglot and compare feature counts with the regular expressions.', 'Join the inventory with owners and produce a retire list for sign-off.'),
    },
    'scenarios': [
        {'id': 'sc-interview', 'title': 'The estimate made from interviews', 'industry': 'Insurance', 'kind': 'Assessment', 'context': 'Scope came from asking teams.', 'architecture': 'On-premises warehouse and ETL tool.', 'volume': '"About 50 TB."',
         'problem': 'Scope and effort were wrong in both directions.', 'symptoms': ul('Unknown jobs found during migration.'), 'impact': 'Replans and overruns.',
         'investigation': ol('Read catalog, query history and scheduler.'), 'root_cause': 'No metadata-based inventory.', 'mitigation': 'Paused to assess.',
         'solution': 'Inventory from metadata, usage over a year, feature scan, calibrated effort, owner sign-off of retire lists.',
         'steps': ol('Extract metadata.', 'Join usage.', 'Scan code.', 'Calibrate with a pilot.'), 'code': snippet('Usage query (illustrative, Oracle-style audit view)', '''SELECT obj_name, MAX(timestamp) AS last_read
FROM dba_audit_trail
WHERE action_name = 'SELECT'
GROUP BY obj_name;''', 'sql', 'untested'),
         'alternatives': ul('Assessment tools from migration vendors.'), 'tradeoffs': 'Weeks of analysis up front.', 'validation': 'Pilot hours against estimates.', 'monitoring': 'Inventory status.',
         'interview': '"Assess from metadata; interview to explain."'},
        {'id': 'sc-yearend', 'title': 'The table that was only read at year end', 'industry': 'Finance', 'kind': 'Usage window', 'context': 'A 90-day usage window marked a table as unused.', 'architecture': 'Regulatory reporting.', 'volume': 'One table.',
         'problem': 'It was retired; the annual return failed.', 'symptoms': ul('Missing table in January.'), 'impact': 'Late regulatory filing risk.',
         'investigation': ol('Checked a full year of access.'), 'root_cause': 'Usage window shorter than the business cycle.', 'mitigation': 'Restored from archive.',
         'solution': 'At least 13 months of usage, owner sign-off, archive before delete.',
         'steps': ol('Extend window.', 'Ask owners.', 'Archive first.'), 'code': snippet('Rule', '''retire only if: unread for 13 months AND owner signs off AND archived copy exists''', 'text'),
         'alternatives': ul('Keep in cold storage indefinitely.'), 'tradeoffs': 'Slower retire decisions.', 'validation': 'Year-end dry run.', 'monitoring': 'Archive retrievals.',
         'interview': '"Usage windows must cover the business cycle."'},
        {'id': 'sc-cursor', 'title': 'The procedures nobody counted', 'industry': 'Retail', 'kind': 'Complexity', 'context': 'Effort was counted per table, not per code construct.', 'architecture': 'PL/SQL procedures with cursor loops.', 'volume': 'Dozens of procedures.',
         'problem': 'Conversion took four times the estimate.', 'symptoms': ul('Row-by-row logic needing redesign.'), 'impact': 'Overrun.',
         'investigation': ol('Scanned code for procedural constructs.'), 'root_cause': 'Estimate ignored code complexity.', 'mitigation': 'Extra team.',
         'solution': 'Feature-weighted estimates with a calibration pilot; set-based redesign for loops.',
         'steps': ol('Scan.', 'Weight.', 'Pilot.', 'Re-estimate.'), 'code': snippet('Feature scan', '''features("FOR r IN (SELECT * FROM t) LOOP ... END LOOP")
# {'cursor loop': 1}''', 'python'),
         'alternatives': ul('Automated converters for simple patterns.'), 'tradeoffs': 'Converters leave procedural shape.', 'validation': 'Pilot accuracy.', 'monitoring': 'Hours per feature.',
         'interview': '"Count constructs, not tables."'},
    ],
    'questions': [
        Q(1, 'E', 'inv', 'Conceptual', 'What belongs in a migration inventory?', 'Everything that runs.', 'Tables, views, jobs, reports, feeds and consumers, with owners, sizes, schedules and usage.', 'Scope.', 'Vendor scanners.', 'Tables only.', 'Objects with owners and usage.'),
        Q(2, 'E', 'retire', 'Multiple choice', 'What is usually the cheapest saving in a migration?', 'Do less.', 'Not migrating unused data and jobs.', 'Scope reduction.', 'Faster tools.', 'Migrating everything.', 'Retire unused.', '#concepts',
          options=['Retiring what nobody uses', 'Buying a converter', 'Bigger clusters', 'Working weekends'], answer=0),
        Q(3, 'E', 'dialect', 'Conceptual', 'Give three Oracle constructs that need rewriting for Spark SQL.', 'Dialect.', 'CONNECT BY (recursive queries), ROWNUM (ROW_NUMBER or LIMIT), (+) outer joins (ANSI joins); also cursor loops and dynamic SQL.', 'Conversion work.', 'Transpilers.', 'Assuming SQL is SQL.', 'CONNECT BY, ROWNUM, (+).'),
        Q(4, 'E', 'window', 'Conceptual', 'How long a usage window should you check before retiring data?', 'Cycle.', 'At least a full business cycle, typically 13 months, to catch year-end and annual jobs.', 'Safety.', 'Owner sign-off.', '90 days.', 'About 13 months.'),
        Q(5, 'I', 'est', 'Scenario', 'A script has two cursor loops and one (+) join. Base 2 h, loop 8 h, join 1 h. Estimate?', 'Add.', '2 + 2 × 8 + 1 = 19 hours.', 'Feature weights.', 'Calibration.', 'Counting the script once.', '19 h.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that counts dialect features in SQL with regular expressions.', 'findall.', "def features(sql):\n    found = {}\n    for name, (pattern, _, _) in FEATURES.items():\n        n = len(re.findall(pattern, sql, flags=re.IGNORECASE))\n        if n:\n            found[name] = n\n    return found", 'Scanning.', 'A SQL parser.', 'Substring matching.', 'Regex per feature.', '#lab',
          output="{'CONNECT BY': 1, 'ROWNUM': 1} for a hierarchical query with ROWNUM."),
        Q(7, 'I', 'writeonly', 'Scenario', 'A table is loaded nightly but nobody has read it for a year. What do you do?', 'Owner.', 'Confirm with the owner and downstream teams, stop the load, archive the table, then retire it; do not migrate either.', 'Scope reduction.', 'Keep loading in cold storage.', 'Migrating it anyway.', 'Stop, archive, retire.', '#lab'),
        Q(8, 'I', 'regex', 'Debugging', 'A scan counts NVL in a column named nvl_flag. How do you avoid that?', 'Boundaries.', 'Match word boundaries and the opening parenthesis (\\bNVL\\s*\\(), or use a SQL parser.', 'Accurate scans.', 'sqlglot.', 'Plain substring search.', 'Word boundary and parenthesis.', '#lab'),
        Q(9, 'A', 'calibrate', 'Scenario', 'How do you calibrate effort weights?', 'Pilot.', 'Convert a sample across complexity levels, measure hours per feature, refit weights, and report a range.', 'Evidence.', 'Industry ratios.', 'Trusting first guesses.', 'Pilot and refit.', '#concepts'),
        Q(10, 'A', 'beyond', 'Scenario', 'What does an assessment of SQL alone miss?', 'Surroundings.', 'Consumers and extracts, security rules, schedules and SLAs, embedded quality rules, operational knowledge, and licences.', 'Full picture.', 'Process interviews.', 'Code-only assessment.', 'Consumers, security, operations.', '#concepts'),
        Q(11, 'A', 'parser', 'Technology selection', 'Regular expressions or a SQL parser for assessment?', 'Accuracy.', 'Regex for quick sizing; a parser (such as sqlglot) for accurate feature counts, lineage and transpiling.', 'Fit for purpose.', 'Vendor tools.', 'Regex for transpiling.', 'Both, for different jobs.', '#concepts'),
        Q(12, 'A', 'range', 'Scenario', 'Why report effort as a range?', 'Uncertainty.', 'Weights are estimates; a range shows uncertainty and narrows as pilots calibrate.', 'Honest planning.', 'Contingency.', 'Single-point estimates.', 'Show uncertainty.', '#concepts'),
        Q(13, 'X', 'exec', 'Open-ended', 'What does a steering group need from an assessment?', 'Decisions.', 'Volume to move, what will be retired, effort range, main risks, what is not yet known, and decisions needed.', 'Decision-ready.', 'Appendix detail.', 'Raw inventories.', 'Scope, effort, risks.', '#concepts'),
        Q(14, 'X', 'living', 'Open-ended', 'How should the inventory be used after assessment?', 'Tracker.', 'As the migration tracker: owner, wave, status, effort, validation and decommission state per object.', 'Single source.', 'Spreadsheets per team.', 'Throwing it away.', 'Living tracker.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Plan Calder Mutual\'s assessment.', 'Complete.', 'Extract catalog, query history (13 months) and scheduler data; join owners; flag cold and write-only objects; scan code for features; calibrate with a 10-script pilot; report scope, ranges and risks; keep the inventory as the tracker.', 'End to end.', 'Interviews only.', 'Tool output only.', 'Metadata, usage, features, pilot.', '#lab'),
    ],
    'mistakes': [
        M('Estimating from interviews', 'Fast.', 'Wrong scope.', 'Metadata first.', 'Tiny estates.'),
        M('Short usage windows', 'Recent data is easy.', 'Retired year-end data.', '13 months and owner sign-off.', 'None.'),
        M('Counting tables, not code', 'Simple.', 'Underestimated procedures.', 'Feature-weighted estimates.', 'Pure views.'),
        M('Point estimates', 'Look precise.', 'Lost trust.', 'Ranges with calibration.', 'None.')],
    'decision': {'intro': 'What to do with each object found?', 'rows': [
        ('Unread 13 months, owner agrees', 'Archive then retire', 'Do not migrate.'),
        ('Loaded but never read', 'Stop the load', 'Waste.'),
        ('Simple SQL, live', 'Convert automatically, test', 'Low effort.'),
        ('Procedural or hierarchical logic', 'Redesign', 'High effort.'),
        ('Unknown purpose', 'Find an owner first', 'Risk.')]},
    'assessment': {
        'quiz': [
            Z('Cold', 'Share of volume unread for 180 days in the lab?', ['42%', '10%', '75%', '0%'], 'From usage.'),
            Z('WO', 'Tables loaded but unread?', ['11', '48', '28', '0'], 'Write-only.'),
            Z('Eff', 'Effort for live scripts only?', ['205 h', '435 h', '120 h', '60 h'], 'From the lab.'),
            Z('Hard', 'Of the 10 hardest scripts, how many were idle?', ['7', '0', '10', '3'], 'Retire first.'),
            Z('Top', 'Highest-weighted single feature?', ['cursor loop', 'NVL', 'DECODE', 'SYSDATE'], '8 h per use.'),
            Z('Fix', 'Advice for ROWNUM?', ['ROW_NUMBER() or LIMIT', 'Delete it', 'Use NVL', 'Use MERGE'], 'Dialect mapping.')],
        'assignment': '<p>For a real or sample legacy estate, build an inventory from metadata, mark cold and write-only objects with a defensible window, scan the code for at least six dialect features with weights, estimate effort for live work as a range, and write a one-page summary with risks and decisions needed.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: inventory 2, usage 2, feature scan 2, estimate 2, summary 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Metadata first.', 'Usage over a full cycle.', 'Retire before converting.', 'Weight dialect features.', 'Calibrate with a pilot.', 'Inventory becomes the tracker.'],
        'terms': [('Inventory', 'List of objects with owners and usage.'), ('Write-only table', 'Loaded but never read.'), ('Dialect feature', 'Platform-specific SQL construct.'), ('Calibration', 'Refitting estimates from pilot results.'), ('Retire list', 'Objects agreed not to migrate.')],
        'configs': [('cold_days', 'assess.py', 'Usage threshold'), ('FEATURES', 'assess.py', 'Patterns and weights'), ('base_hours', 'assess.py', 'Per-script base')],
        'practices': ['13-month usage window.', 'Owner sign-off for retirement.', 'Pilot across complexity.', 'Ranges, not points.'],
        'talking': ['Assess from metadata; interview to explain.', 'Count constructs, not tables.', 'Do not migrate what nobody uses.']},
    'references': [
        {'title': 'AWS Prescriptive Guidance: migration readiness and assessment', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/evaluating-migration-readiness/introduction.html', 'version': 'current', 'note': 'Assessment phases.'},
        {'title': 'sqlglot: SQL parser and transpiler', 'url': 'https://github.com/tobymao/sqlglot', 'version': 'current', 'note': 'Parsing and dialect conversion.'},
        {'title': 'Oracle Database SQL Language Reference: hierarchical queries', 'url': 'https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Hierarchical-Queries.html', 'version': '19c', 'note': 'CONNECT BY.'},
        {'title': 'Databricks SQL language reference', 'url': 'https://docs.databricks.com/en/sql/language-manual/index.html', 'version': 'current', 'note': 'Target dialect.'}],
}
