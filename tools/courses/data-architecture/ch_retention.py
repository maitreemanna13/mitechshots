"""Chapter: Retention, deletion and privacy by design (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/retention (Python standard library).
All records and periods are illustrative. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'retention-deletion-privacy',
    'title': 'Retention, Deletion and Privacy by Design: When Is Data Really Gone?',
    'description': 'Apply a retention schedule with legal holds, follow an erasure request through every copy, '
                   'and design so that deletion is fast by construction.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Delta Lake behaviour as documented for current Databricks runtimes. Not legal advice.',
    'lab_minutes': 35,
    'prerequisites': ['Classification, masking, tokenisation and encryption (this module).', 'Lineage (this module).'],
    'objectives': [
        'Write a retention schedule with triggers, periods and legal holds.',
        'Run a retention sweep and measure what is overdue.',
        'Trace an erasure request through every copy, including history and backups.',
        'Delete correctly in Delta Lake (DELETE, purge, VACUUM).',
        'Design pipelines so personal data is easy to delete.',
    ],
    'why': '<p>Harbour Bank keeps everything forever "just in case". Its privacy team now receives erasure requests every week, and nobody can say when a person\'s data has really gone. Deleted rows survive in table history, backups, feature stores and vendor exports.</p>'
           '<p>The lab applies a five-class retention schedule to 4,000 records. Because no sweep has ever run, 1,913 should already have been deleted, the median one more than five years ago. Five are on legal hold and must be kept. It then follows one erasure request through six stores. Identifiers are copied everywhere, so the data is fully gone only after 35 days, when the backups rotate, which is over the 30-day limit used in the lab. With identifiers tokenised at ingestion, only the token vault holds them, and deleting the vault entry finishes in 1 day.</p>',
    'roles': ['Data Architect', 'Privacy Officer', 'Data Engineer', 'Records Manager'],
    'outcomes': ['A retention schedule as data.', 'An erasure runbook across copies.', 'A privacy-by-design pipeline pattern.'],
    'concepts': {
        'simple': ul(
            '<strong>Retention schedule</strong>: how long each class of record is kept, counted from a trigger (created, account closed, consent withdrawn).',
            '<strong>Legal hold</strong>: an instruction to keep records, which overrides the schedule.',
            '<strong>Erasure request</strong>: a person asks for their data to be deleted, under rules such as GDPR Article 17, with exceptions.',
            '<strong>Privacy by design</strong>: building systems so they collect, copy and keep as little personal data as possible.'),
        'intermediate': '''
<p><strong>Schedule as data.</strong> Store the schedule in a table: class, trigger, period, legal basis, owner. Tag each dataset with its class. A daily sweep then finds records past their date that are not on hold. In the lab, web sessions dominate (1,392 overdue): short-lived data that was never cleaned up.</p>
<p><strong>Triggers matter.</strong> "Seven years after the account closed" cannot be applied to an open account: the trigger has not happened, so the record is kept. You need the trigger event (closure date, consent withdrawal) in the data, or the schedule cannot run.</p>
<p><strong>Legal holds win.</strong> Records for customers under litigation or investigation are kept, whatever the schedule says. Holds need an owner, a reason and a review date. Otherwise they become a reason to keep everything.</p>''',
        'advanced': '''
<p><strong>Deleted is not gone.</strong> In Delta Lake, <code>DELETE</code> writes a new table version. The old data files remain for time travel until <code>VACUUM</code> removes files older than the retention threshold (7 days by default, configurable). With deletion vectors, rows are marked as deleted without rewriting files; <code>REORG TABLE ... APPLY (PURGE)</code> rewrites the files so that a later VACUUM can remove the old ones. Your erasure clock includes that history period.</p>
<p><strong>Every copy counts.</strong> The lab\'s design A has five copies with identifiers. Bronze is gone after 33 days (3 days to process plus 30 days of history), the feature store after 14, the vendor after 10, and backups after 35 days of rotation. The slowest copy decides. If a backup is restored, the erasure must be applied again: keep a suppression list of erased IDs and replay it after any restore.</p>
<p><strong>Use lineage.</strong> The lineage graph from the earlier chapter tells you where a person\'s data has gone. Without it, an erasure runbook is a guess.</p>''',
        'architect': '''
<p><strong>Privacy by design.</strong> Replace direct identifiers with tokens at ingestion, and keep the mapping in one vault (or encrypt identifiers under per-person keys). Bronze, silver, gold, features and exports then hold tokens. Erasure deletes one vault entry and is complete in a day. Your privacy team must decide whether tokens left elsewhere still count as personal data; with the mapping destroyed, the case is much stronger.</p>
<p><strong>Minimise.</strong> Collect only what a stated purpose needs, keep raw zones short (days, not years), aggregate early, and do not export identifiers to vendors that only need contact through an API.</p>
<p><strong>Prove it.</strong> Log each sweep and erasure: what was deleted, from where, when, and what is on hold and why. Regulators and auditors ask for evidence, not intentions. GDPR also requires a response to a request within a month in most cases, so the slowest copy must fit inside that time.</p>''',
    },
    'diagrams': [
        {'id': 'copies', 'title': 'When is the data really gone?',
         'caption': 'From the lab: design A completes after 35 days because of backups; design B after 1 day.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="cp2-t cp2-d" class="dg">
<title id="cp2-t">Erasure timeline</title>
<desc id="cp2-d">Design A: silver gone after 8 days, vendor 10, feature store 14, bronze 33, backups 35, over a 30-day limit. Design B: token vault gone after 1 day.</desc>
<g class="dg-mut"><text x="10" y="35">silver</text><text x="10" y="60">vendor</text><text x="10" y="85">features</text><text x="10" y="110">bronze</text><text x="10" y="135">backups</text><text x="10" y="180">B: vault</text></g>
<rect class="dg-box" x="100" y="23" width="112" height="16"/><rect class="dg-box" x="100" y="48" width="140" height="16"/><rect class="dg-box" x="100" y="73" width="196" height="16"/>
<rect class="dg-warn" x="100" y="98" width="462" height="16"/><rect class="dg-warn" x="100" y="123" width="490" height="16"/><rect class="dg-acc" x="100" y="168" width="14" height="16"/>
<line class="dg-line" x1="520" y1="15" x2="520" y2="150"/><text class="dg-txt" x="490" y="162">30-day limit</text>
<text class="dg-mut" x="100" y="210">14 px per day; design A complete at day 35, design B at day 1</text></svg>'''},
        {'id': 'pbd', 'title': 'Tokenise at ingestion',
         'caption': 'Only the vault holds identifiers; everything downstream holds tokens.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="pb-t pb-d" class="dg">
<title id="pb-t">Privacy by design pipeline</title>
<desc id="pb-d">Source records pass through a tokeniser that writes identifiers to a vault and tokens to bronze, silver, gold, features and exports. Erasure deletes the vault entry.</desc>
<rect class="dg-box" x="20" y="55" width="100" height="45"/><text class="dg-txt" x="35" y="82">source</text>
<rect class="dg-acc" x="150" y="55" width="110" height="45"/><text class="dg-txt" x="162" y="82">tokeniser</text>
<rect class="dg-warn" x="150" y="120" width="110" height="30"/><text class="dg-txt" x="165" y="140">vault (ids)</text>
<rect class="dg-box" x="300" y="55" width="320" height="45"/><text class="dg-txt" x="315" y="82">bronze, silver, gold, features, exports: tokens</text>
<line class="dg-line" x1="120" y1="77" x2="150" y2="77"/><line class="dg-line" x1="260" y1="77" x2="300" y2="77"/><line class="dg-line" x1="205" y1="100" x2="205" y2="120"/>
<text class="dg-mut" x="300" y="135">erasure: delete one vault entry</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run a retention sweep with legal holds, then compare erasure timelines for two designs.',
        'setup': '<p>Python 3.10 or later; standard library only. Periods are illustrative assumptions.</p>',
        'steps': [
            '<strong>Run</strong> <code>python retain_lab.py</code>. Which class would you sweep first, and why?',
            '<strong>Add</strong> a hold for a customer with many overdue records. How does the sweep change?',
            '<strong>Reduce</strong> bronze history from 30 to 7 days and backups to 28 days. Does design A meet the limit?',
            '<strong>Write</strong> the restore procedure that replays erasures after a backup is restored.',
            '<strong>List</strong> which copies in your own platform hold direct identifiers.',
        ],
        'code': [
            tested('retain.py: schedule, sweep and erasure model', 'retention/retain.py'),
            tested('retain_lab.py', 'retention/retain_lab.py', 'retention/retain_lab'),
            tested('test_retain.py', 'retention/test_retain.py'),
        ],
        'verify': ul('1,913 records to delete, 5 on legal hold.', 'Design A: 35 days, slowest copy nightly backups.', 'Design B: 1 day; one copy holds identifiers.'),
        'extend': ul('Run DELETE, REORG ... APPLY (PURGE) and VACUUM on a Delta table in Databricks Free Edition and check the history.', 'Store the schedule as a table and the sweep as SQL.'),
    },
    'scenarios': [
        {'id': 'sc-forever', 'title': 'Keeping everything forever', 'industry': 'Banking', 'kind': 'Retention', 'context': 'No sweeps had ever run.', 'architecture': 'Lakehouse.', 'volume': '48% of sampled records overdue.',
         'problem': 'Data kept years past its period.', 'symptoms': ul('Web sessions from 2015.'), 'impact': 'Regulatory finding and breach exposure.',
         'investigation': ol('Applied the schedule to a sample.'), 'root_cause': 'Schedule only on paper.', 'mitigation': 'One-off sweep with review.',
         'solution': 'Schedule as data, dataset tags, daily sweep with holds and logs.',
         'steps': ol('Tag datasets.', 'Sweep.', 'Log.'), 'code': snippet('Sweep', '''DELETE FROM web_sessions WHERE created < current_date() - INTERVAL 90 DAYS AND customer NOT IN (SELECT customer FROM legal_holds)''', 'sql'),
         'alternatives': ul('Partition drops.'), 'tradeoffs': 'Lost history for analytics.', 'validation': 'Overdue count zero.', 'monitoring': 'Sweep logs.',
         'interview': '"A schedule that never runs is not a control."'},
        {'id': 'sc-timetravel', 'title': 'Deleted but still readable', 'industry': 'Banking', 'kind': 'Delta Lake', 'context': 'Erasure ran DELETE on silver.', 'architecture': 'Delta tables.', 'volume': 'One customer.',
         'problem': 'Data readable with VERSION AS OF.', 'symptoms': ul('Audit query found the person.'), 'impact': 'Incomplete erasure.',
         'investigation': ol('Checked table history.'), 'root_cause': 'No purge or VACUUM.', 'mitigation': 'Purged and vacuumed.',
         'solution': 'Erasure runbook: DELETE, REORG ... APPLY (PURGE) when deletion vectors are on, VACUUM after the retention period.',
         'steps': ol('Delete.', 'Purge.', 'Vacuum.'), 'code': snippet('Delta', '''DELETE FROM silver.customer WHERE customer_id = 'C0123';
REORG TABLE silver.customer APPLY (PURGE);
VACUUM silver.customer;   -- removes files older than the retention threshold''', 'sql'),
         'alternatives': ul('Shorter history.'), 'tradeoffs': 'Less time travel.', 'validation': 'Version query fails.', 'monitoring': 'History retention settings.',
         'interview': '"In a lakehouse, deleted is not gone until the history is."'},
        {'id': 'sc-backup', 'title': 'The restore that brought people back', 'industry': 'Banking', 'kind': 'Backups', 'context': 'A backup was restored after an incident.', 'architecture': 'Nightly backups.', 'volume': '14 erased people.',
         'problem': 'Erased people reappeared.', 'symptoms': ul('Complaints.'), 'impact': 'Repeat breach.',
         'investigation': ol('Compared erasure log.'), 'root_cause': 'No suppression replay.', 'mitigation': 'Re-erased.',
         'solution': 'Keep a suppression list and replay it after every restore.',
         'steps': ol('Log erasures.', 'Replay on restore.', 'Verify.'), 'code': snippet('Replay', '''DELETE FROM silver.customer WHERE customer_id IN (SELECT id FROM erasure_log)''', 'sql'),
         'alternatives': ul('Encrypted backups with per-person keys.'), 'tradeoffs': 'Process overhead.', 'validation': 'Restore drills.', 'monitoring': 'Replay logs.',
         'interview': '"Backups are a copy too."'},
    ],
    'questions': [
        Q(1, 'E', 'schedule', 'Conceptual', 'What does a retention schedule entry contain?', 'Fields.', 'Record class, trigger event, retention period, legal basis and owner.', 'Foundations.', 'Just a period.', 'Periods without triggers.', 'Class, trigger, period, basis, owner.'),
        Q(2, 'E', 'hold', 'Multiple choice', 'What overrides a retention schedule?', 'Holds.', 'A legal hold.', 'Rules.', 'A user request.', 'Deleting held data.', 'Legal hold.', '#concepts',
          options=['A legal hold', 'A dashboard filter', 'A cost saving', 'A schema change'], answer=0),
        Q(3, 'E', 'pbd', 'Conceptual', 'What is privacy by design?', 'Build it in.', 'Building systems to collect, copy and keep as little personal data as possible, with protection built in from the start.', 'Principles.', 'Privacy reviews at the end.', 'Adding privacy later.', 'Built in.'),
        Q(4, 'E', 'copies', 'Conceptual', 'Name four places a deleted record may survive.', 'Copies.', 'Table history (time travel), backups, feature stores or caches, and exports to vendors.', 'Erasure.', 'Logs.', 'Forgetting backups.', 'History, backups, features, exports.'),
        Q(5, 'I', 'trigger', 'Scenario', 'Transactions are kept seven years after account closure. What do you need in the data?', 'Trigger.', 'The account closure date; without it the schedule cannot run, and open accounts are kept.', 'Design.', 'Created date.', 'Using created date instead.', 'Trigger date.', '#concepts'),
        Q(6, 'I', 'delta', 'Scenario', 'After DELETE, an auditor reads the row with VERSION AS OF. Why, and what fixes it?', 'History.', 'Old files remain for time travel; purge deletion vectors with REORG ... APPLY (PURGE) and run VACUUM after the retention threshold.', 'Delta.', 'Shorter retention.', 'Assuming DELETE removes files.', 'Purge and vacuum.', '#concepts'),
        Q(7, 'I', 'slowest', 'Scenario', 'In design A, which copy decides when erasure is complete?', 'Max.', 'The slowest: nightly backups at 35 days, over the 30-day limit.', 'Timeline.', 'Average.', 'Ignoring backups.', 'Backups.', '#lab'),
        Q(8, 'I', 'sql', 'SQL', 'Write a sweep that deletes web sessions older than 90 days except for customers on legal hold.', 'Holds.', "DELETE FROM web_sessions\nWHERE created < current_date() - INTERVAL 90 DAYS\n  AND customer NOT IN (SELECT customer FROM legal_holds);", 'Retention.', 'Partition drop.', 'Ignoring holds.', 'Delete with hold exclusion.', '#lab',
          output='num_affected_rows: 1392'),
        Q(9, 'A', 'restore', 'Scenario', 'A backup is restored. How do you stop erased people reappearing?', 'Suppression.', 'Keep an erasure log and replay it after any restore; verify before reopening access.', 'Operations.', 'Per-person keys.', 'Assuming backups expire in time.', 'Replay suppression list.', '#concepts'),
        Q(10, 'A', 'tokenise', 'Scenario', 'Why does tokenising at ingestion make erasure fast?', 'One copy.', 'Only the vault holds identifiers; deleting one entry leaves other copies with unlinkable tokens, so erasure takes about a day.', 'Design.', 'Encrypt per person.', 'Copying identifiers everywhere.', 'One place to delete.', '#lab'),
        Q(11, 'A', 'vendor', 'Scenario', 'Marketing sends identifiers to a vendor that deletes within 10 days. How do you improve this?', 'Minimise.', 'Send tokens and offer contact through an API with consent checks, so the vendor never holds identifiers.', 'Minimisation.', 'Shorter contract terms.', 'Bulk exports.', 'Do not export identifiers.', '#concepts'),
        Q(12, 'A', 'evidence', 'Scenario', 'An auditor asks you to prove the schedule is applied. What do you show?', 'Logs.', 'Sweep logs (what, where, when), overdue counts over time, holds with reasons and review dates, and erasure logs with completion dates.', 'Assurance.', 'Policy document.', 'Showing intentions only.', 'Logs and metrics.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s retention and erasure architecture.', 'Components.', 'Schedule table; dataset class tags; trigger dates in data; daily sweep with holds; Delta purge and VACUUM settings; lineage-driven erasure runbook; suppression list for restores; tokenisation at ingestion; logs and dashboards.', 'Synthesis.', 'Manual deletion.', 'Paper schedule.', 'Schedule as data plus design.', '#concepts'),
        Q(14, 'X', 'tension', 'Open-ended', 'How do you balance long retention for regulation with erasure rights?', 'Exceptions.', 'Keep what a legal obligation requires, restrict its use to that purpose, minimise identifiers in analytical copies, and erase everything else; privacy and legal teams decide the exceptions.', 'Judgement.', 'Keep everything.', 'Treating rights as absolute or ignored.', 'Purpose-limited retention.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which features help on Databricks and AWS?', 'Stack.', 'Delta DELETE, REORG PURGE and VACUUM with retention settings; Unity Catalog tags and lineage; S3 Lifecycle and Object Lock for records; AWS Backup with retention rules; KMS keys for crypto-shredding.', 'Tooling.', 'Custom scripts.', 'Relying on one feature.', 'Combine features.', '#concepts'),
    ],
    'mistakes': [
        M('Keeping everything forever', 'Might be useful.', 'Breach exposure and findings.', 'Schedule and sweep.', 'Legal obligation.'),
        M('Trusting DELETE alone', 'It looks gone.', 'Time travel still reads it.', 'Purge and VACUUM.', 'None.'),
        M('Forgetting backups', 'Out of sight.', 'Erased people reappear.', 'Suppression replay.', 'None.'),
        M('Identifiers in every layer', 'Convenient joins.', 'Slow erasure.', 'Tokenise at ingestion.', 'Small systems.')],
    'decision': {'intro': 'How to make deletion reliable?', 'rows': [
        ('Short-lived data (sessions)', 'Short periods, partition drops', 'Cheap, fast.'),
        ('Long regulatory records', 'Keep, restrict purpose, holds', 'Obligation.'),
        ('Erasure across layers', 'Tokenise at ingestion', 'One place to delete.'),
        ('Backups', 'Suppression replay or per-person keys', 'Copies come back.')]},
    'assessment': {
        'quiz': [
            Z('Del', 'Records due for deletion in the lab?', ['1,913', '2,082', '5', '4,000'], 'No sweep ever ran.'),
            Z('Hold', 'Records on legal hold?', ['5', '0', '1,913', '2'], 'Holds win.'),
            Z('A', 'Days to complete erasure in design A?', ['35', '30', '1', '10'], 'Backups.'),
            Z('B', 'Days in design B?', ['1', '35', '0', '7'], 'Vault only.'),
            Z('Vac', 'What removes old Delta files?', ['VACUUM', 'DELETE', 'OPTIMIZE', 'DESCRIBE'], 'After retention.'),
            Z('Top', 'Class with most overdue records?', ['web_session', 'transaction', 'kyc_document', 'call_recording'], '1,392.')],
        'assignment': '<p>Write a retention schedule for five record classes you know, list every copy of one person\'s data in your platform, calculate the erasure timeline, and redesign it to finish within a month.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: schedule 3, copies 2, timeline 2, redesign 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Schedule as data.', 'Triggers in the data.', 'Holds override.', 'Slowest copy decides.', 'Purge and VACUUM.', 'Tokenise at ingestion.'],
        'terms': [('Retention period', 'How long to keep.'), ('Trigger', 'Event that starts the period.'), ('Legal hold', 'Instruction to keep.'), ('Suppression list', 'Erased IDs replayed after restore.'), ('VACUUM', 'Removes old Delta files.')],
        'configs': [('SCHEDULE', 'retain.py', 'Classes and periods'), ('LEGAL_HOLDS', 'retain.py', 'Held customers'), ('delta.deletedFileRetentionDuration', 'Delta table', 'History kept')],
        'practices': ['Log sweeps.', 'Review holds.', 'Restore drills.', 'Minimise exports.'],
        'talking': ['A schedule that never runs is not a control.', 'Deleted is not gone until the history is.', 'Backups are a copy too.']},
    'references': [
        {'title': 'Databricks: VACUUM', 'url': 'https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum', 'version': 'current', 'note': 'Removing old files.'},
        {'title': 'Databricks: deletion vectors', 'url': 'https://docs.databricks.com/aws/en/tables/features/deletion-vectors', 'version': 'current', 'note': 'Purge.'},
        {'title': 'GDPR Article 17: right to erasure', 'url': 'https://gdpr-info.eu/art-17-gdpr/', 'version': 'Regulation (EU) 2016/679', 'note': 'Legal text; not legal advice.'}],
}
