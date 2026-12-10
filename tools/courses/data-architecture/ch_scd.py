"""Chapter: Slowly changing dimensions, Types 0 to 6, implemented in SQL (Module 1, Advanced SQL and Enterprise
Data Modelling).

Written from the public Kimball Group technique descriptions of SCD types and general practice; explanations,
SQL, examples and diagrams are original. Lab code: tools/course_code/scd, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'slowly-changing-dimensions',
    'title': 'Slowly Changing Dimensions, Types 0 to 6, Implemented in SQL',
    'description': 'Keep dimension history correctly: SCD Types 0 to 6, idempotent Type 2 loads in SQL, '
                   'point-in-time joins, and as-was versus as-is reporting.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL. Lab tested with Python 3.10 and its bundled SQLite 3.40; MERGE examples are for '
                'PostgreSQL 15 or later and Delta Lake.',
    'lab_minutes': 65,
    'prerequisites': [
        'Dimensional modelling and conformed dimensions (previous chapters).',
        'UPDATE and INSERT ... SELECT; window functions.',
    ],
    'objectives': [
        'Choose an SCD type per attribute, not per table, from the business question.',
        'Implement Type 2 in set-based SQL: expire changed rows and insert new versions, idempotently.',
        'Implement Types 0, 1, 3 and the Type 6 hybrid alongside Type 2, and a Type 4 mini-dimension.',
        'Join facts to the version valid at the event date, and report "as was" or "as is" deliberately.',
        'Test dimension history: one current row, no overlaps, no gaps, every fact matched.',
    ],
    'why': '<p>Customers move, products are re-categorised, branches change region. Whether a report shows last '
           'year\'s sales under last year\'s region or this year\'s region is a business decision, and the '
           'dimension must be designed to support it. Getting it wrong produces numbers that change when nothing '
           'happened ("why did last year\'s North sales drop?") or that cannot reproduce what was reported.</p>'
           '<p>Slowly changing dimension (SCD) techniques are among the most asked-about topics in data '
           'engineering interviews and among the most often mis-implemented in production: duplicate current rows, '
           'overlapping date ranges, facts joined to the wrong version. This chapter implements each type in plain '
           'SQL, with tests that catch these failures.</p>',
    'roles': ['Senior Data Engineer', 'Analytics Engineer', 'Data Modeller', 'BI Developer', 'Data Architect'],
    'outcomes': [
        'A customer dimension with Type 0, 1, 2, 3 and 6 attributes maintained by five set-based statements.',
        'A Type 4 mini-dimension for a rapidly changing attribute.',
        'Idempotent re-runs, history checks and as-was versus as-is results that differ in a measured way.',
    ],
    'concepts': {
        'simple': '''
<p>A dimension attribute can change. The SCD types are the standard ways of responding:</p>
<ul>
<li><strong>Type 0, retain original:</strong> the value never changes after the first load (original segment,
date of first account opening).</li>
<li><strong>Type 1, overwrite:</strong> replace the old value; no history (a corrected email address).</li>
<li><strong>Type 2, add a new row:</strong> close the current row and insert a new version with its own surrogate
key and validity dates. Facts recorded before the change keep pointing to the old version. This is how history
is kept.</li>
<li><strong>Type 3, add a column:</strong> keep the previous value in a separate column on the current row
(previous segment). Only one step of history.</li>
<li><strong>Type 4, mini-dimension:</strong> move rapidly changing attributes (credit band, age band) into a separate
small dimension referenced directly by the fact, so the main dimension does not grow a row per change.</li>
<li><strong>Type 6:</strong> a combination of 1, 2 and 3 (1 + 2 + 3 = 6): Type 2 rows, plus a "current value"
column overwritten on every row, so the same table can report both as it was and as it is now.</li>
</ul>
<p>Type 5 combines a Type 4 mini-dimension with a Type 1 reference to the current mini-dimension row on the main
dimension; it appears less often.</p>''',
        'intermediate': '''
<p><strong>Choose per attribute.</strong> One dimension usually mixes types: date of birth Type 0, email Type 1,
segment and city Type 2, previous segment Type 3. Ask, for each attribute: "if it changes, should past facts be
reported under the old value or the new one?" Old value means Type 2; new value means Type 1; both means Type 6.</p>
<p><strong>Type 2 columns.</strong> Each version has a surrogate key, the natural key, <code>valid_from</code>,
<code>valid_to</code> and <code>is_current</code>. Use half-open ranges [valid_from, valid_to) with a high date
(9999-12-31) for the current row, so a date matches exactly one version.</p>
<p><strong>Type 2 load, set-based:</strong></p>
<ol>
<li>Compare staging with current rows; for natural keys whose Type 2 attributes changed, set
<code>valid_to</code> to the effective date and <code>is_current = 0</code>.</li>
<li>Insert a new current row for every staged natural key that now has no current row (new customers and the ones
just expired).</li>
</ol>
<p>Apply Type 1 updates to all rows of the natural key, and Type 6 "current" columns after the Type 2 step.</p>
<p><strong>Fact loading</strong> looks up the version valid on the fact's date: <code>d.customer_id =
f.customer_id AND f.txn_date &gt;= d.valid_from AND f.txn_date &lt; d.valid_to</code>. Joining on
<code>is_current = 1</code> instead assigns every historical fact to today's version, which silently turns Type 2
into Type 1 for reporting.</p>''',
        'advanced': '''
<p><strong>Idempotency.</strong> Pipelines re-run. Re-applying the same batch must change nothing: the expire step
should only act on rows whose attributes differ and whose <code>valid_from</code> is earlier than the batch date,
and the insert should only add rows for keys without a current row. The lab re-applies the last batch and gets an
identical table.</p>
<p><strong>Order.</strong> Batches must be applied in effective-date order. An older batch arriving after a newer
one is a late-arriving dimension change: it needs the current version split, not a new current row (see
<em>Temporal and bitemporal models; late-arriving facts and dimensions</em>). Detect it instead of letting a
Type 1 update regress a value.</p>
<p><strong>Change detection.</strong> Comparing many columns with <code>&lt;&gt;</code> misses NULL changes
(NULL &lt;&gt; 'x' is unknown). Use <code>IS DISTINCT FROM</code> where available, COALESCE with a sentinel, or a
hash of the Type 2 columns (a row hash) stored on the dimension.</p>
<p><strong>Effective date choice.</strong> The batch date is simple; a source change timestamp is more precise.
Business-effective dates (when the change applied) and system dates (when it was recorded) can differ; if both
matter, the dimension is bitemporal.</p>
<p><strong>MERGE.</strong> PostgreSQL 15 and later, SQL Server, Snowflake, BigQuery and Delta Lake support MERGE.
A single MERGE cannot both update and insert for the same source row, so a common Type 2 pattern stages the
changed keys twice (once to expire, once to insert) with a union, or runs the expire and insert as two statements in
one transaction.</p>''',
        'architect': '''
<p>SCD design is a contract between the data model and the business:</p>
<ul>
<li><strong>Document the type of every attribute</strong> in the dimension's specification and the catalogue,
with the business reason. Reports and semantic layers rely on it.</li>
<li><strong>Decide as-was or as-is per metric</strong>, not per dashboard. Regulatory reporting is usually as-was
(reproducible); commercial analysis is often as-is ("current region's performance over time"). A Type 6 column or a
current-row view lets one dimension serve both.</li>
<li><strong>Watch growth.</strong> Type 2 on a rapidly changing attribute multiplies rows (one per change per
customer). Move such attributes to a mini-dimension (Type 4), or to a periodic snapshot fact if they behave like
measures.</li>
<li><strong>Treat Type 0 corrections as governed events.</strong> In the lab, a batch "corrects" Ben\'s date of
birth and the Type 0 column ignores it. That is correct behaviour, but a genuine correction needs a deliberate,
audited fix, which should be a documented procedure.</li>
</ul>
<p>Snapshots of whole dimensions (a full copy per day) are a valid alternative on cheap storage, especially with
lakehouse time travel, but they make point-in-time joins and change analysis harder and storage grows with
dimension size times days.</p>''',
    },
    'diagrams': [
        {
            'id': 'type2-versions',
            'title': 'Type 2 versions and a point-in-time join',
            'caption': 'Asha\'s three versions from the lab. Each transaction joins to the version whose half-open '
                       'range contains its date.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="t2-t t2-d" class="dg">
<title id="t2-t">Type 2 versions of one customer and the transactions joined to them</title>
<desc id="t2-d">Version key 1, Mass and Leeds, valid 1 January to 1 February. Version key 3, Affluent and Leeds, valid 1 February to 1 March. Version key 4, Affluent and London, valid from 1 March. Transactions on 15 January, 10 February and 5 March join to keys 1, 3 and 4.</desc>
<line class="dg-line" x1="20" y1="70" x2="620" y2="70"/>
<rect class="dg-box" x="20" y="40" width="200" height="30" rx="4"/><text class="dg-txt" x="120" y="60" text-anchor="middle">key 1: Mass, Leeds</text>
<rect class="dg-acc" x="220" y="40" width="190" height="30" rx="4"/><text class="dg-txt" x="315" y="60" text-anchor="middle">key 3: Affluent, Leeds</text>
<rect class="dg-warn" x="410" y="40" width="210" height="30" rx="4"/><text class="dg-txt" x="515" y="60" text-anchor="middle">key 4: Affluent, London</text>
<g class="dg-mut"><text x="20" y="30">01-01</text><text x="205" y="30">02-01</text><text x="395" y="30">03-01</text><text x="560" y="30">9999-12-31</text></g>
<g class="dg-box"><rect x="80" y="120" width="90" height="40" rx="4"/><rect x="270" y="120" width="90" height="40" rx="4"/><rect x="450" y="120" width="90" height="40" rx="4"/></g>
<g class="dg-txt"><text x="125" y="138" text-anchor="middle">01-15: 100</text><text x="315" y="138" text-anchor="middle">02-10: 250</text><text x="495" y="138" text-anchor="middle">03-05: 400</text></g>
<g class="dg-mut"><text x="125" y="154" text-anchor="middle">key 1</text><text x="315" y="154" text-anchor="middle">key 3</text><text x="495" y="154" text-anchor="middle">key 4</text></g>
<g class="dg-line"><line x1="125" y1="120" x2="125" y2="72"/><line x1="315" y1="120" x2="315" y2="72"/><line x1="495" y1="120" x2="495" y2="72"/></g>
<text class="dg-mut" x="20" y="194">Join: txn_date &gt;= valid_from AND txn_date &lt; valid_to. Never join history on is_current = 1.</text>
</svg>''',
        },
        {
            'id': 'types-table',
            'title': 'What each type does when Asha moves from Mass to Affluent',
            'caption': 'One change, five behaviours. Type 6 keeps the Type 2 rows and adds a current value on '
                       'every row.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="ty-t ty-d" class="dg">
<title id="ty-t">Effect of SCD types on one segment change</title>
<desc id="ty-d">Type 0: original segment stays Mass. Type 1: the single row now says Affluent. Type 2: old row Mass expired, new row Affluent current. Type 3: current row Affluent with previous segment Mass. Type 6: Type 2 rows, each with current segment Affluent.</desc>
<g class="dg-txt"><text x="20" y="30">Type 0</text><text x="20" y="66">Type 1</text><text x="20" y="102">Type 2</text><text x="20" y="152">Type 3</text><text x="20" y="188">Type 6</text></g>
<rect class="dg-box" x="100" y="14" width="200" height="26" rx="4"/><text class="dg-mut" x="110" y="32">original_segment: Mass</text>
<rect class="dg-box" x="100" y="50" width="200" height="26" rx="4"/><text class="dg-mut" x="110" y="68">segment: Affluent (Mass lost)</text>
<rect class="dg-box" x="100" y="86" width="200" height="26" rx="4"/><text class="dg-mut" x="110" y="104">Mass, valid to 02-01</text>
<rect class="dg-acc" x="310" y="86" width="200" height="26" rx="4"/><text class="dg-mut" x="320" y="104">Affluent, current</text>
<rect class="dg-acc" x="100" y="136" width="300" height="26" rx="4"/><text class="dg-mut" x="110" y="154">segment Affluent, previous_segment Mass</text>
<rect class="dg-box" x="100" y="172" width="200" height="26" rx="4"/><text class="dg-mut" x="110" y="190">Mass | current: Affluent</text>
<rect class="dg-acc" x="310" y="172" width="200" height="26" rx="4"/><text class="dg-mut" x="320" y="190">Affluent | current: Affluent</text>
</svg>''',
        },
        {
            'id': 'as-was-is',
            'title': 'As was versus as is',
            'caption': 'Spend by segment from the lab. As was uses the Type 2 version on the transaction date; as '
                       'is uses the Type 6 current segment. Asha\'s January 100 moves from Mass to Affluent.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="aw-t aw-d" class="dg">
<title id="aw-t">As-was and as-is totals</title>
<desc id="aw-d">As was: Affluent 650, Mass 250, Private 700. As is: Affluent 750, Mass 150, Private 700. The total is the same, 1600.</desc>
<text class="dg-txt" x="20" y="24">as was</text><text class="dg-txt" x="20" y="104">as is</text>
<rect class="dg-acc" x="100" y="10" width="162" height="22" rx="3"/><text class="dg-txt" x="108" y="26">Affluent 650</text>
<rect class="dg-box" x="100" y="36" width="62" height="22" rx="3"/><text class="dg-txt" x="170" y="52">Mass 250</text>
<rect class="dg-warn" x="100" y="62" width="175" height="22" rx="3"/><text class="dg-txt" x="108" y="78">Private 700</text>
<rect class="dg-acc" x="100" y="90" width="187" height="22" rx="3"/><text class="dg-txt" x="108" y="106">Affluent 750</text>
<rect class="dg-box" x="100" y="116" width="37" height="22" rx="3"/><text class="dg-txt" x="145" y="132">Mass 150</text>
<rect class="dg-warn" x="100" y="142" width="175" height="22" rx="3"/><text class="dg-txt" x="108" y="158">Private 700</text>
<text class="dg-mut" x="360" y="70">Totals equal (1,600).</text><text class="dg-mut" x="360" y="90">Only the attribution moves.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Maintain a customer dimension with Types 0, 1, 2, 3 and 6 and a Type 4 mini-dimension using '
                'set-based SQL, prove re-runs are harmless, and compare as-was with as-is reporting.',
        'setup': '<p>Python 3.9 or later; nothing to install. All SQL is in <code>scd_lab.py</code> as plain '
                 'statements you can copy to another engine. The customers are invented.</p>',
        'steps': [
            '<strong>Read the batches.</strong> February: Asha becomes Affluent, Ben changes email. March: Asha '
            'moves to London, Ben\'s date of birth is "corrected", Chen is new.',
            '<strong>Read the five statements in APPLY</strong>: Type 1 overwrite, Type 2 expire, Type 2 insert '
            '(carrying Type 0 and computing Type 3), Type 6 update, Type 4 mini-dimension.',
            '<strong>Run it.</strong> <code>python scd_lab.py</code> and read the dimension: Asha has three versions.',
            '<strong>Re-run.</strong> The March batch is applied again: nothing changes.',
            '<strong>Checks.</strong> One current row, no overlaps, no gaps, every fact matched.',
            '<strong>Compare</strong> as-was and as-is totals, then the credit band per transaction from the '
            'mini-dimension.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_scd.py</code>.',
        ],
        'code': [
            {'title': 'scd_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'scd/scd_lab.py',
             'output': 'scd/scd_lab'},
            {'title': 'test_scd.py', 'lang': 'python', 'status': 'tested', 'file': 'scd/test_scd.py'},
        ],
        'verify': '''<ul>
<li>Asha: Mass/Leeds, Affluent/Leeds, Affluent/London; previous_segment Mass on the last two; current_segment
Affluent on all three.</li>
<li>Ben: one row, email updated, date of birth unchanged.</li>
<li>All four checks 0; re-run unchanged.</li>
<li>As was: Affluent 650, Mass 250, Private 700. As is: Affluent 750, Mass 150, Private 700.</li>
<li>Customer rows: 5, although credit bands changed.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a batch that sets Asha\'s city to NULL. Does the expire step detect it? Fix it with a NULL-safe
comparison.</li>
<li>Apply the February batch again after March. What happens to email? Add a guard that rejects batches older than
the latest applied.</li>
<li>Rewrite the Type 2 step as a single PostgreSQL MERGE using a union of changed keys.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-history-rewritten',
            'title': 'Last year\'s regional sales changed after a reorganisation',
            'industry': 'Retail',
            'kind': 'Reporting incident',
            'context': 'A retailer moved forty stores from the North region to a new Central region.',
            'architecture': 'Store dimension with region as a Type 1 attribute.',
            'volume': 'Illustrative: a few hundred stores, years of daily sales.',
            'problem': 'Last year\'s North sales in the annual report differ from the figure published last year.',
            'symptoms': '<ul><li>Historic totals by region change after the reorganisation.</li></ul>',
            'impact': 'Published figures cannot be reproduced; managers\' targets disputed.',
            'investigation': '<ol><li>Find region overwritten in place.</li><li>Confirm the business wants both views.'
                             '</li></ol>',
            'root_cause': 'Region was Type 1, but the business needed history.',
            'mitigation': 'Recreate last year\'s mapping from an archived extract.',
            'solution': 'Make region Type 2 with a Type 6 current_region column; report published figures as was and '
                        'trend analysis as is.',
            'steps': '<ol><li>Backfill versions from archives.</li><li>Add current_region.</li><li>Define metrics '
                     'explicitly as was or as is.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'As-is view over a Type 2 dimension',
                     'src': '''CREATE VIEW dim_store_as_is AS
SELECT s.store_key, s.store_code, c.region AS region
FROM dim_store s
JOIN dim_store c ON c.store_code = s.store_code AND c.is_current = 1;'''},
            'alternatives': '<ul><li>Type 3 previous_region: only one step back.</li></ul>',
            'tradeoffs': 'Type 2 plus 6 grows rows slightly and needs metric discipline.',
            'validation': 'Last year\'s published totals reproduced as was.',
            'monitoring': 'Changes to regions logged and reviewed.',
            'interview': '"Region was overwritten, so history moved. We made it Type 2 with a Type 6 current column '
                         'and defined each metric as was or as is."',
        },
        {
            'id': 'sc-duplicate-current',
            'title': 'Duplicate current rows after a pipeline retry',
            'industry': 'Insurance',
            'kind': 'Data quality incident',
            'context': 'An insurer\'s policyholder dimension is Type 2.',
            'architecture': 'Nightly job inserts new versions, then expires old ones, in two transactions.',
            'volume': 'Illustrative: millions of policyholders, thousands of changes a night.',
            'problem': 'Claims counts doubled for some policyholders.',
            'symptoms': '<ul><li>Two current rows for the same natural key.</li><li>The job had failed after the '
                        'insert and was retried.</li></ul>',
            'impact': 'Inflated claims frequency in pricing analysis.',
            'investigation': '<ol><li>Run the one-current-row check.</li><li>Trace to the retry.</li></ol>',
            'root_cause': 'Non-idempotent steps in the wrong order and in separate transactions.',
            'mitigation': 'Delete the duplicates, keeping the earliest new version.',
            'solution': 'Expire first, then insert where no current row exists, in one transaction; add the '
                        'history checks as blocking tests.',
            'steps': '<ol><li>Reorder and wrap in a transaction.</li><li>Add checks.</li><li>Test by killing the '
                     'job mid-run.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Blocking history checks',
                     'src': '''-- each must return 0 or the load fails
SELECT COUNT(*) FROM (SELECT policyholder_id FROM dim_policyholder
                      WHERE is_current = 1 GROUP BY 1 HAVING COUNT(*) > 1) d;
SELECT COUNT(*) FROM dim_policyholder a JOIN dim_policyholder b
  ON a.policyholder_id = b.policyholder_id AND a.policyholder_key < b.policyholder_key
 AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to;'''},
            'alternatives': '<ul><li>MERGE-based load in one statement.</li></ul>',
            'tradeoffs': 'Transactions and checks add little time and prevent silent corruption.',
            'validation': 'Kill-and-retry test produces identical results.',
            'monitoring': 'Checks on every load.',
            'interview': '"A retry after a partial failure created duplicate current rows. I made the load '
                         'idempotent (expire, then insert where none is current) in one transaction and made the '
                         'history checks blocking."',
        },
        {
            'id': 'sc-row-explosion',
            'title': 'A customer dimension that grew a row per day',
            'industry': 'Telecommunications',
            'kind': 'Performance and design',
            'context': 'An operator tracked customers\' monthly usage band as a Type 2 attribute.',
            'architecture': 'Customer dimension with usage band recalculated daily.',
            'volume': 'Illustrative: millions of customers; usage band changes often.',
            'problem': 'The dimension grew many times faster than the customer base; joins slowed.',
            'symptoms': '<ul><li>Most versions differ only in usage band.</li></ul>',
            'impact': 'Slow reports; storage growth.',
            'investigation': '<ol><li>Count versions per customer by changed attribute.</li></ol>',
            'root_cause': 'A rapidly changing, measure-like attribute treated as Type 2.',
            'mitigation': 'Stop versioning on usage band.',
            'solution': 'Move usage band to a Type 4 mini-dimension referenced by facts, or record usage in a '
                        'periodic snapshot fact.',
            'steps': '<ol><li>Create the mini-dimension.</li><li>Add its key to facts.</li><li>Collapse redundant '
                     'versions.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Mini-dimension of band combinations',
                     'src': '''CREATE TABLE dim_usage_profile (
    usage_profile_key INTEGER PRIMARY KEY,
    data_band TEXT, call_band TEXT, roaming_flag TEXT,
    UNIQUE (data_band, call_band, roaming_flag));'''},
            'alternatives': '<ul><li>Usage as a measure in a monthly snapshot.</li></ul>',
            'tradeoffs': 'Mini-dimensions keep the main dimension stable but add a key to facts.',
            'validation': 'Version count per customer drops; reports unchanged.',
            'monitoring': 'Versions per customer per month.',
            'interview': '"A rapidly changing band was Type 2, so the dimension exploded. We moved it to a '
                         'mini-dimension referenced by the facts."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['types'], 'format': 'Conceptual',
         'q': 'Describe SCD Types 0, 1, 2 and 3 in one sentence each.',
         'hint': 'Retain, overwrite, add row, add column.',
         'solution': 'Type 0 keeps the original value; Type 1 overwrites with no history; Type 2 adds a new row '
                     'version with validity dates; Type 3 keeps the previous value in an extra column.',
         'why': 'They trade history against simplicity.', 'alternatives': 'Types 4 to 6 combine these ideas.',
         'mistakes': 'Choosing one type for a whole table.', 'interview': 'Retain, overwrite, version, previous column.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['type2'], 'format': 'Multiple choice',
         'q': 'Which columns are typical of a Type 2 dimension row?',
         'options': ['previous_value only', 'valid_from, valid_to, is_current and a surrogate key per version',
                     'A load timestamp only', 'None'], 'answer': 1, 'hint': 'Versions.',
         'solution': 'Each version has its own surrogate key and validity.', 'why': 'Facts point to versions.',
         'alternatives': 'A version number column.', 'mistakes': 'Reusing the surrogate key across versions.',
         'interview': 'Surrogate per version, validity range, current flag.', 'related': ['#diagrams']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['type6'], 'format': 'Conceptual',
         'q': 'What problem does Type 6 solve?',
         'hint': 'Both views from one table.',
         'solution': 'It supports as-was reporting (Type 2 versions) and as-is reporting (a current value column '
                     'overwritten on every version) from the same dimension.',
         'why': 'Business needs both views.', 'alternatives': 'A current-row view joined by natural key.',
         'mistakes': 'Using is_current joins for history.', 'interview': 'Type 6 gives as-was and as-is together.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['choice'], 'format': 'Scenario',
         'q': 'For a customer dimension, choose a type for: date of birth, email, segment, and a "first segment '
              'ever" attribute.',
         'hint': 'Should old facts show the old value?',
         'solution': 'Date of birth: Type 0 (or Type 1 for corrections, by policy). Email: Type 1. Segment: Type 2 '
                     '(or 6). First segment: Type 0.',
         'why': 'Each attribute has its own history need.', 'alternatives': 'Segment Type 3 if one step is enough.',
         'mistakes': 'Type 2 on email, creating versions for corrections.', 'interview': 'Type per attribute, '
                                                                                         'from the business question.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['point-in-time'], 'format': 'SQL',
         'q': 'Using the lab dimension, return each customer\'s segment and city valid on 2026-02-15.',
         'hint': 'Half-open range.',
         'solution': '''SELECT customer_id, segment, city
FROM dim_customer
WHERE '2026-02-15' >= valid_from AND '2026-02-15' < valid_to
ORDER BY customer_id;''',
         'output': '''customer_id  segment   city
-----------  --------  -----
C1           Affluent  Leeds
C2           Mass      York''',
         'why': 'Exactly one version per customer contains the date; Chen did not exist yet.',
         'alternatives': 'BETWEEN with inclusive end dates, which needs valid_to set to the day before.',
         'mistakes': 'Mixing inclusive and exclusive ends.', 'interview': 'Half-open ranges give exactly one version.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['change-detection'], 'format': 'Debugging',
         'q': 'A customer\'s city changed from \'Leeds\' to NULL, but no new Type 2 version was created. Why?',
         'hint': 'Three-valued logic.',
         'solution': "'Leeds' <> NULL is unknown, so the change test is not true. Use IS DISTINCT FROM, "
                     "COALESCE with a sentinel, or compare row hashes.",
         'why': 'NULL comparisons are never true.', 'alternatives': 'Hash of normalised Type 2 columns.',
         'mistakes': 'Sentinels that can appear in real data.', 'interview': 'NULL-safe change detection.',
         'related': ['advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['history'], 'format': 'SQL',
         'q': 'List every segment change in the lab dimension with the old value, new value and date.',
         'hint': 'LAG over versions.',
         'solution': '''WITH v AS (
    SELECT customer_id, segment, valid_from,
           LAG(segment) OVER (PARTITION BY customer_id ORDER BY valid_from) AS prev_segment
    FROM dim_customer
)
SELECT customer_id, prev_segment, segment, valid_from AS changed_on
FROM v
WHERE prev_segment <> segment
ORDER BY customer_id, changed_on;''',
         'output': '''customer_id  prev_segment  segment   changed_on
-----------  ------------  --------  ----------
C1           Mass          Affluent  2026-02-01''',
         'why': 'Asha\'s March version changed city, not segment, so it is excluded.',
         'alternatives': 'Type 3 previous_segment for the latest change only.',
         'mistakes': 'Counting every version as a segment change.',
         'interview': 'LAG across versions shows attribute-level changes.',
         'related': ['advanced-sql-data-modelling/analytical-sql-ctes-windows']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['fact-lookup'], 'format': 'Debugging',
         'q': 'After a customer changes segment, last year\'s spend by segment changes too. The dimension is Type 2. '
              'What is wrong?',
         'hint': 'How are facts joined?',
         'solution': 'Facts are joined on natural key with is_current = 1 (or their keys were re-looked-up '
                     'against current rows), so history uses today\'s version. Store the version\'s surrogate key '
                     'on the fact at load time, using a point-in-time lookup.',
         'why': 'The fact must point to the version valid when it happened.',
         'alternatives': 'Point-in-time join at query time on natural key and dates.',
         'mistakes': 'Re-keying facts on every load.', 'interview': 'Facts store the version key from a '
                                                                   'point-in-time lookup.',
         'related': ['#diagrams']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['idempotency'], 'format': 'Architecture design',
         'q': 'Design a Type 2 load that is safe to re-run after a failure at any point.',
         'hint': 'Order, conditions, transactions.',
         'solution': 'Within one transaction: expire current rows whose tracked attributes differ and whose '
                     'valid_from is before the effective date; insert new current rows only for natural keys with '
                     'no current row; then apply Type 1 and Type 6 updates. Guard against batches older than the '
                     'latest applied. Run history checks before committing.',
         'why': 'Each step\'s condition makes a repeat a no-op.', 'alternatives': 'MERGE with staged union.',
         'mistakes': 'Insert before expire in separate transactions.',
         'interview': 'Conditional expire, insert-where-none-current, one transaction, checks.',
         'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['merge'], 'format': 'Configuration',
         'q': 'Why can a single MERGE not implement Type 2 directly, and what is the usual workaround?',
         'hint': 'One source row, two actions.',
         'solution': 'A changed source row must both update (expire) the current target row and insert a new one; '
                     'MERGE applies one action per matched source row. Stage changed rows twice: once with the '
                     'natural key (matches, expires) and once with a NULL merge key (never matches, inserts).',
         'why': 'MERGE matches each source row once.', 'alternatives': 'Two statements in one transaction.',
         'mistakes': 'Expecting MERGE to insert after updating the same row.',
         'interview': 'Union the changes twice: one copy to expire, one to insert.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['type4'], 'format': 'Technology selection',
         'q': 'When would you use a Type 4 mini-dimension rather than Type 2?',
         'hint': 'Change frequency.',
         'solution': 'For attributes that change often (bands, scores, demographics refreshed monthly) and are '
                     'used for grouping. Moving them out keeps the main dimension small; facts reference the '
                     'mini-dimension directly, preserving history.',
         'why': 'Type 2 on volatile attributes multiplies rows.', 'alternatives': 'A periodic snapshot fact.',
         'mistakes': 'Versioning the whole customer for a score change.',
         'interview': 'Volatile attributes go in a mini-dimension.', 'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['late-change'], 'format': 'Scenario',
         'q': 'A change effective 2026-02-15 arrives after the 2026-03-01 version was created. What must happen?',
         'hint': 'Split a historical version.',
         'solution': 'Split the version valid on 2026-02-15: end it at 02-15, insert a version from 02-15 to 03-01 '
                     'with the change, and decide whether the 03-01 version inherits it. Re-point facts dated from '
                     '02-15 to 03-01. This is a late-arriving dimension change.',
         'why': 'Validity ranges must stay contiguous and correct.',
         'alternatives': 'Rebuild the customer\'s history from a full change log.',
         'mistakes': 'Inserting it as a new current row.', 'interview': 'Split the covering version and re-point '
                                                                         'affected facts.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['governance'], 'format': 'Architecture design',
         'q': 'Finance needs reproducible as-was figures; sales leadership wants as-is trends. Design the dimension '
              'and metric layer.',
         'hint': 'Type 6 and metric definitions.',
         'solution': 'Type 2 history with Type 6 current columns (or a current view); metrics defined with an '
                     'explicit attribution mode; finance metrics as-was and certified; sales metrics as-is; '
                     'labels on reports; tests that as-was totals equal as-is totals (only attribution differs).',
         'why': 'Both are legitimate and must be explicit.', 'alternatives': 'Two separate marts.',
         'mistakes': 'Letting each dashboard pick implicitly.',
         'interview': 'One dimension, two attribution modes, declared per metric.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['lakehouse'], 'format': 'Technology selection',
         'q': 'With lakehouse time travel available, do you still need Type 2 dimensions?',
         'hint': 'Retention and point-in-time joins.',
         'solution': 'Usually yes. Time travel is bounded by retention and vacuum settings, is designed for '
                     'recovery and audit rather than routine point-in-time joins, and gives table states at commit '
                     'times, not business-effective dates. Type 2 gives explicit, queryable business history.',
         'why': 'Business time differs from commit time.', 'alternatives': 'Daily dimension snapshots.',
         'mistakes': 'Relying on time travel for multi-year history.',
         'interview': 'Time travel is commit history; Type 2 is business history.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['type0'], 'format': 'Open-ended',
         'q': 'A Type 0 attribute (date of birth) is genuinely wrong. How should it be corrected?',
         'hint': 'Governed correction.',
         'solution': 'Through a documented correction procedure: approved request, audited update of the '
                     'attribute on all versions (or a corrected-value attribute), recorded reason and date, and '
                     'communication if published figures change. Pipelines must not silently overwrite Type 0.',
         'why': 'Type 0 protects against accidental changes, not against legitimate corrections.',
         'alternatives': 'A bitemporal attribute with recorded corrections.',
         'mistakes': 'Changing the type to 1 to let the correction through.',
         'interview': 'Type 0 corrections are governed, audited events.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Joining history on is_current', 'why': 'All past facts take today\'s values.',
         'detect': 'Historic totals change when attributes change.', 'instead': 'Point-in-time lookups at load.',
         'caveat': 'As-is reports may use current values deliberately.'},
        {'title': 'Non-idempotent loads', 'why': 'Retries create duplicate current rows.',
         'detect': 'One-current-row check fails.', 'instead': 'Conditional steps in one transaction.',
         'caveat': 'None.'},
        {'title': 'NULL-blind change detection', 'why': 'Changes to or from NULL are missed.',
         'detect': 'Missing versions for NULL changes.', 'instead': 'IS DISTINCT FROM or row hashes.',
         'caveat': 'None.'},
        {'title': 'Type 2 on volatile attributes', 'why': 'Row explosion.',
         'detect': 'Many versions per key.', 'instead': 'Mini-dimension or snapshot fact.',
         'caveat': 'Regulatory needs may justify fine-grained history.'},
    ],
    'decision': {
        'intro': 'Choose per attribute by the reporting need.',
        'rows': [
            ('Value must never change', 'Type 0', 'Original value protected.'),
            ('Corrections, no history needed', 'Type 1', 'Simple overwrite.'),
            ('History needed (as was)', 'Type 2', 'Versioned rows.'),
            ('One step of history on the current row', 'Type 3', 'Previous value column.'),
            ('Volatile grouping attribute', 'Type 4 mini-dimension', 'Avoids row explosion.'),
            ('Both as was and as is', 'Type 6', 'Versions plus current column.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, how many versions does Asha have?', 'options': ['1', '2', '3', '4'], 'answer': 2,
             'explain': 'Segment change, then city change.', 'topic': 'Lab'},
            {'q': 'Type 6 combines:', 'options': ['Types 1, 2 and 3', 'Types 0 and 4', 'Types 2 and 4', 'Types 1 '
                                                                                                    'and 5'],
             'answer': 0, 'explain': '1 + 2 + 3.', 'topic': 'Types'},
            {'q': 'Which range convention makes each date match one version?',
             'options': ['Inclusive both ends', 'Half-open [from, to)', 'Open both ends', 'Start only'], 'answer': 1,
             'explain': 'No overlap or gap.', 'topic': 'Ranges'},
            {'q': 'Why did Ben\'s date of birth not change in the lab?',
             'options': ['A bug', 'It is a Type 0 attribute', 'The batch failed', 'It is Type 3'], 'answer': 1,
             'explain': 'Type 0 keeps the original.', 'topic': 'Type 0'},
            {'q': 'As-was and as-is totals over all segments are:',
             'options': ['Always different', 'Equal; only attribution differs', 'Unrelated', 'Zero'], 'answer': 1,
             'explain': 'Same facts, different grouping.', 'topic': 'Reporting'},
            {'q': 'A rapidly changing band should usually be:',
             'options': ['Type 2', 'In a Type 4 mini-dimension', 'Type 0', 'Dropped'], 'answer': 1,
             'explain': 'Avoids row explosion.', 'topic': 'Type 4'},
        ],
        'assignment': '<p>Design a product dimension for a retailer with at least six attributes, assign an SCD '
                      'type to each with a reason, implement it by adapting the lab\'s statements, apply three '
                      'batches including a NULL change and a re-run, and show as-was and as-is sales by category.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: type choices 2, implementation 3, NULL and re-run '
                   'handling 2, checks 1, as-was and as-is 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Choose the type per attribute.', 'Type 2: expire then insert where none current.',
                  'Half-open ranges with a high date.', 'Facts store the version key.', 'Re-runs must be no-ops.',
                  'Type 6 serves as was and as is.', 'Volatile attributes go to a mini-dimension.'],
        'terms': [('SCD', 'Slowly changing dimension technique.'), ('As was', 'Facts under the attribute value '
                  'at the time.'), ('As is', 'Facts under the current value.'), ('Mini-dimension', 'Separate small '
                  'dimension for volatile attributes.'), ('Row hash', 'Hash of tracked columns for change detection.')],
        'configs': [('valid_to high date', '9999-12-31', 'Current rows'), ('is_current', '1 or 0', 'One per key'),
                    ('IS DISTINCT FROM', 'NULL-safe compare', 'PostgreSQL and others'),
                    ('MERGE', 'Set-based upsert', 'PostgreSQL 15+, Delta Lake, warehouses')],
        'practices': ['Make history checks blocking.', 'Apply batches in order.', 'Document types in the catalogue.',
                      'Define metrics as was or as is.'],
        'talking': ['Choose by the question, per attribute.', 'Never join history on is_current.',
                    'A re-run must change nothing.'],
    },
    'references': [
        {'title': 'Kimball Group: Dimensional Modeling Techniques (slowly changing dimension types)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Types 0 to 7 described by the Kimball Group.'},
        {'title': 'PostgreSQL documentation: MERGE', 'url': 'https://www.postgresql.org/docs/current/sql-merge.html',
         'version': 'PostgreSQL 15 and later', 'note': 'MERGE semantics.'},
        {'title': 'Delta Lake documentation: Upsert into a table using merge (SCD Type 2 example)',
         'url': 'https://docs.delta.io/latest/delta-update.html', 'version': 'Delta Lake 3.x',
         'note': 'MERGE in the lakehouse.'},
        {'title': 'dbt documentation: Snapshots', 'url': 'https://docs.getdbt.com/docs/build/snapshots',
         'version': 'dbt 1.8+', 'note': 'Type 2 history maintained by a transformation tool.'},
    ],
}
