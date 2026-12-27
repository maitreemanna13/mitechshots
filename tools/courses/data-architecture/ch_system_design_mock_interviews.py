"""Chapter: System design and mock interview scenarios (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/mock_interviews (Python standard library).
Mock records and prompts are fictional practice material.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'system-design-mock-interviews',
    'title': 'System Design and Mock Interview Scenarios',
    'description': 'Run 45-minute data system design mocks with a time plan, a six-part rubric, scored feedback '
                   'and a bank of prompts with probes.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['The other interview chapters in this module.', 'At least one capstone.'],
    'objectives': [
        'Use a 45-minute time plan for data system design rounds.',
        'Score a mock on six dimensions: requirements, estimation, design, failure modes, trade-offs, communication.',
        'Turn scores into the two most useful things to practise next.',
        'Run mocks on six prompts and handle the probes interviewers ask.',
        'Organise a mock practice routine with a partner.',
    ],
    'why': '<p>System design rounds are where most senior data candidates are won or lost, and they are a skill you can practise. Knowing the material is not enough: you need to use 45 minutes well, say numbers aloud, go deep on the right part, cover failure modes, and keep the interviewer with you. Mocks with a rubric turn vague "it went OK" feelings into specific practice.</p>'
           '<p>The lab scores three mocks by the same fictional candidate. In week 1 the candidate asked one question, skipped estimates, spent 28 minutes drawing boxes and never reached trade-offs: 56% of the plan covered, a rating of 1 or 2 everywhere, "not yet". The feedback said to practise requirements and estimation. By week 2 timing was on plan and the verdict was "hire signal", with failure modes and trade-offs as the next focus. In week 3 every phase got its planned time and every dimension scored 4.</p>',
    'roles': ['Senior Data Engineer', 'Data Architect', 'AI Engineer', 'Engineering Manager'],
    'outcomes': ['A repeatable mock routine.', 'Scored feedback after each mock.', 'Practised answers to common probes.'],
    'concepts': {
        'simple': ul(
            '<strong>Mock interview</strong>: a practice interview with a partner playing the interviewer.',
            '<strong>Time plan</strong>: minutes for each phase of a 45-minute round.',
            '<strong>Rubric</strong>: the dimensions an answer is scored on, each from 1 to 4.',
            '<strong>Probe</strong>: a follow-up question that tests depth, such as "what happens with late events?"',
            '<strong>Check-in</strong>: asking the interviewer whether to go deeper or move on.'),
        'intermediate': '''
<p><strong>The plan.</strong> Requirements 5 minutes, estimates 5, high-level design 10, deep dive 12, failures and operations 8, trade-offs and wrap-up 5. Keep a clock visible in mocks; in real interviews glance at it at each transition.</p>
<p><strong>The rubric.</strong> Requirements (questions asked, criteria written down); estimation (numbers said aloud and used); design (a clear high-level design, then one deep part); failure modes (late data, duplicates, schema change, reprocessing, outage); trade-offs (choice, alternative, cost); communication (check-ins, a clear wrap-up).</p>
<p><strong>The classic failure.</strong> Week 1 spent 28 minutes on boxes. Drawing feels like progress; interviewers score decisions, numbers and failure handling.</p>''',
        'advanced': '''
<p><strong>Choosing the deep dive.</strong> Pick the part with the most risk or the interviewer\'s interest: the streaming dedupe, the reproducible report, the permission-aware retrieval. Say why you chose it. Going deep on the easy part wastes the 12 minutes.</p>
<p><strong>Handling probes.</strong> Each prompt in the bank has probes interviewers tend to ask. Answer with a mechanism, not a tool name: "a watermark with corrections to an upsert table", not "use Flink". Then give the trade-off.</p>
<p><strong>Feedback that changes behaviour.</strong> Two specific practice items per mock, from the lowest scores, work better than a long list. Week 2\'s feedback (failure modes, trade-offs) became week 3\'s strengths.</p>''',
        'architect': '''
<p><strong>A practice routine.</strong> Two mocks a week for three to four weeks, alternating roles with a partner, rotating through the six prompts, scoring with the rubric, keeping a log of scores and the two practice items.</p>
<p><strong>Interviewing others.</strong> Playing the interviewer teaches you what good answers look like and how probes feel from the other side. Use the same rubric and give the same two-item feedback.</p>
<p><strong>From capstone to interview.</strong> Your capstones give you deep-dive material for four of the six prompts: reproducible banking reports, real-time transactions, metadata-driven ingestion and enterprise retrieval.</p>''',
    },
    'diagrams': [
        {'id': 'plan', 'title': 'The 45-minute plan',
         'caption': 'Minutes per phase.',
         'svg': '''<svg viewBox="0 0 660 100" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">System design time plan</title>
<desc id="sm-d">Requirements 5 minutes, estimates 5, high-level design 10, deep dive 12, failures and operations 8, trade-offs and wrap-up 5.</desc>
<rect class="dg-box" x="10" y="30" width="70" height="45"/><text class="dg-txt" x="16" y="57">req 5</text>
<rect class="dg-box" x="82" y="30" width="70" height="45"/><text class="dg-txt" x="88" y="57">est 5</text>
<rect class="dg-box" x="154" y="30" width="140" height="45"/><text class="dg-txt" x="160" y="57">design 10</text>
<rect class="dg-acc" x="296" y="30" width="168" height="45"/><text class="dg-txt" x="302" y="57">deep dive 12</text>
<rect class="dg-box" x="466" y="30" width="112" height="45"/><text class="dg-txt" x="472" y="57">failures 8</text>
<rect class="dg-box" x="580" y="30" width="70" height="45"/><text class="dg-txt" x="586" y="57">wrap 5</text></svg>'''},
        {'id': 'progress', 'title': 'Three weeks of mocks',
         'caption': 'Plan coverage and verdicts, from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="sp-t sp-d" class="dg">
<title id="sp-t">Mock progression</title>
<desc id="sp-d">Week 1: 56% of plan, skipped estimates and wrap-up, overran design, verdict not yet. Week 2: 87%, hire signal, practise failure modes and trade-offs. Week 3: 100%, all dimensions 4, strong hire signal.</desc>
<rect class="dg-box" x="10" y="10" width="200" height="110"/><text class="dg-txt" x="20" y="36">week 1: 56%</text><text class="dg-mut" x="20" y="62">28 min on boxes</text><text class="dg-mut" x="20" y="86">not yet</text>
<rect class="dg-box" x="230" y="10" width="200" height="110"/><text class="dg-txt" x="240" y="36">week 2: 87%</text><text class="dg-mut" x="240" y="62">failures, trade-offs</text><text class="dg-mut" x="240" y="86">hire signal</text>
<rect class="dg-acc" x="450" y="10" width="200" height="110"/><text class="dg-txt" x="460" y="36">week 3: 100%</text><text class="dg-mut" x="460" y="62">all dimensions 4</text><text class="dg-mut" x="460" y="86">strong hire signal</text>
<line class="dg-line" x1="210" y1="65" x2="230" y2="65"/><line class="dg-line" x1="430" y1="65" x2="450" y2="65"/></svg>'''},
    ],
    'lab': {
        'goal': 'Score three mock interviews against a time plan and a six-part rubric, and turn the scores into two practice items per mock.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>mock.py</code> holds the 45-minute plan, six prompts with probes, three fictional mock records (minutes per phase and observations), and functions for timing, rubric, verdict and feedback.</p>',
        'steps': [
            '<strong>Run</strong> <code>python mock_lab.py</code> and read the feedback for each week.',
            '<strong>Record</strong> your own mock: minutes per phase, questions asked, numbers, trade-offs, failure modes, check-ins.',
            '<strong>Add</strong> it to <code>MOCKS</code> and practise the two items it gives you.',
            '<strong>Add</strong> two prompts with probes from your target companies\' domains.',
        ],
        'code': [
            tested('mock.py: plan, rubric, feedback', 'mock_interviews/mock.py'),
            tested('mock_lab.py', 'mock_interviews/mock_lab.py', 'mock_interviews/mock_lab'),
            tested('test_mock.py', 'mock_interviews/test_mock.py'),
            snippet('Interviewer notes template (untested)', '''Prompt: CDC to analytics          Candidate:            Date:
Minutes: req __ est __ design __ deep __ failures __ wrap __
Clarifying questions: __   Numbers said aloud: yes/no
Trade-offs named: __       Failure modes covered: __   Check-ins: __
Probes asked and how they were answered:
Two things to practise next:''', 'text', 'untested'),
        ],
        'verify': ul('Week 1: 56%, not yet; skipped estimates and wrap-up; overran design.', 'Week 2: 87%, hire signal; practise failure modes and trade-offs.', 'Week 3: 100%, all 4, strong hire signal.', 'Six prompts in the bank.'),
        'extend': ul('Track scores over time and chart them.', 'Add a dimension for cost awareness.'),
    },
    'scenarios': [
        {'id': 'sc-boxes', 'title': 'Twenty-eight minutes of boxes', 'industry': 'Interviewing', 'kind': 'Timing', 'context': 'First mock on the ride analytics prompt.', 'architecture': 'Design round.', 'volume': '45 minutes.',
         'problem': 'No estimates, no trade-offs, barely any failure modes.', 'symptoms': ul('Ran out of time.', 'Interviewer probes unanswered.'), 'impact': '"Not yet".',
         'investigation': ol('Compare minutes with the plan.'), 'root_cause': 'Drawing felt like progress.', 'mitigation': 'Visible clock.',
         'solution': 'Follow the plan; stop the high-level design at 10 minutes and choose a deep dive.',
         'steps': ol('Clock.', 'Transitions aloud.', 'Rescore.'),
         'code': snippet('Transition phrases (untested)', '''"Before I draw anything, can I ask a few questions?"
"Let me size this quickly."
"That's the high-level picture; I'd like to go deep on the dedupe path because it carries the most risk."
"Let me walk the failure modes."
"To wrap up, the main trade-offs were..."''', 'text', 'untested'),
         'alternatives': ul('Let the interviewer steer.'), 'tradeoffs': 'Less detail on boxes.', 'validation': 'Plan covered.', 'monitoring': 'Mock log.',
         'interview': '"Let me stop the overview here and go deep where the risk is."'},
        {'id': 'sc-probe', 'title': 'The late-events probe', 'industry': 'Interviewing', 'kind': 'Depth', 'context': '"How do you handle GPS events that arrive two minutes late?"', 'architecture': 'Ride analytics.', 'volume': 'One probe.',
         'problem': 'Answering with a tool name.', 'symptoms': ul('Follow-up: "how exactly?"'), 'impact': 'Depth doubted.',
         'investigation': ol('Answer with mechanism.'), 'root_cause': 'Memorised tools.', 'mitigation': 'Practise mechanisms.',
         'solution': 'Event-time windows, a short watermark for speed, corrections for late events to an upsert table, measured delay tail.',
         'steps': ol('Mechanism.', 'Numbers.', 'Trade-off.'),
         'code': snippet('Probe answer (untested)', '''Window by event time; close windows after 10 s for a fast first result;
send late events as corrections to an upsert table so totals become exact;
choose 10 s from the measured delay tail; the trade-off is that consumers must accept updates.''', 'text', 'untested'),
         'alternatives': ul('Long watermark.'), 'tradeoffs': 'Consumer complexity.', 'validation': 'Probe answered.', 'monitoring': 'Probe log.',
         'interview': '"Mechanism first, tool second, trade-off always."'},
        {'id': 'sc-silent', 'title': 'The silent candidate', 'industry': 'Interviewing', 'kind': 'Communication', 'context': 'Candidate thought quietly for long stretches.', 'architecture': 'Design round.', 'volume': '0 check-ins.',
         'problem': 'Interviewer could not follow or steer.', 'symptoms': ul('Long silences.'), 'impact': 'Low communication score.',
         'investigation': ol('Count check-ins.'), 'root_cause': 'Habit of solving alone.', 'mitigation': 'Think aloud.',
         'solution': 'Think aloud; check in every 10 minutes; summarise at each transition.',
         'steps': ol('Practise aloud.', 'Check-ins.'),
         'code': snippet('Check-in phrases (untested)', '''"Is this the level of detail you want, or shall I move on?"
"I'm assuming daily freshness is fine for finance; correct me if not."
"I have about 10 minutes left; I'd like to cover failure modes."''', 'text', 'untested'),
         'alternatives': ul('Write notes silently.'), 'tradeoffs': 'Feels slower.', 'validation': 'Check-ins counted.', 'monitoring': 'Mock log.',
         'interview': '"Shall I go deeper here, or move on?"'},
    ],
    'questions': [
        Q(1, 'E', 'plan', 'Conceptual', 'What is the 45-minute plan?', 'Phases.', 'Requirements 5, estimates 5, design 10, deep dive 12, failures 8, wrap-up 5.', 'Foundations.', 'Design all 45.', 'No plan.', 'Plan.'),
        Q(2, 'E', 'dims', 'Conceptual', 'Name the six rubric dimensions.', 'Six.', 'Requirements, estimation, design, failure modes, trade-offs, communication.', 'Rubric.', 'Tools.', 'Partial rubric.', 'Six.'),
        Q(3, 'E', 'deep', 'Multiple choice', 'Which part should the deep dive cover?', 'Risk.', 'The part with the most risk or the interviewer\'s interest.', 'Design.', 'The easiest part.', 'Safe choices.', 'Risk.', '#lab',
          options=['The riskiest part or the interviewer\'s interest', 'The easiest part', 'The UI', 'Whatever was drawn last'], answer=0),
        Q(4, 'E', 'checkin', 'Conceptual', 'Why check in with the interviewer?', 'Steer.', 'It keeps them with you and lets them steer to what they want to assess.', 'Communication.', 'Wastes time.', 'Silence.', 'Check in.'),
        Q(5, 'I', 'week1', 'Scenario', 'What went wrong in week 1?', 'Timing.', 'Skipped estimates and wrap-up, 28 minutes on design, one question, no trade-offs; 56% of plan.', 'Timing.', 'Wrong tools.', 'Boxes over decisions.', 'Plan.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute plan coverage and phase flags.', 'Timing.', "def timing(m):\n    covered = sum(min(m['minutes'][p], t) for p, t in PLAN)\n    flags = []\n    for p, t in PLAN:\n        got = m['minutes'][p]\n        if got == 0:\n            flags.append(f'skipped {p}')\n        elif got > 1.5 * t:\n            flags.append(f'overran {p} ({got} min vs {t})')\n    return round(100 * covered / sum(t for _, t in PLAN)), flags", 'Practice.', 'Total minutes only.', 'Ignoring skipped phases.', 'Code.', '#lab',
          output='   Rina, week 2       87       4       4       4       2       3       4   hire signal'),
        Q(7, 'I', 'feedback', 'Conceptual', 'Why give only two practice items per mock?', 'Focus.', 'Two specific items change behaviour; long lists do not.', 'Coaching.', 'More is better.', 'Unfocused feedback.', 'Two.'),
        Q(8, 'I', 'probe', 'Scenario', 'Answer the probe: "How do you deduplicate retries at 70k events a second?"', 'Mechanism.', 'Deduplicate on an event id with keyed state and a TTL longer than the retry window; idempotent sink; measure duplicate rate.', 'Depth.', 'Use Kafka.', 'Tool names.', 'Mechanism.', '#scenarios'),
        Q(9, 'A', 'cdc', 'Architecture design', 'Mock: design CDC from an operational database to analytics.', 'Design.', 'Requirements, volumes, log-based CDC, raw change table, merge to current and history, schema change policy, backfill without double counting, monitoring.', 'Mock.', 'Nightly dump.', 'No schema policy.', 'Design.', '#concepts'),
        Q(10, 'A', 'fraud', 'Architecture design', 'Mock: design fraud features for online scoring.', 'Design.', 'Feature definitions shared online and offline, streaming aggregates, point-in-time training data, fallbacks when the store is down, latency budget.', 'Mock.', 'Batch only.', 'Training-serving skew.', 'Design.', '#concepts'),
        Q(11, 'A', 'bank', 'Architecture design', 'Mock: design a lakehouse for regulatory reporting.', 'Design.', 'Quality gates with quarantine, reconciliation, bitemporal history, controls, lineage; deep dive on reproducibility.', 'Mock.', 'Spreadsheets.', 'Overwriting history.', 'Design.', '#concepts'),
        Q(12, 'A', 'assistant', 'Architecture design', 'Mock: design an enterprise knowledge assistant.', 'Design.', 'Limits, request maths, permission-aware retrieval, current versions, section chunks, cite or refuse, evaluation gate.', 'Mock.', 'Biggest model.', 'No evaluation.', 'Design.', '#concepts'),
        Q(13, 'X', 'routine', 'Open-ended', 'Design a four-week mock routine with a partner.', 'Routine.', 'Two mocks a week, alternate roles, rotate prompts, rubric scores and two practice items logged, review progress weekly.', 'Practice.', 'Read more.', 'No partner.', 'Routine.', '#lab'),
        Q(14, 'X', 'interviewer', 'Open-ended', 'What do you learn by playing the interviewer?', 'Perspective.', 'What good answers look like, how probes reveal depth, how timing feels from outside; better self-assessment.', 'Practice.', 'Nothing.', 'Only being interviewed.', 'Swap.', '#concepts'),
        Q(15, 'X', 'capstone', 'Open-ended', 'Which capstones give you deep-dive material for which prompts?', 'Mapping.', 'Banking to the regulatory lakehouse; real-time to clickstream and fraud; metadata framework to CDC; RAG to the assistant.', 'Synthesis.', 'None.', 'Unused capstones.', 'Map.', '#concepts'),
    ],
    'mistakes': [
        M('Drawing for half the round', 'Feels productive.', 'No depth or failures.', 'Stop at 10 minutes.', 'None.'),
        M('Tool names as answers', 'Familiar.', 'Depth doubted.', 'Mechanism, then tool.', 'None.'),
        M('Silent thinking', 'Concentration.', 'Interviewer lost.', 'Think aloud.', 'Brief pauses.'),
        M('Skipping failure modes', 'Time.', 'Seniority not shown.', 'Reserve 8 minutes.', 'None.'),
        M('Practising without scoring', 'Informal.', 'No progress measure.', 'Rubric every mock.', 'None.'),
        M('Long feedback lists', 'Thorough.', 'Nothing changes.', 'Two items.', 'None.')],
    'decision': {'intro': 'What to practise next, from the lowest score.', 'rows': [
        ('Requirements low', 'Five questions before drawing', 'Criteria first.'),
        ('Estimation low', 'One estimate aloud every mock', 'Numbers.'),
        ('Failure modes low', 'Walk five failure types', 'Seniority.'),
        ('Communication low', 'Check in every 10 minutes', 'Steering.')]},
    'assessment': {
        'quiz': [
            Z('Week1', 'Plan coverage in week 1?', ['56%', '87%', '100%', '45%'], 'Timing.'),
            Z('Overrun', 'Minutes week 1 spent on high-level design?', ['28', '10', '14', '12'], 'Boxes.'),
            Z('Week2', 'Verdict in week 2?', ['Hire signal', 'Not yet', 'Strong hire signal', 'No decision'], 'Progress.'),
            Z('Focus', 'Week 2 practice items?', ['Failure modes and trade-offs', 'Requirements and estimation', 'Design and communication', 'None'], 'Lowest scores.'),
            Z('Deep', 'Minutes planned for the deep dive?', ['12', '5', '8', '10'], 'Plan.'),
            Z('Week3', 'Week 3 dimension scores?', ['All 4', 'All 3', 'Mixed 2-4', 'All 2'], 'Strong.')],
        'assignment': '<p>Run four mocks with a partner on four different prompts from the bank, scoring each with the lab. Log the scores and the two practice items after each, and show your progression. Play the interviewer at least twice.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: four scored mocks 4, practice items acted on 3, interviewer notes 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Use the 45-minute plan.', 'Score six dimensions.', 'Two practice items per mock.', 'Deep dive where the risk is.', 'Mechanism, then tool, then trade-off.', 'Check in every 10 minutes.'],
        'terms': [('Mock', 'Practice interview.'), ('Probe', 'Depth follow-up.'), ('Rubric', 'Scoring dimensions.'), ('Deep dive', 'One part in detail.'), ('Check-in', 'Steering question.')],
        'configs': [('PLAN', 'mock.py', 'Minutes per phase'), ('rubric', 'mock.py', 'Six dimensions'), ('feedback', 'mock.py', 'Two items'), ('PROMPTS', 'mock.py', 'Prompts and probes')],
        'practices': ['Two mocks a week.', 'Swap roles.', 'Log scores.', 'Rotate prompts.'],
        'talking': ['Let me size this quickly.', 'I will go deep where the risk is.', 'Shall I go deeper or move on?']},
    'references': [
        {'title': 'Alex Xu: System Design Interview, a framework for system design interviews', 'url': 'https://bytebytego.com/courses/system-design-interview/a-framework-for-system-design-interviews', 'version': '2020', 'note': 'Interview structure.'},
        {'title': 'Martin Kleppmann: Designing Data-Intensive Applications', 'url': 'https://dataintensive.net/', 'version': '1st edition', 'note': 'Depth for probes.'},
        {'title': 'Google re:Work: structured interviewing', 'url': 'https://rework.withgoogle.com/guides/hiring-use-structured-interviewing/steps/introduction/', 'version': 'current', 'note': 'Rubrics and fairness.'},
        {'title': 'Tyler Akidau et al.: Streaming Systems', 'url': 'https://www.oreilly.com/library/view/streaming-systems/9781491983867/', 'version': '2018', 'note': 'Late data probes.'}],
}
