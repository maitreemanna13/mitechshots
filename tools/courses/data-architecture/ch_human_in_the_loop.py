"""Chapter: Human-in-the-loop for agents (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/hitl (Python standard library,
seeded simulation of proposals, reviewers and confidence). UI and workflow examples appear as untested snippets.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'human-in-the-loop',
    'title': 'Human-in-the-Loop: Which Agent Actions People Should Review',
    'description': 'Choose review policies for agent actions by measuring harm prevented, reviewer load, fatigue '
                   'and calibrated confidence.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Agent confidence, errors and reviewers simulated.',
    'lab_minutes': 35,
    'prerequisites': ['Agent security (previous chapter).', 'LangGraph interrupts or another pause-and-resume mechanism.'],
    'objectives': [
        'Place people in the loop where they reduce harm most per minute of their time.',
        'Compare review-everything, rule-based and risk-score policies.',
        'Account for reviewer load and fatigue when sizing a review team.',
        'Calibrate agent confidence before using it in routing decisions.',
        'Design review screens and feedback capture that improve the agent over time.',
    ],
    'why': '<p>"Keep a human in the loop" is easy to say and hard to do well. Review everything and people drown, then approve without reading. Review nothing and wrong actions reach production. The useful question is which actions, reviewed by whom, with what information, at what load.</p>'
           '<p>The lab takes 500 actions proposed by a Corvane Engineering data agent in one week; 189 are wrong, worth 330 impact points if all run. Reviewing everything with two reviewers means 50 reviews each per day, a catch rate of 87% and 25 hours of work; residual harm 34. Reviewing only production writes, deletes and grants takes 131 reviews and leaves 71. A risk score using the agent\'s stated confidence reviews 100 and leaves 90, because the agent is overconfident: when it says 75%, it is right 61% of the time. Recalibrated, the same threshold reviews 140 and leaves 62. With one reviewer, review-everything falls to a 68% catch rate.</p>',
    'roles': ['AI Application Developer', 'Data Architect', 'Engineering Manager', 'Platform Engineer'],
    'outcomes': ['A review policy with measured trade-offs.', 'A staffing estimate.', 'A calibration step.'],
    'concepts': {
        'simple': ul(
            '<strong>Human-in-the-loop</strong>: a person approves, edits or rejects an agent action before it takes effect.',
            '<strong>Human-on-the-loop</strong>: actions run, a person monitors and can stop or roll back.',
            '<strong>Impact</strong>: how much damage a wrong action could do (reading data 0, deleting a table 8 in the lab).',
            '<strong>Confidence</strong>: the agent\'s estimate that its action is right.',
            '<strong>Calibration</strong>: whether stated confidence matches how often the agent is actually right.'),
        'intermediate': '''
<p><strong>Review where impact is.</strong> Most harm comes from a minority of actions: production writes, deletes and grants. Rules on action type capture much of it cheaply: 26% of the reviews for 78% of the harm reduction versus auto-execution in the lab.</p>
<p><strong>People have capacity.</strong> Reviews take time; attention falls with volume. In the lab model catch rates hold at 95% up to 30 reviews per person per day and fall to 68% at 100. Doubling reviewers from 2 to 4 for review-everything cut residual harm from 34 to 9. Plan review volume against people, not just against risk.</p>
<p><strong>Approve, edit, reject.</strong> Good review screens show the action, the target, the expected effect (rows, cost), the evidence and the agent\'s reasoning summary, and let the reviewer edit parameters, not only accept or refuse.</p>''',
        'advanced': '''
<p><strong>Risk scores.</strong> Combining impact with the chance of being wrong (impact × (1 − confidence)) focuses review where expected harm is highest. It only works if confidence means something. Measure calibration on labelled history; if the agent says 85% and is right 69% of the time, map stated confidence to observed accuracy before scoring.</p>
<p><strong>Feedback loop.</strong> Every review is a label: approved, edited (with the edit), rejected (with a reason). Store them, use them to recalibrate, to refine rules, to build evaluation sets and to find tools or prompts that cause errors. Track the agent\'s accuracy by action type to decide when an action type can move from review to monitoring.</p>
<p><strong>Latency.</strong> Reviews add waiting time. Route low-impact actions to monitoring, give reviewers queues with service levels, and let agents continue other work while one action waits (pause and resume with checkpoints).</p>''',
        'architect': '''
<p><strong>Policy as configuration.</strong> Express review policies as data: action types, impact, thresholds, reviewer groups and service levels, versioned and audited. Change them with evidence from review outcomes.</p>
<p><strong>Graduated autonomy.</strong> Start with review for a new action type, measure accuracy and impact, then move to sampling review, then monitoring with rollback. Move back on incidents.</p>
<p><strong>Accountability.</strong> Record who approved what, with what information. A reviewer who could not see the target table or the row count cannot be accountable for approving a delete.</p>''',
    },
    'diagrams': [
        {'id': 'routing', 'title': 'Routing actions to review',
         'caption': 'Impact and calibrated confidence decide the path.',
         'svg': '''<svg viewBox="0 0 680 170" role="img" aria-labelledby="hl-t hl-d" class="dg">
<title id="hl-t">Review routing</title>
<desc id="hl-d">An agent proposes an action. Its impact and recalibrated confidence give a risk score. High risk goes to a review queue where a person approves, edits or rejects; low risk runs with monitoring and rollback. Review outcomes feed back into calibration and rules.</desc>
<rect class="dg-box" x="10" y="65" width="110" height="40"/><text class="dg-txt" x="20" y="90">proposal</text>
<rect class="dg-acc" x="150" y="65" width="150" height="40"/><text class="dg-txt" x="160" y="90">risk = impact x p(wrong)</text>
<rect class="dg-box" x="340" y="15" width="170" height="40"/><text class="dg-txt" x="350" y="40">review queue</text>
<rect class="dg-box" x="340" y="115" width="170" height="40"/><text class="dg-txt" x="350" y="140">run + monitor</text>
<rect class="dg-acc" x="540" y="15" width="130" height="40"/><text class="dg-txt" x="550" y="40">approve/edit/reject</text>
<line class="dg-line" x1="120" y1="85" x2="150" y2="85"/><line class="dg-line" x1="300" y1="85" x2="340" y2="35"/><line class="dg-line" x1="300" y1="85" x2="340" y2="135"/><line class="dg-line" x1="510" y1="35" x2="540" y2="35"/>
<path class="dg-line" d="M605 55 Q 560 110 230 105" fill="none"/><text class="dg-mut" x="420" y="100">labels recalibrate</text></svg>'''},
        {'id': 'policies', 'title': 'Policies compared',
         'caption': '500 proposals, 189 wrong, 2 reviewers.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="hp-t hp-d" class="dg">
<title id="hp-t">Review policy results</title>
<desc id="hp-d">Auto-execute: 0 reviews, harm 330. Review everything: 500 reviews, harm 34. Rules for prod, delete and grant: 131 reviews, harm 71. Risk score with stated confidence: 100 reviews, harm 90. Same threshold with recalibrated confidence: 140 reviews, harm 62.</desc>
<text class="dg-txt" x="10" y="28">auto-execute</text><text class="dg-mut" x="260" y="28">0 reviews, harm 330</text>
<text class="dg-txt" x="10" y="58">review everything</text><text class="dg-mut" x="260" y="58">500 reviews (25 h), harm 34</text>
<text class="dg-txt" x="10" y="88">rules: prod, delete, grant</text><text class="dg-mut" x="260" y="88">131 reviews, harm 71</text>
<text class="dg-txt" x="10" y="118">risk >= 0.5, stated</text><text class="dg-mut" x="260" y="118">100 reviews, harm 90</text>
<rect class="dg-acc" x="5" y="133" width="630" height="28"/><text class="dg-txt" x="10" y="152">risk >= 0.5, recalibrated</text><text class="dg-mut" x="260" y="152">140 reviews, harm 62</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compare review policies for 500 agent actions on harm, review volume and hours, then add reviewer fatigue and confidence calibration.',
        'setup': '<p>Python 3.10 or later, standard library only. Actions have a type, impact and stated confidence; the true error rate is higher than stated. Reviewers catch 95% of wrong actions up to 30 reviews per day, falling linearly to 60% at 120. The "catch" column for auto-execute is unused. All rates are assumptions to replace with your own data.</p>',
        'steps': [
            '<strong>Run</strong> <code>python hitl_lab.py</code>. Which policy would you choose for two reviewers, and why?',
            '<strong>Combine</strong> rules and risk: review deletes and grants always, other actions when recalibrated risk is at least 0.5.',
            '<strong>Add</strong> a sampling policy: review 10% of low-risk actions at random and estimate their error rate.',
            '<strong>Change</strong> <code>REVIEW_MINUTES</code> to 6 for deletes. How does staffing change?',
        ],
        'code': [
            tested('hitl.py: proposals, policies, reviewers, calibration', 'hitl/hitl.py'),
            tested('hitl_lab.py', 'hitl/hitl_lab.py', 'hitl/hitl_lab'),
            tested('test_hitl.py', 'hitl/test_hitl.py'),
            snippet('Review request payload for a queue (untested)', '''{"action": "delete_partition", "target": "silver.meter_reads/read_date=2026-11-03",
 "expected_effect": {"rows": 1204331, "reversible": "time travel 7 days"},
 "evidence": ["dq-report task-2: null kwh rate 0.15%"],
 "agent_summary": "Partition failed checks twice; proposing delete and reload.",
 "confidence_calibrated": 0.61, "risk": 3.1, "sla_minutes": 60,
 "options": ["approve", "edit", "reject"]}''', 'json', 'untested'),
        ],
        'verify': ul('Auto-execute harm 330; review everything 34 at 25 hours.', 'Rules: 131 reviews, harm 71.',
                     'One reviewer: catch 68%, harm 92; four: 95%, harm 9.', 'Recalibrated risk >= 0.5: 140 reviews, harm 62.'),
        'extend': ul('Model a review queue and report waiting time per policy.', 'Use review outcomes to re-fit calibration weekly and plot drift.'),
    },
    'scenarios': [
        {'id': 'sc-everything', 'title': 'Review everything, catch nothing', 'industry': 'Utilities', 'kind': 'Fatigue', 'context': 'Every agent action went to one on-call engineer.', 'architecture': 'Approve-all policy.', 'volume': '120 actions a day.',
         'problem': 'A wrong delete was approved.', 'symptoms': ul('Median review 4 seconds.', '99% approvals.'), 'impact': 'Partition lost; restored from time travel.',
         'investigation': ol('Count reviews per person.', 'Time decisions.'), 'root_cause': 'Volume beyond attention.', 'mitigation': 'Two-person rotation.',
         'solution': 'Review only high-impact actions; monitor and roll back the rest; size reviewers for at most 30 reviews each per day.',
         'steps': ol('Impact table.', 'Policy.', 'Staffing.'),
         'code': snippet('Policy as configuration (untested)', '''review_policy:
  always_review: [delete, grant, write_prod]
  risk_threshold: 0.5            # impact x (1 - calibrated confidence)
  monitor_only: [read, write_staging]
  max_reviews_per_person_per_day: 30''', 'yaml', 'untested'),
         'alternatives': ul('Two-person approval for deletes.'), 'tradeoffs': 'Some staging errors run.', 'validation': 'Catch rate on seeded errors.', 'monitoring': 'Reviews per person, decision time.',
         'interview': '"Review capacity is a budget; spend it where impact is."'},
        {'id': 'sc-confidence', 'title': 'The confident agent', 'industry': 'Insurance', 'kind': 'Calibration', 'context': 'Actions with confidence above 0.8 skipped review.', 'architecture': 'Confidence threshold.', 'volume': '2,000 actions a week.',
         'problem': 'Many wrong actions skipped review.', 'symptoms': ul('High-confidence errors.', 'Confidence clustered near 0.85.'), 'impact': 'Rework.',
         'investigation': ol('Compare confidence with outcomes.', 'Plot calibration.'), 'root_cause': 'Overconfident agent; uncalibrated threshold.', 'mitigation': 'Raise threshold.',
         'solution': 'Calibrate stated confidence on labelled reviews, refit monthly, and threshold on calibrated values combined with impact.',
         'steps': ol('Label history.', 'Fit calibration.', 'Re-threshold.'),
         'code': snippet('Bin calibration from review labels (untested)', '''SELECT ROUND(confidence, 1) AS stated,
       AVG(CASE WHEN outcome = 'approved' THEN 1.0 ELSE 0.0 END) AS observed,
       COUNT(*) AS n
FROM agent_reviews GROUP BY ROUND(confidence, 1) ORDER BY stated''', 'sql', 'untested'),
         'alternatives': ul('Ignore confidence; rules only.'), 'tradeoffs': 'Needs labelled data.', 'validation': 'Calibration curve.', 'monitoring': 'Calibration drift.',
         'interview': '"A threshold on uncalibrated confidence is a guess."'},
        {'id': 'sc-context', 'title': 'Approving blind', 'industry': 'Retail', 'kind': 'Review design', 'context': 'Approval messages said "Agent wants to run SQL. Approve?"', 'architecture': 'Chat approvals.', 'volume': '40 a day.',
         'problem': 'An UPDATE without WHERE was approved.', 'symptoms': ul('No row counts shown.', 'No target shown.'), 'impact': 'Price table overwritten.',
         'investigation': ol('Review approval content.', 'Interview approver.'), 'root_cause': 'Reviewer lacked information.', 'mitigation': 'Restore table.',
         'solution': 'Review screen with target, statement, dry-run row count, reversibility, evidence and an edit option.',
         'steps': ol('Dry run.', 'Rich payload.', 'Edit option.'),
         'code': snippet('Dry run before review (untested)', '''affected = warehouse.explain_rows(sql)          # e.g. EXPLAIN or a COUNT with the same predicate
review = queue.create(action="sql", statement=sql, affected_rows=affected,
                      reversible=has_time_travel(target), evidence=agent.evidence)''', 'python', 'untested'),
         'alternatives': ul('Typed tools instead of raw SQL.'), 'tradeoffs': 'Dry-run cost.', 'validation': 'Reviewer interviews.', 'monitoring': 'Edits versus approvals.',
         'interview': '"Reviewers need the effect, not just the request."'},
    ],
    'questions': [
        Q(1, 'E', 'inon', 'Conceptual', 'Distinguish human-in-the-loop from human-on-the-loop.', 'Before or after.', 'In the loop: approval before the action takes effect. On the loop: actions run, people monitor and can stop or roll back.', 'Foundations.', 'Same thing.', 'Approving everything.', 'Timing.'),
        Q(2, 'E', 'impact', 'Conceptual', 'Why weight actions by impact?', 'Harm.', 'A wrong delete costs far more than a wrong staging write; review effort should follow potential harm.', 'Policy.', 'All equal.', 'Uniform review.', 'Impact-based.'),
        Q(3, 'E', 'calib', 'Multiple choice', 'The agent says 85% and is right 69%. What is it?', 'Calibration.', 'Overconfident.', 'Calibration.', 'Well calibrated.', 'Trusting stated confidence.', 'Overconfident.', '#lab',
          options=['Overconfident', 'Underconfident', 'Well calibrated', 'Random'], answer=0),
        Q(4, 'E', 'options', 'Conceptual', 'Why offer "edit" as well as approve and reject?', 'Repair.', 'Reviewers can fix a parameter instead of rejecting useful work, and the edit is a valuable label.', 'Design.', 'Two options suffice.', 'Binary reviews.', 'Edit option.'),
        Q(5, 'I', 'fatigue', 'Scenario', 'One reviewer gets 100 reviews a day. What happens?', 'Attention.', 'Catch rate drops (68% in the lab model) and harm rises; reduce volume or add reviewers.', 'Staffing.', 'Nothing.', 'Ignoring load.', 'Capacity.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a risk-based review policy.', 'Score.', "IMPACT = {'read': 0, 'write_staging': 1, 'write_prod': 5, 'delete': 8, 'grant': 6}\ndef needs_review(action, calibrated_confidence, threshold=0.5):\n    return IMPACT[action] * (1 - calibrated_confidence) >= threshold", 'Policy.', 'Confidence only.', 'Uncalibrated input.', 'Impact x p(wrong).', '#lab',
          output='risk score >= 0.5: recalibrated 140 reviews, harm 62'),
        Q(7, 'I', 'rules', 'Scenario', 'Why did simple rules beat the uncalibrated risk score?', 'Inputs.', 'The risk score trusted overconfident numbers and sent too few actions to review; rules on action type do not depend on confidence.', 'Policy.', 'Rules are always better.', 'Bad inputs to scores.', 'Calibrate first.', '#lab'),
        Q(8, 'I', 'payload', 'Conceptual', 'What should a review request show?', 'Effect.', 'Action, target, expected effect (rows, cost), reversibility, evidence, agent summary, calibrated confidence, and options to approve, edit or reject.', 'Design.', 'Just the SQL.', 'Blind approvals.', 'Full context.'),
        Q(9, 'A', 'graduate', 'Architecture design', 'How does an action type move from review to monitoring?', 'Evidence.', 'After measured accuracy and low impact over enough reviews, move to sampling review, then monitoring with rollback; move back on incidents.', 'Autonomy.', 'Time-based.', 'Permanent review or none.', 'Graduated.', '#concepts'),
        Q(10, 'A', 'labels', 'Open-ended', 'How do review outcomes improve the system?', 'Labels.', 'They recalibrate confidence, refine rules, build evaluation sets and point to tools or prompts that cause errors.', 'Feedback.', 'They do not.', 'Discarding reviews.', 'Label store.', '#concepts'),
        Q(11, 'A', 'latency', 'Scenario', 'Reviews make the agent slow. What changes?', 'Async.', 'Pause and resume with checkpoints, queues with service levels, parallel work while waiting, and fewer reviews for low impact.', 'Latency.', 'Remove reviews.', 'Blocking threads.', 'Async review.', '#concepts'),
        Q(12, 'A', 'staff', 'Scenario', 'Estimate reviewers for 140 reviews a week at 3 minutes each with a 30-per-day attention limit.', 'Two limits.', 'Time: 7 hours a week; attention: 140 / 5 days = 28 a day, so one reviewer is at the limit; two give margin and cover absence.', 'Staffing.', 'Time only.', 'Ignoring attention.', 'Both limits.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the human review system for a fleet of data agents.', 'System.', 'Impact table and policy as config; calibrated risk routing; review queues with SLAs and rich payloads; edit options; label store; calibration refits; graduated autonomy; staffing model; audit of approvals.', 'Synthesis.', 'Chat approvals.', 'No feedback loop.', 'Review platform.', '#concepts'),
        Q(14, 'X', 'account', 'Open-ended', 'Who is accountable when an approved action causes harm?', 'Information.', 'The approver if they had sufficient information and time; otherwise the system design. Record what was shown and how long the decision took.', 'Governance.', 'Always the agent.', 'Blaming individuals for system gaps.', 'Recorded context.', '#concepts'),
        Q(15, 'X', 'exec', 'Scenario', 'An executive asks to remove reviews to speed agents up. Respond.', 'Trade-off.', 'Show harm versus review hours per policy; propose targeted review of high-impact actions with recalibrated risk, monitoring for the rest, and graduated autonomy.', 'Communication.', 'Refuse.', 'All-or-nothing.', 'Quantified options.', '#lab'),
    ],
    'mistakes': [
        M('Review everything', 'Feels safe.', 'Fatigue, rubber-stamping.', 'Impact-based policy.', 'Very low volume.'),
        M('Thresholds on raw confidence', 'Simple.', 'Overconfident agents skip review.', 'Calibrate first.', 'Calibrated models.'),
        M('Blind approval requests', 'Fast to build.', 'Uninformed approvals.', 'Rich payloads with effect.', 'Trivial actions.'),
        M('Discarding review outcomes', 'Not prioritised.', 'No learning.', 'Label store.', 'None.'),
        M('Blocking agents while waiting', 'Simple code.', 'Slow throughput.', 'Checkpoints and queues.', 'Interactive sessions.')],
    'decision': {'intro': 'Which review approach?', 'rows': [
        ('Destructive or privileged actions', 'Always review, rich payload', 'High impact.'),
        ('Production writes', 'Calibrated risk threshold', 'Focus on likely errors.'),
        ('Staging writes and reads', 'Monitor with rollback', 'Low impact.'),
        ('New action type', 'Review all, then graduate', 'Build evidence.'),
        ('High volume', 'Size reviewers to attention limits', 'Avoid fatigue.')]},
    'assessment': {
        'quiz': [
            Z('Auto', 'Harm with auto-execute?', ['330', '34', '71', '90'], 'Nothing reviewed.'),
            Z('All', 'Reviewer hours for review everything?', ['25', '6.5', '5', '3.3'], '500 x 3 min.'),
            Z('Rules', 'Harm with rules on prod, delete and grant?', ['71', '34', '90', '129'], '131 reviews.'),
            Z('One', 'Catch rate with one reviewer reviewing everything?', ['68%', '95%', '87%', '50%'], 'Fatigue.'),
            Z('Cal', 'Observed accuracy when the agent says 75%?', ['61%', '75%', '92%', '41%'], 'Overconfident.'),
            Z('Recal', 'Harm at risk >= 0.5 after recalibration?', ['62', '90', '34', '129'], 'More reviews.')],
        'assignment': '<p>For one agent, build an impact table of its actions, propose a review policy, estimate weekly review volume and reviewer count under a 30-per-day limit, and describe how review outcomes will recalibrate confidence and graduate action types.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: impact table 2, policy 3, staffing 2, feedback loop 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Review where impact is.', 'People have attention limits.', 'Calibrate confidence before using it.', 'Show effect, not just request.', 'Every review is a label.', 'Graduate autonomy with evidence.'],
        'terms': [('In the loop', 'Approve before effect.'), ('On the loop', 'Monitor and roll back.'), ('Risk score', 'Impact times probability wrong.'), ('Calibration', 'Confidence matches accuracy.'), ('Graduated autonomy', 'Review, sample, monitor.')],
        'configs': [('IMPACT', 'hitl.py', 'Impact per action type'), ('REVIEW_MINUTES', 'hitl.py', 'Time per review'), ('catch_rate', 'hitl.py', 'Fatigue model'), ('threshold', 'policy', 'Risk cut-off')],
        'practices': ['Policy as configuration.', 'Dry runs in payloads.', 'Reviews per person tracked.', 'Monthly calibration refit.'],
        'talking': ['Review capacity is a budget.', 'Uncalibrated confidence misroutes.', 'Approvers need the effect.']},
    'references': [
        {'title': 'Guo et al.: On Calibration of Modern Neural Networks', 'url': 'https://arxiv.org/abs/1706.04599', 'version': '2017', 'note': 'Calibration measurement and correction.'},
        {'title': 'LangChain documentation: human-in-the-loop', 'url': 'https://docs.langchain.com/', 'version': 'current', 'note': 'Interrupts and approvals in agent graphs.'},
        {'title': 'NIST AI Risk Management Framework', 'url': 'https://www.nist.gov/itl/ai-risk-management-framework', 'version': '1.0', 'note': 'Human oversight within AI risk management.'},
        {'title': 'Parasuraman and Manzey: Complacency and Bias in Human Use of Automation', 'url': 'https://doi.org/10.1177/0018720810376055', 'version': '2010', 'note': 'Automation complacency and oversight.'}],
}
