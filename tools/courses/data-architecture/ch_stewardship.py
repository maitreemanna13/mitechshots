"""Chapter: Data ownership and stewardship (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/stewardship (Python standard library).
All names and figures are illustrative. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'ownership-stewardship',
    'title': 'Data Ownership and Stewardship: One Accountable Owner, Working Stewards',
    'description': 'Define owners, stewards and custodians, keep an ownership register healthy, and balance '
                   'stewardship work so critical data is never orphaned.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Figures are illustrative.',
    'lab_minutes': 35,
    'prerequisites': ['DAMA-DMBOK and governance operating models (this module).'],
    'objectives': [
        'Distinguish owner, steward, custodian and consumer.',
        'Check an ownership register for orphaned, shared and stale ownership.',
        'Weight stewardship load by criticality and keep it sustainable.',
        'Apply separation of duties when assigning stewards.',
        'Keep the register current as people join and leave.',
    ],
    'why': '<p>Harbour Bank has decided on a hybrid operating model. Now every important dataset needs someone accountable. The first register shows how fragile ownership is: two critical risk datasets have no working owner, an owner and a steward have left the bank, and one retail steward carries 14 weighted units of work against a limit of 12.</p>'
           '<p>The lab checks 18 datasets and finds 14 problems: 4 of severity 1 and 9 of severity 2. Rebalancing within domains fixes the departed steward in risk. Retail cannot be fixed that way: the only other person in that domain owns the data, so separation of duties rules them out. Hiring one retail steward places all the work. Three severity-1 findings remain, because a missing owner has to be appointed. Shuffling the register cannot fix it.</p>',
    'roles': ['Data Governance Lead', 'Domain Data Owner', 'Data Steward', 'Data Architect'],
    'outcomes': ['A role model for ownership.', 'A register health check.', 'A stewardship capacity plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Data owner</strong>: one senior person accountable for a dataset: who may use it, how good it must be, how long it is kept.',
            '<strong>Data steward</strong>: does the day-to-day work for the owner: definitions, quality rules, access requests, issue triage.',
            '<strong>Custodian</strong>: the platform or engineering team that runs the storage and pipelines.',
            '<strong>Consumer</strong>: anyone who uses the data and must respect its rules.'),
        'intermediate': '''
<p><strong>Exactly one accountable owner.</strong> Two owners means nobody decides when they disagree. In the lab, loans has owners in corporate and markets. Pick one, normally the business that creates the data, and make the other a consulted party.</p>
<p><strong>The register.</strong> For each dataset: domain, criticality, owner, steward, deputy, last review date. Store it in the catalogue (Unity Catalog owners and tags, or a DataHub ownership aspect), not a spreadsheet. Join it to the HR feed so that leavers raise findings automatically.</p>
<p><strong>Severity.</strong> Severity 1 (no working owner, or a departed steward on critical data) blocks change approvals and access decisions. Severity 2 (no deputy, shared ownership, departed steward on other data) is fixed within a month. Severity 3 (owner outside the domain) is reviewed.</p>''',
        'advanced': '''
<p><strong>Weighted load.</strong> Stewardship is part-time work. Weight datasets by criticality (critical 3, high 2, standard 1) and set a limit per steward. In the lab, ben carries 14 against 12, and two other retail datasets lost their steward when chen left.</p>
<p><strong>Separation of duties.</strong> The owner approves; the steward does the work and checks it. If they are the same person, nobody checks. The lab will not make amara steward the data she owns, so retail has no candidate until a new steward is hired.</p>
<p><strong>Rebalancing.</strong> First reassign datasets whose steward has left, heaviest first. Then move the lightest datasets off overloaded stewards until they are within the limit. Anything left over goes to the domain owner as a staffing decision. Rebalancing cannot appoint owners: that is a decision for the business.</p>''',
        'architect': '''
<p><strong>Ownership drives the platform.</strong> Owners approve access groups, stewards maintain quality rules and definitions, and custodians run pipelines. Map each role to platform permissions: in Unity Catalog the owner of a schema can grant, stewards get MODIFY on metadata and quality tables, and custodians manage jobs. Use groups, never individuals, so that leavers do not break access.</p>
<p><strong>Leaver and mover process.</strong> HR events should trigger a register check. A departed owner on critical data should open a severity-1 ticket the same day, with the deputy acting until a new owner is named.</p>
<p><strong>Product thinking.</strong> In a data-mesh setting the owner is the product owner of a data product, and the register is the product catalogue. The same rules apply: one accountable person, a working team, and a deputy.</p>''',
    },
    'diagrams': [
        {'id': 'roles', 'title': 'Owner, steward, custodian, consumer',
         'caption': 'Accountability sits with one owner; the steward does the work; the custodian runs the platform.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ro-t ro-d" class="dg">
<title id="ro-t">Data roles</title>
<desc id="ro-d">The owner is accountable and approves. The steward maintains definitions, quality and access requests. The custodian runs storage and pipelines. Consumers use data under its rules.</desc>
<rect class="dg-acc" x="240" y="15" width="160" height="45"/><text class="dg-txt" x="255" y="35">owner (one)</text><text class="dg-mut" x="255" y="52">accountable, approves</text>
<rect class="dg-box" x="20" y="120" width="180" height="55"/><text class="dg-txt" x="35" y="142">steward</text><text class="dg-mut" x="35" y="162">definitions, quality</text>
<rect class="dg-box" x="230" y="120" width="180" height="55"/><text class="dg-txt" x="245" y="142">custodian</text><text class="dg-mut" x="245" y="162">storage, pipelines</text>
<rect class="dg-box" x="440" y="120" width="180" height="55"/><text class="dg-txt" x="455" y="142">consumers</text><text class="dg-mut" x="455" y="162">use under the rules</text>
<line class="dg-line" x1="320" y1="60" x2="110" y2="120"/><line class="dg-line" x1="320" y1="60" x2="320" y2="120"/><line class="dg-line" x1="320" y1="60" x2="530" y2="120"/></svg>'''},
        {'id': 'register', 'title': 'Register health from the lab',
         'caption': '14 findings; rebalancing fixes stewards, but owners must be appointed.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rg-t rg-d" class="dg">
<title id="rg-t">Register findings</title>
<desc id="rg-d">Before: 4 severity-1, 9 severity-2, 1 severity-3 findings, ben overloaded at 14. After rebalancing: 3 severity-1 findings remain, all needing owners. After hiring one retail steward, all stewardship work is placed.</desc>
<rect class="dg-warn" x="20" y="30" width="180" height="110"/><rect class="dg-box" x="230" y="30" width="180" height="110"/><rect class="dg-acc" x="440" y="30" width="180" height="110"/>
<g class="dg-txt"><text x="35" y="55">register today</text><text x="245" y="55">rebalanced</text><text x="455" y="55">plus one steward</text></g>
<g class="dg-mut"><text x="35" y="80">sev 1: 4, sev 2: 9</text><text x="35" y="102">ben load 14 / 12</text><text x="35" y="124">2 stewards left</text>
<text x="245" y="80">3 retail items stuck</text><text x="245" y="102">risk fixed (jo)</text><text x="245" y="124">sev 1 left: 3 owners</text>
<text x="455" y="80">0 items unplaced</text><text x="455" y="102">max load 11</text><text x="455" y="124">owners still needed</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check Harbour Bank\'s ownership register, rebalance stewardship within domains and size the gap.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python owners_lab.py</code>. Which severity-1 finding would block a regulatory report?',
            '<strong>Remove</strong> farah as a loans owner. Which findings disappear?',
            '<strong>Lower</strong> <code>MAX_LOAD</code> to 10. How many stewards does the bank need now?',
            '<strong>Mark</strong> goran as having left. What happens to markets?',
            '<strong>Draft</strong> the leaver process that would have caught ivo and chen on their last day.',
        ],
        'code': [
            tested('owners.py: register checks and rebalancing', 'stewardship/owners.py'),
            tested('owners_lab.py', 'stewardship/owners_lab.py', 'stewardship/owners_lab'),
            tested('test_owners.py', 'stewardship/test_owners.py'),
        ],
        'verify': ul('14 findings: 4 severity 1, 9 severity 2, 1 severity 3.', 'ben carries 14 against a limit of 12.', 'Three retail datasets cannot be placed without a new steward.', 'Three severity-1 findings need owners appointed.'),
        'extend': ul('Add a last-review date and flag entries older than a year.', 'Read the register from catalogue tags instead of a list.'),
    },
    'scenarios': [
        {'id': 'sc-leaver', 'title': 'The owner who left', 'industry': 'Banking', 'kind': 'Ownership', 'context': 'Credit risk owner left six months ago.', 'architecture': 'Catalogue with owner field.', 'volume': '1 critical dataset.',
         'problem': 'Access requests piled up unapproved.', 'symptoms': ul('Tickets waiting weeks.', 'Owner field shows a disabled account.'), 'impact': 'Model validation delayed.',
         'investigation': ol('Joined register to HR feed.'), 'root_cause': 'No leaver process for data roles.', 'mitigation': 'Deputy acted as owner.',
         'solution': 'HR leaver events trigger register checks; deputies act until a new owner is named.',
         'steps': ol('Join to HR.', 'Raise severity-1 finding.', 'Appoint owner.'), 'code': snippet('Check', '''owners and not any(employed(o) for o in owners) -> severity 1''', 'text'),
         'alternatives': ul('Quarterly attestation.'), 'tradeoffs': 'Integration effort.', 'validation': 'No orphaned critical data.', 'monitoring': 'Findings by age.',
         'interview': '"Ownership decays unless the register is joined to HR."'},
        {'id': 'sc-shared', 'title': 'Two owners for loans', 'industry': 'Banking', 'kind': 'Accountability', 'context': 'Corporate and markets both claimed loans.', 'architecture': 'Register.', 'volume': '1 dataset.',
         'problem': 'Conflicting quality thresholds.', 'symptoms': ul('Rules changed back and forth.'), 'impact': 'Unstable reports.',
         'investigation': ol('Listed decisions on loans.'), 'root_cause': 'Shared accountability.', 'mitigation': 'Council decided.',
         'solution': 'One accountable owner (corporate, which creates the data); markets consulted.',
         'steps': ol('Find shared owners.', 'Pick creator.', 'Record consulted parties.'), 'code': snippet('Rule', '''len(owners) == 1''', 'text'),
         'alternatives': ul('Split the dataset.'), 'tradeoffs': 'Markets loses a veto.', 'validation': 'Stable rules.', 'monitoring': 'Rule change history.',
         'interview': '"Two owners means nobody decides."'},
        {'id': 'sc-sod', 'title': 'The owner who stewarded herself', 'industry': 'Banking', 'kind': 'Controls', 'context': 'A small team made the owner the steward.', 'architecture': 'Retail domain.', 'volume': '8 datasets.',
         'problem': 'Quality exceptions self-approved.', 'symptoms': ul('No second check.'), 'impact': 'Audit finding.',
         'investigation': ol('Compared owner and steward.'), 'root_cause': 'No separation of duties.', 'mitigation': 'Interim steward from another team.',
         'solution': 'Never assign stewardship to the owner; hire or borrow a steward.',
         'steps': ol('Check owner != steward.', 'Find capacity.', 'Hire.'), 'code': snippet('Rule', '''steward not in owners''', 'text'),
         'alternatives': ul('Peer review from another domain.'), 'tradeoffs': 'Cost of one steward.', 'validation': 'Audit.', 'monitoring': 'Register check.',
         'interview': '"The owner approves; someone else does and checks."'},
    ],
    'questions': [
        Q(1, 'E', 'roles', 'Conceptual', 'What is the difference between a data owner and a data steward?', 'Accountable versus doing.', 'The owner is accountable and approves (access, quality targets, retention); the steward does the day-to-day work for the owner.', 'Roles.', 'RACI.', 'Making IT the owner.', 'Owner accountable, steward does.'),
        Q(2, 'E', 'custodian', 'Multiple choice', 'Who is the custodian of a dataset?', 'Platform.', 'The platform or engineering team that runs storage and pipelines.', 'Roles.', 'Owner.', 'Treating the custodian as owner.', 'Platform team.', '#concepts',
          options=['The platform or engineering team', 'The business owner', 'The steward', 'The auditor'], answer=0),
        Q(3, 'E', 'one', 'Conceptual', 'Why should a dataset have exactly one accountable owner?', 'Decisions.', 'With two owners nobody decides when they disagree; one owner with others consulted keeps decisions clear.', 'Accountability.', 'Committee.', 'Shared ownership.', 'Someone must decide.'),
        Q(4, 'E', 'deputy', 'Conceptual', 'Why does a critical dataset need a deputy owner?', 'Continuity.', 'So decisions continue when the owner is away or leaves.', 'Continuity.', 'Council.', 'Single person dependency.', 'Continuity.'),
        Q(5, 'I', 'weight', 'Scenario', 'A steward looks after 3 critical, 4 high and 2 standard datasets. What is their weighted load against a limit of 12?', 'Weights 3, 2, 1.', '3×3 + 4×2 + 2×1 = 19; well over 12.', 'Capacity.', 'Count datasets.', 'Counting without weights.', '19, overloaded.', '#lab'),
        Q(6, 'I', 'leaver', 'Scenario', 'How should a register catch an owner who has left?', 'HR feed.', 'Join the register to the HR feed; a leaver on critical data raises a severity-1 finding and the deputy acts.', 'Process.', 'Annual attestation.', 'Manual review only.', 'Join to HR.', '#concepts'),
        Q(7, 'I', 'sod', 'Scenario', 'Why will the lab not make amara steward the retail data?', 'Separation of duties.', 'She owns it; the owner approves and the steward does and checks the work. The same person cannot check themselves.', 'Controls.', 'Peer review.', 'Small team shortcuts.', 'Separation of duties.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write a check that returns datasets with no working owner.', 'Employed.', "def orphaned(register, employed):\n    return [r[0] for r in register if not any(employed(o) for o in r[3])]", 'Checks.', 'SQL.', 'Ignoring leavers.', 'Owners filtered by employment.', '#lab',
          output="['savings', 'credit_risk', 'liquidity']"),
        Q(9, 'A', 'rebalance', 'Scenario', 'Rebalancing leaves three retail datasets unplaced. What do you recommend?', 'Capacity.', 'Hire or borrow one retail steward: in the lab, one new steward places all work with a maximum load of 11.', 'Sizing.', 'Raise the limit.', 'Raising the limit until it fits.', 'One more steward.', '#lab'),
        Q(10, 'A', 'owners', 'Scenario', 'After rebalancing, three severity-1 findings remain. Why can rebalancing not fix them?', 'Appointment.', 'They are missing owners; accountability must be appointed by the business, not assigned by an algorithm.', 'Accountability.', 'Default owner.', 'Making the CDO owner of everything.', 'Owners are appointed.', '#lab'),
        Q(11, 'A', 'platform', 'Configuration', 'How do you map roles to Unity Catalog permissions?', 'Groups.', 'Owner group owns the schema and grants access; stewards get rights to maintain metadata and quality tables; custodians manage jobs; consumers get SELECT through groups. Use groups, never individuals.', 'Platform.', 'Lake Formation tags.', 'Granting to individuals.', 'Roles as groups.', '#concepts'),
        Q(12, 'A', 'severity', 'Scenario', 'Which register findings should block change approvals?', 'Severity 1.', 'No working owner, or a departed steward on critical data: nobody can approve the change or check it.', 'Controls.', 'Warn only.', 'Treating all findings alike.', 'Severity 1 blocks.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s ownership register and its automation.', 'System.', 'Catalogue as system of record (owner, steward, deputy, criticality, review date); nightly join to HR; findings by severity into the ticket system; weighted load dashboard; group-based platform permissions.', 'Synthesis.', 'Spreadsheet.', 'Register without automation.', 'Catalogue plus HR join.', '#lab'),
        Q(14, 'X', 'mesh', 'Open-ended', 'How does ownership change in a data mesh?', 'Product.', 'The owner is the data product owner; the register becomes the product catalogue; teams own pipelines too, so owner and custodian roles may sit in one team, but separation of duties still applies to approvals.', 'Context.', 'Central ownership.', 'Losing separation of duties.', 'Product owner.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Where should ownership be recorded on Databricks and AWS?', 'Catalogue.', 'Unity Catalog object owners and tags, or a catalogue such as DataHub with ownership aspects; link to identity provider groups; avoid spreadsheets.', 'Tooling.', 'Wiki pages.', 'Spreadsheet registers.', 'In the catalogue.', '#concepts'),
    ],
    'mistakes': [
        M('Shared ownership', 'Politics.', 'Nobody decides.', 'One owner, others consulted.', 'None.'),
        M('IT as data owner', 'They run it.', 'Business decisions left to engineers.', 'Business owner, IT custodian.', 'Technical metadata.'),
        M('Owner as steward', 'Small team.', 'No second check.', 'Separate the roles.', 'Very small, low-risk data.'),
        M('Register without HR join', 'Easier.', 'Leavers stay as owners.', 'Automate leaver checks.', 'None.')],
    'decision': {'intro': 'Which fix for which finding?', 'rows': [
        ('No owner or owner left', 'Business appoints owner; deputy acts meanwhile', 'Accountability.'),
        ('Steward left or overloaded', 'Rebalance within domain', 'Capacity.'),
        ('No candidate in domain', 'Hire or borrow a steward', 'Separation of duties.'),
        ('Two owners', 'Council picks one', 'Clarity.')]},
    'assessment': {
        'quiz': [
            Z('Find', 'Findings in the lab register?', ['14', '4', '18', '9'], 'Across 18 datasets.'),
            Z('Sev', 'Severity-1 findings before rebalancing?', ['4', '3', '9', '0'], 'Owners and departed stewards.'),
            Z('Load', 'Ben\'s weighted load?', ['14', '12', '8', '11'], 'Limit 12.'),
            Z('Left', 'Severity-1 findings after rebalancing?', ['3', '0', '4', '1'], 'Missing owners.'),
            Z('SoD', 'Why is amara never chosen as retail steward?', ['She owns the data', 'She has left', 'She is overloaded', 'She is in another domain'], 'Separation of duties.'),
            Z('Hire', 'Unplaced items after hiring kai?', ['0', '3', '1', '5'], 'All placed.')],
        'assignment': '<p>Build an ownership register for ten datasets you know, run the checks, weight the stewardship load, and write the leaver and appointment process with severity levels.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: register 3, checks 3, capacity 2, process 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One accountable owner.', 'Steward does the work.', 'Deputy for critical data.', 'Weight load by criticality.', 'Separation of duties.', 'Join the register to HR.'],
        'terms': [('Owner', 'Accountable for a dataset.'), ('Steward', 'Does day-to-day data management.'), ('Custodian', 'Runs the platform.'), ('Deputy', 'Acts when the owner cannot.'), ('Separation of duties', 'Approver and doer are different people.')],
        'configs': [('REGISTER', 'owners.py', 'Datasets and roles'), ('WEIGHT', 'owners.py', 'Criticality weights'), ('MAX_LOAD', 'owners.py', 'Steward limit')],
        'practices': ['Register in the catalogue.', 'Groups, not individuals.', 'Severity levels.', 'Annual review.'],
        'talking': ['Two owners means nobody decides.', 'Ownership decays unless joined to HR.', 'Rebalancing cannot appoint owners.']},
    'references': [
        {'title': 'Databricks: manage privileges and ownership in Unity Catalog', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges', 'version': 'current', 'note': 'Owners.'},
        {'title': 'DataHub: ownership', 'url': 'https://docs.datahub.com/docs/ownership/ownership-types', 'version': 'current', 'note': 'Ownership types.'},
        {'title': 'DAMA International: DAMA-DMBOK', 'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd edition', 'note': 'Roles.'}],
}
