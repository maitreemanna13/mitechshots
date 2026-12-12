"""Chapter: case study, a bank modernises its data platform with the ADM (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/northmoor_case. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'bank-modernisation-adm-case-study',
    'title': 'Case Study: A Bank Modernises Its Data Platform with the ADM',
    'description': 'Take Northmoor from a manual liquidity report to a controlled cutover: phase gates with evidence, a lost event, a '
                   'parallel run and the switch-off.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 60,
    'prerequisites': ['The other chapters of this module, especially the ADM chapters, governance and gap analysis.'],
    'objectives': [
        'Follow one outcome through all the ADM phases.',
        'Run phase gates on evidence and not on documents.',
        'Build a load that notices a lost event, and repairs itself later.',
        'Decide on a cutover with a rule agreed beforehand.',
        'Explain the whole programme to a board in ten minutes.',
    ],
    'why': '<p>Northmoor Bank needs its liquidity report by 07:00. It arrives at 08:20, after 70 minutes of corrections by hand. The bank works in the UK and Poland, with two core systems, two meanings of "closed" and one workbook that only one person really understands.</p>'
           '<p>In this chapter all the parts of the module come together. You sit on both sides of the table: as the board that asks for evidence, and as the team that runs eight nights next to the old workbook. On one of those nights, an event does not arrive. What happens next decides whether the bank can trust the new platform.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Lead Data Engineer', 'Programme Manager'],
    'outcomes': ['A complete architecture cycle for one outcome.', 'A pipeline that holds, repairs and explains.', 'A cutover decision with its evidence.'],
    'concepts': {
        'simple': ul(
            '<strong>The outcome</strong>: the liquidity report ready by 07:00, without manual corrections.',
            '<strong>The scope</strong>: the UK and Polish core systems, the treasury and the report. Customer data waits.',
            '<strong>Change capture</strong>: Poland sends numbered events in place of a full file each night.',
            '<strong>Control message</strong>: each evening the source sends its last event number and the sum of all balances.',
            '<strong>Held day</strong>: a day whose report is not published, because the data is not complete.',
            '<strong>Gate</strong>: a question the programme must answer with evidence before it continues.'),
        'intermediate': '''
<p><strong>The phases in this case.</strong> <em>A</em>: baseline 08:20, target 07:00, a plan that reaches 06:15. <em>B</em>: both account owners agree that an account is closed when its balance is zero after a closing request. <em>C</em>: one account model, and mappings with a decision for every column. <em>D</em>: tables with history on the bank's approved platform.
<em>E and F</em>: three waves by outcome, and temporary feeds with owners. <em>G</em>: the parallel run. <em>H</em>: change requests that name a requirement.</p>
<p><strong>The board asks five questions.</strong> The first time, three of five have no good answer. The column BRANCH has no decision, the temporary feed to the customer table has no end, and change C2 names no requirement. These are small things, and each has cost another programme months. Two weeks later they are closed.</p>''',
        'advanced': '''
<p><strong>The night of the lost event.</strong> On day 3 event 4 does not arrive, though event 5 does. The pipeline compares what it has with the control message: the last number is 5, but only four events are there. It does not publish, and records the reason. On day 4 the missing event comes. The pipeline publishes day 4 and, from the stored events, also day 3 as it should have been.</p>
<p><strong>What would have happened without the check?</strong> The lab shows it. A report for day 3 would have been published with 260,105 pence, where 261,070 is correct. Less than ten pounds, and no error message. Next day\'s report would have been right again, so nobody would have looked.</p>
<p><strong>The bridge closes to zero each day.</strong> Old and new differ on seven of the eight days. The agreed rule explains all of it. On day 5 both are equal, because the only account in closing has reached zero. A good explanation also predicts when the difference should disappear.</p>
<p><strong>The held day costs time.</strong> Day 3 was correct in the end, but it was late, and late does not count. Five good days in a row are reached on day 8, not on day 5.</p>''',
        'architect': '''
<p><strong>A cutover is not the end.</strong> On day 9 two groups still open the old report: treasury and branch control. Treasury knows about the new one. Nobody had heard of branch control. The old workbook had a user who appeared in no document. Switching it off would have been the way to find out.</p>
<p><strong>Tell the story by decisions.</strong> For the board: the problem and its cost, the decision about "closed", the plan and why it is in this order, the evidence from eight nights including the bad one, the decision you need, and what happens if something goes wrong. Show the held day. It is your best argument that the controls work.</p>
<p><strong>What TOGAF gave this programme.</strong> Shared words between two countries, an order of questions, and a reason to settle meaning before technology. What it did not give: the control message, the bridge, or the courage to stop on day 3. Those come from engineering and from agreements made in time.</p>
<p><strong>What comes next.</strong> Wave 2 moves the credit report, and with it customer data and its stricter rules. The team starts again at Phase A, with a smaller circle and many parts that can be used again.</p>''',
    },
    'diagrams': [
        {'id': 'cycle', 'title': 'One outcome through the ADM',
         'caption': 'What each phase contributed to the liquidity report.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cy-t cy-d" class="dg">
<title id="cy-t">The phases of the Northmoor case</title>
<desc id="cy-d">A: 08:20 to 07:00. B: one meaning of closed. C: one account model. D: history tables. E and F: three waves by outcome. G: eight nights side by side. H: changes name a requirement. Then the next cycle, credit.</desc>
<rect class="dg-acc" x="10" y="20" width="145" height="62" rx="4"/><g class="dg-box"><rect x="168" y="20" width="145" height="62" rx="4"/><rect x="326" y="20" width="145" height="62" rx="4"/><rect x="484" y="20" width="146" height="62" rx="4"/><rect x="10" y="110" width="145" height="62" rx="4"/></g><rect class="dg-warn" x="168" y="110" width="145" height="62" rx="4"/><rect class="dg-box" x="326" y="110" width="145" height="62" rx="4"/><rect class="dg-acc" x="484" y="110" width="146" height="62" rx="4"/>
<g class="dg-txt"><text x="20" y="44">A: vision</text><text x="178" y="44">B: business</text><text x="336" y="44">C: data</text><text x="494" y="44">D: technology</text><text x="20" y="134">E and F: plan</text><text x="178" y="134">G: govern</text><text x="336" y="134">H: change</text><text x="494" y="134">next cycle</text></g>
<g class="dg-mut"><text x="20" y="66">08:20 to 07:00</text><text x="178" y="66">meaning of closed</text><text x="336" y="66">one account model</text><text x="494" y="66">history tables</text><text x="20" y="156">waves by outcome</text><text x="178" y="156">8 nights in parallel</text><text x="336" y="156">name a requirement</text><text x="494" y="156">credit report</text></g>
<g class="dg-line"><line x1="155" y1="51" x2="168" y2="51"/><line x1="313" y1="51" x2="326" y2="51"/><line x1="471" y1="51" x2="484" y2="51"/><line x1="155" y1="141" x2="168" y2="141"/><line x1="313" y1="141" x2="326" y2="141"/><line x1="471" y1="141" x2="484" y2="141"/></g></svg>'''},
        {'id': 'night', 'title': 'The night of the lost event',
         'caption': 'From the lab. Day 3 is held, completed on night 4, and then published with the right figure.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ni-t ni-d" class="dg">
<title id="ni-t">Nights 3 and 4</title>
<desc id="ni-d">On night 3 events 1, 2, 3 and 5 are present and the control message says 5. Event 4 is missing, so day 3 is held. On night 4 events 4 and 6 arrive. The check passes and days 3 and 4 are published.</desc>
<g class="dg-txt"><text x="10" y="30">night 3</text><text x="10" y="130">night 4</text></g>
<g class="dg-box"><rect x="90" y="14" width="38" height="34" rx="3"/><rect x="134" y="14" width="38" height="34" rx="3"/><rect x="178" y="14" width="38" height="34" rx="3"/><rect x="266" y="14" width="38" height="34" rx="3"/><rect x="90" y="114" width="38" height="34" rx="3"/><rect x="134" y="114" width="38" height="34" rx="3"/><rect x="178" y="114" width="38" height="34" rx="3"/><rect x="266" y="114" width="38" height="34" rx="3"/></g><rect class="dg-warn" x="222" y="14" width="38" height="34" rx="3" stroke-dasharray="4 4"/><g class="dg-acc"><rect x="222" y="114" width="38" height="34" rx="3"/><rect x="310" y="114" width="38" height="34" rx="3"/></g>
<g class="dg-txt"><text x="104" y="36">1</text><text x="148" y="36">2</text><text x="192" y="36">3</text><text x="236" y="36">4</text><text x="280" y="36">5</text><text x="104" y="136">1</text><text x="148" y="136">2</text><text x="192" y="136">3</text><text x="236" y="136">4</text><text x="280" y="136">5</text><text x="324" y="136">6</text></g>
<rect class="dg-warn" x="440" y="10" width="190" height="62" rx="4"/><rect class="dg-acc" x="440" y="110" width="190" height="62" rx="4"/><g class="dg-txt"><text x="452" y="36">day 3 is held</text><text x="452" y="136">days 3 and 4 published</text></g><g class="dg-mut"><text x="452" y="58">control says 5 events</text><text x="452" y="158">day 3: 261,070 pence</text><text x="90" y="72">event 4 has not arrived</text><text x="90" y="172">events 4 and 6 arrive</text></g><g class="dg-line"><line x1="310" y1="31" x2="440" y2="31"/><line x1="354" y1="131" x2="440" y2="131"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Pass the phase gates, run eight nights in parallel, and decide about cutover and switch-off.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Be the board.</strong> Read <code>PROGRAMME</code> in <code>programme.py</code> and decide which gates you would leave open. Then run <code>python case_lab.py</code>.',
            '<strong>Read</strong> <code>sources.py</code> and find the two accidents in the Polish delivery.',
            '<strong>Follow night 3</strong> through <code>run</code> and <code>check</code>. In which table can you see that the day was held, and why?',
            '<strong>Explain day 5</strong>: why are the old and new figures equal only then?',
            '<strong>Cause a different error</strong>: let an event arrive with the right number and a wrong balance. Which part of the check finds it?',
            '<strong>Prepare the decision</strong> for day 9: cut over, switch off, or both? Write one page for the board, including branch control.',
        ],
        'code': [
            tested('sources.py: two countries, with accidents', 'northmoor_case/sources.py'),
            tested('pipeline.py: check, publish or hold', 'northmoor_case/pipeline.py'),
            tested('programme.py: gates, parallel run, readers', 'northmoor_case/programme.py'),
            tested('case_lab.py', 'northmoor_case/case_lab.py', 'northmoor_case/case_lab'),
            tested('test_case.py', 'northmoor_case/test_case.py'),
        ],
        'verify': ul('Three of five gates are open at first, and none after two weeks.', 'Day 3 is held and published on night 4.', 'The unexplained difference is zero each day, and the cutover is allowed after day 8.', 'Two groups still read the old report.'),
        'extend': ul('Add treasury positions as a third source, with their own control message.', 'Add a month end on day 6, and require it in the cutover rule.', 'Write a data contract for the Polish event feed: number, control message, deadline and support.'),
    },
    'scenarios': [
        {'id': 'sc-small-loss', 'title': 'Less than ten pounds', 'industry': 'Banking', 'kind': 'Completeness', 'context': 'An events feed lost one message in a network fault.', 'architecture': 'Change capture into a lakehouse, with nightly reports.', 'volume': 'Illustrative.', 'problem': 'The report was wrong by a tiny amount, for one day.', 'symptoms': ul('No error, and all jobs green.', 'Right again the next day.'),
         'impact': 'Small in money. Large when the auditor found it and asked how often it happened.', 'investigation': ol('Looked for gaps in event numbers over a year.', 'Found eleven.'), 'root_cause': 'The pipeline checked that events arrived, but not that all of them had.', 'mitigation': 'Reloaded the affected days.', 'solution': 'A control message with the last number and the total. The day is held until both agree.',
         'steps': ol('Agree the control message with the source.', 'Check numbers and totals.', 'Hold and say why.', 'Publish later from stored events.'), 'code': tested('Check, publish or hold', 'northmoor_case/pipeline.py'), 'alternatives': ul('Publish with a visible note that the data is incomplete, if users prefer early to complete.'), 'tradeoffs': 'A held report is late. Users must know this rule beforehand.', 'validation': 'Remove one event in a test, and change one balance in another.',
         'monitoring': 'Held days, reasons, and time until completion.', 'interview': '"The amount was small. The question of how often it had happened was not."'},
        {'id': 'sc-hidden-user', 'title': 'The reader nobody knew', 'industry': 'Banking', 'kind': 'Decommissioning', 'context': 'An old report was about to be switched off.', 'architecture': 'Workbook on a file share.', 'volume': 'Illustrative.', 'problem': 'A branch team used it each morning to order cash.', 'symptoms': ul('Not in any document.', 'Access from an unknown group.'), 'impact': 'Forty branches would have had no cash plan.',
         'investigation': ol('Read the access log of the file share for 30 days.', 'Called every reader.'), 'root_cause': 'The stakeholder list came from interviews, and not from use.', 'mitigation': 'Kept the old report for two more weeks.', 'solution': 'A switch-off needs an access log without readers, or a confirmed replacement for each.', 'steps': ol('Collect access data early.', 'Ask each reader what they use it for.', 'Offer the replacement.', 'Switch off in two steps: hide first, then delete.'),
         'code': snippet('Who still opens it?', '''SELECT reader, count(*) AS times, max(opened_on) AS last_time
FROM access_log
WHERE report = 'liquidity workbook' AND opened_on >= date('now', '-30 days')
GROUP BY reader
ORDER BY last_time DESC;'''),
         'alternatives': ul('A notice on the first page of the old report, with a contact and a date.'), 'tradeoffs': 'Switching off takes a few weeks longer.', 'validation': 'Hide it for one week before you delete it.', 'monitoring': 'Readers per week until zero.', 'interview': '"The access log knew a stakeholder that our workshops did not."'},
        {'id': 'sc-ten-minutes', 'title': 'Ten minutes in front of the board', 'industry': 'Banking', 'kind': 'Communication', 'context': 'The programme needed approval for the cutover.', 'architecture': 'As in the lab.', 'volume': 'Eight nights.', 'problem': 'The first draft had 35 slides, and the held day was on slide 29, in small print.', 'symptoms': ul('The sponsor asked what had been left out.'), 'impact': 'The approval was at risk.',
         'investigation': ol('Asked what the board would fear most: a wrong figure that nobody notices.'), 'root_cause': 'The presentation tried to show perfection instead of control.', 'mitigation': 'Moved the meeting by two days.', 'solution': 'Five pages. The second one tells the story of night 3, from the missing event to the correct report.', 'steps': ol('Begin with the decision needed.', 'Show the bridge for eight days.', 'Tell the bad night.', 'State the way back.'),
         'code': snippet('Five pages for the board', '''1  Decision   cut over on day 9, keep the old report for 30 days
2  Night 3    one event lost, report held, published correctly the next night
3  Eight days difference explained to the penny each day; five good days in a row
4  Open       branch control needs a replacement before the old report is switched off
5  Way back   old workbook ready until day 39; the finance director decides within one hour''', 'text'),
         'alternatives': ul('A live run of the checks instead of slides.'), 'tradeoffs': 'Showing a problem needs confidence, and a sponsor who was told before.', 'validation': 'Ask a colleague to repeat the decision and the main risk.', 'monitoring': 'Questions from the board that you could not answer.', 'interview': '"The night that went wrong was the reason they trusted us."'},
    ],
    'questions': [
        Q(1, 'E', 'gate', 'Conceptual', 'What makes a phase gate useful?', 'Evidence.', 'It asks a question that matters for the next step, and only evidence counts as an answer.', 'A signature on a document proves little.', 'A short demonstration.', 'Checking only whether documents exist.', 'A question with evidence.'),
        Q(2, 'E', 'hold', 'Multiple choice', 'Why did the pipeline hold day 3?', 'Compare with the control message.', 'One event of the source was missing.', 'The control message said 5, and only 4 were there.', 'None needed.', 'Assuming that the job had crashed.', 'Complete, or held.', '#diagrams',
          options=['The job crashed', 'The report was too late', 'One event of the source was missing', 'The exchange rate was wrong'], answer=2),
        Q(3, 'E', 'control', 'Conceptual', 'What does the control message contain, and why both parts?', 'Number and total.', 'The last event number, which shows lost events, and the sum of balances, which shows wrong content.', 'Each finds an error that the other misses.', 'Add counts per account type.', 'Using the total alone.', 'Number for completeness, total for correctness.', '#lab'),
        Q(4, 'E', 'order', 'Conceptual', 'Why did the team settle the meaning of "closed" before choosing technology?', 'What would the tool have copied?', 'Because the manual fix came from two meanings. A faster platform would have produced the same disagreement sooner.', 'Meaning first, platform second.', 'None needed.', 'Hoping that a tool will solve it.', 'No tool repairs a missing agreement.'),
        Q(5, 'I', 'later', 'Debugging', 'How can the pipeline publish the right figure for day 3 on night 4, although more events have arrived since?', 'State as of a day.', 'It stores events with their day and works out the state up to day 3 only. Later events are ignored for that day.', 'Keeping events makes the past repeatable.', 'Versions of the table, if they are kept.', 'Calculating day 3 from the '
          'current balances.', 'Keep events, calculate any day.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'pl_event(number) holds the numbers received. The control message says that the last one is :last. List the missing numbers.', 'Generate, then compare.', 'WITH RECURSIVE expected(n) AS (\n  SELECT 1\n  UNION ALL\n  SELECT n + 1 FROM expected WHERE n < :last)\nSELECT n FROM expected\nWHERE n NOT IN (SELECT number FROM pl_event)\nORDER BY n;', 'It also finds a missing last event, '
          'which a comparison of neighbours would not see.', 'lead() over the numbers, plus a check of the last one.', 'Comparing only the count, which does not say which one is missing.', 'Know the expected end, then list the holes.', '#lab', output='On night 3 of the lab, with :last = 5, it returns 4.'),
        Q(7, 'I', 'coding', 'Coding', 'Write the decision for one day: publish if numbers and total match, otherwise return the reason.', 'Two checks.', "def decide(received, last, our_total, their_total):\n    missing = sorted(set(range(1, last + 1)) - set(received))\n    if missing:\n        return 'hold', f'missing {missing}'\n    if our_total != their_total:\n        return 'hold', f'total differs by {our_total - their_total}'\n    return 'publish', ''",
          'The reason is as important as the decision. People will read it at night.', 'Return all problems together.', 'A single True or False.', 'Hold with a reason.', '#lab', output="decide([1, 2, 3, 5], 5, 100, 100) returns ('hold', 'missing [4]')."),
        Q(8, 'I', 'twice', 'Conceptual', 'Why does the lab run every night twice?', 'Safe reruns.', 'To prove that repeating a night changes nothing: events have a unique number and a report exists once for each day. Reruns happen in real operation.', 'A duplicate event (number 7) is handled by the same rule.', 'A test that compares the tables afterwards.', 'Testing only the good '
          'path.', 'Prove reruns before you need them.', '#lab'),
        Q(9, 'A', 'count', 'Scenario', 'A project manager wants to count day 3 as a good day, because the figure was right in the end. What do you say?', 'What was promised?', 'The promise was "right and by 07:00". The figure was right and one day late. Counting it would lower the rule under pressure. The controls worked, and that can be said. The count starts again.', 'The rule was agreed for exactly '
          'this moment.', 'Change the rule for the future, with those who signed it.', 'Making an exception quietly.', 'Right but late is not good.', '#concepts'),
        Q(10, 'A', 'early', 'Scenario', 'Treasury would rather have an incomplete report at 07:00 than a complete one the next day. Does that change the design?', 'Who decides?', 'Yes, possibly. Publish an early version that is clearly marked as incomplete, with what is missing, and a final one later. Keep both, and use only the final one for the regulator. The finance director decides.', 'Holding is '
          'a business decision with a technical form.', 'Estimate the missing part from the last known balance, and mark it.', 'Deciding that as an engineer alone.', 'Early and marked, or complete and late: let the owner choose.', '#scenarios'),
        Q(11, 'A', 'hidden', 'Scenario', 'On day 9 an unknown group still opens the old report. The date for switching it off is fixed. What do you do?', 'What do they use it for?', 'Call them today, find out which decision depends on it, offer the new report or a small replacement, and move the date for this reader if needed. The cutover can go ahead, since only the switch-off has to wait.', 'Cutover and '
          'switch-off are two decisions.', 'Hide the old report for a day with a contact note, after a warning.', 'Switching it off to see who calls.', 'Separate cutover from switch-off.', '#scenarios'),
        Q(12, 'A', 'bridge', 'Debugging', 'Old and new differ on seven days and are equal on day 5. A colleague thinks that day 5 is the error. Who is right?', 'What does the rule predict?', 'The colleague is wrong. The difference comes from accounts in closing that still hold money. On day 5 the only such account reached zero, and the next one starts closing on day 6. The rule predicts zero '
          'for day 5.', 'A good explanation says when the difference will vanish.', 'List the accounts in closing for each day.', 'Looking for a fault because the pattern changed.', 'A true rule also predicts the exceptions.', '#lab'),
        Q(13, 'X', 'wave2', 'Architecture design', 'Plan the next cycle for the credit report. What can be used again, what is new, and which phase will be hardest?', 'Reuse and new risk.', 'Again: account model, event feed, control message, parallel run, gates. New: customer identity across three applications, personal data between Poland and the UK, and a model that needs risk classes as '
          'known at the time. The hardest are B and C: who owns the customer, and how people are matched. Begin with the history of risk classes, since it takes time to collect.', 'The second cycle is faster only where the parts are the same.', 'Campaign report first, to practise with customer data at lower risk.', 'Assuming that wave 2 is a copy of wave 1.', 'Reuse the '
          'controls, start the history, settle the owner.', '#concepts'),
        Q(14, 'X', 'critique', 'Open-ended', 'What would you criticise about this programme if you were an outside reviewer?', 'What has not been proven?', 'Eight nights without a month end. Treasury positions and volume were not tested. The old workbook is maintained by one person. Branch control was found by chance. The 06:15 is a plan and was not measured. Nothing is said about a failure after '
          'the old report is gone. Each of these can become a condition of the approval.', 'A review should say what the evidence does not cover.', 'Approval with conditions and dates.', 'Praising the green table.', 'Ask what the evidence leaves out.', '#lab'),
        Q(15, 'X', 'togaf-value', 'Open-ended', 'Looking back: what did TOGAF contribute to this programme, and what would have gone equally well without it?', 'Be fair.', 'It contributed shared words across two countries, the order "meaning before technology", an approval that could be refused, and transitions as a planning idea. Engineering practice would have brought the event numbers, safe reruns '
          'and the parallel run anyway. A smaller bank could have used the questions without the names.', 'The value lies in questions asked in time.', 'Compare with a programme in your own company.', 'Crediting everything, or nothing, to the method.', 'It ordered the questions. People gave the answers.', '#concepts'),
    ],
    'mistakes': [
        M('Gates on documents', 'Documents are easy to collect.', 'Everything is signed, and questions stay open.', 'Ask a question, look at the evidence.', 'Documents that the law requires.'),
        M('Publishing without a completeness check', 'All jobs are green.', 'Small errors that repair themselves.', 'Number and total from the source.', 'Data for which a small loss does not matter, agreed with users.'),
        M('Hiding the bad night', 'It looks like weakness.', 'The board asks what is missing.', 'Show how the control worked.', 'None.'),
        M('Cutover and switch-off on one day', 'It saves a step.', 'An unknown reader stands in the dark.', 'Two decisions, with an access log between them.', 'Nobody has opened the old one for a long time.')],
    'decision': {'intro': 'What should the board decide?', 'rows': [
        ('A gate without evidence', 'Stay in the phase', 'Small gaps become expensive later.'),
        ('A held day, explained and repaired', 'Continue, and start the count again', 'The control worked.'),
        ('An unexplained difference', 'No cutover', 'Find the cause first.'),
        ('Five good days in a row', 'Cut over, with a way back', 'As agreed beforehand.'),
        ('Someone still reads the old report', 'Cut over, but do not switch off', 'Offer a replacement first.')]},
    'assessment': {
        'quiz': [
            Z('Gates', 'How many of the five gates were open at first?', ['Three', 'None', 'One', 'Five'], 'C, E and H.'),
            Z('Night 3', 'What would have happened without the check?', ['A slightly wrong report with no error message', 'A crash', 'No report at all', 'A correct report'], '260,105 instead of 261,070 pence.'),
            Z('Day 3', 'Why does day 3 not count as a good day?', ['It was published one night late', 'Its figure was wrong', 'The old report was missing', 'It was a holiday'], 'Right, but not on time.'),
            Z('Cutover', 'After which day was the cutover allowed?', ['Day 8', 'Day 5', 'Day 3', 'Day 9'], 'Five good days in a row, from day 4.'),
            Z('Reader', 'How was branch control discovered?', ['From the access log', 'In a workshop', 'In the vision', 'By the regulator'], 'Use shows what interviews miss.'),
            Z('Control', 'Which error does the sum of balances find and the event number not?', ['A wrong balance in an event that arrived', 'A missing last event', 'A duplicate event', 'A late event'], 'The number is right, but the content is not.')],
        'assignment': '<p>Write the complete story of one data outcome, real or invented, through the ADM on at most six pages: vision with a baseline, one definition that had to be settled, a data model with a mapping, platform needs, a roadmap with waves, a parallel run on data with at least one accident, and the decision for the '
                      'board. Include working code for the check and the bridge. Then let a colleague play the outside reviewer and answer their three hardest questions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: a clear line from outcome to evidence 3, working check and bridge 3, decision paper that can be refused 2, honest answers to the reviewer 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One outcome, one thin cycle.', 'Gates ask for evidence.', 'Hold, say why, repair, publish.', 'Right but late is not good.', 'Cutover and switch-off are two decisions.'],
        'terms': [('Control message', 'Last number and total, sent by the source.'), ('Held day', 'Not published, because it is incomplete.'), ('Bridge', 'Old plus agreed difference equals new.'), ('Phase gate', 'A question with evidence.'), ('Switch-off', 'After the last reader has moved.')],
        'configs': [('Cutover rule', '5 good days in a row', 'Add a month end in real life'), ('Good day', 'published in its own night, nothing unexplained', 'Both'), ('Fallback', '30 days', 'With a named person who decides')],
        'practices': ['Run each night twice in tests.', 'Read the access log early.', 'Show the night that went wrong.'],
        'talking': ['The night that went wrong was the reason they trusted us.', 'No tool repairs a missing agreement.', 'The access log knew a stakeholder that our workshops did not.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'The ADM and all the phases used here. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: A Practitioners\' Approach to Developing Enterprise Architecture', 'url': 'https://publications.opengroup.org/g186', 'version': 'G186', 'note': 'Using the ADM in practice, level by level.'},
        {'title': 'Principles for effective risk data aggregation and risk reporting (BCBS 239)', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'Why completeness, accuracy and timeliness matter in bank reporting.'}],
}
