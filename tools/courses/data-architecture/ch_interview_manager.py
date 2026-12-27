"""Chapter: Interviews for data engineering managers (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/interview_manager (Python standard library).
Stories and ratings are fictional examples.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'interview-manager',
    'title': 'Interviews: Data Engineering Manager',
    'description': 'Prepare for engineering manager loops: the competencies, a story bank that covers them, '
                   'structured answers and the technical depth managers still need.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Module 19 leadership chapters.', 'Experience leading people or a team.'],
    'objectives': [
        'Name the competencies data engineering manager loops assess.',
        'Build a story bank and rate each story against the competencies.',
        'Assign stories to questions without overusing any, and find the gaps.',
        'Answer people, delivery and stakeholder questions with structure and evidence.',
        'Keep enough technical depth for the architecture and execution rounds.',
    ],
    'why': '<p>Manager interviews are mostly about people and results: hiring, performance, conflict, delivery, stakeholders, prioritisation, change and budget, plus enough technical judgement to lead engineers. Most of the loop is behavioural, so preparation is a bank of real stories told with structure, not answers made up on the day.</p>'
           '<p>The lab rates eight fictional stories against twelve competencies. Picking the best story for every question uses the cloud-cost story three times; an interviewer panel notices. Capping each story at two uses keeps the same total strength (32) because another story covers technical decisions equally well. Both plans expose one real gap: no story about inclusion. Adding two new stories closes every gap and raises the total to 36.</p>',
    'roles': ['Data Engineering Manager', 'Senior Engineering Manager', 'Head of Data Engineering', 'Lead moving into management'],
    'outcomes': ['A rated story bank.', 'A loop plan with no gaps.', 'Structured answers to common manager questions.'],
    'concepts': {
        'simple': ul(
            '<strong>Competency</strong>: a skill the loop assesses, such as hiring, handling conflict or managing a budget.',
            '<strong>Story bank</strong>: a list of real situations from your work, each able to show several competencies.',
            '<strong>STAR</strong>: situation, task, action, result; a simple shape for behavioural answers.',
            '<strong>Reuse</strong>: telling the same story to several interviewers; once is fine, three times looks thin.',
            '<strong>Gap</strong>: a competency with no strong story; prepare one from real experience before the loop.'),
        'intermediate': '''
<p><strong>The usual loop.</strong> A hiring manager conversation; two or three behavioural rounds (people, delivery, stakeholders); an execution or project round; a technical or architecture round; sometimes a round with a peer manager or a skip-level leader.</p>
<p><strong>Rate stories honestly.</strong> A story shows a competency strongly (3) only when you made the decisions and can describe what you did, what happened and what you learned. Many stories cover two or three competencies.</p>
<p><strong>Spread stories.</strong> Plan which story answers which competency, using each at most twice. In the lab, spreading cost nothing; often it costs a little strength and is still worth it.</p>''',
        'advanced': '''
<p><strong>Performance and conflict questions.</strong> Show that you acted early, set clear expectations, gave support, documented, and made a decision when things did not improve. Show respect for the person throughout. Interviewers look for both care and backbone.</p>
<p><strong>Delivery and failure.</strong> The missed-deadline story is strong because it shows what you learned and changed in the system: earlier risk reporting, scope negotiation, a dependency map. Blame-free, but with ownership.</p>
<p><strong>Technical depth.</strong> Managers must judge designs, estimates and trade-offs, ask good questions, and spot risk. Expect a system design or architecture review round; you will not be asked to code fast, but you will be asked to reason.</p>''',
        'architect': '''
<p><strong>Senior manager signals.</strong> Managing managers, building an organisation (structure, career paths, hiring plans), budgets and vendor decisions, and cross-functional strategy. Stories shift from one team to several.</p>
<p><strong>Metrics without misuse.</strong> Be ready to discuss delivery metrics (lead time, change failure rate), team health and reliability, and how you avoid turning them into targets that distort behaviour.</p>
<p><strong>Your questions matter.</strong> Ask about team health, the biggest current problem, how success will be judged in six months, and what support managers get. Good questions show judgement and help you decide.</p>''',
    },
    'diagrams': [
        {'id': 'bank', 'title': 'Story bank to loop plan',
         'caption': 'Rate stories, assign with a cap, close the gaps.',
         'svg': '''<svg viewBox="0 0 660 120" role="img" aria-labelledby="mg-t mg-d" class="dg">
<title id="mg-t">Story bank planning</title>
<desc id="mg-d">Write real stories, rate each against the competencies from 0 to 3, assign stories to questions using each at most twice, find competencies with no strong story, prepare new stories, and rehearse.</desc>
<rect class="dg-box" x="10" y="30" width="110" height="50"/><text class="dg-txt" x="20" y="60">stories</text>
<rect class="dg-box" x="140" y="30" width="110" height="50"/><text class="dg-txt" x="150" y="60">rate 0-3</text>
<rect class="dg-box" x="270" y="30" width="120" height="50"/><text class="dg-txt" x="280" y="60">assign, cap 2</text>
<rect class="dg-acc" x="410" y="30" width="110" height="50"/><text class="dg-txt" x="420" y="60">gaps</text>
<rect class="dg-box" x="540" y="30" width="110" height="50"/><text class="dg-txt" x="550" y="60">rehearse</text>
<line class="dg-line" x1="120" y1="55" x2="140" y2="55"/><line class="dg-line" x1="250" y1="55" x2="270" y2="55"/><line class="dg-line" x1="390" y1="55" x2="410" y2="55"/><line class="dg-line" x1="520" y1="55" x2="540" y2="55"/></svg>'''},
        {'id': 'star', 'title': 'A structured answer',
         'caption': 'STAR, with the parts interviewers probe.',
         'svg': '''<svg viewBox="0 0 660 120" role="img" aria-labelledby="ms-t ms-d" class="dg">
<title id="ms-t">STAR answer structure</title>
<desc id="ms-d">Situation briefly with numbers; task and what was at stake; actions you took, which get most of the time; result with measures; and what you learned or changed afterwards.</desc>
<rect class="dg-box" x="10" y="30" width="110" height="60"/><text class="dg-txt" x="20" y="55">situation</text><text class="dg-mut" x="20" y="78">brief, numbers</text>
<rect class="dg-box" x="135" y="30" width="110" height="60"/><text class="dg-txt" x="145" y="55">task</text><text class="dg-mut" x="145" y="78">what was at stake</text>
<rect class="dg-acc" x="260" y="30" width="140" height="60"/><text class="dg-txt" x="270" y="55">actions (I)</text><text class="dg-mut" x="270" y="78">most of the time</text>
<rect class="dg-box" x="415" y="30" width="110" height="60"/><text class="dg-txt" x="425" y="55">result</text><text class="dg-mut" x="425" y="78">measured</text>
<rect class="dg-box" x="540" y="30" width="110" height="60"/><text class="dg-txt" x="550" y="55">learned</text><text class="dg-mut" x="550" y="78">what changed</text></svg>'''},
    ],
    'lab': {
        'goal': 'Rate a story bank against twelve competencies, assign stories to questions with a reuse cap, find the gaps and close them.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>stories.py</code> holds twelve competencies, eight fictional stories rated 0 to 3, a best-per-question planner, a capped assignment with improving swaps, and strength, reuse and gap measures.</p>',
        'steps': [
            '<strong>Run</strong> <code>python stories_lab.py</code> and compare the two plans.',
            '<strong>Replace</strong> the stories with your own and rate them honestly.',
            '<strong>Set</strong> the cap to one use per story. Which competencies go weak?',
            '<strong>Write</strong> STAR outlines for your two weakest competencies.',
        ],
        'code': [
            tested('stories.py: bank, assignment, gaps', 'interview_manager/stories.py'),
            tested('stories_lab.py', 'interview_manager/stories_lab.py', 'interview_manager/stories_lab'),
            tested('test_stories.py', 'interview_manager/test_stories.py'),
            snippet('STAR outline for a performance story (untested)', '''Situation: a senior engineer on my 8-person team missed 4 of 6 sprint commitments; reviews were late.
Task: restore delivery without losing a skilled person, and be fair to the team.
Actions: I met weekly; we agreed two concrete expectations and support (pairing, fewer
  context switches); I documented progress; after 6 weeks one expectation was met, one not;
  I discussed a move to a role closer to their strengths.
Result: they moved to the platform team and thrived; our sprint predictability rose from 55% to 80%.
Learned: I now set expectations in writing at the first sign, not the third.''', 'text', 'untested'),
        ],
        'verify': ul('Best-per-question uses S5 three times; strength 32; gap: inclusion.', 'Cap of two: strength 32, most used x2; gap: inclusion.', 'With two new stories: strength 36, no gaps.'),
        'extend': ul('Add interviewer names and avoid reusing a story with the same interviewer.', 'Weight competencies by the role description.'),
    },
    'scenarios': [
        {'id': 'sc-repeat', 'title': 'The cloud-cost story, three times', 'industry': 'Interviewing', 'kind': 'Behavioural', 'context': 'A candidate used one excellent story in three rounds.', 'architecture': 'Manager loop.', 'volume': 'Five interviewers.',
         'problem': 'The debrief noted "only one story".', 'symptoms': ul('Same story in three rounds.'), 'impact': 'Breadth doubted.',
         'investigation': ol('Map stories to rounds.'), 'root_cause': 'No plan.', 'mitigation': 'Story bank.',
         'solution': 'Plan with a cap of two uses; prepare stories for gaps.',
         'steps': ol('Rate.', 'Assign.', 'Fill gaps.'),
         'code': snippet('Loop plan (untested)', '''Round 1 hiring manager: S7 reorg, S3 hiring
Round 2 people:          S2 underperformer, S8 growing a lead
Round 3 delivery:        S4 missed deadline, S1 on-call
Round 4 technical:       S6 design conflict, S5 cloud cost''', 'text', 'untested'),
         'alternatives': ul('Improvise.'), 'tradeoffs': 'Preparation time.', 'validation': 'No story more than twice.', 'monitoring': 'Mock debriefs.',
         'interview': '"I prepared stories so each interviewer hears something new."'},
        {'id': 'sc-perf', 'title': 'The performance question', 'industry': 'Interviewing', 'kind': 'People', 'context': '"Tell me about a time you managed underperformance."', 'architecture': 'People round.', 'volume': 'One answer.',
         'problem': 'Answers are often too soft or too harsh.', 'symptoms': ul('Vague support, or quick exit.'), 'impact': 'Judgement doubted.',
         'investigation': ol('Check for early action, expectations, support, decision.'), 'root_cause': 'Unstructured story.', 'mitigation': 'STAR.',
         'solution': 'Early, written expectations; support; documentation; a decision; respect throughout; measured team result.',
         'steps': ol('Outline.', 'Rehearse.'),
         'code': snippet('Checklist (untested)', '''[ ] acted early      [ ] clear, written expectations
[ ] support offered  [ ] progress documented
[ ] decision made    [ ] respect shown      [ ] result and lesson''', 'text', 'untested'),
         'alternatives': ul('A success story instead.'), 'tradeoffs': 'Vulnerability.', 'validation': 'Checklist complete.', 'monitoring': 'Mock feedback.',
         'interview': '"Care and backbone, in the same story."'},
        {'id': 'sc-tech', 'title': 'The manager who could not review a design', 'industry': 'Interviewing', 'kind': 'Technical', 'context': 'Architecture round for a manager role.', 'architecture': 'Design review.', 'volume': '45 minutes.',
         'problem': 'Candidate deferred every question to "my team would decide".', 'symptoms': ul('No risks found.'), 'impact': 'Not hired.',
         'investigation': ol('Review round notes.'), 'root_cause': 'Technical skills not maintained.', 'mitigation': 'Practise reviews.',
         'solution': 'Review designs with questions on requirements, failure modes, cost and operability; decide what to escalate.',
         'steps': ol('Review two designs a month.', 'Practise questions.'),
         'code': snippet('Design review questions (untested)', '''What requirement drives this choice?
What happens with late or duplicate data?
How do we reprocess a bad day?
What does it cost at 10x volume?
Who is paged, and what do they see?''', 'text', 'untested'),
         'alternatives': ul('Rely on tech leads.'), 'tradeoffs': 'Time.', 'validation': 'Risks found in mocks.', 'monitoring': 'Review practice.',
         'interview': '"I do not design it for them, but I know which questions to ask."'},
    ],
    'questions': [
        Q(1, 'E', 'competencies', 'Conceptual', 'Name eight competencies a manager loop assesses.', 'Breadth.', 'Hiring, performance, conflict, delivery, stakeholders, prioritisation, technical judgement, change (also failure, growing people, budget, inclusion).', 'Foundations.', 'Coding speed.', 'Technical only.', 'List.'),
        Q(2, 'E', 'star', 'Conceptual', 'What is STAR and where should time go?', 'Actions.', 'Situation, task, action, result; most time on your actions.', 'Behavioural.', 'Situation.', 'Long context.', 'Actions.'),
        Q(3, 'E', 'reuse', 'Multiple choice', 'How often should one story be used in a loop?', 'Cap.', 'At most about twice.', 'Planning.', 'As often as it fits.', 'Overuse.', 'Twice.', '#lab',
          options=['At most about twice', 'Once per interviewer', 'Every time it fits', 'Never more than once in total'], answer=0),
        Q(4, 'E', 'gap', 'Conceptual', 'What is a gap in a story bank?', 'Missing.', 'A competency with no story rated at least 2.', 'Planning.', 'A long story.', 'Unprepared areas.', 'Gap.'),
        Q(5, 'I', 'plans', 'Scenario', 'Compare the best-per-question and capped plans in the lab.', 'Same strength.', 'Both 32; best-per-question uses S5 three times; capped uses no story more than twice; both miss inclusion.', 'Planning.', 'Capped is weaker.', 'Ignoring reuse.', 'Cap.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Find competencies with weak or missing stories.', 'Threshold.', "def gaps(plan):\n    return [q for q, s in plan.items() if not s or STORIES[s].get(q, 0) < 2]", 'Planning.', 'Count stories.', 'Ignoring weak ones.', 'Code.', '#lab',
          output='   total strength 36; weak or missing: none; most used x2'),
        Q(7, 'I', 'perf', 'Scenario', 'Answer: "Tell me about managing underperformance."', 'Structure.', 'Early written expectations, support, documentation, decision, respect, measured result, lesson.', 'People.', 'Fired quickly.', 'Too soft or too harsh.', 'STAR.', '#scenarios'),
        Q(8, 'I', 'conflict', 'Scenario', 'Answer: "Two senior engineers disagree strongly on a design."', 'Resolve.', 'Separate facts and values, agree criteria, time-boxed spike, decide with the owner, record the decision, repair relationships.', 'Conflict.', 'Pick a side.', 'Avoiding conflict.', 'Spike.', '#concepts'),
        Q(9, 'A', 'deadline', 'Scenario', 'Answer: "Tell me about a deadline you missed."', 'Ownership.', 'What happened, early signals missed, how you told stakeholders, recovery, what you changed in the system.', 'Delivery.', 'Blame others.', 'No learning.', 'Own it.', '#lab'),
        Q(10, 'A', 'hire', 'Scenario', 'Answer: "How do you hire well and fairly?"', 'Process.', 'Clear role scorecard, structured interviews, trained diverse panels, calibrated debriefs, measured funnel, candidate experience.', 'Hiring.', 'Gut feel.', 'Unstructured panels.', 'Structure.', '#concepts'),
        Q(11, 'A', 'prioritise', 'Scenario', 'Answer: "Three stakeholders each say their project is top priority."', 'Criteria.', 'Shared criteria (value, risk, cost of delay), transparent ranking, escalate to the common sponsor if needed, communicate trade-offs.', 'Stakeholders.', 'Do all three.', 'Hidden decisions.', 'Criteria.', '#concepts'),
        Q(12, 'A', 'metrics', 'Scenario', 'Answer: "How do you measure your team?"', 'Balanced.', 'Delivery (lead time, change failure), reliability, team health and growth; use for learning, not targets.', 'Execution.', 'Story points.', 'Metrics as targets.', 'Balance.', '#concepts'),
        Q(13, 'X', 'org', 'Architecture design', 'Answer: "You inherit three data teams with overlapping work. What do you do?"', 'Organisation.', 'Listen and map work, define ownership by domain or platform, agree interfaces, change gradually with clear communication, measure.', 'Senior manager.', 'Reorg on day one.', 'Change without listening.', 'Plan.', '#concepts'),
        Q(14, 'X', 'review', 'Scenario', 'Review a design as a manager in a technical round.', 'Questions.', 'Ask about requirements, failure modes, reprocessing, cost at scale, on-call; decide what needs escalation.', 'Technical.', 'Defer everything.', 'No questions.', 'Review.', '#scenarios'),
        Q(15, 'X', 'prepare', 'Open-ended', 'Build your story bank and plan for a manager loop.', 'Plan.', 'Ten real stories rated, a capped plan, gaps closed with real experiences, STAR outlines, two mocks.', 'Preparation.', 'Improvise.', 'One story for all.', 'Plan.', '#lab'),
    ],
    'mistakes': [
        M('One story for everything', 'Strong story.', 'Breadth doubted.', 'Cap reuse.', 'None.'),
        M('Long situations, short actions', 'Context feels needed.', 'Your role unclear.', 'Actions most of the time.', 'None.'),
        M('Blaming others in failure stories', 'Self-protection.', 'Ownership doubted.', 'Own and learn.', 'None.'),
        M('Losing technical depth', 'Busy with people.', 'Cannot judge designs.', 'Regular reviews.', 'Pure people roles.'),
        M('Invented stories for gaps', 'Pressure.', 'Collapses under probing.', 'Use real, smaller stories.', 'None.'),
        M('No questions for the interviewer', 'Nerves.', 'Missed signals.', 'Prepare questions.', 'None.')],
    'decision': {'intro': 'Which story for which question type.', 'rows': [
        ('People questions', 'Stories where you made a people decision', 'Care and backbone.'),
        ('Delivery questions', 'A failure with system changes', 'Ownership.'),
        ('Stakeholder questions', 'Conflicting priorities resolved', 'Judgement.'),
        ('Technical questions', 'A design you challenged or approved', 'Depth.')]},
    'assessment': {
        'quiz': [
            Z('Overuse', 'Most-used story in the best-per-question plan?', ['S5 x3', 'S7 x2', 'S1 x2', 'S2 x3'], 'Reuse.'),
            Z('Strength', 'Total strength with the cap?', ['32', '36', '28', '30'], 'Same.'),
            Z('Gap', 'Missing competency?', ['Inclusion', 'Budget', 'Hiring', 'Change'], 'Gap.'),
            Z('After', 'Total strength after new stories?', ['36', '32', '40', '34'], 'Closed gaps.'),
            Z('Cap', 'Reuse cap in the lab?', ['2', '1', '3', 'None'], 'Cap.'),
            Z('STAR', 'Where should most time go?', ['Actions', 'Situation', 'Task', 'Result'], 'Your role.')],
        'assignment': '<p>Write ten real stories, rate them against the twelve competencies, and run the lab with your bank. Close every gap with a real (if smaller) story. Write STAR outlines for the five most likely questions for your target role and rehearse each in under three minutes.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: bank and ratings 4, plan without gaps 3, outlines 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Manager loops are mostly behavioural.', 'Build a rated story bank.', 'Cap reuse at two.', 'Close gaps with real stories.', 'STAR, mostly actions.', 'Keep technical judgement.'],
        'terms': [('Competency', 'Assessed skill.'), ('Story bank', 'Prepared real stories.'), ('STAR', 'Situation, task, action, result.'), ('Gap', 'No strong story.'), ('Debrief', 'Panel decision meeting.')],
        'configs': [('STORIES', 'stories.py', 'Ratings'), ('MAX_USES', 'stories.py', 'Reuse cap'), ('assign', 'stories.py', 'Capped plan'), ('gaps', 'stories.py', 'Weak or missing')],
        'practices': ['Rate stories honestly.', 'Rehearse aloud.', 'Review designs monthly.', 'Prepare questions to ask.'],
        'talking': ['Care and backbone.', 'I own the failure and the fix.', 'I know which questions to ask.']},
    'references': [
        {'title': 'Camille Fournier: The Manager\'s Path', 'url': 'https://www.oreilly.com/library/view/the-managers-path/9781491973882/', 'version': '2017', 'note': 'Engineering management.'},
        {'title': 'Will Larson: An Elegant Puzzle', 'url': 'https://lethain.com/elegant-puzzle/', 'version': '2019', 'note': 'Engineering organisations.'},
        {'title': 'DORA research: software delivery metrics', 'url': 'https://dora.dev/', 'version': 'current', 'note': 'Delivery measures.'},
        {'title': 'Google re:Work: structured interviewing', 'url': 'https://rework.withgoogle.com/guides/hiring-use-structured-interviewing/steps/introduction/', 'version': 'current', 'note': 'Fair hiring.'}],
}
