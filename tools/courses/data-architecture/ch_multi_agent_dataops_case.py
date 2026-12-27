"""Chapter: Case study, a multi-agent DataOps assistant (Module 18).

Original explanations, examples and diagrams. Tested code: tools/course_code/dataops_case (Python standard library).
Agent accuracies are modelled, seeded probabilities so the comparison is repeatable; the company is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'multi-agent-dataops-case-study',
    'title': 'Case Study: A Multi-Agent DataOps Assistant',
    'description': 'Compare four multi-agent DataOps designs on one month of incidents: specialists, correlation, '
                   'verifier and approvals.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Modelled agent accuracies, seeded; replace them with your own evaluation results.',
    'lab_minutes': 40,
    'prerequisites': ['Multi-agent systems, human-in-the-loop and agent evaluation (earlier Module 18 chapters).', 'Agent projects lab (previous chapter).'],
    'objectives': [
        'Frame a DataOps assistant as a set of root causes, events and right actions that can be graded.',
        'Compare a generalist agent, a supervisor with specialists, an incident correlator and a verifier with approvals.',
        'Explain why correlating events into incidents matters more than a better model.',
        'Test robustness to router errors and to a specialist outage with a safe fallback.',
        'Present the result as human hours saved, wrong actions avoided and remaining human work.',
    ],
    'why': '<p>DataOps teams spend much of their time on repetitive incidents: failed jobs, quality alerts, cost spikes and access requests. A multi-agent assistant is an attractive idea, but the design choices decide whether it saves time or creates more work. One upstream outage can fail eight jobs and freshness checks; an assistant that treats each alert separately sends eight tickets and may rerun eight jobs that cannot succeed.</p>'
           '<p>This case study follows Corvane Energy through one month: 180 root causes produced 401 events, which took on-call 123.4 hours by hand. A single generalist agent resolved 64% of causes correctly, took 85 wrong actions and made 221 duplicate tickets. A supervisor with four specialists reached 76% at half the tokens. Adding an incident correlator cut duplicates from 221 to 25 and human time from 73.8 to 33.5 hours. A verifier with risk-based approvals cut wrong actions from 24 to 1 and brought human time to 22.3 hours, 82% below manual handling.</p>',
    'roles': ['Data Platform Lead', 'Data Architect', 'Site Reliability Engineer', 'AI Application Developer'],
    'outcomes': ['A graded design comparison.', 'A robustness check.', 'A business case in human hours.'],
    'concepts': {
        'simple': ul(
            '<strong>Event</strong>: one alert, failed job, quality check or request.',
            '<strong>Root cause</strong>: the single problem behind one or more events, such as an upstream outage.',
            '<strong>Right action</strong>: what should happen for that root cause: wait and notify, add a cast rule, quarantine a batch, resize a cluster, route to an owner, or escalate.',
            '<strong>Specialist agent</strong>: an agent with a small tool set for one domain (pipelines, quality, cost, access).',
            '<strong>Incident correlator</strong>: a step that groups events with the same root cause into one incident before any agent acts.'),
        'intermediate': '''
<p><strong>The four designs.</strong></p>
<ol>
<li><strong>Single generalist agent</strong>: one agent with every tool handles each event. Large tool lists confuse the choice, and every event is handled on its own.</li>
<li><strong>Supervisor with four specialists</strong>: a router sends each event to a domain specialist with a small tool set. A misrouted event usually reaches a specialist that lacks the right tool and escalates.</li>
<li><strong>Plus an incident correlator</strong>: events that share a root cause (by lineage and time window) are merged before routing, so each cause is handled about once.</li>
<li><strong>Plus a verifier and risk approvals</strong>: a verifier checks each proposed action against the evidence; medium- and high-risk actions need a human approval.</li>
</ol>
<p><strong>Grading.</strong> The month is synthetic, so every root cause has a known right action. A cause counts as resolved only if the right action happened and no wrong action did. Escalations are safe but cost human time.</p>''',
        'advanced': '''
<p><strong>Correlation beats model quality.</strong> Going from a generalist to specialists cut wrong actions from 85 to 45. Correlation cut them again to 24, because fewer handlings mean fewer chances to be wrong, and removed 196 duplicate tickets. In DataOps, the unit of work is the incident, not the alert.</p>
<p><strong>The verifier trade.</strong> The verifier and approvals turned 23 wrong actions into escalations: escalations rose from 21 to 44 and approvals from 16 to 99, but wrong actions fell to 1. A wrong action cost 60 minutes of cleanup in the model; an escalation cost 20 and an approval 3, so the trade saved 11 hours.</p>
<p><strong>Robustness.</strong> At 70% router accuracy, resolution fell from 87% to 74% and escalations rose to 73, but wrong actions stayed at 1: misrouted events reach specialists that lack the tool and hand over. When the cost specialist was down for a third of the month, the fallback escalated 3 more causes with no new wrong actions. Design for safe failure: when unsure or degraded, hand over.</p>''',
        'architect': '''
<p><strong>Where the remaining time goes.</strong> In the final design, 14.7 of 22.3 hours are escalations: novel causes, misroutes and verifier blocks. That is the next improvement target: better routing, a runbook for the most common escalations, or a new specialist. Approvals take 5.0 hours; once a kind has a long clean record, move it from approved to automatic.</p>
<p><strong>Rollout.</strong> Start with the correlator and read-only diagnosis (it saves the duplicate work with no write risk), then specialists with approvals, then automation for low-risk kinds. Track resolved share, wrong actions, human hours and tokens monthly against the manual baseline.</p>
<p><strong>Ownership.</strong> Each specialist has an owning team that maintains its tools, runbooks and evaluation set. The platform team owns the router, correlator, verifier, approval service and the shared evaluation harness.</p>''',
    },
    'diagrams': [
        {'id': 'design', 'title': 'Final design',
         'caption': 'Correlate first, route to specialists, verify, approve by risk.',
         'svg': '''<svg viewBox="0 0 680 180" role="img" aria-labelledby="do-t do-d" class="dg">
<title id="do-t">Multi-agent DataOps assistant</title>
<desc id="do-d">Events from pipelines, quality checks, cost monitors and access requests go to an incident correlator that merges events with one root cause. A router sends each incident to one of four specialists: pipeline, quality, cost or access. A verifier checks each proposed action; medium and high risk actions go to a human approver; blocked or unknown incidents are escalated to on-call.</desc>
<rect class="dg-box" x="10" y="60" width="100" height="50"/><text class="dg-txt" x="20" y="90">events</text>
<rect class="dg-acc" x="130" y="60" width="120" height="50"/><text class="dg-txt" x="140" y="82">correlator</text><text class="dg-mut" x="140" y="100">incidents</text>
<rect class="dg-box" x="270" y="60" width="90" height="50"/><text class="dg-txt" x="280" y="90">router</text>
<rect class="dg-box" x="380" y="10" width="130" height="34"/><text class="dg-txt" x="390" y="32">pipeline</text>
<rect class="dg-box" x="380" y="52" width="130" height="34"/><text class="dg-txt" x="390" y="74">quality</text>
<rect class="dg-box" x="380" y="94" width="130" height="34"/><text class="dg-txt" x="390" y="116">cost</text>
<rect class="dg-box" x="380" y="136" width="130" height="34"/><text class="dg-txt" x="390" y="158">access</text>
<rect class="dg-acc" x="530" y="40" width="140" height="40"/><text class="dg-txt" x="540" y="65">verifier</text>
<rect class="dg-box" x="530" y="100" width="140" height="40"/><text class="dg-txt" x="540" y="125">approve / escalate</text>
<line class="dg-line" x1="110" y1="85" x2="130" y2="85"/><line class="dg-line" x1="250" y1="85" x2="270" y2="85"/><line class="dg-line" x1="360" y1="85" x2="380" y2="85"/>
<line class="dg-line" x1="510" y1="60" x2="530" y2="60"/><line class="dg-line" x1="600" y1="80" x2="600" y2="100"/></svg>'''},
        {'id': 'hours', 'title': 'Human hours a month',
         'caption': 'Same 180 root causes, 401 events.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="dh-t dh-d" class="dg">
<title id="dh-t">Human hours by design</title>
<desc id="dh-d">Manual handling 123.4 hours; single generalist agent 107.5; supervisor and specialists 73.8; plus correlator 33.5; plus verifier and approvals 22.3, 82% below manual.</desc>
<text class="dg-txt" x="10" y="28">manual</text><rect class="dg-box" x="220" y="16" width="370" height="16"/><text class="dg-mut" x="596" y="28">123.4</text>
<text class="dg-txt" x="10" y="62">generalist</text><rect class="dg-box" x="220" y="50" width="322" height="16"/><text class="dg-mut" x="548" y="62">107.5</text>
<text class="dg-txt" x="10" y="96">specialists</text><rect class="dg-box" x="220" y="84" width="221" height="16"/><text class="dg-mut" x="447" y="96">73.8</text>
<text class="dg-txt" x="10" y="130">+ correlator</text><rect class="dg-box" x="220" y="118" width="100" height="16"/><text class="dg-mut" x="326" y="130">33.5</text>
<text class="dg-txt" x="10" y="164">+ verifier, approvals</text><rect class="dg-acc" x="220" y="152" width="67" height="16"/><text class="dg-mut" x="293" y="164">22.3 (-82%)</text></svg>'''},
    ],
    'lab': {
        'goal': 'Simulate one month of DataOps events, compare four multi-agent designs against a manual baseline, and test robustness to routing errors and a specialist outage.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>dataops.py</code> generates root causes and correlated events, models each design\'s choices with seeded probabilities (one random stream per event, so designs differ only by their logic), and counts resolved causes, wrong actions, duplicates, escalations, approvals, human minutes and tokens. Human minutes per item: approval 3, escalation 20, cleanup of a wrong action 60, duplicate ticket 4.</p>',
        'steps': [
            '<strong>Run</strong> <code>python dataops_lab.py</code>. Which single change saved the most human time?',
            '<strong>Set</strong> <code>APPROVER_CATCH</code> to 0.1 (rubber-stamping) and compare wrong actions in the final design.',
            '<strong>Change</strong> the cleanup cost to 15 minutes. Is the verifier still worth it?',
            '<strong>Add</strong> a fifth specialist for novel causes that proposes a runbook draft, and measure escalation time.',
        ],
        'code': [
            tested('dataops.py: month generator and designs', 'dataops_case/dataops.py'),
            tested('dataops_lab.py', 'dataops_case/dataops_lab.py', 'dataops_case/dataops_lab'),
            tested('test_dataops.py', 'dataops_case/test_dataops.py'),
        ],
        'verify': ul('180 causes, 401 events; manual 123.4 hours.', 'Generalist 64% resolved, 85 wrong, 221 duplicates.',
                     'Correlator: duplicates 25, human 33.5 h. Final: 87% resolved, 1 wrong, 22.3 h.',
                     'Router 70%: 74% resolved, 73 escalations, still 1 wrong. Cost specialist down: escalations 44 to 47.'),
        'extend': ul('Model time to resolve with queues per specialist.', 'Add false merges to the correlator and measure missed causes.', 'Replace modelled accuracies with results from your own evaluation sets.'),
    },
    'scenarios': [
        {'id': 'sc-storm', 'title': 'Eight tickets for one outage', 'industry': 'Energy', 'kind': 'Correlation', 'context': 'The first assistant release handled alerts one by one.', 'architecture': 'Supervisor and specialists, no correlation.', 'volume': '400 events a month.',
         'problem': 'An upstream outage produced eight tickets and eight failed reruns.', 'symptoms': ul('Duplicate tickets per outage.', 'Reruns that could not succeed.'), 'impact': 'On-call trust fell; 221 duplicates a month.',
         'investigation': ol('Group tickets by upstream table and time.', 'Compare with lineage.'), 'root_cause': 'No incident correlation before routing.', 'mitigation': 'Suppress reruns during known outages.',
         'solution': 'Correlator that merges events sharing an upstream ancestor within a two-hour window into one incident, handled once.',
         'steps': ol('Lineage lookup.', 'Window merge.', 'One incident, one owner.', 'Measure duplicates.'),
         'code': snippet('Correlation rule (untested)', '''def incident_key(event, lineage, window_minutes=120):
    roots = lineage.upstream_sources(event.table)          # nearest failing ancestor
    bucket = event.at.minute_of_day // window_minutes
    return (min(roots) if roots else event.table, event.at.date(), bucket)''', 'python', 'untested'),
         'alternatives': ul('Alert deduplication by job name only.'), 'tradeoffs': 'False merges can hide a second cause.', 'validation': 'Duplicates fell from 221 to 25 in the model.', 'monitoring': 'Events per incident and reopened incidents.',
         'interview': '"The unit of work is the incident, not the alert."'},
        {'id': 'sc-wrong', 'title': 'The confident resize', 'industry': 'Media', 'kind': 'Verification', 'context': 'A cost specialist resized a cluster during a data skew incident.', 'architecture': 'Specialists without a verifier.', 'volume': 'A few cost events a week.',
         'problem': 'The resize doubled cost and did not fix the slow job.', 'symptoms': ul('Cost alert after the fix.', 'Job still slow.'), 'impact': 'Wasted spend and a long incident.',
         'investigation': ol('Read the agent trace.', 'Compare evidence with the action.'), 'root_cause': 'No check that the evidence supported the action; skew needed a code change, not more nodes.', 'mitigation': 'Manual approval for all resizes.',
         'solution': 'Verifier agent checks each proposed action against the evidence and policy; high-risk actions need approval; blocked actions escalate.',
         'steps': ol('Verifier prompt and rules.', 'Risk table.', 'Approval routing.', 'Track blocks.'),
         'code': snippet('Action risk policy (untested)', '''actions:
  wait_and_notify:   {risk: low,    approval: none}
  route_to_owner:    {risk: low,    approval: none}
  add_cast_rule:     {risk: medium, approval: data_owner}
  quarantine_batch:  {risk: medium, approval: data_owner}
  resize_cluster:    {risk: high,   approval: platform_lead, verifier: required}''', 'yaml', 'untested'),
         'alternatives': ul('Ban resizes.'), 'tradeoffs': 'More escalations and approvals.', 'validation': 'Wrong actions fell from 24 to 1 in the model.', 'monitoring': 'Verifier block rate and approval rejection rate.',
         'interview': '"A verifier turns wrong actions into escalations; that trade is usually worth it."'},
        {'id': 'sc-outage', 'title': 'When a specialist is down', 'industry': 'Logistics', 'kind': 'Resilience', 'context': 'The cost specialist\'s tool API was unavailable for ten days.', 'architecture': 'Final design.', 'volume': 'One third of cost incidents.',
         'problem': 'Should the router send cost incidents somewhere else?', 'symptoms': ul('Tool errors from the cost specialist.'), 'impact': 'Risk of guesses by agents without the right tools.',
         'investigation': ol('Review fallback behaviour.', 'Count escalations and wrong actions.'), 'root_cause': 'Not a fault: a degradation path was needed.', 'mitigation': 'Escalate cost incidents to on-call.',
         'solution': 'Health checks per specialist; when one is down, its incidents escalate with the evidence attached instead of being rerouted to an agent without the tools.',
         'steps': ol('Health checks.', 'Fallback rule.', 'Status page.', 'Review after recovery.'),
         'code': snippet('Fallback rule (untested)', '''if not health[specialist].ok:
    return escalate(incident, team=on_call_for(specialist), note=f"{specialist} unavailable", evidence=incident.evidence)''', 'python', 'untested'),
         'alternatives': ul('Generalist fallback agent.'), 'tradeoffs': 'More human work during the outage.', 'validation': 'Escalations 44 to 47, wrong actions unchanged.', 'monitoring': 'Specialist health and fallback count.',
         'interview': '"Degrade to a human, not to a guess."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'What is the difference between an event and a root cause?', 'Many to one.', 'An event is one alert or request; a root cause is the problem behind one or more events.', 'Foundations.', 'Same thing.', 'Handling alerts as causes.', 'Many to one.'),
        Q(2, 'E', 'spec', 'Conceptual', 'Why do specialists beat one generalist agent?', 'Tool lists.', 'Small tool sets per domain make the choice easier and cheaper; misroutes tend to escalate.', 'Design.', 'They use bigger models.', 'One agent with every tool.', 'Small tool sets.'),
        Q(3, 'E', 'corr', 'Multiple choice', 'Which change cut duplicates from 221 to 25?', 'Grouping.', 'The incident correlator.', 'Lab.', 'The verifier.', 'Better prompts.', 'Correlate.', '#lab',
          options=['The incident correlator', 'The verifier', 'Specialist agents', 'Risk approvals'], answer=0),
        Q(4, 'E', 'esc', 'Conceptual', 'Why is an escalation counted as safe but costly?', 'Time.', 'It avoids a wrong action but takes on-call time (20 minutes in the model).', 'Metrics.', 'It is free.', 'Counting escalations as failures only.', 'Safe cost.'),
        Q(5, 'I', 'verify', 'Scenario', 'The verifier raised escalations from 21 to 44. Was it worth it?', 'Minutes.', 'Yes in the model: 23 wrong actions at 60 minutes became escalations at 20 and approvals cost 3, saving about 11 hours.', 'Trade-off.', 'No, escalations doubled.', 'Counting events not minutes.', 'Weigh costs.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute human hours from counts and minutes per item.', 'Weights.', "def human_hours(m, minutes):\n    return (m['approvals'] * minutes['approval'] + m['escalations'] * minutes['escalation']\n            + m['wrong'] * minutes['cleanup'] + m['duplicates'] * minutes['duplicate']) / 60", 'Business case.', 'Count items.', 'Ignoring cleanup cost.', 'Weighted sum.', '#lab',
          output='   total 22.3 h against 123.4 h manual (82% less)'),
        Q(7, 'I', 'router', 'Scenario', 'Router accuracy falls to 70%. What happens?', 'Safe failure.', 'Resolution falls to 74% and escalations rise to 73, but wrong actions stay at 1 because misrouted specialists lack the tools and hand over.', 'Robustness.', 'Wrong actions soar.', 'Specialists with every tool.', 'Least tools.', '#lab'),
        Q(8, 'I', 'grade', 'Conceptual', 'When does a root cause count as resolved?', 'Strict.', 'The right action happened and no wrong action happened for that cause.', 'Grading.', 'Any action happened.', 'Counting partial fixes.', 'Strict rule.'),
        Q(9, 'A', 'rollout', 'Architecture design', 'In what order would you roll out the four designs?', 'Risk.', 'Correlator and read-only diagnosis first, then specialists with approvals, then the verifier, then automation for low-risk kinds.', 'Rollout.', 'All at once.', 'Writes before correlation.', 'Correlate first.', '#concepts'),
        Q(10, 'A', 'next', 'Scenario', 'Escalations are 14.7 of 22.3 remaining hours. What next?', 'Target.', 'Analyse escalation reasons: improve routing, add runbooks or a specialist for common novel kinds, and move clean kinds to automatic.', 'Improvement.', 'Remove escalations.', 'Forcing automation.', 'Analyse reasons.', '#lab'),
        Q(11, 'A', 'falsemerge', 'Technology selection', 'What is the risk of an aggressive correlator, and how do you limit it?', 'False merges.', 'Two causes merged into one incident means one is missed; use lineage plus time windows, allow split, and track reopened incidents.', 'Correlation.', 'No risk.', 'Merging by time only.', 'Lineage and windows.', '#scenarios'),
        Q(12, 'A', 'owners', 'Configuration', 'Who owns what in a multi-agent DataOps assistant?', 'Split.', 'Domain teams own specialists, tools, runbooks and evaluation sets; the platform team owns router, correlator, verifier, approvals and the evaluation harness.', 'Operating model.', 'One team owns all.', 'No owners.', 'Clear split.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design a DataOps assistant for 2,000 pipelines across five teams.', 'End to end.', 'Event intake, lineage-based correlator, router, specialists per domain with least-privilege tools, verifier, risk approvals, health-based fallback, state-based evaluation per kind, cost and hours dashboards, staged rollout.', 'Synthesis.', 'A chatbot over logs.', 'Skipping correlation.', 'Full design.', '#concepts'),
        Q(14, 'X', 'case', 'Scenario', 'Present the business case to the head of data.', 'Hours.', '123.4 to 22.3 human hours a month, wrong actions 1, 87% of causes resolved by the assistant (some with approval), token cost, remaining risks and the next improvements.', 'Communication.', 'Accuracy only.', 'No baseline.', 'Hours and risk.', '#lab'),
        Q(15, 'X', 'limits', 'Open-ended', 'What are the limits of this case study\'s numbers?', 'Model.', 'Accuracies are modelled, not measured; minutes per item are estimates; correlation has no false merges. Replace them with your own evaluation and time studies before deciding.', 'Judgement.', 'Numbers are exact.', 'Treating models as measurements.', 'State assumptions.', '#concepts'),
    ],
    'mistakes': [
        M('Handling alerts instead of incidents', 'Simple to build.', 'Duplicate tickets and futile reruns.', 'Correlate first.', 'Truly independent alerts.'),
        M('One agent with every tool', 'Fewer components.', 'Wrong tool choices, high token cost.', 'Specialists with small tool sets.', 'Very small tool sets.'),
        M('No verifier for risky actions', 'Faster.', 'Confident wrong actions.', 'Verifier and risk approvals.', 'Read-only assistants.'),
        M('Rerouting to agents without the tools', 'Keeps automation running.', 'Guesses.', 'Escalate when degraded.', 'Generalist with tested fallback.'),
        M('Counting events instead of minutes', 'Easy.', 'Wrong trade-offs.', 'Weight by human time.', 'None.'),
        M('Presenting modelled numbers as measured', 'Looks decisive.', 'Lost credibility.', 'State assumptions; replace with evaluation data.', 'None.')],
    'decision': {'intro': 'Which addition fixes which problem?', 'rows': [
        ('Wrong tool choices, high tokens', 'Supervisor with specialists', '76% versus 64% resolved, half the tokens.'),
        ('Duplicate tickets, futile reruns', 'Incident correlator', 'Duplicates 221 to 25.'),
        ('Confident wrong actions', 'Verifier and risk approvals', 'Wrong 24 to 1.'),
        ('Specialist outage', 'Health-based escalation', 'No guesses during degradation.'),
        ('Too many escalations', 'Runbooks, routing, new specialist', 'Largest remaining human time.')]},
    'assessment': {
        'quiz': [
            Z('Month', 'Root causes and events in the month?', ['180 and 401', '401 and 180', '180 and 180', '205 and 401'], 'Many events per cause.'),
            Z('Manual', 'Manual baseline hours?', ['123.4', '107.5', '22.3', '73.8'], 'On-call by hand.'),
            Z('Dupes', 'Duplicates after correlation?', ['25', '221', '0', '99'], 'Recall 90%.'),
            Z('Wrong', 'Wrong actions in the final design?', ['1', '24', '45', '85'], 'Verifier and approvals.'),
            Z('Final', 'Final design human hours?', ['22.3', '33.5', '73.8', '123.4'], '82% less.'),
            Z('Router', 'At 70% router accuracy, wrong actions?', ['1', '73', '24', '45'], 'Misroutes escalate.')],
        'assignment': '<p>Take one month of your team\'s operational events. Label root causes and right actions for a sample, estimate minutes per item, and use the lab model with your own numbers to compare at least three designs. Present human hours, wrong actions and the next improvement.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: labelled sample 3, model inputs 2, comparison 3, presentation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Incidents, not alerts.', 'Specialists with small tool sets.', 'Correlate before routing.', 'Verifier turns wrong actions into escalations.', 'Degrade to a human.', 'Report human hours against a baseline.'],
        'terms': [('Root cause', 'The problem behind events.'), ('Correlator', 'Merges events into incidents.'), ('Specialist', 'Domain agent with few tools.'), ('Verifier', 'Checks actions against evidence.'), ('Fallback', 'Behaviour when a component is down.')],
        'configs': [('ROOTS', 'dataops.py', 'Cause types and right actions'), ('DESIGNS', 'dataops.py', 'Router, correlator, verifier settings'), ('MINUTES', 'dataops.py', 'Human time per item'), ('APPROVER_CATCH', 'dataops.py', 'Approver rejection rate')],
        'practices': ['Lineage-based correlation.', 'Risk table for actions.', 'Health checks per specialist.', 'Monthly review of hours and wrong actions.'],
        'talking': ['The unit of work is the incident.', 'Degrade to a human, not a guess.', 'Weigh trade-offs in minutes.']},
    'references': [
        {'title': 'Anthropic: How we built our multi-agent research system', 'url': 'https://www.anthropic.com/engineering/multi-agent-research-system', 'version': '2025', 'note': 'Orchestrator and specialist agents in practice.'},
        {'title': 'Google SRE book: Managing incidents', 'url': 'https://sre.google/sre-book/managing-incidents/', 'version': 'current', 'note': 'Incident roles and handling.'},
        {'title': 'OpenLineage specification', 'url': 'https://openlineage.io/docs/', 'version': 'current', 'note': 'Lineage events usable for correlation.'},
        {'title': 'Google SRE workbook: Alerting on SLOs', 'url': 'https://sre.google/workbook/alerting-on-slos/', 'version': 'current', 'note': 'Reducing alert noise.'}],
}
