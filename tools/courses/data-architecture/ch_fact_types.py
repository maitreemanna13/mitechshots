"""Chapter: Transaction, periodic snapshot and accumulating snapshot facts (Module 1, Advanced SQL and Enterprise
Data Modelling).

Written from the public Kimball Group technique descriptions and general dimensional practice; explanations,
examples and diagrams are original. Lab code: tools/course_code/fact_types, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'fact-table-types',
    'title': 'Transaction, Periodic Snapshot and Accumulating Snapshot Facts',
    'description': 'Choose the fact table type for each question: events, period-end states or process '
                   'milestones, plus factless facts for coverage. Build them idempotently.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Vendor-neutral dimensional modelling. Lab tested with Python 3.10 and its bundled SQLite 3.40.',
    'lab_minutes': 55,
    'prerequisites': [
        'Dimensional modelling and fact table grain (previous chapter).',
        'Window functions and joins.',
    ],
    'objectives': [
        'Describe the grain, update pattern and typical measures of transaction, periodic snapshot and '
        'accumulating snapshot facts.',
        'Build a periodic snapshot that carries state through periods with no activity.',
        'Build an accumulating snapshot that is idempotent under replayed and out-of-order events.',
        'Use factless facts to record events and coverage that have no measures.',
        'Choose the fact type (or combination) from the questions the business asks.',
    ],
    'why': '<p>"How many loans did we pay out?", "What was the loan book at the end of each month?" and "How '
           'long do applications take from submission to payout, and where do they stall?" are three different '
           'questions about the same process. Each is easy with the right fact table and awkward or slow with the '
           'wrong one.</p>'
           '<p>Teams that only build transaction facts end up reconstructing balances and pipelines in every report, '
           'with different rules each time. Knowing the three fact types, and when to build more than one for a '
           'process, is a core skill for anyone designing an analytical model.</p>',
    'roles': ['Analytics Engineer', 'Data Modeller', 'Senior Data Engineer', 'BI Developer', 'Data Architect'],
    'outcomes': [
        'All three fact types and a factless fact built from one event stream.',
        'A periodic snapshot with rows in quiet months, and an accumulating snapshot that is identical after the '
        'events are replayed in any order.',
        'A guide to choosing fact types from business questions.',
    ],
    'concepts': {
        'simple': '''
<p>Three kinds of fact table, three kinds of question:</p>
<ul>
<li>A <strong>transaction fact</strong> has one row per event: a payment, a repayment, a click. Rows are inserted
and never changed. It answers "how many" and "how much" over any period.</li>
<li>A <strong>periodic snapshot</strong> has one row per thing per period: each loan at each month-end, each
account each day. It records the state at regular intervals, even if nothing happened. It answers "what was the
position at the end of each period".</li>
<li>An <strong>accumulating snapshot</strong> has one row per instance of a process with a clear start and end:
each loan application. The row has a date column for each milestone (submitted, approved, paid out) and is updated
as milestones happen. It answers "how long between steps" and "where are things stuck".</li>
</ul>
<p>A <strong>factless fact</strong> has no measures: it records that something happened (a student attended a
class) or could have happened (a customer was eligible for an offer).</p>''',
        'intermediate': '''
<table class="cr-table"><thead><tr><th></th><th>Transaction</th><th>Periodic snapshot</th><th>Accumulating
snapshot</th></tr></thead><tbody>
<tr><td>Grain</td><td>One event</td><td>One thing per period</td><td>One process instance</td></tr>
<tr><td>Row count grows with</td><td>Activity</td><td>Things &times; periods</td><td>Process instances</td></tr>
<tr><td>Updates</td><td>Never (insert only)</td><td>Never once the period closes</td><td>Yes, as milestones occur</td></tr>
<tr><td>Date keys</td><td>One (event date)</td><td>One (snapshot date)</td><td>Several (one per milestone)</td></tr>
<tr><td>Typical measures</td><td>Amounts, quantities</td><td>Balances, counts in period (often
semi-additive)</td><td>Lags between milestones, amounts at each step</td></tr>
</tbody></table>
<p><strong>Periodic snapshot rows exist for quiet periods.</strong> A loan with no repayment in January still has
a January row with its balance. That is what makes the snapshot easy to query, and why it is built by a process
that enumerates things and periods, not only events.</p>
<p><strong>Accumulating snapshot lags</strong> such as days to decision are computed when both milestones are
known, and are NULL until then. Averages of lags must say which population they cover (decided applications only)
or they mislead.</p>''',
        'advanced': '''
<p><strong>Idempotent accumulating snapshots.</strong> Events are replayed after failures and arrive late or out of
order. The update logic must give the same row whatever the order or repetition: set each milestone column from
its own event only, keep the earliest (or latest, by rule) date with MIN or MAX, and derive status and lags from the
milestone columns rather than from "the last event processed". The lab replays every event twice, in reverse order
first, and gets identical rows.</p>
<p><strong>Loops and repeated milestones.</strong> Real processes go back: an application can be referred, sent
back for documents and resubmitted. An accumulating snapshot can only hold one date per column, so decide the rule
(first submission, final approval) and keep the full history in the transaction fact. If loops matter for analysis,
model the process steps as a transaction fact of state changes and derive durations with window functions.</p>
<p><strong>Periodic snapshot sizing.</strong> Rows = things &times; periods. Daily snapshots of every account for
years can be very large; use monthly snapshots for history and daily ones for a recent window, or store only
changes and derive daily states on demand (a "change" fact plus a calendar), trading storage for query cost.</p>
<p><strong>Factless facts for coverage</strong> answer "what did not happen": which eligible customers did not
take the offer, which products were on promotion but did not sell. Without the coverage rows, the absence cannot
be counted.</p>''',
        'architect': '''
<p>A business process often deserves more than one fact type, built from the same events:</p>
<ul>
<li>The <strong>transaction fact</strong> is the atomic record and the source for the others.</li>
<li>The <strong>periodic snapshot</strong> serves position and trend reporting (loan book, deposits, inventory), and
in regulated industries it is often the figure that must match the books at each period-end.</li>
<li>The <strong>accumulating snapshot</strong> serves operational performance (service levels, bottlenecks,
conversion funnels).</li>
</ul>
<p>Design all three to reconcile: the periodic balance equals the sum of transactions to date; the accumulating
snapshot's milestone counts equal the transaction counts by type. Put those reconciliations in tests.</p>
<p>Closing periods is a governance decision. Once a month-end snapshot has been reported, should late events change
it? For regulatory figures usually not: corrections are recorded as of the date they are made, and the original
figure stays reproducible. That is a bitemporal requirement (see <em>Temporal and bitemporal models; late-arriving
facts and dimensions</em>).</p>''',
    },
    'diagrams': [
        {
            'id': 'three-types',
            'title': 'One event stream, three fact tables',
            'caption': 'Loan APP1 from the lab. The transaction fact holds each event; the periodic snapshot '
                       'holds the balance each month-end; the accumulating snapshot holds one row with a date per '
                       'milestone.',
            'svg': '''<svg viewBox="0 0 640 250" role="img" aria-labelledby="ft-t ft-d" class="dg">
<title id="ft-t">Transaction, periodic snapshot and accumulating snapshot facts for one loan</title>
<desc id="ft-d">Events for APP1: submitted 5 January, credit checked 6 January, approved 9 January, paid out 12 January for 10,000, repayments of 450 on 12 February and 12 March. Periodic snapshot: balance 10,000 at January end, 9,550 at February end, 9,100 at March end. Accumulating snapshot: one row with submitted, approved and paid out dates, 4 days to decision and 7 days to payout.</desc>
<line class="dg-line" x1="20" y1="60" x2="620" y2="60"/>
<g class="dg-warn"><circle cx="40" cy="60" r="6"/><circle cx="56" cy="60" r="6"/><circle cx="90" cy="60" r="6"/><circle cx="120" cy="60" r="6"/><circle cx="330" cy="60" r="6"/><circle cx="530" cy="60" r="6"/></g>
<g class="dg-mut"><text x="20" y="40">01-05 to 01-12: submitted, checked, approved, paid out</text><text x="300" y="86">02-12 repay</text><text x="500" y="86">03-12 repay</text></g>
<text class="dg-txt" x="20" y="20">Transaction fact: 6 rows for APP1</text>
<g class="dg-acc"><rect x="230" y="110" width="80" height="40" rx="4"/><rect x="430" y="110" width="80" height="40" rx="4"/><rect x="540" y="110" width="80" height="40" rx="4"/></g>
<g class="dg-txt"><text x="270" y="128" text-anchor="middle">Jan end</text><text x="270" y="144" text-anchor="middle">10,000</text>
<text x="470" y="128" text-anchor="middle">Feb end</text><text x="470" y="144" text-anchor="middle">9,550</text>
<text x="580" y="128" text-anchor="middle">Mar end</text><text x="580" y="144" text-anchor="middle">9,100</text></g>
<text class="dg-txt" x="20" y="134">Periodic snapshot</text>
<rect class="dg-box" x="20" y="176" width="600" height="56" rx="6"/>
<text class="dg-txt" x="30" y="198">Accumulating snapshot, APP1: submitted 01-05 | approved 01-09 | paid out 01-12</text>
<text class="dg-mut" x="30" y="220">days to decision 4 | days to payout 7 | status paid out (updated as milestones arrive)</text>
</svg>''',
        },
        {
            'id': 'idempotent',
            'title': 'Idempotent milestone updates',
            'caption': 'Each milestone sets only its own column, keeping the earliest date; status and lags are '
                       'derived from the columns. Replays and out-of-order arrivals give the same row.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="id-t id-d" class="dg">
<title id="id-t">Order-independent accumulating snapshot updates</title>
<desc id="id-d">Events arrive in the order paid out, submitted, approved, submitted again. Each sets its own date column using the minimum of the existing and new date. The final row is the same as when events arrive in order.</desc>
<g class="dg-box"><rect x="10" y="30" width="110" height="34" rx="4"/><rect x="130" y="30" width="110" height="34" rx="4"/><rect x="250" y="30" width="110" height="34" rx="4"/><rect x="370" y="30" width="110" height="34" rx="4"/></g>
<g class="dg-txt"><text x="65" y="52" text-anchor="middle">paid_out</text><text x="185" y="52" text-anchor="middle">submitted</text><text x="305" y="52" text-anchor="middle">approved</text><text x="425" y="52" text-anchor="middle">submitted (replay)</text></g>
<text class="dg-mut" x="10" y="20">arrival order</text>
<rect class="dg-acc" x="10" y="100" width="620" height="44" rx="6"/>
<text class="dg-txt" x="20" y="120">SET {milestone}_date = MIN(existing, new): one column per event type</text>
<text class="dg-mut" x="20" y="138">status and lags computed from the columns afterwards, never from "the last event"</text>
<text class="dg-txt" x="500" y="52">same row</text>
</svg>''',
        },
        {
            'id': 'choose',
            'title': 'Choosing by question',
            'caption': 'The question decides the fact type. Many processes need all three, reconciled with each '
                       'other.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="ch-t ch-d" class="dg">
<title id="ch-t">Matching business questions to fact types</title>
<desc id="ch-d">How many and how much in a period: transaction fact. What was the position at each period end: periodic snapshot. How long between steps and where are things stuck: accumulating snapshot. What could have happened but did not: factless coverage fact.</desc>
<g class="dg-box"><rect x="10" y="10" width="300" height="30" rx="4"/><rect x="10" y="48" width="300" height="30" rx="4"/><rect x="10" y="86" width="300" height="30" rx="4"/><rect x="10" y="124" width="300" height="30" rx="4"/></g>
<g class="dg-txt"><text x="20" y="30">How many, how much, in a period?</text><text x="20" y="68">Position at each period end?</text><text x="20" y="106">How long between steps? Stuck where?</text><text x="20" y="144">Eligible but did not happen?</text></g>
<g class="dg-acc"><rect x="360" y="10" width="270" height="30" rx="4"/><rect x="360" y="48" width="270" height="30" rx="4"/><rect x="360" y="86" width="270" height="30" rx="4"/><rect x="360" y="124" width="270" height="30" rx="4"/></g>
<g class="dg-txt"><text x="370" y="30">Transaction fact</text><text x="370" y="68">Periodic snapshot</text><text x="370" y="106">Accumulating snapshot</text><text x="370" y="144">Factless (coverage) fact</text></g>
<g class="dg-line"><line x1="310" y1="25" x2="360" y2="25"/><line x1="310" y1="63" x2="360" y2="63"/><line x1="310" y1="101" x2="360" y2="101"/><line x1="310" y1="139" x2="360" y2="139"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Build all three fact types and a factless fact from one stream of loan events, and prove that the '
                'accumulating snapshot does not depend on event order or repetition.',
        'setup': '<p>Python 3.9 or later; nothing to install. Save <code>fact_types_lab.py</code> and '
                 '<code>test_fact_types.py</code> in one folder. The lender and its loans are invented.</p>',
        'steps': [
            '<strong>Read the events.</strong> Four applications: one paid out with repayments, one declined, one '
            'paid out after a slow credit check, one still in progress.',
            '<strong>Run it.</strong> <code>python fact_types_lab.py</code>.',
            '<strong>Transaction fact.</strong> Fifteen rows, one per event.',
            '<strong>Periodic snapshot.</strong> APP1 has a January row although it made no repayment in January.',
            '<strong>Accumulating snapshot.</strong> One row per application with milestone dates, lags and status; '
            'the average days to decision covers decided applications only.',
            '<strong>Replay.</strong> All events are applied again in reverse order and then forwards; the rows do '
            'not change.',
            '<strong>Factless fact.</strong> Two applications were eligible for the promotion; one became a loan.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_fact_types.py</code> shuffles the events '
            'five times and checks the snapshot each time.',
        ],
        'code': [
            {'title': 'fact_types_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'fact_types/fact_types_lab.py',
             'output': 'fact_types/fact_types_lab'},
            {'title': 'test_fact_types.py', 'lang': 'python', 'status': 'tested',
             'file': 'fact_types/test_fact_types.py'},
        ],
        'verify': '''<ul>
<li>APP1 month-end balances 10000, 9550, 9100; APP3 7500 then 7100.</li>
<li>APP1 4 days to decision and 7 to payout; APP3 14 and 21; APP2 declined after 2; APP4 in progress.</li>
<li>Average days to decision 6.67 (APP1, APP2, APP3).</li>
<li>Rows identical after replay; all four tests pass.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a "referred" step that can repeat, and decide what the accumulating snapshot stores. Derive the number of
referrals from the transaction fact.</li>
<li>Add a daily snapshot for the last 14 days only, alongside the monthly one.</li>
<li>Add a reconciliation test: count of approved milestones equals count of approved events.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-sla-report',
            'title': 'A claims service-level report rebuilt from events every night',
            'industry': 'Insurance',
            'kind': 'Design improvement',
            'context': 'An insurer reports how long claims take from notification to settlement, by step.',
            'architecture': 'Only a claim event fact exists; the report pivots events per claim nightly with '
                            'complex SQL.',
            'volume': 'Illustrative: hundreds of thousands of open claims, millions of events.',
            'problem': 'The report is slow, and three teams compute "days to settle" differently.',
            'symptoms': '<ul><li>Large nightly pivots.</li><li>Different handling of reopened claims.</li></ul>',
            'impact': 'Service-level figures disputed with the regulator\'s complaints data.',
            'investigation': '<ol><li>Collect the definitions.</li><li>Identify milestones and rules for repeats.'
                             '</li></ol>',
            'root_cause': 'No accumulating snapshot; milestone logic repeated in reports.',
            'mitigation': 'Freeze one definition for external reporting.',
            'solution': 'Build an accumulating snapshot with agreed milestone rules (first notification, final '
                        'settlement), lags and status, updated idempotently; keep events for loops.',
            'steps': '<ol><li>Agree rules.</li><li>Build and backfill.</li><li>Reconcile counts with events.</li>'
                     '<li>Retire report-level logic.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Milestone update rule',
                     'src': '''UPDATE fact_claim_pipeline
SET settled_date = COALESCE(MAX(settled_date, :event_date), :event_date)   -- final settlement wins
WHERE claim_id = :claim_id;
-- days_to_settle is recomputed from notified_date and settled_date after each batch'''},
            'alternatives': '<ul><li>A view over events with window functions: one definition, slower.</li></ul>',
            'tradeoffs': 'A snapshot is fast and consistent but needs careful update logic.',
            'validation': 'Snapshot counts per milestone equal event counts.',
            'monitoring': 'Claims stuck in a status beyond a threshold.',
            'interview': '"Every team pivoted events differently. I built an accumulating snapshot with agreed '
                         'milestone rules and idempotent updates, reconciled to the event fact."',
        },
        {
            'id': 'sc-missing-months',
            'title': 'Loan book report missing loans with no activity',
            'industry': 'Banking',
            'kind': 'Data correctness',
            'context': 'A lender reports the outstanding loan book by month-end.',
            'architecture': 'Month-end balance computed by grouping repayments in the month.',
            'volume': 'Illustrative: hundreds of thousands of loans, some on payment holidays.',
            'problem': 'The loan book drops in months when many borrowers are on payment holidays.',
            'symptoms': '<ul><li>Loans with no repayment in a month vanish from that month.</li></ul>',
            'impact': 'Under-reported exposure.',
            'investigation': '<ol><li>Compare with the core system\'s month-end balances.</li></ol>',
            'root_cause': 'Built from activity, not as a periodic snapshot of every open loan.',
            'mitigation': 'Use the core system\'s month-end extract.',
            'solution': 'A periodic snapshot enumerating every open loan at every month-end, with the balance from '
                        'all transactions to date.',
            'steps': '<ol><li>Enumerate open loans per month-end.</li><li>Compute balances.</li><li>Reconcile.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Snapshot from things times periods',
                     'src': '''INSERT INTO fact_loan_month_end (month_end, loan_key, balance)
SELECT m.month_end, l.loan_key, SUM(t.amount)
FROM month_ends m
JOIN dim_loan l ON l.opened_on <= m.month_end AND (l.closed_on IS NULL OR l.closed_on > m.month_end)
JOIN fact_loan_txn t ON t.loan_key = l.loan_key AND t.txn_date <= m.month_end
GROUP BY m.month_end, l.loan_key;'''},
            'alternatives': '<ul><li>Take balances from the core system directly.</li></ul>',
            'tradeoffs': 'Computed snapshots are reproducible from transactions; source balances are authoritative.',
            'validation': 'Equals the core system at each month-end.',
            'monitoring': 'Loan counts per month-end versus open loans.',
            'interview': '"The loan book was built from monthly activity, so quiet loans disappeared. I built a '
                         'periodic snapshot over every open loan at every month-end and reconciled it to the core '
                         'system."',
        },
        {
            'id': 'sc-offer-uptake',
            'title': 'Offer uptake that could not be measured',
            'industry': 'Telecommunications',
            'kind': 'Missing data',
            'context': 'A mobile operator targets upgrade offers at customers near contract end.',
            'architecture': 'Only accepted offers are recorded.',
            'volume': 'Illustrative: hundreds of thousands of eligible customers per campaign.',
            'problem': 'Marketing asks for uptake rate; nobody knows who was eligible.',
            'symptoms': '<ul><li>Acceptances known; eligibility recomputed differently each time.</li></ul>',
            'impact': 'Campaign effectiveness cannot be measured.',
            'investigation': '<ol><li>Find where eligibility is decided: the campaign tool, not stored.</li></ol>',
            'root_cause': 'Coverage (eligibility) was never recorded.',
            'mitigation': 'Recompute eligibility from a snapshot of contract data, with caveats.',
            'solution': 'A factless coverage fact recording each customer, campaign and eligibility date at '
                        'targeting time.',
            'steps': '<ol><li>Write eligibility at targeting time.</li><li>Join to acceptances for uptake.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Uptake from a coverage fact',
                     'src': '''SELECT c.campaign_key,
       COUNT(*) AS eligible,
       COUNT(a.customer_key) AS accepted,
       1.0 * COUNT(a.customer_key) / COUNT(*) AS uptake
FROM fact_campaign_eligibility c
LEFT JOIN fact_offer_acceptance a
  ON a.customer_key = c.customer_key AND a.campaign_key = c.campaign_key
GROUP BY c.campaign_key;'''},
            'alternatives': '<ul><li>Store eligibility as an attribute on a snapshot.</li></ul>',
            'tradeoffs': 'Coverage facts can be large but are the only way to count non-events.',
            'validation': 'Eligible counts match the campaign tool.',
            'monitoring': 'Coverage rows per campaign launch.',
            'interview': '"Uptake needs the denominator. We recorded eligibility as a factless coverage fact at '
                         'targeting time and joined acceptances to it."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['types'], 'format': 'Conceptual',
         'q': 'Name the three fact table types and the grain of each.',
         'hint': 'Event, period, process instance.',
         'solution': 'Transaction: one row per event. Periodic snapshot: one row per thing per period. '
                     'Accumulating snapshot: one row per process instance, updated as milestones occur.',
         'why': 'Grain defines the type.', 'alternatives': 'Factless facts are a fourth, measure-free kind.',
         'mistakes': 'Calling any aggregate a snapshot.', 'interview': 'Event, period, process instance.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['snapshot'], 'format': 'Multiple choice',
         'q': 'Which fact type has rows for periods with no activity?',
         'options': ['Transaction', 'Periodic snapshot', 'Accumulating snapshot', 'None'], 'answer': 1,
         'hint': 'State at regular intervals.', 'solution': 'Periodic snapshots record state every period.',
         'why': 'Position exists even without events.', 'alternatives': 'Derive from transactions plus a calendar.',
         'mistakes': 'Building snapshots from activity only.', 'interview': 'Periodic snapshots include quiet periods.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['accumulating'], 'format': 'Conceptual',
         'q': 'Why does an accumulating snapshot have several date keys?',
         'hint': 'Milestones.', 'solution': 'One per milestone (submitted, approved, paid out), so lags and '
                                            'pipeline position can be measured on one row.',
         'why': 'The process instance is the grain.', 'alternatives': 'Role-playing date views.',
         'mistakes': 'One date column with the latest status date.', 'interview': 'A date per milestone.',
         'related': ['#diagrams']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['factless'], 'format': 'Conceptual',
         'q': 'What is a factless fact table? Give two uses.',
         'hint': 'No measures.', 'solution': 'A fact table with keys but no measures. Uses: recording events '
                                             '(attendance) and recording coverage (eligibility, promotions) so '
                                             'non-events can be counted.',
         'why': 'Counting rows is the measure.', 'alternatives': 'A flag on another fact, if the grain matches.',
         'mistakes': 'Not recording eligibility.', 'interview': 'Factless facts count events and coverage.',
         'related': ['#scenarios']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'For a mortgage business, which fact types would you build for: completions per month; the mortgage '
              'book at each month-end; time from application to offer?',
         'hint': 'Three questions.',
         'solution': 'Completions: transaction fact (or milestone counts). Book: periodic snapshot. Time to offer: '
                     'accumulating snapshot.',
         'why': 'Each question matches one type.', 'alternatives': 'Derive all from a rich transaction fact, slower.',
         'mistakes': 'One fact for all three.', 'interview': 'One process, three fact types, reconciled.',
         'related': ['#diagrams']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['lags'], 'format': 'Scenario',
         'q': 'The average "days to payout" on a dashboard improves while operations say things are slower. How?',
         'hint': 'Who is in the average?',
         'solution': 'Only paid-out applications have a lag; slow ones still in progress are excluded, so the '
                     'average looks better as the backlog grows. Report the population, add ageing of open items, '
                     'and use percentiles.',
         'why': 'Survivorship in lag measures.', 'alternatives': 'Time-to-event analysis that includes open items.',
         'mistakes': 'Reporting lags without counts of open items.',
         'interview': 'Lag averages exclude open items; I add ageing and counts.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['snapshot-size'], 'format': 'Architecture design',
         'q': 'A daily snapshot of 50 million accounts for 7 years is proposed. Assess and propose alternatives.',
         'hint': 'Things times periods.',
         'solution': 'About 128 billion rows (50 million x 2,557 days). Alternatives: monthly history plus a '
                     'recent daily window; a change-based fact with derived daily states; partitioning by date '
                     'with retention tiers.',
         'why': 'Row count grows with things x periods.',
         'alternatives': 'Compute daily balances on demand for small populations.',
         'mistakes': 'Daily snapshots for everything forever.', 'interview': 'Size snapshots; tier the history.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['idempotency'], 'format': 'Debugging',
         'q': 'After a pipeline rerun, some applications show "approved" status although they were declined after '
              'approval was revoked. What design flaw allows this?',
         'hint': 'Status from the last processed event.',
         'solution': 'Status set from the last event processed, so the replay order decides it. Derive status from '
                     'milestone columns with explicit precedence rules, independent of processing order.',
         'why': 'Replays reorder events.', 'alternatives': 'Process strictly in event-time order with sequence numbers.',
         'mistakes': 'Last-write-wins on derived fields.', 'interview': 'Derive status from milestones, not arrival order.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['loops'], 'format': 'Architecture design',
         'q': 'Applications can be referred back several times. How do you model this?',
         'hint': 'One row cannot hold many dates.',
         'solution': 'Keep the accumulating snapshot with agreed rules (first submission, final decision) plus '
                     'counts (number of referrals, total days in referral), and a transaction fact of state '
                     'changes for detailed loop analysis with window functions.',
         'why': 'Each structure answers different questions.', 'alternatives': 'A state-duration fact (one row per '
                                                                              'status spell).',
         'mistakes': 'Overwriting dates on each loop.', 'interview': 'Snapshot with rules and counts, plus state history.',
         'related': ['advanced-sql-data-modelling/analytical-sql-ctes-windows']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['reconciliation'], 'format': 'Configuration',
         'q': 'Which reconciliation tests link the three fact types of one process?',
         'hint': 'Counts and balances.',
         'solution': 'Milestone counts in the accumulating snapshot equal event counts by type; periodic balances '
                     'equal the sum of transactions to each period-end; every process instance in events has one '
                     'snapshot row.',
         'why': 'They must tell one story.', 'alternatives': 'Statistical checks on volumes.',
         'mistakes': 'Testing each fact alone.', 'interview': 'Snapshots reconcile to transactions.',
         'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['closing'], 'format': 'Scenario',
         'q': 'A late repayment for January arrives in March, after January\'s loan book was reported. What should '
              'the periodic snapshot do?',
         'hint': 'Reproducibility versus correctness.',
         'solution': 'Decide by policy: for regulatory figures, keep January as reported and record the correction '
                     'in the period it was made (or keep both versions with recorded-at dates, bitemporally); for '
                     'internal analysis, restate January and record the restatement.',
         'why': 'Both "as reported" and "as now known" are valid questions.',
         'alternatives': 'Separate as-reported and restated snapshots.',
         'mistakes': 'Silently restating closed periods.', 'interview': 'Closed periods change only by policy; '
                                                                       'keep both views if needed.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['semi-additive'], 'format': 'Conceptual',
         'q': 'Which measures in a periodic snapshot are typically semi-additive, and which are additive?',
         'hint': 'Levels and flows.',
         'solution': 'Balances and counts of open items are levels (semi-additive across time). Amounts or counts '
                     '"in the period" (repayments in month) are flows (additive).',
         'why': 'Snapshots often mix both.', 'alternatives': 'Separate flow facts.',
         'mistakes': 'Summing balances over months.', 'interview': 'Levels semi-additive, flows additive.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design the facts for an e-commerce order fulfilment process: order, pick, pack, ship, deliver, '
              'return.',
         'hint': 'Events, pipeline and positions.',
         'solution': 'Transaction fact of fulfilment events (line grain); accumulating snapshot per order line '
                     'with milestone dates and lags; periodic snapshot of open orders and inventory by day; '
                     'factless fact for promised delivery slots; reconciliation tests between them.',
         'why': 'Operations, finance and customer service ask different questions.',
         'alternatives': 'Order-level snapshot if lines always move together.',
         'mistakes': 'Choosing order grain when lines ship separately.',
         'interview': 'Line-level events and pipeline, daily positions, coverage for promises.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['streaming'], 'format': 'Architecture design',
         'q': 'How would you maintain an accumulating snapshot from a streaming source with late and duplicate '
              'events?',
         'hint': 'Idempotent merges.',
         'solution': 'Upsert per process instance using MERGE keyed on the instance ID; each event updates only '
                     'its milestone column with MIN or MAX rules; derive status and lags in a deterministic step; '
                     'deduplicate events by event ID; reprocess late events without special cases.',
         'why': 'Idempotent updates make late and duplicate events harmless.',
         'alternatives': 'Rebuild affected instances from the event store.',
         'mistakes': 'Appending snapshot rows instead of updating.',
         'interview': 'MERGE with per-milestone MIN or MAX rules; status derived after.',
         'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['governance'], 'format': 'Open-ended',
         'q': 'An executive dashboard mixes measures from all three fact types. What governance would you put in '
              'place?',
         'hint': 'Definitions, aggregation and periods.',
         'solution': 'Certified metric definitions with aggregation rules and population (for lags), clear '
                     'period semantics (as-of date for levels, period for flows), reconciliation between facts, '
                     'and labels on each tile stating its definition.',
         'why': 'Mixed fact types are easy to misread.', 'alternatives': 'Separate dashboards by question type.',
         'mistakes': 'Unlabelled lags and balances.', 'interview': 'Certified metrics with rules, periods and '
                                                                  'reconciliation.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
    ],
    'mistakes': [
        {'title': 'Snapshots built from activity', 'why': 'Things without events in a period vanish.',
         'detect': 'Counts per period drop in quiet periods.', 'instead': 'Enumerate things x periods.',
         'caveat': 'Sparse snapshots are fine if documented and gaps are filled at query time.'},
        {'title': 'Order-dependent milestone updates', 'why': 'Replays change results.',
         'detect': 'Different rows after reruns.', 'instead': 'Per-milestone MIN or MAX; derived status.',
         'caveat': 'Some rules need the latest value; use MAX by event time, not arrival.'},
        {'title': 'Lags without populations', 'why': 'Survivorship bias.',
         'detect': 'Improving averages with a growing backlog.', 'instead': 'Report counts, ageing, percentiles.',
         'caveat': 'None.'},
        {'title': 'Not recording coverage', 'why': 'Non-events cannot be counted.',
         'detect': 'Uptake rates recomputed differently each time.', 'instead': 'Factless coverage facts.',
         'caveat': 'If eligibility is fully reproducible from history, it can be derived.'},
    ],
    'decision': {
        'intro': 'Choose by the question, and expect to build more than one.',
        'rows': [
            ('Counts and amounts over any period', 'Transaction fact', 'Atomic and additive.'),
            ('Positions at period ends', 'Periodic snapshot', 'Levels for every thing every period.'),
            ('Durations between process steps', 'Accumulating snapshot', 'One row per instance with milestones.'),
            ('Processes with loops', 'State-change fact plus snapshot rules', 'Keeps full history.'),
            ('What could have happened', 'Factless coverage fact', 'Counts non-events.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Which fact type is updated after rows are inserted?',
             'options': ['Transaction', 'Periodic snapshot (closed periods)', 'Accumulating snapshot', 'Factless'],
             'answer': 2, 'explain': 'Milestones fill in over time.', 'topic': 'Types'},
            {'q': 'In the lab, what is APP1\'s balance at February end?',
             'options': ['10000', '9550', '9100', '450'], 'answer': 1, 'explain': '10000 - 450.', 'topic': 'Lab'},
            {'q': 'Row count of a periodic snapshot grows with:',
             'options': ['Events', 'Things x periods', 'Milestones', 'Users'], 'answer': 1,
             'explain': 'One row per thing per period.', 'topic': 'Sizing'},
            {'q': 'How does the lab make milestone updates order-independent?',
             'options': ['Sorting events', 'MIN per milestone column and derived status', 'Locks', 'Deleting rows'],
             'answer': 1, 'explain': 'Each event affects only its own column.', 'topic': 'Idempotency'},
            {'q': 'Which fact records eligibility to count non-uptake?',
             'options': ['Transaction', 'Factless coverage', 'Periodic snapshot', 'Aggregate'], 'answer': 1,
             'explain': 'Coverage rows are the denominator.', 'topic': 'Factless'},
            {'q': 'Average days to decision in the lab covers:',
             'options': ['All applications', 'Decided applications only', 'Paid-out only', 'In progress only'],
             'answer': 1, 'explain': 'APP4 has no decision yet.', 'topic': 'Lags'},
        ],
        'assignment': '<p>For a process you know (or patient referrals in a hospital), list three business questions '
                      'and the fact type for each; write grain statements; extend the lab with your events; and add '
                      'two reconciliation tests between the fact types.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: questions and types 3, grains 2, implementation 3, '
                   'reconciliation 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Transaction: events. Periodic: states per period. Accumulating: milestones per instance.',
                  'Periodic snapshots include quiet periods.', 'Accumulating snapshots update; make them '
                  'idempotent.', 'Lags need their population.', 'Factless facts count coverage.',
                  'Reconcile snapshots to transactions.'],
        'terms': [('Transaction fact', 'One row per event; insert only.'),
                  ('Periodic snapshot', 'One row per thing per period.'),
                  ('Accumulating snapshot', 'One row per process instance with milestone dates.'),
                  ('Factless fact', 'Keys without measures.'), ('Lag', 'Duration between milestones.')],
        'configs': [('Milestone update', 'COALESCE(MIN(existing, new), new)', 'Idempotent'),
                    ('Snapshot build', 'things x periods join', 'No missing periods'),
                    ('Status', 'Derived from milestone columns', 'Order-independent')],
        'practices': ['Build the transaction fact first.', 'Test idempotency by replay.', 'Tier snapshot history.',
                      'Record coverage at decision time.'],
        'talking': ['One process, three questions, three fact types.', 'Never derive status from arrival order.',
                    'You cannot count what you did not record.'],
    },
    'references': [
        {'title': 'Kimball Group: Dimensional Modeling Techniques (fact table types)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Transaction, periodic and accumulating snapshot, factless facts.'},
        {'title': 'SQLite documentation: UPSERT', 'url': 'https://www.sqlite.org/lang_upsert.html',
         'version': 'SQLite 3.24 and later', 'note': 'Insert-or-update patterns used for snapshots.'},
        {'title': 'PostgreSQL documentation: MERGE', 'url': 'https://www.postgresql.org/docs/current/sql-merge.html',
         'version': 'PostgreSQL 15 and later', 'note': 'Set-based upserts for accumulating snapshots.'},
        {'title': 'Delta Lake documentation: Table deletes, updates and merges',
         'url': 'https://docs.delta.io/latest/delta-update.html', 'version': 'Delta Lake 3.x',
         'note': 'MERGE for lakehouse snapshots.'},
    ],
}
