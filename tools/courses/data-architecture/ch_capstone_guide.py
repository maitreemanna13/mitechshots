"""Chapter: How the capstones work and how they are assessed (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/capstone_guide (Python standard library).
Submissions and scores are fictional teaching material.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-guide',
    'title': 'Capstone Guide: Deliverables, Rubric and Assessment',
    'description': 'How the six capstones work: the eleven deliverables, the weighted rubric, the hard gates and how '
                   'to spend limited time.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 25,
    'prerequisites': ['Modules 1 to 19, or equivalent experience.'],
    'objectives': [
        'List the eleven deliverables every capstone needs and what "adequate" looks like for each.',
        'Explain the weighted rubric and the five hard gates.',
        'Grade sample submissions and see why code-only and slides-only submissions fail.',
        'Plan limited time to raise a grade: fix gates first, then the best points per hour.',
        'Use moderation when two reviewers disagree.',
    ],
    'why': '<p>A capstone is where the course stops being chapters and becomes a piece of work you can show. Interviewers and promotion panels rarely ask "do you know Delta Lake?"; they ask "show me something you designed, and defend it". The six capstones in this module are built for that conversation.</p>'
           '<p>This chapter explains how they are assessed, so you can plan your effort. The lab grades three fictional submissions. A code-first submission with an excellent pipeline and tests scores 58 and fails two gates: its decision records and security design are weak. A slides-first submission with polished documents scores 62 and fails on score, because almost nothing runs. A balanced submission, good but not dazzling everywhere, scores 75 and passes. Twenty more hours, spent gates first, takes it to 86.5 and a distinction.</p>',
    'roles': ['Senior Data Engineer', 'Lead Data Engineer', 'Data Architect', 'Data Engineering Manager'],
    'outcomes': ['A capstone plan with all eleven deliverables.', 'A self-assessment against the rubric.', 'A time plan for improvement.'],
    'concepts': {
        'simple': ul(
            '<strong>Capstone</strong>: an end-to-end project that brings the course together, from problem to presentation.',
            '<strong>Deliverable</strong>: one piece of the submission, such as an architecture diagram, decision records, pipeline code or a cost estimate.',
            '<strong>Rubric</strong>: the scoring guide; each deliverable is scored 0 (missing) to 4 (excellent) and weighted.',
            '<strong>Gate</strong>: a deliverable that must be at least adequate, or the submission fails whatever its total.',
            '<strong>Moderation</strong>: a second look when reviewers disagree, before a grade is released.'),
        'intermediate': '''
<p><strong>The eleven deliverables.</strong> Problem statement and success measures; requirements (functional and non-functional); architecture diagram and component choices; at least three decision records; data model and contracts; working pipeline code; automated tests and data quality checks; security, privacy and governance design; cost estimate with ranges; runbook, monitoring and recovery plan; and a ten-minute executive presentation.</p>
<p><strong>Weights.</strong> Architecture and pipeline carry 12 each; decision records, data model, tests and security 10 each; requirements and presentation 8; cost and operations 7; problem statement 6. They sum to 100. Pass is 65; distinction 85.</p>
<p><strong>Gates.</strong> Problem, requirements, architecture, decision records and security must each be at least adequate (2 of 4). An architect who cannot explain the problem, the decisions or the security design has not shown architecture, however good the code is.</p>''',
        'advanced': '''
<p><strong>Why both extremes fail.</strong> The code-first submission lost 7.5 points each on decision records and security, and 7 on a missing cost estimate; it fails two gates. The slides-first submission lost 10 on tests and 9 on the pipeline. Each is a familiar profile: the strong engineer who has not yet practised architecture writing, and the presenter whose design has not met real data.</p>
<p><strong>Spending limited time.</strong> With 20 hours, fix gates first, then pick the step with the best weighted points per hour. Decision records (3 hours a level, weight 10) and the problem statement (2 hours, weight 6) are cheap points; another level of pipeline code costs 10 hours for 3 points.</p>
<p><strong>Gaming the rubric.</strong> Greedy points per hour took the slides-first submission to a pass while its tests stayed at zero. A rubric is a guide, not a target: reviewers should comment on any deliverable left at zero, and you should not leave one there.</p>''',
        'architect': '''
<p><strong>Moderation.</strong> Two reviewers scored the same balanced submission; one rated the decision records weak (1), which fails a gate and moves the result from pass to fail. Any spread of two levels or more on a deliverable triggers moderation: both reviewers read it again against the level descriptors and agree.</p>
<p><strong>Level descriptors.</strong> "Adequate" decision records state the context, options, decision and consequences. "Good" ones add evidence and the trade-offs accepted. "Excellent" ones show what would make you revisit the decision.</p>
<p><strong>Portfolio use.</strong> A capstone that passes every gate is a portfolio piece: a repository, a diagram, three decision records and a ten-minute talk that you can bring to an interview.</p>''',
    },
    'diagrams': [
        {'id': 'deliverables', 'title': 'Eleven deliverables, five gates',
         'caption': 'Gate deliverables are highlighted; weights in brackets.',
         'svg': '''<svg viewBox="0 0 660 200" role="img" aria-labelledby="cg-t cg-d" class="dg">
<title id="cg-t">Capstone deliverables</title>
<desc id="cg-d">Gates: problem 6, requirements 8, architecture 12, decision records 10, security 10. Other deliverables: data model 10, pipeline 12, tests 10, cost 7, operations 7, presentation 8. Weights sum to 100.</desc>
<rect class="dg-acc" x="10" y="10" width="120" height="40"/><text class="dg-txt" x="18" y="35">problem (6)</text>
<rect class="dg-acc" x="140" y="10" width="120" height="40"/><text class="dg-txt" x="148" y="35">requirements (8)</text>
<rect class="dg-acc" x="270" y="10" width="120" height="40"/><text class="dg-txt" x="278" y="35">architecture (12)</text>
<rect class="dg-acc" x="400" y="10" width="120" height="40"/><text class="dg-txt" x="408" y="35">ADRs (10)</text>
<rect class="dg-acc" x="530" y="10" width="120" height="40"/><text class="dg-txt" x="538" y="35">security (10)</text>
<rect class="dg-box" x="10" y="80" width="120" height="40"/><text class="dg-txt" x="18" y="105">data model (10)</text>
<rect class="dg-box" x="140" y="80" width="120" height="40"/><text class="dg-txt" x="148" y="105">pipeline (12)</text>
<rect class="dg-box" x="270" y="80" width="120" height="40"/><text class="dg-txt" x="278" y="105">tests (10)</text>
<rect class="dg-box" x="400" y="80" width="120" height="40"/><text class="dg-txt" x="408" y="105">cost (7)</text>
<rect class="dg-box" x="530" y="80" width="120" height="40"/><text class="dg-txt" x="538" y="105">operations (7)</text>
<rect class="dg-box" x="270" y="140" width="120" height="40"/><text class="dg-txt" x="278" y="165">presentation (8)</text>
<text class="dg-mut" x="10" y="190">gates must score at least 2 of 4</text></svg>'''},
        {'id': 'profiles', 'title': 'Three submission profiles',
         'caption': 'Scores and results from the lab.',
         'svg': '''<svg viewBox="0 0 660 130" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Submission profiles</title>
<desc id="cp-d">Code-first scores 58 and fails the decision records and security gates. Slides-first scores 62 and fails on score. Balanced scores 75 and passes; 20 more hours take it to 86.5, a distinction.</desc>
<rect class="dg-box" x="10" y="10" width="200" height="110"/><text class="dg-txt" x="20" y="36">code-first: 58</text><text class="dg-mut" x="20" y="62">fails gates:</text><text class="dg-mut" x="20" y="84">ADRs, security</text>
<rect class="dg-box" x="230" y="10" width="200" height="110"/><text class="dg-txt" x="240" y="36">slides-first: 62</text><text class="dg-mut" x="240" y="62">fails on score:</text><text class="dg-mut" x="240" y="84">no tests, weak code</text>
<rect class="dg-acc" x="450" y="10" width="200" height="110"/><text class="dg-txt" x="460" y="36">balanced: 75</text><text class="dg-mut" x="460" y="62">pass; +20 hours</text><text class="dg-mut" x="460" y="84">86.5 distinction</text>
<line class="dg-line" x1="210" y1="65" x2="230" y2="65"/><line class="dg-line" x1="430" y1="65" x2="450" y2="65"/></svg>'''},
    ],
    'lab': {
        'goal': 'Grade three capstone submissions with a weighted rubric and hard gates, plan 20 hours of improvement for each, and spot where reviewers must moderate.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>capstone.py</code> holds the eleven deliverables with weights and gate flags, three fictional submissions scored 0 to 4, a grading function, a greedy improvement planner and a reviewer-spread check.</p>',
        'steps': [
            '<strong>Run</strong> <code>python capstone_lab.py</code> and read why each submission got its result.',
            '<strong>Score</strong> your own capstone plan honestly and add it to <code>SUBMISSIONS</code>.',
            '<strong>Change</strong> the planner so no deliverable may stay at zero. What does slides-first spend its hours on now?',
            '<strong>Make</strong> tests a gate and re-grade.',
        ],
        'code': [
            tested('capstone.py: rubric, gates and planner', 'capstone_guide/capstone.py'),
            tested('capstone_lab.py', 'capstone_guide/capstone_lab.py', 'capstone_guide/capstone_lab'),
            tested('test_capstone.py', 'capstone_guide/test_capstone.py'),
            snippet('Suggested repository layout (untested)', '''capstone/
  README.md                  problem, success measures, how to run
  docs/requirements.md
  docs/architecture.md       diagram plus component choices
  docs/adr/0001-*.md         at least three decision records
  docs/security.md
  docs/cost.md               ranges, assumptions
  docs/runbook.md
  src/                       pipeline code
  tests/                     unit tests and data quality checks
  slides/                    ten-minute presentation''', 'text', 'untested'),
        ],
        'verify': ul('code-first 58.0, fail (gate) on adrs and security.', 'slides-first 62.0, fail (score).', 'balanced 75.0 pass; with 20 hours 86.5 distinction.', 'Reviewer B rates ADRs 1: 69.8, fail (gate); moderation flagged.'),
        'extend': ul('Add level descriptors for every deliverable and score with them.', 'Add a third reviewer and use the median.'),
    },
    'scenarios': [
        {'id': 'sc-engineer', 'title': 'The strong engineer who fails a gate', 'industry': 'Banking', 'kind': 'Assessment', 'context': 'A senior engineer submitted excellent code and tests.', 'architecture': 'Batch risk pipeline.', 'volume': 'One submission.',
         'problem': 'Decision records were one line each; no security design.', 'symptoms': ul('Score 58.', 'Two gates failed.'), 'impact': 'Fail despite strong code.',
         'investigation': ol('Read the rubric.', 'Compare with gates.'), 'root_cause': 'Treated the capstone as a coding exercise.', 'mitigation': 'Resubmission allowed.',
         'solution': 'Write three proper decision records and a security design: 8 hours lifts the gates; 20 hours reaches 71, a pass.',
         'steps': ol('Fix ADRs.', 'Write security design.', 'Add the problem statement.'),
         'code': snippet('Decision record skeleton (untested)', '''# ADR 0002: Store risk results in Delta tables, not the warehouse
Context: daily risk run, 40m rows, regulators need two years of history.
Options: warehouse tables; Delta tables on object storage; both.
Decision: Delta tables, with a curated warehouse copy for finance.
Consequences: cheaper history and time travel; one more copy to reconcile.
Revisit if: warehouse storage cost drops below object storage plus compute.''', 'markdown', 'untested'),
         'alternatives': ul('Argue the rubric is unfair.'), 'tradeoffs': 'Writing time.', 'validation': 'Gates pass.', 'monitoring': 'Self-assessment.',
         'interview': '"Code shows I can build; decision records show I can choose."'},
        {'id': 'sc-slides', 'title': 'The polished deck with nothing running', 'industry': 'Retail', 'kind': 'Assessment', 'context': 'A submission with excellent documents and presentation.', 'architecture': 'Streaming design.', 'volume': 'One submission.',
         'problem': 'Pipeline barely ran; no tests.', 'symptoms': ul('Score 62.', 'Reviewer could not run it.'), 'impact': 'Fail on score.',
         'investigation': ol('Try to run.', 'Count tests.'), 'root_cause': 'Design never met real data.', 'mitigation': 'Resubmission.',
         'solution': 'Build a thin working slice with tests and a data quality check before polishing more documents.',
         'steps': ol('Thin slice.', 'Tests.', 'Run instructions.'),
         'code': snippet('Run instructions (untested)', '''python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python src/generate_sample.py --rows 10000
python src/pipeline.py --date 2026-12-01
python -m pytest tests''', 'bash', 'untested'),
         'alternatives': ul('More slides.'), 'tradeoffs': 'Less polish.', 'validation': 'Reviewer runs it.', 'monitoring': 'Tests in CI.',
         'interview': '"A design that has met real data is worth more than a perfect diagram."'},
        {'id': 'sc-moderate', 'title': 'Two reviewers, two results', 'industry': 'Insurance', 'kind': 'Moderation', 'context': 'Reviewers disagreed on decision records.', 'architecture': 'Capstone review.', 'volume': '30 submissions.',
         'problem': 'One rated ADRs 3, the other 1: pass versus fail.', 'symptoms': ul('Spread of two levels.', 'Different results.'), 'impact': 'Unfair grade.',
         'investigation': ol('Compare against descriptors.', 'Discuss.'), 'root_cause': 'Descriptors open to interpretation.', 'mitigation': 'Hold the grade.',
         'solution': 'Moderate every spread of two or more; sharpen descriptors with examples of each level.',
         'steps': ol('Flag spreads.', 'Re-read.', 'Agree.', 'Update descriptors.'),
         'code': snippet('Moderation rule (untested)', '''for each deliverable:
    if max(scores) - min(scores) >= 2:
        hold grade; both reviewers re-read against the descriptor; agree a score
release grade only when no flags remain''', 'text', 'untested'),
         'alternatives': ul('Average the scores.'), 'tradeoffs': 'Reviewer time.', 'validation': 'Fewer flags next cohort.', 'monitoring': 'Spread statistics.',
         'interview': '"Averages hide disagreement; moderation resolves it."'},
    ],
    'questions': [
        Q(1, 'E', 'deliverables', 'Conceptual', 'Name the eleven capstone deliverables.', 'Problem to presentation.', 'Problem, requirements, architecture, ADRs, data model, pipeline, tests, security, cost, operations, presentation.', 'Foundations.', 'Code only.', 'Skipping documents.', 'Checklist.'),
        Q(2, 'E', 'gates', 'Conceptual', 'What is a gate and which deliverables are gates?', 'Minimum.', 'Must score at least adequate: problem, requirements, architecture, ADRs, security.', 'Rubric.', 'None.', 'Ignoring gates.', 'Gates.'),
        Q(3, 'E', 'pass', 'Multiple choice', 'A submission scores 90 but security is weak (1). Result?', 'Gate.', 'Fail: a gate overrides the score.', 'Rubric.', 'Distinction.', 'Totals only.', 'Gate.', '#lab',
          options=['Fail (gate)', 'Distinction', 'Pass', 'Pass with conditions'], answer=0),
        Q(4, 'E', 'weights', 'Conceptual', 'Which deliverables carry the most weight?', 'Weights.', 'Architecture and pipeline (12 each).', 'Rubric.', 'Presentation.', 'Even weights.', 'Weights.'),
        Q(5, 'I', 'codefirst', 'Scenario', 'Why did the code-first submission fail?', 'Gates.', 'Weak ADRs and security failed gates; cost missing; score 58.', 'Profiles.', 'Bad code.', 'Coding only.', 'Gates.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a grade function with weights and gates.', 'Weighted plus gates.', "def grade(sub):\n    score = round(sum(WEIGHTS[k] * sub.get(k, 0) / 4 for k in WEIGHTS), 1)\n    gates = [k for k in GATES if sub.get(k, 0) < 2]\n    if gates:\n        return score, 'fail (gate)', gates\n    return score, 'distinction' if score >= 85 else 'pass' if score >= 65 else 'fail (score)', gates", 'Rubric.', 'Average.', 'Missing gates.', 'Function.', '#lab',
          output='   code-first       58.0  fail (gate)   adrs, security'),
        Q(7, 'I', 'time', 'Scenario', 'You have 20 hours. How do you spend them?', 'Gates first.', 'Fix failing gates, then the best weighted points per hour; ADRs and problem statements are cheap points.', 'Planning.', 'More code.', 'Polishing strengths.', 'Plan.', '#lab'),
        Q(8, 'I', 'slides', 'Conceptual', 'Why does slides-first fail?', 'Running code.', 'Weak pipeline and no tests cost 19 points; score 62 is below the pass mark.', 'Profiles.', 'Bad slides.', 'Untested design.', 'Thin slice.'),
        Q(9, 'A', 'gaming', 'Scenario', 'The planner reaches a pass while tests stay at zero. What is wrong?', 'Gaming.', 'Rubrics can be gamed; never leave a deliverable at zero; reviewers comment on it; consider a floor.', 'Assessment.', 'Nothing.', 'Optimising the metric.', 'Floor.', '#concepts'),
        Q(10, 'A', 'moderation', 'Scenario', 'Two reviewers disagree by two levels on ADRs. What happens?', 'Moderate.', 'Hold the grade; both re-read against descriptors and agree; refine descriptors.', 'Fairness.', 'Average.', 'Hiding disagreement.', 'Moderate.', '#lab'),
        Q(11, 'A', 'descriptors', 'Configuration', 'Write level descriptors for decision records.', 'Levels.', 'Adequate: context, options, decision, consequences. Good: plus evidence and trade-offs. Excellent: plus revisit triggers.', 'Rubric.', 'None.', 'Vague levels.', 'Descriptors.', '#concepts'),
        Q(12, 'A', 'portfolio', 'Scenario', 'How do you use a capstone in an interview?', 'Story.', 'Ten-minute walkthrough: problem, architecture, two decisions with trade-offs, what you would change.', 'Career.', 'Show code only.', 'No story.', 'Story.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the assessment process for a cohort of 30.', 'Process.', 'Rubric and descriptors, two reviewers each, spread flags, moderation, calibration session, feedback, resubmission.', 'Synthesis.', 'One reviewer.', 'No calibration.', 'Process.', '#concepts'),
        Q(14, 'X', 'rubric', 'Architecture design', 'Would you change the weights for an AI capstone?', 'Context.', 'Add evaluation and safety as a gate; keep architecture and ADRs; adjust weights for evaluation data.', 'Design.', 'Same weights.', 'One-size rubric.', 'Adapt.', '#scenarios'),
        Q(15, 'X', 'self', 'Open-ended', 'Assess your own capstone plan against the rubric.', 'Honest.', 'Score each deliverable, find gates at risk, plan hours, ask a peer to score independently.', 'Growth.', 'Skip.', 'Optimism.', 'Self-review.', '#concepts'),
    ],
    'mistakes': [
        M('Treating the capstone as code only', 'Comfortable.', 'Gates fail.', 'Write ADRs and security.', 'None.'),
        M('Polishing documents with nothing running', 'Looks finished.', 'Fails on score.', 'Thin working slice.', 'None.'),
        M('Leaving a deliverable at zero', 'Time.', 'Visible gap.', 'Reach adequate everywhere.', 'None.'),
        M('Averaging disagreeing reviewers', 'Quick.', 'Unfair results.', 'Moderate.', 'Small spreads.'),
        M('Improving strengths first', 'Enjoyable.', 'Few points per hour.', 'Gates, then points per hour.', 'Distinction push.'),
        M('No run instructions', 'Obvious to you.', 'Reviewer cannot run it.', 'README with commands.', 'None.')],
    'decision': {'intro': 'Where to spend the next hours?', 'rows': [
        ('A gate below adequate', 'Fix it first', 'Fails otherwise.'),
        ('Deliverable at zero', 'Raise to adequate', 'Visible gap.'),
        ('All adequate, near pass', 'Best points per hour', 'ADRs, problem, requirements.'),
        ('Pass secured, aiming for distinction', 'Raise architecture and presentation', 'High weight.')]},
    'assessment': {
        'quiz': [
            Z('Pass', 'Pass mark?', ['65', '50', '75', '85'], 'Pass.'),
            Z('Code-first', 'Code-first score?', ['58.0', '62.0', '75.0', '71.0'], 'Gates failed.'),
            Z('Gates', 'How many gate deliverables?', ['5', '3', '11', '7'], 'Five.'),
            Z('Balanced', 'Balanced after 20 hours?', ['86.5 distinction', '75.0 pass', '71.0 pass', '62.0 fail'], 'Improvement.'),
            Z('Moderation', 'When to moderate?', ['Spread of 2 or more levels', 'Any difference', 'Never', 'Only on fail'], 'Rule.'),
            Z('Weights', 'Weights sum to?', ['100', '11', '44', '50'], 'Total.')],
        'assignment': '<p>Choose one of the six capstones. Write a one-page plan listing all eleven deliverables, your expected level for each, the hours you will spend, and which gates are at risk. Score your plan with the lab.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: completeness 4, honest scoring 3, time plan 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Eleven deliverables, weights sum to 100.', 'Five gates must be adequate.', 'Pass 65, distinction 85.', 'Gates first, then points per hour.', 'Never leave a deliverable at zero.', 'Moderate spreads of two levels.'],
        'terms': [('Capstone', 'End-to-end project.'), ('Deliverable', 'One piece of the submission.'), ('Gate', 'Minimum that overrides the score.'), ('Moderation', 'Resolving reviewer disagreement.'), ('Descriptor', 'What each level looks like.')],
        'configs': [('DELIVERABLES', 'capstone.py', 'Weights and gates'), ('PASS_SCORE', 'capstone.py', '65'), ('HOURS_PER_LEVEL', 'capstone.py', 'Effort per level'), ('reviewer_spread', 'capstone.py', 'Moderation flag')],
        'practices': ['Plan all eleven deliverables up front.', 'Build a thin working slice early.', 'Write ADRs as you decide.', 'Ask a peer to score you.'],
        'talking': ['Code shows I can build; ADRs show I can choose.', 'Gates first, then points per hour.', 'Averages hide disagreement.']},
    'references': [
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'ADR format.'},
        {'title': 'C4 model for visualising software architecture', 'url': 'https://c4model.com/', 'version': 'current', 'note': 'Architecture diagrams.'},
        {'title': 'AWS Well-Architected Framework', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html', 'version': 'current', 'note': 'Review lenses.'},
        {'title': 'arc42 architecture documentation template', 'url': 'https://arc42.org/overview', 'version': '8', 'note': 'Documentation structure.'}],
}
