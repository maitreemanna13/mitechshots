"""Chapter: Schema and data type conversion (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/types (Python standard library). Mapping
rules are a teaching subset; check your platform versions.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'schema-type-conversion',
    'title': 'Schema and Data Type Conversion: Oracle and Teradata to Spark and Delta Without Silent Loss',
    'description': 'Mapping Oracle and Teradata types to Delta, and testing the values that break: '
                   'unbounded NUMBER, DATE with time, time zones, CHAR and empty strings.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (decimal, datetime). Spark 3.5 / Databricks Runtime type names, including TIMESTAMP_NTZ (Spark 3.4+). Checked 2026-12-16.',
    'lab_minutes': 35,
    'prerequisites': ['Backfill, incremental loads and CDC (this module).', 'SQL data types and NULL semantics (basic).'],
    'objectives': [
        'Map Oracle and Teradata types to Spark and Delta types with explicit rules.',
        'Choose precision and scale for unbounded NUMBER from profiled values.',
        'Explain the semantic traps: Oracle DATE, time zones, CHAR padding, empty strings and floating point.',
        'Turn every mapping warning into a decision and a test.',
        'Convert DDL automatically and review it by exception.',
    ],
    'why': '<p>Calder Mutual\'s first converted schema compiled and loaded without errors. Weeks later, actuaries found reserve rates rounded to ten decimal places and claim opening times all set to midnight.</p>'
           '<p>The lab converts an 11-column Oracle table and a 7-column Teradata table. The rules produce 11 warnings, each needing a decision. Value tests then show the damage the warnings predict. A default DECIMAL(38,10) turns 0.000000123456789012 into 0.0000001235. An Oracle DATE mapped to DATE drops 14:32:05. Two timestamps with different offsets become the same UTC instant. A padded CHAR that is equal in Oracle is unequal in Spark, and an empty string that Oracle stores as NULL stays an empty string on Delta.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Database Administrator'],
    'outcomes': ['A type mapping table.', 'Converted DDL with decisions.', 'Value tests for each risk.'],
    'concepts': {
        'simple': ul(
            '<strong>Every source type needs a target type</strong>: NUMBER(14,2) becomes DECIMAL(14,2), VARCHAR2 becomes STRING, RAW becomes BINARY.',
            '<strong>Compiling is not converting</strong>: a schema can load without errors and still change values.',
            '<strong>Warnings are decisions</strong>: every risky mapping needs an owner\'s choice and a test.',
            '<strong>Money is DECIMAL</strong>, never DOUBLE.'),
        'intermediate': '''
<p><strong>Numbers.</strong> NUMBER(p,0) up to 9 digits fits INT, up to 18 fits BIGINT; otherwise DECIMAL(p,s). Spark DECIMAL allows at most 38 digits. Unbounded NUMBER (no precision) is the classic trap: a default like DECIMAL(38,10) rounds anything with more than ten decimals. Profile the values and choose (the lab suggests DECIMAL(22,18) for the reserve rates). Negative scale (NUMBER(7,-3)) means values rounded to thousands; map to DECIMAL(10,0).</p>
<p><strong>Dates and times.</strong> Oracle DATE holds a date and a time to the second, with no time zone: map it to TIMESTAMP_NTZ, not DATE. TIMESTAMP WITH TIME ZONE becomes a Spark TIMESTAMP, an instant shown in the session time zone; the original offset is lost unless you keep it in its own column. Teradata DATE is a date only.</p>''',
        'advanced': '''
<p><strong>Strings.</strong> Oracle treats an empty string as NULL, so <code>WHERE status = \'\'</code> never matches there; after migration, empty strings can appear and queries change meaning. Normalise empty strings to NULL on load if that is the agreed rule. CHAR is blank-padded and comparisons ignore trailing spaces in Oracle and Teradata; in Spark they do not. Trim on load or pad consistently.</p>
<p><strong>Teradata specifics.</strong> PERIOD(DATE) becomes a begin and end pair (end exclusive); INTERVAL becomes a count of its smallest unit with the unit in the column name; DECIMAL above 38 digits needs a decision (scale down, split, or store as string with care). Case-insensitive (NOT CASESPECIFIC) columns change join and filter behaviour unless collation is handled.</p>
<p><strong>Automate, then review by exception.</strong> Convert DDL with rules, emit warnings per column, and have owners sign off decisions. Keep the mapping in version control; it is reused by the reconciliation and test suites.</p>''',
        'architect': '''
<p><strong>Make the mapping a contract.</strong> The mapping table (source type, target type, rule, warning, decision, test) is reviewed once and drives DDL generation, loading code and reconciliation. Changing it is a change to every table that uses the rule.</p>
<p><strong>Test with real edge values.</strong> Profile each risky column: max integer digits, max scale, min and max dates, presence of time parts, empty strings, trailing spaces, non-UTF-8 bytes. Synthetic tests catch rule errors; profiles catch data surprises.</p>
<p><strong>Do not redesign during conversion.</strong> Keep names and types faithful in the first copy so reconciliation is possible; rename and remodel in a later, separate step.</p>''',
    },
    'diagrams': [
        {'id': 'traps', 'title': 'Values that change silently',
         'caption': 'From the lab: each mapping warning, with the value test that proves it.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="tp-t tp-d" class="dg">
<title id="tp-t">Conversion traps</title>
<desc id="tp-d">Unbounded NUMBER to DECIMAL 38,10 loses digits. Oracle DATE to DATE loses the time. Time zone timestamps lose the offset. CHAR comparisons change. Empty strings were NULL in Oracle. DOUBLE gives 0.30000000000000004.</desc>
<g class="dg-txt"><text x="10" y="30">source</text><text x="230" y="30">naive target</text><text x="400" y="30">what changes</text></g>
<g class="dg-mut"><text x="10" y="58">NUMBER (unbounded)</text><text x="230" y="58">DECIMAL(38,10)</text><text x="400" y="58">0.000000123456789012 → 0.0000001235</text>
<text x="10" y="86">Oracle DATE</text><text x="230" y="86">DATE</text><text x="400" y="86">14:32:05 lost</text>
<text x="10" y="114">TIMESTAMP WITH TZ</text><text x="230" y="114">TIMESTAMP</text><text x="400" y="114">+02:00 offset lost</text>
<text x="10" y="142">CHAR(10)</text><text x="230" y="142">STRING</text><text x="400" y="142">"PX12" ≠ "PX12      "</text>
<text x="10" y="170">VARCHAR2 empty</text><text x="230" y="170">STRING</text><text x="400" y="170">NULL in Oracle, "" on Delta</text>
<text x="10" y="198">FLOAT money</text><text x="230" y="198">DOUBLE</text><text x="400" y="198">0.30000000000000004</text></g></svg>'''},
        {'id': 'flow', 'title': 'Conversion as a reviewed contract',
         'caption': 'Rules produce DDL and warnings; owners decide; tests prove.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="cf-t cf-d" class="dg">
<title id="cf-t">Conversion flow</title>
<desc id="cf-d">Source DDL and profiles go into mapping rules, which produce target DDL and warnings. Owners decide each warning and value tests verify the decisions.</desc>
<rect class="dg-box" x="10" y="35" width="130" height="50" rx="6"/><rect class="dg-acc" x="170" y="35" width="130" height="50" rx="6"/><rect class="dg-warn" x="330" y="35" width="130" height="50" rx="6"/><rect class="dg-box" x="490" y="35" width="140" height="50" rx="6"/>
<g class="dg-txt"><text x="20" y="65">DDL + profiles</text><text x="180" y="65">mapping rules</text><text x="340" y="65">warnings</text><text x="500" y="65">decisions + tests</text></g>
<g class="dg-line"><line x1="140" y1="60" x2="170" y2="60"/><line x1="300" y1="60" x2="330" y2="60"/><line x1="460" y1="60" x2="490" y2="60"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Convert Oracle and Teradata DDL to Delta and test the values behind each warning.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python types_lab.py</code>. Write a decision for each of the 11 warnings.',
            '<strong>Add</strong> a rule for <code>XMLTYPE</code> and <code>TIMESTAMP WITH LOCAL TIME ZONE</code>.',
            '<strong>Profile</strong> ten values of your own unbounded NUMBER column with <code>profile_decimal</code>.',
            '<strong>Add</strong> an option that trims CHAR values on load, and a test showing comparisons then match.',
            '<strong>Make</strong> <code>convert_ddl</code> keep NOT NULL constraints.',
            '<strong>Explain</strong> why mapping NUMBER(18,0) to BIGINT is safe and NUMBER(19,0) is not.',
        ],
        'code': [
            tested('typemap.py: rules, DDL conversion, value checks', 'types/typemap.py'),
            tested('types_lab.py', 'types/types_lab.py', 'types/types_lab'),
            tested('test_typemap.py', 'types/test_typemap.py'),
        ],
        'verify': ul('8 Oracle and 3 Teradata warnings.', 'RESERVE_RATE profiled as DECIMAL(22,18).', 'OPENED maps to TIMESTAMP_NTZ.', 'CHAR comparison: Oracle True, Spark False.'),
        'extend': ul('Generate a mapping report as CSV for owner sign-off.', 'Add checks for non-UTF-8 bytes in VARCHAR2 columns.'),
    },
    'scenarios': [
        {'id': 'sc-rates', 'title': 'Reserve rates rounded', 'industry': 'Insurance', 'kind': 'Precision', 'context': 'Unbounded NUMBER mapped to DECIMAL(38,10).', 'architecture': 'Oracle to Delta.', 'volume': 'Millions of rows.',
         'problem': 'Small rates lost digits.', 'symptoms': ul('Actuarial totals differ slightly.'), 'impact': 'Reserve differences.',
         'investigation': ol('Compared values at full precision.'), 'root_cause': 'Default scale too small.', 'mitigation': 'Reloaded the column.',
         'solution': 'Profile unbounded NUMBER columns and choose precision and scale per column.',
         'steps': ol('Profile.', 'Choose type.', 'Test.'), 'code': snippet('Profile', '''profile_decimal(values)   # (22, 18)''', 'python'),
         'alternatives': ul('Store as string temporarily.'), 'tradeoffs': 'Profiling effort.', 'validation': 'Exact value comparison.', 'monitoring': 'Reconciliation at full precision.',
         'interview': '"Unbounded NUMBER needs a decision."'},
        {'id': 'sc-midnight', 'title': 'Every claim opened at midnight', 'industry': 'Insurance', 'kind': 'Dates', 'context': 'Oracle DATE mapped to DATE.', 'architecture': 'Claims warehouse.', 'volume': 'Illustrative.',
         'problem': 'Time of day lost.', 'symptoms': ul('SLA reports wrong.'), 'impact': 'Service metrics broken.',
         'investigation': ol('Checked source values.'), 'root_cause': 'Oracle DATE includes time.', 'mitigation': 'Reloaded as TIMESTAMP_NTZ.',
         'solution': 'Map Oracle DATE to TIMESTAMP_NTZ; profile for time parts.',
         'steps': ol('Fix rule.', 'Reload.', 'Test.'), 'code': snippet('Check', '''SELECT count(*) FROM claim WHERE opened <> TRUNC(opened)   -- Oracle: rows with a time part''', 'sql'),
         'alternatives': ul('DATE plus separate time column.'), 'tradeoffs': 'None material.', 'validation': 'Time parts preserved.', 'monitoring': 'Profile checks.',
         'interview': '"Oracle DATE has a time."'},
        {'id': 'sc-empty', 'title': 'Queries that changed meaning', 'industry': 'Retail', 'kind': 'Semantics', 'context': 'Empty strings appeared after migration.', 'architecture': 'Oracle to Delta.', 'volume': 'Illustrative.',
         'problem': 'IS NULL filters missed rows.', 'symptoms': ul('Counts differ from Oracle reports.'), 'impact': 'Wrong segments.',
         'investigation': ol('Compared NULL counts.'), 'root_cause': 'Oracle stores empty string as NULL.', 'mitigation': 'Normalised on load.',
         'solution': 'Agree a rule (empty as NULL), apply it on load, and test NULL counts.',
         'steps': ol('Decide.', 'Normalise.', 'Reconcile NULLs.'), 'code': snippet('Normalise', '''SELECT nullif(status, '') AS status FROM staging''', 'sql'),
         'alternatives': ul('Fix queries instead.'), 'tradeoffs': 'Loses empty versus NULL distinction for new data.', 'validation': 'NULL counts equal.', 'monitoring': 'Empty-string checks.',
         'interview': '"In Oracle, empty is NULL."'},
    ],
    'questions': [
        Q(1, 'E', 'num', 'Conceptual', 'Map NUMBER(9), NUMBER(18,0) and NUMBER(14,2).', 'Digits.', 'INT, BIGINT, DECIMAL(14,2).', 'Basics.', 'DECIMAL everywhere.', 'DOUBLE.', 'INT, BIGINT, DECIMAL.'),
        Q(2, 'E', 'date', 'Multiple choice', 'Oracle DATE maps best to…', 'Time part.', 'TIMESTAMP_NTZ.', 'Semantics.', 'DATE plus time column.', 'DATE.', 'TIMESTAMP_NTZ.', '#concepts',
          options=['TIMESTAMP_NTZ', 'DATE', 'STRING', 'BIGINT'], answer=0),
        Q(3, 'E', 'money', 'Conceptual', 'Why not DOUBLE for money?', 'Binary.', 'Binary floating point cannot represent most decimals exactly; 0.1 + 0.2 is 0.30000000000000004.', 'Exactness.', 'Integers in cents.', 'DOUBLE.', 'Use DECIMAL.'),
        Q(4, 'E', 'max', 'Conceptual', 'What is Spark\'s DECIMAL precision limit?', 'Digits.', '38.', 'Limit.', 'Strings for wider values.', 'Assuming unlimited.', '38 digits.'),
        Q(5, 'I', 'coding', 'Coding', 'Check that a value fits DECIMAL(p,s).', 'Quantize.', "from decimal import Decimal, ROUND_HALF_UP\ndef fits(v, p, s):\n    q = Decimal(v).quantize(Decimal(1).scaleb(-s), rounding=ROUND_HALF_UP)\n    t = q.as_tuple()\n    return len(t.digits) - max(-t.exponent, 0) <= p - s, q != Decimal(v)", 'Validation.', 'Spark try_cast.', 'Ignoring rounding.', 'Integer digits and rounding.', '#lab',
          output='fits("1234.5", 5, 2) -> (False, True)'),
        Q(6, 'I', 'tz', 'Scenario', 'Two source rows have 03:30+02:00 and 01:30+00:00. What happens in Delta TIMESTAMP?', 'Instant.', 'Both become the same UTC instant; the offsets are lost unless stored separately.', 'Time zones.', 'Keep offset column.', 'Expecting offsets kept.', 'Same instant.', '#lab'),
        Q(7, 'I', 'char', 'Debugging', 'Joins on policy number lose rows after migration. Why?', 'Padding.', 'Source CHAR values are blank-padded and compared ignoring trailing spaces; Spark compares exactly.', 'Semantics.', 'Pad both sides.', 'Blaming keys.', 'Trim CHAR.', '#lab'),
        Q(8, 'I', 'empty', 'SQL', 'Normalise empty strings to NULL on load.', 'nullif.', "SELECT nullif(status, '') AS status FROM staging", 'Consistency.', 'CASE WHEN.', 'Leaving them.', 'nullif.', '#concepts',
          output="'' becomes NULL; 'open' stays 'open'."),
        Q(9, 'A', 'unbounded', 'Scenario', 'Values in an unbounded NUMBER reach 12 integer digits and 18 decimals. Type?', 'Profile.', 'DECIMAL(32,18) with two digits headroom (12 + 2 + 18); check it stays within 38.', 'Sizing.', 'Split into two columns.', 'DECIMAL(38,10).', 'Profiled DECIMAL.', '#lab'),
        Q(10, 'A', 'wide', 'Scenario', 'A Teradata DECIMAL(40,12) column. Options?', 'Over 38.', 'Profile: if values fit 38 digits, narrow; otherwise reduce scale with sign-off, or store as string with typed views.', 'Limits.', 'Scaled integers.', 'Silent truncation.', 'Profile and decide.', '#concepts'),
        Q(11, 'A', 'period', 'Configuration', 'How do you convert Teradata PERIOD(DATE)?', 'Two columns.', 'A begin and end pair with an end-exclusive convention documented, or a struct.', 'Structure.', 'String.', 'Losing exclusivity.', 'Begin and end.', '#concepts'),
        Q(12, 'A', 'case', 'Scenario', 'Teradata NOT CASESPECIFIC columns. Risk?', 'Collation.', 'Comparisons were case-insensitive; in Spark they are case-sensitive unless a collation or lower() is applied consistently.', 'Semantics.', 'Upper-case on load.', 'Ignoring it.', 'Case sensitivity.', '#concepts'),
        Q(13, 'X', 'contract', 'Architecture design', 'Design the conversion process for 4,000 tables.', 'Scale.', 'Rule-based DDL generation with warnings, profiling of risky columns, owner decisions in a versioned mapping, generated value tests, reconciliation using the same mapping.', 'Process.', 'Vendor converters.', 'Manual per table.', 'Rules, decisions, tests.', '#concepts'),
        Q(14, 'X', 'redesign', 'Open-ended', 'Should you rename and remodel during conversion?', 'Separate.', 'No: keep the first copy faithful so it can be reconciled; remodel in a later step.', 'Discipline.', 'Views with new names.', 'Changing everything at once.', 'Faithful first.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Use a vendor schema converter or your own rules?', 'Coverage.', 'Use tools (AWS SCT, Databricks migration tooling) for bulk and code; keep your own mapping contract and value tests either way.', 'Pragmatic.', 'Fully manual.', 'Trusting tools blindly.', 'Tool plus contract.', '#concepts'),
    ],
    'mistakes': [
        M('Default DECIMAL for unbounded NUMBER', 'Quick.', 'Silent rounding.', 'Profile.', 'Integer-only columns.'),
        M('Oracle DATE to DATE', 'Name match.', 'Lost times.', 'TIMESTAMP_NTZ.', 'Profiled date-only.'),
        M('Ignoring empty strings', 'Invisible.', 'Changed queries.', 'Normalise.', 'Non-Oracle sources.'),
        M('Remodelling during conversion', 'Saves a step.', 'Cannot reconcile.', 'Faithful first.', 'Retired tables.')],
    'decision': {'intro': 'How to handle each risky type?', 'rows': [
        ('Unbounded NUMBER', 'Profile, then DECIMAL(p,s)', 'Precision.'),
        ('Oracle DATE', 'TIMESTAMP_NTZ', 'Time part.'),
        ('TIMESTAMP WITH TZ', 'TIMESTAMP plus offset column if needed', 'Offset.'),
        ('CHAR', 'Trim on load', 'Comparisons.'),
        ('Empty VARCHAR2', 'Normalise to NULL', 'Semantics.')]},
    'assessment': {
        'quiz': [
            Z('Warn', 'How many Oracle warnings did the lab report?', ['8', '3', '11', '0'], 'Per column.'),
            Z('Lost', 'What did DECIMAL(38,10) do to 0.000000123456789012?', ['Rounded to 0.0000001235', 'Kept it', 'Overflowed', 'Made it NULL'], 'Scale 10.'),
            Z('Prof', 'Profiled type for RESERVE_RATE?', ['DECIMAL(22,18)', 'DECIMAL(38,10)', 'DOUBLE', 'DECIMAL(18,2)'], 'Headroom.'),
            Z('TZ', 'What is lost converting TIMESTAMP WITH TIME ZONE?', ['The original offset', 'The instant', 'The date', 'Nothing'], 'UTC.'),
            Z('Char', 'CHAR comparison in Spark…', ['Does not ignore trailing spaces', 'Ignores them', 'Errors', 'Is case-insensitive'], 'Exact.'),
            Z('Over', 'AMOUNT 1234567890123.40 in DECIMAL(14,2)…', ['Overflows', 'Fits', 'Rounds', 'Becomes 0'], 'Integer digits.')],
        'assignment': '<p>Take three real tables. Convert their DDL with rules, list warnings, profile risky columns, record a decision per warning, and write a value test proving each decision.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: mapping 3, profiling 2, decisions 3, tests 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Compiling is not converting.', 'Profile unbounded NUMBER.', 'Oracle DATE has time.', 'Offsets are lost.', 'CHAR pads; empty is NULL.', 'Faithful first copy.'],
        'terms': [('Precision', 'Total digits.'), ('Scale', 'Digits after the point.'), ('TIMESTAMP_NTZ', 'Timestamp without time zone.'), ('Blank padding', 'CHAR filled with spaces.'), ('Mapping contract', 'Reviewed type rules.')],
        'configs': [('MAX_P', 'typemap.py', 'DECIMAL limit'), ('headroom', 'profile_decimal', 'Spare integer digits'), ('dialect', 'map_type', 'Source system')],
        'practices': ['Warnings need owners.', 'Value tests per warning.', 'Version the mapping.', 'Reconcile at full precision.'],
        'talking': ['Compiling is not converting.', 'Oracle DATE has a time.', 'Unbounded NUMBER needs a decision.']},
    'references': [
        {'title': 'Apache Spark SQL data types', 'url': 'https://spark.apache.org/docs/latest/sql-ref-datatypes.html', 'version': '3.5', 'note': 'Target types.'},
        {'title': 'Oracle Database SQL Language Reference: data types', 'url': 'https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/Data-Types.html', 'version': '19c', 'note': 'Source types.'},
        {'title': 'Teradata Vantage data types and literals', 'url': 'https://docs.teradata.com/', 'version': 'current', 'note': 'Source types.'},
        {'title': 'Python decimal module', 'url': 'https://docs.python.org/3/library/decimal.html', 'version': '3.10+', 'note': 'Lab checks.'}],
}
