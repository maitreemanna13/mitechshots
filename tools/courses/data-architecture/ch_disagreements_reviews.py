"""Chapter: Architecture reviews and resolving disagreements (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/arch_review (Python standard library).
People, scores and review volumes are fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'disagreements-reviews',
    'title': 'Architecture Reviews and Resolving Disagreements',
    'description': 'Split disagreements into facts and values, settle facts with evidence, and run reviews that decide '
                   'in days, not weeks.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 30,
    'prerequisites': ['Roadmaps and standards (previous chapter).', 'Presenting and defending an architecture (this module).'],
    'objectives': [
        'Make each person\'s criteria, weights and scores explicit in a design disagreement.',
        'Separate disagreements about facts (scores) from disagreements about values (weights).',
        'Settle facts with a time-boxed spike, and send value questions to a named decision owner.',
        'Design a review process (written review with escalation) that keeps lead times short.',
        'Record decisions, dissent and commitments so the organisation can move on.',
    ],
    'why': '<p>Architecture disagreements often go round in circles because people argue about different things at once: one about latency numbers, another about how much latency matters, a third about cost. Review boards that meet fortnightly add weeks of waiting on top. Both problems slow delivery and wear down trust.</p>'
           '<p>The lab follows a choice between streaming and five-minute micro-batch for trading positions. Four people split two-two. Their scores for the same option differ by up to two points on run cost and operational complexity, so they are partly arguing about facts. After a two-week spike produces agreed scores, three of four prefer micro-batch; the head of trading still prefers streaming because they give latency 50% of the weight, and streaming wins on the agreed facts from 45%. That is a values question for the decision owner. Separately, a fortnightly board with six slots per meeting gave a median wait of 21 days for 63 reviews; written asynchronous review with escalation of 15% gave 5.2 days.</p>',
    'roles': ['Data Architect', 'Principal Engineer', 'Head of Data', 'Engineering Manager'],
    'outcomes': ['A facts-versus-values analysis.', 'A decision record with dissent.', 'A faster review process.'],
    'concepts': {
        'simple': ul(
            '<strong>Fact disagreement</strong>: people believe different things about an option, such as its cost or latency.',
            '<strong>Value disagreement</strong>: people agree on the facts but care about criteria differently.',
            '<strong>Spike</strong>: a short, time-boxed experiment to settle factual questions.',
            '<strong>Decision owner</strong>: the one person accountable for making the call when values conflict.',
            '<strong>Disagree and commit</strong>: voicing dissent, then supporting the decision once it is made.'),
        'intermediate': '''
<p><strong>Make it explicit.</strong> Ask each person for criteria weights and scores per option. The same table that looked like a deadlock becomes a map: in the lab, everyone agreed on the criteria, but scores for streaming\'s run cost ranged from 1 to 3 and operational complexity from 1 to 3. Those are questions with answers.</p>
<p><strong>Settle facts with evidence.</strong> A two-week spike (measured latency, metered cost, an on-call drill, a skills survey) produced agreed scores. With the same weights as before, three of four now preferred micro-batch. Evidence changed two minds without an argument.</p>
<p><strong>Name the values question.</strong> The remaining disagreement is how much latency is worth. Streaming wins on the agreed facts when latency carries at least 45% of the weight. Say that plainly and give it to the decision owner, with the trading desk\'s case and the cost of meeting it.</p>''',
        'advanced': '''
<p><strong>Decision rights.</strong> Agree in advance who decides what: a RAPID or DACI-style split (recommend, agree, perform, input, decide) for architecture decisions. Without it, disagreements escalate to whoever is most senior in the room, which feels arbitrary.</p>
<p><strong>Written reviews.</strong> Replace most synchronous board slots with written design documents (RFCs) reviewed within a service level (for example five working days), with a board slot reserved for escalated disagreements and high-impact decisions. In the lab, this cut the median wait from 21 days to 5.2, and no review waited more than three weeks.</p>
<p><strong>Record dissent.</strong> The decision record lists the options, the agreed facts, the values question, who decided, and the dissent. People commit more easily when their view is recorded and the conditions for revisiting are written down ("revisit if latency complaints exceed five per month").</p>''',
        'architect': '''
<p><strong>Review as teaching.</strong> Good reviews improve designs and spread judgement. Comment on reasoning and risks, separate blocking issues from suggestions, and turn recurring findings into standards or templates.</p>
<p><strong>Conflict without damage.</strong> Disagree about the work, not the person. Use one-to-ones for strong disagreements before group sessions; never surprise someone with criticism in front of their leaders.</p>
<p><strong>When to escalate.</strong> Escalate value conflicts that cross teams or budgets, with a short note that both sides have read. Escalating facts is a sign that the spike has not been done.</p>''',
    },
    'diagrams': [
        {'id': 'split', 'title': 'Facts first, then values',
         'caption': 'Who prefers what, before and after evidence.',
         'svg': '''<svg viewBox="0 0 660 160" role="img" aria-labelledby="dr-t dr-d" class="dg">
<title id="dr-t">Disagreement before and after evidence</title>
<desc id="dr-d">Before the spike, two people prefer streaming and two prefer micro-batch. After agreed scores from the spike, one prefers streaming and three prefer micro-batch. The remaining disagreement is about the weight of latency, a values question for the decision owner; streaming wins from a 45% latency weight.</desc>
<rect class="dg-box" x="10" y="20" width="200" height="110"/><text class="dg-txt" x="20" y="44">before spike</text><text class="dg-mut" x="20" y="70">streaming: 2</text><text class="dg-mut" x="20" y="92">micro-batch: 2</text>
<rect class="dg-box" x="230" y="20" width="200" height="110"/><text class="dg-txt" x="240" y="44">agreed facts</text><text class="dg-mut" x="240" y="70">streaming: 1</text><text class="dg-mut" x="240" y="92">micro-batch: 3</text>
<rect class="dg-acc" x="450" y="20" width="200" height="110"/><text class="dg-txt" x="460" y="44">values question</text><text class="dg-mut" x="460" y="70">latency weight 45%+</text><text class="dg-mut" x="460" y="92">decision owner decides</text>
<line class="dg-line" x1="210" y1="75" x2="230" y2="75"/><line class="dg-line" x1="430" y1="75" x2="450" y2="75"/></svg>'''},
        {'id': 'wait', 'title': 'Review wait times',
         'caption': '63 reviews in 26 weeks.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="rw-t rw-d" class="dg">
<title id="rw-t">Board versus asynchronous review</title>
<desc id="rw-d">Fortnightly board with six slots: median 21.0 days, p90 40.7 days, 51% over three weeks. Asynchronous written review with 15% escalated: median 5.2 days, p90 11.2 days, none over three weeks.</desc>
<text class="dg-txt" x="10" y="30">board median</text><rect class="dg-box" x="200" y="18" width="210" height="16"/><text class="dg-mut" x="418" y="30">21.0 days (p90 40.7)</text>
<text class="dg-txt" x="10" y="74">async median</text><rect class="dg-acc" x="200" y="62" width="52" height="16"/><text class="dg-mut" x="260" y="74">5.2 days (p90 11.2)</text></svg>'''},
    ],
    'lab': {
        'goal': 'Split a two-against-two design disagreement into facts and values, settle the facts with evidence, find the values break-even, and compare review processes.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>review.py</code> holds two options, five criteria, four people with weights and scores, agreed scores after a spike, a break-even search on the latency weight, a seeded arrival stream of design reviews, a fortnightly board with limited slots and rework, and an asynchronous process with escalation.</p>',
        'steps': [
            '<strong>Run</strong> <code>python review_lab.py</code>. Which disagreements were facts and which were values?',
            '<strong>Change</strong> the spike result for micro-batch latency from 4 to 3. Who changes their mind?',
            '<strong>Give</strong> the board eight slots per meeting. Does it catch up with asynchronous review?',
            '<strong>Write</strong> the decision record for the lab decision, including the dissent and a revisit condition.',
        ],
        'code': [
            tested('review.py: facts versus values and review processes', 'arch_review/review.py'),
            tested('review_lab.py', 'arch_review/review_lab.py', 'arch_review/review_lab'),
            tested('test_review.py', 'arch_review/test_review.py'),
            snippet('Decision record with dissent (untested)', '''# ADR-057: Positions refresh by 5-minute micro-batch
Decision owner: Head of Data   Date: 2027-01-20
Agreed facts (spike): streaming latency 5, micro-batch 4; run cost 3 vs 4; ops complexity 3 vs 4
Values question: weight of latency; streaming wins from 45%
Decision: micro-batch now; streaming for the two intraday risk feeds only
Dissent: Head of Trading prefers full streaming (latency weight 50%)
Revisit if: desk latency complaints > 5 per month, or streaming run cost falls 25%''', 'markdown', 'untested'),
        ],
        'verify': ul('Before evidence: two prefer streaming, two micro-batch.', 'Fact gaps: streaming run cost [3, 3, 2, 1] and operational complexity [3, 2, 1, 2].',
                     'After the spike: three prefer micro-batch; streaming wins from a 45% latency weight.', 'Board median 21.0 days (51% over three weeks); async 5.2 days.'),
        'extend': ul('Add a third option (streaming for two feeds only) and score it.', 'Add reviewer availability to the async model.', 'Track time from escalation to decision.'),
    },
    'scenarios': [
        {'id': 'sc-circle', 'title': 'Three meetings, no decision', 'industry': 'Banking', 'kind': 'Disagreement', 'context': 'Teams argued about streaming versus micro-batch for weeks.', 'architecture': 'Positions platform.', 'volume': 'Four senior stakeholders.',
         'problem': 'The decision kept being deferred.', 'symptoms': ul('Same arguments each meeting.', 'People quoting different cost numbers.'), 'impact': 'Six weeks lost.',
         'investigation': ol('Collect weights and scores per person.', 'Find score gaps.'), 'root_cause': 'Facts and values mixed; no decision owner named.', 'mitigation': 'Stop meeting until data exists.',
         'solution': 'Explicit table, spike for the factual gaps, break-even on the values question, decision owner decides, record dissent.',
         'steps': ol('Table.', 'Spike.', 'Break-even.', 'Decide.', 'Record.'),
         'code': snippet('Spike charter (untested)', '''Questions: streaming run cost at our volume; on-call effort; micro-batch latency at p95
Time box: 2 weeks, 2 engineers
Outputs: metered cost, p95 latency for both, on-call drill notes, skills survey
Decision meeting: 2027-01-20 with Head of Data''', 'text', 'untested'),
         'alternatives': ul('Escalate immediately.'), 'tradeoffs': 'Two weeks of spike work.', 'validation': 'Decision made in one meeting.', 'monitoring': 'Revisit conditions.',
         'interview': '"I separate what we can measure from what we have to choose."'},
        {'id': 'sc-board', 'title': 'The fortnightly bottleneck', 'industry': 'Retail', 'kind': 'Review process', 'context': 'All designs went through a fortnightly architecture board.', 'architecture': 'Many teams.', 'volume': '60 reviews in six months.',
         'problem': 'Teams waited weeks for approval and started bypassing reviews.', 'symptoms': ul('Median wait three weeks.', 'Designs built before review.'), 'impact': 'Reviews lost their value.',
         'investigation': ol('Measure wait times.', 'Classify reviews by impact.'), 'root_cause': 'Synchronous slots for every review.', 'mitigation': 'Extra sessions.',
         'solution': 'Written RFCs with a five-day review service level; board time only for escalations and high-impact decisions; publish wait times.',
         'steps': ol('RFC template.', 'Service level.', 'Escalation rule.', 'Metrics.'),
         'code': snippet('RFC review rule (untested)', '''rfc_review:
  reviewers: [domain architect, platform lead, security if data classification >= confidential]
  service_level_days: 5
  escalate_to_board_if: [unresolved blocking comment, cross-team budget, new vendor]''', 'yaml', 'untested'),
         'alternatives': ul('Bigger board.'), 'tradeoffs': 'Less face-to-face discussion.', 'validation': 'Median 5.2 days in the model.', 'monitoring': 'Wait time and bypass rate.',
         'interview': '"Most reviews need readers, not a meeting."'},
        {'id': 'sc-commit', 'title': 'The decision that would not stay made', 'industry': 'Telecom', 'kind': 'Commitment', 'context': 'A losing side kept reopening a database choice.', 'architecture': 'Analytics store.', 'volume': 'Two teams.',
         'problem': 'Work stalled as the debate restarted every month.', 'symptoms': ul('Same proposal resubmitted.', 'Side projects on the rejected option.'), 'impact': 'Wasted effort and friction.',
         'investigation': ol('Was dissent recorded?', 'Were revisit conditions set?'), 'root_cause': 'No decision record with dissent and revisit conditions.', 'mitigation': 'Leader reaffirms decision.',
         'solution': 'Decision record with dissent and explicit revisit triggers; disagree-and-commit expectation agreed with the teams.',
         'steps': ol('Record.', 'Triggers.', 'Agree commitment.'),
         'code': snippet('Revisit triggers (untested)', '''revisit_if:
  - p95 query time > 10 s on top 20 dashboards for 4 weeks
  - storage cost > 1.5x forecast
  - vendor end-of-life announced''', 'yaml', 'untested'),
         'alternatives': ul('Time-boxed trial of both.'), 'tradeoffs': 'Some decisions revisited later.', 'validation': 'No reopening without a trigger.', 'monitoring': 'Trigger metrics.',
         'interview': '"Dissent is recorded, and so are the conditions to revisit."'},
    ],
    'questions': [
        Q(1, 'E', 'types', 'Conceptual', 'What are the two kinds of disagreement in design decisions?', 'Two.', 'Facts (what an option does or costs) and values (how much each criterion matters).', 'Foundations.', 'Right and wrong.', 'Treating all as opinion.', 'Facts and values.'),
        Q(2, 'E', 'spike', 'Conceptual', 'What is a spike for?', 'Evidence.', 'A short, time-boxed experiment that settles factual questions.', 'Evidence.', 'Building the product.', 'Unbounded experiments.', 'Time-boxed.'),
        Q(3, 'E', 'owner', 'Multiple choice', 'Who settles a values disagreement?', 'Owner.', 'The named decision owner.', 'Decision rights.', 'Whoever argues longest.', 'Seniority by default.', 'Owner.', '#concepts',
          options=['The named decision owner', 'Whoever argues longest', 'A majority vote', 'The vendor'], answer=0),
        Q(4, 'E', 'commit', 'Conceptual', 'What does disagree and commit mean?', 'Support.', 'Voice dissent during the decision, then support it fully once made.', 'Culture.', 'Silent agreement.', 'Reopening decisions.', 'Commit.'),
        Q(5, 'I', 'changed', 'Scenario', 'Why did two people change their preference after the spike?', 'Facts.', 'Their scores for streaming cost and complexity were replaced by measured values; with the same weights, micro-batch won.', 'Lab.', 'They were persuaded.', 'Arguing values first.', 'Evidence.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that returns which option a person prefers and by how much.', 'Weighted.', 'def preference(weights, scores, options):\n    a, b = (sum(w * s for w, s in zip(weights, scores[o])) / sum(weights) for o in options)\n    return (options[0] if a > b else options[1]), a - b', 'Analysis.', 'Count criteria won.', 'Unweighted.', 'Weighted.', '#lab',
          output='   Head of Trading prefers streaming (Kafka + Flink) (+0.20)'),
        Q(7, 'I', 'breakeven', 'Scenario', 'What does "streaming wins from a 45% latency weight" tell the decision owner?', 'Values.', 'The choice depends only on how much latency is worth; above 45% streaming, below micro-batch.', 'Decision.', 'Streaming is 45% better.', 'Misreading.', 'Break-even.', '#lab'),
        Q(8, 'I', 'rfc', 'Conceptual', 'What is an RFC-style review?', 'Written.', 'A written design document reviewed asynchronously within a service level, escalated only when needed.', 'Process.', 'A meeting.', 'Every review in a board.', 'Written.'),
        Q(9, 'A', 'rights', 'Architecture design', 'Design decision rights for architecture decisions.', 'RAPID.', 'Per decision type: who recommends, who must agree (e.g. security), who gives input, who decides, who performs; published and used.', 'Governance.', 'Boss decides.', 'Unclear rights.', 'Explicit.', '#concepts'),
        Q(10, 'A', 'process', 'Scenario', 'Board reviews take three weeks. Redesign the process.', 'Async.', 'Written RFCs with a five-day service level, reviewers by data classification and domain, board for escalations and high-impact decisions, publish wait times.', 'Process.', 'More board meetings.', 'Synchronous by default.', 'Async first.', '#lab'),
        Q(11, 'A', 'feedback', 'Configuration', 'How should review comments be written?', 'Clear.', 'Mark blocking versus suggestion, explain the risk, propose an alternative, and turn recurring comments into standards.', 'Review.', 'Short and blunt.', 'Unlabelled comments.', 'Labelled.', '#concepts'),
        Q(12, 'A', 'escalate', 'Scenario', 'When should a design disagreement be escalated?', 'Values.', 'When facts are settled and a value conflict crosses teams or budgets; with a short note both sides have read.', 'Escalation.', 'Immediately.', 'Escalating facts.', 'After evidence.', '#concepts'),
        Q(13, 'X', 'system', 'Architecture design', 'Design an architecture governance process for 20 teams.', 'System.', 'Decision rights, RFC template, review service levels, escalation board, decision records with dissent and revisit triggers, findings turned into standards, metrics on waits and bypasses.', 'Synthesis.', 'One central board.', 'Gatekeeping.', 'System.', '#concepts'),
        Q(14, 'X', 'personal', 'Scenario', 'A disagreement has become personal between two leads. What do you do?', 'Separate.', 'Meet each one to one, restate the technical question, get the facts settled, involve the decision owner, keep meetings focused on criteria.', 'People.', 'Pick a side publicly.', 'Ignoring tension.', 'One-to-ones.', '#scenarios'),
        Q(15, 'X', 'wrong', 'Open-ended', 'The decision you argued for turns out wrong. How do you handle it?', 'Own it.', 'Say so early, use the revisit triggers, share what the evidence missed, and update the decision record.', 'Integrity.', 'Defend it.', 'Hiding mistakes.', 'Own it.', '#concepts'),
    ],
    'mistakes': [
        M('Arguing facts and values together', 'Natural.', 'Endless meetings.', 'Table, spike, then values.', 'None.'),
        M('No decision owner', 'Consensus culture.', 'Deadlock.', 'Name one owner.', 'Small reversible choices.'),
        M('Every review in a board', 'Thorough.', 'Weeks of waiting.', 'Written review with escalation.', 'High-impact decisions.'),
        M('Dissent not recorded', 'Avoids conflict.', 'Decisions reopened.', 'Record dissent and triggers.', 'None.'),
        M('Escalating facts', 'Faster.', 'Executives guess.', 'Spike first.', 'Urgent incidents.'),
        M('Unlabelled review comments', 'Quick.', 'Authors cannot prioritise.', 'Blocking versus suggestion.', 'None.')],
    'decision': {'intro': 'What to do with each kind of disagreement?', 'rows': [
        ('Different scores for the same option', 'Spike for evidence', 'Facts have answers.'),
        ('Same facts, different weights', 'Decision owner with break-even', 'Values need an owner.'),
        ('Routine design review', 'Written RFC, five-day service level', 'Fast and documented.'),
        ('Cross-team value conflict', 'Escalate with a joint note', 'Right level decides.'),
        ('Decision being reopened', 'Check revisit triggers', 'Stability.')]},
    'assessment': {
        'quiz': [
            Z('Split', 'Initial split?', ['Two against two', 'Three against one', 'All agree', 'One against three'], 'Before evidence.'),
            Z('After', 'Preferring micro-batch after the spike?', ['3', '2', '4', '1'], 'Facts settled.'),
            Z('BE', 'Latency weight from which streaming wins?', ['45%', '50%', '30%', '15%'], 'Break-even.'),
            Z('Gap', 'Which streaming criterion had scores from 1 to 3?', ['Run cost', 'Latency', 'Ecosystem fit', 'Team skills'], 'Fact gap.'),
            Z('Board', 'Board median wait?', ['21.0 days', '5.2 days', '40.7 days', '14 days'], 'Fortnightly.'),
            Z('Async', 'Async median wait?', ['5.2 days', '21.0 days', '11.2 days', '1 day'], 'Written review.')],
        'assignment': '<p>Take a design disagreement you have seen. Build the weights and scores table for each person, find the fact gaps, write a spike charter, compute the values break-even, and write the decision record with dissent and revisit triggers. Propose a review process for your organisation with service levels.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: table 2, fact gaps and spike 3, break-even and record 3, process 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Make weights and scores explicit.', 'Facts: spike.', 'Values: decision owner.', 'Break-even frames the choice.', 'Written review, escalate exceptions.', 'Record dissent and triggers.'],
        'terms': [('Fact gap', 'Different scores for the same thing.'), ('Values question', 'Different weights.'), ('Spike', 'Time-boxed experiment.'), ('RFC', 'Written design proposal.'), ('Disagree and commit', 'Dissent, then support.')],
        'configs': [('PEOPLE', 'review.py', 'Weights and scores'), ('EVIDENCE', 'review.py', 'Agreed scores'), ('capacity', 'board_process', 'Board slots'), ('escalate', 'async_process', 'Share escalated')],
        'practices': ['Spike charters with dates.', 'Five-day review service level.', 'Dissent in every ADR.', 'Publish review wait times.'],
        'talking': ['Separate what we can measure from what we must choose.', 'Most reviews need readers, not a meeting.', 'Dissent recorded, triggers written.']},
    'references': [
        {'title': 'Bain: RAPID decision-making', 'url': 'https://www.bain.com/insights/rapid-tool-to-clarify-decision-accountability/', 'version': 'current', 'note': 'Decision roles.'},
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'ADRs.'},
        {'title': 'Google: Code review developer guide', 'url': 'https://google.github.io/eng-practices/review/', 'version': 'current', 'note': 'Review speed and comment practice.'},
        {'title': 'Martin Fowler: Scaling the practice of architecture, conversationally', 'url': 'https://martinfowler.com/articles/scaling-architecture-conversationally.html', 'version': '2021', 'note': 'Advice process and decision records.'}],
}
