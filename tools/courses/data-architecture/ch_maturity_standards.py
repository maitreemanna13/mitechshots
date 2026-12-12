"""Chapter: architecture maturity and standards (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/standards_check. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'maturity-standards',
    'title': 'Architecture Maturity and Standards',
    'description': 'Choose a few standards worth enforcing, check them automatically, use a ratchet for old problems, and measure '
                   'maturity by evidence.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 40,
    'prerequisites': ['Architecture Principles and Capability Mapping (this module).'],
    'objectives': [
        'Choose standards by the problems they prevent.',
        'Write a standard that a machine can check.',
        'Introduce it in an old estate with a baseline and a ratchet.',
        'Assess maturity by what teams can prove.',
        'Use a maturity model without chasing a score.',
    ],
    'why': '<p>Standards tend to fail in one of two ways. They are a PDF that nobody opens, or they are switched on for everything in one night and block every team. '
           'Maturity models fail in a third way: the score goes up and nothing else does.</p>'
           '<p>In the lab you check four tables against five rules and find six old problems. You do not stop the company to fix them. You record them as a baseline and block only '
           'new ones. By June three are fixed, three remain, and one new table is stopped before it can add two more.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Platform Engineer', 'Data Governance Lead'],
    'outcomes': ['A standards check for table definitions.', 'A ratchet that lets an old estate improve safely.', 'An evidence-based view of maturity.'],
    'concepts': {
        'simple': ul(
            '<strong>Standard</strong>: an agreed, checkable way of doing something.',
            '<strong>Baseline</strong>: the list of known breaches on the day the standard starts.',
            '<strong>Ratchet</strong>: the baseline may shrink but never grow.',
            '<strong>Maturity</strong>: how consistently an organisation does something well.',
            '<strong>Maturity model</strong>: a set of levels used to compare and plan.'),
        'intermediate': '''
<p><strong>Each rule needs a reason.</strong> "Money is a whole number of pence, named <code>_pence</code>" exists because decimals stored as floating point drift, and because
someone once added pounds to pence. If you cannot name the problem, drop the rule. Teams accept ten rules with reasons more easily than fifty
without.</p>
<p><strong>A baseline makes the start possible.</strong> January has six problems in three of four tables. Blocking all of them would stop daily work. The baseline
records them, and from then on only new problems block.</p>
<p><strong>Fixed means fixed for good.</strong> By June, three problems have left the list. If one returned, it would count as new and be blocked. That is the ratchet, and it is the
difference between a target and a trend.</p>''',
        'advanced': '''
<p><strong>Give each problem a stable identity.</strong> The lab identifies a problem by rule, table and column. Renaming a table makes its old problems look new, which is usually what you
want: that is a good moment to fix them. Counting problems only would let a team fix one and add another unnoticed.</p>
<p><strong>Watch two numbers.</strong> Compliance rose from 1 of 4 tables to 3 of 5. "Still open" shows what remains: one table with three problems. The table nobody
wants to touch deserves a decision of its own: fix, replace or accept.</p>
<p><strong>Maturity from evidence.</strong> The lab asks how many of six teams can prove a practice. Code review is standard. Seeing cost for each dataset is isolated: one team does it. This
view leads straight to action: ask that team to help the second one.</p>''',
        'architect': '''
<p><strong>A maturity model is a mirror.</strong> Public models such as DCAM from the EDM Council, or the CMMI family, offer a shared vocabulary and a list of things you might forget. Use them to find gaps. Do not promise
the board "level 4 by December". A level is a side effect of solving problems.</p>
<p><strong>Different areas need different levels.</strong> Regulatory reporting may need strong, documented control. An experiment does not. One target level for everything wastes effort in one place and leaves
risk in another.</p>
<p><strong>Choose outside standards before inventing your own.</strong> Dates in ISO 8601, currencies in ISO 4217, countries in ISO 3166, Avro or Parquet for files, OpenLineage for lineage events. Each one is documentation that you do not have to write.</p>
<p><strong>Standards have a life cycle.</strong> Propose, try with two teams, adopt, review, retire. A rule with many approved exceptions is asking to be changed.</p>''',
    },
    'diagrams': [
        {'id': 'ratchet', 'title': 'The ratchet at work',
         'caption': 'From the lab. Old problems can only leave the baseline. New ones are stopped.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ra-t ra-d" class="dg">
<title id="ra-t">Baseline in January and check in June</title>
<desc id="ra-d">January baseline has 6 problems. In June 3 are fixed and leave for good, 3 are still open and allowed, and 2 new problems in silver_refunds are blocked.</desc>
<rect class="dg-box" x="10" y="60" width="170" height="70" rx="4"/><rect class="dg-acc" x="260" y="10" width="200" height="50" rx="4"/><rect class="dg-box" x="260" y="70" width="200" height="50" rx="4"/><rect class="dg-warn" x="260" y="130" width="200" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="86">January baseline</text><text x="272" y="31">3 fixed</text><text x="272" y="91">3 still open</text><text x="272" y="151">2 new</text></g>
<g class="dg-mut"><text x="22" y="108">6 problems</text><text x="272" y="50">leave for good</text><text x="272" y="110">known, allowed</text><text x="272" y="170">silver_refunds</text><text x="480" y="40">cannot return</text><text x="480" y="100">fix when touched</text><text x="480" y="160">merge blocked</text></g>
<g class="dg-line"><line x1="180" y1="85" x2="260" y2="35"/><line x1="180" y1="95" x2="260" y2="95"/></g></svg>'''},
        {'id': 'maturity', 'title': 'Maturity as the share of teams with proof',
         'caption': 'From the lab. The gap shows where one team could help the others.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Five practices across six teams</title>
<desc id="mt-d">Code review: six of six teams, standard. Tests on every change: five, common. Standards check: four, common. Recovery rehearsed: two, emerging. Cost per dataset: one, isolated.</desc>
<g class="dg-txt"><text x="10" y="31">code review</text><text x="10" y="71">tests on every change</text><text x="10" y="111">standards check</text><text x="10" y="151">recovery rehearsed</text><text x="10" y="191">cost per dataset</text></g>
<g class="dg-acc"><rect x="200" y="14" width="300" height="26" rx="2"/><rect x="200" y="54" width="250" height="26" rx="2"/><rect x="200" y="94" width="200" height="26" rx="2"/></g><g class="dg-warn"><rect x="200" y="134" width="100" height="26" rx="2"/><rect x="200" y="174" width="50" height="26" rx="2"/></g>
<g class="dg-mut"><text x="512" y="31">6, standard</text><text x="462" y="71">5, common</text><text x="412" y="111">4, common</text><text x="312" y="151">2, emerging</text><text x="262" y="191">1, isolated</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check table definitions against standards, block only new problems, and read maturity from evidence.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> the five <code>RULES</code> in <code>standards.py</code> and write the problem each one prevents.',
            '<strong>Find the January problems</strong> by eye, then run <code>python standards_lab.py</code>.',
            '<strong>Explain June</strong>: why may <code>CustomerMaster</code> be merged and <code>silver_refunds</code> not?',
            '<strong>Fix</strong> <code>silver_refunds</code> until nothing blocks it.',
            '<strong>Bring back</strong> an old problem in <code>silver_claims</code>, with a baseline taken after June. What does the ratchet say?',
            '<strong>Add a sixth rule</strong> from a problem you have met, with a test. How many old breaches does it find?',
        ],
        'code': [
            tested('standards.py: rules, ratchet and maturity', 'standards_check/standards.py'),
            tested('standards_lab.py', 'standards_check/standards_lab.py', 'standards_check/standards_lab'),
            tested('test_standards.py', 'standards_check/test_standards.py'),
        ],
        'verify': ul('The January baseline has six problems.', 'June: two blocked, three still open, three fixed.', 'Compliant tables go from 1 of 4 to 3 of 5.', 'One of six teams can show cost for each dataset.'),
        'extend': ul('Store the baseline in a file, and let the script rewrite it only when it becomes smaller.', 'Read the table definitions from your own database.'),
    },
    'scenarios': [
        {'id': 'sc-bigbang-lint', 'title': 'The night every pipeline failed', 'industry': 'Media', 'kind': 'Roll-out', 'context': 'A governance team switched on 46 rules for all repositories.', 'architecture': 'About 300 pipelines in 20 repositories.', 'volume': 'Illustrative.',
         'problem': 'No team could merge the next morning.', 'symptoms': ul('Over 4,000 reported problems.', 'A shared chat channel full of ways to skip the check.'), 'impact': 'The check was removed within two days.', 'investigation': ol('Grouped the problems by rule.', 'Found that eight rules prevented nearly all past incidents.'),
         'root_cause': 'Old and new problems were treated the same, and most rules had no reason attached.', 'mitigation': 'Turned the check into a report.',
         'solution': 'Eight rules with reasons, a baseline for old problems, and blocking for new ones only.', 'steps': ol('Choose rules by past incidents.', 'Record the baseline.', 'Block new problems.', 'Celebrate fixed ones.'),
         'code': tested('Rules and the ratchet', 'standards_check/standards.py'), 'alternatives': ul('Warnings for a month, then blocking.'), 'tradeoffs': 'Old problems may stay for a long time.', 'validation': 'Run the check on last month\'s merges before you switch it on.', 'monitoring': 'Size of the baseline, and how often the check is skipped.',
         'interview': '"I stopped the problem from growing before I tried to shrink it."'},
        {'id': 'sc-level-four', 'title': 'Level 4 on paper', 'industry': 'Banking', 'kind': 'Maturity', 'context': 'A bonus depended on reaching level 4 in a maturity model.', 'architecture': 'Many warehouses and a new platform.', 'volume': 'Illustrative.',
         'problem': 'The level was reached, and incidents did not fall.', 'symptoms': ul('Policies existed for everything.', 'Teams did not know them.'), 'impact': 'A year of effort with little result.', 'investigation': ol('Asked six teams to show evidence for five practices.'),
         'root_cause': 'The assessment counted documents, so documents were produced.', 'mitigation': 'Stopped publishing the level.', 'solution': 'Three outcomes are tracked: incidents reaching users, time to deliver a source, and share of datasets with an owner. The model is now a checklist.',
         'steps': ol('Choose outcomes.', 'Record the baseline.', 'Assess practices by proof.', 'Plan two improvements a quarter.'), 'code': snippet('Ask for proof, not policy', '''practice                       proof we accept
recovery rehearsed             date and log of the last restore
tests on every change          last 20 merges with test results
standards check                the check is required in the repository settings
cost visible per dataset       this month's report''', 'text'),
         'alternatives': ul('An outside assessment every second year.'), 'tradeoffs': 'It is harder to compare with other companies.', 'validation': 'Outcomes move in the same direction as the practices.', 'monitoring': 'The three outcomes, each month.',
         'interview': '"What we measured was paper, so paper is what we got."'},
        {'id': 'sc-invented', 'title': 'A home-made country code', 'industry': 'Travel', 'kind': 'External standards', 'context': 'Each system had its own country list.', 'architecture': 'Five sources joined in silver.', 'volume': 'Illustrative.', 'problem': 'Bookings were lost in a join.', 'symptoms': ul('UK, GB and GBR for the same country.'),
         'impact': 'Understated revenue for one market.', 'investigation': ol('Listed distinct codes by source.', 'Counted rows that did not match.'), 'root_cause': 'An internal list had been invented although an international standard exists.', 'mitigation': 'A mapping table.',
         'solution': 'ISO 3166-1 alpha-2 codes in silver, one mapping per source, and a test for unknown codes.', 'steps': ol('Adopt the standard.', 'Map each source.', 'Quarantine unknown codes.'),
         'code': snippet('Find codes without a mapping', '''SELECT b.source, b.country_code, count(*) AS bookings
FROM bronze_bookings b LEFT JOIN country_map m USING (source, country_code)
WHERE m.iso_alpha2 IS NULL GROUP BY b.source, b.country_code ORDER BY bookings DESC;'''),
         'alternatives': ul('Alpha-3 codes, if partners use them.'), 'tradeoffs': 'The mapping needs an owner, since countries and codes change.', 'validation': 'Every booking has a valid code.', 'monitoring': 'New unknown codes.', 'interview': '"The best standard is one that somebody else maintains."'},
    ],
    'questions': [
        Q(1, 'E', 'standard', 'Conceptual', 'What makes a good standard?', 'Reason and check.', 'It prevents a known problem, it can be checked, and following it is easy.', 'Other rules are ignored or resented.', 'An example helps more than a long text.', 'Writing rules for taste.', 'A reason, a check, an easy path.'),
        Q(2, 'E', 'ratchet', 'Multiple choice', 'With a ratchet, which of these blocks a change?', 'New or old?', 'A problem that is not in the baseline.', 'Known problems are allowed until fixed.', 'None needed.', 'Blocking on all problems from the first day.', 'New problems block, old ones shrink.', '#diagrams', options=['Any problem in any table', 'Only problems in old tables', 'A problem in the baseline', 'A problem that is not in the baseline'], answer=3),
        Q(3, 'E', 'money', 'Conceptual', 'Why store money as a whole number of pence, or as a decimal type, and not as floating point?', 'Try 0.1 + 0.2.', 'Floating point cannot represent most decimal fractions exactly, so sums drift. Whole pence and decimal types are exact.', 'Totals must match the ledger.', 'DECIMAL with a fixed scale.', 'Rounding at the end to hide it.', 'Exact types for money.', '#lab'),
        Q(4, 'E', 'maturity', 'Conceptual', 'What is a maturity model good for?', 'Mirror or medal?', 'Finding gaps, giving people shared words and planning the next steps.', 'It is a checklist made from other people\'s experience.', 'Simple outcome measures may be enough.', 'Using the level as a goal.', 'A mirror, not a medal.', '#concepts'),
        Q(5, 'I', 'identity', 'Scenario', 'Why should a ratchet compare individual problems and not only their number?', 'Fix one, add one.', 'With a count, a team can fix one problem and add another, and nobody notices. Identities show that a new one appeared.', 'Equal totals can hide changes.', 'A count per rule as a rough start.', 'Counting only.', 'Compare sets, not sizes.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Given two sets of problems, baseline and now, return what blocks, what is still open and what is fixed.', 'Three set operations.', 'def ratchet(baseline, now):\n    return sorted(now - baseline), sorted(now & baseline), sorted(baseline - now)', 'Differences give new and fixed, the intersection gives open.', 'SQL with EXCEPT and INTERSECT.',
          'Updating the baseline with new problems.', 'now - base, both, base - now.', '#lab', output="ratchet({'a', 'b'}, {'b', 'c'}) returns (['c'], ['b'], ['a'])."),
        Q(7, 'I', 'choose', 'Scenario', 'You have 46 candidate rules. How do you choose the first eight?', 'Past pain.', 'Match them with past incidents and keep those that would have prevented the most harm and can be checked cheaply.', 'A few useful rules earn trust for later ones.', 'Ask each team for its top three.', 'Starting with naming because it is easy.', 'Choose by incidents prevented.', '#scenarios'),
        Q(8, 'I', 'sql', 'SQL', 'information_schema.columns lists table_name, column_name and data_type. Find columns that look like money but are stored as floating point.', 'Name pattern and type.',
          "SELECT table_name, column_name, data_type\nFROM information_schema.columns\nWHERE data_type IN ('real', 'double precision', 'float')\n  AND (column_name LIKE '%amount%' OR column_name LIKE '%price%' OR column_name LIKE '%total%')\nORDER BY table_name, column_name;", 'Names are a hint, so review the result.', 'Tag money columns in the catalogue.',
          'Trusting names alone.', 'Let the catalogue find candidates.', '#lab', output='One row for each suspicious column. For the January tables: silver_claims, amount, real.'),
        Q(9, 'A', 'exceptions', 'Scenario', 'A rule has 35 approved exceptions. What does that tell you?', 'Who is wrong?', 'The rule does not fit many real cases, or the supported way is missing. Change the rule, narrow its scope or build the missing path.', 'Frequent exceptions are evidence.', 'Split it into two rules.', 'Approving the 36th without thought.', 'Many exceptions mean a wrong rule.', '#concepts'),
        Q(10, 'A', 'evidence', 'Scenario', 'A team says that it rehearses recovery. What proof do you ask for?', 'Date and result.', 'The date of the last rehearsal, what was restored, how long it took, and what failed and was fixed.', 'A policy proves an intention only.', 'Watch the next rehearsal.', 'Accepting a document.', 'Ask for the last time it was done.', '#scenarios'),
        Q(11, 'A', 'targets', 'Scenario', 'Should all domains reach the same maturity level?', 'What does each one risk?', 'No. Set the level by consequence: high for regulatory and customer-facing data, basic for experiments. Agree a small minimum for all.', 'Equal targets waste effort and hide risk.', 'Two classes of data with clear rules.', 'One number for the whole company.', 'Common minimum, higher '
          'where it matters.', '#concepts'),
        Q(12, 'A', 'stubborn', 'Debugging', 'The baseline shrank quickly from 60 to 12 and has not moved for six months. What do you do?', 'Who owns the rest?', 'Look at the twelve. They are usually in a few tables that nobody owns or dares to change. Decide for each: fix, replace, retire or accept with a date.', 'A ratchet stops growth, and it does not finish the work.', 'Fund one cleaning '
          'sprint.', 'Waiting for the trend to continue.', 'The last ones need decisions, not time.', '#lab'),
        Q(13, 'X', 'rollout', 'Architecture design', 'Plan the introduction of standards in a group of five companies with different platforms.', 'What must be shared?', 'Agree a small common set at the points of exchange: identifiers, dates, currencies, ownership and personal data labels. Leave internal naming to each company. Check at the interfaces, with a baseline for each.', 'Shared standards '
          'matter most where data crosses borders.', 'Full alignment only for a joint platform.', 'One rule book for everything.', 'Standardise the interfaces first.', '#concepts'),
        Q(14, 'X', 'measure', 'Architecture design', 'How would you show a board that standards and maturity work has been worth the money?', 'Outcomes.', 'Record a baseline before starting: incidents that reached users, time to add a source, hours lost to repairs, audit findings. Show the change, what else may have influenced it, and the cost.', 'Compliance rates mean little to them.', 'One before-and-after '
          'story with figures.', 'Reporting the level.', 'Outcomes first, level as background.', '#scenarios'),
        Q(15, 'X', 'retire', 'Open-ended', 'When would you retire a standard?', 'Is the problem still there?', 'When the platform prevents the problem by itself, when an outside standard replaces it, or when it costs more than the problem did. Announce it, remove the check and keep the history.', 'Every rule has a running cost.', 'Merge it into another.', 'Keeping it for consistency.', 'Rules end '
          'when their reason does.', '#concepts'),
    ],
    'mistakes': [
        M('Blocking everything at once', 'It looks decisive.', 'Teams find ways around the check.', 'Baseline first, block new problems.', 'Security rules with immediate danger.'),
        M('Rules without reasons', 'They seem obvious to the author.', 'Endless debates about style.', 'Name the problem each prevents.', 'None.'),
        M('Chasing a level', 'A number is easy to report.', 'Documents grow and incidents stay.', 'Track outcomes, use the model as a checklist.', 'When a regulator asks for a formal level.'),
        M('Inventing codes', 'It is faster than reading a standard.', 'Joins lose rows between systems.', 'Use ISO or industry standards.', 'Really internal concepts.')],
    'decision': {'intro': 'How should this rule be enforced?', 'rows': [
        ('Danger today, such as exposed personal data', 'Block and fix at once', 'Waiting costs more.'),
        ('Useful rule, many old breaches', 'Baseline and ratchet', 'Stops growth without stopping work.'),
        ('New rule, effect uncertain', 'Report only, with two teams', 'Learn before you enforce.'),
        ('Can be built into a template', 'Make it the default', 'Nobody has to remember.'),
        ('A matter of taste', 'Automatic formatting, or leave it', 'Not worth a discussion.')]},
    'assessment': {
        'quiz': [
            Z('Baseline', 'How many problems were in the January baseline?', ['Six', 'Four', 'Two', 'Three'], 'Across three of the four tables.'),
            Z('Ratchet', 'Why was silver_refunds blocked in June?', ['Its problems were not in the baseline', 'It had more problems than CustomerMaster', 'It had no owner', 'It was too large'], 'New problems block.'),
            Z('Standards', 'What should come first when choosing a rule?', ['The problem it prevents', 'Its name', 'The tool that checks it', 'How common it is elsewhere'], 'No problem, no rule.'),
            Z('Maturity', 'One of six teams can show cost for each dataset. A good next step is to:', ['Have that team help a second one', 'Declare the practice standard', 'Drop the practice', 'Write a policy'], 'Spread what already works.'),
            Z('Proof', 'Which is evidence that recovery works?', ['A log of last month\'s test restore', 'A recovery policy', 'A vendor certificate', 'A backup schedule'], 'It shows that it was done.'),
            Z('External', 'Which of these should you not invent yourself?', ['Country codes', 'Your customer segments', 'Your depot names', 'Your product names'], 'ISO 3166 exists.')],
        'assignment': '<p>Choose five standards for tables in a system you can read. Give each a reason and an automatic check. Produce a baseline, fix two problems, introduce one new problem, and show what the ratchet reports. Add a '
                      'half-page on which rule you would retire first, and why.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rules with reasons 3, working check 3, ratchet shown 3, retirement argument 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Every rule prevents a named problem.', 'Baseline, then ratchet.', 'Compare sets, not counts.', 'Maturity is what teams can prove.', 'Use outside standards first.'],
        'terms': [('Baseline', 'Known breaches at the start.'), ('Ratchet', 'May shrink, never grow.'), ('Maturity model', 'Levels for comparison and planning.'), ('DCAM', 'A data management capability model from the EDM Council.'), ('Isolated practice', 'One team only.')],
        'configs': [('Check mode', 'report, then block new', 'Run on past merges first'), ('Problem identity', 'rule, table, column', 'Stable between runs'), ('Review of rules', 'yearly', 'Retire those without a reason')],
        'practices': ['Start with eight rules or fewer.', 'Keep the baseline in the repository.', 'Ask for the last time it was done.'],
        'talking': ['Stop the growth before you shrink it.', 'We measured paper, so we got paper.', 'The best standard is one somebody else maintains.']},
    'references': [
        {'title': 'DCAM: Data Management Capability Assessment Model (EDM Council)', 'url': 'https://edmcouncil.org/frameworks/dcam/', 'version': 'current', 'note': 'A widely used data management capability model.'},
        {'title': 'DAMA Data Management Body of Knowledge', 'url': 'https://dama.org/learning-resources/dama-data-management-body-of-knowledge-dmbok/', 'version': 'current', 'note': 'Standards and maturity assessment in data management.'},
        {'title': 'SQL style guide', 'url': 'https://www.sqlstyle.guide/', 'version': 'current', 'note': 'An example of a published, open style standard.'},
        {'title': 'OpenLineage', 'url': 'https://openlineage.io/docs/', 'version': 'current', 'note': 'An open standard for lineage events.'}],
}
