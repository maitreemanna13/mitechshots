"""Chapter: GDPR, BCBS 239, PCI DSS, sovereignty and residency for architects (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/regmap (Python standard library).
All rules in the lab are simplified teaching assumptions. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'regulations-gdpr-bcbs239-pci',
    'title': 'Regulation for Architects: GDPR, BCBS 239, PCI DSS, Sovereignty and Residency',
    'description': 'Turn regulation into architecture: residency checks on data flows, PCI DSS scope reduction, '
                   'and one control set evidenced against several regulations.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). GDPR (EU) 2016/679, BCBS 239 (2013), PCI DSS v4.0.1. Not legal advice.',
    'lab_minutes': 40,
    'prerequisites': ['All earlier chapters of this module.'],
    'objectives': [
        'Summarise what GDPR, BCBS 239 and PCI DSS ask of data architecture.',
        'Distinguish data residency from data sovereignty.',
        'Check data flows against residency rules before they go live.',
        'Reduce PCI DSS scope with tokenisation and segmentation.',
        'Map one control set to several regulations and find evidence gaps.',
    ],
    'why': '<p>Harbour Bank is subject to GDPR in the EU, UK GDPR, Singapore banking secrecy rules, BCBS 239 as a systemically important bank, and PCI DSS for its card business. Each regulation has its own team, its own spreadsheet and its own audit. Engineers see a stream of overlapping requests. The architect\'s job is one set of controls that satisfies all of them, with evidence.</p>'
           '<p>The lab checks six planned data flows against simplified residency rules. It blocks one (Singapore customer data leaving Singapore) and sends one for review (EU personal data to the US with no recorded safeguard). Tokenising PANs alone still leaves 5 systems in PCI DSS scope. Adding segmentation of the lake feed brings that from 6 to 4. Mapping ten controls to 13 requirements shows each control supports 2.1 requirements on average. Four controls have no evidence yet, which leaves gaps in all three regulations.</p>',
    'roles': ['Data Architect', 'Chief Data Officer', 'Compliance Lead', 'Security Architect'],
    'outcomes': ['A control-to-regulation map.', 'A flow check for residency.', 'A PCI DSS scope reduction plan.'],
    'concepts': {
        'simple': ul(
            '<strong>GDPR</strong>: EU rules for personal data: lawful purpose, minimisation, storage limitation, security, rights such as erasure, and limits on transfers outside the EU.',
            '<strong>BCBS 239</strong>: Basel Committee principles for risk data aggregation and reporting in large banks: governance, architecture, accuracy, completeness, timeliness, adaptability.',
            '<strong>PCI DSS</strong>: the card industry\'s security standard for systems that store, process or transmit card data.',
            '<strong>Residency</strong> is where data is stored and processed; <strong>sovereignty</strong> is whose laws can reach it.'),
        'intermediate': '''
<p><strong>GDPR for architects.</strong> Article 5 sets the principles (purpose limitation, data minimisation, storage limitation). Article 25 asks for data protection by design and by default, and Article 30 for records of processing. Article 32 requires appropriate security, Articles 15 to 22 give people rights such as access and erasure, and Chapter V restricts transfers outside the EU. The earlier chapters on classification, retention and lineage are how an architect meets these.</p>
<p><strong>BCBS 239 for architects.</strong> Fourteen principles. Principles 1 and 2 cover governance and a data architecture that supports aggregation. Principles 3 to 6 cover accuracy and integrity, completeness, timeliness and adaptability, including in a crisis. The rest cover reporting and supervisory review. In practice that means CDEs with owners, column lineage, reconciliations, quality thresholds and the ability to produce ad hoc risk reports quickly.</p>
<p><strong>PCI DSS for architects.</strong> The cardholder data environment (CDE) is every system that stores, processes or transmits account data, plus connected systems that could affect its security. Scope drives cost, so the most effective design move is to keep PANs out of most systems (tokenisation) and to separate what remains (segmentation).</p>''',
        'advanced': '''
<p><strong>Check flows before they go live.</strong> Encode residency rules, as agreed with legal, as checks on every new pipeline, replication or support-access path. The lab\'s simplified rules block banking-secrecy data leaving Singapore. They send EU personal data going to the US for review when no safeguard (such as standard contractual clauses with a transfer assessment) is recorded, and they let the same flow through when one is. DR replication within the EU passes.</p>
<p><strong>PCI scope as a graph.</strong> Systems handling PAN form the CDE, and their neighbours are connected systems. Tokenising the fraud engine removes it from the CDE, but the lake is still connected through the transaction database. Segmenting that feed, so it sends tokens over a controlled link, takes the lake, feature store and dashboards out of scope. The assessor confirms the final scope.</p>
<p><strong>Sovereignty.</strong> Data stored in-region with a provider headquartered elsewhere may still be reachable under that provider\'s home laws. Mitigations include customer-managed keys held in-region (with external key stores where required), sovereign cloud offerings, and contractual and organisational controls. These are risk decisions for legal and the board, not only for architecture.</p>''',
        'architect': '''
<p><strong>One control set.</strong> Map each control to the requirements it supports. Column lineage for CDEs supports BCBS 239 principles 2 and 3 and GDPR records of processing; classification and masking support GDPR by design and security, and PCI DSS Requirement 3. Building controls once and evidencing them many times is cheaper and more consistent than three separate programmes.</p>
<p><strong>Evidence is the deliverable.</strong> A control without evidence is a gap. In the lab, access reviews, retention sweeps, the erasure runbook and timeliness monitoring exist on paper but produce no evidence, so GDPR, BCBS 239 and PCI DSS each show a gap. Design controls so they generate evidence automatically: logs, test results, dashboards, signed reports.</p>
<p><strong>Know your limits.</strong> The architect makes regulatory outcomes achievable and provable. Interpreting the law, deciding on transfers and agreeing PCI scope belong to legal, privacy, compliance and assessors. Record their decisions next to the controls.</p>''',
    },
    'diagrams': [
        {'id': 'map', 'title': 'One control set, three regulations',
         'caption': 'From the lab: 10 controls support 13 requirements; four controls lack evidence.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Control map</title>
<desc id="cm-d">Controls such as CDE inventory, lineage, classification, tokenisation, access control, retention, erasure, logging, reconciliation and timeliness map to GDPR, BCBS 239 and PCI DSS. Access reviews, retention, erasure and timeliness lack evidence.</desc>
<g class="dg-mut"><text x="20" y="30">CDE inventory</text><text x="20" y="50">column lineage</text><text x="20" y="70">classification, masking</text><text x="20" y="90">tokenisation</text><text x="20" y="110">audit logging</text><text x="20" y="130">reconciliation</text></g>
<g class="dg-txt"><text x="20" y="155">ABAC access reviews *</text><text x="20" y="175">retention sweeps *</text><text x="20" y="195">erasure runbook *</text><text x="20" y="215">timeliness monitoring *</text></g>
<rect class="dg-box" x="420" y="20" width="200" height="45"/><text class="dg-txt" x="435" y="47">GDPR 3/5</text>
<rect class="dg-box" x="420" y="85" width="200" height="45"/><text class="dg-txt" x="435" y="112">BCBS 239 4/5</text>
<rect class="dg-box" x="420" y="150" width="200" height="45"/><text class="dg-txt" x="435" y="177">PCI DSS 2/3</text>
<line class="dg-line" x1="220" y1="60" x2="420" y2="42"/><line class="dg-line" x1="220" y1="60" x2="420" y2="107"/><line class="dg-line" x1="220" y1="90" x2="420" y2="172"/><line class="dg-line" x1="220" y1="150" x2="420" y2="172"/>
<text class="dg-mut" x="250" y="215">* no evidence yet</text></svg>'''},
        {'id': 'pci', 'title': 'Shrinking PCI DSS scope',
         'caption': 'Tokenisation alone leaves the lake connected; segmentation of the feed takes it out.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ps-t ps-d" class="dg">
<title id="ps-t">PCI scope</title>
<desc id="ps-d">Before: four CDE systems and two connected, six in scope. After tokenising the fraud engine and segmenting the database feed to the lake: three CDE systems and one connected, four in scope.</desc>
<rect class="dg-warn" x="20" y="20" width="280" height="130"/><rect class="dg-acc" x="340" y="20" width="280" height="130"/>
<g class="dg-txt"><text x="35" y="45">before: 6 in scope</text><text x="355" y="45">after: 4 in scope</text></g>
<g class="dg-mut"><text x="35" y="72">CDE: switch, txns db,</text><text x="35" y="92">fraud engine, vault</text><text x="35" y="120">connected: lake, features</text>
<text x="355" y="72">CDE: switch, txns db, vault</text><text x="355" y="100">connected: fraud engine</text><text x="355" y="128">lake feed: tokens, segmented</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check data flows for residency, reduce PCI DSS scope, and find evidence gaps across regulations.',
        'setup': '<p>Python 3.10 or later; standard library only. Every rule is a simplified teaching assumption to be replaced by your legal and compliance teams\' decisions.</p>',
        'steps': [
            '<strong>Run</strong> <code>python reg_lab.py</code>. Which flow would you stop today?',
            '<strong>Record</strong> a safeguard for the CRM flow and re-run. What evidence would the privacy team want?',
            '<strong>Remove</strong> the segmentation. Which systems return to PCI DSS scope?',
            '<strong>Mark</strong> access reviews as evidenced. Which regulation is now fully covered?',
            '<strong>Add</strong> a control for "report production within two hours in a stress event" and map it.',
        ],
        'code': [
            tested('reg.py: flows, PCI scope, control map', 'regmap/reg.py'),
            tested('reg_lab.py', 'regmap/reg_lab.py', 'regmap/reg_lab'),
            tested('test_reg.py', 'regmap/test_reg.py'),
        ],
        'verify': ul('One BLOCK (SG banking secrecy), one REVIEW (EU to US without safeguard).', 'PCI scope 6 systems before; 5 with tokenisation only; 4 with segmentation.', 'Evidence: GDPR 3/5, BCBS 239 4/5, PCI DSS 2/3.'),
        'extend': ul('Read flows from replication and job configuration rather than a list.', 'Add a residency check to CI for Terraform bucket regions.'),
    },
    'scenarios': [
        {'id': 'sc-crm', 'title': 'The CRM in the US', 'industry': 'Banking', 'kind': 'Transfer', 'context': 'Marketing set up a SaaS CRM with US hosting.', 'architecture': 'Nightly export of EU customers.', 'volume': '2 million records.',
         'problem': 'No safeguard recorded.', 'symptoms': ul('Flow check: REVIEW.'), 'impact': 'Unlawful transfer risk.',
         'investigation': ol('Checked contracts and assessments.'), 'root_cause': 'No flow review.', 'mitigation': 'Export paused.',
         'solution': 'Flow checks in delivery; privacy records safeguards before go-live; minimise exported fields.',
         'steps': ol('Detect.', 'Assess.', 'Record or stop.'), 'code': snippet('Check', '''check_flow('eu_customers', 'us-east-1', safeguard=None) -> REVIEW''', 'python'),
         'alternatives': ul('EU-hosted CRM.'), 'tradeoffs': 'Delay.', 'validation': 'Flow inventory.', 'monitoring': 'New flows.',
         'interview': '"Check flows before they go live, not after."'},
        {'id': 'sc-scope', 'title': 'The lake in PCI scope', 'industry': 'Banking', 'kind': 'Scope', 'context': 'Card transactions landed in the lake with PANs.', 'architecture': 'Lakehouse.', 'volume': 'Whole lake in scope.',
         'problem': 'Assessment cost and controls on every lake system.', 'symptoms': ul('Hundreds of systems in scope.'), 'impact': 'Cost and delay.',
         'investigation': ol('Scope graph.'), 'root_cause': 'PAN copied downstream.', 'mitigation': 'Tokenised at the switch.',
         'solution': 'Tokenise PANs before they leave the CDE; segment remaining links.',
         'steps': ol('Tokenise.', 'Segment.', 'Re-assess.'), 'code': snippet('Scope', '''pci_scope(tokenised(SYSTEMS), segmented={('card_txns_db', 'bronze_lake')})''', 'python'),
         'alternatives': ul('Separate card lake.'), 'tradeoffs': 'Detokenisation needed for some cases.', 'validation': 'Assessor review.', 'monitoring': 'PAN scans in lake.',
         'interview': '"Keep PANs out, and scope follows."'},
        {'id': 'sc-evidence', 'title': 'Controls on paper', 'industry': 'Banking', 'kind': 'Evidence', 'context': 'Access reviews existed as a policy.', 'architecture': 'Governance programme.', 'volume': '4 controls.',
         'problem': 'Auditor asked for evidence.', 'symptoms': ul('No review records.'), 'impact': 'Findings in three regulations.',
         'investigation': ol('Control map.'), 'root_cause': 'Controls without evidence design.', 'mitigation': 'Ran reviews and recorded them.',
         'solution': 'Design every control to produce evidence automatically.',
         'steps': ol('Map controls.', 'Define evidence.', 'Automate.'), 'code': snippet('Gap', '''[c for c, (_, evidence) in CONTROLS.items() if not evidence]''', 'python'),
         'alternatives': ul('GRC tool.'), 'tradeoffs': 'Upfront work.', 'validation': 'Audit.', 'monitoring': 'Evidence freshness.',
         'interview': '"A control without evidence is a gap."'},
    ],
    'questions': [
        Q(1, 'E', 'residency', 'Conceptual', 'What is the difference between data residency and data sovereignty?', 'Where versus whose laws.', 'Residency is where data is stored and processed; sovereignty is which laws and authorities can reach it, which can include the provider\'s home country.', 'Foundations.', 'Localisation.', 'Assuming in-region means sovereign.', 'Location versus jurisdiction.'),
        Q(2, 'E', 'bcbs', 'Multiple choice', 'Which is a BCBS 239 risk data aggregation principle?', 'Principles 3 to 6.', 'Completeness (with accuracy, timeliness and adaptability).', 'Regulation.', 'Encryption.', 'Confusing with PCI.', 'Completeness.', '#concepts',
          options=['Completeness', 'Card data encryption', 'Right to erasure', 'Cookie consent'], answer=0),
        Q(3, 'E', 'cde', 'Conceptual', 'What is the PCI DSS cardholder data environment?', 'Scope.', 'Systems that store, process or transmit cardholder data, plus connected systems that can affect their security.', 'PCI.', 'Card database only.', 'Ignoring connected systems.', 'Systems handling card data plus connected.'),
        Q(4, 'E', 'gdpr', 'Conceptual', 'Name three GDPR principles that shape data architecture.', 'Article 5.', 'Purpose limitation, data minimisation and storage limitation (also accuracy, integrity and confidentiality).', 'GDPR.', 'Consent only.', 'Thinking GDPR is only consent.', 'Purpose, minimisation, storage limitation.'),
        Q(5, 'I', 'flow', 'Scenario', 'EU customer data is replicated to another EU region for DR. Any issue under the lab\'s rules?', 'Zone.', 'No: both ends are in the EU; record it in the flow inventory and records of processing.', 'Residency.', 'Block all replication.', 'Treating all copies as transfers.', 'OK within EU.', '#lab'),
        Q(6, 'I', 'sg', 'Scenario', 'Group risk wants Singapore customer data in London. What does the lab say and what do you propose?', 'Class.', 'BLOCK under the assumed banking secrecy rule; propose aggregated or anonymised risk data, or processing in Singapore with results only sent out, subject to legal advice.', 'Design.', 'Consent.', 'Copying anyway.', 'Send results, not records.', '#lab'),
        Q(7, 'I', 'scope', 'Scenario', 'Tokenising the fraud engine leaves the lake in PCI scope. Why?', 'Connections.', 'The lake is connected to the transaction database, which still stores PAN; segment that link so it sends tokens only.', 'PCI.', 'Tokenise the database too.', 'Ignoring connections.', 'Still connected.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write a function that returns CDE systems and connected systems from a dict of (handles_pan, neighbours).', 'Graph.', "def pci_scope(systems):\n    cde = {s for s, (pan, _) in systems.items() if pan}\n    connected = {n for s in cde for n in systems[s][1] if n not in cde}\n    return cde, connected", 'Scope.', 'Full traversal.', 'Ignoring neighbours.', 'CDE plus neighbours.', '#lab',
          output='before: CDE 4, connected 2'),
        Q(9, 'A', 'map', 'Scenario', 'Why map controls to several regulations instead of running separate programmes?', 'Reuse.', 'One control often supports several requirements (2.1 on average in the lab); building once and evidencing many times is cheaper and more consistent.', 'Efficiency.', 'Separate teams.', 'Duplicate controls.', 'Build once, evidence many times.', '#lab'),
        Q(10, 'A', 'sovereign', 'Scenario', 'The board worries that foreign authorities could access EU data held by a US provider. Options?', 'Mitigation.', 'Customer-managed keys held in-region, possibly external key stores; sovereign cloud offerings; contractual and organisational controls; legal assessment of residual risk.', 'Sovereignty.', 'On-premises.', 'Assuming region choice solves it.', 'Keys, offerings, contracts.', '#concepts'),
        Q(11, 'A', 'timeliness', 'Scenario', 'BCBS 239 timeliness has no evidence. What control do you build?', 'Measure.', 'Monitor production time for each risk report against agreed targets, including a stress-scenario drill, with a dashboard and sign-off.', 'BCBS 239.', 'Annual test only.', 'Assuming reports are on time.', 'Timeliness monitoring.', '#lab'),
        Q(12, 'A', 'ci', 'Configuration', 'How would you stop a bucket being created in a non-approved region?', 'Guardrails.', 'Service control policies with aws:RequestedRegion conditions, plus a CI check on infrastructure code; record approved regions per data class.', 'Prevention.', 'Manual review.', 'Detecting after creation.', 'SCPs and CI.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s regulatory control architecture.', 'Unified.', 'Single control catalogue mapped to GDPR, UK GDPR, BCBS 239, PCI DSS and local rules; controls built in the platform (classification, masking, ABAC, lineage, CDE quality, retention, erasure, logging); evidence generated automatically; flow checks in delivery; PCI tokenisation and segmentation; decisions by legal recorded with controls.', 'Synthesis.', 'GRC tool first.', 'Separate programmes.', 'One control set with evidence.', '#concepts'),
        Q(14, 'X', 'limits', 'Open-ended', 'Where does the architect\'s responsibility end in regulatory work?', 'Roles.', 'The architect makes outcomes achievable and provable; legal, privacy and compliance interpret rules and approve transfers; assessors agree PCI scope; the board accepts residual risk.', 'Judgement.', 'Architect decides all.', 'Giving legal advice.', 'Achievable and provable.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which platform features support these regulations on AWS and Databricks?', 'Stack.', 'Region controls via SCPs; KMS customer-managed keys and external key stores; Unity Catalog tags, masks, lineage and audit logs; Delta retention settings; tokenisation service; AWS Audit Manager or a GRC tool for evidence collection.', 'Tooling.', 'One product.', 'Assuming certification of the provider covers you.', 'Shared responsibility.', '#concepts'),
    ],
    'mistakes': [
        M('Separate programmes per regulation', 'Team boundaries.', 'Duplicate, inconsistent controls.', 'One control map.', 'None.'),
        M('Controls without evidence', 'Policy written.', 'Audit findings.', 'Design evidence in.', 'None.'),
        M('PANs copied downstream', 'Convenience.', 'Huge PCI scope.', 'Tokenise and segment.', 'None.'),
        M('Treating region as sovereignty', 'Simple.', 'Legal reach overlooked.', 'Keys and legal assessment.', 'Low-sensitivity data.')],
    'decision': {'intro': 'Which architectural move for which requirement?', 'rows': [
        ('Personal data leaving a jurisdiction', 'Flow check, safeguard or keep local', 'Transfers.'),
        ('Card data spreading', 'Tokenise at the edge; segment', 'Scope.'),
        ('Risk report accuracy', 'CDEs, lineage, reconciliation', 'BCBS 239.'),
        ('Storage limitation', 'Retention schedule and sweeps', 'GDPR.')]},
    'assessment': {
        'quiz': [
            Z('Block', 'Which flow is blocked?', ['sg_customers to UK', 'eu_customers to EU DR', 'card_txns to US', 'trades to US'], 'Banking secrecy assumption.'),
            Z('Rev', 'Which flow needs review?', ['eu_customers to US CRM', 'uk_customers to EU', 'trades to US', 'eu_customers to EU'], 'No safeguard.'),
            Z('Scope', 'Systems in PCI scope before?', ['6', '4', '9', '2'], 'CDE 4 + connected 2.'),
            Z('After', 'Systems in scope after tokenising and segmenting?', ['4', '6', '5', '1'], 'CDE 3 + connected 1.'),
            Z('Reuse', 'Requirements per control on average?', ['2.1', '1.0', '13', '0.5'], '10 controls, 13 requirements.'),
            Z('GDPR', 'GDPR requirements with evidence?', ['3 of 5', '5 of 5', '0 of 5', '4 of 5'], 'Erasure and storage limitation gaps.')],
        'assignment': '<p>Build a control map for an organisation you know: list controls, map them to the regulations that apply, record evidence for each, list flows that cross borders with their status, and estimate PCI DSS scope with and without tokenisation.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: control map 3, evidence 2, flows 2, PCI scope 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['GDPR: purpose, minimisation, storage, security, rights, transfers.', 'BCBS 239: governance, architecture, accuracy, completeness, timeliness, adaptability.', 'PCI DSS: keep PANs out; segment.', 'Residency is not sovereignty.', 'One control set, many regulations.', 'Evidence is the deliverable.'],
        'terms': [('CDE', 'Cardholder data environment.'), ('SCCs', 'Standard contractual clauses for transfers.'), ('TIA', 'Transfer impact assessment.'), ('Segmentation', 'Isolating systems to reduce scope.'), ('Sovereignty', 'Which laws can reach data.')],
        'configs': [('FLOWS', 'reg.py', 'Planned data flows'), ('SYSTEMS', 'reg.py', 'PCI graph'), ('CONTROLS', 'reg.py', 'Control map')],
        'practices': ['Flow checks before go-live.', 'Tokenise at the edge.', 'Automated evidence.', 'Record legal decisions with controls.'],
        'talking': ['Check flows before they go live.', 'Keep PANs out, and scope follows.', 'A control without evidence is a gap.']},
    'references': [
        {'title': 'Regulation (EU) 2016/679 (GDPR), official text', 'url': 'https://eur-lex.europa.eu/eli/reg/2016/679/oj', 'version': '2016', 'note': 'Legal text.'},
        {'title': 'BCBS 239: principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'Fourteen principles.'},
        {'title': 'PCI Security Standards Council: document library', 'url': 'https://www.pcisecuritystandards.org/document_library/', 'version': 'PCI DSS v4.0.1', 'note': 'Standard and guidance.'}],
}
