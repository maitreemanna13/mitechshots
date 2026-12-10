"""Chapter: Temporal and bitemporal models; late-arriving facts and dimensions (Module 1, Advanced SQL and
Enterprise Data Modelling).

Written from general temporal-database practice and the public descriptions of SQL:2011 temporal features;
explanations, SQL, examples and diagrams are original. Lab code: tools/course_code/temporal, run by
tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'temporal-bitemporal-late-data',
    'title': 'Temporal and Bitemporal Models; Late-Arriving Facts and Dimensions',
    'description': 'Separate business time from record time, answer "what did we know then", and handle '
                   'late facts, inferred members and late dimension changes.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL. Lab tested with Python 3.10 and its bundled SQLite 3.40. Built-in temporal '
                'table features differ by engine; see the references.',
    'lab_minutes': 75,
    'prerequisites': [
        'Slowly changing dimensions and fact table types (previous chapters).',
        'Half-open date ranges and interval overlap tests.',
    ],
    'objectives': [
        'Distinguish valid time (business) from transaction or record time (system), and know when you need both.',
        'Maintain a bitemporal table with retroactive corrections, without deleting or overwriting history.',
        'Answer "what was true on date D, as known on date K" and reproduce a past report exactly.',
        'Load late-arriving facts with point-in-time lookups and early-arriving facts with inferred members.',
        'Apply a late dimension change by splitting a version and re-pointing affected facts.',
    ],
    'why': '<p>Data arrives late, and facts about the past change. A transaction posts three weeks after it '
           'happened; a customer\'s segment is corrected retroactively; a payment arrives before the customer '
           'record that it belongs to. Pipelines that assume data arrives on time, in order and correct produce '
           'reports that silently change, cannot be reproduced, or drop rows.</p>'
           '<p>Regulated industries add a harder requirement: show exactly what a report said when it was '
           'published, and separately what we now know to be true. That requires two time axes. This chapter '
           'builds both: a bitemporal table, and the three late-data patterns every warehouse needs.</p>',
    'roles': ['Data Architect', 'Principal Data Engineer', 'Data Modeller', 'Regulatory Reporting Engineer'],
    'outcomes': [
        'A bitemporal table that reproduces a February view after a March correction.',
        'Fact loading that handles late facts, unknown customers and late dimension changes, with checks.',
        'Measured effects: one fact re-pointed, spend moving between segments with the total unchanged.',
    ],
    'concepts': {
        'simple': '''
<p>There are two different "whens" for any piece of data:</p>
<ul>
<li><strong>Valid time</strong> (business or application time): when it was true in the real world. "Asha was
Affluent from 20 January."</li>
<li><strong>Record time</strong> (transaction or system time): when the database knew it. "We recorded that on 10
March."</li>
</ul>
<p>A <strong>Type 2 dimension</strong> tracks valid time. An audit log or a system-versioned table tracks record
time. A <strong>bitemporal</strong> table tracks both, so it can answer "what did we think on 28 February about
25 January?" as well as "what do we know now about 25 January?".</p>
<p><strong>Late-arriving data</strong> comes in three forms:</p>
<ul>
<li><strong>Late fact:</strong> a transaction arrives long after it happened.</li>
<li><strong>Early-arriving fact</strong> (late dimension member): a transaction arrives for a customer the
dimension does not know yet.</li>
<li><strong>Late dimension change:</strong> a change effective in the past arrives after newer versions exist.</li>
</ul>''',
        'intermediate': '''
<p><strong>Late facts</strong> need nothing special if fact loading always looks up the dimension version valid on
the <em>event</em> date, not the current version. In the lab, t6 is dated 5 January, arrives on 10 March, and joins
to C2's version valid on 5 January. Record the load date on the fact (<code>loaded_on</code>) so you can measure
lateness and know which published periods changed.</p>
<p><strong>Early-arriving facts.</strong> Dropping a fact because its customer is unknown loses money from totals;
loading it with a NULL key breaks joins. The standard answer is an <strong>inferred member</strong>: insert a
placeholder dimension row (segment "Unknown", <code>is_inferred = 1</code>) and give the fact its key. When the real
record arrives, overwrite the inferred row in place, so the fact's key stays correct. The lab's C9 goes from
Unknown to Mass and t5 keeps key 4.</p>
<p><strong>Late dimension changes.</strong> When a change effective on 20 January arrives after the 1 February version
exists, inserting it as a new current row would be wrong. Find the version covering 20 January, end it there,
insert a new version for [20 January, 1 February), and move facts dated in that range to the new key. In the lab,
one fact (t2, 200) moves; Mass falls from 470 to 270 and Affluent rises from 300 to 500; the total stays 770.</p>''',
        'advanced': '''
<p><strong>Bitemporal maintenance.</strong> Each row has a valid period and a record period. A new assertion about
[vf, vt), learnt at time T:</p>
<ol>
<li>Finds currently believed rows (<code>rec_to</code> = high date) whose valid period overlaps [vf, vt).</li>
<li>Closes each of them by setting <code>rec_to = T</code>. Nothing else is ever changed.</li>
<li>Re-inserts, with <code>rec_from = T</code>, the parts of those rows outside [vf, vt).</li>
<li>Inserts the new assertion with <code>rec_from = T</code>.</li>
</ol>
<p>In the lab, three assertions produce five rows. The query for (valid date D, known date K) adds a record-time
condition to the usual valid-time condition. The grid shows the effect: 25 January reads Mass as known on 28
February, and Affluent as known on 31 March.</p>
<p><strong>Integrity.</strong> Two checks: current beliefs must not overlap in valid time; and no point in the
(valid, record) plane may be covered by two rows, which is an overlap test on both periods at once.</p>
<p><strong>SQL:2011</strong> standardised application-time periods (<code>PERIOD FOR</code>) and system-versioned
tables (<code>FOR SYSTEM_TIME AS OF</code>). Support varies: some engines implement system versioning only, others
both. Where an engine supports it, system versioning maintains record time automatically and correctly; check what
your engine supports before relying on it.</p>
<p><strong>Lakehouse time travel</strong> (Delta Lake, Iceberg) gives table states at commit times. That is a
record-time view, but bounded by retention and snapshot expiry, so it is not a substitute for modelled record time
when reproducibility must last years.</p>''',
        'architect': '''
<p><strong>Do you need bitemporality?</strong> Ask: "must we reproduce exactly what a past report said, after
corrections?" Regulatory and financial reporting usually must; most analytics does not. Bitemporal tables double
the conditions in every query and are easy to misuse, so apply them to the entities that need them, not the whole
warehouse.</p>
<p><strong>Policy for late data.</strong> Decide and document:</p>
<ul>
<li><strong>Restatement:</strong> do late facts change already-published periods (restate), or are they booked in
the period they arrived (no restatement)? Finance often closes periods and books adjustments in the open period.</li>
<li><strong>Lateness window:</strong> how late can data be before it needs manual handling? Measure it with
<code>loaded_on</code> minus event date.</li>
<li><strong>Inferred members:</strong> how long may one stay unresolved before alerting?</li>
<li><strong>Communication:</strong> who is told when a published figure changes?</li>
</ul>
<p><strong>Streaming</strong> has the same problem with different names: event time versus processing time,
watermarks deciding how long to wait, and allowed lateness deciding whether late events update results. The
warehouse patterns here are the batch equivalent.</p>
<p><strong>Snapshots of published outputs</strong> are a cheap complement: store each published report\'s figures
with the run date. They prove what was published even if the underlying model is not bitemporal.</p>''',
    },
    'diagrams': [
        {
            'id': 'bitemporal-plane',
            'title': 'Five rows on two time axes',
            'caption': 'From the lab: valid time across, record time down. The 10 March correction closes earlier '
                       'beliefs instead of overwriting them.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="bp-t bp-d" class="dg">
<title id="bp-t">Bitemporal rows for one customer</title>
<desc id="bp-d">Record period 5 January to 3 February: Mass from 1 January onwards. Record period 3 February to 10 March: Mass 1 January to 1 February, Affluent from 1 February. Record period from 10 March: Mass 1 to 20 January, Affluent 20 January to 1 February, Affluent from 1 February.</desc>
<g class="dg-mut"><text x="150" y="20">01-01</text><text x="300" y="20">01-20</text><text x="380" y="20">02-01</text><text x="560" y="20">9999</text></g>
<g class="dg-txt"><text x="10" y="55">rec 01-05</text><text x="10" y="70">to 02-03</text><text x="10" y="115">rec 02-03</text><text x="10" y="130">to 03-10</text><text x="10" y="175">rec 03-10</text><text x="10" y="190">to now</text></g>
<rect class="dg-box" x="150" y="40" width="460" height="36" rx="3"/><text class="dg-txt" x="370" y="63" text-anchor="middle">Mass</text>
<rect class="dg-box" x="150" y="100" width="230" height="36" rx="3"/><text class="dg-txt" x="265" y="123" text-anchor="middle">Mass</text>
<rect class="dg-acc" x="380" y="100" width="230" height="36" rx="3"/><text class="dg-txt" x="495" y="123" text-anchor="middle">Affluent</text>
<rect class="dg-box" x="150" y="160" width="150" height="36" rx="3"/><text class="dg-txt" x="225" y="183" text-anchor="middle">Mass</text>
<rect class="dg-warn" x="300" y="160" width="80" height="36" rx="3"/><text class="dg-txt" x="340" y="183" text-anchor="middle">Affluent</text>
<rect class="dg-acc" x="380" y="160" width="230" height="36" rx="3"/><text class="dg-txt" x="495" y="183" text-anchor="middle">Affluent (same row)</text>
<text class="dg-mut" x="150" y="225">The highlighted cell is the retroactive correction learnt on 10 March.</text>
</svg>''',
        },
        {
            'id': 'late-patterns',
            'title': 'Three kinds of late data and their fixes',
            'caption': 'All three from the lab. Each fix keeps facts joined to the version valid on their event '
                       'date.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="lp-t lp-d" class="dg">
<title id="lp-t">Late fact, early fact and late dimension change</title>
<desc id="lp-d">Late fact t6, dated 5 January, loaded 10 March, uses a point-in-time lookup. Early fact t5 for unknown customer C9 gets an inferred member that is updated in place when C9 arrives. Late change for C1 effective 20 January splits the version and re-points fact t2.</desc>
<rect class="dg-box" x="20" y="20" width="190" height="170" rx="4"/>
<rect class="dg-box" x="225" y="20" width="190" height="170" rx="4"/>
<rect class="dg-box" x="430" y="20" width="190" height="170" rx="4"/>
<g class="dg-txt"><text x="30" y="44">Late fact</text><text x="235" y="44">Early-arriving fact</text><text x="440" y="44">Late dimension change</text></g>
<g class="dg-mut">
<text x="30" y="70">t6 dated 01-05</text><text x="30" y="88">loaded 03-10</text><text x="30" y="118">Fix: look up the</text><text x="30" y="136">version valid on</text><text x="30" y="154">the event date</text><text x="30" y="178">(key 2)</text>
<text x="235" y="70">t5 for C9, unknown</text><text x="235" y="88">to the dimension</text><text x="235" y="118">Fix: inferred member</text><text x="235" y="136">key 4 "Unknown";</text><text x="235" y="154">update in place</text><text x="235" y="178">when C9 arrives</text>
<text x="440" y="70">C1 Affluent from</text><text x="440" y="88">01-20, after 02-01</text><text x="440" y="118">Fix: split key 1 at</text><text x="440" y="136">01-20, insert key 5,</text><text x="440" y="154">re-point t2</text><text x="440" y="178">(1 fact moved)</text>
</g>
</svg>''',
        },
        {
            'id': 'restatement',
            'title': 'Same total, different attribution',
            'caption': 'Spend by segment from the lab before and after the late change. The total is 770 both times.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Spend by segment before and after the late change</title>
<desc id="rs-d">Before: Mass 470, Affluent 300. After: Mass 270, Affluent 500. Total 770 in both.</desc>
<text class="dg-txt" x="20" y="34">before</text><text class="dg-txt" x="20" y="104">after</text>
<rect class="dg-box" x="100" y="16" width="235" height="26" rx="3"/><text class="dg-txt" x="110" y="34">Mass 470</text>
<rect class="dg-acc" x="335" y="16" width="150" height="26" rx="3"/><text class="dg-txt" x="345" y="34">Affluent 300</text>
<rect class="dg-box" x="100" y="86" width="135" height="26" rx="3"/><text class="dg-txt" x="110" y="104">Mass 270</text>
<rect class="dg-acc" x="235" y="86" width="250" height="26" rx="3"/><text class="dg-txt" x="245" y="104">Affluent 500</text>
<text class="dg-mut" x="500" y="34">total 770</text><text class="dg-mut" x="500" y="104">total 770</text>
<text class="dg-mut" x="100" y="138">One fact (t2, 200) moved from key 1 to key 5.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Maintain a bitemporal table through a retroactive correction and query it on both axes; then load '
                'facts with late, early and dimension-changing data against a Type 2 dimension, with checks.',
        'setup': '<p>Python 3.9 or later; nothing to install. All SQL is in <code>temporal_lab.py</code>. The data '
                 'is invented.</p>',
        'steps': [
            '<strong>Part A.</strong> Read ASSERTIONS and <code>bt_assert</code>: close overlapping beliefs, '
            're-insert the uncovered parts, insert the new assertion.',
            '<strong>Run it.</strong> <code>python temporal_lab.py</code>. Read the five rows and the grid; find '
            'the cell that changes after the correction.',
            '<strong>Part B, load 1.</strong> Five facts load; C9 is unknown, so an inferred member (key 4) is '
            'created.',
            '<strong>Resolve.</strong> C9\'s record arrives; key 4 is updated in place and t5 keeps it.',
            '<strong>Load 2.</strong> The late fact t6 joins to the version valid on 5 January.',
            '<strong>Late change.</strong> C1\'s change effective 20 January splits key 1; one fact is re-pointed. '
            'Applying it again re-points none.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_temporal.py</code>.',
        ],
        'code': [
            {'title': 'temporal_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'temporal/temporal_lab.py',
             'output': 'temporal/temporal_lab'},
            {'title': 'test_temporal.py', 'lang': 'python', 'status': 'tested', 'file': 'temporal/test_temporal.py'},
        ],
        'verify': '''<ul>
<li>Part A: 5 rows; 25 January is Mass as known on 28 February and Affluent as known on 31 March; both checks 0.</li>
<li>Part B: t5 keeps key 4 after C9 resolves to Mass; t6 joins key 2.</li>
<li>Late change re-points 1 fact, then 0 on re-apply.</li>
<li>Final spend: Affluent 500 (2 transactions), Mass 270 (4); total 770; all four checks 0.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a fourth assertion on 2026-04-02 that C1 was Private from 2026-02-15. How many rows exist, and what does
the grid show for 2026-02-20 as known on 2026-03-31 and on 2026-04-30?</li>
<li>Make <code>late_change</code> handle an effective date earlier than the customer's first version.</li>
<li>Add a check that alerts when an inferred member is more than seven days old.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-regulatory-reproduce',
            'title': 'Reproducing a regulatory return after corrections',
            'industry': 'Banking',
            'kind': 'Regulatory reporting',
            'context': 'A regulator asks a bank to explain a quarterly capital return submitted six months earlier.',
            'architecture': 'Warehouse with Type 2 customer and exposure dimensions; corrections applied in place to '
                            'valid-time history.',
            'volume': 'Illustrative: millions of exposures per quarter.',
            'problem': 'Re-running the return today gives different numbers, because classifications were '
                       'corrected retroactively.',
            'symptoms': '<ul><li>Same query, same valid date, different results over time.</li></ul>',
            'impact': 'The bank cannot show what it knew at submission.',
            'investigation': '<ol><li>Identify corrected attributes.</li><li>Find no record of prior values.</li></ol>',
            'root_cause': 'Only valid time was modelled; corrections overwrote what had been believed.',
            'mitigation': 'Reconstruct from archived extracts and the submitted file.',
            'solution': 'Make regulatory-relevant entities bitemporal; store each submission\'s known-at time; '
                        'reproduce returns with a record-time condition.',
            'steps': '<ol><li>Add rec_from and rec_to.</li><li>Change correction loads to close and re-assert.</li>'
                     '<li>Record known-at per submission.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Reproduce a return as known at submission',
                     'src': '''SELECT e.exposure_id, c.risk_class, e.amount
FROM exposure e
JOIN customer_class_bt c
  ON c.customer_id = e.customer_id
 AND c.valid_from <= :reporting_date AND :reporting_date < c.valid_to
 AND c.rec_from   <= :submitted_at   AND :submitted_at   < c.rec_to;'''},
            'alternatives': '<ul><li>Archive every submission\'s input data.</li></ul>',
            'tradeoffs': 'More rows and conditions; exact reproducibility.',
            'validation': 'Re-run of a past return matches the submitted file.',
            'monitoring': 'Monthly reproduction test of the previous return.',
            'interview': '"We had valid time but not record time. We made the regulated entities bitemporal and '
                         'stored the known-at time of each submission."',
        },
        {
            'id': 'sc-dropped-unknown',
            'title': 'Revenue missing until the next morning',
            'industry': 'E-commerce',
            'kind': 'Data quality incident',
            'context': 'New customers place orders minutes after signing up; the customer feed is hourly, orders '
                       'stream continuously.',
            'architecture': 'Fact loader inner-joins orders to the customer dimension.',
            'volume': 'Illustrative: thousands of first orders a day.',
            'problem': 'Intraday revenue is lower than the order system shows.',
            'symptoms': '<ul><li>Orders from new customers missing until a later reload.</li></ul>',
            'impact': 'Under-reported revenue and alarms in trading dashboards.',
            'investigation': '<ol><li>Compare order counts; find missing ones all from new customers.</li></ol>',
            'root_cause': 'Early-arriving facts were dropped by the inner join.',
            'mitigation': 'Reload after the customer feed.',
            'solution': 'Create inferred members for unknown customers at fact load; update them in place when '
                        'the customer record arrives; alert on old inferred members.',
            'steps': '<ol><li>Add is_inferred.</li><li>Insert inferred rows before fact load.</li><li>Resolve on '
                     'arrival.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Inferred members before fact load',
                     'src': '''INSERT INTO dim_customer (customer_id, segment, valid_from, valid_to, is_current, is_inferred)
SELECT DISTINCT s.customer_id, 'Unknown', '1900-01-01', '9999-12-31', 1, 1
FROM stg_orders s
WHERE NOT EXISTS (SELECT 1 FROM dim_customer d WHERE d.customer_id = s.customer_id);'''},
            'alternatives': '<ul><li>A single "unknown customer" row (loses the link to the real customer).</li></ul>',
            'tradeoffs': 'Placeholder rows briefly show Unknown attributes.',
            'validation': 'Order counts match the source intraday.',
            'monitoring': 'Count and age of inferred members.',
            'interview': '"New customers\' orders arrived before the customer record. Inferred members kept the '
                         'facts and were filled in when the record arrived."',
        },
        {
            'id': 'sc-closed-period',
            'title': 'Late transactions changing a closed month',
            'industry': 'Payments',
            'kind': 'Process design',
            'context': 'A payments company closes monthly figures on the third working day; card scheme files can '
                       'arrive weeks late.',
            'architecture': 'Fact table keyed by transaction date; reports by calendar month.',
            'volume': 'Illustrative: a small percentage of transactions arrive after close.',
            'problem': 'Closed months keep changing in dashboards.',
            'symptoms': '<ul><li>Finance and dashboards disagree for past months.</li></ul>',
            'impact': 'Repeated reconciliation work.',
            'investigation': '<ol><li>Measure lateness with loaded_on.</li><li>Agree the policy with finance.</li>'
                             '</ol>',
            'root_cause': 'No policy distinguishing event period from booking period.',
            'mitigation': 'Label dashboards with the data cut-off.',
            'solution': 'Store event date and booking period; finance reports by booking period (late items booked in '
                        'the open month as adjustments), analytics by event date; both labelled.',
            'steps': '<ol><li>Add booking_period at load.</li><li>Define both metrics.</li><li>Report lateness.</li>'
                     '</ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Booking period for late transactions',
                     'src': '''SELECT s.*,
       CASE WHEN s.txn_month < :open_month THEN :open_month ELSE s.txn_month END AS booking_period
FROM stg_txn s;'''},
            'alternatives': '<ul><li>Restate closed months with an approval step.</li></ul>',
            'tradeoffs': 'Two period columns; clear and stable finance figures.',
            'validation': 'Closed months stable in finance reports.',
            'monitoring': 'Share of value arriving after close.',
            'interview': '"We separated event period from booking period, so finance books late items as '
                         'adjustments while analytics stays by event date."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['time-axes'], 'format': 'Conceptual',
         'q': 'What is the difference between valid time and record time?',
         'hint': 'Real world versus database.',
         'solution': 'Valid time is when something was true in the business; record time is when the database '
                     'held that belief.',
         'why': 'Corrections change beliefs about the past.', 'alternatives': 'Also called application time and '
                                                                              'system or transaction time.',
         'mistakes': 'Using load timestamps as effective dates.', 'interview': 'When true versus when known.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['late-data'], 'format': 'Multiple choice',
         'q': 'A transaction arrives for a customer not yet in the dimension. The usual fix is:',
         'options': ['Drop it', 'Load with NULL key', 'Create an inferred member', 'Wait a week'], 'answer': 2,
         'hint': 'Placeholder.', 'solution': 'An inferred member keeps the fact and its link to the customer.',
         'why': 'Totals stay complete.', 'alternatives': 'A shared unknown row, losing the customer link.',
         'mistakes': 'Inner joins that drop facts.', 'interview': 'Inferred member, updated in place later.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['late-fact'], 'format': 'Conceptual',
         'q': 'Why does a late-arriving fact need no special handling if loads are written correctly?',
         'hint': 'Which version is looked up?',
         'solution': 'Because the lookup uses the event date, so the fact joins the version valid then, '
                     'whenever it is loaded.',
         'why': 'Point-in-time lookup is independent of load time.',
         'alternatives': 'Reloading partitions for the event date.', 'mistakes': 'Looking up is_current = 1.',
         'interview': 'Look up by event date.', 'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['bitemporal'], 'format': 'Conceptual',
         'q': 'In a bitemporal table, what happens to the old row when a correction arrives?',
         'hint': 'Never overwrite.',
         'solution': 'Its record period is closed (rec_to set to the correction time); it stays in the table. '
                     'Uncovered parts are re-asserted and the correction is inserted.',
         'why': 'Past beliefs must remain queryable.', 'alternatives': 'An audit table of changes.',
         'mistakes': 'Updating the segment in place.', 'interview': 'Close and re-assert.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['as-known'], 'format': 'SQL',
         'q': 'Using the lab\'s bitemporal table, list C1\'s segment history as it was believed on 2026-02-28.',
         'hint': 'Fix record time; show all valid periods.',
         'solution': '''SELECT segment, valid_from, valid_to
FROM customer_segment_bt
WHERE customer_id = 'C1'
  AND rec_from <= '2026-02-28' AND '2026-02-28' < rec_to
ORDER BY valid_from;''',
         'output': '''segment   valid_from  valid_to
--------  ----------  ----------
Mass      2026-01-01  2026-02-01
Affluent  2026-02-01  9999-12-31''',
         'why': 'The 20 January correction was recorded on 10 March, so it is not visible.',
         'alternatives': 'FOR SYSTEM_TIME AS OF on engines with system-versioned tables.',
         'mistakes': 'Filtering only on rec_to = high date, which gives today\'s belief.',
         'interview': 'Fix the record time, then read valid history.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['lateness'], 'format': 'SQL',
         'q': 'From the lab fact table, show per load date the transactions, amount and how many arrived more than '
              '30 days after they happened.',
         'hint': 'loaded_on minus txn_date.',
         'solution': '''SELECT f.loaded_on, COUNT(*) AS txns, SUM(f.amount) AS amount,
       SUM(julianday(f.loaded_on) - julianday(f.txn_date) > 30) AS over_30_days_late
FROM fact_txn f
GROUP BY f.loaded_on
ORDER BY f.loaded_on;''',
         'output': '''loaded_on   txns  amount  over_30_days_late
----------  ----  ------  -----------------
2026-02-05  5     730     0
2026-03-10  1     40      1''',
         'why': 't1 (10 January, loaded 5 February) is 26 days late; t6 is 64 days late.',
         'alternatives': 'A lateness histogram by days.', 'mistakes': 'Not storing the load date at all.',
         'interview': 'Store loaded_on to measure lateness.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['late-change'], 'format': 'Debugging',
         'q': 'After applying a late dimension change, two current rows exist for the customer. What went wrong?',
         'hint': 'Insert as current versus split.',
         'solution': 'The change was inserted as a new current row instead of splitting the version covering its '
                     'effective date. The new version should end where the covering version ended, and be current '
                     'only if that version was.',
         'why': 'A historic change does not replace the present.', 'alternatives': 'Rebuild history from a change '
                                                                                   'log.',
         'mistakes': 'Treating every change as the newest.', 'interview': 'Split the covering version.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['inferred'], 'format': 'Scenario',
         'q': 'When the real record for an inferred member arrives, why update it in place instead of creating a '
              'new Type 2 version?',
         'hint': 'What did the inferred row represent?',
         'solution': 'The inferred row stood for the real customer all along; its attributes were unknown, not '
                     'different. Updating in place keeps facts correct without re-pointing them. Changes after '
                     'that are normal Type 2 changes.',
         'why': 'Unknown is not a business state.', 'alternatives': 'A new version plus re-pointing facts (more '
                                                                    'work, same result).',
         'mistakes': 'Leaving facts attached to an "Unknown" version.', 'interview': 'Inferred rows are completed '
                                                                                     'in place.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['bitemporal'], 'format': 'Architecture design',
         'q': 'Describe the steps to record an assertion about [vf, vt) learnt at time T in a bitemporal table.',
         'hint': 'Four steps.',
         'solution': 'Find currently believed rows overlapping [vf, vt); close their record period at T; re-insert '
                     'with rec_from T the parts outside [vf, vt); insert the assertion with rec_from T.',
         'why': 'History of beliefs is preserved; current beliefs stay non-overlapping.',
         'alternatives': 'Engine-managed system versioning plus application-time updates.',
         'mistakes': 'Forgetting the uncovered remainders, which creates gaps.', 'interview': 'Close, re-assert '
                                                                                              'remainders, insert.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['integrity'], 'format': 'SQL',
         'q': 'Write a check that no point in the (valid time, record time) plane is covered by two rows for the '
              'same customer.',
         'hint': 'Overlap on both periods.',
         'solution': '''SELECT COUNT(*)
FROM customer_segment_bt a
JOIN customer_segment_bt b
  ON a.customer_id = b.customer_id AND a.rowid < b.rowid
 AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to
 AND a.rec_from   < b.rec_to   AND b.rec_from   < a.rec_to;''',
         'output': '''COUNT(*)
--------
0''',
         'why': 'Two half-open periods overlap when each starts before the other ends.',
         'alternatives': 'Exclusion constraints on range types in PostgreSQL.',
         'mistakes': 'Checking only valid time.', 'interview': 'Rectangles must not overlap.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['streaming'], 'format': 'Conceptual',
         'q': 'How do watermarks in stream processing relate to late-arriving facts in a warehouse?',
         'hint': 'Event time versus processing time.',
         'solution': 'Both separate event time from arrival time. A watermark decides when a window is considered '
                     'complete; allowed lateness decides whether later events still update it. A warehouse makes '
                     'the same choice by restating or booking late facts in an open period.',
         'why': 'Same problem, different engines.', 'alternatives': 'Reprocessing from a log.',
         'mistakes': 'Dropping late events silently.', 'interview': 'Watermarks are the streaming form of a '
                                                                    'lateness policy.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['time-travel'], 'format': 'Technology selection',
         'q': 'Can lakehouse time travel replace modelled record time?',
         'hint': 'Retention.',
         'solution': 'Only for short horizons. Time travel exposes commit-time states, bounded by retention and '
                     'snapshot expiry; it does not give business-effective dates and is costly to keep for years. '
                     'Model record time for entities that must be reproducible long-term.',
         'why': 'Commit history is operational, not a business record.', 'alternatives': 'Archive published '
                                                                                        'outputs.',
         'mistakes': 'Assuming old snapshots will be kept.', 'interview': 'Time travel is bounded commit history.',
         'related': ['advanced-sql-data-modelling/data-vault-2']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['policy'], 'format': 'Architecture design',
         'q': 'Design a late-data policy for a monthly financial report.',
         'hint': 'Restate or adjust.',
         'solution': 'Store event date and load date on facts; define a close date; after close, book late items in '
                     'the open period as adjustments (booking period) for finance, while analytics reports by event '
                     'date; set a lateness threshold for manual review; publish a lateness metric; require '
                     'approval for any restatement and record it.',
         'why': 'Finance needs stable closed periods; analytics needs accuracy by event date.',
         'alternatives': 'Always restate with versioned outputs.', 'mistakes': 'No policy, so closed months drift.',
         'interview': 'Event period for analysis, booking period for finance, both labelled.',
         'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['scope'], 'format': 'Open-ended',
         'q': 'Should every table in the warehouse be bitemporal?',
         'hint': 'Cost of every query.',
         'solution': 'No. Apply it to entities whose past beliefs must be reproducible (regulatory '
                     'classifications, prices used in billing). Elsewhere, Type 2 valid time plus archived '
                     'published outputs is usually enough. Bitemporality adds conditions to every query and is '
                     'easy to misuse.',
         'why': 'Complexity should match requirement.', 'alternatives': 'System-versioned tables where the engine '
                                                                        'supports them cheaply.',
         'mistakes': 'Adopting it everywhere, then querying it wrongly.',
         'interview': 'Bitemporal where reproducibility is required, not by default.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['late-change'], 'format': 'Scenario',
         'q': 'A late change splits a version and re-points facts. Which downstream objects must be refreshed?',
         'hint': 'Aggregates by the affected attribute.',
         'solution': 'Aggregates, snapshots and marts that group by the changed attribute for dates in the split '
                     'range; caches and extracts built from them; and any published figures, under the restatement '
                     'policy. Record the re-pointed facts so the refresh can be targeted.',
         'why': 'Attribution moved; totals did not.', 'alternatives': 'Full rebuild of affected marts.',
         'mistakes': 'Refreshing only the dimension.', 'interview': 'Track re-pointed facts; refresh dependent '
                                                                    'aggregates for that range.',
         'related': ['advanced-sql-data-modelling/fact-table-types']},
    ],
    'mistakes': [
        {'title': 'Using load time as effective time', 'why': 'History shifts to when data arrived.',
         'detect': 'Versions start on load dates only.', 'instead': 'Separate valid and record time.',
         'caveat': 'Acceptable when the source has no business dates and that is documented.'},
        {'title': 'Dropping facts for unknown members', 'why': 'Incomplete totals.',
         'detect': 'Source and fact counts differ.', 'instead': 'Inferred members.', 'caveat': 'None.'},
        {'title': 'Late changes inserted as current', 'why': 'Duplicate current rows and wrong history.',
         'detect': 'One-current-row check fails.', 'instead': 'Split the covering version.', 'caveat': 'None.'},
        {'title': 'Overwriting beliefs on correction', 'why': 'Past reports cannot be reproduced.',
         'detect': 'Re-runs of old reports change.', 'instead': 'Bitemporal close-and-re-assert.',
         'caveat': 'Only needed where reproducibility is required.'},
        {'title': 'No late-data policy', 'why': 'Closed periods drift.',
         'detect': 'Finance and dashboards disagree.', 'instead': 'Documented restatement rules.',
         'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Choose the time model and late-data handling per entity.',
        'rows': [
            ('History of business changes needed', 'Type 2 (valid time)', 'As-was reporting.'),
            ('Past reports must be reproducible after corrections', 'Bitemporal', 'Valid plus record time.'),
            ('Audit of every change, short horizon', 'System-versioned table or time travel', 'Engine-managed.'),
            ('Facts may arrive before dimensions', 'Inferred members', 'No dropped facts.'),
            ('Changes may arrive out of order', 'Version split and re-point', 'Correct attribution.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, how many bitemporal rows exist after three assertions?',
             'options': ['3', '4', '5', '6'], 'answer': 2, 'explain': 'Closed beliefs stay; remainders are '
                                                                       're-asserted.', 'topic': 'Bitemporal'},
            {'q': 'What did the database believe on 28 February about C1 on 25 January?',
             'options': ['Mass', 'Affluent', 'Unknown', 'Nothing'], 'answer': 0,
             'explain': 'The correction was recorded on 10 March.', 'topic': 'Bitemporal'},
            {'q': 'Which key does t5 have after C9 is resolved?', 'options': ['A new key', 'The inferred key 4',
                                                                          'NULL', 'Key 1'],
             'answer': 1, 'explain': 'Updated in place.', 'topic': 'Inferred members'},
            {'q': 'How many facts moved when the late change was applied?', 'options': ['0', '1', '2', '6'],
             'answer': 1, 'explain': 't2, dated 25 January.', 'topic': 'Late change'},
            {'q': 'Total spend before and after the late change:', 'options': ['Changes', 'Stays 770', 'Falls',
                                                                               'Doubles'],
             'answer': 1, 'explain': 'Only attribution moves.', 'topic': 'Late change'},
            {'q': 'A late fact joins to:', 'options': ['The current version', 'The version valid on its event date',
                                                       'The first version', 'An inferred member'],
             'answer': 1, 'explain': 'Point-in-time lookup.', 'topic': 'Late fact'},
        ],
        'assignment': '<p>Model product prices bitemporally for a retailer that bills customers from them. Apply four '
                      'assertions including two retroactive corrections, reproduce an invoice as it was computed on '
                      'its issue date and as it would be computed now, and write a one-page late-data policy for the '
                      'billing mart.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: bitemporal maintenance 3, reproduction queries 3, '
                   'checks 2, policy 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Valid time: when true. Record time: when known.', 'Bitemporal: close and re-assert, never '
                  'overwrite.', 'Late facts: look up by event date.', 'Early facts: inferred members, updated in '
                  'place.', 'Late changes: split the covering version and re-point facts.', 'Store loaded_on; '
                  'measure lateness.', 'Decide restatement policy explicitly.'],
        'terms': [('Valid time', 'When a fact was true in the business.'), ('Record time', 'When the database '
                  'held a belief.'), ('Bitemporal', 'Both axes on one row.'), ('Inferred member', 'Placeholder '
                  'dimension row for an unknown key.'), ('Restatement', 'Changing published figures for a closed '
                  'period.')],
        'configs': [('High date', '9999-12-31', 'Open valid and record periods'),
                    ('loaded_on', 'Load date on facts', 'Lateness measurement'),
                    ('is_inferred', '1 until resolved', 'Inferred members'),
                    ('FOR SYSTEM_TIME AS OF', 'SQL:2011 system-time query', 'Engines with system versioning')],
        'practices': ['Check both overlap conditions.', 'Alert on old inferred members.', 'Record re-pointed facts '
                      'for targeted refresh.', 'Label reports with their data cut-off.'],
        'talking': ['When true versus when known.', 'Never drop a fact for an unknown member.', 'A late change '
                    'moves attribution, not totals.'],
    },
    'references': [
        {'title': 'MariaDB documentation: Temporal tables', 'url': 'https://mariadb.com/kb/en/temporal-tables/',
         'version': 'MariaDB 10.3+', 'note': 'System-versioned and application-time period tables.'},
        {'title': 'Microsoft Learn: Temporal tables (SQL Server)',
         'url': 'https://learn.microsoft.com/en-us/sql/relational-databases/tables/temporal-tables',
         'version': 'SQL Server 2016+', 'note': 'System-versioned tables and FOR SYSTEM_TIME queries.'},
        {'title': 'Kimball Group: Dimensional Modeling Techniques (late arriving facts and dimensions)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Late-arriving fact and dimension techniques.'},
        {'title': 'Apache Flink documentation: Timely stream processing',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/',
         'version': 'Flink stable', 'note': 'Event time, processing time and watermarks.'},
    ],
}
