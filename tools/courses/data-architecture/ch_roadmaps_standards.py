"""Chapter: Multi-year roadmaps and engineering standards (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/roadmap (Python standard library).
Initiatives, values and pipelines are fictional; value units are relative.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'roadmaps-standards',
    'title': 'Multi-Year Roadmaps and Engineering Standards',
    'description': 'Schedule a two-year data platform roadmap that delivers value early, and make engineering standards '
                   'stick with CI checks.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 35,
    'prerequisites': ['Risk, maturity and technical debt (previous chapter).', 'Estimation and business cases (this module).'],
    'objectives': [
        'Turn strategy, risks, maturity gaps and debt into initiatives with effort, value, dependencies and deadlines.',
        'Schedule initiatives across teams and quarters so value arrives early and deadlines are met.',
        'Compare "platform first" with value-led sequencing and explain the difference to leaders.',
        'Write engineering standards that can be checked automatically.',
        'Drive adoption with checks in CI and measure compliance over time.',
    ],
    'why': '<p>A roadmap is the architect\'s main tool for turning strategy into work. Many data roadmaps spend the first year building a platform and promise value in year two; by then, sponsors have moved on. Standards suffer a similar fate: written once in a wiki, followed by the next few pipelines, and forgotten.</p>'
           '<p>The lab schedules ten initiatives for three teams over eight quarters. Building the platform first and the use cases afterwards delivers 28 value-quarters, finishes five initiatives within two years and leaves a team idle while it waits. Sequencing by deadlines and then by the value each initiative unlocks per quarter delivers 76 value-quarters and finishes eight, with the orchestrator upgrade still done before its deadline. For standards, none of 60 existing pipelines met all five; when 25% of pipelines change each quarter, manual review brings full compliance to 50% after a year and CI checks to 78%.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Data Platform Lead', 'Principal Engineer'],
    'outcomes': ['A sequenced two-year roadmap.', 'Checkable standards.', 'An adoption plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Roadmap</strong>: initiatives placed over time with the outcomes they deliver, not a list of technologies.',
            '<strong>Initiative</strong>: a piece of work with effort, value, dependencies and sometimes a deadline.',
            '<strong>Value-quarter</strong>: one unit of value delivered for one quarter; a way to compare when value arrives.',
            '<strong>Engineering standard</strong>: a rule all pipelines follow, such as naming, ownership tags or tests.',
            '<strong>CI check</strong>: an automated test in the build pipeline that blocks changes breaking a standard.'),
        'intermediate': '''
<p><strong>Inputs.</strong> Initiatives come from strategy (new capabilities), the risk register (mitigations with deadlines), maturity gaps and technical debt. Each gets effort in team-quarters, value per quarter once done, dependencies and any hard deadline.</p>
<p><strong>Sequencing.</strong> Schedule deadlines first, then by value unlocked per quarter of effort: an initiative\'s own value plus the value of what it enables. Data contracts (2 quarters) unlock quality and streaming work, so they start early. Build platform pieces when a use case needs them, not all at once.</p>
<p><strong>Platform first.</strong> In the lab, forcing all use cases to wait for the table format migration and the catalogue left teams idle for several quarters and cut delivered value from 76 to 28. Leaders see nothing for a year and question the programme.</p>''',
        'advanced': '''
<p><strong>Roadmap horizons.</strong> Next two quarters committed in detail; quarters three and four planned; year two as direction with options. Re-plan every quarter with actual progress, and show what moved and why.</p>
<p><strong>Standards that can be checked.</strong> Write each standard as a test: "pipeline names match <code>domain_layer_name</code>", "every output has at least one test", "every source has a contract", "an owner tag exists", "a runbook link exists". A standard nobody can check is a suggestion.</p>
<p><strong>Adoption.</strong> Existing pipelines rarely get fixed on their own. Enforce on change: CI checks on any pipeline that is modified, with a short exemption process. In the lab, CI checks on changed pipelines reached 78% full compliance in a year; manual review, which misses half, reached 50%.</p>''',
        'architect': '''
<p><strong>Roadmap as a conversation.</strong> Present outcomes by quarter ("trading desk sees positions in 15 minutes from Q6"), the dependencies that force order, and the trade-offs considered. Show the alternative sequence and its value curve; it explains choices better than a Gantt chart.</p>
<p><strong>Standards governance.</strong> A small group owns standards, publishes them with examples and checks, reviews exemptions monthly, and retires standards that no longer pay. Each standard states the problem it prevents.</p>
<p><strong>Paved roads.</strong> Make the compliant way the easy way: templates that already meet standards, generators for new pipelines, and checks with clear fix messages.</p>''',
    },
    'diagrams': [
        {'id': 'value', 'title': 'Value delivered by quarter',
         'caption': 'Two sequences of the same ten initiatives.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rv-t rv-d" class="dg">
<title id="rv-t">Value curves</title>
<desc id="rv-d">Platform first delivers value per quarter of 0, 0, 1, 1, 3, 3, 9 and 11, total 28. Value-led sequencing delivers 0, 0, 4, 6, 11, 11, 21 and 23, total 76.</desc>
<line class="dg-line" x1="40" y1="180" x2="620" y2="180"/>
<polyline class="dg-line" fill="none" points="60,180 130,180 200,174 270,174 340,163 410,163 480,129 550,117"/>
<polyline class="dg-line" fill="none" stroke-width="3" points="60,180 130,180 200,157 270,146 340,117 410,117 480,60 550,49"/>
<text class="dg-txt" x="560" y="52">value-led (76)</text><text class="dg-mut" x="560" y="120">platform first (28)</text>
<text class="dg-mut" x="55" y="196">Q1</text><text class="dg-mut" x="545" y="196">Q8</text></svg>'''},
        {'id': 'adopt', 'title': 'Full compliance with standards',
         'caption': '60 pipelines, 25% changed per quarter.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="ra-t ra-d" class="dg">
<title id="ra-t">Standards adoption</title>
<desc id="ra-d">After four quarters: no enforcement 0%, manual review 50%, CI checks 78% of pipelines fully compliant.</desc>
<text class="dg-txt" x="10" y="28">no enforcement</text><rect class="dg-box" x="180" y="16" width="2" height="16"/><text class="dg-mut" x="190" y="28">0%</text>
<text class="dg-txt" x="10" y="64">manual review</text><rect class="dg-box" x="180" y="52" width="200" height="16"/><text class="dg-mut" x="388" y="64">50%</text>
<text class="dg-txt" x="10" y="100">ci checks</text><rect class="dg-acc" x="180" y="88" width="312" height="16"/><text class="dg-mut" x="500" y="100">78%</text></svg>'''},
    ],
    'lab': {
        'goal': 'Schedule ten initiatives on three teams for eight quarters with two strategies, compare value and deadlines, then measure standards compliance and adoption.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>roadmap.py</code> holds initiatives (quarters on one team, value per quarter after completion, dependencies, deadline), a list scheduler across team lanes, value-by-quarter and deadline checks, five standards as Python checks, a seeded set of 60 pipelines, and an adoption simulation.</p>',
        'steps': [
            '<strong>Run</strong> <code>python roadmap_lab.py</code>. How would you explain the difference between the two roadmaps to the CFO?',
            '<strong>Add</strong> a fourth team. Which strategy gains more?',
            '<strong>Move</strong> the orchestrator deadline to Q2. What changes?',
            '<strong>Add</strong> a standard "partitioned by date for tables over 1 TB" with a check and a fix.',
        ],
        'code': [
            tested('roadmap.py: scheduling and standards', 'roadmap/roadmap.py'),
            tested('roadmap_lab.py', 'roadmap/roadmap_lab.py', 'roadmap/roadmap_lab'),
            tested('test_roadmap.py', 'roadmap/test_roadmap.py'),
            snippet('Standards check in CI (untested)', '''# .github/workflows/standards.yml (excerpt)
- name: Check pipeline standards on changed files
  run: python tools/check_standards.py $(git diff --name-only origin/main -- pipelines/)
# exits non-zero with a message per failed standard and a link to the fix guide''', 'yaml', 'untested'),
        ],
        'verify': ul('Platform first: 28 value-quarters, 5 of 10 finished, a team idle.', 'Value-led: 76 value-quarters, 8 of 10 finished, orchestrator by Q2 (deadline Q3).',
                     'Standards: 0% fully compliant; contracts 27%, runbooks 38%.', 'After four quarters: manual review 50%, CI checks 78%.'),
        'extend': ul('Allow initiatives to use two teams to finish faster.', 'Add a risk reduction value to mitigation initiatives.', 'Add exemptions with expiry dates to the standards check.'),
    },
    'scenarios': [
        {'id': 'sc-year', 'title': 'A year with nothing to show', 'industry': 'Retail', 'kind': 'Roadmap', 'context': 'A data platform programme planned to build the platform in year one.', 'architecture': 'Lakehouse modernisation.', 'volume': 'Three teams.',
         'problem': 'Sponsors cut funding after nine months.', 'symptoms': ul('No business outcome delivered.', 'Teams waiting on platform components.'), 'impact': 'Programme halved.',
         'investigation': ol('Map initiatives to value.', 'Find idle capacity.'), 'root_cause': 'Platform-first sequencing with artificial dependencies.', 'mitigation': 'Quick-win use case.',
         'solution': 'Re-sequence by deadlines and value unlocked; build platform components with the first use cases; show the value curve each quarter.',
         'steps': ol('Initiatives with value.', 'Remove artificial dependencies.', 'Re-schedule.', 'Report outcomes quarterly.'),
         'code': snippet('Roadmap slide outline (untested)', '''Q3: data contracts live for top 20 sources -> quality checks on finance feeds
Q4: cost guardrails, quality framework -> fewer report incidents
Q6: streaming positions -> desks see positions within 15 minutes
Q7: catalogue and lineage -> regulatory lineage evidence''', 'text', 'untested'),
         'alternatives': ul('Separate platform funding.'), 'tradeoffs': 'Platform built in slices.', 'validation': 'Value from Q3.', 'monitoring': 'Value delivered per quarter.',
         'interview': '"Every quarter should deliver something a sponsor can see."'},
        {'id': 'sc-wiki', 'title': 'Standards in the wiki', 'industry': 'Insurance', 'kind': 'Standards', 'context': 'A standards page existed for two years.', 'architecture': '400 pipelines.', 'volume': 'Many teams.',
         'problem': 'Most pipelines did not follow it.', 'symptoms': ul('Inconsistent names.', 'No owners on incidents.'), 'impact': 'Slow incident response.',
         'investigation': ol('Measure compliance per standard.'), 'root_cause': 'Standards were not checkable or enforced.', 'mitigation': 'Ownership drive.',
         'solution': 'Rewrite standards as checks, enforce on changed pipelines in CI, templates that comply by default, monthly compliance report.',
         'steps': ol('Checkable standards.', 'CI on change.', 'Templates.', 'Report.'),
         'code': snippet('A standard written as a check (untested)', '''def owner_tag(pipeline):
    """Every pipeline has an owner tag so incidents reach a person."""
    return bool(pipeline.tags.get("owner"))''', 'python', 'untested'),
         'alternatives': ul('Bulk remediation project.'), 'tradeoffs': 'Some friction on change.', 'validation': 'Compliance trend up.', 'monitoring': 'Compliance per standard.',
         'interview': '"A standard nobody can check is a suggestion."'},
        {'id': 'sc-deadline', 'title': 'The upgrade that waited', 'industry': 'Energy', 'kind': 'Deadlines', 'context': 'An orchestrator upgrade had low business value.', 'architecture': 'Batch platform.', 'volume': 'All pipelines.',
         'problem': 'It kept slipping behind valuable work until the version went out of support.', 'symptoms': ul('Security patch unavailable.', 'Emergency upgrade.'), 'impact': 'Risk exposure and disruption.',
         'investigation': ol('Why did it slip?'), 'root_cause': 'Pure value ordering ignored the deadline.', 'mitigation': 'Emergency project.',
         'solution': 'Deadlines first in the scheduling rule; risk mitigations carry the date from the risk register.',
         'steps': ol('Dates on initiatives.', 'Deadline-first rule.', 'Review quarterly.'),
         'code': snippet('Priority rule (from the lab)', '''def value_first(i):
    name, quarters, value, deps, deadline = INITIATIVES[i]
    return (deadline if deadline is not None else 99, -unlocked_value(i) / quarters, i)''', 'python', 'untested'),
         'alternatives': ul('Separate maintenance budget.'), 'tradeoffs': 'Value work slightly later.', 'validation': 'Upgrade done by Q2.', 'monitoring': 'Deadline risk list.',
         'interview': '"Deadlines go first, then value."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is a roadmap for?', 'Outcomes.', 'Showing which outcomes arrive when, and the initiatives and dependencies behind them.', 'Foundations.', 'Listing tools.', 'Technology lists.', 'Outcomes over time.'),
        Q(2, 'E', 'inputs', 'Conceptual', 'Where do roadmap initiatives come from?', 'Sources.', 'Strategy, risk mitigations, maturity gaps and technical debt.', 'Inputs.', 'Vendor roadmaps.', 'Ideas without value.', 'Four sources.'),
        Q(3, 'E', 'check', 'Multiple choice', 'Which standard is checkable?', 'Testable.', 'Every pipeline has an owner tag.', 'Standards.', 'Pipelines should be well designed.', 'Vague standards.', 'Testable.', '#concepts',
          options=['Every pipeline has an owner tag', 'Pipelines should be well designed', 'Code should be clean', 'Use best practices'], answer=0),
        Q(4, 'E', 'horizon', 'Conceptual', 'How detailed should each roadmap horizon be?', 'Horizons.', 'Next two quarters committed; next two planned; year two directional.', 'Planning.', 'All detailed.', 'False precision.', 'Horizons.'),
        Q(5, 'I', 'why', 'Scenario', 'Why did platform first deliver 28 value-quarters versus 76?', 'Dependencies.', 'Use cases waited for the whole platform, a team sat idle, and value started late.', 'Lab.', 'Fewer teams.', 'Artificial dependencies.', 'Sequence.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write value unlocked: own value plus direct dependants\' value.', 'Dependants.', 'def unlocked_value(i, initiatives):\n    return initiatives[i][2] + sum(v[2] for v in initiatives.values() if i in v[3])', 'Scheduling.', 'Own value only.', 'Ignoring enablers.', 'Sum.', '#lab',
          output='      value by quarter: [0, 0, 4, 6, 11, 11, 21, 23], total 76 value-quarters'),
        Q(7, 'I', 'ci', 'Scenario', 'Why did CI checks reach 78% and manual review 50%?', 'Enforcement.', 'CI checks every changed pipeline; manual review missed about half.', 'Adoption.', 'Reviewers are lazy.', 'Relying on people.', 'Automate.', '#lab'),
        Q(8, 'I', 'contracts', 'Conceptual', 'Why did data contracts start in Q1?', 'Enablers.', 'They unlock the quality framework and streaming positions, so their value per quarter of effort is high.', 'Scheduling.', 'Random.', 'Ignoring dependants.', 'Enablers.'),
        Q(9, 'A', 'present', 'Architecture design', 'How do you present a roadmap to executives?', 'Outcomes.', 'Outcomes by quarter, the dependencies that force order, the alternative considered and its value curve, risks and what is not included.', 'Communication.', 'A Gantt chart.', 'Technology focus.', 'Outcomes.', '#concepts'),
        Q(10, 'A', 'replan', 'Scenario', 'An initiative slips two quarters. What do you do?', 'Re-plan.', 'Re-run the schedule, check deadlines and dependants, show what moved and the new value curve, decide trade-offs with sponsors.', 'Planning.', 'Hide it.', 'Static roadmaps.', 'Quarterly re-plan.', '#concepts'),
        Q(11, 'A', 'exempt', 'Configuration', 'How do you handle exceptions to standards?', 'Exemptions.', 'A short exemption with reason, owner and expiry date, reviewed monthly.', 'Governance.', 'No exceptions ever.', 'Permanent exceptions.', 'Expiring exemptions.', '#concepts'),
        Q(12, 'A', 'paved', 'Technology selection', 'What is a paved road, and why does it help standards?', 'Easy path.', 'Templates and generators that comply by default, so the easy way is the standard way.', 'Adoption.', 'A new road.', 'Policing only.', 'Defaults.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Build a two-year roadmap for a data platform with five teams and a regulatory deadline.', 'Method.', 'Initiatives from strategy, risks, gaps and debt; deadlines first; value unlocked per effort; platform in slices with use cases; horizons; quarterly re-plan; value curve reporting.', 'Synthesis.', 'Platform first.', 'Ignoring deadlines.', 'Method.', '#concepts'),
        Q(14, 'X', 'conflict', 'Scenario', 'Engineers want a full platform rebuild first. How do you respond?', 'Trade-off.', 'Show both value curves; find the platform slices each use case needs; agree to build platform in slices with clear technical milestones.', 'Influence.', 'Overrule them.', 'Ignoring engineering concerns.', 'Slices.', '#scenarios'),
        Q(15, 'X', 'retire', 'Open-ended', 'When should a standard be retired?', 'Value.', 'When the problem it prevents no longer occurs, a platform feature enforces it, or its cost exceeds its benefit; record the reason.', 'Judgement.', 'Never.', 'Standards accumulate.', 'Review.', '#concepts'),
    ],
    'mistakes': [
        M('Platform first, value later', 'Engineering logic.', 'Sponsors lose patience.', 'Platform in slices with use cases.', 'Hard prerequisites.'),
        M('Value only, ignoring deadlines', 'Clean ordering.', 'Emergency upgrades.', 'Deadlines first.', 'None.'),
        M('Uncheckable standards', 'Easy to write.', 'Ignored.', 'Standards as tests.', 'Principles.'),
        M('Relying on manual review', 'No tooling needed.', 'Half missed.', 'CI on change.', 'Tiny teams.'),
        M('Static roadmaps', 'Stability.', 'Out of date.', 'Quarterly re-plan.', 'None.'),
        M('Gantt charts for executives', 'Detailed.', 'No outcomes visible.', 'Outcomes by quarter.', 'Delivery teams.')],
    'decision': {'intro': 'Which rule for which roadmap question?', 'rows': [
        ('Hard date (support, regulation)', 'Schedule first', 'Deadlines are not negotiable.'),
        ('Enabler of many use cases', 'Early, by value unlocked', 'Data contracts in Q1.'),
        ('Large platform change', 'Slice it with use cases', 'Value arrives early.'),
        ('New standard', 'Write as a check, enforce on change', 'Adoption without big remediation.'),
        ('Exception needed', 'Expiring exemption', 'Visible and temporary.')]},
    'assessment': {
        'quiz': [
            Z('PF', 'Value-quarters with platform first?', ['28', '76', '50', '0'], 'Late value.'),
            Z('VF', 'Value-quarters value-led?', ['76', '28', '100', '23'], 'Early value.'),
            Z('Done', 'Initiatives finished in two years, value-led?', ['8 of 10', '5 of 10', '10 of 10', '3 of 10'], 'More done.'),
            Z('Full', 'Pipelines fully compliant at the start?', ['0%', '27%', '62%', '78%'], 'All five standards.'),
            Z('CI', 'Full compliance after a year with CI checks?', ['78%', '50%', '100%', '25%'], 'Enforced on change.'),
            Z('Dead', 'When did the orchestrator upgrade finish?', ['Q2', 'Q3', 'Q5', 'Never'], 'Deadline Q3.')],
        'assignment': '<p>Build a two-year roadmap for your platform with at least eight initiatives (effort, value, dependencies, deadlines), schedule it with the lab code, and compare with a platform-first sequence. Write three standards as checks and an adoption plan.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: initiatives 3, schedule and comparison 3, standards 2, adoption plan 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Roadmaps show outcomes.', 'Deadlines first, then value unlocked.', 'Platform in slices.', 'Re-plan quarterly.', 'Standards as checks.', 'Enforce on change in CI.'],
        'terms': [('Initiative', 'Work with effort, value, deps.'), ('Value-quarter', 'Value × quarters delivered.'), ('Horizon', 'Planning detail by time.'), ('Paved road', 'Compliant default path.'), ('Exemption', 'Expiring exception.')],
        'configs': [('INITIATIVES', 'roadmap.py', 'Roadmap inputs'), ('TEAMS, QUARTERS', 'roadmap.py', 'Capacity and horizon'), ('STANDARDS', 'roadmap.py', 'Checks'), ('change_rate', 'adoption', 'Pipelines changed per quarter')],
        'practices': ['Value curve in every roadmap review.', 'Templates that comply.', 'Monthly compliance report.', 'Exemptions with expiry.'],
        'talking': ['Every quarter delivers something visible.', 'A standard nobody can check is a suggestion.', 'Deadlines first, then value.']},
    'references': [
        {'title': 'Martin Fowler: Is Design Dead?', 'url': 'https://martinfowler.com/articles/designDead.html', 'version': 'current', 'note': 'Incremental design.'},
        {'title': 'Spotify Engineering: Golden paths', 'url': 'https://engineering.atspotify.com/2020/08/how-we-use-golden-paths-to-solve-fragmentation-in-our-software-ecosystem/', 'version': '2020', 'note': 'Paved roads for standards adoption.'},
        {'title': 'ProductPlan: What is a product roadmap', 'url': 'https://www.productplan.com/learn/what-is-a-product-roadmap/', 'version': 'current', 'note': 'Outcome-based roadmaps.'},
        {'title': 'Google: Software Engineering at Google, chapter on static analysis', 'url': 'https://abseil.io/resources/swe-book/html/ch20.html', 'version': '2020', 'note': 'Automated checks to enforce standards.'}],
}
