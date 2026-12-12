"""Chapter: case study, designing a greenfield data platform (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/greenfield_platform. Larkfield Parcels is fictional
and all costs are invented.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'greenfield-platform-case-study',
    'title': 'Case Study: Designing a Greenfield Data Platform',
    'description': 'Take a fictional parcel company from stakeholder interviews to an approved first release, with a running pipeline '
                   'as the evidence.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite 3.24 or later (standard library only). Costs are invented.',
    'lab_minutes': 75,
    'prerequisites': ['All earlier chapters of this module. The case uses each of them once.'],
    'objectives': [
        'Choose a first release that is small and valuable.',
        'Trace a decision from interview to requirement to running check.',
        'Build a first release that survives late data, corrections, bad lines and a crash.',
        'Prepare an approval pack in which each claim points to evidence.',
        'Defend scope, cost and open risks before a review board.',
    ],
    'why': '<p>"Greenfield" sounds like freedom. In practice it means no history to copy, no agreed definitions and many expectations. The usual failure is a year of foundations before anyone uses anything.</p>'
           '<p>This case goes the other way. Larkfield Parcels needs a trustworthy on-time figure, because a new contract includes penalties. That single need is enough to justify three sources, one governed metric and the habits '
           'the platform will need later. You run five nights of it, with everything that goes wrong in real life, and then ask a board to approve it on evidence.</p>',
    'roles': ['Data Architect', 'Senior Data Engineer', 'Solution Architect'],
    'outcomes': ['A worked example of an architecture from need to approval.', 'A small but complete platform you can extend.', 'An approval pack generated from evidence.'],
    'concepts': {
        'simple': '<p>The case in one paragraph: Larkfield delivers 400,000 parcels a day from 22 depots. Three teams report different on-time rates. A contract with penalties starts in January. There is no shared platform, the data team has four engineers, '
                  'and the budget for running costs is 4 thousand pounds a month (an invented figure).</p>' + ul(
            '<strong>First release</strong>: parcels, scans and claims, and one metric, on-time delivery by promised day.',
            '<strong>Not in the first release</strong>: streaming, machine learning, a second region and 14 other sources.',
            '<strong>Success</strong>: one figure that operations, customer service and finance all use.'),
        'intermediate': '''
<p><strong>From interviews to requirements.</strong> Operations wants yesterday's figure by 06:00. Finance wants every received line accounted for, and the same answer when a night is repeated. Privacy wants no customer details in reports. Each becomes a
requirement with a measure, an owner and a "must" or "should".</p>
<p><strong>From requirements to design.</strong> Keep every raw line, so that anything can be rebuilt. Load by key, so that repeats are harmless. Quarantine bad lines with a reason. Build gold from silver only. Batch each night is enough, because nobody asked
for anything faster than 06:00.</p>
<p><strong>What five nights show.</strong> On night 2, parcel P4 counts as late: its handheld was offline. The scan arrives on night 4, and day 2 changes from 1 of 2 to 2 of 2. A customer moves P6 from day 3 to day 5, and it moves in the metric. A claim is corrected from
2,500 to 1,800 pence. Night 3 is killed before gold and simply run again. None of it needs manual work.</p>''',
        'advanced': '''
<p><strong>Evidence in place of promises.</strong> The approval pack in the lab is produced by running the platform. "Every line is in silver or quarantine" is a query. "Repeating the nights changes nothing" repeats them. "Can be rebuilt from raw" rebuilds it in an empty
database and compares. Each check runs on a copy, because a rerun can repair damage that the next check should have found. A board can ask to see any of them.</p>
<p><strong>Restated numbers are a decision.</strong> Day 2 changed after it was published. That is right for operations and difficult for finance, who send invoices. Larkfield publishes a provisional figure the next morning and a closed figure after five days, with later
corrections as separate entries.</p>
<p><strong>The gate protects readers.</strong> On a night when most lines are bad, the run stops before gold, and the last good figures stay. The run log says why. Silver keeps the good line, because that work is sound and repeatable.</p>
<p><strong>One thing is not shown.</strong> Loss of a region has not been rehearsed. It is a "should", so the board approves with a condition. Hiding it would be the only real mistake.</p>''',
        'architect': '''
<p><strong>Boring on purpose.</strong> At 3.6 million scans a day, about 1.26 GB, a managed warehouse with a scheduler is enough. Streaming, a mesh and a feature store solve problems that Larkfield does not have. Write down when that would change: for
example, when a customer-facing page needs positions within minutes.</p>
<p><strong>Invest in habits, not in size.</strong> Raw history, keys, owners, tests, decision records and a run log are cheap now and expensive to add later. Distributed computing is the opposite: easy to adopt when the volume demands it.</p>
<p><strong>Plan the second release from the first.</strong> The capability map says which capability is blocked next. The reference pipeline makes a new source a few lines. The measured time for the first three sources gives an honest estimate for the
next fourteen.</p>
<p><strong>Who runs it?</strong> Four engineers can own a small platform with managed parts. They cannot also run a cluster of their own. The team you have is one of the constraints, and the board should hear that from you.</p>''',
    },
    'diagrams': [
        {'id': 'platform', 'title': 'Larkfield\'s first release',
         'caption': 'Three sources, one metric. The gate stops publication. Everything after raw can be rebuilt.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="pl-t pl-d" class="dg">
<title id="pl-t">First release of the platform</title>
<desc id="pl-d">Booking database, scan gateway and claims app are stored line by line in raw. Silver is loaded by key. Bad lines go to quarantine. A gate checks the share of bad lines before gold on_time is rebuilt from silver.</desc>
<g class="dg-box"><rect x="10" y="15" width="120" height="34" rx="4"/><rect x="10" y="62" width="120" height="34" rx="4"/><rect x="10" y="109" width="120" height="34" rx="4"/></g><rect class="dg-acc" x="170" y="45" width="95" height="68" rx="4"/><rect class="dg-acc" x="300" y="45" width="95" height="68" rx="4"/><rect class="dg-warn" x="430" y="55" width="70" height="48" rx="4"/><rect class="dg-acc" x="535" y="45" width="95" height="68" rx="4"/><rect class="dg-warn" x="285" y="155" width="125" height="44" rx="4"/>
<g class="dg-txt"><text x="20" y="37">bookings</text><text x="20" y="84">scan gateway</text><text x="20" y="131">claims app</text><text x="182" y="74">raw</text><text x="312" y="74">silver</text><text x="447" y="84">gate</text><text x="547" y="74">gold</text><text x="297" y="182">quarantine</text></g>
<g class="dg-mut"><text x="182" y="95">every line</text><text x="312" y="95">by key</text><text x="547" y="95">on time</text></g>
<g class="dg-line"><line x1="130" y1="32" x2="170" y2="62"/><line x1="130" y1="79" x2="170" y2="79"/><line x1="130" y1="126" x2="170" y2="96"/><line x1="265" y1="79" x2="300" y2="79"/><line x1="395" y1="79" x2="430" y2="79"/><line x1="500" y1="79" x2="535" y2="79"/><line x1="347" y1="113" x2="347" y2="155"/></g></svg>'''},
        {'id': 'nights', 'title': 'Day 2 across four nights',
         'caption': 'From the lab. A late scan corrects an earlier day without manual work.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ni-t ni-d" class="dg">
<title id="ni-t">On-time count for day 2 as it was published each night</title>
<desc id="ni-d">Night 2 publishes 1 of 2. Night 3 is killed and rerun and still shows 1 of 2. Night 4 receives the late scan for parcel P4 and shows 2 of 2. Night 5 receives the scan again and nothing changes.</desc>
<g class="dg-box"><rect x="10" y="40" width="140" height="66" rx="4"/><rect x="170" y="40" width="140" height="66" rx="4"/><rect x="490" y="40" width="140" height="66" rx="4"/></g><rect class="dg-acc" x="330" y="40" width="140" height="66" rx="4"/>
<g class="dg-txt"><text x="20" y="64">night 2: 1 of 2</text><text x="180" y="64">night 3: 1 of 2</text><text x="340" y="64">night 4: 2 of 2</text><text x="500" y="64">night 5: 2 of 2</text></g>
<g class="dg-mut"><text x="20" y="88">P4 has no scan</text><text x="180" y="88">killed, rerun</text><text x="340" y="88">late scan of P4</text><text x="500" y="88">scan sent again</text></g>
<g class="dg-line"><line x1="150" y1="73" x2="170" y2="73"/><line x1="310" y1="73" x2="330" y2="73"/><line x1="470" y1="73" x2="490" y2="73"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run the first release for five nights, then present it for approval with evidence.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Work out by hand</strong> the on-time figure for each promised day from <code>DAYS</code> in <code>platform_model.py</code>.',
            '<strong>Run</strong> <code>python greenfield_lab.py</code>. On which night did each surprise appear?',
            '<strong>Read</strong> <code>evidence()</code> in <code>approval.py</code>. For each requirement, say what would make it fail.',
            '<strong>Cause a failure</strong>: delete one silver row before the pack is made. Which requirements notice?',
            '<strong>Add a requirement</strong> from the earlier chapters, such as freshness, with its measure.',
            '<strong>Add a fourth source</strong>, vehicle trips, by configuration only. Then write the decision record for the second release.',
        ],
        'code': [
            tested('platform_model.py: the platform and five nights of data', 'greenfield_platform/platform_model.py'),
            tested('approval.py: requirements checked against the running platform', 'greenfield_platform/approval.py'),
            tested('greenfield_lab.py', 'greenfield_platform/greenfield_lab.py', 'greenfield_platform/greenfield_lab'),
            tested('test_greenfield.py', 'greenfield_platform/test_greenfield.py'),
        ],
        'verify': ul('Day 2 changes from 1 of 2 to 2 of 2 on night 4.', 'Parcel P6 counts on day 5 and no longer on day 3.', 'The result is the same whichever step of night 3 is killed.',
                     'All six "must" requirements have evidence; the outcome is approved with one condition.', 'A mostly bad night leaves gold unchanged.'),
        'extend': ul('Publish provisional and closed figures, with corrections after closing as separate rows.', 'Replace SQLite with Spark and Delta, keep the tests, and compare. Module 4 has the pieces.'),
    },
    'scenarios': [
        {'id': 'sc-foundations', 'title': 'A year of foundations', 'industry': 'Manufacturing', 'kind': 'Scope', 'context': 'A new platform programme planned twelve months of infrastructure.', 'architecture': 'Cloud landing zone, streaming, catalogue and three environments.', 'volume': 'Illustrative.',
         'problem': 'At month nine, no business user had seen anything.', 'symptoms': ul('Status reports about components, not uses.'), 'impact': 'The sponsor cut the budget by half.', 'investigation': ol('Asked each component: which use needs you in the next three months?'), 'root_cause': 'The plan was organised by technology instead of by use.',
         'mitigation': 'Stopped streaming and the third environment.', 'solution': 'One metric for one plant in eight weeks, with the same habits: raw history, keys, owners and tests.', 'steps': ol('Choose one decision to improve.', 'Build the thinnest path to it.', 'Reuse that path for the next use.'),
         'code': snippet('Plan by use, not by layer', '''release   use                               adds to the platform
1         one on-time figure for penalties   raw, silver by key, gate, run log
2         claims settled in two days         document source, case table
3         route planning                     vehicle trips, hourly loads
later     live tracking page                 streaming, when a user needs minutes''', 'text'),
         'alternatives': ul('A short foundation phase of four weeks with a fixed end.'), 'tradeoffs': 'Some parts will be rebuilt as needs grow.', 'validation': 'A named user makes a real decision with it.', 'monitoring': 'Uses in production per quarter.', 'interview': '"Each release must be used by somebody, or it is not a release."'},
        {'id': 'sc-restated', 'title': 'The invoice that no longer matched', 'industry': 'Logistics', 'kind': 'Restatement', 'context': 'Penalties were calculated from the on-time metric.', 'architecture': 'Gold rebuilt each night, including earlier days.', 'volume': 'Illustrative.', 'problem': 'A customer\'s invoice could not be reproduced a week later.',
         'symptoms': ul('Late scans had changed the day after invoicing.'), 'impact': 'A dispute with the largest customer.', 'investigation': ol('Rebuilt the figure as it was known on the invoice date.'), 'root_cause': 'One table served two needs: the latest truth, and the figure that was invoiced.', 'mitigation': 'Sent a credit note with an explanation.',
         'solution': 'A closed figure five days after the promised day. Later changes become adjustments in the next invoice.', 'steps': ol('Agree the closing day with finance.', 'Store closed figures without changing them.', 'Book differences as adjustments.'),
         'code': snippet('Closed figures and later adjustments', '''INSERT INTO on_time_closed (promised_day, parcels, on_time, closed_on)
SELECT promised_day, parcels, on_time, :today FROM gold_on_time
WHERE promised_day = :today - 5 AND promised_day NOT IN (SELECT promised_day FROM on_time_closed);

SELECT g.promised_day, g.on_time - c.on_time AS adjustment
FROM gold_on_time g JOIN on_time_closed c USING (promised_day) WHERE g.on_time <> c.on_time;'''),
         'alternatives': ul('Bitemporal tables, when many figures need history. See Module 1.'), 'tradeoffs': 'Two figures to explain.', 'validation': 'Reproduce last month\'s invoices.', 'monitoring': 'Size of adjustments. If it grows, close later.', 'interview': '"Operations wanted the latest truth and finance wanted a fixed one. Both were right."'},
        {'id': 'sc-approval', 'title': 'The board that said "show me"', 'industry': 'Insurance', 'kind': 'Approval', 'context': 'A team presented 48 slides for approval.', 'architecture': 'New claims platform.', 'volume': 'Illustrative.', 'problem': 'Asked how a lost record would be noticed, nobody could answer.',
         'symptoms': ul('Claims such as "fully resilient" with no test.'), 'impact': 'The decision moved by six weeks.', 'investigation': ol('Listed each claim and looked for its proof.'), 'root_cause': 'The pack described intentions.', 'mitigation': 'Withdrew the claims without proof.',
         'solution': 'A two-page pack: requirements with evidence, open risks with owners, cost, and the decision requested. The checks run live.', 'steps': ol('One line per requirement.', 'A check for each "must".', 'Say what is not shown.', 'Ask for one clear decision.'),
         'code': tested('A pack made from checks', 'greenfield_platform/approval.py'), 'alternatives': ul('A written pack read in silence before the discussion.'), 'tradeoffs': 'Building the checks takes time before approval.', 'validation': 'Someone outside the team reruns the pack.', 'monitoring': 'The same checks, every night after go-live.',
         'interview': '"I removed every adjective that had no test."'},
    ],
    'questions': [
        Q(1, 'E', 'scope', 'Conceptual', 'Why does Larkfield\'s first release contain only one metric?', 'Value and learning.', 'It solves an urgent problem, can be delivered quickly, and still exercises the whole path from source to user.', 'A thin, complete path teaches more than a wide, unfinished one.', 'Two metrics, if they share the same data.', 'Building all sources first.',
          'Thin, complete and used.'),
        Q(2, 'E', 'batch', 'Multiple choice', 'Why does the design use a nightly batch?', 'Who asked for what?', 'The agreed need is yesterday\'s figure by 06:00.', 'Requirements choose the technique.', 'Hourly loads, if a use needs them.', 'Choosing streaming to be ready for the future.', 'No requirement, no streaming.', '#concepts',
          options=['Streaming is impossible with scans', 'The agreed need is a figure by 06:00', 'Batch is always cheaper', 'The team does not know streaming'], answer=1),
        Q(3, 'E', 'raw', 'Conceptual', 'Why keep every raw line, even the bad ones?', 'What if a rule is wrong?', 'So that silver and gold can be rebuilt when rules change, and so that bad lines can be explained and repaired.', 'You cannot repeat what you did not keep.', 'Set a retention period and cover deletion requests.', 'Dropping bad lines during parsing.', 'Raw makes mistakes repairable.', '#lab'),
        Q(4, 'E', 'gate', 'Conceptual', 'What should readers see on a night when the gate stops publication?', 'Old and honest.', 'The last good figures, with a note that says how old they are and why.', 'Stale and labelled is better than wrong.', 'Partial data for operations, clearly marked.', 'An empty report.', 'Last good version, labelled.', '#lab'),
        Q(5, 'I', 'late', 'Scenario', 'Day 2 changed from 50% to 100% two nights later. An operations manager calls it a bug. What do you say?', 'What did we know then?', 'One of two parcels had no scan on night 2 because its handheld was offline. The scan arrived on night 4 and the day was corrected. The first figure is provisional by design.', 'Late data is normal in '
          'logistics.', 'Show the share of parcels still without a scan.', 'Freezing the first figure for everyone.', 'Provisional first, corrected later, and labelled.', '#diagrams'),
        Q(6, 'I', 'sql', 'SQL', 'silver_parcels(parcel_id, promised_day) and silver_scans(parcel_id, event, at_day). Write the on-time count by promised day, where parcels without a delivery count as late.', 'Outer join, first delivery.',
          "SELECT promised_day, count(*) AS parcels, sum(coalesce(done <= promised_day, 0)) AS on_time\nFROM (SELECT p.parcel_id, p.promised_day, min(CASE WHEN s.event = 'delivered' THEN s.at_day END) AS done\n      FROM silver_parcels p LEFT JOIN silver_scans s ON s.parcel_id = p.parcel_id\n      GROUP BY p.parcel_id, p.promised_day) d\nGROUP BY promised_day ORDER BY promised_day;",
          'The left join keeps parcels with no scan, and coalesce counts them as late. (In databases without boolean sums, use CASE.)', 'A filter in the join condition instead of CASE.', 'An inner join, which removes undelivered parcels and improves the figure.', 'Missing deliveries are late, not absent.', '#lab',
          output='After night 5 of the lab: (1, 2, 1), (2, 2, 2), (3, 1, 1), (5, 1, 1).'),
        Q(7, 'I', 'crash', 'Debugging', 'Night 3 was killed after silver and before gold. What must be true for "just run it again" to be safe?', 'Each step.', 'Raw ignores lines it already has, silver updates by key only when newer, and gold is rebuilt from silver. So each step can be repeated.', 'Safety comes from each step, not from the scheduler.', 'Restart from the failed step, if state is recorded.',
          'Cleaning up by hand first.', 'Repeatable steps make reruns boring.', '#lab'),
        Q(8, 'I', 'reschedule', 'Scenario', 'A customer moves a delivery from day 3 to day 5. On which day should the parcel count?', 'Who decides?', 'Under the agreed definition, on its latest promised day, day 5. Also report the number of changed promises, so that moving dates cannot hide lateness.', 'A definition can be abused, so measure the side effect.', 'A second metric on the original promise.',
          'Deciding it silently in SQL.', 'Follow the agreed rule and watch its side effect.', '#concepts'),
        Q(9, 'A', 'evidence', 'Scenario', 'How would you prove that silver can be rebuilt from raw?', 'Actually do it.', 'Load raw into an empty database, run the same code, and compare every table. Do it regularly, and include deleted and corrected records.', 'An untested rebuild is a hope.', 'Rebuild one day each night and compare.', 'Pointing to the diagram.', 'Rebuild it and compare.', '#lab'),
        Q(10, 'A', 'coding', 'Coding', 'Write a decide() function: a failed must gives "not approved", a failed should gives "approved with conditions", otherwise "approved". Checks are (id, kind, met).', 'Musts first.',
          "def decide(checks):\n    failed = [i for i, kind, met in checks if kind == 'must' and not met]\n    if failed:\n        return 'not approved', failed\n    open_items = [i for i, kind, met in checks if kind == 'should' and not met]\n    return ('approved with conditions' if open_items else 'approved'), open_items", 'Musts are limits, and shoulds become conditions.', 'A person decides, with this as input.',
          'Averaging the results.', 'Limits block, gaps become conditions.', '#lab', output="decide([('R1', 'must', True), ('R7', 'should', False)]) returns ('approved with conditions', ['R7'])."),
        Q(11, 'A', 'sizing', 'Technology selection', '1.26 GB of raw data a day and four engineers. Warehouse, Spark cluster or streaming platform?', 'Volume and people.', 'A managed warehouse with a scheduler. The volume fits easily, SQL suits the team, and nothing needs a cluster. Record the conditions for changing: volume, freshness or workloads that SQL cannot express.', 'The smallest thing that '
          'meets the requirements.', 'A lakehouse with managed compute, if open formats matter from the start.', 'Choosing for a future that may not come.', 'Smallest fit, with written triggers for change.', '#concepts'),
        Q(12, 'A', 'negative', 'Debugging', 'All checks in an approval pack pass on every run, whatever you change. What do you suspect?', 'Can it fail?', 'The checks cannot fail: they test the wrong thing, compare a value with itself, or swallow errors. Break something on purpose, such as deleting a silver row, and see whether it is noticed.', 'A check that cannot fail proves nothing.', 'Keep the broken cases as '
          'tests.', 'Enjoying the green list.', 'Test the test by breaking something.', '#lab'),
        Q(13, 'X', 'board', 'Open-ended', 'A board member says: "One metric for this money? Our competitor has a data mesh." How do you answer?', 'Problem, not fashion.', 'Say which decision the metric improves and what the penalties cost. Show that the same path serves the next sources at a measured effort, and name the conditions under which a mesh would be worth it, such as many domains with their own data teams.', 'The answer must be '
          'about their business.', 'Offer a visit to the running system.', 'Explaining what a mesh is for twenty minutes.', 'Name the decision it improves and the trigger for more.', '#scenarios'),
        Q(14, 'X', 'second', 'Architecture design', 'Plan the second release for Larkfield.', 'What is blocked?', 'Use the capability map: claims are held back by parcels without an owner and by late claim files. Name the owner, add tests, move claims to the current template, and publish time to settle. Reuse the path, and add only what that use needs.', 'The next step comes from the blocked capability.',
          'Choose vehicle trips if the emissions report has a legal date.', 'Connecting all remaining sources.', 'Follow the most important blocked capability.', '#concepts'),
        Q(15, 'X', 'exit', 'Architecture design', 'Which choices in this design would be hardest to reverse, and how do you protect them?', 'What will others depend on?', 'Keys and the metric definition, because consumers and contracts build on them; and the length of raw history, because lost data cannot be recreated. Protect them with decision records, versioned interfaces and a generous retention. The '
          'engine is easier to replace, since the logic is plain SQL and the data is kept.', 'Interfaces and lost history outlive tools.', 'Open file formats reduce the cost of changing the engine.', 'Spending most of the effort on the choice of engine.', 'Protect keys, definitions and history.', '#decision'),
    ],
    'mistakes': [
        M('Foundations before any use', 'It seems orderly.', 'No user after nine months.', 'A thin path to one decision.', 'A few weeks for accounts, security and access.'),
        M('Designing for imagined scale', 'Nobody wants to rebuild.', 'A cluster that four people cannot run.', 'Smallest fit with written triggers.', 'Known growth with a date.'),
        M('One table for latest and invoiced', 'It is the same metric.', 'Invoices cannot be reproduced.', 'Provisional and closed figures.', 'Metrics without money or audit.'),
        M('Hiding what is not shown', 'Approval feels closer.', 'Trust is lost at the first question.', 'List open items yourself.', 'None.')],
    'decision': {'intro': 'When should Larkfield move beyond the first design?', 'rows': [
        ('A page needs positions within minutes', 'Add a stream for scans only', 'One use, one source.'),
        ('Raw volume grows many times over', 'Distributed engine, same model', 'Keys and rules stay.'),
        ('Several domains have data engineers', 'Domain-owned data products', 'Ownership moves to the source.'),
        ('A contract requires regional failover', 'Second region, rehearsed', 'Now it is a limit.'),
        ('None of these', 'Stay as it is', 'Add sources and owners instead.')]},
    'assessment': {
        'quiz': [
            Z('Release', 'What is the best sign that a first release succeeded?', ['A named user makes a decision with it', 'All sources are connected', 'The architecture is complete', 'It uses modern tools'], 'Use is the measure.'),
            Z('Late data', 'Why did day 2 change on night 4?', ['A scan from an offline handheld arrived', 'The run on night 3 failed', 'A parcel was moved to day 2', 'A claim was corrected'], 'Parcel P4 had been delivered on time.'),
            Z('Gate', 'After a mostly bad night, gold contains:', ['The last good figures', 'Nothing', 'Partial figures', 'The bad lines'], 'The run stops before gold.'),
            Z('Approval', 'Which result blocks approval in the lab?', ['A failed "must"', 'A failed "should"', 'A cost below budget', 'An owned risk'], 'Musts are limits.'),
            Z('Evidence', 'How does the pack show that a rerun is harmless?', ['It runs the nights again and compares', 'It quotes the design', 'It counts successful jobs', 'It asks the owner'], 'The claim is tested, not stated.'),
            Z('Reversal', 'Which choice is hardest to reverse?', ['Deleting raw history', 'The scheduler', 'The warehouse engine', 'The dashboard tool'], 'Lost data cannot be recreated.')],
        'assignment': '<p>Design the first release of a platform for an organisation of your choice. Deliver at most five pages: the decision it improves, requirements with measures and owners, a context view, three decision records, cost and break-even where it matters, risks with owners, and what you '
                      'left out. Build a small running version with at least four requirements checked by code, one of which you can make fail on request.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment, 20 points: scope and value 4, requirements and trace 4, design and decisions 4, running evidence 5, honesty about gaps 3. Pass: 4 of 6 and 14 of 20.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Start from one decision.', 'Thin, complete and used.', 'Every claim points to a check.', 'Provisional, then closed.', 'Write the triggers for change.'],
        'terms': [('Greenfield', 'No existing platform to replace.'), ('First release', 'The smallest complete path to a user.'), ('Approval pack', 'Requirements, evidence, risks, cost, request.'), ('Closed figure', 'A published value that no longer changes.'), ('Trigger', 'A condition that reopens a decision.')],
        'configs': [('Load', 'nightly, by key', 'Meets the 06:00 need'), ('Gate', 'more than half of lines bad', 'The lab\'s limit; tune it per source'), ('Closing', '5 days after the promised day', 'Larkfield\'s agreement with finance')],
        'practices': ['Break your own checks before the board does.', 'List what is not shown.', 'Plan by use, not by layer.'],
        'talking': ['Each release must be used by somebody.', 'I removed every adjective that had no test.', 'Boring on purpose.']},
    'references': [
        {'title': 'AWS Well-Architected: Data Analytics Lens', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html', 'version': 'latest', 'note': 'Questions to ask of an analytics design.'},
        {'title': 'Azure Well-Architected Framework', 'url': 'https://learn.microsoft.com/en-us/azure/well-architected/', 'version': 'current', 'note': 'Reliability, security, cost, operations and performance.'},
        {'title': 'arc42 documentation', 'url': 'https://docs.arc42.org/home/', 'version': 'current', 'note': 'A structure for describing the result.'},
        {'title': 'Google SRE book: Reliable Product Launches', 'url': 'https://sre.google/sre-book/reliable-product-launches/', 'version': 'online edition', 'note': 'Launch reviews and checklists.'}],
}
