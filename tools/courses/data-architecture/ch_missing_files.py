"""Chapter: Finding missing files and duplicate records (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/missing_files (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'missing-duplicate-files',
    'title': 'Finding Missing Files and Duplicate Records: Manifests, Hashes and Keys',
    'description': 'Use manifests, sequence numbers and content hashes to find missing, late, truncated and '
                   're-sent files, then tell real duplicates from look-alikes.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, hashlib). Auto Loader and MERGE shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Exactly-once semantics, idempotent sinks and deduplication (Module 3).', 'Source-to-target reconciliation (this module).'],
    'objectives': [
        'Find missing, late, truncated and overlapping files with a manifest and sequence numbers.',
        'Detect re-sent files by content hash, not by name.',
        'Make file ingest idempotent with a registry of processed hashes.',
        'Separate exact duplicates, corrections and genuine look-alike records.',
        'Decide what de-duplication can fix and what needs a re-send.',
    ],
    'why': '<p>File feeds fail in quiet ways. A file never arrives, arrives twice under two names, arrives cut short, or contains an hour that was already sent. The loader reads whatever is in the folder, so every one of these turns into missing or doubled money in the report.</p>'
           '<p>Over three days, Larkspur Bank\'s card processor says it sent 72 files with 15,759 rows. Loading every landed file naively gives 15,991 rows, with 509 extra exact copies. The lab finds one missing file, one late file, one truncated file, one overlap and one re-sent duplicate. Idempotent ingest and key-based de-duplication bring the data to 15,476 unique transactions and keep 8 groups of genuine look-alike payments. De-duplication cannot recover the missing file\'s 231 rows or the 40 truncated rows: only the producer can re-send those.</p>',
    'roles': ['Data Engineer', 'Integration Engineer', 'Data Reliability Engineer', 'Data Architect'],
    'outcomes': ['A file-completeness check.', 'Idempotent ingest.', 'A duplicate policy that does not delete real payments.'],
    'concepts': {
        'simple': ul(
            '<strong>A manifest</strong> is the producer\'s list of what it sent: file names, sequence numbers, row counts and hashes.',
            '<strong>A content hash</strong> (SHA-256) identifies a file by its bytes, so a re-send under a new name is still recognised.',
            '<strong>Idempotent ingest</strong>: loading the same file twice has the same effect as loading it once.',
            '<strong>A duplicate record</strong> is the same event recorded twice. Two real payments that look alike are not duplicates.'),
        'intermediate': '''
<p><strong>File checks.</strong> Compare what landed with the manifest. A gap in sequence numbers means a <em>missing</em> file (00031). Arrival more than two hours after the hour means <em>late</em> (00046, five hours). A hash mismatch with fewer rows means <em>truncated</em> (00053: 177 rows against 217); with more rows it means <em>overlap</em> (00061: 462 against 214, because the retry re-extracted the hour before). Two files with the same hash are a <em>duplicate file</em>, whatever their names.</p>
<p><strong>No manifest?</strong> Fall back to the schedule (one file per hour), sequence numbers in names, and row-count baselines. All are weaker: a schedule cannot tell a short file from a quiet hour.</p>
<p><strong>Idempotent ingest.</strong> Keep a registry of processed content hashes, and skip any file whose hash is already there. The re-sent file is skipped, and running the whole ingest again loads 0 rows. Auto Loader keeps similar state by file path; content hashes also catch a renamed re-send.</p>''',
        'advanced': '''
<p><strong>Three kinds of "duplicate" record.</strong> <em>Exact copies</em>: every field is identical, from overlaps and double loads (254 after idempotent ingest). <em>Versions</em>: same key, newer version, from corrections (6 keys); keep the latest. <em>Look-alikes</em>: same amount, merchant and minute but different transaction ids. These are two real payments, such as two coffees, and there are 8 such groups. De-duplicating on business fields without the key would delete real money.</p>
<p><strong>Order of operations.</strong> First file-level idempotency, which is cheap and stops whole-file doubles. Then key-level de-duplication, latest version wins (MERGE on txn_id). Then reconcile against the manifest totals for what remains missing.</p>
<p><strong>What de-duplication cannot do.</strong> It removes extras; it cannot create rows that never arrived. The missing 15 Dec 06:00 file (231 rows) and the 40 truncated rows still need a re-send, and the report must show them as open breaks until they arrive.</p>''',
        'architect': '''
<p><strong>Ask producers for manifests.</strong> Write it into the contract: a manifest per batch with sequence numbers, row counts and hashes, plus a completion marker (a <code>_SUCCESS</code> file or manifest written last). Consumers start only when the manifest is complete.</p>
<p><strong>Keys are a contract item.</strong> A stable, unique event id from the source, with a version or update timestamp, is what makes de-duplication safe. Without it, every duplicate rule is a guess.</p>
<p><strong>Quarantine, don\'t delete.</strong> Move truncated and overlapping files to quarantine with the finding, ingest the valid portion only if the contract allows, and keep an audit trail of every skip and de-duplication.</p>''',
    },
    'diagrams': [
        {'id': 'findings', 'title': 'Five file problems in three days',
         'caption': 'From the lab: each problem has its own signal.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ff-t ff-d" class="dg">
<title id="ff-t">File findings</title>
<desc id="ff-d">Missing: gap in sequence 00031. Late: 00046 five hours after due. Truncated: 00053, 177 rows against 217 and a hash mismatch. Overlap: 00061, 462 rows against 214. Duplicate: 00021 and its resend share one hash.</desc>
<g class="dg-txt"><text x="20" y="30">problem</text><text x="170" y="30">file</text><text x="380" y="30">signal</text></g>
<line class="dg-line" x1="20" y1="40" x2="620" y2="40"/>
<g class="dg-mut"><text x="20" y="65">missing</text><text x="170" y="65">00031</text><text x="380" y="65">sequence gap</text>
<text x="20" y="92">late</text><text x="170" y="92">00046</text><text x="380" y="92">arrived 5 h after due</text>
<text x="20" y="119">truncated</text><text x="170" y="119">00053</text><text x="380" y="119">hash differs, 177 of 217 rows</text>
<text x="20" y="146">overlap</text><text x="170" y="146">00061</text><text x="380" y="146">hash differs, 462 of 214 rows</text>
<text x="20" y="173">duplicate file</text><text x="170" y="173">00021 + _resend</text><text x="380" y="173">same SHA-256, different name</text></g></svg>'''},
        {'id': 'dups', 'title': 'From 15,991 rows to 15,476 transactions',
         'caption': 'File idempotency first, then key-level de-duplication; look-alikes survive because their keys differ.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="dd-t dd-d" class="dg">
<title id="dd-t">De-duplication steps</title>
<desc id="dd-d">Naive load 15,991 rows; idempotent ingest skips the re-sent file giving 15,736; latest version per txn_id gives 15,476; 8 look-alike groups kept; 231 plus 40 rows still missing.</desc>
<rect class="dg-warn" x="20" y="40" width="160" height="50"/><text class="dg-txt" x="30" y="62">naive 15,991</text><text class="dg-mut" x="30" y="80">509 exact extras</text>
<rect class="dg-box" x="230" y="40" width="160" height="50"/><text class="dg-txt" x="240" y="62">hash registry 15,736</text><text class="dg-mut" x="240" y="80">re-send skipped</text>
<rect class="dg-box" x="440" y="40" width="180" height="50"/><text class="dg-txt" x="450" y="62">by key 15,476</text><text class="dg-mut" x="450" y="80">8 look-alikes kept</text>
<line class="dg-line" x1="180" y1="65" x2="230" y2="65"/><line class="dg-line" x1="390" y1="65" x2="440" y2="65"/>
<text class="dg-mut" x="20" y="125">still missing: 231 rows (file 00031) + 40 truncated rows -> re-send</text></svg>'''},
    ],
    'lab': {
        'goal': 'Check three days of an hourly feed against its manifest, ingest it idempotently and de-duplicate records safely.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python files_lab.py</code>. Match each file finding to the signal that found it.',
            '<strong>Explain</strong> why the re-sent file is caught by hash and would be missed by name.',
            '<strong>De-duplicate</strong> on (booked, merchant, amount) instead of txn_id. How many real payments do you lose?',
            '<strong>Remove</strong> the manifest and detect problems from the schedule and sequence numbers only. Which finding disappears?',
            '<strong>Ingest</strong> only the rows of the overlap file that belong to its own hour.',
        ],
        'code': [
            tested('files.py: manifest checks, idempotent ingest, de-duplication', 'missing_files/files.py'),
            tested('files_lab.py', 'missing_files/files_lab.py', 'missing_files/files_lab'),
            tested('test_files.py', 'missing_files/test_files.py'),
        ],
        'verify': ul('One each of missing, late, truncated, overlap and duplicate file.', 'Re-run of ingest loads 0 rows.', '15,736 rows de-duplicated to 15,476; 8 look-alike groups kept.'),
        'extend': ul('Write the file registry as a Delta table and the de-duplication as MERGE.', 'Add a completion marker and start ingest only when it exists.'),
    },
    'scenarios': [
        {'id': 'sc-resend', 'title': 'The re-send with a new name', 'industry': 'Banking', 'kind': 'Duplicate file', 'context': 'Producer support re-sent a file.', 'architecture': 'SFTP to landing.', 'volume': 'One hour.',
         'problem': 'Hour counted twice.', 'symptoms': ul('Totals high for one hour.'), 'impact': 'Overstated report.',
         'investigation': ol('Hash of landed files.'), 'root_cause': 'Ingest keyed on file name.', 'mitigation': 'Rows removed.',
         'solution': 'Registry of processed content hashes.',
         'steps': ol('Hash on landing.', 'Skip known hashes.', 'Log skips.'),
         'code': snippet('Auto Loader (untested)', '''(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "csv")
   .option("cloudFiles.schemaLocation", "/Volumes/larkspur/meta/schemas/cards")
   .load("/Volumes/larkspur/landing/cards/")
   .selectExpr("*", "_metadata.file_name AS file_name", "_metadata.file_modification_time AS file_time"))''', 'python', 'untested'),
         'alternatives': ul('Producer sequence numbers.'), 'tradeoffs': 'Hashing cost.', 'validation': 'Re-send test.', 'monitoring': 'Skipped files.',
         'interview': '"Identify files by content, not by name."'},
        {'id': 'sc-lookalike', 'title': 'The de-duplication that deleted payments', 'industry': 'Banking', 'kind': 'Over-deduplication', 'context': 'Rule on amount, merchant, minute.', 'architecture': 'Silver.', 'volume': 'Dozens a day.',
         'problem': 'Real payments removed.', 'symptoms': ul('Customer complaints.'), 'impact': 'Understated totals.',
         'investigation': ol('Compared ids of removed rows.'), 'root_cause': 'No key in the rule.', 'mitigation': 'Rows restored.',
         'solution': 'De-duplicate on the source event id and version only.',
         'steps': ol('Require ids in contract.', 'MERGE on key.'), 'code': snippet('MERGE (untested)', '''MERGE INTO silver.card_txn t
USING (SELECT * FROM staged QUALIFY row_number() OVER (PARTITION BY txn_id ORDER BY version DESC) = 1) s
ON t.txn_id = s.txn_id
WHEN MATCHED AND s.version > t.version THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *''', 'sql', 'untested'),
         'alternatives': ul('Hash of all fields.'), 'tradeoffs': 'Needs a reliable key.', 'validation': 'Look-alike test set.', 'monitoring': 'Rows removed per rule.',
         'interview': '"Two coffees are not a duplicate."'},
        {'id': 'sc-trunc', 'title': 'The file that stopped at row 177', 'industry': 'Banking', 'kind': 'Truncation', 'context': 'Network drop during transfer.', 'architecture': 'SFTP.', 'volume': '40 rows.',
         'problem': 'Short file loaded.', 'symptoms': ul('Hash mismatch.', 'Rows below manifest.'), 'impact': 'Missing transactions.',
         'investigation': ol('Manifest comparison.'), 'root_cause': 'No integrity check.', 'mitigation': 'Re-send.',
         'solution': 'Verify hash and row count before ingest; quarantine on mismatch.',
         'steps': ol('Manifest.', 'Verify.', 'Quarantine.'), 'code': snippet('Check', '''if sha256(file) != manifest.sha256: quarantine(file, "hash mismatch")''', 'python', 'illustrative'),
         'alternatives': ul('S3 checksums on upload.'), 'tradeoffs': 'Producer must compute hashes.', 'validation': 'Truncate a file.', 'monitoring': 'Quarantined files.',
         'interview': '"De-duplication removes extras; it cannot recover missing rows."'},
    ],
    'questions': [
        Q(1, 'E', 'manifest', 'Conceptual', 'What does a manifest contain?', 'Producer list.', 'File names, sequence numbers, row counts and content hashes for a batch.', 'Foundations.', 'Schedules.', 'No manifest.', 'What was sent.'),
        Q(2, 'E', 'hash', 'Multiple choice', 'How do you recognise a re-sent file with a new name?', 'Content.', 'By its content hash.', 'Files.', 'Name.', 'Name matching.', 'Hash.', '#concepts',
          options=['Same content hash', 'Same file name', 'Same arrival time', 'Same size only'], answer=0),
        Q(3, 'E', 'idem', 'Conceptual', 'What is idempotent ingest?', 'Repeatable.', 'Loading the same input twice has the same effect as once; here, skip content hashes already processed.', 'Ingest.', 'Truncate and reload.', 'Appending blindly.', 'Same effect.'),
        Q(4, 'E', 'lookalike', 'Conceptual', 'Two payments: same amount, merchant and minute, different ids. Duplicate?', 'Key.', 'No: different event ids mean two real payments.', 'Records.', 'Yes.', 'Business-field dedupe.', 'Not a duplicate.'),
        Q(5, 'I', 'gap', 'Scenario', 'Sequence numbers 30 and 32 landed but not 31. What next?', 'Missing.', 'Raise a missing-file break, ask the producer to re-send, hold or flag the report.', 'Operations.', 'Wait.', 'Ignoring gaps.', 'Re-send.', '#lab'),
        Q(6, 'I', 'overlap', 'Scenario', 'A file has 462 rows against a manifest of 214. What happened and what do you do?', 'Overlap.', 'The retry included the previous hour; key-level de-duplication removes the 248 extra copies, and the file is flagged.', 'Analysis.', 'Reject the file.', 'Loading twice.', 'Dedupe on key.', '#lab'),
        Q(7, 'I', 'sql', 'SQL', 'Find gaps in file sequence numbers.', 'LAG.', "SELECT prev_seq + 1 AS first_missing, seq - 1 AS last_missing\nFROM (SELECT seq, LAG(seq) OVER (ORDER BY seq) AS prev_seq FROM landed_files) x\nWHERE seq - prev_seq > 1;", 'Files.', 'Calendar table.', 'Counting files only.', 'LAG.', '#lab',
          output='first_missing=31  last_missing=31'),
        Q(8, 'I', 'coding', 'Coding', 'Write latest-version-per-key de-duplication.', 'Dict.', "def dedupe(rows):\n    best = {}\n    for r in rows:\n        k = r['txn_id']\n        if k not in best or r['version'] > best[k]['version']:\n            best[k] = r\n    return list(best.values())", 'Records.', 'Sort and group.', 'Keeping first seen.', 'Latest wins.', '#lab',
          output='15,736 rows -> 15,476 rows'),
        Q(9, 'A', 'cannot', 'Scenario', 'After de-duplication, is the data complete?', 'Limits.', 'No: 231 rows from the missing file and 40 truncated rows are still absent; only a re-send fixes that.', 'Analysis.', 'Yes.', 'Assuming dedupe fixes all.', 'Re-send.', '#lab'),
        Q(10, 'A', 'contract', 'Scenario', 'What should the producer contract say about files?', 'Contract.', 'Manifest per batch with sequence, rows and SHA-256; completion marker; stable event id and version; re-send procedure.', 'Contracts.', 'Nothing.', 'Implicit rules.', 'Manifest and keys.', '#concepts'),
        Q(11, 'A', 'nomanifest', 'Scenario', 'The producer cannot send manifests. What do you use?', 'Fallbacks.', 'Schedule, sequence numbers in names, row-count baselines, content hashes; accept weaker detection of truncation.', 'Design.', 'Nothing.', 'Trusting arrival.', 'Weaker signals.', '#concepts'),
        Q(12, 'A', 'order', 'Scenario', 'In what order do file and record checks run?', 'Order.', 'File integrity and idempotency first, then key-level de-duplication, then reconciliation against manifest totals.', 'Design.', 'Records first.', 'Dedupe before integrity.', 'Files, keys, totals.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design file ingestion for Larkspur Bank\'s 40 file feeds.', 'Components.', 'Contracted manifests and completion markers; hash and row-count verification at landing; quarantine; content-hash registry; Auto Loader or event-driven ingest; MERGE on event id and version; reconciliation of totals; break register for missing data; alerts for gaps and late files.', 'Synthesis.', 'Folder polling.', 'Name-based tracking.', 'Manifest to MERGE.', '#concepts'),
        Q(14, 'X', 'nokey', 'Open-ended', 'The source has no event id. How do you de-duplicate?', 'Trade-off.', 'Ask for one first; meanwhile hash all fields plus file and line position, accept only exact-copy removal, and never remove look-alikes on business fields.', 'Design.', 'Business-field dedupe.', 'Guessing.', 'Request a key.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Auto Loader file tracking and _metadata columns; Delta MERGE; S3 checksums (SHA-256) and object integrity; S3 event notifications; AWS Transfer Family for SFTP; Glue Data Quality row-count rules.', 'Tooling.', 'Custom scripts only.', 'Tool before contract.', 'Contract first.', '#concepts'),
    ],
    'mistakes': [
        M('Tracking files by name', 'Simple.', 'Re-sends double-count.', 'Content hash.', 'Immutable names with sequence.'),
        M('Dedupe on business fields', 'No key needed.', 'Real payments deleted.', 'Event id and version.', 'Exact full-row copies.'),
        M('Loading unverified files', 'Fast.', 'Truncated data loaded.', 'Hash and row checks.', 'None.'),
        M('Believing dedupe fixes gaps', 'Optimism.', 'Missing rows stay missing.', 'Re-send and break register.', 'None.')],
    'decision': {'intro': 'Which check for which problem?', 'rows': [
        ('Missing file', 'Sequence gap or schedule', 'Re-send.'),
        ('Re-sent file', 'Content hash registry', 'Skip.'),
        ('Truncated or overlapping file', 'Hash and row count against manifest', 'Quarantine or dedupe.'),
        ('Duplicate records', 'Event id and version', 'MERGE latest.')]},
    'assessment': {
        'quiz': [
            Z('Naive', 'Rows from naive load?', ['15,991', '15,476', '15,736', '15,759'], 'Everything landed.'),
            Z('Clean', 'Unique transactions after de-duplication?', ['15,476', '15,736', '15,991', '15,759'], 'Latest per key.'),
            Z('Rerun', 'Rows loaded on re-run?', ['0', '15,736', '231', '1'], 'Idempotent.'),
            Z('Look', 'Look-alike groups kept?', ['8', '0', '6', '254'], 'Real payments.'),
            Z('Trunc', 'Rows in the truncated file?', ['177 of 217', '462 of 214', '231', '40 of 217'], 'Hash mismatch.'),
            Z('Gone', 'Rows only a re-send can recover?', ['231 + 40', '254', '509', '0'], 'Missing and truncated.')],
        'assignment': '<p>For a file feed you know, define the manifest, the landing checks, the quarantine rules, the hash registry, the de-duplication key and how missing data is tracked until re-sent.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: manifest 2, checks 3, idempotency 2, dedupe and gaps 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Manifest: seq, rows, hash.', 'Hash identifies content.', 'Registry makes ingest idempotent.', 'Dedupe on event id and version.', 'Look-alikes are real.', 'Gaps need re-sends.'],
        'terms': [('Manifest', 'Producer\'s list of a batch.'), ('Content hash', 'SHA-256 of bytes.'), ('Idempotent', 'Repeatable with same effect.'), ('Overlap', 'Rows sent twice across files.'), ('Completion marker', 'Signal that a batch is complete.')],
        'configs': [('deadline', 'files.py', '2 hours'), ('registry', 'files.py', 'Processed hashes'), ('dedupe', 'files.py', 'Latest version per txn_id')],
        'practices': ['Manifest in the contract.', 'Verify before ingest.', 'Quarantine, don\'t delete.', 'Audit every skip.'],
        'talking': ['Identify files by content, not by name.', 'Two coffees are not a duplicate.', 'Dedupe removes extras; it cannot recover missing rows.']},
    'references': [
        {'title': 'Databricks: Auto Loader', 'url': 'https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/', 'version': 'current', 'note': 'File tracking.'},
        {'title': 'Databricks: MERGE INTO', 'url': 'https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into', 'version': 'current', 'note': 'Upserts.'},
        {'title': 'Amazon S3: checking object integrity', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity.html', 'version': 'current', 'note': 'Checksums.'}],
}
