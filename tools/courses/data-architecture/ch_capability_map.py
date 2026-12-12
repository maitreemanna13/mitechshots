"""Chapter: business capability mapping for data platforms (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/capability_map. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capability-mapping',
    'title': 'Business Capability Mapping for Data Platforms',
    'description': 'Link business capabilities to the datasets they need, score them from catalogue evidence, and turn the gaps '
                   'into an ordered plan.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['The first two chapters of this module. Data quality tests and run logs at a basic level.'],
    'objectives': [
        'Describe a business capability without naming a team, process or system.',
        'Map capabilities to the datasets they cannot work without.',
        'Score data maturity from owners, tests and load history instead of opinion.',
        'Order investment by the capabilities it unblocks.',
        'Find datasets that serve nothing on the map.',
    ],
    'why': '<p>Ask ten managers what the data platform should do next and you receive ten lists. Ask which business capability each '
           'item improves, and the lists begin to merge. A capability map gives the business and the data team one page on which to '
           'argue.</p>'
           '<p>Many maps fail at the colouring stage. People in a workshop mark their own areas green. In the lab the workshop '
           'gives "Track parcels" 4 out of 4. The catalogue shows that nobody owns the parcel table underneath it, which '
           'makes it a 1. You build the heat map from that evidence, and it produces a different plan.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Head of Data', 'Data Product Owner'],
    'outcomes': ['A capability map tied to real datasets.', 'A scoring rule that anyone can rerun.', 'An ordered, explainable backlog.'],
    'concepts': {
        'simple': ul(
            '<strong>Business capability</strong>: something the business must be able to do, whoever does it and however. "Settle claims."',
            '<strong>Not a process</strong>: a process is the sequence of steps. <strong>Not a team</strong>: teams are reorganised; the capability stays.',
            '<strong>Capability map</strong>: capabilities on one page, usually in two or three levels.',
            '<strong>Heat map</strong>: the same page coloured by one measure, such as importance or maturity.',
            '<strong>Maturity level</strong>: a step on a written scale. The lab uses absent, exists, owned, tested and reliable.'),
        'intermediate': '''
<p><strong>Name capabilities as things the business does.</strong> "Price contracts" works. "SAP" is a system, "Finance" is a team and
"Month-end" is a process. A quick test: would the name survive a reorganisation and a system replacement?</p>
<p><strong>Connect each one to data.</strong> For each capability, list the datasets it cannot work without. Keep to the essential ones.
If everything depends on everything, the map tells you nothing. In the lab, settling a claim needs claims, parcels and scans.</p>
<p><strong>Score from evidence.</strong> The lab reads the catalogue, the test results and 30 days of load history. Levels are
cumulative: a dataset must have an owner and documentation before its tests count, and pass its tests before its punctuality
counts. The parcel table has perfect loads and a passing test. It still scores 1, because when it breaks nobody is
responsible for fixing it.</p>''',
        'advanced': '''
<p><strong>The weakest dataset sets the level.</strong> Averaging would give "Track parcels" a comfortable 2.5. But a customer
asking where a parcel is needs both tables. Taking the minimum also names the blocker, and that becomes the work item.</p>
<p><strong>One fix can unblock several capabilities.</strong> Giving the parcel table an owner closes 9 points of weighted gap, because
tracking and claims both wait for it. That is the kind of result a list sorted by request date never shows. It is also
cheap: the first step in the plan is a name in a field.</p>
<p><strong>Greedy plans have a weak spot.</strong> The plan picks the single step that closes most gap. If two datasets hold a
capability back equally, neither step helps alone. The lab handles this case and tests it. The plan also ignores effort, so treat
its order as the start of a discussion.</p>
<p><strong>Read the map backwards too.</strong> A dataset that serves no capability is a question. In the lab it is a depot league
table with no owner. Either the map lacks a capability, or the dataset should be retired.</p>''',
        'architect': '''
<p><strong>Importance belongs to the business, evidence to you.</strong> Have leaders agree importance and target levels first,
before they see any scores. Afterwards, the targets tend to move towards whatever has already been built.</p>
<p><strong>Not everything needs level 4.</strong> "Plan routes" is above its target in the lab. That is useful news: it needs no more
investment now. A map where every target is the maximum has not made a choice.</p>
<p><strong>Keep the depth under control.</strong> Two levels and roughly 20 to 40 capabilities fit on a page and in a meeting.
Go deeper only in the areas you intend to change. The TOGAF Series Guide on business capabilities covers mapping in more detail, and
Module 6 places it in the ADM.</p>
<p><strong>Recalculate, do not redraw.</strong> Because scores come from the catalogue, the map can be refreshed every month.
Progress becomes visible, and so does decay when an owner leaves.</p>''',
    },
    'diagrams': [
        {'id': 'map', 'title': 'Capabilities, datasets and one shared blocker',
         'caption': 'From the lab. silver.parcels is at level 1 and holds back two capabilities at once.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="mp-t mp-d" class="dg">
<title id="mp-t">Capabilities mapped to datasets</title>
<desc id="mp-d">Track parcels needs silver.scans at level 4 and silver.parcels at level 1. Settle claims needs silver.claims at level 3, silver.parcels and silver.scans. The parcels table is the weakest in both.</desc>
<g class="dg-box"><rect x="100" y="10" width="180" height="50" rx="4"/><rect x="360" y="10" width="180" height="50" rx="4"/></g>
<g class="dg-txt"><text x="112" y="32">Track parcels</text><text x="372" y="32">Settle claims</text></g><g class="dg-mut"><text x="112" y="51">level 1, target 4</text><text x="372" y="51">level 1, target 3</text></g>
<g class="dg-acc"><rect x="20" y="140" width="170" height="54" rx="4"/><rect x="450" y="140" width="170" height="54" rx="4"/></g><rect class="dg-warn" x="235" y="140" width="170" height="54" rx="4"/>
<g class="dg-txt"><text x="32" y="162">silver.scans</text><text x="247" y="162">silver.parcels</text><text x="462" y="162">silver.claims</text></g>
<g class="dg-mut"><text x="32" y="182">4 reliable</text><text x="247" y="182">1 no owner</text><text x="462" y="182">3 tested</text></g>
<g class="dg-line"><line x1="170" y1="60" x2="105" y2="140"/><line x1="210" y1="60" x2="300" y2="140"/><line x1="430" y1="60" x2="340" y2="140"/><line x1="480" y1="60" x2="535" y2="140"/><line x1="395" y1="60" x2="150" y2="140"/></g></svg>'''},
        {'id': 'levels', 'title': 'Levels are cumulative',
         'caption': 'silver.parcels passes its tests and loads on time. Without an owner it stays on the first step.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="lv-t lv-d" class="dg">
<title id="lv-t">Four steps of dataset maturity</title>
<desc id="lv-d">Step 1 exists. Step 2 owned: a named owner and documentation. Step 3 tested: at least one test and all pass. Step 4 reliable: 95 percent of loads on time. A dataset stops at the first step it fails.</desc>
<g class="dg-box"><rect x="10" y="130" width="145" height="50" rx="4"/><rect x="165" y="95" width="145" height="85" rx="4"/><rect x="320" y="60" width="145" height="120" rx="4"/></g><rect class="dg-acc" x="475" y="25" width="155" height="155" rx="4"/>
<g class="dg-txt"><text x="20" y="152">1 exists</text><text x="175" y="117">2 owned</text><text x="330" y="82">3 tested</text><text x="485" y="47">4 reliable</text></g>
<g class="dg-mut"><text x="20" y="171">in the catalogue</text><text x="175" y="137">owner named</text><text x="175" y="155">documented</text><text x="330" y="102">has tests</text><text x="330" y="120">all pass</text><text x="485" y="67">95% of loads</text><text x="485" y="85">on time</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build a capability heat map from catalogue evidence and derive the order of work.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>CAPABILITIES</code> in <code>capability.py</code>. Cover the workshop scores and write down your own guess for each.',
            '<strong>Score by hand</strong> <code>silver.parcels</code> and <code>silver.customers</code> from the catalogue, tests and loads.',
            '<strong>Run</strong> <code>python capability_lab.py</code>. Where do the workshop and the evidence differ most?',
            '<strong>Explain step 1 of the plan</strong>: why does it close 9 points?',
            '<strong>Change the rule</strong> in <code>capability_level</code> from minimum to average. Which capability now looks healthier than it is?',
            '<strong>Give</strong> <code>silver.parcels</code> an owner in <code>CATALOGUE</code>, rerun, and see its level jump. Why does it move by more than one?',
        ],
        'code': [
            tested('capability.py: map, evidence, scoring and plan', 'capability_map/capability.py'),
            tested('capability_lab.py', 'capability_map/capability_lab.py', 'capability_map/capability_lab'),
            tested('test_capability.py', 'capability_map/test_capability.py'),
        ],
        'verify': ul('silver.parcels scores 1 even though its test passes and its loads are on time.',
                     '"Track parcels" moves from 4 in the workshop to 1 from evidence.',
                     'The plan has 6 steps, and the first three concern silver.parcels.',
                     'gold.depot_league_table serves no capability on the map.'),
        'extend': ul('Add an effort estimate to each step and order by gap closed per day of work.',
                     'Store each month\'s scores in a table and report which capabilities went down.'),
    },
    'scenarios': [
        {'id': 'sc-backlog', 'title': 'Sixty requests and no order', 'industry': 'Logistics', 'kind': 'Prioritisation',
         'context': 'A data team served seven departments.', 'architecture': 'Warehouse with about 200 tables.', 'volume': 'Illustrative.',
         'problem': 'Priorities changed with whoever called last.', 'symptoms': ul('Half-finished work.', 'Every request marked urgent.'),
         'impact': 'Claims work waited behind dashboard colours.',
         'investigation': ol('Mapped each request to a capability.', 'Scored the datasets behind each capability.'),
         'root_cause': 'Requests were compared with each other instead of with what the business needs to do.',
         'mitigation': 'Froze new requests for two weeks.',
         'solution': 'Agreed importance for 24 capabilities, scored them from evidence, and ordered the work by weighted gap.',
         'steps': ol('Draft the map from existing strategy papers.', 'Agree importance before showing scores.', 'Publish the order and its reasons.'),
         'code': tested('Scoring and planning', 'capability_map/capability.py'),
         'alternatives': ul('Charge departments for data work.'), 'tradeoffs': 'Some loud requests now wait, and leaders must say so.',
         'validation': 'Ask each department whether the map contains their main activities.', 'monitoring': 'Weighted gap each month.',
         'interview': '"I stopped ranking requests and started ranking what the business must be able to do."'},
        {'id': 'sc-green-map', 'title': 'The map where everything was green', 'industry': 'Banking', 'kind': 'Evidence',
         'context': 'A consultancy produced a maturity map from interviews.', 'architecture': 'Several warehouses.', 'volume': 'Illustrative.',
         'problem': 'An audit failed an area shown as mature.', 'symptoms': ul('Managers had scored their own areas.'),
         'impact': 'The map lost its credibility.', 'investigation': ol('Asked for the evidence behind each score.', 'Checked owners and tests in the catalogue.'),
         'root_cause': 'The scale had no written criteria, so each person used their own.', 'mitigation': 'Marked the scores as opinions.',
         'solution': 'A five-step scale with a query behind each step.',
         'steps': ol('Write what proves each level.', 'Automate the proof.', 'Show opinion and evidence side by side once.'),
         'code': snippet('A level is a query, not a feeling', '''-- level 3, "tested": at least one test, and every test passed on the last run
SELECT dataset FROM tests GROUP BY dataset HAVING count(*) > 0 AND min(passed) = 1;'''),
         'alternatives': ul('Independent assessors with a written scale.'), 'tradeoffs': 'Evidence misses things such as skills and trust in the data.',
         'validation': 'Two people score the same area and compare.', 'monitoring': 'Differences between opinion and evidence.',
         'interview': '"I asked what would prove each level, and then I measured that."'},
        {'id': 'sc-orphans', 'title': 'A third of the tables served nobody', 'industry': 'Retail', 'kind': 'Cost',
         'context': 'A migration was priced per table.', 'architecture': 'On-premises warehouse moving to the cloud.', 'volume': 'Illustrative: 900 tables.',
         'problem': 'The migration cost more than its business case allowed.', 'symptoms': ul('Nobody could say what many tables were for.'),
         'impact': 'The project was on hold.', 'investigation': ol('Mapped tables to capabilities.', 'Compared the unmapped tables with 13 months of query logs.'),
         'root_cause': 'Tables had been added for projects and never removed.', 'mitigation': 'Took unmapped, unread tables out of scope.',
         'solution': 'Archived them with a restore path, and made the capability a required field for new tables.',
         'steps': ol('List unmapped tables.', 'Check reads over a full yearly cycle.', 'Archive, wait, then delete.'),
         'code': snippet('Unmapped and unread', '''SELECT t.name FROM tables t
WHERE NOT EXISTS (SELECT 1 FROM capability_dataset c WHERE c.dataset = t.name)
  AND NOT EXISTS (SELECT 1 FROM query_log q WHERE q.dataset = t.name AND q.read_on >= date('now', '-13 months'));'''),
         'alternatives': ul('Migrate everything and clean up later, which rarely happens.'), 'tradeoffs': 'A yearly report may be missed if the log is too short.',
         'validation': 'Restore one archived table as a rehearsal.', 'monitoring': 'New tables without a capability.',
         'interview': '"The cheapest table to migrate is one that nobody needs."'},
    ],
    'questions': [
        Q(1, 'E', 'capability', 'Conceptual', 'What is a business capability?', 'What, not how or who.', 'An ability the business needs in order to reach its '
          'goals, described independently of teams, processes and systems.', 'That independence makes the map stable.', 'None needed.',
          'Listing departments.', 'What the business must be able to do.'),
        Q(2, 'E', 'naming', 'Multiple choice', 'Which of these is a business capability?', 'Would it survive a reorganisation?', 'Settle claims.',
          'The others are a team, a system and a process step.', 'None needed.', 'Using system names.', 'Verb and noun, no team or tool.',
          options=['The finance department', 'Settle claims', 'The claims database', 'Email the claim form to the depot'], answer=1),
        Q(3, 'E', 'map', 'Conceptual', 'Why is a capability map more stable than an organisation chart?', 'What changes more often?',
          'What a parcel company must do changes slowly; who does it changes often.', 'Plans tied to it last longer.', 'Value streams also change slowly.',
          'Redrawing the map after each reorganisation.', 'Capabilities outlive teams and systems.'),
        Q(4, 'E', 'heat', 'Conceptual', 'What does a heat map add to a capability map?', 'One measure.', 'It colours each capability by one measure, such as '
          'importance or maturity, so that gaps become visible.', 'The structure stays; the question changes.', 'Cost or risk as the measure.',
          'Mixing several measures in one colour.', 'One map, one question at a time.'),
        Q(5, 'I', 'weakest', 'Scenario', 'A capability needs three datasets at levels 4, 4 and 1. What is its level?', 'Can it work without the third?',
          '1. All three are essential, so the weakest limits it.', 'An average of 3 would hide the blocker.', 'If the third is optional, it should not be '
          'on the essential list.', 'Averaging.', 'Minimum for essential inputs.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Tables datasets(name, owner) and tests(dataset, passed). List datasets that have an owner, at least one test, and no '
          'failing test.', 'Inner join, then HAVING.', 'SELECT d.name\nFROM datasets d JOIN tests t ON t.dataset = d.name\nWHERE d.owner IS NOT NULL\n'
          'GROUP BY d.name\nHAVING min(t.passed) = 1\nORDER BY d.name;', 'The inner join removes datasets with no tests.', 'EXISTS and NOT EXISTS.',
          'Using only NOT EXISTS (a failing test), which passes datasets that have no tests.', 'No tests is not a pass.', '#lab',
          output='For the lab: gold.cost_per_route, silver.claims, silver.scans.'),
        Q(7, 'I', 'ownership', 'Debugging', 'silver.parcels loads on time and its test passes. Why does the lab give it level 1?', 'Cumulative.',
          'It has no owner. Levels are cumulative, so later evidence does not count until level 2 is met.', 'Reliability without '
          'responsibility lasts until the first incident.', 'Score each dimension separately.', 'Adding up the points.', 'Ownership comes first.', '#diagrams'),
        Q(8, 'I', 'granularity', 'Scenario', 'A workshop has produced 180 capabilities. What do you do?', 'Who will read it?',
          'Group them into about 8 to 12 at the top and show 20 to 40 at the second level. Keep the detail only where change is planned.',
          'A map nobody can hold in mind does not guide decisions.', 'Separate detailed maps for each area.', 'Scoring all 180.', 'One page, two levels.', '#concepts'),
        Q(9, 'A', 'order', 'Scenario', 'Why should importance be agreed before maturity scores are shown?', 'Human nature.',
          'People adjust importance to protect or fund their area once they know its score.', 'Separate judgements stay more honest.',
          'Independent written votes.', 'Doing both in one exercise.', 'Importance first, evidence second.', '#concepts'),
        Q(10, 'A', 'greedy', 'Coding', 'Two datasets both at level 1 hold back one capability with target 2. A greedy planner looks at one step at a time. What gain '
          'does it see, and how would you fix it?', 'Try either step alone.', 'def next_step(gain, blockers, worst_gap_blockers):\n    best = max(blockers, key=lambda d: gain[d])\n'
          '    return best if gain[best] > 0 else worst_gap_blockers[0]', 'Raising one leaves the minimum at 1, so each single step gains 0. Fall back to '
          'a blocker of the worst gap.', 'Plan per capability, raising all its blockers together.', 'Stopping when no single step helps.',
          'Local steps can miss joint gains.', '#lab', output='With gains {a: 0, b: 0} and blockers [a, b] it returns a, then b on the next call.'),
        Q(11, 'A', 'target', 'Scenario', 'A leader wants level 4 for everything. How do you answer?', 'What would it cost, and what would it change?',
          'Show the steps and cost for each capability, and ask which decisions would improve. Agree lower targets where a late or rough figure is good enough.',
          'A target is a spending decision.', 'Set a budget and let them distribute it.', 'Accepting, and then delivering none on time.',
          'If everything is top priority, nothing has been chosen.', '#concepts'),
        Q(12, 'A', 'orphans', 'Debugging', 'A dataset maps to no capability, but 40 people query it every week. What does that tell you?', 'Is the map wrong?',
          'Probably that the map is missing a capability, or that people use the dataset as a workaround. Ask them before you retire it.',
          'Usage is evidence too.', 'Find which governed dataset it replaces.', 'Deleting it because the map says so.', 'The map can be wrong as well.', '#lab'),
        Q(13, 'X', 'platform', 'Architecture design', 'How would you connect a capability map to the catalogue so that it stays current?', 'Who writes the link?',
          'Make capability and owner required metadata on each data product, checked in the deployment pipeline. Compute levels from test and load history on a schedule, '
          'and have the map read those tables.', 'The map becomes a query.', 'Tags in an existing catalogue tool.', 'A slide updated once a year.',
          'Metadata at deployment, scores on a schedule.', '#lab'),
        Q(14, 'X', 'invest', 'Architecture design', 'Two capabilities have equal weighted gaps. One needs a new source, the other needs an owner. Which comes first?',
          'Effort and waiting time.', 'Start both: name the owner now, since it takes days and unblocks tests, and begin the source work in parallel because it has a long wait.',
          'The gap ignores effort and lead time.', 'Order by gap closed per unit of effort.', 'Treating the score as the whole decision.',
          'Add effort and lead time before you commit.', '#scenarios'),
        Q(15, 'X', 'limits', 'Open-ended', 'When is capability mapping the wrong tool?', 'What does it not show?', 'For urgent incidents, for designing a process in detail, or in '
          'a small company where everybody already agrees on priorities. It shows what and how well, not the flow or the cause.',
          'It is a planning view.', 'Value stream or process mapping.', 'Mapping because a framework says so.', 'It helps you choose, not design.', '#decision'),
    ],
    'mistakes': [
        M('Using the organisation chart', 'It is the structure people know.', 'The map breaks at the next reorganisation.', 'Verb and noun, no team names.', 'None.'),
        M('Scoring by opinion alone', 'A workshop is quick.', 'Everyone\'s own area is green.', 'Define what proves each level.', 'A first discussion, labelled as opinion.'),
        M('Averaging essential datasets', 'It gives a smooth number.', 'A healthy score on something that does not work.', 'Use the minimum and name the blocker.',
          'Optional inputs, scored separately.'),
        M('Maximum targets everywhere', 'Nobody wants to be told they are less important.', 'No order of work comes out.', 'Set targets by the decision each one serves.', 'None.')],
    'decision': {'intro': 'Which view answers the question?', 'rows': [
        ('"Where should we invest?"', 'Capability heat map', 'Compares needs on one page.'),
        ('"Why does this take nine days?"', 'Process or value stream map', 'Shows steps and waiting.'),
        ('"What breaks if this table changes?"', 'Lineage', 'Shows dependencies.'),
        ('"Who should own this data?"', 'Capability map with business owners', 'Ownership follows the business activity.'),
        ('"Which systems can we retire?"', 'Capabilities against systems', 'Shows overlap and orphans.')]},
    'assessment': {
        'quiz': [
            Z('Capabilities', 'Which name would survive a reorganisation and a new system?', ['Price contracts', 'Salesforce', 'The pricing team', 'Friday price run'],
              'It names what the business does.'),
            Z('Scoring', 'In the lab, why is "Track parcels" at level 1?', ['The parcel table has no owner', 'Scans arrive late', 'A test fails', 'It is unimportant'],
              'The weakest essential dataset sets the level.'),
            Z('Evidence', 'A dataset with no tests should be treated as:', ['Not tested', 'Passing', 'Failing every test', 'Reliable if it loads on time'],
              'Absence of failure is not evidence of quality.'),
            Z('Plan', 'Why is naming an owner for silver.parcels the first step?', ['It moves two capabilities forward', 'It is alphabetical', 'It has the most rows',
              'It was requested first'], 'It closes 9 points of weighted gap.'),
            Z('Targets', 'A capability is above its target level. That means:', ['It needs no more investment for now', 'Its target must be raised', 'Its score is wrong',
              'It should be removed'], 'Spend where the gap is.'),
            Z('Orphans', 'A dataset that serves no capability on the map is:', ['A question about the map or the dataset', 'Always safe to delete', 'A level 4 dataset',
              'A new capability'], 'Check usage before you decide.')],
        'assignment': '<p>Draw a two-level capability map (10 to 20 capabilities) for an organisation you know. For four of them, list the essential '
                      'datasets and score each dataset on a scale whose levels you define by evidence. Produce an ordered list of five improvements and '
                      'explain the first.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: capability naming 3, evidence-based scale 3, order and reasons 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['Capabilities say what, not who or how.', 'Map only essential datasets.', 'Levels need proof and are cumulative.', 'The weakest dataset sets the level.',
                  'Importance before scores.'],
        'terms': [('Capability', 'An ability the business needs.'), ('Heat map', 'A map coloured by one measure.'), ('Weighted gap', 'Importance times levels missing.'),
                  ('Blocker', 'The dataset that sets the level.'), ('Orphan', 'A dataset that serves no capability.')],
        'configs': [('Level 2, owned', 'owner and documentation', 'Larkfield\'s scale'), ('Level 3, tested', 'one or more tests, all passing', 'No tests is not a pass'),
                    ('Level 4, reliable', '95% of loads on time', 'Measured over 30 days')],
        'practices': ['Agree importance before showing scores.', 'Make owner and capability required metadata.', 'Refresh scores monthly.'],
        'talking': ['A level is a query, not a feeling.', 'The first step of the plan was a name in a field.', 'The cheapest table to migrate is one nobody needs.']},
    'references': [
        {'title': 'TOGAF Series Guide: Business Capabilities (The Open Group)', 'url': 'https://publications.opengroup.org/g211', 'version': 'G211',
         'note': 'Definition, mapping and heat maps. Free registration may be required.'},
        {'title': 'SFIA 9: Enterprise and business architecture', 'url': 'https://sfia-online.org/en/sfia-9/skills/enterprise-and-business-architecture', 'version': '9',
         'note': 'Where this kind of modelling sits among professional skills.'},
        {'title': 'DAMA Data Management Body of Knowledge', 'url': 'https://dama.org/learning-resources/dama-data-management-body-of-knowledge-dmbok/', 'version': 'current',
         'note': 'Ownership, stewardship and maturity in data management.'},
        {'title': 'Data Catalog Vocabulary (DCAT) Version 3 (W3C)', 'url': 'https://www.w3.org/TR/vocab-dcat-3/', 'version': '3',
         'note': 'A standard vocabulary for describing datasets in a catalogue.'}],
}
