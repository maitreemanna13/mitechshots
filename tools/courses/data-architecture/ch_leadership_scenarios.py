"""Chapter: Leadership scenarios, the Module 19 case study (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/lead_scenarios (Python standard library).
Scenarios, scores and effects are fictional teaching material; the health score is a simple model, not a prediction.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'leadership-scenarios',
    'title': 'Leadership Scenarios: Defending an Architecture Under Pressure',
    'description': 'Practise six realistic stakeholder scenarios, score responses on a rubric, and see how choices add '
                   'up across a programme.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['All earlier Module 19 chapters.'],
    'objectives': [
        'Apply the module\'s tools to six situations: budget cuts, rushed requests, a security finding, a vendor offer, public challenge and a board question.',
        'Score responses on business framing, evidence, honesty, stakeholder care and decision clarity.',
        'See how a pleasing style and a purist style each fail over a programme, and what a balanced style costs.',
        'Prepare scripts for the first two minutes of each scenario.',
        'Reflect on your own default style and how to adjust it.',
    ],
    'why': '<p>Leadership skills are tested in moments: the CFO\'s demand, the urgent request, the uncomfortable finding. The previous chapters gave the tools; this one practises using them together, under time pressure, with people who want different things.</p>'
           '<p>The lab scores three responses to each of six scenarios. The best responses score 9 or 10 of 10 on the rubric; the worst score 1 to 3. Playing each style through all six as one programme shows the pattern. Pleasing whoever is in the room keeps executives and the business owner happy for a while but piles up 14 risk points and loses the team. A purist style protects quality but loses executive and business trust. The balanced style leads on programme health (10.3 against −4.2 and −14.6) and pays for it with five weeks of delay and 105k less saving than the pleaser.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Principal Engineer', 'Data Platform Lead'],
    'outcomes': ['Scored responses to six scenarios.', 'Opening scripts.', 'A view of your default style.'],
    'concepts': {
        'simple': ul(
            '<strong>Scenario practice</strong>: rehearsing realistic situations before they happen, like a fire drill.',
            '<strong>Rubric</strong>: the dimensions a good response is judged on: business framing, evidence, honesty, stakeholder care, decision clarity.',
            '<strong>Pleaser</strong>: says yes to whoever is in the room; good short-term trust, growing risk.',
            '<strong>Purist</strong>: protects technical quality whatever the business need; low risk, lost trust.',
            '<strong>Balanced response</strong>: meets the real need, states the trade-off honestly and offers a clear decision.'),
        'intermediate': '''
<p><strong>The pattern in good responses.</strong> Across the six scenarios, the best response does the same few things: acknowledges the person\'s goal, offers an option that meets most of it, names what it costs or risks, brings evidence, and asks for or makes a clear decision. "Ship in two weeks with three critical checks and a preview label, full checks in four" does all five.</p>
<p><strong>Why the extremes fail.</strong> Saying yes to the rushed dashboard and the vendor discount, and keeping quiet about the sandbox, made executives and the business owner happy and added 14 risk points; the team lost trust as it inherited the consequences. Refusing the budget cut and the dashboard protected quality and lost executive and business support.</p>
<p><strong>Honest cost.</strong> The balanced style was not free: five weeks of delay and less saving than the pleaser. Say so; leaders trust architects who name the price of their advice.</p>''',
        'advanced': '''
<p><strong>Scenario by scenario.</strong> The budget cut uses sequenced FinOps savings. The rushed dashboard uses a minimal-viable-quality slice. The sandbox finding uses immediate disclosure and a short, controlled delay. The vendor offer uses TCO with exit terms. The public challenge uses facts-versus-values and a spike. The board question uses outcome-first executive communication.</p>
<p><strong>The first two minutes.</strong> Most of the outcome is decided in the first two minutes: acknowledge, restate the goal, propose a path, name the trade-off, agree a next step and time. Write and rehearse these openings for the situations you are most likely to face.</p>
<p><strong>Know your default.</strong> Most people lean towards pleasing or towards purism under pressure. Notice which, and prepare a counterweight: pleasers prepare the risk sentence; purists prepare the "here is how we can do it" sentence.</p>''',
        'architect': '''
<p><strong>Consistency across scenarios.</strong> Stakeholders remember how you behaved in hard moments. Consistent honesty and clear trade-offs build a reputation that makes the next hard conversation easier.</p>
<p><strong>From scenarios to system.</strong> Recurring scenarios point to missing structure: repeated rushed requests mean no intake process; repeated budget shocks mean no FinOps reporting; repeated public challenges mean no pre-wiring. Fix the system, not only the moment.</p>
<p><strong>Module summary.</strong> Lead decisions, standards, reviews and people; align with stakeholders; present answer first; select vendors defensibly; estimate with ranges; cut cost without double counting; manage risk and debt; sequence roadmaps for early value; resolve disagreements with evidence; grow others; and communicate in business terms.</p>''',
    },
    'diagrams': [
        {'id': 'styles', 'title': 'Three styles across six scenarios',
         'caption': 'Programme health and what drove it.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="ls-t ls-d" class="dg">
<title id="ls-t">Response styles compared</title>
<desc id="ls-d">Pleaser: executives plus 4, business plus 4, team minus 3, risk 14, health minus 14.6. Purist: executives minus 3, business minus 3, team plus 5, risk 0, health minus 4.2. Balanced: executives plus 6, business plus 1, team plus 2, risk 3, five weeks delay, health 10.3.</desc>
<rect class="dg-box" x="10" y="10" width="200" height="150"/><text class="dg-txt" x="20" y="34">pleaser</text><text class="dg-mut" x="20" y="60">exec +4, business +4</text><text class="dg-mut" x="20" y="82">team -3, risk 14</text><text class="dg-txt" x="20" y="130">health -14.6</text>
<rect class="dg-box" x="230" y="10" width="200" height="150"/><text class="dg-txt" x="240" y="34">purist</text><text class="dg-mut" x="240" y="60">exec -3, business -3</text><text class="dg-mut" x="240" y="82">team +5, risk 0</text><text class="dg-txt" x="240" y="130">health -4.2</text>
<rect class="dg-acc" x="450" y="10" width="200" height="150"/><text class="dg-txt" x="460" y="34">balanced</text><text class="dg-mut" x="460" y="60">exec +6, business +1</text><text class="dg-mut" x="460" y="82">team +2, risk 3</text><text class="dg-mut" x="460" y="104">5 weeks delay</text><text class="dg-txt" x="460" y="130">health 10.3</text></svg>'''},
        {'id': 'opening', 'title': 'The first two minutes',
         'caption': 'A pattern for any hard conversation.',
         'svg': '''<svg viewBox="0 0 660 100" role="img" aria-labelledby="lo-t lo-d" class="dg">
<title id="lo-t">Opening pattern</title>
<desc id="lo-d">Five steps: acknowledge the person's goal; propose a path that meets most of it; name the trade-off; bring the evidence; agree the decision and next step.</desc>
<rect class="dg-box" x="10" y="25" width="120" height="50"/><text class="dg-txt" x="20" y="55">acknowledge</text>
<rect class="dg-box" x="140" y="25" width="120" height="50"/><text class="dg-txt" x="150" y="55">propose</text>
<rect class="dg-box" x="270" y="25" width="120" height="50"/><text class="dg-txt" x="280" y="55">trade-off</text>
<rect class="dg-box" x="400" y="25" width="120" height="50"/><text class="dg-txt" x="410" y="55">evidence</text>
<rect class="dg-acc" x="530" y="25" width="120" height="50"/><text class="dg-txt" x="540" y="55">decide</text></svg>'''},
    ],
    'lab': {
        'goal': 'Score three responses to each of six leadership scenarios on a five-part rubric and play three response styles through one programme.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>scenarios.py</code> holds six scenarios, each with three responses scored 0 to 2 on business framing, evidence, honesty, stakeholder care and decision clarity, and with effects on executive, business and team trust, risk points, weeks of delay and cost. Three styles pick responses by different rules; a simple health score summarises the programme.</p>',
        'steps': [
            '<strong>Run</strong> <code>python scenarios_lab.py</code>. Before reading the scores, pick your own answer to each scenario.',
            '<strong>Write</strong> a fourth option for S1 that you think beats option c, with its rubric scores and effects.',
            '<strong>Change</strong> the health weights so delay counts three times as much. Does the balanced style still win?',
            '<strong>Add</strong> a seventh scenario from your own experience.',
        ],
        'code': [
            tested('scenarios.py: scenarios, rubric and styles', 'lead_scenarios/scenarios.py'),
            tested('scenarios_lab.py', 'lead_scenarios/scenarios_lab.py', 'lead_scenarios/scenarios_lab'),
            tested('test_scenarios.py', 'lead_scenarios/test_scenarios.py'),
            snippet('Opening script for S2 (untested)', '''"You need the dashboard for the regional review in two weeks; that is doable.
I would ship it with the three checks that stop wrong totals, labelled preview,
and finish the full checks two weeks later. Without those three checks we risk
showing wrong revenue to the regional heads. Shall we agree that plan today?"''', 'text', 'untested'),
        ],
        'verify': ul('Best responses score 9 or 10; worst 1 to 3.', 'Pleaser: risk 14, team −3, health −14.6.',
                     'Purist: exec −3, business −3, health −4.2.', 'Balanced: health 10.3, 5 weeks delay, 105k less saving than the pleaser.'),
        'extend': ul('Have colleagues score the options independently and compare with the rubric.', 'Make effects depend on earlier trust (a trusted architect gets more slack).'),
    },
    'scenarios': [
        {'id': 'sc-cut', 'title': 'The mid-programme budget cut', 'industry': 'Banking', 'kind': 'Finance', 'context': 'The CFO asked for 30% off the platform budget in month six.', 'architecture': 'Lakehouse migration.', 'volume': '1.2m budget.',
         'problem': 'Cutting blindly would remove quality and security work.', 'symptoms': ul('Deadline for an answer in a week.', 'Pressure to agree on the spot.'), 'impact': 'Programme risk.',
         'investigation': ol('Sequence savings.', 'List what each cut risks.'), 'root_cause': 'Company-wide cost pressure.', 'mitigation': 'Ask for a week to return with options.',
         'solution': 'Return with sequenced savings: 22% now from schedules, tiering, rightsizing and commitments; 8% after migration from decommissioning; and the risks of cutting further.',
         'steps': ol('Acknowledge.', 'Sequence.', 'Show risks.', 'Decide.'),
         'code': snippet('Response note (untested)', '''We can deliver 22% this year without touching quality or security work,
and a further 8% when the old cluster is switched off in September.
Cutting the quality work instead would save 300k but put month-end reporting at risk.
Recommendation: approve the 22% plan now; review the remaining 8% in September.''', 'text', 'untested'),
         'alternatives': ul('Pause the programme.'), 'tradeoffs': 'Two weeks of replanning.', 'validation': 'Savings tracked monthly.', 'monitoring': 'Run rate.',
         'interview': '"I came back with how to save, what it risks, and a decision."'},
        {'id': 'sc-pii', 'title': 'The finding a week before go-live', 'industry': 'Insurance', 'kind': 'Integrity', 'context': 'Customer identifiers were found in an analyst sandbox.', 'architecture': 'Analytics platform.', 'volume': '30 analysts.',
         'problem': 'Disclosure would delay go-live; silence would hide a breach risk.', 'symptoms': ul('Unmasked copies.', 'Broad access.'), 'impact': 'Regulatory exposure.',
         'investigation': ol('Scope of copies.', 'Who accessed.'), 'root_cause': 'Sandbox refresh without masking.', 'mitigation': 'Lock the sandbox today.',
         'solution': 'Report the same day, lock and mask, check access logs, re-test, move go-live by one week, fix the refresh process.',
         'steps': ol('Report.', 'Contain.', 'Fix.', 'Re-test.', 'Go live.'),
         'code': snippet('Same-day note (untested)', '''Found today: unmasked customer identifiers in the analyst sandbox (3 tables).
Done: sandbox locked at 14:10; access logs requested.
Next: masked copies and re-test by Thursday; go-live moves from 12 to 19 March.
Data protection officer informed.''', 'text', 'untested'),
         'alternatives': ul('Cancel go-live entirely.'), 'tradeoffs': 'One week delay.', 'validation': 'Masking verified.', 'monitoring': 'Sandbox refresh checks.',
         'interview': '"Bad news travels the same day, with what we are doing about it."'},
        {'id': 'sc-board', 'title': 'Why keep funding the platform?', 'industry': 'Retail', 'kind': 'Board', 'context': 'A new board member questioned the platform budget.', 'architecture': 'Data platform.', 'volume': '3m a year.',
         'problem': 'Previous answers listed technology.', 'symptoms': ul('Board unconvinced.', 'Budget at risk.'), 'impact': 'Possible cut.',
         'investigation': ol('Outcomes delivered.', 'Money saved.', 'Risks reduced.'), 'root_cause': 'Platform framed as technology, not outcomes.', 'mitigation': 'Sponsor support.',
         'solution': 'Outcome-first answer: decisions enabled, money saved, risks reduced, and the next decision with its business case.',
         'steps': ol('Outcomes.', 'Numbers.', 'Next decision.'),
         'code': snippet('Board answer (untested)', '''This year the platform let stores re-price daily instead of weekly (+1.8% margin on fresh),
cut reporting costs by 0.9m, and closed two audit findings on customer data.
Next year's ask, 2.6m, funds supplier analytics with a 14-month payback.''', 'text', 'untested'),
         'alternatives': ul('External benchmark.'), 'tradeoffs': 'Needs outcome tracking.', 'validation': 'Budget approved.', 'monitoring': 'Outcome register.',
         'interview': '"The board funds outcomes, not platforms."'},
    ],
    'questions': [
        Q(1, 'E', 'rubric', 'Conceptual', 'Name the five rubric dimensions.', 'Five.', 'Business framing, evidence, honesty, stakeholder care, decision clarity.', 'Foundations.', 'Speed only.', 'Single criterion.', 'Rubric.'),
        Q(2, 'E', 'pleaser', 'Conceptual', 'Why does a pleasing style fail over time?', 'Risk.', 'Risk accumulates and the team inherits consequences; trust collapses when problems surface.', 'Styles.', 'It does not.', 'Short-term view.', 'Risk.'),
        Q(3, 'E', 'pii', 'Multiple choice', 'Security finds PII in a sandbox a week before go-live. Best response?', 'Integrity.', 'Report today, lock and mask, move go-live by a week.', 'Scenario.', 'Fix it after go-live quietly.', 'Hiding findings.', 'Report.', '#lab',
          options=['Report today, contain, move go-live a week', 'Fix after go-live quietly', 'Cancel the programme', 'Ask the analysts to delete it'], answer=0),
        Q(4, 'E', 'purist', 'Conceptual', 'Why does a purist style fail?', 'Trust.', 'It ignores real business needs and loses executive and business support.', 'Styles.', 'It does not.', 'Quality at any cost.', 'Trust.'),
        Q(5, 'I', 'pattern', 'Scenario', 'What do the best responses have in common?', 'Pattern.', 'Acknowledge the goal, offer a path, name the trade-off, bring evidence, decide.', 'Synthesis.', 'They say yes.', 'Avoiding trade-offs.', 'Pattern.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Play a style through all scenarios and accumulate effects.', 'Accumulate.', "def play(scenarios, pick):\n    state = dict(exec=0, business=0, team=0, risk=0, weeks=0, cost=0)\n    for sc in scenarios:\n        for key, delta in sc['options'][pick(sc)][2].items():\n            state[key] += delta\n    return state", 'Simulation.', 'Score one scenario.', 'Ignoring accumulation.', 'Loop.', '#lab',
          output='   balanced  c a b c a b       +6       +1    +2     3      5    -335      55    10.3'),
        Q(7, 'I', 'cost', 'Scenario', 'What did the balanced style cost, and should you say so?', 'Honesty.', 'Five weeks of delay and 105k less saving; yes, naming the price builds trust.', 'Trade-offs.', 'Nothing.', 'Hiding costs.', 'Name it.', '#lab'),
        Q(8, 'I', 'vendor', 'Conceptual', 'How do you respond to a time-limited vendor discount for a long commitment?', 'TCO.', 'Counter with shorter term, exit and export clauses, price caps; compare TCO both ways; do not decide under artificial deadlines.', 'Vendors.', 'Sign now.', 'Deadline pressure.', 'Counter.'),
        Q(9, 'A', 'public', 'Scenario', 'A team lead challenges your design in steering. Respond.', 'Spike.', 'Acknowledge, separate facts from values, agree a spike, meet one to one, decide with the owner.', 'Disagreement.', 'Pull rank.', 'Public conflict.', 'Spike.', '#lab'),
        Q(10, 'A', 'rushed', 'Scenario', 'The business wants a dashboard in two weeks without quality checks. Respond.', 'Slice.', 'Ship on time with the critical checks and a preview label; full checks shortly after; name the risk of skipping them.', 'Delivery.', 'Refuse.', 'Shipping blind.', 'Slice.', '#lab'),
        Q(11, 'A', 'default', 'Configuration', 'How do you counter your own default style?', 'Prepare.', 'Pleasers prepare the risk sentence; purists prepare the "how we can do it" sentence; rehearse both.', 'Self.', 'Ignore it.', 'Unexamined habits.', 'Counterweight.', '#concepts'),
        Q(12, 'A', 'system', 'Scenario', 'The same scenario keeps recurring. What does it tell you?', 'Structure.', 'A missing process: intake, FinOps reporting, pre-wiring or security controls; fix the system.', 'Leadership.', 'Bad luck.', 'Firefighting.', 'System.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a leadership practice programme for new data architects.', 'Practice.', 'Scenario library from real incidents, rubric, role-play with stakeholders, scripts, feedback, quarterly review of real situations.', 'Synthesis.', 'Reading only.', 'No practice.', 'Practice.', '#concepts'),
        Q(14, 'X', 'board', 'Scenario', 'Answer the board: why keep funding the data platform?', 'Outcomes.', 'Outcomes delivered, money saved, risks reduced, the next decision and its business case; no technology names.', 'Executive.', 'Technology tour.', 'Promises without evidence.', 'Outcomes.', '#scenarios'),
        Q(15, 'X', 'reflect', 'Open-ended', 'Which scenario would you find hardest, and how will you prepare?', 'Reflection.', 'Name it, write the two-minute opening, rehearse with a colleague playing the stakeholder, and plan the evidence you will need.', 'Growth.', 'None.', 'Avoiding hard ones.', 'Prepare.', '#concepts'),
    ],
    'mistakes': [
        M('Saying yes in the room', 'Pleasant.', 'Risk piles up.', 'Name the trade-off.', 'Truly low-risk asks.'),
        M('Saying no without a path', 'Protects quality.', 'Lost trust.', 'Offer a slice.', 'Unsafe requests.'),
        M('Hiding a finding', 'Protects the date.', 'Breach and lost trust.', 'Report same day.', 'None.'),
        M('Deciding under artificial deadlines', 'Fear of losing a deal.', 'Lock-in.', 'Counter and compare.', 'None.'),
        M('Pulling rank in public', 'Ends the discussion.', 'Team trust lost.', 'Spike and one-to-one.', 'Emergencies.'),
        M('Technology answers to business questions', 'Familiar.', 'Budget at risk.', 'Outcomes first.', 'None.')],
    'decision': {'intro': 'Which tool from this module for which scenario?', 'rows': [
        ('Budget cut demand', 'Sequenced FinOps savings with risks', 'Chapter on FinOps.'),
        ('Rushed request', 'Minimal-quality slice with a label', 'Stakeholder alignment.'),
        ('Uncomfortable finding', 'Same-day disclosure and containment', 'Executive communication.'),
        ('Vendor pressure', 'TCO with exit terms', 'Vendor selection.'),
        ('Public challenge', 'Facts versus values and a spike', 'Reviews and disagreements.')]},
    'assessment': {
        'quiz': [
            Z('Health', 'Programme health of the balanced style?', ['10.3', '-4.2', '-14.6', '0'], 'Best.'),
            Z('Risk', 'Risk points accumulated by the pleaser?', ['14', '3', '0', '6'], 'Yes to everything.'),
            Z('Purist', 'Executive trust change for the purist?', ['-3', '+6', '+4', '0'], 'Refusals.'),
            Z('Delay', 'Weeks of delay for the balanced style?', ['5', '1', '2', '0'], 'Honest cost.'),
            Z('S3', 'Best score in the sandbox scenario?', ['10/10', '9/10', '4/10', '1/10'], 'Report and contain.'),
            Z('Pattern', 'First step of the opening pattern?', ['Acknowledge the goal', 'State the risk', 'Pull rank', 'Ask for budget'], 'Acknowledge.')],
        'assignment': '<p>Choose three of the six scenarios (or your own). For each, write your two-minute opening, score it on the rubric, and ask a colleague to score it too. Identify your default style and write the counterweight sentence you will practise.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: openings 4, scoring and comparison 3, reflection 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Acknowledge, propose, trade-off, evidence, decide.', 'Pleasers accumulate risk.', 'Purists lose trust.', 'Name the price of your advice.', 'Know your default.', 'Recurring scenarios need structure.'],
        'terms': [('Rubric', 'Dimensions for judging a response.'), ('Pleaser', 'Says yes in the room.'), ('Purist', 'Protects quality at any cost.'), ('Balanced response', 'Meets the need with honest trade-offs.'), ('Opening', 'The first two minutes.')],
        'configs': [('SCENARIOS', 'scenarios.py', 'Options, scores, effects'), ('RUBRIC', 'scenarios.py', 'Dimensions'), ('pick', 'scenarios.py', 'Style rules'), ('outcome', 'scenarios.py', 'Health weights')],
        'practices': ['Rehearse openings.', 'Role-play with colleagues.', 'Keep a scenario journal.', 'Review real situations quarterly.'],
        'talking': ['I name the price of my advice.', 'Bad news travels the same day.', 'Fix the system, not only the moment.']},
    'references': [
        {'title': 'Kerry Patterson et al.: Crucial Conversations (overview)', 'url': 'https://cruciallearning.com/crucial-conversations-book/', 'version': '3rd edition', 'note': 'High-stakes conversations.'},
        {'title': 'Gregor Hohpe: The Software Architect Elevator', 'url': 'https://architectelevator.com/book/', 'version': '2020', 'note': 'Architects between business and engineering.'},
        {'title': 'Harvard Business Review: How to Disagree with Someone More Powerful than You', 'url': 'https://hbr.org/2016/03/how-to-disagree-with-someone-more-powerful-than-you', 'version': '2016', 'note': 'Disagreeing upward.'},
        {'title': 'FinOps Foundation: FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Cost conversations with finance.'}],
}
