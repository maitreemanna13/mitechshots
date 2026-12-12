"""Chapter: architecture review boards, risk assessment and technical debt (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/risk_review. Amounts are invented.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'review-boards-risk',
    'title': 'Architecture Review Boards, Risk Assessment and Technical Debt',
    'description': 'Send only the changes that need people to a review, compare risks with the cost of controls, and rank debt by '
                   'what it costs each month.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only). All amounts in the lab are fictional.',
    'lab_minutes': 45,
    'prerequisites': ['Architecture Decision Records and Principles (this module). Schema evolution at a basic level (Module 4).'],
    'objectives': [
        'Design a review process whose effort matches the risk.',
        'Classify schema changes as compatible or breaking from the reader\'s side.',
        'Assess a risk by chance, loss and the value of a control.',
        'See where expected loss is the wrong tool.',
        'Rank technical debt by its monthly cost and payback.',
    ],
    'why': '<p>Review boards usually begin after something has gone wrong, and then review everything. Soon there is a queue, teams design around it, and the '
           'one dangerous change passes between a logo and a library upgrade.</p>'
           '<p>A better board sees little, and sees it early, with evidence. In the lab four proposals go through a compatibility check, and only two need people. '
           'Then you compare four risks with the price of reducing them, and find that the most impressive control is the one not worth buying on those numbers. '
           'Finally you rank four pieces of debt by what they cost the team each month.</p>',
    'roles': ['Data Architect', 'Head of Architecture', 'Lead Data Engineer', 'Risk Manager'],
    'outcomes': ['A routing rule for reviews.', 'A risk register that leads to decisions.', 'A debt list that a manager can fund.'],
    'concepts': {
        'simple': ul(
            '<strong>Architecture review board (ARB)</strong>: a group that decides on changes with a wide or lasting effect.',
            '<strong>Breaking change</strong>: a change that can make an existing reader fail or silently give wrong results.',
            '<strong>Risk</strong>: something that may happen, with a chance and a loss.',
            '<strong>Control</strong>: something that makes the risk less likely or less harmful. What remains is <strong>residual risk</strong>.',
            '<strong>Technical debt</strong>: a past shortcut that costs extra effort until it is repaired.'),
        'intermediate': '''
<p><strong>Look at changes from the reader's side.</strong> Adding a column is usually safe. Removing one breaks whoever uses it. The lab's third proposal looks small:
allow an unknown scan time. No column disappears and no type changes, yet the tracking page and the penalty job both assumed that a time is always
present. "May now be empty" is a breaking change.</p>
<p><strong>Route by effect.</strong> A compatible change passes with automatic checks. A breaking change with no readers belongs to its owner. One reader needs a
conversation. Several need a review. In the lab two of the four proposals never reach a person.</p>
<p><strong>Multiply, then compare.</strong> Expected yearly loss is the chance in a year times the loss. Wrong penalties: 0.30 times 150 thousand is 45. Daily
reconciliation lowers it to 7.5 and costs 10, so it saves 37.5. That is easy to approve.</p>''',
        'advanced': '''
<p><strong>The impressive control can lose.</strong> A second active region costs 120 thousand a year and lowers the expected loss by 2.7. On these
numbers it is not worth it. Say so, and say what would change your mind: a contract that requires it, or a loss the company could
not survive.</p>
<p><strong>That exception matters.</strong> Expected loss treats a 1% chance of losing everything like a small yearly cost. For rare events that would end
the business, harm people or break the law, use a limit instead of an average.</p>
<p><strong>The inputs are estimates.</strong> Give ranges, name the source, and check whether the decision changes within the range. If it does not,
stop polishing the numbers.</p>
<p><strong>Measure debt like a loan.</strong> The interest is the time lost every month; the principal is the effort to repair it. In the lab, claims
loaded by append costs 4.7 hours a month and takes 24 to fix, so it pays for itself in about five months. Local times in scans cost 1.3 hours
and take 60 to fix: 45 months. The old scheduler has caused no incident, so its cost is unknown, and it belongs in the risk register.</p>''',
        'architect': '''
<p><strong>Review early and in small pieces.</strong> A 30-minute talk at the sketch stage changes designs. A formal approval at the end only delays them. DORA's
research on change approval points the same way: it links heavy external approval with slower delivery, and favours peer review and automation.</p>
<p><strong>A board should teach.</strong> Publish its decisions and reasons. If the same question comes three times, write a standard and stop reviewing it. A good board's
queue gets shorter over time.</p>
<p><strong>Possible outcomes are few:</strong> approved, approved with conditions, not approved, or not needed here. Every condition has an owner and a date. A
condition without a date is a wish.</p>
<p><strong>Risks need owners who can spend.</strong> The architect describes the risk. The person who carries the loss decides whether to accept it, reduce it,
pass it on or avoid it. Accepting is fine when it is written down and signed by someone entitled to do so.</p>''',
    },
    'diagrams': [
        {'id': 'route', 'title': 'Which changes need people?',
         'caption': 'From the lab. Two of four proposals never reach a reviewer.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Routing of schema changes</title>
<desc id="rt-d">A change is compared automatically. Compatible changes pass: add depot, widen parcel count. Breaking changes are matched with readers. No reader: the owner approves. One reader: talk to them. Several readers: architecture review, as for claims in pounds and unknown scan time.</desc>
<rect class="dg-box" x="10" y="75" width="130" height="50" rx="4"/><rect class="dg-acc" x="200" y="15" width="180" height="50" rx="4"/><rect class="dg-box" x="200" y="130" width="180" height="50" rx="4"/><g class="dg-box"><rect x="440" y="75" width="190" height="36" rx="4"/><rect x="440" y="118" width="190" height="36" rx="4"/></g><rect class="dg-warn" x="440" y="161" width="190" height="44" rx="4"/>
<g class="dg-txt"><text x="22" y="97">compare</text><text x="212" y="37">compatible: 2</text><text x="212" y="152">breaking: 2</text><text x="452" y="98">no reader: owner</text><text x="452" y="141">one: talk to them</text><text x="452" y="180">several: review</text></g>
<g class="dg-mut"><text x="22" y="116">automatic</text><text x="212" y="56">checks only</text><text x="212" y="171">who reads it?</text><text x="452" y="198">both cases here</text></g>
<g class="dg-line"><line x1="140" y1="95" x2="200" y2="45"/><line x1="140" y1="105" x2="200" y2="150"/><line x1="380" y1="148" x2="440" y2="95"/><line x1="380" y1="155" x2="440" y2="138"/><line x1="380" y1="162" x2="440" y2="180"/></g></svg>'''},
        {'id': 'control', 'title': 'What a control saves and what it costs',
         'caption': 'From the lab, thousand pounds a year, invented figures. The last control costs far more than it saves.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="ct-t ct-d" class="dg">
<title id="ct-t">Saving and cost of four controls</title>
<desc id="ct-d">Daily reconciliation saves 37.5 and costs 10. Longer replay saves 32 and costs 6. Pairing and a runbook saves 12 and costs 8. A second region saves 2.7 and costs 120.</desc>
<g class="dg-txt"><text x="10" y="36">reconciliation</text><text x="10" y="86">longer replay</text><text x="10" y="136">pairing, runbook</text><text x="10" y="186">second region</text></g>
<g class="dg-acc"><rect x="160" y="16" width="122" height="16"/><rect x="160" y="66" width="104" height="16"/><rect x="160" y="116" width="39" height="16"/><rect x="160" y="166" width="9" height="16"/></g>
<g class="dg-warn"><rect x="160" y="34" width="33" height="16"/><rect x="160" y="84" width="20" height="16"/><rect x="160" y="134" width="26" height="16"/><rect x="160" y="184" width="390" height="16"/></g>
<g class="dg-mut"><text x="290" y="29">saves 37.5</text><text x="201" y="47">costs 10</text><text x="272" y="79">saves 32</text><text x="188" y="97">costs 6</text><text x="207" y="129">saves 12</text><text x="194" y="147">costs 8</text><text x="177" y="179">saves 2.7</text><text x="558" y="197">costs 120</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Prepare an architecture review from evidence: changes, risks and debt.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Judge by eye</strong> the four proposals in <code>CHANGES</code> in <code>risk.py</code>: compatible or breaking?',
            '<strong>Run</strong> <code>python risk_lab.py</code>. Did "allow unknown scan time" surprise you?',
            '<strong>Make it safe</strong>: rewrite "claims in pounds" as a compatible change followed by a later removal. Which readers must move in between?',
            '<strong>Change one chance</strong>: how likely must losing a region be before the second region is worth 120 on expected loss?',
            '<strong>Rank the debt yourself</strong> before section 3. What would you do about the scheduler?',
            '<strong>Write the outcome</strong> of the review for one proposal, with conditions, owners and dates.',
        ],
        'code': [
            tested('risk.py: change comparison, risks and debt', 'risk_review/risk.py'),
            tested('risk_lab.py', 'risk_review/risk_lab.py', 'risk_review/risk_lab'),
            tested('test_risk.py', 'risk_review/test_risk.py'),
        ],
        'verify': ul('Two proposals pass automatically and two go to review.', 'Three of four controls are worth their cost.', 'The claims debt pays back in 5.1 months.', 'The scheduler has no payback figure.'),
        'extend': ul('Read both versions of a schema from two commits and run the comparison before a merge.', 'Give each chance a low and a high value and report only the decisions that change.'),
    },
    'scenarios': [
        {'id': 'sc-pence', 'title': 'From pence to pounds in one release', 'industry': 'Logistics', 'kind': 'Breaking change',
         'context': 'A claims team tidied its table.', 'architecture': 'One governed table with two readers.', 'volume': 'Illustrative.', 'problem': 'The penalty job failed, and a report showed amounts 100 times too small.',
         'symptoms': ul('One reader failed at once. The other had SELECT * and kept running.'), 'impact': 'Wrong figures for two days.', 'investigation': ol('Compared the schema before and after.', 'Listed the readers from lineage.'),
         'root_cause': 'A rename is a removal and an addition. It had been reviewed as an improvement.', 'mitigation': 'Restored the old column.',
         'solution': 'Add the new column, publish both for a period, move the readers, and then remove the old one. The check runs on every merge.',
         'steps': ol('Add the column.', 'Tell both readers and agree a date.', 'Watch reads of the old column fall to zero.', 'Remove it.'),
         'code': tested('The compatibility check', 'risk_review/risk.py'), 'alternatives': ul('A new version of the table beside the old one.'), 'tradeoffs': 'Two columns to keep equal for a while.',
         'validation': 'pence equals pounds times 100 on every row.', 'monitoring': 'Queries that still use the old column.', 'interview': '"Expand, migrate, contract. The removal comes last and alone."'},
        {'id': 'sc-arb-queue', 'title': 'The board that met every second Thursday', 'industry': 'Insurance', 'kind': 'Process',
         'context': 'All designs needed approval from a board of nine people.', 'architecture': 'Cloud platform with 14 teams.', 'volume': 'Illustrative: about 40 designs a month.', 'problem': 'Teams waited five weeks on average.',
         'symptoms': ul('Designs were written after the code.', 'Most were approved without a question.'), 'impact': 'Slow delivery and no real control.', 'investigation': ol('Sorted a quarter\'s reviews by effect.', 'Counted how many had changed a design.'),
         'root_cause': 'One process for all sizes of change.', 'mitigation': 'Two reviewers could approve small items between meetings.',
         'solution': 'Automatic checks for standard changes, open design hours twice a week, and a board only for wide or lasting decisions.',
         'steps': ol('Publish the routing rule.', 'Automate the common checks.', 'Turn repeated questions into standards.', 'Report queue length monthly.'),
         'code': snippet('What the board sees', '''outcome            meaning                               needs
not needed here    covered by a standard or a check      nothing
approved           go ahead                              decision record
with conditions    go ahead, finish these items          owner and date for each
not approved       a limit is broken                     what would change the answer''', 'text'),
         'alternatives': ul('An architect in each domain with the right to approve.'), 'tradeoffs': 'Some weak local designs will pass.', 'validation': 'Review a sample of unreviewed changes each quarter.', 'monitoring': 'Waiting time, and the share of reviews that changed something.',
         'interview': '"I counted how many reviews changed a design. That told us which ones to keep."'},
        {'id': 'sc-debt-case', 'title': 'Debt that nobody would fund', 'industry': 'Retail', 'kind': 'Technical debt', 'context': 'Engineers asked for a quarter to "pay down debt".', 'architecture': 'Around 250 pipelines.', 'volume': 'Illustrative.',
         'problem': 'The request was refused three times.', 'symptoms': ul('A list of 90 items with no amounts.'), 'impact': 'The same incidents came back.', 'investigation': ol('Linked six months of incidents to debt items.', 'Estimated the effort to fix each.'),
         'root_cause': 'The case described how engineers felt about the code, not what it cost.', 'mitigation': 'Fixed the single worst item.',
         'solution': 'A ranked list with hours lost, hours to fix and payback. The first five items caused most of the lost time and were approved in one meeting.',
         'steps': ol('Tag incidents with a cause.', 'Rank by payback.', 'Fund the items that pay back within a year.', 'Show the hours saved afterwards.'),
         'code': snippet('Rank by payback', '''SELECT d.item, sum(i.hours_lost) / 6.0 AS hours_a_month, d.fix_hours,
       d.fix_hours * 6.0 / nullif(sum(i.hours_lost), 0) AS payback_months
FROM debt d LEFT JOIN incidents i ON i.item = d.item AND i.day >= date('now', '-6 months')
GROUP BY d.item, d.fix_hours
ORDER BY payback_months IS NULL, payback_months;'''),
         'alternatives': ul('A fixed share of each sprint for repairs.'), 'tradeoffs': 'Debt without incidents is easily missed, so review it as risk.', 'validation': 'Incidents for repaired items stop.', 'monitoring': 'Hours lost per month by cause.',
         'interview': '"I stopped saying debt and started saying 14 hours a month."'},
    ],
    'questions': [
        Q(1, 'E', 'breaking', 'Conceptual', 'What is a breaking change to a table?', 'Who decides?', 'One that can make an existing reader fail or give wrong results: removing or renaming a column, changing its type or meaning, or allowing empty values.', 'Compatibility is judged by readers.', 'Versioned tables avoid the surprise.',
          'Thinking only of errors, not of silent wrong results.', 'If a reader must change, it is breaking.', '#lab'),
        Q(2, 'E', 'risk', 'Multiple choice', 'A risk has a 10% chance a year and would cost 400. What is the expected yearly loss?', 'Multiply.', '40.', '0.10 times 400.', 'Use a range when you are unsure.', 'Adding the numbers.', 'Chance times loss.', '#lab', options=['400', '10', '4', '40'], answer=3),
        Q(3, 'E', 'debt', 'Conceptual', 'In the loan comparison, what are the principal and the interest of technical debt?', 'Once, or monthly?', 'The principal is the effort to fix it. The interest is the extra effort it costs every month until then.', 'It explains why some debt can wait.', 'Some debt costs nothing until it fails.', 'Calling all old code debt.', 'Fix once, or pay monthly.'),
        Q(4, 'E', 'board', 'Conceptual', 'Which changes should reach an architecture review board?', 'Width and time.', 'Those that affect many teams, are costly to reverse, or break a principle.', 'The rest is faster and equally safe elsewhere.', 'Regulated changes too.', 'All changes.', 'Wide, lasting or against a principle.', '#concepts'),
        Q(5, 'I', 'nullable', 'Scenario', 'A column changes from "never empty" to "may be empty". Nothing else changes. Is that safe?', 'What do readers assume?', 'No. Readers may filter, join or calculate on it and lose rows or get empty results without an error.', 'Readers relied on the promise.', 'Use a separate flag and keep the column filled.', 'Calling it safe because no '
          'type changed.', 'Loosening a promise breaks those who rely on it.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns the columns removed between two schemas and the readers affected. readers maps a name to a list of columns.', 'Set operations.',
          'def removed_impact(before, after, readers):\n    gone = set(before) - set(after)\n    return sorted(gone), sorted(r for r, cols in readers.items() if gone & set(cols))', 'A reader is affected when it uses any removed column.', 'Query logs for readers outside lineage.', 'Forgetting readers that use SELECT *.', 'Removed columns, matched with readers.', '#lab',
          output="removed_impact(['id', 'pence'], ['id', 'pounds'], {'report': ['id', 'pence'], 'count': ['id']}) returns (['pence'], ['report'])."),
        Q(7, 'I', 'payback', 'Scenario', 'Two debts: A costs 5 hours a month and takes 25 to fix; B costs 2 and takes 60. Which first, and what about B?', 'Months to pay back.', 'A, since it pays back in 5 months. B takes 30 months, so fix it when that area changes anyway, or if the cost rises.', 'Payback shows where an hour earns most.',
          'Fix B first if it carries a legal or security risk.', 'Choosing by how unpleasant the code is.', 'Shortest payback first, unless risk says otherwise.', '#lab'),
        Q(8, 'I', 'conditions', 'Debugging', 'A design was "approved with conditions" a year ago, and no condition has been met. What was missing?', 'Who and when?', 'An owner and a date for each, and somebody who checks. Put conditions in the team\'s backlog and report overdue ones.', 'Without them, a condition is a wish.', 'Block the next release until the important ones are met.',
          'Adding more conditions.', 'Owner, date, follow-up.', '#scenarios'),
        Q(9, 'A', 'control', 'Scenario', 'A control costs 120 a year and lowers expected loss by 2.7. When would you still buy it?', 'Beyond the average.', 'When the loss could not be survived, when law or contract requires it, or when safety is involved. Then it is a limit, not a trade.', 'Expected loss hides rare disasters.', 'Cheaper partial controls, such as a rehearsed restore in another region.',
          'Buying it because it sounds responsible.', 'Averages do not cover ruin, law or safety.', '#diagrams'),
        Q(10, 'A', 'threshold', 'Scenario', 'In the lab, how likely must losing a region be before the second region pays for itself on expected loss?', 'Solve for the chance.', 'The saving is (p - 0.001) x 300. It exceeds 120 when p is above about 0.401, so roughly two years in five.', 'Solving for the break-even shows how far away it is.', 'Ask whether the loss of 300 is right instead.',
          'Discussing 1% against 2%.', 'Find the value at which the decision changes.', '#lab'),
        Q(11, 'A', 'expand', 'Configuration', 'Give the steps for replacing silver.claims.pence with pounds safely.', 'Removal last.', 'Add pounds and fill both. Test that they agree. Move each reader. Confirm that nobody reads pence. Remove it in its own change.', 'Every step can be reversed.', 'Version the table.', 'Renaming in one step.', 'Expand, migrate, contract.', '#scenarios'),
        Q(12, 'A', 'register', 'Debugging', 'A risk register has 85 entries, all "medium". Why is it useless, and what do you change?', 'Does it decide anything?', 'It does not separate risks or lead to action. Use money or hours and a chance, keep the top ten, and give each an owner, a decision and a review date.', 'A register exists to make choices.', 'Merge entries with the same cause.',
          'Adding a colour scale.', 'A risk needs numbers, an owner and a decision.', '#concepts'),
        Q(13, 'X', 'board', 'Architecture design', 'Design governance for 14 teams so that the review queue shrinks each quarter.', 'Where do repeated questions go?', 'Automatic checks for standards, open design hours, a routing rule, a board for wide and lasting decisions, and a rule that three similar cases become a standard. Publish waiting time and how often reviews change something.', 'The board turns '
          'judgement into standards.', 'Architects inside domains with approval rights.', 'More meetings.', 'Automate the known, discuss the new.', '#scenarios'),
        Q(14, 'X', 'correlated', 'Open-ended', 'Why can adding up the expected losses of ten risks mislead?', 'Are they independent?', 'Risks may share a cause, such as one supplier or one engineer, and happen together. The sum can be right on average while the bad year is far worse. Look at shared causes and scenarios too.', 'An average says nothing about the worst case.',
          'Simulate, or discuss three concrete bad days.', 'Reporting only the total.', 'Shared causes make bad days worse than averages.', '#concepts'),
        Q(15, 'X', 'accept', 'Scenario', 'A director wants to accept a risk that you consider serious. What is your role?', 'Whose loss is it?', 'Describe it clearly with the chance, the loss and the options, check that they are entitled to accept it, and record it with a review date. Escalate if it breaks the law, harms people or exceeds their authority.', 'The person who '
          'carries the loss decides, within limits.', 'Offer a cheaper partial control.', 'Refusing, or staying silent.', 'Make it visible, get it signed, set a date.', '#concepts'),
    ],
    'mistakes': [
        M('Reviewing everything', 'It feels like control.', 'Approvals without questions, after the work is done.', 'Route by effect and automate the rest.', 'Short periods after a serious failure.'),
        M('Calling a rename harmless', 'The data is the same.', 'Readers fail or show wrong figures.', 'Add, move readers, then remove.', 'Tables with no readers.'),
        M('Using averages for disasters', 'One formula for all risks.', 'A rare ruinous event looks cheap.', 'Set limits for ruin, law and safety.', 'None.'),
        M('Debt as a feeling', 'Everyone in the team agrees.', 'Nobody funds it.', 'Hours lost, hours to fix, payback.', 'Debt with no incidents, which is a risk.')],
    'decision': {'intro': 'How should this risk or debt be handled?', 'rows': [
        ('Control costs less than it saves', 'Reduce it', 'Clear on expected loss.'),
        ('Small loss, control costs more', 'Accept it, in writing', 'With an owner and a review date.'),
        ('Loss could not be survived, or law', 'Set a limit and meet it', 'Averages do not apply.'),
        ('Debt that pays back within a year', 'Fund it now', 'It returns the effort.'),
        ('Debt in an area about to change', 'Fix it with that change', 'The effort is shared.')]},
    'assessment': {
        'quiz': [
            Z('Changes', 'Which lab proposal passed with automatic checks only?', ['Adding a depot column', 'Claims in pounds', 'Allowing an unknown scan time', 'None of them'], 'Readers can ignore a new column.'),
            Z('Readers', 'Why is a rename breaking?', ['Readers of the old name lose their column', 'It changes the row count', 'It needs a new table', 'It is slow'], 'It is a removal plus an addition.'),
            Z('Risk', 'Expected loss is a poor guide for:', ['Rare events the company would not survive', 'Frequent small incidents', 'Reconciliation errors', 'Staff holidays'], 'Use a limit there.'),
            Z('Debt', 'Which item had no payback figure, and why?', ['The scheduler, because it caused no incident', 'Claims, because it is too costly', 'Local times, because nobody reads them', 'Missing tests, because they are free'], 'Judge it as a risk.'),
            Z('Board', 'The same question has reached the board three times. The board should:', ['Publish a standard for it', 'Ask for longer documents', 'Meet more often', 'Refuse it'], 'Turn judgement into guidance.'),
            Z('Conditions', 'Each condition of an approval needs:', ['An owner and a date', 'A vote', 'A diagram', 'A budget code'], 'Otherwise it is a wish.')],
        'assignment': '<p>Take a real or realistic schema change and prepare a one-page review: what breaks and for whom, a safe sequence of steps, two risks with chance, loss and control, and one related debt item with its payback. '
                      'State the outcome you recommend, with conditions, owners and dates.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: impact from the readers\' side 3, safe sequence 2, risks with numbers 3, outcome and conditions 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Judge changes from the reader\'s side.', 'Route by effect.', 'Chance times loss, against the cost of control.', 'Limits for ruin, law and safety.', 'Debt: hours lost, hours to fix.'],
        'terms': [('ARB', 'Architecture review board.'), ('Residual risk', 'What remains after a control.'), ('Expected loss', 'Chance times loss.'), ('Payback', 'Months until a fix has earned its effort.'), ('Expand and contract', 'Add, move readers, remove.')],
        'configs': [('Compatibility check', 'on every merge', 'Compares schemas and readers'), ('Debt window', '6 months of incidents', 'Long enough to see patterns'), ('Risk review', 'quarterly, top ten', 'With owners present')],
        'practices': ['Review at the sketch stage.', 'Publish decisions with reasons.', 'Turn repeated cases into standards.'],
        'talking': ['Two of four changes never needed a person.', 'I stopped saying debt and started saying hours.', 'A condition without a date is a wish.']},
    'references': [
        {'title': 'Streamlining change approval (DORA)', 'url': 'https://dora.dev/capabilities/streamlining-change-approval/', 'version': 'current', 'note': 'Research on approval processes and delivery.'},
        {'title': 'Scaling the Practice of Architecture, Conversationally (martinfowler.com)', 'url': 'https://martinfowler.com/articles/scaling-architecture-conversationally.html', 'version': 'online', 'note': 'Advice and decision records in place of central approval.'},
        {'title': 'NIST SP 800-30 Rev. 1: Guide for Conducting Risk Assessments', 'url': 'https://csrc.nist.gov/pubs/sp/800/30/r1/final', 'version': 'Rev. 1', 'note': 'Likelihood, impact and risk assessment.'},
        {'title': 'Technical Debt Quadrant (Martin Fowler)', 'url': 'https://martinfowler.com/bliki/TechnicalDebtQuadrant.html', 'version': 'online', 'note': 'Deliberate and accidental debt.'}],
}
