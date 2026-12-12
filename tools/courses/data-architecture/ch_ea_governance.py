"""Chapter: architecture governance, compliance assessments and contracts (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/compliance_levels. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'architecture-governance-compliance',
    'title': 'Architecture Governance, Compliance Assessments and Contracts',
    'description': 'Agree an architecture contract with testable features, measure compliance from run history, and give exceptions an '
                   'owner and an end.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['ADM Phases F, G and H (this module). Review boards and risk (Module 5), which covers how to run a review meeting.'],
    'objectives': [
        'Explain governance as rights, rules, evidence and consequences.',
        'Write an architecture contract that can be tested.',
        'Use the six levels of conformance correctly.',
        'Measure compliance from run history instead of questionnaires.',
        'Manage exceptions so that they end.',
    ],
    'why': '<p>Three Northmoor projects filled in the yearly compliance form. Two reported a single open point each. Their run history told another story. One project loses rows on some nights. Another doubles its table whenever a job is repeated. Nobody had lied. The form asked "Is your pipeline restartable?", and people believed that it was.</p>'
           '<p>Governance has a bad name because it often means forms and meetings. Done well, it means that promises between teams are written down, checked automatically and repaired quickly. That is what you build here.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Data Governance Lead', 'Platform Lead'],
    'outcomes': ['A contract with features that can be measured.', 'A compliance report from evidence.', 'A register of exceptions with end dates.'],
    'concepts': {
        'simple': ul(
            '<strong>Architecture governance</strong>: how an organisation makes sure that its architecture decisions are made by the right people and are followed.',
            '<strong>Architecture contract</strong>: an agreement between the architects and those who build or use a solution, about what will be delivered and how it will be judged.',
            '<strong>Compliance assessment</strong>: a check of the real thing against what was agreed.',
            '<strong>Exception</strong> (TOGAF: dispensation): permission to differ, for a limited time.',
            '<strong>Architecture Board</strong>: the group that decides on shared matters and exceptions.'),
        'intermediate': '''
<p><strong>Four parts make it work.</strong> Rights: who may decide? Rules: what has been agreed? Evidence: how do we know? Consequences: what happens if it is not so? If one is missing, the rest is theatre. Most organisations have plenty of rules and hardly any evidence.</p>
<p><strong>A contract lists features, not intentions.</strong> "High quality" cannot be checked. "Rows read equal rows loaded plus rows rejected, for every run" can. Northmoor\'s contract for the liquidity project has five such features.</p>
<p><strong>TOGAF names six levels</strong> of conformance between a specification and what was built: irrelevant, consistent, compliant, conformant, fully conformant and non-conformant. The names are close to each other, and people mix them up. Two questions are enough. Is something that was agreed not built? Is something built that was never agreed?
And above both: is anything built in a different way from what was agreed? Then it is non-conformant.</p>''',
        'advanced': '''
<p><strong>Measure, do not ask.</strong> In the lab, each feature is a small query on run history. "Rerun safe" means: where a day was run twice, the number of rows loaded is the same. The campaign project loaded 80 rows, and 160 the second time. The credit project read 310 rows, loaded 304 and rejected 1. Five rows are gone.</p>
<p><strong>"No evidence" is an answer too.</strong> If a project has never repeated a run, the check returns "not built" and not "passed". Then the next step is simple: repeat a run in the test environment.</p>
<p><strong>An exception hides nothing.</strong> Credit may go live on day 20, because both open points have an exception. The report still shows them, and the level is still non-conformant. On day 45 one exception has ended, and the same project is stopped. Nobody had to remember.</p>
<p><strong>Compare claims with measurements.</strong> Each project had reported the point it knew about. The measured points were the ones nobody had noticed. That is why evidence is a service to the team, and not a lack of trust.</p>''',
        'architect': '''
<p><strong>Choose few features and check them always.</strong> Five that run every night beat fifty in a yearly form. Take those that other teams depend on: ownership, safe reruns, reconciliation, retention, lineage.</p>
<p><strong>Design the consequence in advance.</strong> For example: an open point in a critical feature stops the release, others give the team 30 days, and repeated exceptions for one rule send the rule itself back for review. If the consequence is decided case by case, the loudest project will win.</p>
<p><strong>Contracts exist in two directions.</strong> Architecture also owes the team something: an answer within two days, a template that runs, a test environment. Write that down as well. One-sided contracts are read as orders.</p>
<p><strong>Keep the records.</strong> Decisions, assessments, exceptions and their reasons belong in the governance part of the Architecture Repository. In regulated firms, that is the evidence an auditor asks for. If the checks run every night, the evidence is already there.</p>''',
    },
    'diagrams': [
        {'id': 'levels', 'title': 'Six levels of conformance, from two questions',
         'caption': 'The terms follow the TOGAF Standard. If anything that was agreed is built differently, the result is non-conformant.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="cl-t cl-d" class="dg">
<title id="cl-t">Levels of architecture conformance</title>
<desc id="cl-d">Everything agreed is built and nothing more: fully conformant. Everything agreed is built and more: conformant. Some not built and nothing more: compliant. Some not built and some extra: consistent. No feature in common: irrelevant. Something built differently: non-conformant.</desc>
<g class="dg-mut"><text x="170" y="20">nothing extra built</text><text x="330" y="20">something extra built</text><text x="10" y="62">all agreed</text><text x="10" y="80">features built</text><text x="10" y="132">some agreed</text><text x="10" y="150">features not built</text></g>
<rect class="dg-acc" x="165" y="32" width="150" height="62" rx="4"/><g class="dg-box"><rect x="327" y="32" width="150" height="62" rx="4"/><rect x="165" y="104" width="150" height="62" rx="4"/><rect x="327" y="104" width="150" height="62" rx="4"/><rect x="489" y="104" width="141" height="62" rx="4"/></g><rect class="dg-warn" x="489" y="32" width="141" height="62" rx="4"/>
<g class="dg-txt"><text x="177" y="68">fully conformant</text><text x="339" y="68">conformant</text><text x="177" y="140">compliant</text><text x="339" y="140">consistent</text><text x="499" y="58">non-conformant</text><text x="501" y="130">irrelevant</text></g><g class="dg-mut"><text x="499" y="79">built differently</text><text x="501" y="151">nothing in common</text><text x="165" y="200">compliant and consistent projects still have agreed features to build</text></g></svg>'''},
        {'id': 'exception', 'title': 'The life of an exception',
         'caption': 'From the lab. The credit project may go live on day 20 and not on day 45. Nothing else has changed.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ex-t ex-d" class="dg">
<title id="ex-t">Two exceptions over time</title>
<desc id="ex-d">The exception for totals reconcile lasts until day 30, the one for lineage until day 90. On day 20 both are valid and the project may go live. On day 45 the first has ended and the project is stopped.</desc>
<g class="dg-txt"><text x="10" y="45">totals reconcile</text><text x="10" y="90">lineage</text></g>
<rect class="dg-warn" x="140" y="26" width="150" height="30" rx="2"/><rect class="dg-acc" x="140" y="71" width="450" height="30" rx="2"/>
<g class="dg-line"><line x1="140" y1="125" x2="620" y2="125"/><line x1="240" y1="14" x2="240" y2="125" stroke-dasharray="4 4"/><line x1="365" y1="14" x2="365" y2="125" stroke-dasharray="4 4"/></g>
<g class="dg-mut"><text x="135" y="145">day 0</text><text x="212" y="145">day 20: go</text><text x="330" y="145">day 45: stop</text><text x="572" y="145">day 90</text><text x="376" y="46">ended on day 30</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure three projects against their contracts and decide who may go live.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read the run history</strong> in <code>evidence.py</code> as an auditor would. Which project worries you?',
            '<strong>Run</strong> <code>python compliance_lab.py</code>, and explain the level of each project in one sentence.',
            '<strong>Campaign has an extra feature</strong>, open format. What would its level be if the other points were repaired? Try it with <code>level</code>.',
            '<strong>Add a feature</strong> "ready by 07:00" with its test to the contract of the liquidity project.',
            '<strong>Write the exception</strong> for the credit project: reason, risk, who accepts it, what will be done and by when.',
            '<strong>Argue the other side</strong>: should a project that loses rows get an exception at all?',
        ],
        'code': [
            tested('evidence.py: features measured from run history', 'compliance_levels/evidence.py'),
            tested('contracts.py: six levels, open points and exceptions', 'compliance_levels/contracts.py'),
            tested('compliance_lab.py', 'compliance_levels/compliance_lab.py', 'compliance_levels/compliance_lab'),
            tested('test_levels.py', 'compliance_levels/test_levels.py'),
        ],
        'verify': ul('Liquidity is fully conformant, and the other two are non-conformant.', 'Credit may go live on day 20, and not on day 45.', 'One point in each of two projects was measured but not reported.', 'The small example shows all six levels.'),
        'extend': ul('Store each assessment with its date, and show the trend per feature across projects.', 'Report features with more than two exceptions as candidates for a changed rule.'),
    },
    'scenarios': [
        {'id': 'sc-form', 'title': 'The form that everybody passed', 'industry': 'Insurance', 'kind': 'Compliance assessment', 'context': 'A yearly form with 62 questions went to 40 projects.', 'architecture': 'Cloud warehouse with several hundred pipelines.', 'volume': 'Illustrative.', 'problem': 'All passed. The audit found eleven serious points.', 'symptoms': ul('Answers copied from last year.', 'Average time to complete: nine minutes.'),
         'impact': 'The regulator asked for monthly reports.', 'investigation': ol('Chose five answers and looked for evidence.', 'Found it for two.'), 'root_cause': 'The assessment measured belief.', 'mitigation': 'Manual checks for the ten most critical projects.', 'solution': 'Six features measured every night from run history and configuration. The form was cut to four questions that only people can answer.',
         'steps': ol('Choose features others depend on.', 'Write a test for each.', 'Show the teams first.', 'Then make it count.'), 'code': tested('Features as queries', 'compliance_levels/evidence.py'), 'alternatives': ul('Sample checks by other teams.'), 'tradeoffs': 'Some important matters, such as good definitions, cannot be measured by a query.', 'validation': 'Break a feature on purpose in a test project.', 'monitoring': 'Difference between reported and measured points.',
         'interview': '"The form measured what people believed. The run history measured what happened."'},
        {'id': 'sc-permanent', 'title': 'The temporary exception from 2019', 'industry': 'Banking', 'kind': 'Exceptions', 'context': 'An auditor asked for all current exceptions.', 'architecture': 'Regional platforms with local rules.', 'volume': 'Illustrative: 130 exceptions.', 'problem': '96 had no end date, and 40 belonged to people who had left.', 'symptoms': ul('"It was approved" without knowing by whom.'), 'impact': 'A finding, and six months of cleaning up.',
         'investigation': ol('Grouped them by rule: 51 concerned the same one.'), 'root_cause': 'Granting an exception was a decision, and ending one was nobody\'s job.', 'mitigation': 'All received an end date within 90 days.', 'solution': 'Exceptions live next to the contract and expire by themselves. The rule with 51 exceptions was changed.', 'steps': ol('Collect.', 'Give each an owner and an end.', 'Check the date automatically.', 'Review rules with many exceptions.'),
         'code': tested('An exception that ends by itself', 'compliance_levels/contracts.py'), 'alternatives': ul('Renewal by active request only, at most once.'), 'tradeoffs': 'Some releases will be stopped on an inconvenient day. Warn 30 days before.', 'validation': 'Set the date forward and look at who would be stopped.', 'monitoring': 'Exceptions per rule, their age, and those ending within 30 days.',
         'interview': '"Fifty-one exceptions to one rule. We had the wrong rule."'},
        {'id': 'sc-onesided', 'title': 'A contract that only one side had to keep', 'industry': 'Telecoms', 'kind': 'Architecture contract', 'context': 'Delivery teams had to sign architecture contracts.', 'architecture': 'Shared data platform and 25 teams.', 'volume': 'Illustrative.', 'problem': 'Teams signed, and went round the rules.', 'symptoms': ul('Answers from architecture took four weeks.', 'The approved template did not run.'),
         'impact': 'Shadow pipelines outside the platform.', 'investigation': ol('Asked three teams for the reasons.'), 'root_cause': 'The contract had duties for the teams only.', 'mitigation': 'Repaired the template.', 'solution': 'Two columns, one for each side, each with measures. Both are reported at the same meeting.', 'steps': ol('List what each side needs.', 'Agree measures.', 'Report both.', 'Change it together.'),
         'code': snippet('A contract with two sides', '''Team delivers                              Architecture delivers
owner and definitions for each table       answer to a question within 2 working days
rows read = loaded + rejected, every run   a template that runs and passes the checks
a rerun changes nothing                    a test environment with sample data
ready by 07:00 on 95% of working days      30 days' notice before a rule changes
Both sides: results published weekly, changes agreed in writing''', 'text'),
         'alternatives': ul('Service levels for the platform team, without a contract.'), 'tradeoffs': 'Architects are measured as well, and must be staffed for it.', 'validation': 'Both sides can quote their own duties.', 'monitoring': 'Kept promises on each side.', 'interview': '"The teams started to keep the contract when we did."'},
    ],
    'questions': [
        Q(1, 'E', 'governance', 'Conceptual', 'Which four parts does working governance need?', 'Who, what, proof, then?', 'Rights to decide, rules that were agreed, evidence, and consequences.', 'If one is missing, the others have no effect.', 'None needed.', 'Equating governance with meetings.', 'Rights, rules, evidence, consequences.'),
        Q(2, 'E', 'contract', 'Conceptual', 'What is an architecture contract?', 'Between whom?', 'An agreement between architects and those who build or use a solution, about deliverables, quality and how they are judged.', 'It sets expectations before the work starts.', 'One page is often enough.', 'Thinking of a legal document with a supplier only.', 'Agreed expectations with a test.'),
        Q(3, 'E', 'levels', 'Multiple choice', 'All agreed features are built as agreed, plus one that was never agreed. Which level is it?', 'All built, something extra.', 'Conformant.', 'Fully conformant would mean nothing extra.', 'Ask whether the extra feature should be added to the agreement.', 'Choosing "consistent", in which something agreed is also not built.', 'All plus extra is conformant.', '#diagrams',
          options=['Compliant', 'Consistent', 'Conformant', 'Non-conformant'], answer=2),
        Q(4, 'E', 'exception', 'Conceptual', 'What must every exception have?', 'It must end.', 'A reason, an owner, somebody who accepts the risk, a plan to close it, and an end date.', 'Without an end, it has changed the rule in silence.', 'None needed.', 'Granting it without a date.', 'Reason, owner, risk, plan, end.', '#scenarios'),
        Q(5, 'I', 'evidence', 'Debugging', 'A check reports "rerun safe: passed" for a project that has never repeated a run. What is wrong?', 'No test took place.', 'Absence of evidence is treated as success. Return "no evidence", and repeat a run in the test environment.', 'A check that nothing has tested proves nothing.', 'Make a repeated run part of each release.', 'all() over an '
          'empty list, which is True.', 'No evidence is not a pass.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'run(project, day, attempt, rows_read, loaded, rejected) holds the history. List runs that lost or invented rows.', 'Read minus loaded minus rejected.', 'SELECT project, day, attempt, rows_read - loaded - rejected AS difference\nFROM run\nWHERE rows_read <> loaded + rejected\nORDER BY project, day, attempt;', 'A positive value means lost rows, a negative one '
          'means extra rows.', 'Compare sums of amounts as well.', 'Checking only that loaded is greater than zero.', 'Every row is loaded or rejected.', '#lab', output='For the lab: campaign 2 2 -80; credit 2 1 5; credit 2 2 5.'),
        Q(7, 'I', 'coding', 'Coding', 'Write the function for the level. agreed is a set, and built maps a feature to True (as agreed) or False.', 'Wrong first, then missing and extra.', "def level(agreed, built):\n    common = agreed & set(built)\n    if not common:\n        return 'irrelevant'\n    if not all(built[f] for f in common):\n        return 'non-conformant'\n    missing, extra = agreed - set(built), set(built) - agreed\n    if missing:\n        return 'consistent' if extra else 'compliant'\n    return 'conformant' if extra else 'fully conformant'",
          'The order of the questions gives the six results.', 'A lookup table with (missing, extra) as the key.', 'Testing for extras before testing for wrong features.', 'Wrong, then missing, then extra.', '#lab', output="level({'a', 'b'}, {'a': True, 'x': True}) returns 'consistent'."),
        Q(8, 'I', 'claims', 'Scenario', 'A team reported one open point, and the measurement finds two. How do you talk to them?', 'Help, not blame.', 'Show the evidence before anyone else sees it, look for the cause together, and agree on a date or an exception. They reported honestly what they knew.', 'People hide problems if finding them is punished.', 'Give teams the '
          'check to run themselves.', 'Presenting it first in the board.', 'Evidence goes to the team first.', '#concepts'),
        Q(9, 'A', 'few', 'Architecture design', 'Choose five features for every data pipeline contract, and give a test for each.', 'What do others depend on?', 'For example: owner stated (setting present), rerun safe (same rows after two attempts), totals reconcile (read equals loaded plus rejected), on time (share of days before the deadline), and retention (oldest record compared '
          'with the rule).', 'Each can run every night without people.', 'Add lineage or encryption where needed.', 'Features such as "good quality".', 'Few, shared, testable.', '#lab'),
        Q(10, 'A', 'golive', 'Scenario', 'A critical project is non-conformant, has a valid exception, and wants to go live. What do you check?', 'Is the risk really accepted?', 'What can go wrong until the end date and how it would be noticed, who accepted the risk and whether they have the authority, what has been done to close the point, and the way back. Then it may go live, and stays '
          'visible as non-conformant.', 'An exception is a risk with an owner.', 'Limited use until the point is closed.', 'Letting the exception turn the status green.', 'Allowed is not the same as conformant.', '#diagrams'),
        Q(11, 'A', 'rule', 'Scenario', 'Of 130 exceptions, 51 concern one rule. What do you do?', 'Look at the rule.', 'Group the reasons. If the rule does not fit common cases, change it or add an approved variant. If it is right but hard to follow, provide a solution. Then close the exceptions that are no longer needed.', 'Many exceptions are information about the rule.', 'Try '
          'the new rule with five of the projects.', 'Being stricter with exceptions.', 'Fix the rule before the projects.', '#scenarios'),
        Q(12, 'A', 'board', 'Configuration', 'Which decisions belong to an Architecture Board, and which do not?', 'Shared or local?', 'Belong: shared rules and identifiers, conflicts between domains, exceptions with a risk for others, and large commitments that are hard to reverse. Do not: naming within a team, approved technology used as intended, and anything an automatic check '
          'can decide.', 'The time of a board is scarce.', 'Decide by written advice, with a meeting only for conflicts.', 'Sending every design to the board.', 'Shared, risky or hard to reverse.', '#concepts'),
        Q(13, 'X', 'stop', 'Open-ended', 'Should a compliance check stop a release automatically?', 'Which error is worse?', 'For features where an error harms others and the check is reliable, yes, with a quick route for emergencies that is recorded. For new or uncertain checks, first report only, measure false alarms, and then decide. Publish which checks stop and which only '
          'inform.', 'A check that is often wrong will be switched off by everyone.', 'Stop only the publishing of data, not the release.', 'Stopping on everything from day one.', 'Reliable and important checks may stop.', '#decision'),
        Q(14, 'X', 'audit', 'Architecture design', 'An auditor asks you to prove that all critical pipelines followed the rules during the last year. What must you have built beforehand?', 'Evidence over time.', 'A list of critical pipelines with owners, the rules with their versions and dates, stored results of nightly checks, exceptions with approvals, and proof that the checks '
          'themselves were tested. Records must not be changeable without a trace.', 'You cannot create last year\'s evidence today.', 'Sampled manual evidence for rules that cannot be automated.', 'Relying on a yearly statement.', 'Evidence is collected daily or not at all.', '#concepts'),
        Q(15, 'X', 'federated', 'Architecture design', 'A group has 12 countries with their own laws. How do you design governance?', 'Central minimum, local additions.', 'A small set of shared rules and checks for everybody, local rules that may be stricter, a local board for local matters, and a group board for conflicts and shared identifiers. Same evidence format '
          'everywhere, so that results can be compared. Rules are layered as in the continuum chapter.', 'Decisions are best where the knowledge is.', 'Start with three countries.', 'One central board for everything.', 'Central minimum, local decisions, shared evidence.', '#concepts'),
    ],
    'mistakes': [
        M('Questionnaires as evidence', 'They are easy to send.', 'Everyone passes and audits fail.', 'Measure from runs and settings.', 'Questions that only people can answer.'),
        M('Exceptions without an end', 'The release is urgent.', 'Old exceptions without owners.', 'A date that a check reads.', 'None. If it is permanent, change the rule.'),
        M('Missing evidence counted as a pass', 'The check found nothing wrong.', 'Green status, never tested.', 'Report "no evidence".', 'None.'),
        M('Duties for one side only', 'Architects write the contract.', 'Teams go round it.', 'Two columns and two reports.', 'Legal duties that only one side has.')],
    'decision': {'intro': 'What should happen with an open point?', 'rows': [
        ('Harms others, and the check is reliable', 'Stop the release', 'Agreed in advance.'),
        ('Real, but can be lived with for a time', 'Exception with an end date', 'It stays visible.'),
        ('No evidence yet', 'Create the evidence', 'Repeat a run, test a restore.'),
        ('Same point in many projects', 'Review the rule', 'Perhaps it does not fit.'),
        ('Extra feature nobody agreed', 'Add it to the agreement or remove it', 'Otherwise nobody looks after it.')]},
    'assessment': {
        'quiz': [
            Z('Levels', 'Agreed features are partly not built, the rest is as agreed, and nothing extra was built. The level is:', ['Compliant', 'Conformant', 'Consistent', 'Irrelevant'], 'What exists follows the agreement, but it is not complete.'),
            Z('Rerun', 'How did the lab notice that the campaign project is not rerun safe?', ['The second attempt loaded twice as many rows', 'The team reported it', 'It ran late', 'It had no owner'], '80 rows, then 160.'),
            Z('Exception', 'Why was the credit project stopped on day 45?', ['One exception had ended', 'A new rule was added', 'It lost its owner', 'Lineage was missing'], 'Totals reconcile was excepted until day 30.'),
            Z('Visible', 'What does a valid exception do to the level?', ['Nothing, the project stays non-conformant', 'It becomes compliant', 'It becomes irrelevant', 'It is hidden from the report'], 'Permission does not change the facts.'),
            Z('Evidence', 'A check has no data to test. It should report:', ['No evidence', 'Passed', 'Nothing', 'An error in the project'], 'Then create the evidence.'),
            Z('Rules', 'Many exceptions to one rule suggest that you should first:', ['Review the rule', 'Punish the projects', 'Add more rules', 'Stop counting'], 'The rule may not fit.')],
        'assignment': '<p>Write an architecture contract for a pipeline you know or for one from this course: at least five features with tests, and duties for both sides. Measure it from real or generated run history that includes one hidden fault. Report the level, the open points and one exception with reason, risk, owner '
                      'and end. Then say which of your checks should stop a release, and why.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: two-sided contract 2, tests that find the fault 4, correct level and open points 2, exception and stopping rule 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Rights, rules, evidence, consequences.', 'Features, not intentions.', 'Wrong, missing, extra: six levels.', 'Exceptions end by themselves.', 'No evidence is not a pass.'],
        'terms': [('Architecture contract', 'Agreed features and how they are judged.'), ('Compliant', 'Not complete, but as agreed so far.'), ('Conformant', 'All as agreed, and something extra.'), ('Non-conformant', 'Something is built differently.'), ('Dispensation', 'An exception for a limited time.')],
        'configs': [('Features per contract', 'about five', 'Checked every night'), ('Exception', 'reason, owner, risk, plan, end', 'Warning 30 days before the end'), ('Board', 'shared, risky, hard to reverse', 'Everything else is decided elsewhere')],
        'practices': ['Show findings to the team first.', 'Count exceptions per rule.', 'Test the checks themselves.'],
        'talking': ['The form measured what people believed.', 'Fifty-one exceptions to one rule: we had the wrong rule.', 'The teams kept the contract when we did.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Architecture governance, contracts, Architecture Board and compliance levels. Free registration may be required.'},
        {'title': 'Principles for effective risk data aggregation and risk reporting (BCBS 239)', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'What banking supervisors expect of governance for risk data.'},
        {'title': 'The TOGAF Leader\'s Guide to Establishing and Evolving an EA Capability', 'url': 'https://publications.opengroup.org/g184', 'version': 'G184', 'note': 'Setting up governance as part of the architecture function.'}],
}
