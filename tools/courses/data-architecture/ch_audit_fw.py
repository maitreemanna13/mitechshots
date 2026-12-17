"""Chapter: Pipeline audit frameworks (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/audit_fw (Python standard library).
All data is generated. Larkspur Bank and all names are fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'audit-frameworks',
    'title': 'Pipeline Audit Frameworks: Prove a Figure, Its Inputs, Its Checks and Its Approval',
    'description': 'Design one audit event model for every pipeline, make the log tamper-evident with a hash chain, '
                   'trace provenance and test controls automatically.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, hashlib, json). Delta and S3 Object Lock shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Audit tables and reconciliation frameworks (Module 8).', 'Critical data elements (Module 13).'],
    'objectives': [
        'Define a shared audit event model: run, input, check, override, output, approval.',
        'Make an audit log tamper-evident with a hash chain and an external anchor.',
        'Trace a published figure back to its run, input versions, checks and approver.',
        'Test controls automatically: failed checks, overrides, segregation of duties, coverage.',
        'Decide what belongs in the audit framework and what stays in logs.',
    ],
    'why': '<p>In Module 8 an audit table recorded what one load read and wrote. A regulator asks harder questions: which run produced this figure, from which input versions, which checks passed, who approved it, and how do you know nobody changed the record afterwards? Teams that log differently cannot answer, and a record anyone can edit proves nothing.</p>'
           '<p>The lab writes 807 events from 120 runs over 30 days into one append-only log, where each event carries the hash of the one before. It proves the 16 December figure end to end. Automated control tests find a report published on 8 December with a failed check, overridden and approved by its own operator, and a marketing pipeline that never wrote an audit event. When someone edits the failed check to PASS, the chain breaks at that event. If they re-hash the event too, it breaks at the next one.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Internal Auditor', 'Risk and Compliance'],
    'outcomes': ['An audit event model.', 'A tamper-evident audit store.', 'Automated control tests.'],
    'concepts': {
        'simple': ul(
            '<strong>An audit framework</strong> is one way of recording what every pipeline did, so anyone can answer "where did this number come from?"',
            '<strong>Provenance</strong>: the run, inputs, checks and approvals behind an output.',
            '<strong>Tamper-evident</strong>: changes to past records can be detected, even if they cannot be prevented.',
            '<strong>A control</strong> is a rule the process must follow, such as "no publishing with failed checks". A control test proves it was followed.'),
        'intermediate': '''
<p><strong>One event model.</strong> Every pipeline writes the same event types with a run id: <code>run_start</code> (pipeline, operator), <code>input</code> (dataset, version), <code>check</code> (name, result), <code>override</code> (check, by, reason), <code>output</code> (dataset, version), <code>approval</code> (by) and <code>run_end</code> (status). A shared library writes them, so teams cannot drift apart.</p>
<p><strong>Versions, not names.</strong> Record input and output <em>versions</em>: a Delta table version, a file hash or a snapshot id. "Read card_ingest" proves little; "read card_ingest version c5615e5b88bf, produced by run card_ingest-20261216" links runs into a provenance graph you can walk upstream.</p>
<p><strong>What it is not.</strong> Debug logs and metrics stay in observability (chapter 5). The audit log holds decisions and evidence: what ran, on what, with what result, approved by whom. Keep it small, structured and kept for as long as the regulation requires.</p>''',
        'advanced': '''
<p><strong>Hash chain.</strong> Each event stores <code>prev</code> (the previous event\'s hash) and its own <code>hash</code>, a SHA-256 over its content and <code>prev</code>. Editing an event changes its content hash, so it fails verification. Re-computing that hash breaks the next event\'s <code>prev</code> link. Rewriting the whole chain would work, unless the latest hash is anchored somewhere the editor cannot reach: a daily email to audit, a WORM bucket, or another system.</p>
<p><strong>Control tests as code.</strong> Run them over the log every day. Are all required checks present? Was any output published with a failed check and no override? Was the override made by an independent person? Was the critical output approved by someone other than its operator? Does every catalogued pipeline write events? The lab finds two breaches on 8 December and one coverage gap.</p>
<p><strong>Held is a good outcome.</strong> On 29 November card_ingest failed manifest_match, so reg_report failed <code>reconciled</code> and was held. The log records that too: evidence that the control worked is as valuable as evidence of a breach.</p>''',
        'architect': '''
<p><strong>Storage.</strong> Write events to an append-only table with no update or delete grants, and copy them to immutable storage such as S3 Object Lock in compliance mode for the retention period. Delta table history and Databricks audit system tables record platform actions, and CloudTrail log-file validation does the same for AWS API calls. Your framework adds the business events those don\'t have.</p>
<p><strong>Coverage is a metric.</strong> Compare the pipeline catalogue with the pipelines writing events. A pipeline with no events is invisible to audit. Make the audit library part of the platform template, so new pipelines are covered by default.</p>
<p><strong>Proportion.</strong> Critical outputs (regulatory reports, critical data elements from Module 13) need approvals, segregation of duties and long retention. Others need only run, input, output and check events.</p>''',
    },
    'diagrams': [
        {'id': 'prov', 'title': 'Provenance of the 16 December figure',
         'caption': 'From the lab: each input version links to the run that produced it.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="pv-t pv-d" class="dg">
<title id="pv-t">Provenance graph</title>
<desc id="pv-d">Runs card_ingest, payments_ingest and fx_rates on 16 December produce versions that are inputs to reg_report-20261216; its three checks passed and a.mensah approved it.</desc>
<rect class="dg-box" x="20" y="20" width="200" height="35"/><text class="dg-txt" x="30" y="42">card_ingest c5615e5b88bf</text>
<rect class="dg-box" x="20" y="75" width="200" height="35"/><text class="dg-txt" x="30" y="97">payments_ingest 55b35f768ff1</text>
<rect class="dg-box" x="20" y="130" width="200" height="35"/><text class="dg-txt" x="30" y="152">fx_rates adfe97e59ec5</text>
<rect class="dg-acc" x="300" y="60" width="160" height="65"/><text class="dg-txt" x="310" y="82">reg_report 16 Dec</text><text class="dg-mut" x="310" y="100">3 checks PASS</text><text class="dg-mut" x="310" y="116">f8f2140e949e</text>
<rect class="dg-box" x="500" y="75" width="120" height="35"/><text class="dg-txt" x="510" y="97">a.mensah</text>
<line class="dg-line" x1="220" y1="37" x2="300" y2="80"/><line class="dg-line" x1="220" y1="92" x2="300" y2="92"/><line class="dg-line" x1="220" y1="147" x2="300" y2="105"/><line class="dg-line" x1="460" y1="92" x2="500" y2="92"/></svg>'''},
        {'id': 'chain', 'title': 'Why an edit cannot hide',
         'caption': 'Edit event 586: its hash no longer matches. Re-hash it: event 587\'s prev link breaks. Re-hash everything: the external anchor differs.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="hc-t hc-d" class="dg">
<title id="hc-t">Hash chain</title>
<desc id="hc-d">Events 585, 586 and 587, each storing the previous hash. Event 586 is edited from FAIL to PASS. The daily anchor holds the last hash outside the log.</desc>
<rect class="dg-box" x="20" y="40" width="140" height="60"/><text class="dg-txt" x="30" y="62">585</text><text class="dg-mut" x="30" y="85">hash h585</text>
<rect class="dg-warn" x="200" y="40" width="140" height="60"/><text class="dg-txt" x="210" y="62">586 FAIL->PASS</text><text class="dg-mut" x="210" y="85">prev h585</text>
<rect class="dg-box" x="380" y="40" width="140" height="60"/><text class="dg-txt" x="390" y="62">587</text><text class="dg-mut" x="390" y="85">prev h586 (old)</text>
<rect class="dg-acc" x="550" y="40" width="80" height="60"/><text class="dg-txt" x="560" y="75">anchor</text>
<line class="dg-line" x1="160" y1="70" x2="200" y2="70"/><line class="dg-line" x1="340" y1="70" x2="380" y2="70"/><line class="dg-line" x1="520" y1="70" x2="550" y2="70"/>
<text class="dg-mut" x="20" y="130">verify: content hash, prev link, last hash against anchor</text></svg>'''},
    ],
    'lab': {
        'goal': 'Write 30 days of audit events for five pipelines, prove a figure, run control tests and detect tampering.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python audit_lab.py</code>. Walk the 16 December provenance from the figure to the source versions.',
            '<strong>Explain</strong> why the 8 December run breaches two controls, and why 29 November is a good outcome.',
            '<strong>Edit</strong> an event in a copy of the log, re-hash every later event, and show what still catches it.',
            '<strong>Wire</strong> <code>marketing_extract</code> into the log and re-run the coverage check.',
            '<strong>Add</strong> a control: overrides must give a reason other than "deadline".',
        ],
        'code': [
            tested('audit.py: event model, hash chain, provenance, controls', 'audit_fw/audit.py'),
            tested('audit_lab.py', 'audit_fw/audit_lab.py', 'audit_fw/audit_lab'),
            tested('test_audit.py', 'audit_fw/test_audit.py'),
        ],
        'verify': ul('807 events, 120 runs, no chain breaks.', 'Findings: reg_report-20261208 (two) and marketing_extract (coverage).', 'Edit breaks the chain at 586; re-hashing moves the break to 587.'),
        'extend': ul('Store the log as a Delta table and write the control tests in SQL.', 'Anchor the daily hash in a second store and verify against it.'),
    },
    'scenarios': [
        {'id': 'sc-prove', 'title': 'The regulator\'s question', 'industry': 'Banking', 'kind': 'Provenance', 'context': 'Supervisory review.', 'architecture': 'Lakehouse with orchestrator.', 'volume': 'Daily report.',
         'problem': 'Prove a figure.', 'symptoms': ul('Logs in five formats.', 'No input versions.'), 'impact': 'Weeks of manual evidence.',
         'investigation': ol('Collected job logs.', 'Gaps in versions.'), 'root_cause': 'No shared event model.', 'mitigation': 'Manual reconstruction.',
         'solution': 'Shared audit library with versions, checks and approvals.',
         'steps': ol('Define events.', 'Library.', 'Template.'),
         'code': snippet('Delta versions as evidence (untested)', '''DESCRIBE HISTORY larkspur.gold.reg_report;
SELECT * FROM larkspur.gold.reg_report VERSION AS OF 412;''', 'sql', 'untested'),
         'alternatives': ul('Lineage tool only.'), 'tradeoffs': 'Library adoption.', 'validation': 'Mock audit.', 'monitoring': 'Coverage.',
         'interview': '"Record versions, not names, and you can walk provenance upstream."'},
        {'id': 'sc-sod', 'title': 'The self-approved override', 'industry': 'Banking', 'kind': 'Control breach', 'context': 'Deadline pressure.', 'architecture': 'Report gate.', 'volume': 'One run.',
         'problem': 'Failed check overridden by its operator.', 'symptoms': ul('Same person ran, overrode, approved.'), 'impact': 'Control failure in audit.',
         'investigation': ol('Control test.'), 'root_cause': 'No independence rule.', 'mitigation': 'Re-approval.',
         'solution': 'Overrides and approvals by someone other than the operator; enforced and tested.',
         'steps': ol('Rule in gate.', 'Daily control test.'), 'code': snippet('Control test', '''SELECT r.run_id FROM runs r JOIN approvals a USING (run_id)
WHERE a.approved_by = r.operator AND r.critical''', 'sql', 'illustrative'),
         'alternatives': ul('Four-eyes in tooling.'), 'tradeoffs': 'Slower at deadlines.', 'validation': 'Breach test.', 'monitoring': 'Control findings.',
         'interview': '"Controls are only real when tested."'},
        {'id': 'sc-edit', 'title': 'The quiet edit', 'industry': 'Banking', 'kind': 'Tampering', 'context': 'Writable audit table.', 'architecture': 'SQL table.', 'volume': 'One row.',
         'problem': 'Check result changed.', 'symptoms': ul('Nothing visible.'), 'impact': 'Evidence worthless.',
         'investigation': ol('Hash chain verification.'), 'root_cause': 'Update grants on audit table.', 'mitigation': 'Grants revoked.',
         'solution': 'Append-only grants, hash chain, external anchor, WORM copy.',
         'steps': ol('Revoke updates.', 'Chain.', 'Anchor.'), 'code': snippet('S3 Object Lock (untested)', '''aws s3api put-object --bucket larkspur-audit-worm --key audit/2026-12-16.jsonl \\
  --body audit-2026-12-16.jsonl --object-lock-mode COMPLIANCE \\
  --object-lock-retain-until-date 2033-12-16T00:00:00Z''', 'bash', 'untested'),
         'alternatives': ul('Ledger database.'), 'tradeoffs': 'Storage cost.', 'validation': 'Tamper drill.', 'monitoring': 'Daily verification.',
         'interview': '"Tamper-evident means an edit cannot hide, even if it cannot be prevented."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What questions should an audit framework answer?', 'Provenance.', 'Which run produced an output, from which input versions, with which checks, approved by whom, and proof the record is unchanged.', 'Foundations.', 'Logs.', 'Job status only.', 'Who, what, from what, approved.'),
        Q(2, 'E', 'events', 'Multiple choice', 'Which is an audit event rather than a debug log?', 'Evidence.', 'An approval of a critical output.', 'Design.', 'Logs.', 'Mixing the two.', 'Decisions and evidence.', '#concepts',
          options=['Approval of a critical output', 'Memory usage every second', 'Spark stage timings', 'A stack trace'], answer=0),
        Q(3, 'E', 'versions', 'Conceptual', 'Why record input versions rather than dataset names?', 'Exact.', 'A version identifies the exact data read and links to the run that produced it.', 'Provenance.', 'Names.', 'Names only.', 'Versions link runs.'),
        Q(4, 'E', 'tamper', 'Conceptual', 'What does tamper-evident mean?', 'Detect.', 'Changes to past records can be detected, even if not prevented.', 'Integrity.', 'Encryption.', 'Confusing with tamper-proof.', 'Detectable.'),
        Q(5, 'I', 'chain', 'Scenario', 'Event 586 is edited and re-hashed. Where does verification fail?', 'Next link.', 'At 587, whose prev field still holds the old hash of 586.', 'Integrity.', 'Nowhere.', 'Thinking re-hash hides it.', 'Next prev link.', '#lab'),
        Q(6, 'I', 'anchor', 'Scenario', 'An admin rewrites the whole chain. What catches it?', 'Anchor.', 'The latest hash anchored outside the log (WORM store, another system) no longer matches.', 'Integrity.', 'Nothing.', 'No anchor.', 'External anchor.', '#concepts'),
        Q(7, 'I', 'coding', 'Coding', 'Write a hash-chain verifier.', 'Two checks.', "def verify(events, genesis='0' * 64):\n    bad, prev = [], genesis\n    for e in events:\n        if e['prev'] != prev or digest(e) != e['hash']:\n            bad.append(e['seq'])\n        prev = e['hash']\n    return bad", 'Integrity.', 'Merkle tree.', 'Checking content only.', 'Content and link.', '#lab',
          output='verify(log) -> []   after editing 586 -> [586]'),
        Q(8, 'I', 'sql', 'SQL', 'Find critical runs published with a failed check and no independent override.', 'Control.', "SELECT c.run_id\nFROM checks c JOIN runs r USING (run_id)\nLEFT JOIN overrides o ON o.run_id = c.run_id AND o.check_name = c.check_name AND o.by_user <> r.operator\nWHERE c.result = 'FAIL' AND r.status = 'PUBLISHED' AND o.run_id IS NULL;", 'Controls.', 'Manual review.', 'Trusting overrides.', 'Anti-join on independent override.', '#lab',
          output='run_id=reg_report-20261208'),
        Q(9, 'A', 'held', 'Scenario', 'On 29 November the report was held. Is that a finding?', 'Evidence.', 'No: it is evidence the control worked. Record it; auditors value it.', 'Controls.', 'Yes.', 'Only logging breaches.', 'Control worked.', '#lab'),
        Q(10, 'A', 'coverage', 'Scenario', 'How do you find pipelines missing from audit?', 'Coverage.', 'Compare the pipeline catalogue with pipelines that wrote events; make the audit library part of the template.', 'Governance.', 'Ask teams.', 'Assuming coverage.', 'Catalogue minus seen.', '#lab'),
        Q(11, 'A', 'proportion', 'Scenario', 'Should every pipeline need approvals?', 'Proportion.', 'No: approvals and segregation of duties for critical outputs; run, input, output and check events for all.', 'Design.', 'All or nothing.', 'Approval fatigue.', 'Tiered.', '#concepts'),
        Q(12, 'A', 'platform', 'Scenario', 'What do Databricks audit tables and CloudTrail give you, and what do they miss?', 'Layers.', 'Platform and API actions; they miss business events such as check results, overrides and approvals.', 'Tooling.', 'Everything.', 'Relying on platform logs.', 'Add business events.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Larkspur Bank\'s audit framework.', 'Components.', 'Event model and shared library; append-only Delta table with no update grants; hash chain with daily anchor; WORM copy for retention; provenance by versions; daily control tests; coverage metric; tiered requirements for critical outputs; evidence packs for regulators.', 'Synthesis.', 'Per-team logs.', 'Editable tables.', 'Model, store, test.', '#concepts'),
        Q(14, 'X', 'retention', 'Open-ended', 'Audit must be kept for seven years but contains personal data. How?', 'Trade-off.', 'Keep identifiers pseudonymised (operator ids, not names in events), store mapping separately with its own retention, use WORM for events; erasure removes mapping, not evidence.', 'Compliance.', 'Delete all.', 'Personal data in events.', 'Pseudonymise.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Delta tables and history; Unity Catalog grants and audit system tables; S3 Object Lock; CloudTrail log-file validation; orchestrator run metadata; a shared Python audit library.', 'Tooling.', 'One product.', 'Tool before model.', 'Model first.', '#concepts'),
    ],
    'mistakes': [
        M('Each team logs its own way', 'Autonomy.', 'No answer for auditors.', 'Shared event model.', 'None.'),
        M('Editable audit table', 'Convenient.', 'Evidence worthless.', 'Append-only, chain, WORM.', 'None.'),
        M('Names without versions', 'Simple.', 'No provenance.', 'Versions or hashes.', 'Static reference data.'),
        M('Controls on paper', 'Cheap.', 'Breaches unseen.', 'Daily control tests.', 'None.')],
    'decision': {'intro': 'What to record for which output?', 'rows': [
        ('All pipelines', 'Run, input versions, output version, checks', 'Provenance.'),
        ('Critical outputs', 'Plus overrides, approvals, segregation of duties', 'Control.'),
        ('Regulatory evidence', 'Plus hash chain, anchor, WORM retention', 'Integrity.'),
        ('Debug detail', 'Observability logs, not audit', 'Volume.')]},
    'assessment': {
        'quiz': [
            Z('Events', 'Events in the log?', ['807', '120', '30', '586'], 'Over 30 days.'),
            Z('Breach', 'Which run breached controls?', ['reg_report-20261208', 'reg_report-20261216', 'reg_report-20261129', 'card_ingest-20261129'], 'Self-override.'),
            Z('Gap', 'Which pipeline has no audit?', ['marketing_extract', 'fx_rates', 'card_ingest', 'reg_report'], 'Coverage.'),
            Z('Edit', 'Break after re-hashing event 586?', ['587', '586', 'none', '1'], 'Prev link.'),
            Z('Held', '29 November report?', ['Held: control worked', 'Published', 'Breach', 'Missing'], 'Reconciled failed.'),
            Z('Approver', 'Approved 16 December?', ['a.mensah', 'j.okafor', 'svc-report', 'nobody'], 'Independent.')],
        'assignment': '<p>Design an audit framework for a platform you know: event model, storage and grants, tamper evidence, provenance, the control tests you would run daily, and how you measure coverage.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model 3, integrity 2, controls 3, coverage 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One event model.', 'Versions link runs.', 'Hash chain plus anchor.', 'Control tests daily.', 'Coverage is a metric.', 'Held runs are evidence too.'],
        'terms': [('Provenance', 'Origin of an output.'), ('Hash chain', 'Each record holds the previous hash.'), ('Anchor', 'Hash stored outside the log.'), ('Segregation of duties', 'Operator is not approver.'), ('WORM', 'Write once, read many.')],
        'configs': [('PIPELINES', 'audit.py', 'Owners, required checks, critical'), ('GENESIS', 'audit.py', 'First prev hash'), ('control_findings', 'audit.py', 'Control tests')],
        'practices': ['Audit library in the template.', 'No update grants.', 'Daily verification.', 'Evidence packs.'],
        'talking': ['Record versions, not names.', 'Tamper-evident: an edit cannot hide.', 'Controls are only real when tested.']},
    'references': [
        {'title': 'Databricks: audit log system table', 'url': 'https://docs.databricks.com/aws/en/admin/system-tables/audit-logs', 'version': 'current', 'note': 'Platform events.'},
        {'title': 'Databricks: table history', 'url': 'https://docs.databricks.com/aws/en/tables/history', 'version': 'current', 'note': 'Versions.'},
        {'title': 'AWS CloudTrail: log file integrity validation', 'url': 'https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html', 'version': 'current', 'note': 'Hash chains in practice.'},
        {'title': 'Amazon S3 Object Lock', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html', 'version': 'current', 'note': 'WORM.'}],
}
