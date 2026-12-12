"""Chapter: architecture decision records and evaluation matrices (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/decision_records. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'architecture-decision-records',
    'title': 'Architecture Decision Records and Evaluation Matrices',
    'description': 'Record decisions so that they can be understood and revisited, back them with evidence, and score options '
                   'without hiding a failed limit.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['Functional and Non-Functional Requirements (this module). Full and incremental loads.'],
    'objectives': [
        'Write a decision record that a newcomer can understand in two minutes.',
        'Keep a consistent history when decisions are replaced.',
        'Gather small, repeatable evidence for a technical choice.',
        'Apply hard limits before weighted scores.',
        'Connect a decision to the measurement that should reopen it.',
    ],
    'why': '<p>Eighteen months after a decision, the code shows what was chosen. It does not show what else was considered, what was true '
           'at the time, or what would change the answer. New people then do one of two things: they obey a rule whose reason has gone, '
           'or they undo it and find the reason again in production.</p>'
           '<p>A decision record costs half an hour. In the lab you check a small log, test three load strategies on the same data, and watch a '
           'decision become due for review because the data changed, and not because somebody remembered.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Tech Lead'],
    'outcomes': ['A template and a checker for decision records.', 'An evaluation matrix with limits and weights.', 'Decisions that announce when they need review.'],
    'concepts': {
        'simple': ul(
            '<strong>Architecture decision record (ADR)</strong>: a short file that explains one decision.',
            '<strong>Sections</strong>: context, options, decision, consequences, and when to revisit it.',
            '<strong>Status</strong>: proposed, accepted, rejected or superseded.',
            '<strong>Evaluation matrix</strong>: options scored against weighted criteria.',
            '<strong>Hard limit</strong>: a condition that removes an option whatever its score.'),
        'intermediate': '''
<p><strong>Records are not edited, they are replaced.</strong> When a decision changes, write a new record and mark the old one
superseded, with links both ways. ADR-001 said "reload everything every night". It was right for 40,000 rows. ADR-004 replaces it
after an acquisition. Both stay, because the first one explains two years of table history.</p>
<p><strong>Context matters most.</strong> "Sales need customers by 06:00, and the source sends complete files of about 40,000 rows" lets a
reader judge whether the decision still holds. "We evaluated several tools" does not.</p>
<p><strong>Name the options you rejected.</strong> Otherwise the same proposal returns every six months. The lab's checker reports ADR-003
because it lists no options and no condition for review.</p>''',
        'advanced': '''
<p><strong>Small evidence beats long argument.</strong> The lab runs three strategies over five nights on 1,000 rows with ten changes a night.
On one night the source fails to announce a change. The full reload writes 5,000 rows and ends correct. The merge writes 49 and ends with
one wrong row. The merge with a weekly comparison writes 50 and ends correct. This takes minutes to build and it changes the
conversation.</p>
<p><strong>Limits first, then scores.</strong> Scored without limits, the plain merge wins with 4.6 against 4.2. But a wrong customer record was
not acceptable, and a weighted average can hide that behind a good cost score. Applied as a limit, the rule removes the option
and the remaining scores make sense.</p>
<p><strong>Let the decision watch itself.</strong> "Revisit when nightly_change_share &gt; 0.3" is an assumption written as a test. When 42% of
rows change every night, a merge saves far less, and it still has to find every match. The check reports it, and nobody has to remember.</p>''',
        'architect': '''
<p><strong>Choose what deserves a record.</strong> Record choices that are hard to reverse, that affect several teams, or that people keep asking
about. One record per week is a healthy rhythm for a busy platform. One per pull request is noise.</p>
<p><strong>The matrix is for the discussion.</strong> Its value lies in agreeing criteria and weights before anyone scores. If the result surprises
everyone, examine the weights openly. Never adjust them quietly until the favourite wins. Test how far one weight has to move before the
winner changes; if a small move is enough, the options are equal and you can choose on simplicity.</p>
<p><strong>Keep records beside the code.</strong> They are reviewed the same way, found the same way, and are still there after the wiki moves. Add an
index for people who do not read the repository.</p>
<p><strong>Judge decisions fairly.</strong> A good decision can have a bad outcome. The record lets you ask the useful question: given what
was known then, was it reasonable? That keeps people honest about risk.</p>''',
    },
    'diagrams': [
        {'id': 'life', 'title': 'The life of a decision',
         'caption': 'From the lab. A measurement sends an accepted decision back to review.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="lf-t lf-d" class="dg">
<title id="lf-t">States of a decision record</title>
<desc id="lf-d">Proposed leads to accepted or rejected. While accepted, a metric is watched. When its limit is passed, the decision is reviewed, and a new record supersedes the old one, with links both ways.</desc>
<g class="dg-box"><rect x="10" y="20" width="120" height="46" rx="4"/><rect x="10" y="115" width="120" height="46" rx="4"/><rect x="510" y="20" width="120" height="46" rx="4"/></g><rect class="dg-acc" x="180" y="20" width="120" height="46" rx="4"/><rect class="dg-warn" x="350" y="20" width="120" height="46" rx="4"/>
<g class="dg-txt"><text x="22" y="48">proposed</text><text x="22" y="143">rejected</text><text x="192" y="48">accepted</text><text x="362" y="48">due</text><text x="522" y="48">superseded</text></g>
<g class="dg-line"><line x1="130" y1="43" x2="180" y2="43"/><line x1="70" y1="66" x2="70" y2="115"/><line x1="300" y1="43" x2="350" y2="43"/><line x1="470" y1="43" x2="510" y2="43"/></g>
<g class="dg-mut"><text x="180" y="100">metric watched:</text><text x="180" y="118">change share &gt; 0.3</text><text x="430" y="100">new record, linked</text><text x="430" y="118">in both directions</text></g></svg>'''},
        {'id': 'limit', 'title': 'What a hard limit changes',
         'caption': 'From the lab. Without the limit, the option with a wrong row has the best score.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="lm-t lm-d" class="dg">
<title id="lm-t">Scores with and without a hard limit</title>
<desc id="lm-d">Scores: full reload 2.6, merge 4.6, merge with weekly compare 4.2. Merge ends with one wrong row and is removed by the limit, so merge with weekly compare is chosen.</desc>
<g class="dg-txt"><text x="10" y="36">full reload</text><text x="10" y="86">merge</text><text x="10" y="136">merge + compare</text></g>
<rect class="dg-box" x="160" y="16" width="208" height="30" rx="3"/><rect class="dg-warn" x="160" y="66" width="368" height="30" rx="3"/><rect class="dg-acc" x="160" y="116" width="336" height="30" rx="3"/>
<g class="dg-txt"><text x="172" y="36">2.6</text><text x="172" y="86">4.6, but one wrong row: removed</text><text x="172" y="136">4.2, no wrong rows: chosen</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check a decision log, test three load strategies, and find which decision is due for review.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> the four records in <code>adr.py</code>. Which would you understand without asking anyone?',
            '<strong>Run</strong> <code>python adr_lab.py</code> and check the reported problem.',
            '<strong>Predict</strong> the rows written by each strategy before you read section 3.',
            '<strong>Change the number of changes</strong> per night in <code>matrix.py</code> from 10 to 400. A merge still writes the fewest rows. Why might ADR-004 ask for a review anyway?',
            '<strong>Move the weights</strong>: how high must "simplicity" go before full reload beats merge with compare?',
            '<strong>Complete ADR-003</strong> so that the checker is satisfied. Invent nothing that you would not defend.',
        ],
        'code': [
            tested('adr.py: records, checks and review conditions', 'decision_records/adr.py'),
            tested('matrix.py: evidence and the evaluation matrix', 'decision_records/matrix.py'),
            tested('adr_lab.py', 'decision_records/adr_lab.py', 'decision_records/adr_lab'),
            tested('test_adr.py', 'decision_records/test_adr.py'),
        ],
        'verify': ul('Only ADR-003 is reported.', 'Rows written: 5,000, 49 and 50.', 'Plain merge ends with one wrong row and is removed by the limit.',
                     'In March 2027 only ADR-004 is due.'),
        'extend': ul('Read the records from files in a folder and fail when a record is incomplete.', 'Add a "due soon" state at 80% of a limit.'),
    },
    'scenarios': [
        {'id': 'sc-why-queue', 'title': 'Nobody knew why', 'industry': 'Telecoms', 'kind': 'Missing context',
         'context': 'A new lead removed an "unnecessary" staging table.', 'architecture': 'Nightly warehouse loads.', 'volume': 'Illustrative.',
         'problem': 'Duplicate bills were sent ten days later.', 'symptoms': ul('A code comment said "do not remove".'), 'impact': 'Refunds and apologies.',
         'investigation': ol('Searched old tickets for the staging table.', 'Found that the source sends some files twice at month-end.'),
         'root_cause': 'The reason for the table had never been written down.', 'mitigation': 'Restored the table.',
         'solution': 'Decision records in the repository, with a link from the code to the record.',
         'steps': ol('Write records for the ten oddest parts of the platform.', 'Link them from the code.', 'Ask for a record in design reviews.'),
         'code': snippet('A link where people look', '''-- Removes repeated month-end files. Reason and test: docs/adr/0012-staging-dedup.md
CREATE TABLE stg_billing AS SELECT DISTINCT * FROM landing_billing;'''),
         'alternatives': ul('A test that fails when duplicates appear. Do both.'), 'tradeoffs': 'Half an hour per decision.',
         'validation': 'Can a newcomer explain the table after reading one page?', 'monitoring': 'Questions that begin with "why do we".',
         'interview': '"The code showed what. Nothing showed why, so the reason was rediscovered in production."'},
        {'id': 'sc-favourite', 'title': 'The matrix that confirmed the favourite', 'industry': 'Insurance', 'kind': 'Bias',
         'context': 'A team scored four warehouses.', 'architecture': 'Replacement of an on-premises warehouse.', 'volume': 'Illustrative.',
         'problem': 'The winner failed a data residency rule that had been one of 18 weighted criteria.', 'symptoms': ul('Weights were set after the scores.'),
         'impact': 'Four months lost.', 'investigation': ol('Compared the versions of the spreadsheet.', 'Recalculated with residency as a limit.'),
         'root_cause': 'A legal constraint was averaged with preferences, and weights were adjusted towards a favourite.', 'mitigation': 'Stopped the contract.',
         'solution': 'Limits applied first, weights agreed and frozen before scoring, and a written rubric for each score.',
         'steps': ol('Separate limits from preferences.', 'Freeze the weights in a commit.', 'Let two people score independently.'),
         'code': tested('Limits before scores', 'decision_records/matrix.py'),
         'alternatives': ul('A written comparison without numbers.'), 'tradeoffs': 'Less freedom once scoring starts, and that is the purpose.',
         'validation': 'Change each weight by 20%. Does the winner change?', 'monitoring': 'Changes to weights after scoring has begun.',
         'interview': '"A legal rule is not worth 5 points. It is a door."'},
        {'id': 'sc-outdated', 'title': 'A good decision that had expired', 'industry': 'E-commerce', 'kind': 'Assumptions',
         'context': 'An incremental load had been chosen when few orders changed each day.', 'architecture': 'Warehouse with merges by key.', 'volume': 'Illustrative.',
         'problem': 'The nightly merge ran into working hours.', 'symptoms': ul('The job grew slower for a year.'), 'impact': 'Late reports.',
         'investigation': ol('Read the record: it assumed a change share of about 1%.', 'Measured the share: 45%, since order tracking had been added.'),
         'root_cause': 'The assumption had failed, and nobody was watching it.', 'mitigation': 'Ran the job earlier.',
         'solution': 'Replace the partitions that change, and give each record a condition that is checked every night.',
         'steps': ol('Test both strategies at today\'s change share.', 'Write a record that supersedes the old one.', 'Monitor the share.'),
         'code': snippet('Measure the assumption', '''SELECT avg(CASE WHEN n.row_hash <> o.row_hash THEN 1.0 ELSE 0 END) AS nightly_change_share
FROM orders_today n JOIN orders_yesterday o USING (order_id);'''),
         'alternatives': ul('A yearly review of all records.'), 'tradeoffs': 'Some assumptions are hard to measure; use a date for those.',
         'validation': 'Both strategies give the same table.', 'monitoring': 'The value against the limit in the record.',
         'interview': '"The decision was right. Its assumption had expired."'},
    ],
    'questions': [
        Q(1, 'E', 'adr', 'Conceptual', 'What is an architecture decision record?', 'One file, one decision.', 'A short document that explains one decision: its context, the options, the choice and the consequences.',
          'It keeps the reasons after people leave.', 'Meeting minutes keep reasons too, but nobody finds them.', 'Writing a full design document instead.', 'Why we chose this, in one page.'),
        Q(2, 'E', 'status', 'Multiple choice', 'An accepted decision is replaced. What happens to the old record?', 'History.', 'Mark it superseded and link both records.', 'It still explains what was built earlier.', 'None needed.',
          'Editing the old record to say something new.', 'Replace, never rewrite.', '#diagrams', options=['Delete it', 'Edit it to match the new decision', 'Mark it superseded and link both records', 'Leave it unchanged'], answer=2),
        Q(3, 'E', 'options', 'Conceptual', 'Why record the options you rejected?', 'They come back.', 'So that readers know they were considered and why they lost, and can tell whether that still holds.', 'It prevents the same debate.',
          'One line per option is enough.', 'Listing only the winner.', 'Rejected options return unless the reason is written down.'),
        Q(4, 'E', 'limit', 'Conceptual', 'What is the difference between a hard limit and a weighted criterion?', 'Can something else compensate?', 'A limit removes an option that fails it. A weighted criterion can be balanced by others.',
          'Legal and safety needs cannot be traded.', 'Give a limit a small tolerance when measurements vary.', 'Giving a legal rule a high weight.', 'Limits remove, weights rank.', '#diagrams'),
        Q(5, 'I', 'evidence', 'Scenario', 'Why does the plain merge end with one wrong row in the lab?', 'Night 3.', 'The source did not announce one change, and a merge only sees what is announced.', 'A full comparison would find it.',
          'Compare hashes of source and target.', 'Blaming the merge condition.', 'Incremental loads inherit the source\'s mistakes.', '#lab'),
        Q(6, 'I', 'scores', 'Coding', 'Write a function that returns the weighted average of scores, where weights need not add up to 1.', 'Divide by their sum.',
          'def score(weights, values):\n    return round(sum(w * values[c] for c, w in weights.items()) / sum(weights.values()), 2)', 'Dividing by the sum keeps the result on the same 1 to 5 scale.', 'Normalise the weights first.',
          'Comparing totals from matrices with different weights.', 'Normalise, then compare.', '#lab', output="score({'simplicity': 2, 'cost at scale': 3}, {'simplicity': 3, 'cost at scale': 5}) returns 4.2."),
        Q(7, 'I', 'context', 'Debugging', 'A record says: "Decision: use tool X. Reason: best fit." What is missing, and why does it matter?', 'Could you challenge it?', 'The situation, the options and their consequences. Without them nobody can tell if the '
          'decision still fits.', '"Best fit" cannot be checked.', 'Add the requirement ids it had to meet.', 'Accepting it because it was approved.', 'A reason must be open to challenge.', '#scenarios'),
        Q(8, 'I', 'sensitivity', 'Scenario', 'Option A wins 3.9 to 3.8. What do you report?', 'How stable is it?', 'That they are practically equal. Show which weight would change the winner, and suggest the simpler or more reversible one.', 'Scores are judgements with more error than 0.1.',
          'A short proof of concept on the criterion that matters most.', 'Presenting A as the clear winner.', 'A small gap is a tie.', '#concepts'),
        Q(9, 'A', 'revisit', 'Configuration', 'Write a "revisit when" condition for "keep raw files for 400 days".', 'What would make it wrong?', 'For example raw_tb > 2, or a change in the legal claim period. The first is measured, the second gets a yearly date.', 'It names the assumption that '
          'matters.', 'Both a metric and a date.', '"When needed".', 'A condition that a machine or a calendar can check.', '#lab'),
        Q(10, 'A', 'sql', 'SQL', 'Table adr(id, status, superseded_by, supersedes). Find superseded records whose replacement is missing or does not point back.', 'Self join.',
          "SELECT o.id\nFROM adr o LEFT JOIN adr n ON n.id = o.superseded_by AND n.supersedes = o.id\nWHERE o.status = 'superseded' AND n.id IS NULL\nORDER BY o.id;", 'The join succeeds only when the link works in both directions.',
          'A foreign key covers one direction.', 'Checking only that superseded_by is filled in.', 'Links must agree both ways.', '#lab', output='No rows for the lab log. Remove "Supersedes: ADR-001" from ADR-004 and it returns ADR-001.'),
        Q(11, 'A', 'bias', 'Scenario', 'How do you reduce bias in an evaluation matrix?', 'Order of work.', 'Agree limits, criteria and weights before seeing scores, write what each score means, let two people score separately, and discuss only the differences.', 'Weights chosen '
          'later tend to follow the favourite.', 'Let someone with no stake lead it.', 'Adding more criteria to look objective.', 'Freeze weights, then score.', '#scenarios'),
        Q(12, 'A', 'granularity', 'Scenario', 'A team has written 140 decision records in a year and nobody reads them. What would you change?', 'What deserves one?', 'Record only decisions that are costly to reverse, cross teams or are often questioned. Add an index by topic, and move '
          'local choices into pull requests.', 'Volume hides the important ones.', 'Tag a small "start here" set.', 'Dropping records altogether.', 'Fewer records, easier to find.', '#concepts'),
        Q(13, 'X', 'outcome', 'Open-ended', 'A well-documented decision turned out badly. How do you run the review?', 'Decision or outcome?', 'Judge it by what was known then. Ask which assumption failed, whether it could have been tested cheaply, and whether a signal was missed. '
          'Then supersede it.', 'Punishing outcomes teaches people to hide risk.', 'Add the lesson to the template.', 'Looking for somebody to blame.', 'Separate the quality of the decision from its luck.', '#concepts'),
        Q(14, 'X', 'reversible', 'Architecture design', 'Evidence for a choice would take three months. Deciding now is possible but uncertain. What do you do?', 'Cost of being wrong.', 'If it is cheap to reverse, decide now, set a review condition and measure. If not, run the smallest '
          'experiment that tests the riskiest assumption, or design so that the choice is easier to reverse.', 'Information has a price too.', 'Split off the irreversible part and delay only that.', 'Waiting by default.', 'Match the evidence to the cost of reversal.', '#decision'),
        Q(15, 'X', 'portfolio', 'Architecture design', 'How would you use 80 decision records across 10 teams to improve the architecture?', 'Look across them.', 'Look for the same decision made differently, conflicting ones, shared assumptions and conditions now due. Turn repeated ones into a standard '
          'or reference.', 'Together the records show where guidance is missing.', 'A yearly review of the log by theme.', 'Treating each record alone.', 'Repeated decisions are standards waiting to be written.', '#scenarios'),
    ],
    'mistakes': [
        M('Recording only the choice', 'It is the quickest part to write.', 'People ask why, or undo it.', 'Context, options, consequences.', 'Trivial choices, which need no record.'),
        M('Editing old records', 'One file seems tidier.', 'History no longer matches the system.', 'Supersede with links.', 'Fixing a typing error.'),
        M('Averaging a legal limit', 'Everything fits in one table.', 'The winner is not allowed.', 'Remove failing options first.', 'None.'),
        M('No review condition', 'The decision feels final.', 'It outlives its reasons.', 'A metric or a date.', 'Decisions that really cannot be changed.')],
    'decision': {'intro': 'How much decision process does this choice need?', 'rows': [
        ('Local and easy to undo', 'Pull request description', 'A record would cost more.'),
        ('Crosses teams, two clear options', 'Decision record', 'Half an hour, lasts for years.'),
        ('Several options, many criteria', 'Record with limits and a matrix', 'Makes judgements visible.'),
        ('One technical doubt decides it', 'Small experiment, then a record', 'Evidence ends the debate.'),
        ('Very costly to reverse', 'Proof of concept and review board', 'See the next chapters.')]},
    'assessment': {
        'quiz': [
            Z('ADR', 'Which section lets a later reader judge whether a decision still holds?', ['Context', 'Title', 'Status', 'Author'], 'It says what was true at the time.'),
            Z('Evidence', 'How many rows did the merge with a weekly comparison write in the lab?', ['50', '49', '5,000', '1,000'], '49 announced changes and one repair.'),
            Z('Matrix', 'What happened to the option with the highest score?', ['A hard limit removed it', 'It was chosen', 'Its weight was raised', 'It was not scored'], 'It ended with a wrong row.'),
            Z('History', 'Why keep superseded records?', ['They explain how the system came to be', 'They are required by law', 'They improve the score', 'They cannot be deleted'], 'Old data still follows old decisions.'),
            Z('Assumptions', '"Revisit when nightly_change_share > 0.3" is:', ['An assumption that can be monitored', 'A status', 'A hard limit on options', 'A weight'], 'The check reports when it fails.'),
            Z('Scores', 'Two options score 3.9 and 3.8. You should:', ['Treat them as equal and look at what separates them', 'Choose 3.9 without comment', 'Add criteria until the gap grows', 'Reject both'], 'The gap is smaller than the uncertainty.')],
        'assignment': '<p>Write two linked decision records for a real or realistic choice: the first decision, and the one that replaced it when something changed. Include a small experiment or '
                      'measurement, one hard limit, and a review condition that can be checked.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: context and options 3, evidence 3, limit and condition 2, links 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One decision, one page.', 'Supersede, do not edit.', 'Small evidence beats long argument.', 'Limits before weights.', 'Write when to revisit.'],
        'terms': [('ADR', 'Architecture decision record.'), ('Superseded', 'Replaced by a later record.'), ('Hard limit', 'Removes an option.'), ('Sensitivity', 'How far a weight can move before the winner changes.'), ('Revisit condition', 'The signal that reopens a decision.')],
        'configs': [('Location', 'docs/adr in the repository', 'Reviewed like code'), ('Numbering', 'sequential, never reused', 'Stable links'), ('Revisit when', 'metric, limit or date', 'Checked automatically where possible')],
        'practices': ['Freeze weights before scoring.', 'Link code to records.', 'Review the log by theme each year.'],
        'talking': ['The code shows what, the record shows why.', 'A legal rule is a door, not 5 points.', 'The decision was right. Its assumption had expired.']},
    'references': [
        {'title': 'Documenting Architecture Decisions (Michael Nygard)', 'url': 'https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'The article that made the format popular.'},
        {'title': 'Architectural Decision Records (adr.github.io)', 'url': 'https://adr.github.io/', 'version': 'current', 'note': 'Templates and tools.'},
        {'title': 'ADR process (AWS Prescriptive Guidance)', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html', 'version': 'latest', 'note': 'States and review process.'}],
}
