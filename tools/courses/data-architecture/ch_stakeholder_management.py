"""Chapter: Stakeholder management and business alignment (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/stakeholders (Python standard library).
The organisation, people and scores are fictional; the support model is a teaching simplification.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'stakeholder-management',
    'title': 'Stakeholder Management and Business Alignment',
    'description': 'Map stakeholders by power and interest, plan engagement, and align a data platform release to '
                   'must-haves.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Any spreadsheet register works the same way.',
    'lab_minutes': 30,
    'prerequisites': ['Technical leadership (previous chapter).', 'Experience delivering a data project to business users.'],
    'objectives': [
        'Build a stakeholder register with power, interest, current support and main concern.',
        'Place stakeholders on a power-interest grid and set an engagement cadence for each quadrant.',
        'Turn requirements into a release plan that ships every must-have of high-power stakeholders.',
        'Predict support changes and plan conversations with people whose requests did not make the cut.',
        'Frame one message for different concerns: cost, risk, speed, security, maintainability.',
    ],
    'why': '<p>Data platforms fail less often for technical reasons than because the people who fund, approve or use them were not brought along. A technically excellent release that ignores the risk officer\'s lineage requirement is stopped at the steering committee; a cheaper release that solves the business owner\'s problem is approved and extended.</p>'
           '<p>The lab follows a bank\'s analytics platform release with eight stakeholders, ten requirements and 32 points of capacity. Choosing work by technical appeal (a new orchestration engine, a streaming rewrite, a feature store) uses 31 points, delivers 29 points of business value, and is rejected: the CRO and CISO both move to strong opposition because their must-haves are missing. An aligned plan that ships every must-have first, ordered by stakeholder power, delivers 42 points of value, wins steering approval, and still includes a three-point pilot of the new orchestration engine for the engineering lead. Two lower-power stakeholders lose support, so the plan includes conversations with them.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Product Owner', 'Programme Manager'],
    'outcomes': ['A stakeholder register and grid.', 'An aligned release plan.', 'A conversation plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Stakeholder</strong>: anyone who can affect or is affected by the platform: funders, approvers, users, operators.',
            '<strong>Power and interest</strong>: how much someone can change the outcome, and how much they care about it.',
            '<strong>Power-interest grid</strong>: four quadrants: manage closely, keep satisfied, keep informed, monitor.',
            '<strong>Must-have</strong>: a requirement without which a stakeholder will oppose the release.',
            '<strong>Framing</strong>: leading with the part of the message that matches someone\'s main concern.'),
        'intermediate': '''
<p><strong>Register first.</strong> For each stakeholder record role, power (1 to 5), interest (1 to 5), current support (−2 strong opposition to +2 strong support), main concern and their requirements. Fill it from conversations, not assumptions, and update it after every steering meeting.</p>
<p><strong>Grid and cadence.</strong> High power and high interest (CRO, business owner, CISO, engineering lead): manage closely with regular one-to-ones and steering. High power, low interest (CFO): keep satisfied with short summaries about their concern. Low power, high interest (report owners, analysts): keep informed with demos and updates. The rest: monitor.</p>
<p><strong>Must-haves before nice-to-haves.</strong> In the lab, the technically appealing plan missed four must-haves and was blocked. The aligned plan ships all must-haves first, then the highest value per point for the most powerful stakeholders, and still includes a slice of the engineers\' priority.</p>''',
        'advanced': '''
<p><strong>Split, do not drop.</strong> When a large request does not fit, offer a smaller first phase. The orchestration migration (8 points) became a 3-point pilot on new pipelines, which kept the engineering lead\'s support and created evidence for the full migration.</p>
<p><strong>Plan the losers\' conversations.</strong> Every release disappoints someone. The aligned plan moved the finance reporting manager and branch analysts from neutral to slight opposition. Tell them before the steering meeting, explain why, and give a date or condition for their request. Surprise turns mild disappointment into opposition.</p>
<p><strong>Support is not agreement.</strong> A stakeholder can support the programme and still disagree with a decision. Record both; work on the disagreement in one-to-ones, not in steering.</p>''',
        'architect': '''
<p><strong>Business alignment.</strong> Tie each requirement to a business outcome the stakeholder already reports on: capital adequacy evidence, trading decisions per hour, audit findings, run cost. Requirements without an outcome are candidates to drop.</p>
<p><strong>Steering design.</strong> Small (the manage-closely group plus the funder), a fixed agenda (decisions needed, risks, progress against outcomes), decisions recorded. Pre-wire every significant decision in one-to-ones so steering confirms rather than debates.</p>
<p><strong>Over time.</strong> Power and interest change: a new regulation raises the risk officer\'s interest, a reorganisation moves budget. Review the grid quarterly and after any organisational change.</p>''',
    },
    'diagrams': [
        {'id': 'grid', 'title': 'Power-interest grid',
         'caption': 'Bank analytics platform, eight stakeholders.',
         'svg': '''<svg viewBox="0 0 640 260" role="img" aria-labelledby="sg-t sg-d" class="dg">
<title id="sg-t">Power-interest grid</title>
<desc id="sg-d">Four quadrants. Manage closely, high power and high interest: CRO, Head of Trading Analytics, CISO, Data Engineering Lead. Keep satisfied, high power and low interest: CFO. Keep informed, low power and high interest: Finance Reporting Manager, Branch Analysts. Monitor, low power and low interest: Procurement.</desc>
<rect class="dg-box" x="60" y="10" width="280" height="110"/><text class="dg-txt" x="70" y="32">keep satisfied</text><text class="dg-mut" x="70" y="56">CFO</text>
<rect class="dg-acc" x="350" y="10" width="280" height="110"/><text class="dg-txt" x="360" y="32">manage closely</text><text class="dg-mut" x="360" y="56">CRO, CISO</text><text class="dg-mut" x="360" y="76">Head of Trading Analytics</text><text class="dg-mut" x="360" y="96">Data Engineering Lead</text>
<rect class="dg-box" x="60" y="130" width="280" height="110"/><text class="dg-txt" x="70" y="152">monitor</text><text class="dg-mut" x="70" y="176">Procurement</text>
<rect class="dg-box" x="350" y="130" width="280" height="110"/><text class="dg-txt" x="360" y="152">keep informed</text><text class="dg-mut" x="360" y="176">Finance Reporting Manager</text><text class="dg-mut" x="360" y="196">Branch Analysts</text>
<text class="dg-mut" x="10" y="70">power</text><text class="dg-mut" x="300" y="256">interest</text></svg>'''},
        {'id': 'plans', 'title': 'Two release plans',
         'caption': '32 points of capacity.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="sp-t sp-d" class="dg">
<title id="sp-t">Technical versus aligned plan</title>
<desc id="sp-d">Plan chosen by technical appeal: 31 points, business value 29, rejected at steering with weighted support minus 15, blocked by CRO and CISO. Aligned plan: all must-haves first, 32 points, business value 42, approved with weighted support plus 13.</desc>
<rect class="dg-box" x="10" y="10" width="300" height="120"/><text class="dg-txt" x="20" y="34">by technical appeal</text><text class="dg-mut" x="20" y="58">R6 R7 R9 R3 R8, 31 pts</text><text class="dg-mut" x="20" y="80">value 29</text><text class="dg-txt" x="20" y="110">rejected: CRO, CISO block</text>
<rect class="dg-acc" x="330" y="10" width="300" height="120"/><text class="dg-txt" x="340" y="34">aligned</text><text class="dg-mut" x="340" y="58">R4 R1 R2 R3 R9 R6a, 32 pts</text><text class="dg-mut" x="340" y="80">value 42</text><text class="dg-txt" x="340" y="110">approved, support +13</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a power-interest grid and engagement cadence from a register, compare two release plans at steering, and plan conversations with stakeholders who lose support.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>stakemap.py</code> holds the register (power, interest, support, concern), requirements (owner, value, effort, must-have, technical appeal), the grid, two planning rules, a simple support model and the steering rule: weighted support of stakeholders with power 4 or more must be positive and none may be at −2.</p>',
        'steps': [
            '<strong>Run</strong> <code>python stake_lab.py</code>. Why was the technical plan rejected even though the business owner liked it?',
            '<strong>Raise</strong> the CFO\'s interest to 4 (a cost review is announced). What changes in the cadence?',
            '<strong>Cut</strong> capacity to 26 points. Which must-have would you split, and how?',
            '<strong>Write</strong> the two-minute conversation you would have with the branch analysts before steering.',
        ],
        'code': [
            tested('stakemap.py: register, grid, plans and support', 'stakeholders/stakemap.py'),
            tested('stake_lab.py', 'stakeholders/stake_lab.py', 'stakeholders/stake_lab'),
            tested('test_stakemap.py', 'stakeholders/test_stakemap.py'),
            snippet('Register as a spreadsheet (untested)', '''name,role,power,interest,support,concern,must_haves,next_contact
CRO,Chief Risk Officer,5,4,-1,regulatory risk,R1,2027-01-08 one-to-one
CISO,Security,4,3,-1,data exposure,R2,2027-01-09 one-to-one
CFO,Chief Financial Officer,5,2,0,cost,R4,monthly summary''', 'text', 'untested'),
        ],
        'verify': ul('Grid: four manage closely, CFO keep satisfied, two keep informed, Procurement monitor.', 'Technical plan: 31 points, value 29, rejected (−15), CRO and CISO block.',
                     'Aligned plan: R4 R1 R2 R3 R9 R6a, 32 points, value 42, approved (+13).', 'Finance Reporting Manager and Branch Analysts lose support: plan conversations.'),
        'extend': ul('Add influence links (who listens to whom) and propagate support changes.', 'Track support over several releases.', 'Add a requirement dependency (R5 needs R1).'),
    },
    'scenarios': [
        {'id': 'sc-steer', 'title': 'Rejected at steering', 'industry': 'Banking', 'kind': 'Alignment', 'context': 'An engineering-led release focused on platform modernisation.', 'architecture': 'Lakehouse analytics platform.', 'volume': 'Quarterly release, 32 points.',
         'problem': 'Steering rejected the release.', 'symptoms': ul('Risk and security raised missing requirements in the meeting.', 'The funder sided with them.'), 'impact': 'Quarter lost; trust reduced.',
         'investigation': ol('List each steering member\'s must-haves.', 'Compare with the plan.'), 'root_cause': 'Plan chosen by technical appeal; must-haves of high-power stakeholders missing; no pre-wiring.', 'mitigation': 'Re-plan within two weeks.',
         'solution': 'Register and grid; must-haves first; split the engineering priority into a pilot; one-to-ones before steering.',
         'steps': ol('Register.', 'Aligned plan.', 'Pre-wire.', 'Steering.'),
         'code': snippet('Steering pre-read outline (untested)', '''1. Decisions needed today (2)
2. What ships this quarter, by business outcome
3. Must-haves: status per stakeholder
4. What does not ship, and when it will
5. Risks and asks''', 'markdown', 'untested'),
         'alternatives': ul('Escalate to the CIO.'), 'tradeoffs': 'Modernisation slower.', 'validation': 'Approved at the next steering.', 'monitoring': 'Support scores per steering.',
         'interview': '"Steering should confirm decisions already discussed one to one."'},
        {'id': 'sc-quiet', 'title': 'The quiet CFO', 'industry': 'Insurance', 'kind': 'Keep satisfied', 'context': 'The CFO funded the platform but never attended reviews.', 'architecture': 'Cloud data warehouse.', 'volume': 'Growing spend.',
         'problem': 'A surprise cost review froze new work.', 'symptoms': ul('No regular cost summary.', 'Spend up 40% year on year.'), 'impact': 'Three-month freeze.',
         'investigation': ol('What did the CFO receive?', 'When did they learn of the increase?'), 'root_cause': 'High-power, low-interest stakeholder treated as monitor.', 'mitigation': 'Cost briefing.',
         'solution': 'Monthly one-page cost summary: run rate, cost per business outcome, savings plan; early warning on growth.',
         'steps': ol('Template.', 'Monthly send.', 'Quarterly review.'),
         'code': snippet('Monthly cost summary (untested)', '''Data platform cost, November 2026
Run rate: 182k/month (+6% vs October; forecast within budget)
Cost per regulatory report: 1.9k (-12% vs Q2)
Top driver: intraday positions refresh (planned)
Savings in progress: storage tiering (-9k/month from January)''', 'text', 'untested'),
         'alternatives': ul('Finance business partner as proxy.'), 'tradeoffs': 'Small monthly effort.', 'validation': 'No surprise reviews.', 'monitoring': 'Summary sent and read.',
         'interview': '"Keep-satisfied stakeholders need short messages about their one concern."'},
        {'id': 'sc-lose', 'title': 'The request that did not make it', 'industry': 'Retail', 'kind': 'Expectation management', 'context': 'Store analysts\' dashboard templates were cut from the release.', 'architecture': 'BI on a lakehouse.', 'volume': '400 analysts.',
         'problem': 'Analysts learned of the cut from the release notes.', 'symptoms': ul('Complaints to their director.', 'Shadow spreadsheets.'), 'impact': 'Adoption fell.',
         'investigation': ol('Who was told, when?'), 'root_cause': 'No conversation plan for stakeholders who lost.', 'mitigation': 'Director briefing.',
         'solution': 'Before every steering, list who loses support and talk to them first: why, what they get instead, when their request returns.',
         'steps': ol('Identify losers.', 'Talk first.', 'Commit a date or condition.'),
         'code': snippet('Conversation note (untested)', '''To: Branch analyst lead     When: before 12 Jan steering
Not this release: dashboard templates (R8)
Why: regulatory lineage and masking come first; capacity 32 points
Instead: two shared templates from the data team in January
Back on the plan: Q2, if adoption of the positions table passes 60%''', 'text', 'untested'),
         'alternatives': ul('Ship a reduced template set.'), 'tradeoffs': 'Time spent on conversations.', 'validation': 'No escalation.', 'monitoring': 'Support scores.',
         'interview': '"Nobody should learn they lost from the release notes."'},
    ],
    'questions': [
        Q(1, 'E', 'grid', 'Conceptual', 'Name the four quadrants of the power-interest grid.', 'Four.', 'Manage closely, keep satisfied, keep informed, monitor.', 'Foundations.', 'Friends and enemies.', 'Treating everyone the same.', 'Quadrants.'),
        Q(2, 'E', 'register', 'Conceptual', 'What goes in a stakeholder register?', 'Fields.', 'Role, power, interest, current support, main concern, requirements and must-haves, next contact.', 'Register.', 'Names only.', 'Assumed scores.', 'Fields.'),
        Q(3, 'E', 'cfo', 'Multiple choice', 'The CFO has high power and low interest. Which cadence?', 'Quadrant.', 'Monthly summary on their concern.', 'Cadence.', 'Weekly deep dives.', 'Ignoring them.', 'Keep satisfied.', '#lab',
          options=['Monthly summary on their concern', 'Fortnightly demos', 'Quarterly note', 'Daily stand-ups'], answer=0),
        Q(4, 'E', 'must', 'Conceptual', 'What is a must-have?', 'Blocker.', 'A requirement without which that stakeholder will oppose the release.', 'Planning.', 'Any requirement.', 'Treating all as equal.', 'Blockers first.'),
        Q(5, 'I', 'why', 'Scenario', 'Why was the technical plan rejected?', 'Power.', 'It missed the CRO\'s and CISO\'s must-haves; both moved to −2 and blocked steering.', 'Lab.', 'Too expensive.', 'Ignoring high-power stakeholders.', 'Must-haves.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the quadrant function.', 'Thresholds.', "def quadrant(power, interest):\n    if power >= 3:\n        return 'manage closely' if interest >= 3 else 'keep satisfied'\n    return 'keep informed' if interest >= 3 else 'monitor'", 'Grid.', 'One threshold.', 'Swapped axes.', 'Two thresholds.', '#lab',
          output='   keep satisfied CFO'),
        Q(7, 'I', 'split', 'Scenario', 'A large request does not fit. What do you offer?', 'Phase.', 'A smaller first phase that delivers evidence, like the 3-point orchestration pilot.', 'Negotiation.', 'Say no.', 'All or nothing.', 'Split.', '#lab'),
        Q(8, 'I', 'frame', 'Conceptual', 'How do you present one release to the CRO and the CFO?', 'Concern.', 'Same facts; lead with lineage and audit evidence for the CRO, run rate and cost per report for the CFO.', 'Communication.', 'Same slides.', 'Technical detail first.', 'Framing.'),
        Q(9, 'A', 'prewire', 'Architecture design', 'How do you design a steering meeting that decides?', 'Pre-wire.', 'Small group, fixed agenda, decisions needed listed in the pre-read, each discussed one to one beforehand, decisions recorded.', 'Governance.', 'Large open meeting.', 'Debating in steering.', 'Pre-wired.', '#concepts'),
        Q(10, 'A', 'losers', 'Scenario', 'Two stakeholders will lose support. What do you do and when?', 'Before.', 'Talk to each before steering: why, what they get instead, when or under what condition their request returns.', 'Expectations.', 'Release notes.', 'Surprises.', 'Talk first.', '#lab'),
        Q(11, 'A', 'outcome', 'Technology selection', 'How do you tie requirements to business alignment?', 'Outcomes.', 'Map each to an outcome the stakeholder reports on; drop or defer requirements with no outcome.', 'Alignment.', 'Technical metrics.', 'Orphan requirements.', 'Outcomes.', '#concepts'),
        Q(12, 'A', 'change', 'Configuration', 'When should the grid be reviewed?', 'Change.', 'Quarterly and after reorganisations, new regulations or budget changes.', 'Maintenance.', 'Once.', 'Stale maps.', 'Review.', '#concepts'),
        Q(13, 'X', 'programme', 'Architecture design', 'Design stakeholder management for a two-year platform programme.', 'System.', 'Register and grid, cadences, steering design, outcome map, release planning rule (must-haves first), conversation plans, quarterly reviews, support tracking.', 'Synthesis.', 'Ad hoc.', 'Technology-first.', 'System.', '#concepts'),
        Q(14, 'X', 'conflict', 'Scenario', 'The CRO and the business owner have conflicting must-haves. How do you resolve it?', 'Escalate well.', 'Understand the underlying needs, look for a design satisfying both, quantify options, and if needed bring a clear decision to the funder with trade-offs.', 'Conflict.', 'Pick the louder one.', 'Avoiding the conflict.', 'Options.', '#scenarios'),
        Q(15, 'X', 'ethics', 'Open-ended', 'Where does stakeholder management become manipulation, and how do you stay on the right side?', 'Honesty.', 'Framing is choosing what to lead with, not hiding facts; tell everyone the same truth, disclose trade-offs, and never promise what is not planned.', 'Judgement.', 'No line exists.', 'Different facts for different people.', 'Same truth.', '#concepts'),
    ],
    'mistakes': [
        M('Planning by technical appeal', 'Engineers enjoy it.', 'Blocked at steering.', 'Must-haves first.', 'Pure platform teams with clear mandate.'),
        M('Ignoring keep-satisfied stakeholders', 'They seem uninterested.', 'Surprise freezes.', 'Short summaries on their concern.', 'None.'),
        M('Debating in steering', 'Feels inclusive.', 'No decisions.', 'Pre-wire one to one.', 'Small teams.'),
        M('Letting people learn they lost from notes', 'Saves time.', 'Opposition.', 'Talk first.', 'None.'),
        M('Different facts for different audiences', 'Smooth meetings.', 'Lost trust.', 'Same facts, different framing.', 'None.'),
        M('A register filled from assumptions', 'Quick.', 'Wrong priorities.', 'Fill from conversations.', 'First draft only.')],
    'decision': {'intro': 'Which engagement for which stakeholder?', 'rows': [
        ('High power, high interest', 'Manage closely: one-to-ones and steering', 'They decide and care.'),
        ('High power, low interest', 'Keep satisfied: short summaries on their concern', 'Avoid surprises.'),
        ('Low power, high interest', 'Keep informed: demos and updates', 'Adoption depends on them.'),
        ('Low power, low interest', 'Monitor: quarterly note', 'Little effort.'),
        ('Request does not fit', 'Split into a pilot', 'Keeps support, creates evidence.')]},
    'assessment': {
        'quiz': [
            Z('Rej', 'Who blocked the technical plan?', ['CRO and CISO', 'CFO', 'Branch Analysts', 'Procurement'], 'Must-haves missing.'),
            Z('Val', 'Business value of the aligned plan?', ['42', '29', '32', '13'], 'Musts first.'),
            Z('CFO', 'CFO quadrant?', ['Keep satisfied', 'Manage closely', 'Keep informed', 'Monitor'], 'High power, low interest.'),
            Z('Split', 'What kept the engineering lead\'s support?', ['The 3-point orchestration pilot', 'The streaming rewrite', 'Nothing', 'The feature store'], 'Split.'),
            Z('Lose', 'Who lost support under the aligned plan?', ['Finance Reporting Manager and Branch Analysts', 'CRO and CISO', 'CFO', 'Everyone'], 'Plan conversations.'),
            Z('Rule', 'Steering approves when?', ['Weighted high-power support is positive and none at −2', 'Most people agree', 'The CFO agrees', 'Always'], 'Model rule.')],
        'assignment': '<p>Build a register and grid for a real or planned data initiative with at least six stakeholders. Write the release plan rule you will use, the cadence per quadrant, a steering pre-read outline and one conversation note for a stakeholder whose request will not ship.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: register 3, plan rule 2, cadence 2, conversation 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Register from conversations.', 'Grid sets cadence.', 'Must-haves first, by power.', 'Split instead of dropping.', 'Talk to losers first.', 'Same facts, different framing.'],
        'terms': [('Power', 'Ability to change the outcome.'), ('Interest', 'How much they care.'), ('Must-have', 'Blocking requirement.'), ('Pre-wiring', 'One-to-one discussion before a decision meeting.'), ('Framing', 'Leading with someone\'s concern.')],
        'configs': [('STAKEHOLDERS', 'stakemap.py', 'Register'), ('REQUIREMENTS', 'stakemap.py', 'Value, effort, must-have'), ('CAPACITY', 'stakemap.py', 'Release points'), ('approval', 'stakemap.py', 'Steering rule')],
        'practices': ['Update the register after steering.', 'One-page pre-reads.', 'Monthly cost summary for funders.', 'Quarterly grid review.'],
        'talking': ['Steering confirms, one-to-ones decide.', 'Split, do not drop.', 'Nobody learns they lost from the notes.']},
    'references': [
        {'title': 'PMI: Stakeholder engagement (PMBOK Guide)', 'url': 'https://www.pmi.org/pmbok-guide-standards', 'version': '7th edition', 'note': 'Stakeholder performance domain.'},
        {'title': 'Mendelow: power-interest matrix (overview, Mind Tools)', 'url': 'https://www.mindtools.com/aol0rms/stakeholder-analysis', 'version': 'current', 'note': 'Stakeholder analysis method.'},
        {'title': 'Gregor Hohpe: The Software Architect Elevator', 'url': 'https://architectelevator.com/book/', 'version': '2020', 'note': 'Connecting the engine room and the boardroom.'},
        {'title': 'DAMA DMBOK: Data governance and stewardship', 'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd edition', 'note': 'Business ownership of data.'}],
}
