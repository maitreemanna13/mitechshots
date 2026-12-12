"""Chapter: ADM Preliminary phase and Phase A, Architecture Vision (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/adm_vision. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'adm-preliminary-vision',
    'title': 'ADM in Depth: Preliminary Phase and Phase A, Architecture Vision',
    'description': 'Prepare an architecture function, then turn "modernise our data platform" into a scope, a measured baseline, a '
                   'target and an approved statement of work.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['The TOGAF ADM for Enterprise Data Architecture (this module), and Requirements from Module 5.'],
    'objectives': [
        'Say what the Preliminary phase must settle before any architecture work begins.',
        'Tell a Request for Architecture Work from a Statement of Architecture Work.',
        'Derive scope from dependencies, not from a wish list.',
        'Measure a baseline and find the critical path behind it.',
        'Write a one-page vision that can be approved or refused.',
    ],
    'why': '<p>"Modernise our data platform" is how Northmoor\'s programme was announced. Nobody could refuse it, and nobody could finish it. Without a scope every team adds its own hopes. '
           'Without a baseline success becomes a matter of opinion.</p>'
           '<p>The Preliminary phase and Phase A exist to prevent that. In the lab you take one outcome the finance director cares about, the liquidity report by 07:00, and work out from job dependencies what has to be in scope. '
           'Then you test four ideas against the target. The two most popular ones do not reach it.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Programme Manager', 'Lead Data Engineer'],
    'outcomes': ['A checklist for setting up architecture work.', 'A scope and baseline from run logs.', 'A one-page Statement of Architecture Work.'],
    'concepts': {
        'simple': ul(
            '<strong>Preliminary phase</strong>: prepare. Who does architecture here, with which principles, method, tools and authority?',
            '<strong>Phase A, Architecture Vision</strong>: agree. What problem, for whom, how far, and what will it look like when done?',
            '<strong>Request for Architecture Work</strong>: from the sponsor to the architects. "Please look at this."',
            '<strong>Statement of Architecture Work</strong>: the agreed answer. Scope, approach, plan and acceptance criteria.',
            '<strong>Architecture Vision</strong>: a short picture of the target and its value, in words the sponsor uses.'),
        'intermediate': '''
<p><strong>The Preliminary phase is mostly done once.</strong> It settles which part of the organisation is covered, who governs, how the ADM is tailored, which principles apply, and where architecture documents live. You return to it when the organisation changes, not for every project.</p>
<p><strong>Phase A is done for every cycle.</strong> It confirms the stakeholders and their concerns, the business goals, the scope, the risks and the readiness for change. It ends with an approval. Without that approval, Phases B to D are a hobby.</p>
<p><strong>Scope has several sides.</strong> How much of the enterprise? Which of the four domains? How much detail? Over what period? Northmoor's answer: liquidity reporting in two countries; data and application first; enough detail to plan; twelve months.</p>
<p><strong>Let dependencies draw the line.</strong> In the lab, the liquidity report needs 9 of 14 jobs. Customer data feels related and is popular, but nothing in the report needs it. It goes on the "out of scope" list, where everyone can see it.</p>''',
        'advanced': '''
<p><strong>Measure the baseline before you promise a target.</strong> The report is ready at 08:20. The critical path explains why: the Polish extract, the account load, a manual fix of 70 minutes, the calculation and the report. Only work on that path can make it earlier.</p>
<p><strong>Popular ideas often miss the path.</strong> A faster UK extract saves 35 minutes of work and nothing on the clock, because Poland is slower. A faster calculation gains 35 minutes and still ends at 07:45. Removing the manual fix reaches 07:10. Only together with change capture in Poland does the report
arrive at 06:15.</p>
<p><strong>The manual fix is a business matter.</strong> People correct balances by hand because the two core systems disagree on what "closed" means. No tool removes that. Phases B and C have to: agree the definition, then the data. The vision should say so, since it changes who must take part.</p>
<p><strong>Use a business scenario to find the real need.</strong> TOGAF describes this technique: state the problem, the people and systems involved, and the desired result, until it is specific and measurable. "Late report" becomes "ready by 07:00 on 95% of working days, with no manual correction".</p>''',
        'architect': '''
<p><strong>Tailoring is the Preliminary phase's main product.</strong> Decide which outputs you keep, what you call them, and who approves them. Northmoor keeps six: vision, statement of work, definitions, roadmap, decision records and review notes. Everything else needs a reason.</p>
<p><strong>Check readiness honestly.</strong> Is there a sponsor with a budget? Do the owners of both core systems have time? Has something similar failed before, and why? TOGAF calls this a business transformation readiness assessment. A weak answer belongs in the risk list of the vision.</p>
<p><strong>A vision should be refusable.</strong> It states cost range, benefit, main risk and what will not be done. If the sponsor cannot say no to it, the approval is worth nothing.</p>
<p><strong>Keep Phase A short.</strong> Weeks, not months. Its purpose is to decide whether deeper work is worth paying for. You will know more after Phase C, and you may come back and adjust the vision. The ADM expects that.</p>''',
    },
    'diagrams': [
        {'id': 'path', 'title': 'The critical path to the liquidity report',
         'caption': 'From the lab. Bars show when each job on the path runs. Only these jobs decide the finishing time.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Critical path from 04:00 to 08:20</title>
<desc id="cp-d">Extract PL from 04:00 to 05:35, load accounts to 06:10, manual fix to 07:20, liquidity calculation to 08:05 and report to 08:20. The target line is at 07:00.</desc>
<g class="dg-txt"><text x="10" y="30">extract PL</text><text x="10" y="66">load accounts</text><text x="10" y="102">manual fix</text><text x="10" y="138">calculation</text><text x="10" y="174">report</text></g>
<rect class="dg-acc" x="130" y="14" width="171" height="24" rx="2"/><rect class="dg-acc" x="301" y="50" width="63" height="24" rx="2"/><rect class="dg-warn" x="364" y="86" width="126" height="24" rx="2"/><rect class="dg-acc" x="490" y="122" width="81" height="24" rx="2"/><rect class="dg-acc" x="571" y="158" width="27" height="24" rx="2"/>
<g class="dg-line"><line x1="130" y1="192" x2="620" y2="192"/><line x1="454" y1="8" x2="454" y2="192" stroke-dasharray="4 4"/></g>
<g class="dg-mut"><text x="115" y="210">04:00</text><text x="412" y="210">07:00 target</text><text x="570" y="210">08:20</text><text x="140" y="31">95 min</text><text x="374" y="103">70 min</text></g></svg>'''},
        {'id': 'docs', 'title': 'From request to approval',
         'caption': 'Preliminary work is done once. The rest is repeated for each architecture cycle.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="do-t do-d" class="dg">
<title id="do-t">Documents of the Preliminary phase and Phase A</title>
<desc id="do-d">The Preliminary phase gives principles, tailored method and governance. A sponsor sends a Request for Architecture Work. Phase A produces the Architecture Vision and the Statement of Architecture Work. Approval opens Phases B to D.</desc>
<rect class="dg-box" x="10" y="15" width="140" height="56" rx="4"/><rect class="dg-box" x="10" y="95" width="140" height="56" rx="4"/><rect class="dg-acc" x="205" y="35" width="180" height="96" rx="4"/><rect class="dg-warn" x="430" y="55" width="90" height="56" rx="4"/><rect class="dg-box" x="555" y="55" width="75" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="38">Preliminary</text><text x="20" y="118">request</text><text x="217" y="58">Phase A</text><text x="442" y="88">approval</text><text x="567" y="88">B to D</text></g>
<g class="dg-mut"><text x="20" y="58">rules, method</text><text x="20" y="138">from a sponsor</text><text x="217" y="82">vision</text><text x="217" y="100">statement of work</text><text x="217" y="118">readiness, risks</text></g>
<g class="dg-line"><line x1="150" y1="43" x2="205" y2="65"/><line x1="150" y1="123" x2="205" y2="100"/><line x1="385" y1="83" x2="430" y2="83"/><line x1="520" y1="83" x2="555" y2="83"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Derive scope, baseline and a reachable target for one business outcome.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Draw</strong> the jobs behind <code>liquidity_report</code> from <code>JOBS</code> in <code>scope.py</code>.',
            '<strong>Guess</strong> the critical path, then run <code>python vision_lab.py</code>.',
            '<strong>Explain</strong> why a faster UK extract changes nothing. When would it start to matter?',
            '<strong>Find another route</strong> to 07:00 that keeps 20 minutes of manual checking.',
            '<strong>Complete the draft</strong> statement in section 4 in your own words, including a decision date.',
            '<strong>Write the vision</strong> in five sentences: problem, outcome, scope, main risk, decision needed.',
        ],
        'code': [
            tested('scope.py: scope, critical path and completeness', 'adm_vision/scope.py'),
            tested('vision_lab.py', 'adm_vision/vision_lab.py', 'adm_vision/vision_lab'),
            tested('test_scope.py', 'adm_vision/test_scope.py'),
        ],
        'verify': ul('9 of 14 jobs are in scope.', 'The baseline is 08:20.', 'Only the fourth idea reaches 07:00.', 'The draft lacks a baseline and a decision date, and contradicts itself on customer data.'),
        'extend': ul('Read durations from a month of run logs and report the finishing time on the worst 5% of days.', 'Print the slack of every job that is not on the critical path.'),
    },
    'scenarios': [
        {'id': 'sc-everything', 'title': 'A vision that contained everything', 'industry': 'Banking', 'kind': 'Scope', 'context': 'A programme collected wishes from 11 departments.', 'architecture': 'Two core systems, a warehouse and many workbooks.', 'volume': 'Illustrative.', 'problem': 'The vision had 64 goals, and no sponsor would sign it.', 'symptoms': ul('Every meeting added goals.', 'Nobody asked what would be left out.'),
         'impact': 'Five months without a decision.', 'investigation': ol('Asked the CFO which goal she would pay for this year.', 'Traced that goal through the job dependencies.'), 'root_cause': 'Scope was decided by invitation, not by outcome.', 'mitigation': 'Paused the workshops.', 'solution': 'One outcome, its dependency closure as the scope, and a visible list of what waits.',
         'steps': ol('Choose the outcome with the sponsor.', 'Derive the scope.', 'Publish the waiting list with reasons.', 'Set a decision date.'), 'code': tested('Scope from dependencies', 'adm_vision/scope.py'), 'alternatives': ul('Two outcomes that share most of their dependencies.'), 'tradeoffs': 'Some departments are disappointed early rather than late.',
         'validation': 'Remove any item from the scope: does the outcome fail?', 'monitoring': 'Requests to extend the scope, each with its effect on the date.', 'interview': '"I let the dependency graph decide the scope and the sponsor decide the outcome."'},
        {'id': 'sc-wrong-path', 'title': 'Six months of tuning and no minute gained', 'industry': 'Asset management', 'kind': 'Baseline', 'context': 'A team had made several jobs much faster.', 'architecture': 'Nightly batch with 80 jobs.', 'volume': 'Illustrative.', 'problem': 'The report still arrived at 09:00.', 'symptoms': ul('Each change showed a good result by itself.'),
         'impact': 'The programme lost credibility.', 'investigation': ol('Built the dependency graph from run logs.', 'Marked the critical path.'), 'root_cause': 'All the improved jobs had slack. The path ran through one slow file transfer.', 'mitigation': 'Moved the transfer to start earlier.', 'solution': 'Improvements are chosen from the critical path, and the path is recalculated after each one.',
         'steps': ol('Measure.', 'Find the path.', 'Change one thing on it.', 'Measure again.'), 'code': snippet('Slack: how late may a job finish without harm?', '''slack = latest_allowed_finish - actual_finish
slack 0   on the critical path: improving it helps
slack 55  like the UK extract in the lab: 55 minutes of freedom, no gain''', 'text'),
         'alternatives': ul('Split the report, and send the urgent part first.'), 'tradeoffs': 'The path moves, so the work is never completely finished.', 'validation': 'Predict the new finishing time before each release.', 'monitoring': 'Critical path of the last 30 nights.', 'interview': '"The team was improving jobs. The business was waiting for a path."'},
        {'id': 'sc-noauthority', 'title': 'An architecture board without authority', 'industry': 'Energy', 'kind': 'Preliminary phase', 'context': 'An EA function started with projects on its first day.', 'architecture': 'Five regional platforms.', 'volume': 'Illustrative.', 'problem': 'Regions ignored its decisions.', 'symptoms': ul('"Who gave you the right to decide this?"'), 'impact': 'A shared customer model was rejected after a year.',
         'investigation': ol('Looked for a mandate and found a slide.'), 'root_cause': 'The Preliminary phase had been skipped: no agreed scope, no sponsor, no decision rights.', 'mitigation': 'Limited the team to advice.', 'solution': 'A two-page charter signed by the executive committee: what the team decides, what it advises on, and how to appeal.',
         'steps': ol('List the decisions nobody could make today.', 'Agree who makes each.', 'Have it signed.', 'Review after six months.'), 'code': snippet('A charter in a few lines', '''Covers:     data shared by more than one region
Decides:    shared definitions, keys and interface standards
Advises:    regional platforms
Appeals:    chief operating officer, answer within 10 working days
Principles: nine, listed in the repository
Review:     every six months''', 'text'),
         'alternatives': ul('A federated board, with one architect from each region.'), 'tradeoffs': 'A clear mandate also shows what the team may not do.', 'validation': 'Test it on two open conflicts.', 'monitoring': 'Decisions appealed and overturned.', 'interview': '"The first deliverable was the right to decide, not a diagram."'},
    ],
    'questions': [
        Q(1, 'E', 'preliminary', 'Conceptual', 'What does the Preliminary phase prepare?', 'Before any project.', 'The ability to do architecture: scope of the enterprise, people, governance, principles, the tailored method and the repository.', 'Projects then start with the rules known.', 'Small companies do it in an afternoon.', 'Repeating it for each project.', 'It sets up the function, not a project.'),
        Q(2, 'E', 'documents', 'Multiple choice', 'Which document is the architects\' agreed answer to a sponsor?', 'Request or statement?', 'The Statement of Architecture Work.', 'It defines scope, approach and acceptance, and is approved.', 'None needed.', 'Mixing it up with the Request, which comes from the sponsor.', 'Request in, statement out.', '#diagrams',
          options=['Request for Architecture Work', 'Architecture Repository', 'Technology standards catalogue', 'Statement of Architecture Work'], answer=3),
        Q(3, 'E', 'baseline', 'Conceptual', 'Why measure a baseline in Phase A?', 'Compared with what?', 'So that the target is realistic and the result can be shown later.', 'Without a starting point, improvement is an opinion.', 'A rough figure with its source is enough at first.', 'Promising a target first.', 'No baseline, no proof.', '#lab'),
        Q(4, 'E', 'critical', 'Conceptual', 'What is a critical path?', 'Longest chain.', 'The chain of dependent steps that decides the earliest finishing time. Shortening anything else does not help.', 'Other steps have slack.', 'It changes when durations change.', 'Calling the most important job critical.', 'The chain with no slack.', '#diagrams'),
        Q(5, 'I', 'path', 'Debugging', 'A faster UK extract saves 35 minutes of processing, yet the report is not earlier. Why?', 'Who waits for whom?', 'The account load waits for both extracts, and the Polish one takes 95 minutes. The UK job already had slack.', 'Finishing time depends on the slowest input.', 'Shorten the Polish extract.', 'Adding up time saved across jobs.', 'Time saved '
          'off the path is not time gained.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns the earliest finish of a job. jobs maps a name to (minutes, list of predecessors).', 'Recursion over predecessors.', 'def finish(job, jobs):\n    minutes, after = jobs[job]\n    return minutes + max((finish(a, jobs) for a in after), default=0)', 'A job starts when its slowest predecessor ends.', 'Store results to avoid repeated work in large graphs.', 'Adding up all '
          'predecessors.', 'Own time plus the slowest predecessor.', '#lab', output="finish('load_accounts', JOBS) returns 130, the 95 and 35 minutes of the lab."),
        Q(7, 'I', 'scope', 'Scenario', 'A director wants customer data in scope "because it is important". The outcome does not need it. What do you do?', 'Outcome first.', 'Show that the outcome can be reached without it, and what adding it would do to the date. Put it on the visible waiting list, and offer it as the outcome of a later cycle.', 'Importance and dependency are different things.', 'Let the sponsor trade it '
          'against the date.', 'Adding it to keep the peace.', 'In scope means needed for this outcome.', '#scenarios'),
        Q(8, 'I', 'sides', 'Conceptual', 'Name the four sides of scope that Phase A should fix.', 'Width, domains, depth, time.', 'How much of the enterprise, which architecture domains, how much detail, and over what period.', 'Leaving one open lets the work grow there.', 'None needed.', 'Listing only systems.', 'Width, domains, depth, time.', '#concepts'),
        Q(9, 'A', 'readiness', 'Scenario', 'The sponsor is convinced, but the owner of the Polish core system has no capacity this year. What belongs in the vision?', 'Readiness.', 'The risk, its effect on the target (without Poland the best result is 07:10), options such as an external team or a later date, and the decision needed from the sponsor.', 'A vision without '
          'a key party\'s capacity is a wish.', 'A first step that needs only the UK side.', 'Mentioning it after approval.', 'State the weak point before it is found.', '#concepts'),
        Q(10, 'A', 'scenario', 'Scenario', 'Turn "reports are too late" into a business scenario with a measurable result.', 'Who, what, when, how good?', 'For example: treasury must decide on funding at 07:30. Today the report is ready at 08:20 after a 70-minute manual fix. Desired: ready by 07:00 on 95% of working days, with no manual correction.', 'It names people, '
          'the decision, the current state and a measure.', 'Include what happens if nothing changes.', 'Describing a technical solution.', 'Decision, today, desired, measured.', '#concepts'),
        Q(11, 'A', 'tailor', 'Configuration', 'Which ADM outputs would you keep for a 12-person programme, and where would they live?', 'What will be used?', 'A one-page vision and statement of work, a data definition set, a roadmap, decision records and review notes, all in the programme\'s repository and linked from one page.', 'Each must be read by somebody who decides or builds.', 'Keep '
          'the official names in brackets for auditors.', 'Producing every possible output.', 'Keep what somebody uses.', '#concepts'),
        Q(12, 'A', 'sql', 'SQL', 'Table run_log(day, job, finished_min) holds finishing times in minutes after midnight. Give the share of days on which liquidity_report was ready by 07:00.', 'Average of a condition.', "SELECT round(avg(CASE WHEN finished_min <= 420 THEN 1.0 ELSE 0 END), 3) AS share_on_time\nFROM run_log\nWHERE job = 'liquidity_report';", 'The '
          'average of ones and zeros is the share.', 'Add the number of days, and count days with no run as late.', 'Reporting the average finishing time, which hides bad days.', 'Measure how often, not the average.', '#lab', output='One value between 0 and 1. Days with no row are missing from it, so check the number of days too.'),
        Q(13, 'X', 'refuse', 'Open-ended', 'A sponsor approves your vision in two minutes without a question. Should you be pleased?', 'Was anything decided?', 'Not yet. Check that they saw cost, what is left out and the main risk. Ask them to repeat what they approved and what they expect by when.', 'Quick approval often means that the hard part was not visible.', 'Ask what would make them stop the work.', 'Starting '
          'at once.', 'An approval is worth what the sponsor understood.', '#concepts'),
        Q(14, 'X', 'return', 'Scenario', 'In Phase C you discover that the manual fix hides a legal dispute about account status. What happens to the vision?', 'Iteration.', 'Return to Phase A: adjust scope, stakeholders (legal), risk and date, and have the change approved. The ADM is iterative, and the statement of work should say how changes are handled.', 'The assumptions behind the '
          'approval have changed.', 'Split the outcome, and deliver the undisputed part.', 'Carrying on quietly.', 'New facts go back to the sponsor.', '#concepts'),
        Q(15, 'X', 'multi', 'Architecture design', 'Northmoor has three candidate outcomes for its first cycle. How do you choose between them using evidence from this lab?', 'Value, scope, shared parts.', 'For each, calculate the dependency closure, the gap between baseline and target, the parties needed and their readiness, and what it leaves for the next outcome. Choose high value with a small closure '
          'that the others can reuse.', 'The first cycle should teach and leave useful parts behind.', 'Choose the outcome with a legal date.', 'Choosing the largest benefit only.', 'Value, size, readiness, reuse.', '#decision'),
    ],
    'mistakes': [
        M('A vision with no limits', 'Nobody is disappointed.', 'Nobody signs, or everybody expects something else.', 'A visible list of what is out.', 'None.'),
        M('Improving what is slow, not what is critical', 'Slow jobs are easy to find.', 'No earlier result.', 'Work on the critical path.', 'When the aim is cost and not time.'),
        M('Skipping the Preliminary phase', 'Projects are urgent.', 'Decisions are ignored.', 'A short, signed charter.', 'A single team that decides for itself.'),
        M('A long Phase A', 'More detail feels safer.', 'Months without a decision.', 'Enough to decide whether to continue.', 'None.')],
    'decision': {'intro': 'What does the situation need?', 'rows': [
        ('No agreed right to decide', 'Preliminary phase: a charter', 'Otherwise decisions do not hold.'),
        ('A vague wish from a leader', 'Business scenario', 'Makes the need measurable.'),
        ('Many goals, one budget', 'Phase A with one outcome', 'Dependencies set the scope.'),
        ('A clear, small, local change', 'No ADM cycle, a decision record', 'The method would cost more.'),
        ('Facts changed after approval', 'Back to Phase A', 'The sponsor decides again.')]},
    'assessment': {
        'quiz': [
            Z('Phases', 'How often is the Preliminary phase normally done in full?', ['Once, then when the organisation changes', 'For each project', 'Every month', 'After Phase H'], 'It prepares the function.'),
            Z('Scope', 'In the lab, why is load_customers out of scope?', ['The report does not depend on it', 'It is too slow', 'It fails often', 'It is unimportant to the bank'], 'Scope follows dependencies.'),
            Z('Path', 'Which job is NOT on the critical path?', ['extract_uk', 'extract_pl', 'manual_fix', 'liquidity_calc'], 'It finishes 55 minutes before the Polish extract.'),
            Z('Target', 'Which change alone moved the report furthest?', ['Removing the manual fix', 'A faster calculation', 'A faster UK extract', 'None changed it'], 'It moved to 07:10.'),
            Z('Documents', 'The Request for Architecture Work comes from:', ['The sponsoring organisation', 'The delivery team', 'The vendor', 'The Architecture Board only'], 'It starts the cycle.'),
            Z('Approval', 'What ends Phase A?', ['An approved Statement of Architecture Work', 'A finished target architecture', 'A signed vendor contract', 'A complete data model'], 'Then Phases B to D may begin.')],
        'assignment': '<p>Choose one late or unreliable output from a batch you know, or extend the lab. Derive its scope from dependencies, measure or estimate the baseline, show the critical path, and test three ideas against a target. Then write a one-page Statement of Architecture Work '
                      'with scope, exclusions, measure, main risk and the decision you need.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: scope and exclusions 3, baseline and path 3, tested ideas 2, page a sponsor could refuse 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Preliminary: the right and the rules to decide.', 'Phase A: outcome, scope, baseline, approval.', 'Dependencies set the scope.', 'Only the critical path moves the clock.', 'A vision must be refusable.'],
        'terms': [('Request for Architecture Work', 'The sponsor asks.'), ('Statement of Architecture Work', 'The agreed plan.'), ('Architecture Vision', 'The target and its value in brief.'), ('Critical path', 'The chain with no slack.'), ('Business scenario', 'A technique for finding the real need.')],
        'configs': [('Phase A length', 'weeks', 'Enough for a decision'), ('Statement fields', 'sponsor, problem, scope, exclusions, measure, baseline, target, date', 'Northmoor\'s template'), ('Target', 'a time and a share of days', '07:00 on 95% of working days')],
        'practices': ['Publish what is out of scope.', 'Predict the effect before each change.', 'Return to the sponsor when facts change.'],
        'talking': ['Time saved off the path is not time gained.', 'The first deliverable was the right to decide.', 'If they cannot refuse it, it is not approved.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Preliminary phase, Phase A and their inputs and outputs. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Business Scenarios', 'url': 'https://publications.opengroup.org/g176', 'version': 'G176', 'note': 'The technique for describing a business need.'},
        {'title': 'The TOGAF Leader\'s Guide to Establishing and Evolving an EA Capability', 'url': 'https://publications.opengroup.org/g184', 'version': 'G184', 'note': 'Setting up the architecture function.'}],
}
