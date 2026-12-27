"""Chapter: Interviews for senior, lead and principal data engineers (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/interview_de (Python standard library).
Sample answers are fictional; the signal checker is a practice aid, not a hiring tool.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'interview-senior-lead-de',
    'title': 'Interviews: Senior, Lead and Principal Data Engineer',
    'description': 'What separates senior, lead and principal answers, the rounds you will face, and a checker that '
                   'shows which signals your answers carry.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Modules on pipelines, modelling, streaming and quality.', 'Capstone guide.'],
    'objectives': [
        'Describe the usual rounds for senior, lead and principal data engineering roles.',
        'Name the signals interviewers look for at each level.',
        'Score your own answers for those signals and remove vague language.',
        'Turn a senior answer into a lead or principal answer without inventing anything.',
        'Prepare stories and technical answers from your capstone and your work.',
    ],
    'why': '<p>Senior, lead and principal interviews ask similar questions; what changes is what a good answer contains. A senior answer shows you can build correctly: clarified requirements, numbers, trade-offs, failure handling, tests, and what you personally did. A lead answer adds measured impact and influence on other people. A principal answer adds strategy: patterns across the organisation and investments over years.</p>'
           '<p>The lab checks four answers to "tell me about a pipeline that failed in production". Answer A uses five vague words and no numbers, and reaches no level. Answer B, 76 words, carries all six senior signals. Answer C adds two sentences, one with a measured result (incident time from 6 hours to 20 minutes) and one about a standard, reviews and mentoring, and reaches lead. Answer D adds an organisation-wide pattern and a roadmap investment, and reaches principal.</p>',
    'roles': ['Senior Data Engineer', 'Lead Data Engineer', 'Principal Data Engineer', 'Staff Data Engineer'],
    'outcomes': ['A level-aware answer pattern.', 'Six practised stories.', 'A checked answer bank.'],
    'concepts': {
        'simple': ul(
            '<strong>Signal</strong>: something in an answer that shows a skill, such as a number, a trade-off or a test.',
            '<strong>Senior signals</strong>: clarify, numbers, trade-off, failure handling, quality, ownership.',
            '<strong>Lead signals</strong>: measured impact and influence on others.',
            '<strong>Principal signals</strong>: strategy across teams and years.',
            '<strong>Vague language</strong>: words like "scalable", "robust" or "best practices" with no evidence behind them.'),
        'intermediate': '''
<p><strong>The usual rounds.</strong> A coding round (SQL and Python on data problems), a data modelling round, a pipeline or system design round, a behavioural round on past work, and for lead and principal roles a leadership or architecture round. Principal loops often include a written exercise or a presentation of past work.</p>
<p><strong>"I", not "we".</strong> Interviewers need to know what you did. Answer A said "we" twice and "I" never. Use "we" for the team\'s result and "I" for your decisions and actions.</p>
<p><strong>Numbers anchor credibility.</strong> "40 GB a day from 12 sources, by 7 am" makes the problem real and lets the interviewer judge your choices.</p>''',
        'advanced': '''
<p><strong>Moving up a level.</strong> From B to C, the only changes were a measured result and a sentence about influence: writing a standard, reviewing it with other teams, mentoring two engineers. From C to D: noticing that 30% of incidents shared a cause and proposing a platform investment with principles. Prepare these sentences from your real work; never invent them.</p>
<p><strong>Design rounds.</strong> Start with requirements and numbers, sketch the simplest design that works, then walk failure modes (late data, duplicates, schema change, reprocessing), quality checks and cost. Lead candidates explain how teams would adopt it; principal candidates explain how it fits the platform and what they would not build.</p>
<p><strong>Coding rounds.</strong> Talk through the approach, state assumptions on nulls and duplicates, test with a small example, and mention complexity. Window functions, deduplication, sessionisation and slowly changing dimensions come up often.</p>''',
        'architect': '''
<p><strong>Principal loops.</strong> Expect "what would you change about our platform?", "what is a technical decision you reversed?" and "how did you change how many teams work?". Good answers show judgement: what you chose not to do, what evidence changed your mind, how you made adoption easy.</p>
<p><strong>Calibrate the level you apply for.</strong> Applying for principal with senior stories fails; so does applying for senior with only strategy and no hands-on detail. Every level needs the senior signals.</p>
<p><strong>Use your capstones.</strong> A capstone with decision records, tests and a cost estimate gives you a design story, a failure story and a trade-off story you can tell in detail.</p>''',
    },
    'diagrams': [
        {'id': 'levels', 'title': 'Signals by level',
         'caption': 'Each level keeps the signals below it.',
         'svg': '''<svg viewBox="0 0 660 160" role="img" aria-labelledby="il-t il-d" class="dg">
<title id="il-t">Interview signals by level</title>
<desc id="il-d">Senior: clarify, numbers, trade-off, failure handling, quality, ownership. Lead adds measured impact and influence. Principal adds strategy across teams and years.</desc>
<rect class="dg-box" x="10" y="100" width="640" height="50"/><text class="dg-txt" x="20" y="130">senior: clarify, numbers, trade-off, failure, quality, ownership</text>
<rect class="dg-box" x="110" y="55" width="440" height="40"/><text class="dg-txt" x="120" y="80">lead: + measured impact, influence</text>
<rect class="dg-acc" x="210" y="10" width="240" height="40"/><text class="dg-txt" x="220" y="35">principal: + strategy</text></svg>'''},
        {'id': 'answers', 'title': 'Four answers to one question',
         'caption': 'Levels reached in the lab.',
         'svg': '''<svg viewBox="0 0 660 120" role="img" aria-labelledby="ia-t ia-d" class="dg">
<title id="ia-t">Answer levels</title>
<desc id="ia-d">Answer A: 29 words, vague, below senior. B: 76 words, senior. C: 98 words, lead. D: 123 words, principal.</desc>
<rect class="dg-box" x="10" y="20" width="150" height="80"/><text class="dg-txt" x="20" y="46">A: 29 words</text><text class="dg-mut" x="20" y="74">below senior</text>
<rect class="dg-box" x="175" y="20" width="150" height="80"/><text class="dg-txt" x="185" y="46">B: 76 words</text><text class="dg-mut" x="185" y="74">senior</text>
<rect class="dg-box" x="340" y="20" width="150" height="80"/><text class="dg-txt" x="350" y="46">C: 98 words</text><text class="dg-mut" x="350" y="74">lead</text>
<rect class="dg-acc" x="505" y="20" width="150" height="80"/><text class="dg-txt" x="515" y="46">D: 123 words</text><text class="dg-mut" x="515" y="74">principal</text></svg>'''},
    ],
    'lab': {
        'goal': 'Check four answers for level signals and vague language, and see which sentences move an answer from senior to lead.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>signals.py</code> defines nine signals as patterns, the signals each level needs, a vague-word list, a we/I counter and four fictional answers to one question.</p>',
        'steps': [
            '<strong>Run</strong> <code>python interview_lab.py</code> and read why each answer reaches its level.',
            '<strong>Paste</strong> one of your own answers into <code>ANSWERS</code> and check it.',
            '<strong>Rewrite</strong> it with real numbers and decisions until it reaches the level you apply for.',
            '<strong>Ask</strong> a colleague to judge both versions without the checker. Do they agree?',
        ],
        'code': [
            tested('signals.py: patterns, levels, samples', 'interview_de/signals.py'),
            tested('interview_lab.py', 'interview_de/interview_lab.py', 'interview_de/interview_lab'),
            tested('test_signals.py', 'interview_de/test_signals.py'),
            snippet('Deduplication question from a coding round (untested)', '''-- keep the latest version of each order
SELECT * FROM (
  SELECT o.*, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC, ingest_id DESC) AS rn
  FROM raw_orders o
) WHERE rn = 1;
-- say: ties broken by ingest_id; nulls in updated_at sort last in this engine, check yours''', 'sql', 'untested'),
        ],
        'verify': ul('A: below senior, five vague words, we/I 2/0.', 'B: senior; next needs impact and influence.', 'C: lead; next needs strategy.', 'D: principal.'),
        'extend': ul('Add signals for cost awareness and security.', 'Build a bank of ten answers and track their levels over time.'),
    },
    'scenarios': [
        {'id': 'sc-vague', 'title': 'The candidate who said "scalable" nine times', 'industry': 'Interviewing', 'kind': 'Behavioural', 'context': 'A strong engineer failed a senior loop.', 'architecture': 'Behavioural round.', 'volume': 'Five answers.',
         'problem': 'Answers had no numbers, no decisions, only "we".', 'symptoms': ul('Feedback: "could not assess depth".'), 'impact': 'Rejected despite real experience.',
         'investigation': ol('Run answers through the checker.'), 'root_cause': 'Unprepared stories.', 'mitigation': 'Practise.',
         'solution': 'Rewrite six stories with requirements, numbers, a trade-off, a failure, a test and "I" decisions.',
         'steps': ol('Pick stories.', 'Add facts.', 'Check signals.', 'Rehearse aloud.'),
         'code': snippet('Story template (untested)', '''Situation: what, how big (numbers), what mattered (requirements).
Decision: what I chose, instead of what, at what cost.
Failure: what broke and how I recovered.
Proof: the test or check that showed it worked.
Result: the measured change.
Influence (lead+): who else changed how they work.''', 'text', 'untested'),
         'alternatives': ul('More technical study.'), 'tradeoffs': 'Preparation time.', 'validation': 'Signals present.', 'monitoring': 'Mock feedback.',
         'interview': '"I, numbers, trade-off, failure, proof, result."'},
        {'id': 'sc-design', 'title': 'The design round that ran out of time', 'industry': 'Interviewing', 'kind': 'System design', 'context': 'Candidate spent 30 minutes on tools.', 'architecture': 'Pipeline design round.', 'volume': '45 minutes.',
         'problem': 'No failure modes or quality discussed.', 'symptoms': ul('Interviewer had to prompt.'), 'impact': 'Mid-level rating.',
         'investigation': ol('Review timing.'), 'root_cause': 'No structure.', 'mitigation': 'Timebox.',
         'solution': 'Requirements 5 min, simple design 10, failures and quality 15, cost and evolution 10, questions 5.',
         'steps': ol('Practise with a timer.'),
         'code': snippet('Design round plan (untested)', '''00-05  requirements, numbers, what "done" means
05-15  simplest design that works
15-30  late data, duplicates, schema change, reprocessing, quality checks
30-40  cost, monitoring, how it evolves
40-45  questions''', 'text', 'untested'),
         'alternatives': ul('Free-form.'), 'tradeoffs': 'Less depth on tools.', 'validation': 'All phases covered.', 'monitoring': 'Mock timings.',
         'interview': '"Failure modes are where seniority shows."'},
        {'id': 'sc-principal', 'title': 'Senior stories in a principal loop', 'industry': 'Interviewing', 'kind': 'Calibration', 'context': 'Candidate applied for principal.', 'architecture': 'Architecture round.', 'volume': 'Four rounds.',
         'problem': 'Excellent hands-on stories, no organisation-wide view.', 'symptoms': ul('Down-levelled offer.'), 'impact': 'Senior offer instead.',
         'investigation': ol('Map stories to levels.'), 'root_cause': 'No strategy stories prepared.', 'mitigation': 'Accept, or prepare.',
         'solution': 'Prepare stories of cross-team patterns, investments, reversed decisions and adoption.',
         'steps': ol('Find patterns in your work.', 'Quantify.', 'Rehearse.'),
         'code': snippet('Principal story prompts (untested)', '''- A pattern you saw across teams, and the evidence.
- An investment you proposed, its case and what happened.
- A decision you reversed, and what changed your mind.
- Something you chose NOT to build, and why.''', 'text', 'untested'),
         'alternatives': ul('Apply at lead level.'), 'tradeoffs': 'Preparation.', 'validation': 'Strategy signal present.', 'monitoring': 'Mock feedback.',
         'interview': '"Principal answers show judgement across teams and years."'},
    ],
    'questions': [
        Q(1, 'E', 'signals', 'Conceptual', 'Name the six senior signals.', 'Six.', 'Clarify, numbers, trade-off, failure handling, quality, ownership.', 'Foundations.', 'Tool names.', 'Buzzwords.', 'Signals.'),
        Q(2, 'E', 'we', 'Conceptual', 'Why say "I" in behavioural answers?', 'Ownership.', 'Interviewers need your decisions and actions; "we" hides them.', 'Behavioural.', 'Modesty.', 'Only "we".', 'I.'),
        Q(3, 'E', 'vague', 'Multiple choice', 'Which phrase weakens an answer most?', 'Vague.', '"A robust, scalable pipeline using best practices."', 'Behavioural.', 'Numbers.', 'Buzzwords.', 'Evidence.', '#lab',
          options=['A robust, scalable pipeline using best practices', '40 GB a day from 12 sources by 7 am', 'I chose merge over append', 'A reconciliation test against source counts'], answer=0),
        Q(4, 'E', 'rounds', 'Conceptual', 'Which rounds are typical?', 'Rounds.', 'Coding, data modelling, pipeline or system design, behavioural; leadership or architecture for lead and principal.', 'Process.', 'Only coding.', 'Unprepared rounds.', 'Rounds.'),
        Q(5, 'I', 'lead', 'Scenario', 'What moved answer B to lead?', 'Two sentences.', 'A measured result (6 hours to 20 minutes) and influence (standard, reviews, mentoring).', 'Levels.', 'Longer answer.', 'Invented results.', 'Impact.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Find the level an answer reaches.', 'Ordered levels.', "def level(answer):\n    have = found(answer)\n    reached, need = 'below senior', []\n    for name, required in LEVELS:\n        missing = [r for r in required if r not in have]\n        if missing:\n            need = missing\n            break\n        reached = name\n    return reached, need", 'Practice.', 'Count words.', 'Skipping levels.', 'Code.', '#lab',
          output='   C: lead          words  98  we/I 1/4  next needs: strategy'),
        Q(7, 'I', 'dedupe', 'Scenario', 'Write SQL to keep the latest row per key and explain tie-breaks.', 'Window.', 'ROW_NUMBER over key ordered by update time and a tie-breaker; keep rank 1; mention nulls.', 'Coding round.', 'DISTINCT.', 'Ignoring ties.', 'Window.', '#lab'),
        Q(8, 'I', 'design', 'Scenario', 'How do you structure a 45-minute pipeline design round?', 'Timebox.', 'Requirements, simple design, failures and quality, cost and evolution, questions.', 'Design round.', 'Start with tools.', 'No structure.', 'Plan.', '#scenarios'),
        Q(9, 'A', 'failure', 'Scenario', 'Answer: "Tell me about a pipeline that failed in production."', 'Story.', 'Context with numbers, your design, the failure, the fix with trade-off, the test that proves it, the measured result, influence.', 'Behavioural.', 'Blame others.', 'No proof.', 'Story.', '#lab'),
        Q(10, 'A', 'tradeoff', 'Scenario', 'Answer: "When would you choose merge over append?"', 'Trade-off.', 'When re-sends or updates happen and the key is stable; merge costs slower writes; append with downstream dedupe suits immutable events.', 'Technical.', 'Always merge.', 'No trade-off.', 'Depends.', '#concepts'),
        Q(11, 'A', 'influence', 'Scenario', 'Answer: "How did you raise engineering standards?"', 'Influence.', 'A concrete standard, why, how it was reviewed, adoption made easy through templates or CI, measured effect.', 'Lead.', 'Wrote a wiki.', 'No adoption.', 'Influence.', '#concepts'),
        Q(12, 'A', 'reverse', 'Scenario', 'Answer: "Tell me about a decision you reversed."', 'Judgement.', 'Original evidence, what changed, cost of reversing, how you communicated it, what you learned.', 'Principal.', 'Never reversed.', 'Defensiveness.', 'Judgement.', '#concepts'),
        Q(13, 'X', 'platform', 'Architecture design', 'Answer: "What would you change about our data platform in your first year?"', 'Strategy.', 'Ask about pain and goals first; propose a listening period, then two or three bets with evidence, success measures and what you would not do.', 'Principal.', 'Rewrite everything.', 'Solutions before listening.', 'Strategy.', '#concepts'),
        Q(14, 'X', 'prepare', 'Open-ended', 'Plan your preparation for a lead loop in four weeks.', 'Plan.', 'Six stories checked for signals, two design mocks a week, coding practice on windows and dedupe, a capstone walkthrough.', 'Preparation.', 'Cram tools.', 'No mocks.', 'Plan.', '#scenarios'),
        Q(15, 'X', 'calibrate', 'Open-ended', 'Which level should you apply for?', 'Evidence.', 'The highest level whose signals your real stories show consistently, checked by mocks with experienced interviewers.', 'Career.', 'The highest title.', 'Mismatched stories.', 'Calibrate.', '#concepts'),
    ],
    'mistakes': [
        M('Vague words without evidence', 'Sounds confident.', 'Cannot assess depth.', 'Numbers and decisions.', 'None.'),
        M('Only "we"', 'Team spirit.', 'Ownership unclear.', '"I" for decisions.', 'Team results.'),
        M('Tools first in design rounds', 'Familiar.', 'No time for failures.', 'Requirements first.', 'None.'),
        M('Inventing impact numbers', 'Pressure.', 'Credibility lost when probed.', 'Use real, approximate numbers.', 'None.'),
        M('Senior stories for principal roles', 'Comfortable.', 'Down-levelled.', 'Strategy stories.', 'None.'),
        M('No practice aloud', 'Reading feels enough.', 'Rambling answers.', 'Mocks.', 'None.')],
    'decision': {'intro': 'What to add to an answer, by target level.', 'rows': [
        ('Senior', 'Requirements, numbers, trade-off, failure, test, "I"', 'Correct building.'),
        ('Lead', 'Measured result and influence on others', 'Multiplying effect.'),
        ('Principal', 'Cross-team pattern and investment', 'Organisation view.'),
        ('Any level', 'Remove vague words', 'Evidence.')]},
    'assessment': {
        'quiz': [
            Z('A', 'Level of answer A?', ['Below senior', 'Senior', 'Lead', 'Principal'], 'Vague.'),
            Z('B', 'What did B need for lead?', ['Impact and influence', 'Strategy', 'Numbers', 'Clarify'], 'Next level.'),
            Z('Impact', 'Measured result in C?', ['6 hours to 20 minutes', '40 GB a day', '12 sources', '30% of incidents'], 'Impact.'),
            Z('D', 'Signal unique to D?', ['Strategy', 'Failure', 'Quality', 'Ownership'], 'Principal.'),
            Z('Vague', 'Vague words in A?', ['5', '0', '2', '9'], 'Buzzwords.'),
            Z('We', 'we/I count in A?', ['2/0', '1/3', '1/5', '0/2'], 'Ownership.')],
        'assignment': '<p>Write six stories from your work or capstone: a design, a failure, a trade-off, a quality improvement, an influence story and (for principal) a strategy story. Check each with the lab, rewrite until it reaches your target level, and rehearse each aloud in under three minutes.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: six stories 6, signals reached 2, rehearsal notes 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Same questions, different answers by level.', 'Senior: six signals.', 'Lead: impact and influence.', 'Principal: strategy.', '"I" for decisions.', 'Numbers beat adjectives.'],
        'terms': [('Signal', 'Evidence of a skill.'), ('Ownership', 'Your decisions.'), ('Impact', 'Measured result.'), ('Influence', 'Changing how others work.'), ('Calibration', 'Matching level to evidence.')],
        'configs': [('SIGNALS', 'signals.py', 'Patterns'), ('LEVELS', 'signals.py', 'Required signals'), ('VAGUE', 'signals.py', 'Words to remove'), ('we_ratio', 'signals.py', 'Ownership check')],
        'practices': ['Six stories, checked.', 'Two mocks a week.', 'Timebox design rounds.', 'Use real numbers.'],
        'talking': ['I, numbers, trade-off, failure, proof, result.', 'Failure modes show seniority.', 'Principal is judgement across teams.']},
    'references': [
        {'title': 'Will Larson: Staff Engineer', 'url': 'https://staffeng.com/book', 'version': '2021', 'note': 'Staff and principal roles.'},
        {'title': 'Tanya Reilly: The Staff Engineer\'s Path', 'url': 'https://www.oreilly.com/library/view/the-staff-engineers/9781098118723/', 'version': '2022', 'note': 'Influence beyond the team.'},
        {'title': 'Joe Reis and Matt Housley: Fundamentals of Data Engineering', 'url': 'https://www.oreilly.com/library/view/fundamentals-of-data/9781098108298/', 'version': '2022', 'note': 'Technical breadth.'},
        {'title': 'Martin Kleppmann: Designing Data-Intensive Applications', 'url': 'https://dataintensive.net/', 'version': '1st edition', 'note': 'Design round depth.'}],
}
