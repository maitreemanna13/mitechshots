"""Chapter: Presenting and defending an architecture (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/arch_defence (Python standard library).
The proposal, personas and scores are fictional; the risk scoring is a preparation aid, not a formal method.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'presenting-defending-architecture',
    'title': 'Presenting and Defending an Architecture',
    'description': 'Structure an answer-first architecture pitch, predict reviewer challenges, and close evidence gaps '
                   'within prep time.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Stakeholder management (previous chapter).', 'An architecture you have designed or reviewed.'],
    'objectives': [
        'Structure an architecture presentation answer first: recommendation, problem, options, evidence, risks, ask.',
        'List the claims in a proposal and grade their evidence: assertion, estimate, reference, benchmark.',
        'Predict challenges by persona and rank them by likelihood, severity and evidence shortfall.',
        'Spend limited preparation time on the evidence that removes the most risk per hour.',
        'Answer hard questions honestly: what is known, what is not, and when you will know.',
    ],
    'why': '<p>Architects are judged in review meetings. A good design presented as a chronological tour, with the recommendation on slide nine and claims supported only by confidence, is often sent back. The same design presented answer first, with evidence for the claims that worry the room, is approved.</p>'
           '<p>The lab prepares a streaming positions platform for a design authority. Seven claims carry evidence from assertion to reference customer. Eight likely challenges from six personas score a total risk of 61; the two largest (freshness at market open and failure at 08:55) rest on assertions alone. Ten hours of preparation, chosen by risk removed per hour (a peer-bank cost reference, a failover test, a training plan), cut the risk to 22; nineteen hours remove it. The chronological deck put the recommendation on slide 9 of 10; the answer-first deck puts it on slide 1.</p>',
    'roles': ['Data Architect', 'Solution Architect', 'Lead Data Engineer', 'Head of Data'],
    'outcomes': ['An answer-first deck outline.', 'A challenge map.', 'A preparation plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Answer first</strong>: state the recommendation and the decision you need at the start, then support it.',
            '<strong>Claim</strong>: a statement the design depends on, such as "refreshes within 15 minutes".',
            '<strong>Evidence strength</strong>: assertion (0), estimate with assumptions (1), reference customer or reviewed plan (2), your own benchmark or test (3).',
            '<strong>Challenge</strong>: a question a reviewer is likely to ask, linked to a claim category.',
            '<strong>Pre-read</strong>: a short document sent before the meeting so time is spent on decisions.'),
        'intermediate': '''
<p><strong>Structure.</strong> Recommendation and ask; the problem in business terms; options and the criteria used; why this option; evidence; risks and mitigations; cost and timeline; the ask again. Detailed design goes in the appendix, ready for questions. Reviewers who stop listening after five minutes have still heard the answer.</p>
<p><strong>Claims and evidence.</strong> List every claim the design depends on and grade the evidence honestly. Assertions are fine for low-stakes points; they are dangerous where the room cares most. In the lab, latency and recovery claims were assertions, and they matched the two highest-severity challenges.</p>
<p><strong>Personas.</strong> Each reviewer listens for their concern: the business owner for outcomes, finance for cost, security for exposure, operations for failure modes, engineering managers for skills, enterprise architects for lock-in. Write their likely questions before you build slides.</p>''',
        'advanced': '''
<p><strong>Risk per challenge.</strong> Score each challenge by likelihood (1 to 3) × severity (1 to 3) × shortfall below reference-level evidence. Total risk 61 in the lab; two challenges carried 36 of it. That ordering tells you where to prepare.</p>
<p><strong>Preparation as an investment.</strong> Each action adds evidence at a cost in hours: a peer reference call (2 hours), a failover test (5), a replay benchmark (6), a metered pilot (8). Choosing by risk removed per hour took risk from 61 to 22 in 10 hours. The cheap reference call came first because it removed 13 points for 2 hours.</p>
<p><strong>Open questions.</strong> Some gaps will remain. Answer them in a set pattern: what we know, what we do not, how we will find out, and by when; offer a condition on the decision if needed ("approve subject to the latency benchmark by 20 January"). Never invent a number.</p>''',
        'architect': '''
<p><strong>Defending is not winning.</strong> The goal of a review is a good decision. If a challenge reveals a real flaw, say so and adjust; credibility comes from changing your mind for good reasons. Record objections and how they were addressed in the decision record.</p>
<p><strong>Pre-wiring.</strong> Show the pre-read to the two or three most critical reviewers beforehand. Their questions become your preparation list, and the meeting confirms instead of surprises.</p>
<p><strong>Conditional approval.</strong> For high-uncertainty designs, ask for approval of a first phase with explicit exit criteria. It lowers the stakes of the open questions and turns them into milestones.</p>''',
    },
    'diagrams': [
        {'id': 'deck', 'title': 'Chronological versus answer-first',
         'caption': 'Where the recommendation appears.',
         'svg': '''<svg viewBox="0 0 660 150" role="img" aria-labelledby="pd2-t pd2-d" class="dg">
<title id="pd2-t">Deck order</title>
<desc id="pd2-d">Chronological deck of ten slides: background, current architecture, technology overview, options, detailed design, migration, risks, costs, recommendation on slide nine, questions. Answer-first deck: recommendation and ask on slide one, then problem, options and criteria, why this option, evidence, risks, cost and timeline, ask again, appendix.</desc>
<text class="dg-txt" x="10" y="25">chronological</text>
<rect class="dg-box" x="10" y="35" width="56" height="30"/><rect class="dg-box" x="72" y="35" width="56" height="30"/><rect class="dg-box" x="134" y="35" width="56" height="30"/><rect class="dg-box" x="196" y="35" width="56" height="30"/><rect class="dg-box" x="258" y="35" width="56" height="30"/><rect class="dg-box" x="320" y="35" width="56" height="30"/><rect class="dg-box" x="382" y="35" width="56" height="30"/><rect class="dg-box" x="444" y="35" width="56" height="30"/><rect class="dg-acc" x="506" y="35" width="56" height="30"/><rect class="dg-box" x="568" y="35" width="56" height="30"/>
<text class="dg-mut" x="506" y="82">recommendation, slide 9</text>
<text class="dg-txt" x="10" y="108">answer first</text>
<rect class="dg-acc" x="10" y="115" width="56" height="30"/><rect class="dg-box" x="72" y="115" width="56" height="30"/><rect class="dg-box" x="134" y="115" width="56" height="30"/><rect class="dg-box" x="196" y="115" width="56" height="30"/><rect class="dg-box" x="258" y="115" width="56" height="30"/><rect class="dg-box" x="320" y="115" width="56" height="30"/><rect class="dg-box" x="382" y="115" width="56" height="30"/><rect class="dg-box" x="444" y="115" width="56" height="30"/><rect class="dg-box" x="506" y="115" width="56" height="30"/>
<text class="dg-mut" x="80" y="108">recommendation and ask, slide 1</text></svg>'''},
        {'id': 'prep', 'title': 'Remaining challenge risk by preparation time',
         'caption': 'Greedy by risk removed per hour.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="pp-t pp-d" class="dg">
<title id="pp-t">Risk versus preparation hours</title>
<desc id="pp-d">Remaining risk 61 with no preparation, 40 after 5 hours, 22 after 10 hours and 0 after 19 hours.</desc>
<text class="dg-txt" x="10" y="28">0 h</text><rect class="dg-box" x="80" y="16" width="488" height="16"/><text class="dg-mut" x="575" y="28">61</text>
<text class="dg-txt" x="10" y="62">5 h</text><rect class="dg-box" x="80" y="50" width="320" height="16"/><text class="dg-mut" x="408" y="62">40</text>
<text class="dg-txt" x="10" y="96">10 h</text><rect class="dg-box" x="80" y="84" width="176" height="16"/><text class="dg-mut" x="264" y="96">22</text>
<text class="dg-txt" x="10" y="130">19 h</text><rect class="dg-acc" x="80" y="118" width="4" height="16"/><text class="dg-mut" x="92" y="130">0</text></svg>'''},
    ],
    'lab': {
        'goal': 'Grade the evidence behind an architecture proposal, rank likely challenges, choose preparation actions within a time budget, and check the deck order.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>defence.py</code> holds claims with evidence types, challenges by persona with likelihood and severity, preparation actions with hours, and two deck outlines. Risk per challenge is likelihood × severity × max(0, 2 − best evidence strength in its category).</p>',
        'steps': [
            '<strong>Run</strong> <code>python defence_lab.py</code>. Which two challenges would you rehearse aloud first?',
            '<strong>Add</strong> a challenge from the data protection officer about retention, with its likelihood and severity.',
            '<strong>Remove</strong> the peer-bank reference action. How does the 10-hour plan change?',
            '<strong>Rewrite</strong> an outline from your last presentation answer first and count where the recommendation moved.',
        ],
        'code': [
            tested('defence.py: claims, challenges and preparation', 'arch_defence/defence.py'),
            tested('defence_lab.py', 'arch_defence/defence_lab.py', 'arch_defence/defence_lab'),
            tested('test_defence.py', 'arch_defence/test_defence.py'),
            snippet('One-page pre-read (untested)', '''# Positions platform: streaming refresh
Recommendation: approve phase 1 (trading positions only), 14 weeks, 410k.
Decision needed today: phase 1 approval; condition: latency benchmark by 20 Jan.
Problem: desks see positions 2 hours late; 3 limit breaches last quarter were found late.
Options: (A) faster batch, (B) streaming for positions only, (C) full streaming. Criteria: freshness, cost, risk.
Why B: meets 15-minute freshness at a third of C's cost; keeps batch for reports.
Evidence: failover test (RPO 4 min), peer bank reference on cost; latency replay pending.
Risks: team skills (training plan + partner engineer), cut-over (four waves reviewed by report owners).''', 'markdown', 'untested'),
        ],
        'verify': ul('Total risk 61; freshness and failure at 08:55 score 18 each.', '5 h: risk 40. 10 h: risk 22 (cost reference, reliability benchmark, skills reference). 19 h: 0.',
                     'Chronological deck: recommendation on slide 9 of 10; answer-first: slide 1.', 'Still open after 10 h: latency and migration.'),
        'extend': ul('Add a confidence interval to the cost estimate and show it on one slide.', 'Score a recorded rehearsal: time to recommendation, questions answered with evidence.'),
    },
    'scenarios': [
        {'id': 'sc-sentback', 'title': 'Sent back by the design authority', 'industry': 'Banking', 'kind': 'Presentation', 'context': 'A strong streaming design for trading positions.', 'architecture': 'CDC to stream processing to lakehouse tables.', 'volume': '30-minute review slot.',
         'problem': 'The board ran out of time before the recommendation and asked for a re-submission.', 'symptoms': ul('20 minutes on background and technology.', 'Freshness question answered with "it will be fast".'), 'impact': 'Six-week delay.',
         'investigation': ol('Replay the deck order.', 'List claims and their evidence.'), 'root_cause': 'Chronological structure and assertions on the claims the room cared about.', 'mitigation': 'Ask for a 15-minute follow-up slot.',
         'solution': 'Answer-first deck, one-page pre-read, failover test and latency replay as evidence, conditional approval of phase 1.',
         'steps': ol('Rewrite deck.', 'Evidence plan.', 'Pre-wire two reviewers.', 'Resubmit.'),
         'code': snippet('Opening 60 seconds (untested)', '''"We recommend streaming refresh for trading positions only, phase 1, 14 weeks, 410k.
We need your approval today, subject to a latency benchmark by 20 January.
It closes the 2-hour gap that let three limit breaches go unseen last quarter."''', 'text', 'untested'),
         'alternatives': ul('Longer slot.'), 'tradeoffs': 'Detail moves to the appendix.', 'validation': 'Approved at resubmission.', 'monitoring': 'Time to recommendation in rehearsals.',
         'interview': '"If they stop listening after a minute, they should already know what I am asking for."'},
        {'id': 'sc-number', 'title': 'The invented number', 'industry': 'Insurance', 'kind': 'Honesty', 'context': 'Asked for year-one cost, the presenter gave a figure on the spot.', 'architecture': 'Cloud warehouse migration.', 'volume': 'Large programme.',
         'problem': 'The figure was 40% low and was quoted back for a year.', 'symptoms': ul('Budget overrun reports.', 'Loss of credibility.'), 'impact': 'Programme under scrutiny.',
         'investigation': ol('Where did the number come from?'), 'root_cause': 'Pressure to answer instead of an honest "not yet".', 'mitigation': 'Correct the figure in writing.',
         'solution': 'A standard pattern for open questions: known, unknown, how and when we will know; conditional approval where needed.',
         'steps': ol('Prepare the pattern.', 'Rehearse it.', 'Follow up in writing.'),
         'code': snippet('Open question answer (untested)', '''Known: run cost from the two-week pilot, 118k/month at current volume.
Not known yet: migration labour; the wave plan is being estimated.
How: bottom-up estimate with the delivery partner.
When: by 31 January; we propose approving phase 1 only until then.''', 'text', 'untested'),
         'alternatives': ul('Give a wide range with assumptions.'), 'tradeoffs': 'Looks less certain in the moment.', 'validation': 'Figures match later actuals.', 'monitoring': 'Estimate versus actual.',
         'interview': '"A number said in a meeting becomes a commitment; I give ranges with assumptions or a date."'},
        {'id': 'sc-flaw', 'title': 'The reviewer who was right', 'industry': 'Telecom', 'kind': 'Defending well', 'context': 'An operations lead pointed out that failover had never been tested.', 'architecture': 'Event streaming platform.', 'volume': 'Critical billing data.',
         'problem': 'The presenter argued instead of acknowledging the gap.', 'symptoms': ul('Tense meeting.', 'Decision deferred.'), 'impact': 'Relationship damage.',
         'investigation': ol('Was the challenge valid?'), 'root_cause': 'Treating the review as a contest.', 'mitigation': 'Follow-up one-to-one.',
         'solution': 'Acknowledge, add a failover test as a condition, record the objection and its resolution in the ADR.',
         'steps': ol('Acknowledge.', 'Condition.', 'Test.', 'Record.'),
         'code': snippet('ADR objection log (untested)', '''## Objections raised in review
- Ops lead: failover untested. Resolution: failover test added as approval condition; passed 14 Jan (RPO 4 min).''', 'markdown', 'untested'),
         'alternatives': ul('Defer the whole design.'), 'tradeoffs': 'A short delay.', 'validation': 'Test passed; ops lead supports.', 'monitoring': 'Objections closed.',
         'interview': '"The goal is a good decision, not winning the meeting."'},
    ],
    'questions': [
        Q(1, 'E', 'first', 'Conceptual', 'What does answer first mean?', 'Order.', 'Open with the recommendation and the decision you need, then support it.', 'Structure.', 'Start with history.', 'Recommendation at the end.', 'Lead with it.'),
        Q(2, 'E', 'evidence', 'Conceptual', 'Rank four kinds of evidence from weakest to strongest.', 'Grades.', 'Assertion, estimate with assumptions, reference customer or reviewed plan, own benchmark or test.', 'Evidence.', 'All equal.', 'Confidence as evidence.', 'Grades.'),
        Q(3, 'E', 'appendix', 'Multiple choice', 'Where does the detailed design go in an answer-first deck?', 'Order.', 'In the appendix, ready for questions.', 'Structure.', 'Slide 2.', 'Leading with detail.', 'Appendix.', '#lab',
          options=['In the appendix, ready for questions', 'Slide 2', 'Before the options', 'Nowhere'], answer=0),
        Q(4, 'E', 'persona', 'Conceptual', 'What does an operations lead usually ask about?', 'Concern.', 'Failure modes, recovery, on-call load and runbooks.', 'Personas.', 'Licence costs.', 'Ignoring operations.', 'Failure modes.'),
        Q(5, 'I', 'top', 'Scenario', 'Which two challenges carried most risk in the lab, and why?', 'Shortfall.', 'Freshness at market open and failure at 08:55: high likelihood and severity, supported only by assertions.', 'Lab.', 'Cost.', 'Ignoring evidence strength.', 'Top two.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the risk score for one challenge.', 'Product.', 'def risk(likelihood, severity, best_strength):\n    return likelihood * severity * max(0, 2 - best_strength)', 'Scoring.', 'Sum the factors.', 'Negative shortfall.', 'Clamp.', '#lab',
          output='   10 h budget: used 10 h, remaining risk 22  [cost reference, reliability benchmark, skills reference]'),
        Q(7, 'I', 'greedy', 'Scenario', 'Why was the peer-bank reference call chosen first?', 'Per hour.', 'It removed 13 points of risk for 2 hours, the highest risk removed per hour.', 'Preparation.', 'It was strongest.', 'Choosing by strength only.', 'Ratio.', '#lab'),
        Q(8, 'I', 'open', 'Conceptual', 'How do you answer a question you cannot answer yet?', 'Pattern.', 'What we know, what we do not, how we will find out, by when; offer a condition on the decision.', 'Honesty.', 'Guess a number.', 'Inventing figures.', 'Pattern.'),
        Q(9, 'A', 'prewire', 'Architecture design', 'How do you use pre-reads and pre-wiring for a design review?', 'Before.', 'Send a one-page pre-read; walk the two or three most critical reviewers through it; turn their questions into preparation.', 'Process.', 'Surprise them.', 'No pre-read.', 'Pre-wire.', '#concepts'),
        Q(10, 'A', 'conditional', 'Scenario', 'Uncertainty is high but the business needs a decision. What do you ask for?', 'Phase.', 'Approval of a first phase with explicit exit criteria and dated evidence conditions.', 'Decisions.', 'Full approval.', 'All or nothing.', 'Phase 1.', '#concepts'),
        Q(11, 'A', 'flaw', 'Scenario', 'A reviewer finds a real flaw mid-presentation. What do you do?', 'Honest.', 'Acknowledge it, assess impact, propose a condition or change, record it in the ADR.', 'Credibility.', 'Defend anyway.', 'Arguing.', 'Acknowledge.', '#scenarios'),
        Q(12, 'A', 'rehearse', 'Configuration', 'How do you rehearse a high-stakes review?', 'Practice.', 'Time to recommendation under 60 seconds; colleagues play personas with the top challenges; answer each with evidence or the open-question pattern.', 'Preparation.', 'Read slides.', 'No rehearsal.', 'Persona drill.', '#lab'),
        Q(13, 'X', 'board', 'Architecture design', 'Prepare a two-year data platform strategy for the executive board in 20 minutes.', 'Board.', 'One recommendation, business outcomes, phased investment with exit points, top three risks with evidence, the decision needed; appendix for detail; pre-wire the CFO and CRO.', 'Synthesis.', 'Technology tour.', 'Detail first.', 'Board pack.', '#concepts'),
        Q(14, 'X', 'hostile', 'Scenario', 'A senior reviewer opposes the design for political reasons. How do you handle the review?', 'Separate.', 'Meet them beforehand to understand the real concern; address legitimate parts with evidence; in the meeting keep to criteria and decisions; escalate trade-offs to the decision owner.', 'Politics.', 'Confront them publicly.', 'Ignoring them.', 'Understand first.', '#scenarios'),
        Q(15, 'X', 'measure', 'Open-ended', 'How do you know you present architectures well?', 'Outcomes.', 'Decisions made at first review, few re-submissions, estimates matching actuals, objections recorded and closed, reviewers asking for your pre-reads.', 'Reflection.', 'Applause.', 'Confidence as success.', 'Outcomes.', '#concepts'),
    ],
    'mistakes': [
        M('Recommendation at the end', 'Tells a story.', 'Time runs out.', 'Answer first.', 'Workshops exploring options.'),
        M('Assertions on critical claims', 'Confidence.', 'Hard questions fail.', 'Benchmark or reference.', 'Low-stakes claims.'),
        M('Inventing numbers on the spot', 'Pressure.', 'Quoted forever.', 'Open-question pattern.', 'None.'),
        M('Treating review as a contest', 'Ego.', 'Damaged trust.', 'Seek a good decision.', 'None.'),
        M('Preparing everything equally', 'Thorough.', 'Runs out of time.', 'Risk per hour.', 'Unlimited time.'),
        M('No pre-read', 'Saves effort.', 'Meeting spent on context.', 'One-page pre-read.', 'Informal reviews.')],
    'decision': {'intro': 'How to handle each kind of challenge?', 'rows': [
        ('High risk, evidence available', 'Prepare benchmark or reference', 'Remove the risk.'),
        ('High risk, evidence not ready', 'Open-question pattern and condition', 'Honest and decidable.'),
        ('Valid flaw found in review', 'Acknowledge, condition, record', 'Credibility.'),
        ('Low risk', 'Brief answer, appendix', 'Save time.'),
        ('Political opposition', 'Meet beforehand, stick to criteria', 'Separate concerns.')]},
    'assessment': {
        'quiz': [
            Z('Tot', 'Total challenge risk before preparation?', ['61', '22', '40', '18'], 'Sum.'),
            Z('Ten', 'Risk after 10 hours?', ['22', '0', '40', '61'], 'Greedy.'),
            Z('All', 'Hours to remove all risk?', ['19', '10', '5', '40'], 'Five actions.'),
            Z('Slide', 'Recommendation slide in the chronological deck?', ['9', '1', '5', '10'], 'Too late.'),
            Z('First', 'First preparation action chosen?', ['Cost reference', 'Latency benchmark', 'Metered pilot', 'Security test'], '13 points for 2 hours.'),
            Z('Strong', 'Strongest evidence type?', ['Own benchmark or test', 'Reference', 'Estimate', 'Assertion'], 'Strength 3.')],
        'assignment': '<p>Take an architecture you will present. List its claims and grade the evidence, write eight likely challenges by persona with likelihood and severity, pick preparation actions for a 10-hour budget, and write an answer-first outline and a one-page pre-read.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: claims 2, challenges 3, preparation plan 2, outline and pre-read 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Answer first.', 'Grade evidence per claim.', 'Predict challenges by persona.', 'Prepare by risk per hour.', 'Open-question pattern.', 'Aim for a good decision.'],
        'terms': [('Claim', 'Statement the design depends on.'), ('Evidence strength', '0 assertion to 3 benchmark.'), ('Pre-read', 'One page before the meeting.'), ('Conditional approval', 'Approval with dated conditions.'), ('Pre-wiring', 'Walking key reviewers through first.')],
        'configs': [('STRENGTH', 'defence.py', 'Evidence grades'), ('CHALLENGES', 'defence.py', 'Persona questions'), ('ACTIONS', 'defence.py', 'Preparation with hours'), ('OUTLINE_GOOD', 'defence.py', 'Answer-first order')],
        'practices': ['Rehearse with personas.', 'Time to recommendation under a minute.', 'Record objections in the ADR.', 'Follow up open questions in writing.'],
        'talking': ['If they leave after a minute, they know the ask.', 'A number in a meeting is a commitment.', 'Change your mind for good reasons.']},
    'references': [
        {'title': 'Barbara Minto: The Pyramid Principle (overview)', 'url': 'https://www.barbaraminto.com/', 'version': 'current', 'note': 'Answer-first structure.'},
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'Recording decisions and consequences.'},
        {'title': 'Gregor Hohpe: The Software Architect Elevator', 'url': 'https://architectelevator.com/book/', 'version': '2020', 'note': 'Communicating architecture to executives.'},
        {'title': 'Amazon: writing narratives instead of slides (Working Backwards)', 'url': 'https://workingbackwards.com/', 'version': '2021', 'note': 'Written pre-reads for decision meetings.'}],
}
