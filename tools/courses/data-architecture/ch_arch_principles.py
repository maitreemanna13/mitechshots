"""Chapter: architecture principles and reference architectures (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/arch_principles. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'principles-reference-architectures',
    'title': 'Architecture Principles and Reference Architectures',
    'description': 'Write principles that settle real arguments, check them against pipelines, manage exceptions, and make the '
                   'right way the easy way.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite 3.24 or later (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['The first four chapters of this module. Idempotent loading and quarantine at a basic level.'],
    'objectives': [
        'Write a principle with a reason and a consequence, so that it can decide something.',
        'Turn principles into checks over pipeline metadata.',
        'Grant exceptions that have an owner, a reason and an end date.',
        'Describe what a reference architecture should contain.',
        'Provide a reference pipeline that satisfies the principles by construction.',
    ],
    'why': '<p>"Data is an asset" is on many walls and has never settled a design argument. A principle earns its place when two '
           'sensible engineers disagree and it tells them which way to go, and what that costs.</p>'
           '<p>Principles also need help. If the compliant way is harder than the shortcut, people take the shortcut. In the lab '
           'you check five pipelines against five principles, watch an exception expire, and then use a reference pipeline that '
           'makes two of those principles automatic.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Lead Data Engineer'],
    'outcomes': ['A short set of principles that decide things.', 'A check that runs in a pipeline.', 'A reference implementation teams choose to use.'],
    'concepts': {
        'simple': ul(
            '<strong>Principle</strong>: a lasting rule that guides many decisions, with a reason and consequences.',
            '<strong>Standard</strong>: a specific, checkable rule that applies a principle. "Keys are never empty."',
            '<strong>Reference architecture</strong>: a proven, reusable design for a common kind of problem.',
            '<strong>Reference implementation</strong>: working code that follows the reference architecture.',
            '<strong>Exception</strong>: an agreed breach, with a reason, an owner and an end date.'),
        'intermediate': '''
<p><strong>Four parts:</strong> a name, a statement, the reason, and the consequence. The consequence is the part people leave out. "Raw
input is kept so that anything can be rebuilt" means paying for storage and handling deletion requests in raw files too. Writing
that down shows that the choice was deliberate.</p>
<p><strong>Try the opposite.</strong> If nobody sensible would choose the opposite, the principle decides nothing. "Data should
be good" fails this test. "Consumers read governed layers, never landing" passes, because reading landing is faster today and
somebody will propose it.</p>
<p><strong>What the lab finds.</strong> Five pipelines break the principles in five places. Two are agreed exceptions. Three are
violations, and two of those come from one report that reads landing directly.</p>''',
        'advanced': '''
<p><strong>Exceptions need an end date.</strong> On 1 July the claims pipeline has an agreed exception for its append-only load. By
1 December the same line reads "exception EXPIRED". Nothing in the pipeline has changed; the agreement ran out. Without a date,
an exception quietly becomes the standard.</p>
<p><strong>Close the ones you no longer need.</strong> When a pipeline is fixed, its exception should go too, or it will excuse the
next mistake. The lab reports exceptions that no longer match a problem.</p>
<p><strong>Compliance by construction.</strong> The reference pipeline in the lab stores every raw line, quarantines bad ones with a
reason, and updates by key only when the change is newer. A team adds a source by writing a few lines of configuration. Rerunning
an old batch changes nothing, and silver can be rebuilt from raw. The team gets both principles without having to think about them.</p>''',
        'architect': '''
<p><strong>Keep the list short.</strong> Ten principles that people can quote do more than forty that they must look up. If two
conflict, say which one wins. At Larkfield, protecting personal data wins over keeping raw input.</p>
<p><strong>A reference architecture is a product.</strong> It has users, versions, support and a way to give feedback. Measure how
many pipelines use the current version. In the lab, claims is still on version 1, and that is also why it has an expired
exception. Old templates and old problems often travel together.</p>
<p><strong>Vendor references are a starting point.</strong> Cloud providers publish useful reference architectures, drawn to show their
services working together. Remove what your requirements do not need, and add what they leave out: ownership, cost and the way
out.</p>
<p><strong>Read violations as feedback.</strong> If many teams break the same principle, either the supported path is missing
something or the principle is wrong. Ask before you enforce.</p>''',
    },
    'diagrams': [
        {'id': 'chain', 'title': 'From principle to running code',
         'caption': 'Each level makes the one above it easier to follow.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ch-t ch-d" class="dg">
<title id="ch-t">Principle, standard, reference and check</title>
<desc id="ch-d">Principle: a rerun never changes the result. Standard: load by key and order. Reference pipeline: upsert built in. Check: append loads are reported. The check sends feedback to the principle.</desc>
<rect class="dg-acc" x="10" y="30" width="140" height="74" rx="4"/><g class="dg-box"><rect x="173" y="30" width="140" height="74" rx="4"/><rect x="336" y="30" width="140" height="74" rx="4"/><rect x="499" y="30" width="131" height="74" rx="4"/></g>
<g class="dg-txt"><text x="20" y="52">principle</text><text x="183" y="52">standard</text><text x="346" y="52">reference</text><text x="509" y="52">check</text></g>
<g class="dg-mut"><text x="20" y="74">a rerun never</text><text x="20" y="92">changes results</text><text x="183" y="74">load by key</text><text x="183" y="92">and order</text><text x="346" y="74">upsert is</text><text x="346" y="92">built in</text><text x="509" y="74">reports</text><text x="509" y="92">append loads</text></g>
<g class="dg-line"><line x1="150" y1="67" x2="173" y2="67"/><line x1="313" y1="67" x2="336" y2="67"/><line x1="476" y1="67" x2="499" y2="67"/><line x1="565" y1="104" x2="565" y2="140"/><line x1="565" y1="140" x2="80" y2="140"/><line x1="80" y1="140" x2="80" y2="104"/></g><g class="dg-mut"><text x="235" y="160">many violations: ask why</text></g></svg>'''},
        {'id': 'reference', 'title': 'The reference pipeline',
         'caption': 'From the lab. Teams configure the key, the order column and the required fields. The rest is shared code.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="rf-t rf-d" class="dg">
<title id="rf-t">Reference ingest pipeline</title>
<desc id="rf-d">A source file is stored line by line in raw. Each line is checked. Bad lines go to quarantine with a reason. Good lines are upserted into silver by key when newer. Silver can be rebuilt from raw.</desc>
<g class="dg-box"><rect x="10" y="20" width="110" height="50" rx="4"/><rect x="290" y="20" width="120" height="50" rx="4"/></g><g class="dg-acc"><rect x="150" y="20" width="110" height="50" rx="4"/><rect x="450" y="20" width="180" height="50" rx="4"/></g><rect class="dg-warn" x="265" y="115" width="170" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="50">source file</text><text x="162" y="42">raw</text><text x="302" y="42">checks</text><text x="462" y="42">silver</text><text x="277" y="137">quarantine</text></g>
<g class="dg-mut"><text x="162" y="60">every line</text><text x="302" y="60">required</text><text x="462" y="60">by key, if newer</text><text x="277" y="156">with a reason</text></g>
<g class="dg-line"><line x1="120" y1="45" x2="150" y2="45"/><line x1="260" y1="45" x2="290" y2="45"/><line x1="410" y1="45" x2="450" y2="45"/><line x1="350" y1="70" x2="350" y2="115"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check an estate against its principles, then load two sources through one reference pipeline.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>PIPELINES</code> and <code>PRINCIPLES</code> in <code>principles.py</code>, and list the violations you expect.',
            '<strong>Run</strong> <code>python principles_lab.py</code> and compare the two review dates. What changed, and what did not?',
            '<strong>Fix</strong> <code>claims_to_silver</code> by setting its load to <code>upsert</code>. What does the lab say about the exception now?',
            '<strong>Add a source</strong> to <code>SOURCES</code> in <code>reference.py</code> with one good and one bad line. How much code did you write?',
            '<strong>Break P2 on purpose</strong>: remove the <code>WHERE excluded...</code> condition and run the tests. Which one fails?',
            '<strong>Write a sixth principle</strong> with a check, a reason and a consequence.',
        ],
        'code': [
            tested('principles.py: principles, exceptions and checks', 'arch_principles/principles.py'),
            tested('reference.py: the reference pipeline', 'arch_principles/reference.py'),
            tested('principles_lab.py', 'arch_principles/principles_lab.py', 'arch_principles/principles_lab'),
            tested('test_principles.py', 'arch_principles/test_principles.py'),
        ],
        'verify': ul('Each review lists five findings; three are violations.', 'The claims exception is valid on 1 July and expired on 1 December.',
                     'Three lines are quarantined, each with a reason.', 'Rerunning an old batch and rebuilding from raw both give the same claims.'),
        'extend': ul('Make the review return a non-zero exit code for violations and expired exceptions, and call it before a merge.',
                     'Add a deletion request to the reference pipeline: remove one parcel from raw and silver, and test the rebuild.'),
    },
    'scenarios': [
        {'id': 'sc-poster', 'title': 'Principles that nobody used', 'industry': 'Public sector', 'kind': 'Wording',
         'context': 'A data strategy contained 34 principles.', 'architecture': 'Six delivery teams on one cloud platform.', 'volume': 'Illustrative.',
         'problem': 'No design review mentioned them.', 'symptoms': ul('Reviewers could not name three.', 'The same argument was repeated in every review.'),
         'impact': 'Similar problems were solved in six ways.', 'investigation': ol('Asked of each principle: which decision did you change?'),
         'root_cause': 'Most stated something nobody would oppose.', 'mitigation': 'Suspended the list.',
         'solution': 'Nine principles taken from real arguments, each with a reason, a consequence and an example.',
         'steps': ol('Collect ten recent disagreements.', 'Write the rule that would have settled each.', 'Drop those with no reasonable opposite.'),
         'code': snippet('A principle that decides something', '''Name:        Consumers read governed layers
Statement:   Reports and applications read silver or gold, never landing.
Reason:      Landing has duplicates, bad lines and fields that may change without notice.
Consequence: A new report may wait for its data to be modelled. We accept that delay.''', 'text'),
         'alternatives': ul('Principles per domain with a few shared ones.'), 'tradeoffs': 'A short list leaves some cases to judgement.',
         'validation': 'Give two reviewers the same design. Do they reach the same answer?', 'monitoring': 'How often a decision record cites a principle.',
         'interview': '"If nobody would choose the opposite, it is not a principle."'},
        {'id': 'sc-forever-exception', 'title': 'The temporary exception that was four years old', 'industry': 'Banking', 'kind': 'Exceptions',
         'context': 'A team was allowed to store card numbers unmasked "until the new vault".', 'architecture': 'Warehouse with masking by default.', 'volume': 'Illustrative.',
         'problem': 'An audit found the data still unmasked.', 'symptoms': ul('The approver had left.', 'The vault had been live for two years.'),
         'impact': 'A formal finding and urgent work.', 'investigation': ol('Searched e-mail for the approval.', 'Found no date and no owner.'),
         'root_cause': 'The exception was recorded in an e-mail, with no end date.', 'mitigation': 'Masked the columns at once.',
         'solution': 'Exceptions live in the repository with an owner and an end date, and the check fails when one expires.',
         'steps': ol('Register the existing exceptions.', 'Set a date within twelve months for each.', 'Fail the pipeline check after that date.'),
         'code': tested('Exceptions with an end date', 'arch_principles/principles.py'),
         'alternatives': ul('A quarterly manual review of exceptions.'), 'tradeoffs': 'A check that fails on a date can surprise a team, so warn them a month ahead.',
         'validation': 'Move the date forward in a test and see the check fail.', 'monitoring': 'Exceptions that expire in the next 30 days.',
         'interview': '"I gave every exception an expiry date and let the pipeline enforce it."'},
        {'id': 'sc-unused-template', 'title': 'A reference architecture with no users', 'industry': 'Retail', 'kind': 'Adoption',
         'context': 'A platform team published a 60-page reference architecture.', 'architecture': 'Cloud lakehouse.', 'volume': 'Illustrative: 80 pipelines.',
         'problem': 'Two of 80 pipelines followed it.', 'symptoms': ul('Teams copied old jobs instead.'), 'impact': 'Every pipeline handled bad records differently.',
         'investigation': ol('Watched an engineer create a new pipeline.', 'Counted the steps in the document: 41.'),
         'root_cause': 'Copying an old job took an hour, and following the reference took a week.', 'mitigation': 'Paired with two teams.',
         'solution': 'A template that creates a working pipeline from one configuration file, with the checks built in.',
         'steps': ol('Build the template from the best existing pipeline.', 'Migrate two real sources.', 'Publish versions and a change log.'),
         'code': snippet('What a team writes', '''SOURCES['claims'] = dict(
    table='silver_claims', key='claim_id', order='updated',
    columns=['claim_id', 'parcel_id', 'pence', 'updated'],
    required=['claim_id', 'pence'])''', 'python'),
         'alternatives': ul('A managed ingestion tool as the reference path.'), 'tradeoffs': 'The platform team must now support the template.',
         'validation': 'Time a new engineer from nothing to first load.', 'monitoring': 'Share of pipelines on the current version.',
         'interview': '"Adoption followed when the reference became the quickest option."'},
    ],
    'questions': [
        Q(1, 'E', 'principle', 'Conceptual', 'What are the four parts of a useful principle?', 'The last one hurts.', 'A name, a statement, the reason and the consequence.',
          'The consequence shows the cost that was accepted.', 'Some add an example.', 'Writing only the statement.', 'Name, statement, reason, consequence.'),
        Q(2, 'E', 'principle', 'Multiple choice', 'Which of these works as a principle?', 'Would anyone choose the opposite?', '"Consumers read governed layers, never landing."',
          'People have good reasons to want the opposite, so it decides something.', 'None needed.', 'Choosing the one that sounds most positive.', 'It must rule something out.', '#concepts',
          options=['Data should be of high quality', 'We value innovation', 'Use table silver_scans_v2', 'Consumers read governed layers, never landing'], answer=3),
        Q(3, 'E', 'standard', 'Conceptual', 'How does a standard differ from a principle?', 'Which can be checked directly?', 'A standard is a specific rule that can be checked. A principle is '
          'the lasting reason behind several standards.', 'Standards change more often.', 'Some rules are both in small teams.', 'Using the words for the same thing.', 'Principles explain, standards are tested.'),
        Q(4, 'E', 'exception', 'Conceptual', 'What must an exception record contain?', 'When does it stop?', 'What is breached, why, who owns it, and until when.', 'Without an end date it becomes the new rule.',
          'Add a plan for closing it.', 'Approval by e-mail only.', 'Reason, owner, end date.', '#scenarios'),
        Q(5, 'I', 'review', 'Debugging', 'The same estate is reviewed in July and December, and one finding changes from "exception" to "EXPIRED". What changed in the pipeline?', 'Look at the date.',
          'Nothing. The agreement ended.', 'The check compares today with the agreed date.', 'Warn the owner a month before.', 'Searching the code for a change.', 'Agreements expire, problems do not.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Table exceptions(pipeline, principle, until_day) and findings(pipeline, principle). List findings with no exception valid on 2026-12-01.', 'Join condition includes the date.',
          "SELECT f.pipeline, f.principle\nFROM findings f\nLEFT JOIN exceptions e ON e.pipeline = f.pipeline AND e.principle = f.principle\n                        AND e.until_day >= '2026-12-01'\n"
          'WHERE e.pipeline IS NULL\nORDER BY f.pipeline, f.principle;', 'The date belongs in ON: expired exceptions then count as absent.', 'NOT EXISTS with the same conditions.',
          'Putting the date in WHERE, which turns the outer join into an inner join.', 'Expired is the same as missing.', '#lab',
          output='For the lab: claims_to_silver P2, depot_dashboard P1, penalty_report P3 and penalty_report P5.'),
        Q(7, 'I', 'idempotent', 'Coding', 'Complete an upsert so that replaying an old batch after a newer one changes nothing. The order column is "updated".', 'Condition on the update.',
          "INSERT INTO silver_claims VALUES (?, ?, ?, ?)\nON CONFLICT(claim_id) DO UPDATE SET\n  parcel_id = excluded.parcel_id, pence = excluded.pence, updated = excluded.updated\nWHERE excluded.updated > silver_claims.updated",
          'An older or equal change fails the condition and is ignored.', 'MERGE with the same condition.', 'ON CONFLICT DO UPDATE with no condition.', 'Update only when newer.', '#lab',
          output='After batch b2 and then b1, claim C1 keeps 1800 pence.'),
        Q(8, 'I', 'reference', 'Conceptual', 'What should a reference architecture contain besides a diagram?', 'What would a new team ask?', 'When to use it and when not, the qualities it delivers, '
          'decisions with reasons, working code, known limits, an owner and a version.', 'A diagram alone leaves the hard questions open.', 'Links to teams that use it.', 'A picture of vendor logos.', 'When, why, code, limits, owner.', '#concepts'),
        Q(9, 'A', 'conflict', 'Scenario', '"Keep raw input" and "delete personal data on request" conflict. How do you resolve it?', 'Order them, then design.', 'State that the deletion duty wins. Then design for both: '
          'separate personal fields, or a deletion process that covers raw, followed by a rebuild.', 'Conflicts need a stated priority.', 'Encrypt per person and destroy the key.', 'Leaving it to each team.', 'Say which principle wins, then design.', '#concepts'),
        Q(10, 'A', 'violations', 'Scenario', 'Twelve of fifteen teams break the same principle. What do you do?', 'Who is wrong?', 'Find out why before enforcing it. The supported path may be missing, or the principle may not fit. '
          'Fix the path or change the principle.', 'A rule that most people break is giving you information.', 'Enforce it at once when it is a legal duty.', 'Sending a reminder.', 'Treat frequent violations as feedback.', '#diagrams'),
        Q(11, 'A', 'construction', 'Scenario', 'Why is compliance by construction better than review?', 'Who has to remember?', 'A shared implementation applies the rule every time, with no effort and no waiting. Review is then needed '
          'only for the unusual parts.', 'People forget; templates do not.', 'Both, for high-risk areas.', 'Replacing all judgement with templates.', 'Build the rule in, review the rest.', '#lab'),
        Q(12, 'A', 'versions', 'Configuration', 'A template moves from version 1 to 2 with a breaking change. What do the 60 pipelines on version 1 need?', 'Nothing should break today.', 'Version 1 must keep working for a stated time. '
          'Provide a migration guide or script, a date, and a report of who is behind.', 'A template is a product with users.', 'Automatic pull requests to each repository.', 'Changing version 1 in place.', 'Support, guide, date, report.', '#scenarios'),
        Q(13, 'X', 'vendor', 'Architecture design', 'How do you adapt a cloud vendor\'s reference architecture?', 'What is it for?', 'Compare each component with your requirements. Remove those that serve none. Add ownership, cost, '
          'data protection and exit. Record the differences and reasons.', 'It was designed to show services working together.', 'Combine ideas from two vendors at the logical level.', 'Adopting every box.', 'Every box must serve a requirement.', '#concepts'),
        Q(14, 'X', 'rollout', 'Architecture design', 'Introduce eight principles into a company with 200 existing pipelines.', 'New and old differ.', 'Apply them to new work at once. Record old breaches as a baseline that may only shrink. '
          'Fix old pipelines when they change, and the few high-risk ones now.', 'Blocking everything on day one stops the company.', 'Start with two principles and expand.', 'A deadline for all 200.', 'New work now, old work by risk.', '#scenarios'),
        Q(15, 'X', 'count', 'Open-ended', 'When should a principle be retired?', 'Does it still decide?', 'When it no longer changes any decision, when its reason has gone, or when its cost is higher than its benefit. Record why.',
          'Dead rules weaken the living ones.', 'Merge it into another.', 'Keeping it because it was approved.', 'If it decides nothing, remove it.', '#concepts'),
    ],
    'mistakes': [
        M('Principles without a cost', 'Everyone approves them quickly.', 'Reviews never cite them.', 'Write the consequence.', 'None.'),
        M('Open-ended exceptions', 'The end date is unknown today.', 'Old exceptions that nobody can explain.', 'Set a date and renew if needed.', 'None.'),
        M('A document as the reference', 'It is quicker to write than code.', 'Teams copy old jobs.', 'A template that runs.', 'Very rare designs, where a document is enough.'),
        M('Enforcing before supporting', 'Rules are faster than tools.', 'Workarounds and resentment.', 'Build the easy path first.', 'Legal or safety duties.')],
    'decision': {'intro': 'What should carry this rule?', 'rows': [
        ('Guides many different decisions', 'Principle', 'Lasts longer than any tool.'),
        ('Can be checked by a machine', 'Standard with an automatic check', 'No meeting needed.'),
        ('Same design needed many times', 'Reference implementation', 'Compliance comes built in.'),
        ('One justified breach', 'Exception with an end date', 'Visible and temporary.'),
        ('One large choice', 'Decision record', 'Explains a single case; see the next chapter.')]},
    'assessment': {
        'quiz': [
            Z('Principles', 'The quickest test of a principle is:', ['Would a sensible person choose the opposite?', 'Is it short?', 'Is it approved?', 'Does a vendor agree?'], 'If not, it decides nothing.'),
            Z('Exceptions', 'Why did the claims finding change between July and December?', ['The exception\'s end date passed', 'The pipeline changed', 'A new principle was added', 'The owner left'], 'The same problem, without an agreement.'),
            Z('Reference', 'Why can silver be rebuilt in the lab?', ['Every input line is kept in raw', 'Silver is backed up', 'Quarantine holds everything', 'The source resends data'], 'Raw is complete, so replay works.'),
            Z('Adoption', 'A reference architecture is adopted when it is:', ['The easiest way to get a working result', 'The longest document', 'Approved by a board', 'New'], 'People take the shortest path.'),
            Z('Violations', 'Most teams break the same rule. First:', ['Find out why', 'Block their work', 'Delete the rule', 'Ignore it'], 'The path or the rule may be wrong.'),
            Z('Levels', '"The first column may not be empty" is:', ['A standard', 'A principle', 'A strategy', 'An exception'], 'It is specific and can be checked.')],
        'assignment': '<p>Write five principles for a data platform you know. Each needs a reason, a consequence and an example of a decision it would settle. '
                      'Implement checks for two of them over a small metadata file, and include one exception that expires.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: principles that decide 4, checks 4, exception handling 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Statement, reason, consequence.', 'The opposite must be reasonable.', 'Exceptions expire.', 'Make the right way the easy way.', 'Many violations are feedback.'],
        'terms': [('Principle', 'A lasting rule with a reason.'), ('Standard', 'A specific, checkable rule.'), ('Reference architecture', 'A proven, reusable design.'),
                  ('By construction', 'Compliant because of how it is built.'), ('Baseline', 'Known breaches, allowed only to shrink.')],
        'configs': [('Exception end date', 'required', 'At most 12 months is a sensible default'), ('Template version', 'current minus one', 'Support the previous version while teams move'),
                    ('Check result', 'fail on violation or expiry', 'Warn 30 days before')],
        'practices': ['Derive principles from real disagreements.', 'Keep exceptions in the repository.', 'Measure template adoption.'],
        'talking': ['If nobody would choose the opposite, it is not a principle.', 'Agreements expire, problems do not.', 'The reference became the quickest option.']},
    'references': [
        {'title': 'The TOGAF Standard (The Open Group)', 'url': 'https://www.opengroup.org/togaf', 'version': '10th Edition', 'note': 'Architecture principles: name, statement, rationale, implications.'},
        {'title': 'The Technology Code of Practice (GOV.UK)', 'url': 'https://www.gov.uk/guidance/the-technology-code-of-practice', 'version': 'current', 'note': 'A public, working set of technology principles.'},
        {'title': 'AWS Well-Architected: Data Analytics Lens', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html', 'version': 'latest', 'note': 'Principles and reference scenarios for analytics.'},
        {'title': 'Big data architectures (Azure Architecture Center)', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/databases/guide/big-data-architectures', 'version': 'current', 'note': 'Vendor reference architectures to compare and adapt.'}],
}
