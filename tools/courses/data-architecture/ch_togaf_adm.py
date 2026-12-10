"""Chapter: The TOGAF ADM for enterprise data architecture (Module 6, Enterprise Architecture and TOGAF).

Written from the public description of the TOGAF Standard, 10th Edition, on The Open Group website. The standard's
full text sits behind a free registration and was not reproduced: phase names are used as facts, and every
explanation, diagram, template and example here is original. This is not an accredited TOGAF course.
Lab code: tools/course_code/togaf_gap, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'togaf-adm-enterprise-data-architecture',
    'title': 'The TOGAF ADM for Enterprise Data Architecture',
    'description': 'Use the TOGAF Architecture Development Method to plan and govern an enterprise data platform: '
                   'phases, artefacts, gap analysis and governance.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'The TOGAF Standard, 10th Edition (The Open Group). Lab tested with Python 3.10, standard library '
                'only.',
    'lab_minutes': 75,
    'prerequisites': [
        'Experience of at least one data platform or data warehouse project, as a builder or a lead.',
        'Basic idea of business, data, application and technology architecture (the BDAT domains).',
        'No prior TOGAF knowledge is needed.',
    ],
    'objectives': [
        'Explain what each phase of the Architecture Development Method (ADM) is for, in data platform terms.',
        'Produce the outputs that matter most for a data programme: vision, principles, baseline and target, gap '
        'analysis, roadmap and architecture contract.',
        'Run a gap analysis and derive transition architectures from work-package dependencies.',
        'Tailor the ADM so it supports agile delivery instead of slowing it down.',
        'Recognise when architecture governance has failed, and how to repair it.',
    ],
    'why': '<p>Senior engineers move into architecture roles when they start answering questions that no single '
           'pipeline answers: which platform, in which order, who decides, and how to know the result still matches '
           'the plan two years later. The TOGAF Standard is the most widely used enterprise architecture framework, '
           'and its Architecture Development Method gives those questions a structure that executives, auditors and '
           'delivery teams all recognise. Used well, it is a checklist for not forgetting stakeholders, '
           'dependencies and governance. Used badly, it produces documents nobody reads. This chapter is about the '
           'first outcome.</p>',
    'roles': ['Data Architect', 'Enterprise Data Architect', 'Solution Architect', 'Lead Data Engineer moving into '
              'architecture', 'Data Platform Owner', 'Enterprise Architect'],
    'outcomes': [
        'A phase-by-phase map of the ADM to the decisions and outputs of a data platform programme.',
        'Original templates for architecture principles, a gap matrix and an architecture contract.',
        'A tested script that checks a gap analysis for traceability and computes transition waves.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Enterprise architecture</strong> describes how an organisation's business, data, applications and
technology fit together today, how they should fit in future, and how to get from one to the other.</p>
<p>The <strong>TOGAF Standard</strong>, published by The Open Group, is a framework for doing that work. Its core
is the <strong>Architecture Development Method (ADM)</strong>: a cycle of phases that starts with understanding why
a change is needed and ends with governing it while it is built and changed. The 10th Edition separates the stable
core of the standard (the Fundamental Content) from the TOGAF Series Guides, which give more specific guidance.</p>
<p>The ADM phases are: <strong>Preliminary</strong>; <strong>A</strong> Architecture Vision; <strong>B</strong>
Business Architecture; <strong>C</strong> Information Systems Architectures (data and application);
<strong>D</strong> Technology Architecture; <strong>E</strong> Opportunities and Solutions; <strong>F</strong>
Migration Planning; <strong>G</strong> Implementation Governance; <strong>H</strong> Architecture Change
Management; and <strong>Requirements Management</strong>, which runs at the centre of the cycle and connects all
of them.</p>''',
        'intermediate': '''
<p>For a data platform programme, the phases translate into concrete questions:</p>
<ul>
<li><strong>Preliminary:</strong> who is the architecture function, which principles apply (for example
"data is owned by a named business domain"), and how will the ADM itself be tailored?</li>
<li><strong>A, Architecture Vision:</strong> what business outcome justifies the change, which stakeholders
matter, and what is in scope? The output is a short vision and a Statement of Architecture Work that sponsors
approve.</li>
<li><strong>B, Business:</strong> which capabilities and processes depend on data (regulatory reporting, fraud
detection, customer servicing) and which are changing?</li>
<li><strong>C, Data and Application:</strong> the data domains, key entities, ownership, lifecycle, quality
requirements and integration patterns, and the applications that create and use the data.</li>
<li><strong>D, Technology:</strong> storage, compute, streaming, catalogue and security platforms.</li>
<li><strong>E and F:</strong> group the gaps into work packages, decide build or buy, and sequence them into
transition architectures and a roadmap.</li>
<li><strong>G:</strong> make sure what is built conforms, through architecture contracts and compliance reviews.</li>
<li><strong>H:</strong> decide whether a later change (a new regulation, a new cloud service) is a small update or
needs a new cycle.</li>
</ul>
<p>In phases B, C and D you describe a <strong>baseline</strong> (today) and a <strong>target</strong>, then do a
<strong>gap analysis</strong>: for each building block, is it retained, changed, new or eliminated?</p>''',
        'advanced': '''
<p>The ADM is iterative at several levels. You can cycle through the whole method for an enterprise strategy,
and through parts of it (for example B to D) for a single capability. Iteration is a design decision made in the
Preliminary phase and Phase A, not a sign the method is being misused.</p>
<p>Key structures for data work:</p>
<ul>
<li><strong>Architecture Building Blocks (ABBs)</strong> describe a required capability ("change data capture"),
<strong>Solution Building Blocks (SBBs)</strong> the product or component that delivers it. Keeping them apart is
what makes vendor decisions reviewable: the requirement outlives the product.</li>
<li><strong>Requirements Management</strong> keeps every requirement traceable from driver to work package to
delivered component; a gap with no work package, or a work package with no driver, is a finding.</li>
<li><strong>Transition architectures</strong> are stable intermediate states. In a data migration each must be
operable: reports still run, controls still work, and nothing depends on a component that is not yet live.</li>
<li><strong>Architecture governance</strong> uses an Architecture Board, compliance reviews, architecture
contracts (what a delivery team agrees to build, and how conformance will be checked) and dispensations (a
time-limited, recorded exception).</li>
<li>The <strong>Architecture Repository</strong> holds the landscape, standards, reference models and governance
log, so decisions survive staff changes.</li>
</ul>''',
        'architect': '''
<p>The value of the ADM for a data architect is not the sequence of phases but the discipline of three
connections that programmes often lose:</p>
<ol>
<li><strong>Driver to design.</strong> Every target choice (a lakehouse, CDC, a catalogue) should trace to a
business driver and a requirement. When the budget is cut, traceability tells you what can be dropped and what
cannot.</li>
<li><strong>Design to delivery.</strong> Architecture contracts and compliance reviews keep the built system close
to the agreed design. Without them, the target architecture becomes a picture of what was intended.</li>
<li><strong>Delivery to change.</strong> Phase H turns the architecture into a living asset: a new regulation, a new
AI use case or a cloud service retirement triggers a recorded decision, not an unplanned project.</li>
</ol>
<p>Tailoring is the architect's main skill. In an agile organisation, the ADM runs at two speeds: a light
enterprise cycle that sets principles, target state and guardrails, and many short solution-level iterations
inside them. Architecture decision records, reviewed by a board that meets often and decides quickly, replace large
documents. The Open Group describes the 10th Edition as covering a broad range of use cases, including agile
enterprises and digital transformation, and publishes Series Guides on specific topics; read them as options, not
as obligations.</p>
<p>Know the limits too. TOGAF tells you what to consider, not what to choose: it has no opinion on lakehouse
versus warehouse. Pair it with DAMA-DMBOK for data management functions and with ArchiMate if you need a modelling
notation.</p>''',
    },
    'diagrams': [
        {
            'id': 'adm-cycle',
            'title': 'The ADM phases, with the questions a data programme asks in each',
            'caption': 'An original drawing of the ADM phase order. Requirements Management sits in the centre because '
                       'every phase reads and updates requirements.',
            'svg': '''<svg viewBox="0 0 640 380" role="img" aria-labelledby="adm-t adm-d" class="dg">
<title id="adm-t">ADM phases in a cycle around Requirements Management</title>
<desc id="adm-d">Preliminary at the top, then phases A to H arranged clockwise: A vision, B business, C data and application, D technology, E opportunities and solutions, F migration planning, G implementation governance, H change management. Requirements Management is in the centre.</desc>
<defs><marker id="adm-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<circle class="dg-ring" cx="320" cy="200" r="140"/>
<rect class="dg-acc" x="240" y="162" width="160" height="76" rx="10"/>
<text class="dg-txt" x="320" y="194" text-anchor="middle">Requirements</text><text class="dg-txt" x="320" y="214" text-anchor="middle">Management</text>
<rect class="dg-box" x="250" y="4" width="140" height="34" rx="6"/><text class="dg-txt" x="320" y="26" text-anchor="middle">Preliminary</text>
<g class="dg-box">
<rect x="404" y="58" width="150" height="40" rx="6"/><rect x="470" y="150" width="160" height="40" rx="6"/>
<rect x="470" y="226" width="160" height="40" rx="6"/><rect x="440" y="298" width="150" height="40" rx="6"/>
<rect x="245" y="338" width="150" height="40" rx="6"/><rect x="50" y="298" width="150" height="40" rx="6"/>
<rect x="10" y="226" width="160" height="40" rx="6"/><rect x="10" y="150" width="160" height="40" rx="6"/>
</g>
<text class="dg-txt" x="479" y="76" text-anchor="middle">A Vision</text><text class="dg-mut" x="479" y="92" text-anchor="middle">why, who, scope</text>
<text class="dg-txt" x="550" y="168" text-anchor="middle">B Business</text><text class="dg-mut" x="550" y="184" text-anchor="middle">capabilities using data</text>
<text class="dg-txt" x="550" y="244" text-anchor="middle">C Data, Application</text><text class="dg-mut" x="550" y="260" text-anchor="middle">domains, owners, flows</text>
<text class="dg-txt" x="515" y="316" text-anchor="middle">D Technology</text><text class="dg-mut" x="515" y="332" text-anchor="middle">platforms</text>
<text class="dg-txt" x="320" y="356" text-anchor="middle">E Opportunities</text><text class="dg-mut" x="320" y="372" text-anchor="middle">work packages</text>
<text class="dg-txt" x="125" y="316" text-anchor="middle">F Migration</text><text class="dg-mut" x="125" y="332" text-anchor="middle">transitions, roadmap</text>
<text class="dg-txt" x="90" y="244" text-anchor="middle">G Governance</text><text class="dg-mut" x="90" y="260" text-anchor="middle">contracts, compliance</text>
<text class="dg-txt" x="90" y="168" text-anchor="middle">H Change</text><text class="dg-mut" x="90" y="184" text-anchor="middle">new cycle or update?</text>
<g class="dg-line" marker-end="url(#adm-ar)">
<line x1="390" y1="30" x2="430" y2="56"/><line x1="530" y1="98" x2="545" y2="148"/><line x1="550" y1="190" x2="550" y2="224"/>
<line x1="550" y1="266" x2="535" y2="296"/><line x1="460" y1="338" x2="397" y2="356"/><line x1="245" y1="356" x2="180" y2="339"/>
<line x1="100" y1="298" x2="90" y2="268"/><line x1="90" y1="226" x2="90" y2="192"/><line x1="120" y1="150" x2="250" y2="34"/>
</g>
</svg>''',
        },
        {
            'id': 'gap-to-transitions',
            'title': 'From gap analysis to transition architectures',
            'caption': 'The lab\'s output: work packages close gaps and are sequenced by dependency into five transition '
                       'states. Each transition must be operable on its own.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="gap-t gap-d" class="dg">
<title id="gap-t">Work packages grouped into transition architectures</title>
<desc id="gap-d">Transition 1: lakehouse storage (WP1) and managed SFTP (WP7). Transition 2: catalogue (WP2), batch ingestion (WP3), CDC (WP4). Transition 3: data quality (WP5). Transition 4: regulatory reporting (WP6). Transition 5: decommission the warehouse appliance (WP8).</desc>
<defs><marker id="gap-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<g class="dg-mut"><text x="62" y="18" text-anchor="middle">Transition 1</text><text x="190" y="18" text-anchor="middle">Transition 2</text>
<text x="318" y="18" text-anchor="middle">Transition 3</text><text x="446" y="18" text-anchor="middle">Transition 4</text><text x="574" y="18" text-anchor="middle">Transition 5</text></g>
<rect class="dg-box" x="8" y="30" width="108" height="44" rx="6"/><text class="dg-txt" x="62" y="50" text-anchor="middle">WP1</text><text class="dg-mut" x="62" y="66" text-anchor="middle">lakehouse</text>
<rect class="dg-warn" x="8" y="150" width="108" height="44" rx="6"/><text class="dg-txt" x="62" y="170" text-anchor="middle">WP7</text><text class="dg-mut" x="62" y="186" text-anchor="middle">SFTP, no driver</text>
<rect class="dg-box" x="136" y="30" width="108" height="44" rx="6"/><text class="dg-txt" x="190" y="50" text-anchor="middle">WP2</text><text class="dg-mut" x="190" y="66" text-anchor="middle">catalogue</text>
<rect class="dg-box" x="136" y="90" width="108" height="44" rx="6"/><text class="dg-txt" x="190" y="110" text-anchor="middle">WP3</text><text class="dg-mut" x="190" y="126" text-anchor="middle">ingestion</text>
<rect class="dg-box" x="136" y="150" width="108" height="44" rx="6"/><text class="dg-txt" x="190" y="170" text-anchor="middle">WP4</text><text class="dg-mut" x="190" y="186" text-anchor="middle">CDC</text>
<rect class="dg-box" x="264" y="90" width="108" height="44" rx="6"/><text class="dg-txt" x="318" y="110" text-anchor="middle">WP5</text><text class="dg-mut" x="318" y="126" text-anchor="middle">data quality</text>
<rect class="dg-box" x="392" y="60" width="108" height="44" rx="6"/><text class="dg-txt" x="446" y="80" text-anchor="middle">WP6</text><text class="dg-mut" x="446" y="96" text-anchor="middle">reg. reporting</text>
<rect class="dg-acc" x="520" y="60" width="112" height="44" rx="6"/><text class="dg-txt" x="576" y="80" text-anchor="middle">WP8</text><text class="dg-mut" x="576" y="96" text-anchor="middle">decommission</text>
<g class="dg-line" marker-end="url(#gap-ar)">
<line x1="116" y1="52" x2="134" y2="52"/><line x1="116" y1="56" x2="134" y2="108"/><line x1="116" y1="60" x2="134" y2="166"/>
<line x1="244" y1="112" x2="262" y2="112"/><line x1="244" y1="52" x2="390" y2="76"/><line x1="244" y1="108" x2="390" y2="84"/>
<line x1="372" y1="108" x2="390" y2="92"/><line x1="500" y1="82" x2="518" y2="82"/>
</g>
</svg>''',
        },
        {
            'id': 'governance-flow',
            'title': 'Architecture governance for a delivery team',
            'caption': 'A lightweight compliance loop: the contract sets what must hold, reviews check it, and a '
                       'dispensation is a recorded, time-limited exception rather than a silent deviation.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="gov-t gov-d" class="dg">
<title id="gov-t">Governance loop from architecture contract to compliance review</title>
<desc id="gov-d">The delivery team signs an architecture contract, builds, and passes a compliance review. If it does not conform, the Architecture Board either requires a fix or grants a time-limited dispensation that is logged in the architecture repository.</desc>
<defs><marker id="gov-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<rect class="dg-box" x="8" y="60" width="120" height="44" rx="6"/><text class="dg-txt" x="68" y="86" text-anchor="middle">Contract</text>
<rect class="dg-box" x="160" y="60" width="120" height="44" rx="6"/><text class="dg-txt" x="220" y="86" text-anchor="middle">Build</text>
<rect class="dg-box" x="312" y="60" width="140" height="44" rx="6"/><text class="dg-txt" x="382" y="86" text-anchor="middle">Compliance review</text>
<rect class="dg-acc" x="490" y="8" width="140" height="44" rx="6"/><text class="dg-txt" x="560" y="34" text-anchor="middle">Conforms: release</text>
<rect class="dg-warn" x="490" y="112" width="140" height="44" rx="6"/><text class="dg-txt" x="560" y="132" text-anchor="middle">Board: fix or</text><text class="dg-txt" x="560" y="148" text-anchor="middle">dispensation</text>
<g class="dg-line" marker-end="url(#gov-ar)">
<line x1="128" y1="82" x2="158" y2="82"/><line x1="280" y1="82" x2="310" y2="82"/><line x1="452" y1="76" x2="488" y2="36"/><line x1="452" y1="90" x2="488" y2="128"/>
<path d="M490 150 C 300 175, 230 150, 220 106" fill="none"/>
</g>
<text class="dg-mut" x="300" y="164" text-anchor="middle">fix and re-review</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run a gap analysis on a synthetic bank\'s data platform, find its traceability problems, and derive '
                'transition architectures from work-package dependencies.',
        'setup': '<p>Python 3.9 or later, standard library only. Save <code>architecture.json</code> and '
                 '<code>gap_analysis.py</code> in one folder. The bank, its drivers and its systems are invented for '
                 'the lab. The same method works in a spreadsheet or an architecture tool; a script makes the rules '
                 'explicit and repeatable.</p>',
        'steps': [
            '<strong>Read the input.</strong> <code>baseline</code> and <code>target</code> list building blocks '
            'with an architecture building block (the capability) and a solution building block (the product). '
            '<code>work_packages</code> say which gaps they close, which drivers justify them and what they depend on.',
            '<strong>Run the gap matrix.</strong> Same block and same solution: retained. Same block, different '
            'solution: changed. Target only: new. Baseline only: eliminated.',
            '<strong>Check traceability.</strong> Every gap must be closed by a work package, and every work package '
            'must trace to a business driver.',
            '<strong>Plan transitions.</strong> Group work packages into waves where each starts only after its '
            'dependencies (Kahn\'s algorithm, level by level). A cycle is an error in the plan.',
            '<strong>Fix the findings</strong> (see "Verify") and re-run.',
        ],
        'code': [
            {'title': 'architecture.json: synthetic baseline, target and work packages', 'lang': 'json',
             'status': 'tested', 'file': 'togaf_gap/architecture.json'},
            {'title': 'gap_analysis.py: gap matrix, traceability and transition waves', 'lang': 'python',
             'status': 'tested', 'file': 'togaf_gap/gap_analysis.py', 'output': 'togaf_gap/gap_analysis'},
            {'title': 'test_gap.py: unit tests for the three rules', 'lang': 'python', 'status': 'tested',
             'file': 'togaf_gap/test_gap.py'},
        ],
        'verify': '''<ul>
<li>The matrix shows 2 retained, 3 changed, 4 new and 1 eliminated block.</li>
<li><strong>Finding 1:</strong> WP7 (replace FTP) has no business driver. It may still be right (an outdated file
transfer protocol is a security risk), but then the driver is missing from the vision: add one, for example
"partner data exchange must meet the bank's encryption standard", rather than deleting the work package.</li>
<li><strong>Finding 2</strong>, which the script does not flag: <code>ftp</code> and <code>sftp</code> are the same
architecture building block (partner file exchange) with different IDs, so they appear as one eliminated and one new
block instead of one changed block. Consistent building block IDs across baseline and target are part of a good
repository.</li>
<li>The plan has five transitions, and the appliance is decommissioned only after regulatory reporting is rebuilt.</li>
</ul>''',
        'extend': '''<ul>
<li>Give <code>ftp</code> and <code>sftp</code> one ID and add a security driver; re-run and confirm the matrix and
traceability change as expected.</li>
<li>Add a check that each transition is operable: no retained or changed block in a transition may depend on a block
that is introduced later.</li>
<li>Add a <code>cost</code> to each work package and print cost per transition for the roadmap discussion.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-tool-first',
            'title': 'A data platform programme that started in Phase D',
            'industry': 'Banking',
            'kind': 'Architecture failure and recovery',
            'context': 'A mid-sized bank approved a budget to "move to the cloud lakehouse" before its warehouse '
                       'appliance support contract ended. The platform team started building immediately.',
            'architecture': 'On-premises warehouse appliance, nightly ETL, and regulatory reports built in '
                            'spreadsheets from warehouse extracts. Target: a cloud lakehouse chosen by the platform team.',
            'volume': 'About 40 source systems, 2,500 ETL jobs and 120 regulatory and management reports.',
            'problem': 'Eighteen months in, the lakehouse is running but the risk and finance teams refuse to move '
                       'their reports, and the appliance contract has been extended at extra cost.',
            'symptoms': '<ul><li>No agreed list of what must move, by when, or in which order.</li><li>Report owners '
                        'were not involved until migration started.</li><li>Auditors ask how a regulatory figure from '
                        'two years ago can be reproduced on the new platform; nobody can answer.</li></ul>',
            'impact': 'Double running costs; regulatory reproducibility (a real requirement) unresolved; loss of '
                      'sponsor confidence.',
            'investigation': '<ol><li>List the decisions made and where they came from: almost all are technology '
                             'decisions (Phase D) without a recorded vision, business requirements or principles.</li>'
                             '<li>Interview report owners: their requirements (reproducibility, lineage, sign-off '
                             'controls) were never captured.</li><li>Compare the baseline with the target: no gap '
                             'analysis exists, so no one knows which capabilities the target lacks.</li></ol>',
            'root_cause': 'The programme skipped the Preliminary phase and Phases A to C: no stakeholder map, no '
                          'principles, no business or data requirements, so the target technology was never checked '
                          'against what the business needed.',
            'mitigation': 'Pause new migrations. Run a short, time-boxed Phase A: confirm drivers with the sponsor, '
                          'map stakeholders, and agree scope for the next release.',
            'solution': 'Re-run the ADM in a tailored, iterative form: principles and vision (weeks, not months), a '
                        'Phase B/C pass focused on regulatory reporting, a gap analysis against the built platform, and '
                        'a roadmap where decommissioning comes last.',
            'steps': '<ol><li>Agree five data architecture principles with the sponsor and the risk function.</li><li>'
                     'Capture requirements for regulatory reporting: reproducibility, lineage, controls.</li><li>Run a '
                     'gap analysis: baseline, current lakehouse, target.</li><li>Define work packages and transitions; '
                     'each transition must keep reporting operable.</li><li>Set up an Architecture Board that meets '
                     'every two weeks with delegated decision rights.</li></ol>',
            'code': {'lang': 'markdown', 'status': 'illustrative', 'title': 'Architecture principle template (original)',
                     'src': '''## Principle: Regulatory figures are reproducible
Statement: Any regulatory figure can be recomputed, as reported, for 7 years.
Rationale: Driver D1. Auditors and regulators request historical recomputation.
Implications:
- Source data and reference data are versioned (time travel or snapshots), retained 7 years.
- Report logic is version-controlled and deployed through pipelines, never edited in place.
- Lineage from report cell to source table is captured automatically.
Owner: Head of Regulatory Reporting   Approved: Architecture Board, <date>
Exceptions: by dispensation only, time-limited, logged.'''},
            'alternatives': '<ul><li>Continue tool-first and fix gaps report by report: faster at first, but every '
                            'report becomes a negotiation.</li><li>Full, document-heavy ADM cycle: thorough, but too slow '
                            'for a programme already in delivery.</li></ul>',
            'tradeoffs': 'Pausing migrations costs weeks and some credibility; continuing without requirements risks '
                         'a platform the business never adopts and a permanent second system.',
            'validation': 'Report owners sign off requirements; each transition is tested with the reports that move '
                          'in it, including reproduction of a past figure.',
            'monitoring': 'Roadmap progress per transition; count of reports migrated and signed off; open '
                          'dispensations and their expiry dates.',
            'interview': '"The programme began with a technology decision and skipped vision, stakeholders and '
                         'requirements, so the business would not adopt the platform. I ran a short, tailored ADM '
                         'cycle: principles with the sponsor and risk function, regulatory requirements, a gap analysis '
                         'against what was built, and a roadmap that kept reporting operable at every transition, with '
                         'decommissioning last."',
        },
        {
            'id': 'sc-merger-customer',
            'title': 'Two customer definitions after an insurance merger',
            'industry': 'Insurance',
            'kind': 'Architecture design',
            'context': 'Two insurers merge. The combined group must report solvency figures and customer counts as one '
                       'entity within a regulator-agreed timeline.',
            'architecture': 'Company A: policy administration with a customer MDM hub. Company B: customer defined per '
                            'policy, no master data. Two warehouses, two BI tools.',
            'volume': 'Around 9 million policies; an unknown overlap of customers between the two companies.',
            'problem': 'The first combined customer count differs by millions depending on which definition is used, '
                       'and both companies\' teams defend their own.',
            'symptoms': '<ul><li>Board packs show different customer figures from different teams.</li><li>Data '
                        'engineers are asked to "just merge the tables".</li></ul>',
            'impact': 'Regulatory and board reporting at risk; a premature technical merge could create errors that '
                      'are expensive to undo.',
            'investigation': '<ol><li>Phase B: identify the business capabilities that use "customer" (underwriting, '
                             'claims, regulatory reporting, marketing).</li><li>Phase C: model the customer entity in '
                             'both companies; find that B\'s "customer" is a policyholder per policy.</li><li>Identify '
                             'the decision owner: no one owns the group-level definition.</li></ol>',
            'root_cause': 'A business definition and its ownership were missing; it was being treated as a data '
                          'integration task.',
            'mitigation': 'Report both figures with explicit definitions until a group definition is agreed.',
            'solution': 'Agree a group-level definition and owner through governance; extend Company A\'s MDM hub as the '
                        'group master after a gap analysis; migrate Company B\'s policyholders through matching rules '
                        'with stewardship review.',
            'steps': '<ol><li>Name a data owner for "customer" at group level.</li><li>Agree the definition and '
                     'matching rules in the Architecture Board.</li><li>Gap analysis: MDM capabilities needed by B.</li>'
                     '<li>Transition 1: matched view for reporting only; Transition 2: operational use.</li></ol>',
            'code': {'lang': 'yaml', 'status': 'illustrative', 'title': 'Business glossary entry (original template)',
                     'src': '''term: Customer (group)
definition: A person or organisation holding at least one in-force policy with any group company.
owner: Group Chief Data Officer
steward: Customer data steward, group operations
identification: Matched across companies on national ID, else name + date of birth + postcode (reviewed)
excludes: lapsed policyholders older than 24 months; brokers
used_by: [regulatory_reporting, underwriting, claims, marketing]
status: approved
approved_by: Architecture Board
review_date: 2027-06-30'''},
            'alternatives': '<ul><li>Keep two definitions permanently: simple, but the group never has one customer '
                            'view.</li><li>Build a new MDM: clean, but slower and riskier than extending one that works.'
                            '</li></ul>',
            'tradeoffs': 'Extending Company A\'s hub is faster but may embed A\'s assumptions; a reporting-only '
                         'transition reduces risk but delays operational benefits.',
            'validation': 'Steward review of a sample of matches; reconciliation of totals against each company\'s '
                          'figures with every difference explained.',
            'monitoring': 'Match rates and steward backlog; changes to the definition go through Phase H.',
            'interview': '"This was a missing business definition and owner, not an integration problem. We used '
                         'Phases B and C to show where \'customer\' meant different things, agreed a group definition '
                         'and owner through governance, then extended the existing MDM hub in transitions, reporting '
                         'first."',
        },
        {
            'id': 'sc-shadow-pipelines',
            'title': 'Shadow AI pipelines copy patient data around the governance process',
            'industry': 'Healthcare',
            'kind': 'Governance failure',
            'context': 'A hospital group\'s data platform has an approved target architecture and an Architecture Board. '
                       'Clinical teams start AI pilots under time pressure.',
            'architecture': 'Governed lakehouse with role-based access and audit; pilots build their own extracts to '
                            'notebooks and an external vector store.',
            'volume': 'Several pilot teams; extracts containing identifiable patient data.',
            'problem': 'An audit finds identifiable patient data in a store outside the approved architecture, '
                       'without an agreed legal basis or retention rule.',
            'symptoms': '<ul><li>Board reviews are monthly and take weeks to schedule, so teams avoid them.</li><li>No '
                        'record of what pilots exist or what data they use.</li></ul>',
            'impact': 'Privacy and regulatory exposure; pilots are suspended; trust in the data team falls.',
            'investigation': '<ol><li>Inventory pilots and their data flows.</li><li>Compare them with the target '
                             'architecture and principles.</li><li>Ask teams why they bypassed governance: the process '
                             'was too slow for a pilot.</li></ol>',
            'root_cause': 'Governance designed for large projects had no fast path for small, time-boxed work, so '
                          'teams routed around it; there were no architecture contracts for pilots.',
            'mitigation': 'Suspend extracts, move data into the governed platform, and confirm deletion of copies.',
            'solution': 'Add a fast governance path: a one-page pilot contract, a paved-road environment with approved '
                        'AI services and de-identified data by default, weekly board slots, and time-limited '
                        'dispensations logged in the repository.',
            'steps': '<ol><li>Publish the pilot contract template.</li><li>Provide the paved-road environment.</li><li>'
                     'Weekly 30-minute board slot with delegated decisions.</li><li>Quarterly review of dispensations.'
                     '</li></ol>',
            'code': {'lang': 'markdown', 'status': 'illustrative', 'title': 'Pilot architecture contract (original template)',
                     'src': '''# Architecture contract: <pilot name>
Purpose and business owner:
Data used: <datasets> | Identifiable? yes/no | Legal basis: <ref>
Environment: paved-road AI workspace (no exports) | Exceptions requested: none / <dispensation id>
Conformance checks: access via platform roles; no copies outside the workspace; retention <n> days
Review date: <date>   Ends: <date> (pilot is deleted or promoted through the full review)
Signed: delivery lead, data owner, architecture board delegate'''},
            'alternatives': '<ul><li>Ban pilots until full review: safe on paper, but drives more shadow work.</li><li>'
                            'Allow anything in a sandbox: fast, but repeats the incident.</li></ul>',
            'tradeoffs': 'A fast path accepts some risk in exchange for visibility; the paved road costs platform '
                         'effort but makes the safe route the easy one.',
            'validation': 'Audit sample of pilots against their contracts; check no identifiable data leaves the '
                          'workspace.',
            'monitoring': 'Number of pilots by status; open dispensations; egress alerts from the workspace.',
            'interview': '"Governance failed because it was too slow for pilots, so people went around it. We kept the '
                         'principles but added a fast path: a one-page contract, a governed paved-road environment, '
                         'weekly decisions and logged, expiring dispensations. Compliance became the easy route."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['adm', 'phases'], 'format': 'Conceptual',
         'q': 'List the ADM phases in order and say in one line what each produces for a data programme.',
         'hint': 'Preliminary, then A to H, with one phase in the centre.',
         'solution': 'Preliminary (principles, tailoring, governance); A Vision (scope, stakeholders, approved '
                     'Statement of Architecture Work); B Business (capabilities and processes that use data); C '
                     'Information Systems (data domains, ownership, flows; applications); D Technology (platforms); '
                     'E Opportunities and Solutions (work packages, build or buy); F Migration Planning (transitions, '
                     'roadmap); G Implementation Governance (contracts, compliance); H Architecture Change Management '
                     '(handle change); Requirements Management throughout.',
         'why': 'Knowing what each phase decides lets you tailor the method instead of following it blindly.',
         'alternatives': 'Some organisations merge E and F into one planning step.',
         'mistakes': 'Treating Requirements Management as a final phase.',
         'interview': 'I describe the ADM by the decisions each phase makes, not by its deliverables.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['adm', 'data'], 'format': 'Multiple choice',
         'q': 'In which ADM phase is data architecture primarily developed?',
         'options': ['Phase A', 'Phase B', 'Phase C', 'Phase D'], 'answer': 2,
         'hint': 'Information Systems Architectures.',
         'solution': 'Phase C, Information Systems Architectures, covers data and application architecture.',
         'why': 'Data architecture sits between business needs (B) and technology (D).',
         'alternatives': 'Data concerns also appear in A (vision) and D (data platforms).',
         'mistakes': 'Placing data platforms entirely in Phase D.',
         'interview': 'Data architecture is Phase C, fed by B and constraining D.',
         'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['building-blocks'], 'format': 'Conceptual',
         'q': 'What is the difference between an Architecture Building Block and a Solution Building Block? Give a '
              'data example.',
         'hint': 'Capability versus product.',
         'solution': 'An ABB describes a required capability and its characteristics, for example "change data '
                     'capture with ordering guarantees". An SBB is the component that delivers it, for example a '
                     'specific CDC product or service.',
         'why': 'Separating them keeps requirements stable when products change and makes vendor choices reviewable.',
         'alternatives': 'Some teams call these logical and physical components.',
         'mistakes': 'Writing product names into requirements.',
         'interview': 'ABBs say what is needed, SBBs what we bought or built; the first outlives the second.',
         'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['governance'], 'format': 'Multiple choice',
         'q': 'What is an architecture dispensation?',
         'options': ['A budget approval', 'A recorded, time-limited exception to the architecture',
                     'A decommissioning plan', 'A vendor contract'], 'answer': 1,
         'hint': 'Governance needs a legitimate way to say "not now".',
         'solution': 'A recorded, time-limited exception granted when a solution cannot conform yet.',
         'why': 'It makes deviation visible and temporary instead of silent and permanent.',
         'alternatives': 'Risk acceptance in a risk register is a related mechanism.',
         'mistakes': 'Dispensations with no expiry date.',
         'interview': 'A dispensation is a governed exception with an owner and an end date.',
         'related': ['#scenarios']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['gap-analysis'], 'format': 'Scenario',
         'q': 'The baseline uses an on-premises warehouse for analytical storage; the target uses a lakehouse. In '
              'a gap analysis, is this new, changed or eliminated? What follows from the answer?',
         'hint': 'Is the capability changing, or only the solution?',
         'solution': 'Changed: the capability (analytical storage) stays, the solution changes. It needs a work '
                     'package for the new solution and a migration and decommissioning plan for the old one, with '
                     'the transition in which the capability is served by both.',
         'why': 'Classifying correctly drives the work packages and the parallel-running period.',
         'alternatives': 'If the target split storage into two capabilities, it would be changed plus new.',
         'mistakes': 'Recording it as new plus eliminated, losing the migration dependency.',
         'interview': 'Same capability, new solution: changed, which means migration and parallel run.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['stakeholders'], 'format': 'Open-ended',
         'q': 'Which stakeholders would you engage in Phase A for a regulatory reporting data platform, and what does '
              'each need from the architecture?',
         'hint': 'Think sponsor, users, controllers, builders and runners.',
         'solution': 'Sponsor (outcome, cost, timeline); regulatory reporting owners (reproducibility, controls, '
                     'deadlines); risk and compliance (policy conformance); internal audit (evidence and lineage); '
                     'data owners of source domains (definitions, quality); platform and security teams '
                     '(operability, access); finance (budget).',
         'why': 'Missing a stakeholder in A becomes a blocker in G.',
         'alternatives': 'A power and interest grid to decide engagement depth.',
         'mistakes': 'Engaging only IT stakeholders.',
         'interview': 'I map stakeholders by concern and engage auditors and report owners from the start.',
         'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['transitions'], 'format': 'Conceptual',
         'q': 'What makes a transition architecture valid in a data migration?',
         'hint': 'Could the organisation stop the programme at that point?',
         'solution': 'It is operable on its own: all reports and controls in scope work, data is consistent, no '
                     'component depends on something introduced later, and operations can support it.',
         'why': 'Programmes pause or lose funding; every transition may become the long-term state.',
         'alternatives': 'Feature flags and dual running reduce risk within a transition.',
         'mistakes': 'Transitions defined by project phases rather than stable states.',
         'interview': 'Each transition must be a state we could live with if the programme stopped there.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['traceability', 'python'], 'format': 'Coding',
         'q': 'Using the lab\'s data structure, write the check that lists work packages with no business driver.',
         'hint': 'Each work package has a drivers list.',
         'solution': 'for wid, wp in sorted(ARCH["work_packages"].items()):\n    if not wp["drivers"]:\n        print(f"{wid} \'{wp[\'name\']}\' traces to no business driver")',
         'output': "WP7 'Replace FTP with managed SFTP' traces to no business driver",
         'why': 'Work without a driver is either missing from the vision or should not be done.',
         'alternatives': 'Enforce it in the repository tool as a mandatory field.',
         'mistakes': 'Deleting the work package instead of checking whether a driver is missing.',
         'interview': 'I check traceability both ways: gaps to work and work to drivers.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['agile', 'tailoring'], 'format': 'Architecture design',
         'q': 'How would you tailor the ADM for a company that delivers in two-week sprints and deploys daily?',
         'hint': 'Two speeds: enterprise and solution.',
         'solution': 'A light enterprise cycle sets principles, target state, guardrails and a roadmap, revisited '
                     'quarterly. Solution-level work runs in sprints within those guardrails, recording decisions as '
                     'architecture decision records. The board meets weekly with delegated decision rights; '
                     'compliance is checked automatically where possible (policy as code), with human review for '
                     'material deviations.',
         'why': 'Governance has to work at the speed of delivery or it is bypassed.',
         'alternatives': 'Architects embedded in teams instead of a central board for low-risk decisions.',
         'mistakes': 'Requiring full phase documents before each sprint.',
         'interview': 'I tailor to two speeds: stable guardrails at enterprise level, fast recorded decisions in '
                      'teams.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['phase-h', 'change'], 'format': 'Scenario',
         'q': 'A new regulation requires 10-year retention instead of 7 for some reports. How does Phase H handle it?',
         'hint': 'Is this a small update or a new cycle?',
         'solution': 'Assess impact through Requirements Management: which principles, data stores, costs and '
                     'transitions change. If it changes only retention settings and cost, it is a change to the '
                     'existing architecture recorded in the repository; if it changes the target (for example a new '
                     'archive tier), it triggers a scoped ADM iteration.',
         'why': 'Phase H makes the scale of a change an explicit decision.',
         'alternatives': 'Handle it as a project change request only: loses the architecture record.',
         'mistakes': 'Changing retention in one pipeline without updating the principle.',
         'interview': 'I classify the change by impact on the target and update requirements and principles first.',
         'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['governance', 'contracts'], 'format': 'Debugging',
         'q': 'Compliance reviews pass, yet the built platform diverges from the target. What is likely wrong?',
         'hint': 'What exactly is reviewed, and when?',
         'solution': 'Reviews may check documents rather than the running system, happen once at go-live, or '
                     'review against criteria not taken from the architecture contract. Fix: contracts with '
                     'measurable conformance criteria, reviews at defined checkpoints, automated checks against '
                     'deployed configuration.',
         'why': 'Governance must check what is built, not what is described.',
         'alternatives': 'Continuous conformance dashboards.',
         'mistakes': 'Reviewing slide decks.',
         'interview': 'I make conformance measurable in the contract and check the deployed system.',
         'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['frameworks'], 'format': 'Technology selection',
         'q': 'When would you use DAMA-DMBOK alongside TOGAF for a data programme?',
         'hint': 'TOGAF is a method; what does DAMA describe?',
         'solution': 'TOGAF gives the method and governance for architecture change; DAMA-DMBOK describes data '
                     'management functions (governance, quality, metadata, master data, security and others). Use '
                     'DAMA to check that Phase C and the target cover all data management capabilities.',
         'why': 'They answer different questions: how to change versus what data management needs.',
         'alternatives': 'ArchiMate for notation, Zachman for classification.',
         'mistakes': 'Treating them as competitors.',
         'interview': 'I use TOGAF for the method and DAMA as the capability checklist for data.',
         'related': ['enterprise-architecture-togaf/archimate-zachman-dmbok']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['leadership'], 'format': 'Scenario',
         'q': 'A CIO says "TOGAF is bureaucracy; we are agile". How do you respond while keeping architecture '
              'discipline?',
         'hint': 'Separate the method\'s purpose from its worst implementations.',
         'solution': 'Agree that heavy documentation fails, then show what is at stake: traceable decisions, '
                     'governed exceptions and transition planning. Propose a tailored, lightweight practice (ADRs, '
                     'weekly board, guardrails as code) and measure it by delivery speed and audit findings.',
         'why': 'Architects persuade with outcomes, not with framework loyalty.',
         'alternatives': 'Adopt only the vocabulary and governance concepts, without naming TOGAF.',
         'mistakes': 'Defending the framework instead of the outcomes.',
         'interview': 'I argue for the outcomes the method protects and tailor it to delivery speed.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['roadmap', 'risk'], 'format': 'Architecture design',
         'q': 'Design the transition sequence for decommissioning a warehouse appliance that feeds 120 reports, '
              'including the controls that must exist before each step.',
         'hint': 'Decommissioning is last, and depends on proof.',
         'solution': 'T1: landing zone, security model and catalogue; T2: ingestion and parallel run with '
                     'reconciliation; T3: quality controls and lineage; T4: reports migrated in waves by owner with '
                     'sign-off and reproduction of past figures; T5: read-only appliance for a retention period, then '
                     'decommission. Each step has entry criteria (reconciliation passed, owner sign-off).',
         'why': 'Reports are commitments to regulators; evidence gates protect them.',
         'alternatives': 'Big-bang cut-over: only for small estates with low regulatory exposure.',
         'mistakes': 'Decommissioning on a contract date instead of on evidence.',
         'interview': 'I sequence transitions by dependency and gate each with evidence; decommissioning is last.',
         'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['ai', 'governance'], 'format': 'Architecture design',
         'q': 'How would you bring AI use cases (RAG assistants, agents) into an existing ADM-based governance model?',
         'hint': 'Which principles, building blocks and controls are new?',
         'solution': 'Add principles for AI (human oversight, data minimisation, evaluation before release); add '
                     'ABBs for model access, retrieval, evaluation and AI observability; extend architecture contracts '
                     'with evaluation results, data usage and tool permissions; give pilots a fast governance path; '
                     'use Phase H to track model and regulation changes.',
         'why': 'AI changes the risk profile but not the need for traceable decisions.',
         'alternatives': 'A separate AI governance board: risks fragmenting decisions.',
         'mistakes': 'Treating AI pilots as outside architecture.',
         'interview': 'I extend principles, building blocks and contracts for AI and give pilots a fast, governed '
                      'path.',
         'related': ['agentic-ai-development/tool-calling-data-engineering-agent']},
    ],
    'mistakes': [
        {'title': 'Starting in Phase D', 'why': 'Technology chosen before requirements rarely fits them.',
         'detect': 'Decisions recorded are all product choices; no vision or principles exist.',
         'instead': 'Run a short Phase A and capture requirements before selecting products.',
         'caveat': 'Platform constraints (an existing cloud contract) are legitimate inputs to Phase A.'},
        {'title': 'Documents nobody reads', 'why': 'Large deliverables delay decisions and go stale.',
         'detect': 'Architecture documents are not referenced by delivery teams.',
         'instead': 'Short artefacts: principles, ADRs, a gap matrix, a roadmap.',
         'caveat': 'Regulated industries may require formal documents; generate them from the repository.'},
        {'title': 'Governance without a fast path', 'why': 'Slow reviews push teams to bypass governance.',
         'detect': 'Shadow systems; review backlog measured in weeks.',
         'instead': 'Delegated decisions, frequent board slots, pilot contracts.',
         'caveat': 'Material risks still need full review.'},
        {'title': 'Inconsistent building block IDs', 'why': 'Changed blocks look like new plus eliminated, hiding '
         'migrations.', 'detect': 'The same capability appears twice in a gap matrix.',
         'instead': 'Stable IDs for architecture building blocks in the repository.',
         'caveat': 'Genuine capability splits must be recorded as such.'},
    ],
    'decision': {
        'intro': 'How much of the ADM to run depends on the scale and risk of the change.',
        'rows': [
            ('Enterprise-wide platform change', 'Full tailored cycle with board governance',
             'Many stakeholders, long horizon, high cost.'),
            ('New capability within the existing target', 'Phases B to F for that capability',
             'Principles and target already exist.'),
            ('Product replacement, same capability', 'Gap analysis, migration plan, contract',
             'A changed SBB; requirements stay.'),
            ('Pilot or experiment', 'Pilot contract and fast-path review', 'Visibility without delay.'),
            ('Regulatory change', 'Phase H impact assessment', 'Decide update or new cycle explicitly.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Which part of the TOGAF Standard, 10th Edition, holds the stable core of the standard?',
             'options': ['The Series Guides', 'The Fundamental Content', 'The ArchiMate specification',
                         'The Body of Knowledge'], 'answer': 1,
             'explain': 'The 10th Edition separates Fundamental Content from the Series Guides.',
             'topic': 'TOGAF structure'},
            {'q': 'What sits at the centre of the ADM cycle?',
             'options': ['Architecture Vision', 'Requirements Management', 'Architecture Board', 'Preliminary'],
             'answer': 1, 'explain': 'Requirements Management connects all phases.', 'topic': 'ADM structure'},
            {'q': 'In the lab, why does WP7 appear as a finding?',
             'options': ['It has a dependency cycle', 'It traces to no business driver', 'It closes no gap',
                         'It is in the wrong transition'], 'answer': 1,
             'explain': 'Its drivers list is empty.', 'topic': 'Traceability'},
            {'q': 'Which phase plans the sequence of transition architectures?',
             'options': ['Phase D', 'Phase E', 'Phase F', 'Phase G'], 'answer': 2,
             'explain': 'Migration Planning sequences transitions into a roadmap.', 'topic': 'Phases E and F'},
            {'q': 'What is the purpose of an architecture contract?',
             'options': ['To buy software', 'To agree what will be built and how conformance is checked',
                         'To hire architects', 'To approve budgets'], 'answer': 1,
             'explain': 'It joins design to delivery.', 'topic': 'Governance'},
            {'q': 'A capability stays but its product changes. Gap status?',
             'options': ['Retained', 'Changed', 'New', 'Eliminated'], 'answer': 1,
             'explain': 'Same ABB, different SBB.', 'topic': 'Gap analysis'},
            {'q': 'Which is the best response to slow architecture reviews being bypassed?',
             'options': ['Stricter enforcement only', 'A fast governed path with delegated decisions',
                         'Remove governance', 'Annual reviews'], 'answer': 1,
             'explain': 'Make the compliant route the easy route.', 'topic': 'Tailoring'},
        ],
        'assignment': '<p>For a data platform you know (real or invented), write: a one-paragraph vision with three '
                      'drivers; five principles using the template; a gap matrix of at least eight building blocks; '
                      'work packages with dependencies; and the transition plan (you may adapt '
                      '<code>architecture.json</code> and run the lab script).</p>',
        'scoring': '<p>Quiz: one point each (7). Assignment: vision and drivers 2, principles 2, gap matrix 2, '
                   'traceability 2, transitions operable 2. Pass: 5 of 7 and 7 of 10.</p>',
        'pass_mark': 5,
    },
    'revision': {
        'notes': ['ADM: Preliminary, A to H, Requirements Management at the centre.', 'Data architecture is '
                  'mainly Phase C.', 'Gap statuses: retained, changed, new, eliminated.', 'Every transition must be '
                  'operable.', 'Governance: board, contracts, compliance reviews, dispensations.', 'Tailor to the '
                  'organisation\'s delivery speed.'],
        'terms': [('ADM', 'Architecture Development Method, the TOGAF method for developing and managing architecture.'),
                  ('ABB / SBB', 'Architecture and Solution Building Blocks: capability versus delivered component.'),
                  ('Transition architecture', 'A stable, operable intermediate state.'),
                  ('Architecture contract', 'Agreement on what will be built and how conformance is checked.'),
                  ('Dispensation', 'A recorded, time-limited exception.')],
        'configs': [('Statement of Architecture Work', 'Phase A', 'Scope and approach, approved by sponsors'),
                    ('Architecture principles', 'Preliminary', 'Statement, rationale, implications'),
                    ('Gap analysis', 'Phases B to D', 'Baseline versus target'),
                    ('Roadmap and transitions', 'Phases E and F', 'Sequenced work packages'),
                    ('Architecture contract', 'Phase G', 'Conformance criteria')],
        'practices': ['Trace drivers to work.', 'Keep ABB IDs stable.', 'Gate decommissioning on evidence.',
                      'Give pilots a fast governed path.'],
        'talking': ['TOGAF tells you what to consider, not what to choose.', 'Every transition is a state we may '
                    'have to live with.', 'Make the compliant route the easy route.'],
    },
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)',
         'url': 'https://www.opengroup.org/togaf', 'version': '10th Edition',
         'note': 'Official overview; the full standard is available after free registration.'},
        {'title': 'TOGAF Library and Series Guides (The Open Group)',
         'url': 'https://publications.opengroup.org/togaf-library', 'version': '10th Edition',
         'note': 'TOGAF Series Guides on specific topics, published alongside the standard.'},
        {'title': 'ArchiMate Specification (The Open Group)', 'url': 'https://www.opengroup.org/archimate-forum',
         'version': 'Current', 'note': 'Modelling notation often used alongside TOGAF.'},
        {'title': 'DAMA International: DAMA-DMBOK', 'url': 'https://www.dama.org/cpages/body-of-knowledge',
         'version': '2nd Edition', 'note': 'Data management functions used to check Phase C coverage.'},
    ],
}
