"""Chapter: ADM Phases F, G and H, and requirements management (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/parallel_run. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'adm-migration-governance-change',
    'title': 'ADM in Depth: Phases F, G and H, and Requirements Management',
    'description': 'Finish the migration plan, govern delivery with a parallel run that explains every difference, and handle '
                   'change requests without losing control.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['ADM Phases D and E (this module). Requirements and architecture states (Module 5).'],
    'objectives': [
        'Say what Phases F, G and H each add after the solution has been chosen.',
        'Design a parallel run with a cutover rule agreed in advance.',
        'Separate an agreed difference from an error by its amount.',
        'Trace a change request to requirements, building blocks and work packages.',
        'Classify a change and choose the lightest process that is safe.',
    ],
    'why': '<p>Northmoor has chosen its order of work. Now comes the part where most architecture is lost: delivery. A date moves, a difference is waved through, a change request arrives in a corridor, and a year later the platform looks nothing like the design.</p>'
           '<p>Phases F, G and H are about keeping control without stopping the work. In the lab the old and the new liquidity report run side by side for ten days. They differ every single day, and nearly all of that is right. One day contains a real error that hides behind the same explanation. '
           'You build the check that finds it.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Delivery Manager', 'Lead Data Engineer'],
    'outcomes': ['A cutover rule that nobody can argue with on the day.', 'A parallel run that explains differences by amount.', 'An impact assessment for change requests.'],
    'concepts': {
        'simple': ul(
            '<strong>Phase F, Migration Planning</strong>: finish the roadmap and the plan, with costs, benefits, dependencies and dates agreed with the people who run the portfolio.',
            '<strong>Phase G, Implementation Governance</strong>: make sure that what is built is what was agreed, through contracts and reviews.',
            '<strong>Phase H, Architecture Change Management</strong>: decide what to do when needs or circumstances change after delivery.',
            '<strong>Requirements Management</strong>: in the centre of the ADM circle. It stores, checks and passes on requirements in every phase.',
            '<strong>Parallel run</strong>: old and new work side by side on the same inputs, and the results are compared.',
            '<strong>Cutover</strong>: the moment when users rely on the new system.'),
        'intermediate': '''
<p><strong>Phase F turns an order into a commitment.</strong> Phase E gave a sensible order. F adds cost, benefit and risk for each work package, checks other programmes that need the same people, and gets agreement on dates. It also decides how delivery will be governed, so that G does not start with an argument.</p>
<p><strong>Phase G works with evidence.</strong> The architect does not stand behind the developers. They agree what will be shown and when: a mapping that runs, a reconciliation, an owner for each temporary feed. A parallel run is the strongest evidence a data migration can give.</p>
<p><strong>In the lab the two reports never agree.</strong> The old workbook drops accounts whose closing was requested. The new pipeline counts them until the balance is zero, as the business decided in Phase B. So a difference of 114.60 pounds on day 1 is correct. Without an agreed rule, somebody would
"repair" the new report to match the old mistake.</p>''',
        'advanced': '''
<p><strong>Explain by amount, not by reason.</strong> On day 3 the difference is 110.86 pounds. "That is the closed accounts" sounds right, and was right on days 1 and 2. But the closed accounts are worth 115.80 that day. The remaining -4.94 comes from using yesterday's exchange rate. The expected difference has to be calculated separately,
from the accounts, and then compared.</p>
<p><strong>Agree the cutover rule before day 1.</strong> Northmoor's rule: five days in a row with nothing unexplained and the report ready by 07:00. Day 3 fails on money, day 5 on time, and each starts the count again. Cutover is allowed after day 10. A rule of two days would have allowed it after day 2, one day before the error.</p>
<p><strong>Include days that are different.</strong> Month end, a public holiday in one country, a late file, a rerun. Five quiet Tuesdays prove little. List the special days and wait for them, or simulate them.</p>
<p><strong>Keep the way back open.</strong> After cutover, run the old report for an agreed time, with an owner and an end date. Then switch it off. An old report that is still running will still be used.</p>''',
        'architect': '''
<p><strong>Changes need an address.</strong> In the lab, each change names the requirements it alters. From there you reach building blocks and work packages. "Ready by 06:30" looks like a small wish. It touches a package that is finished and one that is running. "Campaign segments daily" touches only planned work, and is cheap today.</p>
<p><strong>Three kinds of change.</strong> TOGAF distinguishes simplification, incremental change and re-architecting. The first can usually follow normal change management. The second may need a partial look at the architecture. The third goes back into the ADM. Northmoor's rule of thumb: a change that needs a new kind of building block, as
instant payments need an event stream, is re-architecting.</p>
<p><strong>Reserve meetings for the third kind.</strong> If each change waits for a board, teams will stop reporting changes. Let the team decide simplifications and record them. Ask for one architect's advice on incremental changes. Discuss only what changes the shape.</p>
<p><strong>Phase H also looks outward.</strong> A product reaches the end of support, a regulator publishes a rule, costs drift. Assign someone to watch each driver that the architecture depends on. When enough has moved, start a new cycle on purpose, and not because of an incident.</p>''',
    },
    'diagrams': [
        {'id': 'gate', 'title': 'Ten days towards a cutover',
         'caption': 'From the lab. The number is the count of good days in a row. Each bad day starts it again.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="gt-t gt-d" class="dg">
<title id="gt-t">Good days in a row during the parallel run</title>
<desc id="gt-d">Days 1 and 2 are good. Day 3 has an unexplained difference. Day 4 is good. Day 5 is late. Days 6 to 10 are good, so the cutover is allowed after day 10.</desc>
<g class="dg-box"><rect x="10" y="40" width="56" height="50" rx="4"/><rect x="72" y="40" width="56" height="50" rx="4"/><rect x="196" y="40" width="56" height="50" rx="4"/><rect x="320" y="40" width="56" height="50" rx="4"/><rect x="382" y="40" width="56" height="50" rx="4"/><rect x="444" y="40" width="56" height="50" rx="4"/><rect x="506" y="40" width="56" height="50" rx="4"/></g><g class="dg-warn"><rect x="134" y="40" width="56" height="50" rx="4"/><rect x="258" y="40" width="56" height="50" rx="4"/></g><rect class="dg-acc" x="568" y="40" width="56" height="50" rx="4"/>
<g class="dg-txt"><text x="34" y="70">1</text><text x="96" y="70">2</text><text x="158" y="70">0</text><text x="220" y="70">1</text><text x="282" y="70">0</text><text x="344" y="70">1</text><text x="406" y="70">2</text><text x="468" y="70">3</text><text x="530" y="70">4</text><text x="592" y="70">5</text></g>
<g class="dg-mut"><text x="18" y="28">day 1</text><text x="80" y="28">2</text><text x="142" y="28">3</text><text x="204" y="28">4</text><text x="266" y="28">5</text><text x="328" y="28">6</text><text x="390" y="28">7</text><text x="452" y="28">8</text><text x="514" y="28">9</text><text x="576" y="28">10</text><text x="120" y="114">-4.94 pounds</text><text x="262" y="114">07:20</text><text x="548" y="114">cutover</text></g></svg>'''},
        {'id': 'trace', 'title': 'From a change request to its consequences',
         'caption': 'From the lab. Half an hour earlier reaches back into work that is already finished.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tr6-t tr6-d" class="dg">
<title id="tr6-t">Impact of change C1</title>
<desc id="tr6-d">Change C1, ready by 06:30, alters requirement R1. R1 is satisfied by Polish change capture, the account model and the liquidity pipeline. The first two belong to work package 1, done. The third belongs to work package 2, running.</desc>
<rect class="dg-warn" x="10" y="58" width="110" height="54" rx="4"/><rect class="dg-box" x="155" y="58" width="110" height="54" rx="4"/><g class="dg-acc"><rect x="305" y="10" width="155" height="40" rx="4"/><rect x="305" y="65" width="155" height="40" rx="4"/><rect x="305" y="120" width="155" height="40" rx="4"/></g><g class="dg-box"><rect x="510" y="30" width="120" height="54" rx="4"/><rect x="510" y="106" width="120" height="54" rx="4"/></g>
<g class="dg-txt"><text x="22" y="81">C1</text><text x="167" y="81">R1</text><text x="317" y="35">change capture</text><text x="317" y="90">account model</text><text x="317" y="145">liquidity pipeline</text><text x="522" y="53">package 1</text><text x="522" y="129">package 2</text></g>
<g class="dg-mut"><text x="22" y="101">by 06:30</text><text x="167" y="101">time target</text><text x="522" y="73">done</text><text x="522" y="149">running</text></g>
<g class="dg-line"><line x1="120" y1="85" x2="155" y2="85"/><line x1="265" y1="75" x2="305" y2="30"/><line x1="265" y1="85" x2="305" y2="85"/><line x1="265" y1="95" x2="305" y2="140"/><line x1="460" y1="30" x2="510" y2="50"/><line x1="460" y1="85" x2="510" y2="65"/><line x1="460" y1="140" x2="510" y2="133"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run two reports side by side, explain the differences, decide on the cutover, and assess four changes.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>old_report</code> and <code>new_report</code> in <code>parallel.py</code>. Which accounts make them differ?',
            '<strong>Run</strong> <code>python run_lab.py</code>. Why is the difference so much larger from day 7?',
            '<strong>Find the cause of day 3</strong> from the figures: which change in the rate gives -494 pence?',
            '<strong>Change the gate</strong> to two, then three days. On which day would each allow the cutover? (Try <code>gate(range(1, 11), needed=3)</code>.)',
            '<strong>Add a compensating error</strong>: two accounts wrong by the same amount in opposite directions. The total hides it. Compare by country and currency instead, and find it.',
            '<strong>Add a fifth change</strong> of your own to <code>changes.py</code>, and predict its class and packages before you run it.',
        ],
        'code': [
            tested('parallel.py: two reports, an agreed difference and a gate', 'parallel_run/parallel.py'),
            tested('changes.py: requirements, impact and kinds of change', 'parallel_run/changes.py'),
            tested('run_lab.py', 'parallel_run/run_lab.py', 'parallel_run/run_lab'),
            tested('test_run.py', 'parallel_run/test_run.py'),
        ],
        'verify': ul('Only day 3 has an unexplained amount, -494 pence.', 'The cutover is allowed after day 10.', 'C1 touches a finished and a running package.', 'C3 is the only change that needs re-architecting.'),
        'extend': ul('Make the list of special days part of the gate: no cutover before a month end has passed.', 'Store every daily result in a table, and write the report that the sponsor receives.'),
    },
    'scenarios': [
        {'id': 'sc-waved', 'title': '"That is just the timing difference"', 'industry': 'Asset management', 'kind': 'Parallel run', 'context': 'A fund valuation moved to a new platform with a 20-day parallel run.', 'architecture': 'Old valuation system and new pipelines, compared daily.', 'volume': 'Illustrative: 400 funds.',
         'problem': 'Two weeks after cutover, three funds were priced wrongly.', 'symptoms': ul('Small differences each day, all marked "timing".', 'No amounts in the log.'), 'impact': 'Investors had to be compensated.', 'investigation': ol('Recalculated the timing effect for each fund.', 'Found three where it explained only part of the difference.'),
         'root_cause': 'A reason was accepted without checking its size.', 'mitigation': 'Manual check of the three funds.', 'solution': 'Each accepted explanation has a formula. What the formula does not cover is an open item with an owner.', 'steps': ol('List the agreed differences.', 'Write each as a calculation.', 'Report only the rest.', 'Restart the count when there is a rest.'),
         'code': tested('Difference minus agreed difference', 'parallel_run/parallel.py'), 'alternatives': ul('A tolerance per fund, set by the business and used only for rounding.'), 'tradeoffs': 'Formulas take longer to write than notes.', 'validation': 'Inject a small error: does it appear?', 'monitoring': 'Unexplained amount per day, and the age of open items.',
         'interview': '"The reason was right. The amount was not."'},
        {'id': 'sc-corridor', 'title': 'The change agreed in the corridor', 'industry': 'Retail', 'kind': 'Requirements management', 'context': 'A director asked a developer for hourly figures instead of daily ones.', 'architecture': 'Nightly pipelines in four work packages.', 'volume': 'Illustrative.', 'problem': 'Three teams found out when their jobs failed.', 'symptoms': ul('Compute cost doubled.', 'Reconciliation ran in the middle of a load.'),
         'impact': 'Two weeks of repair.', 'investigation': ol('Asked which requirement had changed.', 'Found no record of it.'), 'root_cause': 'Requirements had been written once and never maintained.', 'mitigation': 'Back to daily loads.', 'solution': 'A short change record: what, why, which requirement, what it touches, who agreed. The impact query runs when it is created.',
         'steps': ol('Give each requirement an id and an owner.', 'Link it to building blocks.', 'Link blocks to packages.', 'Run the impact before deciding.'), 'code': tested('Impact of a change', 'parallel_run/changes.py'), 'alternatives': ul('Issue tracker with links, if teams keep them up to date.'), 'tradeoffs': 'A few minutes for each change.', 'validation': 'Ask the teams named by the impact whether anybody is missing.',
         'monitoring': 'Changes without a requirement id.', 'interview': '"I did not stop the change. I made it visible before it reached three teams."'},
        {'id': 'sc-forever', 'title': 'A parallel run without an end', 'industry': 'Public sector', 'kind': 'Cutover', 'context': 'A statistics office had been running two platforms for 16 months.', 'architecture': 'Old mainframe reports and a new warehouse.', 'volume': 'Illustrative.', 'problem': 'Nobody dared to switch the old one off.', 'symptoms': ul('"One more month, to be safe."', 'Both teams tired.'), 'impact': 'Double cost, and a growing list of differences.',
         'investigation': ol('Asked what would have to be true to switch off. Everyone gave a different answer.'), 'root_cause': 'No rule had been agreed before the start.', 'mitigation': 'Froze changes on the old side.', 'solution': 'A written rule, signed by the report owner: ten clean days including a month end. It was met seven weeks later.', 'steps': ol('Write the rule.', 'List the special days.', 'Name who decides.', 'Set an end date for the fallback.'),
         'code': snippet('A cutover rule that fits on a card', '''Report        monthly population figures
Clean means   no unexplained difference by region, ready by 09:00
Needed        10 clean days in a row, one of them a month end
A bad day     the count starts again
Decides       head of publication, the same day
Afterwards    old report stays for 30 days, then it is switched off''', 'text'),
         'alternatives': ul('Switch over one region at a time.'), 'tradeoffs': 'A strict rule can delay the date. That is its job.', 'validation': 'Try the rule on last month\'s log.', 'monitoring': 'Count of clean days, visible to all.', 'interview': '"They did not need more time. They needed a definition of enough."'},
    ],
    'questions': [
        Q(1, 'E', 'phases', 'Conceptual', 'In one sentence each, what do Phases F, G and H do?', 'Plan, govern, change.', 'F finalises the migration plan, G makes sure that delivery follows the agreed architecture, and H manages changes afterwards.', 'The architecture stays useful only if somebody looks after it.', 'In small teams one person covers all three.', 'Stopping after Phase E.', 'Commit, check, adapt.'),
        Q(2, 'E', 'requirements', 'Multiple choice', 'Where does Requirements Management belong in the ADM?', 'Middle of the circle.', 'It runs all the time and serves every phase.', 'Requirements arise and change in all phases.', 'None needed.', 'Seeing it as a step between A and B.', 'It is the centre, not a step.', '#concepts',
          options=['Only in Phase A', 'Between Phases D and E', 'Only in Phase H', 'In the centre, serving every phase'], answer=3),
        Q(3, 'E', 'parallel', 'Conceptual', 'What is a parallel run?', 'Same inputs.', 'The old and the new system process the same inputs for a time, and the results are compared before users depend on the new one.', 'Real data finds what tests miss.', 'A replay of past days, when running both live is too expensive.', 'Comparing different days or inputs.', 'Same input, two results, compared.'),
        Q(4, 'E', 'cutover', 'Conceptual', 'Why agree the cutover rule before the parallel run starts?', 'Pressure.', 'Later, the date and the effort already spent make people accept weak results.', 'The rule protects the decision from pressure.', 'Change the rule only with the same people who signed it.', 'Deciding by feeling on the last day.', 'Decide what enough means before you are tired.', '#scenarios'),
        Q(5, 'I', 'amount', 'Debugging', 'On day 3 the difference is 11,086 pence and the log says "closed accounts". What do you do before accepting it?', 'How much should it be?', 'Calculate what the closed accounts are worth that day: 11,580. The remaining -494 is unexplained and needs a cause.', 'A true reason can cover only part of a difference.', 'Compare with '
          'days 1 and 2.', 'Accepting it because the reason was true yesterday.', 'Check the size of the reason.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns the first day on which `needed` good days in a row have been reached. days is a list of (day, ok).', 'Reset the counter.', 'def first_cutover(days, needed):\n    run = 0\n    for day, ok in days:\n        run = run + 1 if ok else 0\n        if run >= needed:\n            return day\n    return None', 'A bad day sets the count to zero.', 'A '
          'window function in SQL.', 'Counting good days in total.', 'In a row, not in total.', '#lab', output='first_cutover([(1, True), (2, True), (3, False), (4, True), (5, True), (6, True)], 3) returns 6.'),
        Q(7, 'I', 'classes', 'Conceptual', 'Name the three kinds of change that TOGAF describes in Phase H, with a data example for each.', 'Less, a little, a lot.', 'Simplification: retire a report. Incremental: refresh a table daily instead of weekly. Re-architecting: add streaming for instant payments.', 'The kind decides how much of the ADM is needed.', 'Some changes turn '
          'out to be larger after the impact assessment.', 'Treating every change alike.', 'Size of process follows kind of change.', '#concepts'),
        Q(8, 'I', 'level', 'Scenario', 'Totals agree to the penny for 10 days, but a user finds two wrong accounts. How is that possible, and how do you prevent it?', 'Opposite signs.', 'Two errors cancelled each other out. Compare at a level where errors cannot hide: by country and currency each day, and by account for a sample or for all accounts.', 'A total is one equation with '
          'many unknowns.', 'Compare row counts and hashes per account.', 'Comparing only the grand total.', 'Compare where errors cannot cancel.', '#lab'),
        Q(9, 'A', 'sql', 'SQL', 'daily(day, side, country, pence) holds both reports, with side old or new. Show days and countries where the difference does not equal agreed(day, country, pence).', 'Pivot, then left join.',
          "SELECT d.day, d.country,\n       sum(CASE d.side WHEN 'new' THEN d.pence ELSE -d.pence END) - coalesce(max(a.pence), 0) AS unexplained\nFROM daily d\nLEFT JOIN agreed a ON a.day = d.day AND a.country = d.country\nGROUP BY d.day, d.country\nHAVING unexplained <> 0\nORDER BY d.day, d.country;", 'New counts plus and old counts minus, so a side that is missing shows up as a '
          'difference too.', 'Two CTEs and a full join.', 'An inner join, which drops days without an agreed difference.', 'Difference minus agreement, by group.', '#lab', output='One row for each day and country with something left to explain. (An alias in HAVING works in SQLite. Other systems may need the expression repeated.)'),
        Q(10, 'A', 'reopen', 'Scenario', 'The sponsor asks for 06:30 instead of 07:00. Package 1 is done and package 2 is running. What do you bring to the meeting?', 'Options with a price.', 'The requirement it alters, the two packages, what would have to be reopened, the effect on date and cost, and options: keep 07:00 now and improve later, or send a first estimate at 06:30. Recommend one.', 'A '
          'sponsor can only choose between visible options.', 'Measure how early the report is ready today.', 'Saying yes or no on the spot.', 'Trace, price, offer options.', '#diagrams'),
        Q(11, 'A', 'special', 'Scenario', 'You have ten clean days in the middle of a month. The team wants to cut over tomorrow. What is missing?', 'Days that behave differently.', 'Month end, a holiday in one country, a late or repeated file, a rerun and a correction to the past. Wait for them, replay them from history, or simulate them, and say which you did.', 'Calm days test the easy '
          'part.', 'Cut over with the old system ready until the first month end.', 'Counting days and not situations.', 'Count situations, not only days.', '#concepts'),
        Q(12, 'A', 'governance', 'Configuration', 'What would you put in an agreement between the architect and the team that delivers package 2?', 'What, proof, when.', 'Scope and interfaces, the requirements it must meet with their tests, standards that apply, evidence and dates for reviews, how deviations are handled, and who accepts the result.', 'Both sides know what will be '
          'checked.', 'One page, linked from the backlog.', 'A long document that nobody opens again.', 'Agree the evidence, not only the design.', '#concepts'),
        Q(13, 'X', 'match', 'Architecture design', 'A stakeholder demands that the new report match the old one exactly before cutover. The old one is known to be wrong. How do you proceed?', 'Match what?', 'Show the agreed rule from Phase B and the calculated difference. Offer a bridge: old figure, plus agreed differences one by one, equals new figure. The test is that the '
          'bridge closes to zero, not that the two figures are equal. Have the owner sign the rule.', 'Matching would rebuild the old mistake.', 'Run the new pipeline with the old rule once, to show that it can reproduce the figure.', 'Building the error into the new system for peace.', 'Reconcile with a bridge, not by copying the mistake.', '#scenarios'),
        Q(14, 'X', 'drift', 'Open-ended', 'A year after delivery, how would you find out whether the architecture is still followed and still right?', 'Two questions.', 'Followed: automatic checks of standards and flows, plus open deviations with dates. Right: compare the original goals with measurements, check the drivers (cost, rules, support dates) and ask users. Different answers '
          'lead to correction or to a new cycle.', 'A system can follow a design that no longer fits.', 'A half-yearly review of one hour with facts prepared.', 'Checking only compliance.', 'Followed is one question, still right is another.', '#concepts'),
        Q(15, 'X', 'cost', 'Open-ended', 'Parallel running costs a great deal. When would you skip it, and what would you do instead?', 'What can go wrong, and can you return?', 'For low-impact outputs, or where the old system cannot run on the same inputs. Instead, replay historical days, compare samples, release to a small group first, and keep a quick way back. Say '
          'openly what remains unproven.', 'Evidence should match the damage an error could do.', 'Run in parallel only for month-end days.', 'Skipping it because of time pressure and telling nobody.', 'Match the proof to the risk.', '#decision'),
    ],
    'mistakes': [
        M('Accepting a reason without an amount', 'It was true yesterday.', 'Errors travel under a known label.', 'Calculate the expected difference separately.', 'None.'),
        M('No cutover rule', 'It feels too early to decide.', 'Endless parallel run or a forced cutover.', 'Write it before day 1.', 'None.'),
        M('Copying the old mistake', 'Equal figures look like success.', 'The new system has odd exceptions.', 'A bridge from old to new.', 'A legal duty to continue a method for a period.'),
        M('Every change to the board', 'It feels controlled.', 'Changes stop being reported.', 'Process by kind of change.', 'Changes that affect legal reporting.')],
    'decision': {'intro': 'How much process does the change need?', 'rows': [
        ('Retire something unused', 'Team decides and records it', 'Simplification.'),
        ('Same blocks, new target', 'Impact check and an architect\'s advice', 'Incremental.'),
        ('A new kind of building block', 'Back into the ADM, for that part', 'Re-architecting.'),
        ('Finished work is touched', 'Sponsor decides with options and cost', 'Rework is a spending decision.'),
        ('Difference with an unexplained rest', 'No cutover, find the cause', 'The count starts again.')]},
    'assessment': {
        'quiz': [
            Z('Phase G', 'What is the main concern of Phase G?', ['Delivery follows the agreed architecture', 'Choosing a platform', 'Writing the vision', 'Drawing the baseline'], 'Implementation Governance.'),
            Z('Difference', 'Why did the two reports differ every day in the lab?', ['They treat accounts in closing differently, as agreed', 'The new pipeline was wrong every day', 'They used different days', 'Rounding'], 'The rule was decided by the business.'),
            Z('Gate', 'With a gate of two good days, when would the cutover have been allowed?', ['After day 2, just before the error', 'After day 5', 'After day 10', 'Never'], 'Too short a gate proves too little.'),
            Z('Change', 'Which change was re-architecting?', ['Instant payments every minute', 'Ready by 06:30', 'Daily campaign segments', 'Retiring a workbook'], 'It needs a new kind of building block.'),
            Z('Impact', 'How does the lab get from a change to work packages?', ['Through requirements and building blocks', 'Through team names', 'Through dates', 'By asking the board'], 'Trace links do the work.'),
            Z('Fallback', 'After cutover, the old report should:', ['Stay for an agreed time with an end date', 'Be deleted at once', 'Run for ever', 'Become the main report each month end'], 'A way back, but not a second truth.')],
        'assignment': '<p>Take two versions of the same calculation (an old and a new query, or the lab with your own rule change). Run both over at least ten days of data, including one special day. Write each agreed difference as a formula, find the rest, and define a gate. Then assess two change requests from '
                      'requirement to work package, and classify them.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: comparison at a useful level 3, differences as formulas 3, gate with a special day 2, two assessed changes 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['F commits, G checks, H adapts.', 'Requirements are in the centre.', 'Explain differences by amount.', 'The gate is agreed first.', 'Process follows the kind of change.'],
        'terms': [('Phase F', 'Migration Planning.'), ('Phase G', 'Implementation Governance.'), ('Phase H', 'Architecture Change Management.'), ('Parallel run', 'Old and new on the same inputs.'), ('Bridge', 'Old figure plus explained differences equals new figure.')],
        'configs': [('Gate', '5 clean days in a row, including special days', 'Northmoor\'s rule, agreed beforehand'), ('Clean day', 'nothing unexplained and on time', 'Both conditions'), ('Fallback', 'a fixed end date', 'With an owner')],
        'practices': ['Compare by country and currency, not only in total.', 'Give every requirement an id and an owner.', 'Switch the old report off.'],
        'talking': ['The reason was right. The amount was not.', 'They needed a definition of enough.', 'I made the change visible before it reached three teams.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Phases F, G and H, and Requirements Management. Free registration may be required.'},
        {'title': 'Patterns of Legacy Displacement (martinfowler.com)', 'url': 'https://martinfowler.com/articles/patterns-legacy-displacement/', 'version': 'online', 'note': 'Ways to replace old systems step by step.'},
        {'title': 'Parallel Change (Martin Fowler)', 'url': 'https://martinfowler.com/bliki/ParallelChange.html', 'version': 'online', 'note': 'Expand, migrate and contract, for interfaces used by others.'}],
}
