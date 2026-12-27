"""Chapter: Mentoring and technical coaching (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/mentoring (Python standard library).
The team and its levels are fictional; growth probabilities are illustrative assumptions, not research results.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'mentoring-coaching',
    'title': 'Mentoring and Technical Coaching',
    'description': 'Find skill gaps with a team skills matrix, plan mentoring pairs with stretch tasks, and coach with '
                   'questions, not answers.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 25,
    'prerequisites': ['Technical leadership (this module).', 'Some experience reviewing other engineers\' work.'],
    'objectives': [
        'Build a skills matrix with clear level definitions and find coverage gaps.',
        'Plan mentoring pairs that close gaps, respect mentor capacity and follow people\'s interests.',
        'Combine mentoring with stretch tasks, and use external mentors where nobody can teach.',
        'Coach with questions (for example the GROW model) and give specific, timely feedback.',
        'Measure growth by what people can do independently, not by courses completed.',
    ],
    'why': '<p>A data architect\'s reach is limited by how many people can carry the work without them. Mentoring and coaching are how that reach grows: the hard skills spread, the team stops depending on one or two experts, and people stay because they are learning.</p>'
           '<p>The lab maps eight engineers against seven skills. Four skills fall short of two people at independent level: spark tuning, streaming, cloud security and, with nobody at all, cost management. A mentoring plan pairs level-4 engineers with interested colleagues close to independence, and brings in the FinOps practice as an external mentor for cost management. With courses alone, the model closes 0.8 of the four gaps on average in two quarters; with mentoring and a stretch task on real work, 2.4.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Engineering Manager', 'Principal Engineer'],
    'outcomes': ['A skills matrix and gap list.', 'A mentoring plan.', 'A coaching habit.'],
    'concepts': {
        'simple': ul(
            '<strong>Mentoring</strong>: an experienced person shares knowledge and judgement, often by working alongside.',
            '<strong>Coaching</strong>: helping someone find their own answer through questions.',
            '<strong>Skills matrix</strong>: people × skills with a level for each (0 none, 1 aware, 2 with help, 3 independent, 4 can teach).',
            '<strong>Coverage</strong>: how many people are at level 3 or more for a skill.',
            '<strong>Stretch task</strong>: real work slightly beyond someone\'s current level, with support.'),
        'intermediate': '''
<p><strong>The matrix.</strong> Define levels by what people can do: "3: designs and runs a streaming job alone and handles its incidents"; "4: can teach it and review others\' designs". Let people self-rate, then calibrate in one-to-ones. Set a coverage target per skill (here two people at level 3+); skills below it are gaps.</p>
<p><strong>Pairing.</strong> For each gap, pair a level-4 mentor with someone interested and close to level 3. Cap mentees per mentor (two here) so mentors keep delivering. Where nobody in the team is level 4, borrow: a platform team, a practice community, a partner engineer.</p>
<p><strong>Stretch tasks.</strong> People learn most from real work with support. Pair mentoring with a concrete task: "tune the three slowest Spark jobs with Ama reviewing", "own the next streaming incident review with Chloe". The model assumes a 60% chance of moving up a level per quarter this way, versus 20% from a course alone.</p>''',
        'advanced': '''
<p><strong>Coaching conversations.</strong> GROW: Goal (what do you want from this?), Reality (where are you now, what have you tried?), Options (what could you do?), Will (what will you do, by when?). The coach asks, listens and summarises; they resist giving the answer unless the person is stuck or the risk is high.</p>
<p><strong>Feedback.</strong> Specific, about behaviour and its effect, soon after the event, and private if critical: "In the design review, you answered the cost question with numbers from the pilot; that settled it quickly." Balance with what to change and how.</p>
<p><strong>Mentor load.</strong> Mentoring takes time. Make it visible in planning (for example two hours a week per mentee) and count it in the mentor\'s goals. Unplanned mentoring is the first thing dropped under pressure.</p>''',
        'architect': '''
<p><strong>Growth as architecture.</strong> Treat team capability like system capacity: measure coverage, find single points of failure, plan redundancy. Review the matrix quarterly with the team and link gaps to the roadmap: a streaming initiative needs streaming coverage before it starts.</p>
<p><strong>Growing leaders.</strong> The highest-value mentoring grows the next architects: involve them in reviews, let them present designs, delegate decisions with support. Your success is measured by decisions made well without you.</p>
<p><strong>Inclusion.</strong> Check who gets stretch tasks and visible work. Opportunities that go to the most confident people narrow the team\'s future; rotate them deliberately.</p>''',
    },
    'diagrams': [
        {'id': 'gaps', 'title': 'Coverage by skill',
         'caption': 'People at level 3 or more; target 2.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="mg-t mg-d" class="dg">
<title id="mg-t">Skill coverage</title>
<desc id="mg-d">People at level 3 or more: spark tuning 1, data modelling 2, streaming 1, orchestration 2, data quality 2, cloud security 1, cost management 0. Target is 2; four skills are gaps.</desc>
<line class="dg-line" x1="330" y1="8" x2="330" y2="192"/><text class="dg-mut" x="336" y="196">target 2</text>
<text class="dg-txt" x="10" y="24">spark tuning</text><rect class="dg-acc" x="180" y="12" width="75" height="14"/>
<text class="dg-txt" x="10" y="50">data modelling</text><rect class="dg-box" x="180" y="38" width="150" height="14"/>
<text class="dg-txt" x="10" y="76">streaming</text><rect class="dg-acc" x="180" y="64" width="75" height="14"/>
<text class="dg-txt" x="10" y="102">orchestration</text><rect class="dg-box" x="180" y="90" width="150" height="14"/>
<text class="dg-txt" x="10" y="128">data quality</text><rect class="dg-box" x="180" y="116" width="150" height="14"/>
<text class="dg-txt" x="10" y="154">cloud security</text><rect class="dg-acc" x="180" y="142" width="75" height="14"/>
<text class="dg-txt" x="10" y="180">cost management</text><rect class="dg-acc" x="180" y="168" width="2" height="14"/></svg>'''},
        {'id': 'grow', 'title': 'GROW coaching conversation',
         'caption': 'Ask, listen, summarise.',
         'svg': '''<svg viewBox="0 0 640 100" role="img" aria-labelledby="gw-t gw-d" class="dg">
<title id="gw-t">GROW model</title>
<desc id="gw-d">Four steps: Goal, what do you want; Reality, where are you now; Options, what could you do; Will, what will you do and by when.</desc>
<rect class="dg-box" x="10" y="20" width="145" height="60"/><text class="dg-txt" x="20" y="45">Goal</text><text class="dg-mut" x="20" y="65">what do you want?</text>
<rect class="dg-box" x="170" y="20" width="145" height="60"/><text class="dg-txt" x="180" y="45">Reality</text><text class="dg-mut" x="180" y="65">where are you now?</text>
<rect class="dg-box" x="330" y="20" width="145" height="60"/><text class="dg-txt" x="340" y="45">Options</text><text class="dg-mut" x="340" y="65">what could you do?</text>
<rect class="dg-acc" x="490" y="20" width="145" height="60"/><text class="dg-txt" x="500" y="45">Will</text><text class="dg-mut" x="500" y="65">what, by when?</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a skills matrix, find coverage gaps, plan mentoring pairs with capacity limits and external mentors, and compare growth approaches over two quarters.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>mentor.py</code> holds eight people with levels across seven skills and their interests, the coverage target, mentor capacity, an external mentor for a skill nobody can teach, a greedy pairing rule and a seeded growth simulation (20% chance per quarter of moving up a level with a course alone, 60% with mentoring and a stretch task).</p>',
        'steps': [
            '<strong>Run</strong> <code>python mentor_lab.py</code>. Which gap is hardest to close, and why?',
            '<strong>Limit</strong> each mentee to one growth goal per quarter. Who changes in the plan?',
            '<strong>Raise</strong> the coverage target to 3 for data quality (a regulatory programme starts). Re-plan.',
            '<strong>Fill</strong> in the matrix for your own team, anonymised, and run the pairing rule.',
        ],
        'code': [
            tested('mentor.py: matrix, gaps, pairs and growth', 'mentoring/mentor.py'),
            tested('mentor_lab.py', 'mentoring/mentor_lab.py', 'mentoring/mentor_lab'),
            tested('test_mentor.py', 'mentoring/test_mentor.py'),
            snippet('Mentoring agreement (untested)', '''Mentor: Ama   Mentee: Bilal   Skill: spark tuning (2 -> 3)
Stretch task: tune the three slowest nightly jobs; Ama reviews plans and pull requests
Time: 1 hour a week together, protected in sprint planning
Evidence of level 3: Bilal leads the next performance incident review alone
Check-in: every 4 weeks; review at end of quarter''', 'text', 'untested'),
        ],
        'verify': ul('Coverage: spark 1, streaming 1, security 1, cost 0; four gaps.', 'Pairs: Hugo to Dev (security), Ama to Bilal (spark), Chloe to Femi (streaming), FinOps practice to Bilal and Gita (cost).',
                     'Course only: 0.8 gaps closed on average; mentoring + stretch: 2.4.', 'Mentor capacity respected.'),
        'extend': ul('Add mentor hours to the team capacity in the roadmap model.', 'Track levels quarterly and compare with the simulation.', 'Add a decay for skills not used.'),
    },
    'scenarios': [
        {'id': 'sc-expert', 'title': 'The only streaming expert', 'industry': 'Energy', 'kind': 'Coverage', 'context': 'One engineer built and ran all streaming jobs.', 'architecture': 'Kafka and Flink.', 'volume': '40 streaming jobs.',
         'problem': 'Incidents waited for her, and she was close to burning out.', 'symptoms': ul('Every incident escalated to one person.', 'No one else on the rota for streaming.'), 'impact': 'Long incidents, attrition risk.',
         'investigation': ol('Skills matrix.', 'Incident ownership.'), 'root_cause': 'Coverage of 1 with no mentoring plan.', 'mitigation': 'Shadow on-call.',
         'solution': 'Mentoring pair with a stretch task (lead the next incident review), protected time, coverage target of 2 by next quarter.',
         'steps': ol('Matrix.', 'Pair.', 'Stretch task.', 'Measure.'),
         'code': snippet('Coverage check (from the lab)', '''def coverage(levels):
    return {s: sum(levels[p][i] >= 3 for p in levels) for i, s in enumerate(SKILLS)}''', 'python', 'untested'),
         'alternatives': ul('Hire a second expert.'), 'tradeoffs': 'Mentor time this quarter.', 'validation': 'Second engineer handles incidents alone.', 'monitoring': 'Coverage quarterly.',
         'interview': '"I plan coverage like I plan capacity."'},
        {'id': 'sc-course', 'title': 'Training budget, no change', 'industry': 'Retail', 'kind': 'Learning approach', 'context': 'Engineers took cloud security courses.', 'architecture': 'Cloud data platform.', 'volume': '12 engineers.',
         'problem': 'Security reviews still needed the one specialist.', 'symptoms': ul('Certificates earned.', 'No one applying the skills.'), 'impact': 'Bottleneck remained.',
         'investigation': ol('What did people do after the course?'), 'root_cause': 'No real work to practise on.', 'mitigation': 'None.',
         'solution': 'Each course followed by a stretch task (review one pipeline\'s IAM with the specialist), measured by independent reviews.',
         'steps': ol('Course.', 'Stretch task.', 'Paired review.', 'Independent review.'),
         'code': snippet('Growth goal (untested)', '''Goal: cloud security level 1 -> 3 by end of Q2
Stretch: review IAM for two pipelines with Hugo, then one alone
Evidence: an independent review accepted by the security team''', 'text', 'untested'),
         'alternatives': ul('More courses.'), 'tradeoffs': 'Specialist time.', 'validation': 'Independent reviews.', 'monitoring': 'Levels by evidence.',
         'interview': '"Courses start learning; stretch tasks finish it."'},
        {'id': 'sc-answer', 'title': 'The mentor who always answered', 'industry': 'Insurance', 'kind': 'Coaching', 'context': 'A senior engineer answered every question immediately.', 'architecture': 'Data platform team.', 'volume': 'Many questions a day.',
         'problem': 'Juniors stopped thinking problems through.', 'symptoms': ul('Same questions repeated.', 'Little independent problem solving.'), 'impact': 'Slow growth, overloaded senior.',
         'investigation': ol('Observe conversations.'), 'root_cause': 'Mentoring as answering, not coaching.', 'mitigation': 'Office hours.',
         'solution': 'Coach with GROW questions for growth topics; answer directly only when stuck or risky; ask juniors to bring an option before asking.',
         'steps': ol('Learn GROW.', 'Ask first.', '"Bring an option" rule.'),
         'code': snippet('Coaching prompts (untested)', '''What are you trying to achieve with this job?
What have you tried, and what happened?
What are two options you see? What would make you choose one?
What will you try first, and when shall we look at it together?''', 'text', 'untested'),
         'alternatives': ul('Documentation.'), 'tradeoffs': 'Slower in the moment.', 'validation': 'Fewer repeat questions.', 'monitoring': 'Independent fixes.',
         'interview': '"I ask before I answer, unless the risk is high."'},
    ],
    'questions': [
        Q(1, 'E', 'diff', 'Conceptual', 'What is the difference between mentoring and coaching?', 'Approach.', 'Mentoring shares knowledge and judgement; coaching helps people find their own answers through questions.', 'Foundations.', 'Same thing.', 'Always giving answers.', 'Two modes.'),
        Q(2, 'E', 'levels', 'Conceptual', 'Why define skill levels by what people can do?', 'Evidence.', 'It makes ratings comparable and shows what growth looks like.', 'Matrix.', 'Years of experience.', 'Vague levels.', 'Observable.'),
        Q(3, 'E', 'gap', 'Multiple choice', 'Which skill had no one at level 3 or more?', 'Coverage.', 'Cost management.', 'Lab.', 'Data modelling.', 'Ignoring zero coverage.', 'Gap.', '#lab',
          options=['Cost management', 'Data modelling', 'Orchestration', 'Data quality'], answer=0),
        Q(4, 'E', 'grow', 'Conceptual', 'Name the four steps of GROW.', 'Steps.', 'Goal, Reality, Options, Will.', 'Coaching.', 'Get, Run, Own, Win.', 'Skipping reality.', 'GROW.'),
        Q(5, 'I', 'pair', 'Scenario', 'How do you choose a mentee for a gap skill?', 'Interest and distance.', 'Someone interested in the skill and close to level 3, without overloading the mentor.', 'Planning.', 'The newest person.', 'Ignoring interest.', 'Interest first.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute coverage gaps from a levels table.', 'Count.', 'def gaps(levels, skills, target=2):\n    cov = {s: sum(levels[p][i] >= 3 for p in levels) for i, s in enumerate(skills)}\n    return {s: target - n for s, n in cov.items() if n < target}', 'Matrix.', 'Average levels.', 'Counting level 2.', 'Threshold.', '#lab',
          output='   mentoring + stretch task  gaps left 2 of 4: spark tuning, cost management; average gaps closed 2.4'),
        Q(7, 'I', 'external', 'Scenario', 'Nobody in the team can teach cost management. What do you do?', 'Borrow.', 'Use an external mentor (FinOps practice, platform team, partner) plus stretch tasks on your own costs.', 'Planning.', 'Skip the skill.', 'Waiting for a hire.', 'External.', '#lab'),
        Q(8, 'I', 'feedback', 'Conceptual', 'What makes feedback useful?', 'Specific.', 'Specific behaviour and effect, soon after, private if critical, with what to change.', 'Feedback.', 'General praise.', 'Vague criticism in public.', 'Specific.'),
        Q(9, 'A', 'stretch', 'Architecture design', 'Design a stretch task for someone moving from level 2 to 3 in streaming.', 'Real work.', 'Own a real streaming job change or incident review end to end, with the mentor reviewing plans and outcomes, and a clear definition of done.', 'Growth.', 'Read a book.', 'Toy exercises only.', 'Real task.', '#concepts'),
        Q(10, 'A', 'load', 'Scenario', 'Mentors keep dropping sessions under delivery pressure. Fix it.', 'Visible.', 'Plan mentoring hours in capacity, cap mentees, put mentoring in the mentor\'s goals, and review at sprint planning.', 'Capacity.', 'Tell them to try harder.', 'Invisible mentoring.', 'Plan it.', '#concepts'),
        Q(11, 'A', 'measure', 'Configuration', 'How do you measure growth?', 'Evidence.', 'By what people do independently (incident led, design reviewed alone), checked quarterly against the matrix.', 'Metrics.', 'Courses completed.', 'Activity metrics.', 'Evidence.', '#concepts'),
        Q(12, 'A', 'inclusion', 'Scenario', 'The same two people always get the visible work. Why does it matter, and what do you change?', 'Fairness.', 'It narrows who grows; rotate stretch tasks and presentations deliberately and track who gets them.', 'Inclusion.', 'They are the best.', 'Unexamined allocation.', 'Rotate.', '#concepts'),
        Q(13, 'X', 'plan', 'Architecture design', 'Build a capability plan for a 20-person data team before a streaming programme.', 'Coverage.', 'Matrix with levels, coverage targets linked to roadmap initiatives, mentoring pairs with capacity, external mentors, stretch tasks, quarterly review.', 'Synthesis.', 'Hire only.', 'Starting the programme without coverage.', 'Plan.', '#concepts'),
        Q(14, 'X', 'leaders', 'Scenario', 'How do you grow the next data architect on your team?', 'Exposure.', 'Involve them in reviews, let them present designs, delegate decisions with support, coach on trade-offs and stakeholder work.', 'Leadership.', 'Wait for promotion.', 'Keeping decisions.', 'Delegate.', '#concepts'),
        Q(15, 'X', 'struggle', 'Open-ended', 'A mentee is not progressing after two quarters. What do you do?', 'Diagnose.', 'Review goal, fit and support honestly with them; change the task, mentor or goal; check workload and interest; agree a clear next step.', 'Judgement.', 'Give up.', 'Blaming the mentee.', 'Diagnose.', '#concepts'),
    ],
    'mistakes': [
        M('Courses without practice', 'Easy to buy.', 'Skills not used.', 'Stretch tasks.', 'Foundations.'),
        M('Answering instead of coaching', 'Faster now.', 'Slow growth.', 'Ask first.', 'High-risk moments.'),
        M('Unplanned mentor time', 'Goodwill.', 'Sessions dropped.', 'Plan in capacity.', 'None.'),
        M('Self-rated levels only', 'Quick.', 'Inflated matrix.', 'Calibrate with evidence.', 'First draft.'),
        M('Same people get visible work', 'Reliable.', 'Narrow growth.', 'Rotate.', 'Emergencies.'),
        M('No external mentors', 'Pride.', 'Gaps stay open.', 'Borrow expertise.', 'None.')],
    'decision': {'intro': 'Which approach for which growth need?', 'rows': [
        ('Skill gap with an internal expert', 'Mentoring pair + stretch task', 'Fastest growth.'),
        ('Skill nobody can teach', 'External mentor + stretch task', 'Borrow expertise.'),
        ('Person stuck on a problem', 'Coach with GROW', 'Builds independence.'),
        ('High-risk moment', 'Give the answer, debrief later', 'Safety first.'),
        ('Foundations missing', 'Course, then a stretch task', 'Start then apply.')]},
    'assessment': {
        'quiz': [
            Z('Gaps', 'How many skills were below target?', ['4', '2', '7', '0'], 'Spark, streaming, security, cost.'),
            Z('Zero', 'Skill with zero coverage?', ['Cost management', 'Streaming', 'Spark tuning', 'Data quality'], 'External mentor.'),
            Z('Cap', 'Maximum mentees per internal mentor?', ['2', '1', '4', 'No limit'], 'Capacity.'),
            Z('Course', 'Average gaps closed with courses only?', ['0.8', '2.4', '4', '0'], 'Low transfer.'),
            Z('Mentor', 'Average gaps closed with mentoring and stretch tasks?', ['2.4', '0.8', '4', '1.0'], 'Practice.'),
            Z('GROW', 'What is the W in GROW?', ['Will', 'Work', 'Win', 'Why'], 'What and when.')],
        'assignment': '<p>Build an anonymised skills matrix for your team with level definitions, find gaps against a coverage target, write two mentoring agreements with stretch tasks and evidence of success, and plan one coaching conversation using GROW.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: matrix and definitions 3, gaps 2, agreements 3, coaching plan 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Levels by what people can do.', 'Coverage target per skill.', 'Pair by interest and distance.', 'Mentoring plus stretch tasks.', 'Coach with questions.', 'Measure by independent work.'],
        'terms': [('Skills matrix', 'People × skills with levels.'), ('Coverage', 'People at level 3+.'), ('Stretch task', 'Real work just beyond current level.'), ('GROW', 'Goal, Reality, Options, Will.'), ('External mentor', 'Expert from outside the team.')],
        'configs': [('TEAM', 'mentor.py', 'Levels and interests'), ('TARGET', 'mentor.py', 'Coverage target'), ('MAX_MENTEES', 'mentor.py', 'Mentor capacity'), ('GROWTH', 'mentor.py', 'Assumed growth rates')],
        'practices': ['Quarterly matrix review.', 'Mentoring hours in planning.', 'Rotate visible work.', 'Bring an option before asking.'],
        'talking': ['Courses start learning; stretch tasks finish it.', 'I ask before I answer.', 'Plan coverage like capacity.']},
    'references': [
        {'title': 'John Whitmore: Coaching for Performance (GROW model overview)', 'url': 'https://www.performanceconsultants.com/grow-model', 'version': 'current', 'note': 'GROW coaching model.'},
        {'title': 'Camille Fournier: The Manager\'s Path', 'url': 'https://www.oreilly.com/library/view/the-managers-path/9781491973882/', 'version': '2017', 'note': 'Mentoring and technical leadership.'},
        {'title': 'Will Larson: Staff Engineer, sponsorship and mentorship', 'url': 'https://staffeng.com/guides/staff-archetypes/', 'version': 'current', 'note': 'Growing other engineers.'},
        {'title': 'Google re:Work: Manager guides', 'url': 'https://rework.withgoogle.com/guides/managers-identify-what-makes-a-great-manager/steps/introduction/', 'version': 'current', 'note': 'Coaching as a manager behaviour.'}],
}
