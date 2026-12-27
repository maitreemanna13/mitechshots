"""Chapter: Technical leadership for data architects (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/tech_lead (Python standard library).
The team and its work log are fictional and seeded; the signals are prompts for conversations, not performance scores.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'technical-leadership',
    'title': 'Technical Leadership for Data Architects',
    'description': 'Lead through decisions, reviews and shared knowledge: read bus factor, review load and ADR signals, '
                   'then act on them.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Works with any change log that records author, reviewer and component.',
    'lab_minutes': 30,
    'prerequisites': ['Experience on a data engineering team.', 'Architecture decision records (Module 1).'],
    'objectives': [
        'Describe what a data architect leads: decisions, standards, reviews and the growth of other engineers.',
        'Measure knowledge concentration (bus factor) and review load from a team\'s change log.',
        'Use architecture decision records to make significant changes explicit, and read their effect.',
        'Plan interventions: review rotation, pairing and delegation, and measure whether they worked.',
        'Use team signals for conversations and planning, never as individual performance scores.',
    ],
    'why': '<p>Senior data engineers become architects and leads because they are good at the work. The job then changes: impact comes from the decisions the team makes, the standards it follows and how quickly others can work without you. Leaders who keep doing all the hard parts themselves become the bottleneck they were promoted to remove.</p>'
           '<p>The lab reads one quarter of work by Corvane\'s eight-person data platform team: 375 changes across eight components. Three components (CDC, the semantic layer and access control) are known by one person each. Asha, the most senior engineer, reviewed 42% of all changes, and changes she reviewed waited a median 6.3 days against 3.4 overall. Only 35% of significant changes had a decision record, and those failed 8% of the time against 25% without. Rotating reviews cut Asha\'s share to 15% and median lead time to 2.7 days; a three-pair plan gives every component a second person.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Engineering Manager', 'Principal Engineer'],
    'outcomes': ['A team health readout.', 'An intervention plan.', 'A personal delegation list.'],
    'concepts': {
        'simple': ul(
            '<strong>Technical leadership</strong>: improving the decisions and capability of a team, not only your own output.',
            '<strong>Bus factor</strong>: how many people could maintain a component today. One means a single point of failure.',
            '<strong>Review load</strong>: how code reviews are spread across the team. One person doing most of them slows everyone.',
            '<strong>Architecture decision record (ADR)</strong>: a short document of a significant decision, its context, options and consequences.',
            '<strong>Delegation</strong>: handing ownership of an outcome to someone else, with support, not just handing over tasks.'),
        'intermediate': '''
<p><strong>What a data architect leads.</strong> Four things: <em>decisions</em> (which ones are made, how, and how they are recorded), <em>standards</em> (naming, modelling, testing, security), <em>reviews</em> (design and code review as teaching, not gatekeeping) and <em>people</em> (who can do what, and who is growing into what).</p>
<p><strong>Reading the signals.</strong> The change log already holds the evidence. A component with one person above 20% of its changes is a risk if that person leaves or is ill. A reviewer who approves 42% of all changes is a queue: in the lab, changes she reviewed waited almost twice as long. Significant changes without ADRs failed three times as often, a pattern worth discussing even if the sample is small.</p>
<p><strong>Signals, not scores.</strong> These numbers describe how work flows, not how good people are. Use them in retrospectives and planning, show them to the team first, and never use them to rank individuals.</p>''',
        'advanced': '''
<p><strong>Interventions.</strong> Review rotation spreads load and knowledge: assign reviewers from a rota and reserve senior review for significant changes. Pairing on single-owner components gives a second person real context within a quarter. Decision records for significant changes (new tables or contracts, schema changes to shared data, new tools) make reasoning visible and reviewable. Each intervention has a measure: top reviewer share, lead time, bus factor, ADR coverage.</p>
<p><strong>Delegation ladder.</strong> Move work from "I do it" to "we do it together", "you do it and I review", "you do it and tell me", and finally "you own it". Write down which decisions you have kept and why; keep fewer each quarter.</p>
<p><strong>Influence without authority.</strong> Architects often lead people who do not report to them. Influence comes from clear writing, good questions in reviews, being reliably right about trade-offs, and giving credit. Decision records help because they let people disagree with an argument rather than with a person.</p>''',
        'architect': '''
<p><strong>Operating rhythm.</strong> A light, repeating cycle: weekly design review for significant changes, monthly team health readout (bus factor, review load, lead time, incidents), quarterly standards review and skills plan. Keep each artefact short and in the repository.</p>
<p><strong>Leadership across teams.</strong> At platform scale the same signals apply between teams: which team is the bottleneck for others\' changes, which shared component has one owning team member, which decisions are made in private channels. The architect\'s job is to make these visible and to fix the system, not to work harder inside it.</p>
<p><strong>Your own calendar.</strong> If more than about a third of your week goes to work only you can do, you are the single point of failure. Track it, and plan to hand some of it over.</p>''',
    },
    'diagrams': [
        {'id': 'signals', 'title': 'From signals to interventions',
         'caption': 'Each signal has an intervention and a measure.',
         'svg': '''<svg viewBox="0 0 680 170" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Leadership signals and interventions</title>
<desc id="tl-d">Three rows. Bus factor of one leads to pairing, measured by people per component. Review concentration leads to review rotation, measured by top reviewer share and lead time. Low decision record coverage leads to ADRs for significant changes, measured by coverage and change failure rate.</desc>
<rect class="dg-box" x="10" y="10" width="200" height="40"/><text class="dg-txt" x="20" y="35">bus factor 1 (3 parts)</text>
<rect class="dg-acc" x="240" y="10" width="190" height="40"/><text class="dg-txt" x="250" y="35">pairing plan</text>
<rect class="dg-box" x="460" y="10" width="210" height="40"/><text class="dg-mut" x="470" y="35">people per component</text>
<rect class="dg-box" x="10" y="65" width="200" height="40"/><text class="dg-txt" x="20" y="90">one reviewer: 42%</text>
<rect class="dg-acc" x="240" y="65" width="190" height="40"/><text class="dg-txt" x="250" y="90">review rotation</text>
<rect class="dg-box" x="460" y="65" width="210" height="40"/><text class="dg-mut" x="470" y="90">share 15%, 2.7 days</text>
<rect class="dg-box" x="10" y="120" width="200" height="40"/><text class="dg-txt" x="20" y="145">ADRs on 35%</text>
<rect class="dg-acc" x="240" y="120" width="190" height="40"/><text class="dg-txt" x="250" y="145">ADR for significant</text>
<rect class="dg-box" x="460" y="120" width="210" height="40"/><text class="dg-mut" x="470" y="145">coverage, failure rate</text>
<line class="dg-line" x1="210" y1="30" x2="240" y2="30"/><line class="dg-line" x1="430" y1="30" x2="460" y2="30"/>
<line class="dg-line" x1="210" y1="85" x2="240" y2="85"/><line class="dg-line" x1="430" y1="85" x2="460" y2="85"/>
<line class="dg-line" x1="210" y1="140" x2="240" y2="140"/><line class="dg-line" x1="430" y1="140" x2="460" y2="140"/></svg>'''},
        {'id': 'ladder', 'title': 'Delegation ladder',
         'caption': 'Move each responsibility one step up per quarter.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="dl-t dl-d" class="dg">
<title id="dl-t">Delegation ladder</title>
<desc id="dl-d">Five steps from left to right: I do it; we do it together; you do it and I review; you do it and tell me; you own it.</desc>
<rect class="dg-box" x="10" y="80" width="115" height="30"/><text class="dg-txt" x="18" y="100">I do it</text>
<rect class="dg-box" x="135" y="62" width="115" height="48"/><text class="dg-txt" x="143" y="90">together</text>
<rect class="dg-box" x="260" y="44" width="115" height="66"/><text class="dg-txt" x="268" y="80">I review</text>
<rect class="dg-box" x="385" y="26" width="115" height="84"/><text class="dg-txt" x="393" y="70">tell me</text>
<rect class="dg-acc" x="510" y="8" width="120" height="102"/><text class="dg-txt" x="518" y="60">you own it</text></svg>'''},
    ],
    'lab': {
        'goal': 'Compute bus factor, review concentration, lead time and decision record coverage from a team\'s quarter of work, then test review rotation and a pairing plan.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>teamhealth.py</code> generates a seeded quarter of 375 changes (author, reviewer, component, significant, ADR, lead time, failed) for eight engineers and eight components, and computes the signals. The same functions work on a real export from your version control and ticket systems.</p>',
        'steps': [
            '<strong>Run</strong> <code>python lead_lab.py</code>. Which signal would you raise with the team first, and how?',
            '<strong>Change</strong> the bus factor threshold from 20% to 10%. Which components still have one person?',
            '<strong>Make</strong> Asha review only significant changes (others from a rota) and compare lead time.',
            '<strong>Export</strong> your own team\'s last quarter (author, reviewer, path) and run the bus factor function on it.',
        ],
        'code': [
            tested('teamhealth.py: signals and pairing plan', 'tech_lead/teamhealth.py'),
            tested('lead_lab.py', 'tech_lead/lead_lab.py', 'tech_lead/lead_lab'),
            tested('test_teamhealth.py', 'tech_lead/test_teamhealth.py'),
            snippet('Exporting authors per path from git (untested)', '''git log --since="3 months ago" --no-merges --format="%an" --name-only \\
  | awk 'NF==0{next} /^[^\\/]+$/ && !/\\./{author=$0; next} {split($0,p,"/"); print author "\\t" p[1]}' \\
  | sort | uniq -c | sort -k2,2 -k1,1nr''', 'bash', 'untested'),
        ],
        'verify': ul('375 changes; CDC, semantic layer and access control have bus factor 1.', 'Asha reviewed 42%; lead time 6.3 days when she reviews, 3.4 overall.',
                     'ADR coverage 35%; failure 8% with, 25% without.', 'Rotation: share 15%, lead time 2.7 days. Pairs: Goran-Chen, Hana-Ben, Eli-Chen.'),
        'extend': ul('Add a time series per month to see whether interventions hold.', 'Weight bus factor by component criticality.', 'Add incident on-call load per person.'),
    },
    'scenarios': [
        {'id': 'sc-hero', 'title': 'The indispensable senior', 'industry': 'Energy', 'kind': 'Bottleneck', 'context': 'A respected senior engineer reviewed most changes and owned the hardest components.', 'architecture': 'Lakehouse platform, eight engineers.', 'volume': '375 changes a quarter.',
         'problem': 'Delivery slowed and the senior was exhausted.', 'symptoms': ul('Long review queues.', 'Other engineers waiting for answers.', 'Holidays caused incidents.'), 'impact': 'Lead time almost doubled for her reviews; burnout risk.',
         'investigation': ol('Review share by person.', 'Lead time by reviewer.', 'Bus factor per component.'), 'root_cause': 'Review and decision authority concentrated in one person by habit, not design.', 'mitigation': 'Temporarily pause non-urgent reviews.',
         'solution': 'Review rota with senior review only for significant changes; pairing on single-owner components; the senior\'s goal changed to growing two people.',
         'steps': ol('Share the data with her first.', 'Agree the rota.', 'Pair plan.', 'Measure monthly.'),
         'code': snippet('Review rota rule (untested)', '''reviewers:
  default: rota            # round robin across the team, never the author
  significant_change:      # new shared table, contract or tool
    required: [architect]
    optional: [rota]''', 'yaml', 'untested'),
         'alternatives': ul('Hire another senior.'), 'tradeoffs': 'Slightly less senior oversight on routine changes.', 'validation': 'Top reviewer share 42% to 15%; lead time 3.4 to 2.7 days.', 'monitoring': 'Monthly team health readout.',
         'interview': '"I measured where work waited, and the answer was me or my best engineer."'},
        {'id': 'sc-adr', 'title': 'Decisions in chat threads', 'industry': 'Retail', 'kind': 'Decision making', 'context': 'Important design choices were made in chat and forgotten.', 'architecture': 'Several teams sharing a warehouse.', 'volume': 'Dozens of significant changes a quarter.',
         'problem': 'The same debates repeated; changes broke consumers.', 'symptoms': ul('"Why did we do this?" questions.', 'Reversed decisions.'), 'impact': 'Rework and incidents.',
         'investigation': ol('Sample significant changes.', 'Check for written reasoning.'), 'root_cause': 'No lightweight decision record habit.', 'mitigation': 'Ask for a summary in each pull request.',
         'solution': 'ADRs for significant changes in the repository, one page, reviewed in a weekly design slot; link them from pull requests.',
         'steps': ol('Define significant.', 'Template.', 'Weekly slot.', 'Track coverage.'),
         'code': snippet('ADR template (untested)', '''# ADR-042: Partition meter_reads by read_date
Status: accepted   Date: 2026-11-04   Deciders: data platform team
## Context
## Options considered
## Decision
## Consequences (including who must change what)''', 'markdown', 'untested'),
         'alternatives': ul('Wiki pages.'), 'tradeoffs': 'A little writing time per decision.', 'validation': 'Coverage up; fewer repeated debates.', 'monitoring': 'ADR coverage per quarter.',
         'interview': '"Written decisions let people argue with the reasoning, not the person."'},
        {'id': 'sc-new', 'title': 'First month as architect', 'industry': 'Insurance', 'kind': 'Transition', 'context': 'A strong engineer was promoted to data architect for three teams.', 'architecture': 'Mixed batch and streaming estate.', 'volume': 'Three teams, 25 engineers.',
         'problem': 'They kept writing the hard code themselves and fell behind on design work.', 'symptoms': ul('Late design reviews.', 'Teams waiting on decisions.'), 'impact': 'Architecture drift.',
         'investigation': ol('Calendar review.', 'List of work only they did.'), 'root_cause': 'Still measuring their value by personal output.', 'mitigation': 'Block design time.',
         'solution': 'Delegation list using the ladder, weekly design review, team health readout, and a written list of decisions the architect keeps.',
         'steps': ol('List responsibilities.', 'Place each on the ladder.', 'Hand over one step each.', 'Review monthly.'),
         'code': snippet('Delegation list (untested)', '''responsibility,               now,            next quarter
CDC connector upgrades,       I do it,        together with Chen
Partitioning standards,       I review,       tell me (Dara)
Access policy reviews,        I do it,        I review (Eli)''', 'text', 'untested'),
         'alternatives': ul('Stay a principal engineer instead.'), 'tradeoffs': 'Slower at first.', 'validation': 'Design reviews on time.', 'monitoring': 'Share of calendar on only-me work.',
         'interview': '"My output became the team\'s decisions, not my code."'},
    ],
    'questions': [
        Q(1, 'E', 'lead', 'Conceptual', 'What four things does a data architect lead?', 'Four.', 'Decisions, standards, reviews and people.', 'Role.', 'Only code.', 'Doing all the hard work alone.', 'Four areas.'),
        Q(2, 'E', 'bus', 'Conceptual', 'What does a bus factor of one mean?', 'Risk.', 'Only one person could maintain the component today.', 'Signals.', 'One bug.', 'Ignoring knowledge risk.', 'Single point.'),
        Q(3, 'E', 'adr', 'Multiple choice', 'Which change most needs an ADR?', 'Significant.', 'Changing the partitioning of a shared table used by five teams.', 'Decisions.', 'Fixing a typo.', 'ADRs for everything.', 'Significant only.', '#concepts',
          options=['Changing partitioning of a shared table', 'Renaming a local variable', 'Fixing a typo in a comment', 'Bumping a test timeout'], answer=0),
        Q(4, 'E', 'scores', 'Conceptual', 'Why should team signals not be used as individual scores?', 'Purpose.', 'They describe how work flows; using them to rank people changes behaviour and hides problems.', 'Ethics.', 'They are accurate scores.', 'Ranking by commits.', 'Signals.'),
        Q(5, 'I', 'review', 'Scenario', 'One reviewer approves 42% of changes. What do you do?', 'Queue.', 'Share data with them first, introduce a rota, keep senior review for significant changes, measure lead time.', 'Interventions.', 'Tell them to review faster.', 'Blaming the person.', 'Rota.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a bus factor function: people with at least 20% of a component\'s changes.', 'Shares.', "def bus_factor(changes, component, min_share=0.2):\n    counts = Counter(c['author'] for c in changes if c['component'] == component)\n    total = sum(counts.values())\n    return sum(1 for n in counts.values() if n / total >= min_share)", 'Signals.', 'Count all authors.', 'One-off commits count.', 'Threshold.', '#lab',
          output='   cdc               1  Goran   <- single point of failure'),
        Q(7, 'I', 'pair', 'Scenario', 'Who should pair on a single-owner component?', 'Load.', 'A teammate with spare capacity who does not yet know it, not the already overloaded senior.', 'Planning.', 'Whoever is newest.', 'Overloading the senior.', 'Load-aware.', '#lab'),
        Q(8, 'I', 'delegate', 'Conceptual', 'Describe the delegation ladder.', 'Steps.', 'I do it; we do it together; you do it and I review; you do it and tell me; you own it.', 'Delegation.', 'Hand over everything at once.', 'Skipping steps.', 'Gradual.'),
        Q(9, 'A', 'rhythm', 'Architecture design', 'Design an operating rhythm for a data architect with three teams.', 'Cadence.', 'Weekly design review, monthly team health readout, quarterly standards and skills review; short artefacts in the repository.', 'Operating model.', 'Ad hoc meetings.', 'Heavy process.', 'Light cadence.', '#concepts'),
        Q(10, 'A', 'influence', 'Scenario', 'A team you do not manage ignores the modelling standard. How do you lead?', 'Influence.', 'Understand why, show the cost with examples, co-write an ADR or standard change, help with the first migration, credit their input.', 'Influence.', 'Escalate immediately.', 'Mandating without listening.', 'Co-create.', '#concepts'),
        Q(11, 'A', 'small', 'Scenario', 'ADR changes failed 8% versus 25% without, on 68 changes. How do you present this?', 'Sample.', 'As a pattern worth discussing, noting the small sample and other differences; propose ADRs for significant changes and keep measuring.', 'Evidence.', 'As proof.', 'Overclaiming causation.', 'Honest framing.', '#lab'),
        Q(12, 'A', 'calendar', 'Configuration', 'How do you check that you are not the bottleneck?', 'Calendar.', 'Track the share of your week on only-me work and decisions waiting for you; keep fewer each quarter.', 'Self.', 'Work longer hours.', 'Hero culture.', 'Measure yourself.', '#concepts'),
        Q(13, 'X', 'platform', 'Architecture design', 'Apply these signals across eight teams on a shared platform.', 'Between teams.', 'Cross-team review and dependency waits, shared component ownership, decision visibility; fix the system with ownership, contracts and ADRs.', 'Scale.', 'Per-team only.', 'Hidden cross-team queues.', 'System view.', '#concepts'),
        Q(14, 'X', 'conflict', 'Scenario', 'Your strongest engineer resists the review rota. What do you do?', 'Motive.', 'Listen: often it is about quality. Keep their review for significant changes, involve them in writing review guidance, make growing others part of their goals.', 'People.', 'Override them.', 'Ignoring concerns.', 'Co-design.', '#scenarios'),
        Q(15, 'X', 'measure', 'Open-ended', 'How do you know your technical leadership is working?', 'Outcomes.', 'Bus factor up, review load spread, lead time down, decisions recorded, fewer repeated debates, people taking on larger scope, and you are rarely the blocker.', 'Reflection.', 'Lines of code.', 'Activity metrics.', 'Team outcomes.', '#concepts'),
    ],
    'mistakes': [
        M('Staying the hero', 'It feels productive.', 'You become the bottleneck.', 'Delegate with the ladder.', 'True emergencies.'),
        M('Ranking people with team signals', 'Numbers look objective.', 'Gaming and fear.', 'Use for flow, share first.', 'None.'),
        M('Decisions only in chat', 'Fast.', 'Repeated debates.', 'ADRs for significant changes.', 'Small reversible choices.'),
        M('Senior reviews everything', 'Quality.', 'Queues.', 'Rota plus senior for significant.', 'Very small teams.'),
        M('Pairing the busiest person', 'They learn fast.', 'Overload.', 'Load-aware pairing.', 'None.'),
        M('Overclaiming from small samples', 'Persuasive.', 'Lost trust.', 'Frame as a pattern.', 'Large samples.')],
    'decision': {'intro': 'Which intervention for which signal?', 'rows': [
        ('Bus factor 1', 'Pairing plan', 'Second person within a quarter.'),
        ('One reviewer dominates', 'Review rota', 'Spread load and knowledge.'),
        ('Repeated debates, broken consumers', 'ADRs and weekly design review', 'Visible reasoning.'),
        ('Teams waiting on you', 'Delegation ladder', 'Remove yourself as the blocker.'),
        ('Standards ignored', 'Co-written standards', 'Ownership by the teams.')]},
    'assessment': {
        'quiz': [
            Z('Bus', 'Components with bus factor 1?', ['3', '1', '0', '8'], 'CDC, semantic layer, access control.'),
            Z('Review', 'Asha\'s review share?', ['42%', '15%', '25%', '8%'], 'Concentration.'),
            Z('Lead', 'Median lead time when Asha reviews?', ['6.3 days', '3.4 days', '2.7 days', '1 day'], 'Her queue.'),
            Z('ADR', 'Failure rate without an ADR?', ['25%', '8%', '35%', '42%'], 'Significant changes.'),
            Z('Rot', 'Lead time after rotation?', ['2.7 days', '3.4 days', '6.3 days', '5 days'], 'Spread reviews.'),
            Z('Ladder', 'Step after "you do it and I review"?', ['You do it and tell me', 'I do it', 'We do it together', 'Stop reviewing'], 'Ladder.')],
        'assignment': '<p>Run the bus factor and review concentration functions on your team\'s last quarter (or estimate them). Write a one-page team health readout with three signals, one intervention each and how you will measure it. Add your own delegation list with three responsibilities.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: signals 3, interventions 3, measures 2, delegation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Lead decisions, standards, reviews and people.', 'Signals for flow, not scores.', 'Bus factor 1 is a risk.', 'Rotate reviews.', 'ADRs for significant changes.', 'Delegate one step at a time.'],
        'terms': [('Bus factor', 'People able to maintain a component.'), ('Review concentration', 'Top reviewer share.'), ('ADR', 'Architecture decision record.'), ('Lead time', 'Change start to production.'), ('Delegation ladder', 'Steps of handing over ownership.')],
        'configs': [('min_share', 'teamhealth.py', 'Bus factor threshold'), ('rotation', 'make_quarter', 'Review rota on'), ('significant', 'policy', 'Which changes need an ADR'), ('cadence', 'operating rhythm', 'Weekly, monthly, quarterly')],
        'practices': ['Monthly team health readout.', 'Weekly design review.', 'Delegation list each quarter.', 'Share data with people before groups.'],
        'talking': ['My output is the team\'s decisions.', 'Signals, not scores.', 'Fix the system, not the people.']},
    'references': [
        {'title': 'Michael Nygard: Documenting Architecture Decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'The original ADR format.'},
        {'title': 'DORA: Software delivery performance metrics', 'url': 'https://dora.dev/guides/dora-metrics-four-keys/', 'version': 'current', 'note': 'Lead time and change failure rate.'},
        {'title': 'Will Larson: Staff Engineer', 'url': 'https://staffeng.com/guides/staff-archetypes/', 'version': 'current', 'note': 'Technical leadership archetypes.'},
        {'title': 'Google: Code review developer guide', 'url': 'https://google.github.io/eng-practices/review/', 'version': 'current', 'note': 'Review practices and speed.'}],
}
