"""Chapter: Delta Lake Internals (Module 4, Modern Data Lakehouse and Databricks).

Written from the Delta Lake protocol specification and the Delta Lake documentation on concurrency control;
explanations, code, examples and diagrams are original. Tested code: a Python model of the transaction log and its
conflict checks, and a PySpark script that prints the log of a real Delta table (delta-spark 3.2), in
tools/course_code/delta_log.
"""

CHAPTER = {
    'slug': 'delta-lake-internals',
    'title': 'Delta Lake Internals: The Transaction Log and Concurrency',
    'description': 'How Delta Lake turns Parquet files into ACID tables: commit files, actions, checkpoints, '
                   'snapshots, optimistic concurrency and conflict types.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Delta Lake 3.2 (delta-spark 3.2.0) on PySpark 3.5.0; model tested with Python 3.10.',
    'lab_minutes': 50,
    'prerequisites': ['Lake, Warehouse and Lakehouse (this module).'],
    'objectives': [
        'Describe the files in _delta_log and the actions a commit contains.',
        'Explain how a reader builds a snapshot from a checkpoint and later commits.',
        'Explain optimistic concurrency and the put-if-absent guarantee it relies on.',
        'Predict which concurrent operations conflict, and with which exception.',
        'Explain the difference between the WriteSerializable and Serializable isolation levels.',
    ],
    'why': '<p>Everything Delta offers (atomic writes, time travel, concurrent writers, MERGE) comes from one '
           'folder of JSON files. Knowing what is in it explains error messages such as '
           '<code>ConcurrentAppendException</code>, why OPTIMIZE can collide with an UPDATE, and why a table with '
           'a long history still opens quickly.</p>'
           '<p>The lab has two halves: a small Python model of the log you can read in ten minutes, and a script '
           'that prints the commits of a real Delta table so you can check the model against the real thing.</p>',
    'roles': ['Data Engineer', 'Platform Engineer'],
    'outcomes': ['A tested model of the Delta log and its conflict checks.', 'The ability to read real commit '
                                                                              'files.',
                 'A plan for avoiding write conflicts.'],
    'concepts': {
        'simple': '''
<ul>
<li>A Delta table is <strong>Parquet data files plus a <code>_delta_log</code> folder</strong>.</li>
<li>Each change is a <strong>commit</strong>: a JSON file named by version,
<code>00000000000000000003.json</code>, holding <em>actions</em>.</li>
<li>Main actions: <code>add</code> (a data file joins the table), <code>remove</code> (a file leaves it),
<code>metaData</code> (schema, partitioning, properties), <code>protocol</code> (reader and writer versions) and
<code>commitInfo</code> (operation, timestamp and other details).</li>
<li>The table at version N is the set of files added and not removed in commits 0 to N. That is how <strong>time
travel</strong> works.</li>
</ul>''',
        'intermediate': '''
<p><strong>Checkpoints.</strong> Replaying thousands of JSON files would be slow, so Delta periodically writes a
checkpoint (Parquet) holding the full state at a version, and <code>_last_checkpoint</code> points to the latest. A
reader loads the checkpoint and replays only the commits after it. With the default interval of 10, the lab's reader
at version 22 loads checkpoint 20 and replays 2 commits; time travel to version 5 has no checkpoint at or below it and
replays 6.</p>
<p><strong>Atomic commits.</strong> A writer prepares data files first, then tries to create the next commit file.
Storage must guarantee <em>put-if-absent</em>: only one writer can create version N. Data files written by a failed
or abandoned transaction are never referenced by the log, so readers never see them; VACUUM later removes them.</p>''',
        'advanced': '''
<p><strong>Optimistic concurrency.</strong> A transaction records the version it read and what it read (partitions,
files). If another writer took the next version first, it reads that winning commit and checks for conflicts. If none,
it retries at the following version; otherwise it fails. The checks, in order:</p>
<ul>
<li><strong>Metadata changed</strong> (schema or properties): <code>MetadataChangedException</code>.</li>
<li><strong>Files added</strong> where this transaction read: <code>ConcurrentAppendException</code>.</li>
<li><strong>Files removed</strong> that this transaction read: <code>ConcurrentDeleteReadException</code>.</li>
<li><strong>Files removed</strong> that this transaction also removes:
<code>ConcurrentDeleteDeleteException</code>.</li>
</ul>
<p><strong>Isolation levels.</strong> Under <em>WriteSerializable</em>, the default on Databricks, files added by
a winning <em>blind append</em> (an INSERT that read nothing) do not conflict, so an append and a DELETE of the same
partition can both commit. Under <em>Serializable</em> they conflict. Open-source Delta Lake 3.2 accepts only
Serializable as a table isolation level, so the same pair conflicts there. Files added by OPTIMIZE carry
<code>dataChange=false</code> and are not treated as new data, and OPTIMIZE itself runs under snapshot isolation, so
appends that win while it runs do not stop it; but OPTIMIZE removes files, so a concurrent UPDATE that read them fails
with ConcurrentDeleteReadException.</p>''',
        'architect': '''
<p><strong>Designing for concurrent writers</strong>: give writers disjoint partitions where possible (the lab's
"UPDATE d2, then OPTIMIZE d1" commits); make predicates explicit so a transaction reads only what it needs; schedule
maintenance away from heavy MERGE windows or rely on row-level concurrency features where your platform offers them;
and retry failed transactions with backoff, since a retry starts from a new snapshot.</p>
<p><strong>Operational consequences</strong>: the log grows with every commit, so many tiny commits (streaming with
short triggers) mean many JSON files between checkpoints; log retention (<code>delta.logRetentionDuration</code>)
and data retention for VACUUM together decide how far back time travel works.</p>''',
    },
    'diagrams': [
        {
            'id': 'log',
            'title': 'A Delta table on disk',
            'caption': 'Data files plus a log of commits; the checkpoint summarises everything up to its version.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="lg-t lg-d" class="dg">
<title id="lg-t">Delta table layout</title>
<desc id="lg-d">A table folder holds partition folders with Parquet files and a _delta_log folder. The log has JSON commits 0 to 22, a checkpoint at 20 and a _last_checkpoint file pointing to 20. A reader loads checkpoint 20 and replays commits 21 and 22.</desc>
<g class="dg-box"><rect x="10" y="20" width="200" height="160" rx="4"/></g>
<g class="dg-txt"><text x="22" y="46">sales/</text></g>
<g class="dg-mut"><text x="22" y="72">d=d1/part-0.parquet</text><text x="22" y="92">d=d2/part-0.parquet</text><text x="22" y="112">...</text><text x="22" y="150">_delta_log/</text></g>
<rect class="dg-box" x="250" y="20" width="380" height="160" rx="4"/>
<g class="dg-txt"><text x="262" y="46">_delta_log/</text></g>
<g class="dg-mut"><text x="262" y="72">000...000.json ... 000...019.json</text></g>
<rect class="dg-acc" x="262" y="84" width="356" height="26" rx="3"/>
<g class="dg-txt"><text x="272" y="102">000...020.checkpoint.parquet</text></g>
<g class="dg-mut"><text x="262" y="132">000...021.json, 000...022.json (replayed)</text><text x="262" y="158">_last_checkpoint: version 20</text></g>
<line class="dg-line" x1="210" y1="146" x2="250" y2="100"/>
</svg>''',
        },
        {
            'id': 'occ',
            'title': 'Two writers, one version number',
            'caption': 'Both read version 2. A wins version 3; B checks A\'s commit for conflicts and either retries '
                       'at 4 or fails.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="oc-t oc-d" class="dg">
<title id="oc-t">Optimistic concurrency</title>
<desc id="oc-d">Writers A and B both read version 2. A creates commit 3 first. B's attempt to create 3 fails because it exists, so B reads commit 3 and runs the conflict checks. If nothing conflicts B commits version 4, otherwise B raises an exception.</desc>
<g class="dg-box"><rect x="10" y="30" width="120" height="40" rx="4"/><rect x="10" y="120" width="120" height="40" rx="4"/></g>
<g class="dg-txt"><text x="22" y="55">writer A</text><text x="22" y="145">writer B</text></g>
<rect class="dg-acc" x="200" y="30" width="140" height="40" rx="4"/>
<rect class="dg-box" x="200" y="120" width="160" height="40" rx="4"/>
<g class="dg-txt"><text x="212" y="55">commit 3</text><text x="212" y="145">check commit 3</text></g>
<rect class="dg-acc" x="420" y="90" width="210" height="36" rx="4"/>
<rect class="dg-warn" x="420" y="140" width="210" height="36" rx="4"/>
<g class="dg-txt"><text x="432" y="113">no conflict: commit 4</text><text x="432" y="163">conflict: exception</text></g>
<g class="dg-line"><line x1="130" y1="50" x2="200" y2="50"/><line x1="130" y1="140" x2="200" y2="140"/><line x1="270" y1="70" x2="280" y2="120"/><line x1="360" y1="140" x2="420" y2="108"/><line x1="360" y1="140" x2="420" y2="158"/></g>
</svg>''',
        },
        {
            'id': 'conflicts',
            'title': 'Which pairs conflict',
            'caption': 'From the lab: the first transaction wins; WriteSerializable (Databricks default) unless marked Serializable.',
            'svg': '''<svg viewBox="0 0 640 330" role="img" aria-labelledby="cf-t cf-d" class="dg">
<title id="cf-t">Conflict outcomes</title>
<desc id="cf-d">Append then append: commits. Append d2 then delete d1: commits. Append d1 then delete d1: commits under WriteSerializable, ConcurrentAppendException under Serializable. Update d1 then delete d1: ConcurrentAppendException. Delete then delete: ConcurrentDeleteReadException. Optimize d1 then update d1: ConcurrentDeleteReadException. Update d2 then optimize d1: commits. Append d1 then optimize d1 under Serializable: commits.</desc>
<g class="dg-acc"><rect x="10" y="8" width="620" height="32" rx="3"/><rect x="10" y="48" width="620" height="32" rx="3"/><rect x="10" y="88" width="620" height="32" rx="3"/></g>
<g class="dg-warn"><rect x="10" y="128" width="620" height="32" rx="3"/><rect x="10" y="168" width="620" height="32" rx="3"/><rect x="10" y="208" width="620" height="32" rx="3"/></g>
<g class="dg-acc"><rect x="10" y="248" width="620" height="32" rx="3"/><rect x="10" y="288" width="620" height="32" rx="3"/></g>
<g class="dg-txt"><text x="20" y="29">append d1, append d1: commits</text><text x="20" y="69">append d2, DELETE d1: commits</text>
<text x="20" y="109">append d1, DELETE d1: commits (Serializable: ConcurrentAppend)</text>
<text x="20" y="149">UPDATE d1, DELETE d1: ConcurrentAppendException</text>
<text x="20" y="189">DELETE d1, DELETE d1: ConcurrentDeleteReadException</text>
<text x="20" y="229">OPTIMIZE d1, UPDATE d1: ConcurrentDeleteReadException</text>
<text x="20" y="269">UPDATE d2, OPTIMIZE d1: commits</text>
<text x="20" y="309">append d1, OPTIMIZE d1 (Serializable): commits</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Understand the Delta log by modelling it, then check the model against a real table.',
        'setup': '<p>Part 1: Python 3.10 or later. Part 2: Java 8, 11 or 17, PySpark 3.5 and '
                 '<code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>deltalog.py</code>: <code>Store.put_if_absent</code>, '
            '<code>Table.snapshot</code> and <code>Txn._check</code>.',
            '<strong>Predict</strong> the outcome of each race in <code>log_lab.py</code>, then run it.',
            '<strong>Run</strong> <code>python real_log.py</code> and compare real commits with the model: actions, '
            'isBlindAppend and dataChange on OPTIMIZE.',
            '<strong>Change</strong> the race list to add a schema change and predict the exception.',
            '<strong>Run</strong> <code>python -m unittest test_deltalog.py</code>.',
        ],
        'code': [
            {'title': 'deltalog.py', 'lang': 'python', 'status': 'tested', 'file': 'delta_log/deltalog.py'},
            {'title': 'log_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'delta_log/log_lab.py',
             'output': 'delta_log/log_lab'},
            {'title': 'real_log.py', 'lang': 'python', 'status': 'tested', 'file': 'delta_log/real_log.py',
             'output': 'delta_log/real_log'},
            {'title': 'test_deltalog.py', 'lang': 'python', 'status': 'tested', 'file': 'delta_log/test_deltalog.py'},
        ],
        'verify': '''<ul>
<li>Model: the nine races match the table in the conflicts diagram; checkpoints at 10 and 20; a reader at 22
replays 2 commits.</li>
<li>Real table: commit actions as printed; OPTIMIZE adds have dataChange=false; INSERTs are blind appends.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a <code>protocol</code> action to the model and fail readers that do not support its version.</li>
<li>Model row-level concurrency: track rows read instead of partitions and see which races stop conflicting.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-optimize-merge',
            'title': 'Nightly MERGE failing when OPTIMIZE ran',
            'industry': 'E-commerce', 'kind': 'Incident',
            'context': 'A MERGE job and a scheduled OPTIMIZE ran at overlapping times.',
            'architecture': 'Delta table partitioned by date; both touched recent dates.',
            'volume': 'Illustrative.',
            'problem': 'The MERGE failed some nights.',
            'symptoms': '<ul><li>ConcurrentDeleteReadException naming a file.</li></ul>',
            'impact': 'Late data.',
            'investigation': '<ol><li>Compared commit times in table history.</li></ol>',
            'root_cause': 'OPTIMIZE removed files the MERGE had read.',
            'mitigation': 'Job retries.',
            'solution': 'Schedule OPTIMIZE after the MERGE, or restrict it to older partitions.',
            'steps': '<ol><li>Reschedule.</li><li>Partition predicate on OPTIMIZE.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Compact only older dates',
                     'src': 'OPTIMIZE sales WHERE d < current_date() - INTERVAL 2 DAYS;'},
            'alternatives': '<ul><li>Platform features for row-level concurrency.</li></ul>',
            'tradeoffs': 'Recent partitions compacted later.',
            'validation': 'No conflicts for a month.',
            'monitoring': 'Conflict exceptions per job.',
            'interview': '"OPTIMIZE removes files; anything that read them conflicts."',
        },
        {
            'id': 'sc-slow-open',
            'title': 'A table that took long to open',
            'industry': 'IoT', 'kind': 'Performance',
            'context': 'A streaming job committed every few seconds.',
            'architecture': 'Many small commits.',
            'volume': 'Illustrative.',
            'problem': 'Readers spent noticeable time loading the table state.',
            'symptoms': '<ul><li>Many JSON commits since the last checkpoint in some cases.</li></ul>',
            'impact': 'Slow queries.',
            'investigation': '<ol><li>Listed _delta_log.</li></ol>',
            'root_cause': 'Very frequent commits; state rebuilt from many files.',
            'mitigation': 'Longer trigger interval.',
            'solution': 'Fewer, larger commits; checkpoint settings reviewed; compaction of small files.',
            'steps': '<ol><li>Trigger interval.</li><li>Compaction.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The model\'s replay count',
                     'src': 'reader loads checkpoint 20 and replays 2 JSON commits; live files 22'},
            'alternatives': '<ul><li>Not applicable.</li></ul>',
            'tradeoffs': 'Higher latency.',
            'validation': 'Open time.',
            'monitoring': 'Commits per hour.',
            'interview': '"Commit frequency is a design choice with a read-side cost."',
        },
        {
            'id': 'sc-isolation',
            'title': 'Choosing Serializable',
            'industry': 'Banking', 'kind': 'Design',
            'context': 'A reconciliation job needed results as if operations ran one after another.',
            'architecture': 'Appends and DELETE on the same partitions.',
            'volume': 'Illustrative.',
            'problem': 'Under WriteSerializable an append and a DELETE could both commit.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>Reviewed isolation levels.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Set the table to Serializable and add retries to writers.',
            'steps': '<ol><li>Table property.</li><li>Retries.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Isolation level',
                     'src': "ALTER TABLE recon SET TBLPROPERTIES ('delta.isolationLevel' = 'Serializable');"},
            'alternatives': '<ul><li>Single writer.</li></ul>',
            'tradeoffs': 'More conflicts and retries.',
            'validation': 'Race tests.',
            'monitoring': 'Conflict rates.',
            'interview': '"Serializable is stricter; expect more conflicts."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['log'], 'format': 'Conceptual',
         'q': 'What is in _delta_log?', 'hint': 'Commits.',
         'solution': 'JSON commit files of actions, periodic Parquet checkpoints and _last_checkpoint.',
         'why': 'The table\'s history.', 'alternatives': 'Not applicable.', 'mistakes': 'Editing it by hand.',
         'interview': 'Log of actions.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['actions'], 'format': 'Multiple choice',
         'q': 'Which action marks a file as no longer in the table?', 'options': ['remove', 'add', 'metaData',
                                                                                  'commitInfo'],
         'answer': 0, 'hint': 'Name.', 'solution': 'remove.', 'why': 'Logical delete.',
         'alternatives': 'Not applicable.', 'mistakes': 'Thinking files are deleted immediately.',
         'interview': 'Files leave logically first.', 'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['time travel'], 'format': 'Conceptual',
         'q': 'How does time travel work?', 'hint': 'Replay.',
         'solution': 'By building the file set from the log up to the requested version.', 'why': 'History kept.',
         'alternatives': 'Not applicable.', 'mistakes': 'Assuming copies.', 'interview': 'Replay to version.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['checkpoint'], 'format': 'Conceptual',
         'q': 'Why do checkpoints exist?', 'hint': 'Speed.',
         'solution': 'So readers do not replay every commit: they load the checkpoint and later commits.',
         'why': 'Fast open.', 'alternatives': 'Not applicable.', 'mistakes': 'Not applicable.',
         'interview': 'State snapshot.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'What does this print with deltalog.py?', 'hint': 'Blind appends.',
         'solution': "from deltalog import Store, Table\n"
                     "t = Table(Store()); t.create('date')\n"
                     "a, b = t.begin(), t.begin()\n"
                     "a.add('d1/a.parquet', 'd1'); b.add('d1/b.parquet', 'd1')\n"
                     "print(a.commit(), b.commit())",
         'output': '(1, 0) (2, 1)', 'why': 'B lost version 1, found no conflict and committed 2 after one retry.',
         'alternatives': 'Not applicable.', 'mistakes': 'Expecting a conflict.', 'interview': 'Appends retry.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['occ'], 'format': 'Conceptual',
         'q': 'What storage guarantee does Delta need for commits?', 'hint': 'One winner.',
         'solution': 'Put-if-absent: only one writer can create a given commit file.', 'why': 'Atomic commits.',
         'alternatives': 'A coordination service where storage lacks it.', 'mistakes': 'Plain overwrite.',
         'interview': 'Mutual exclusion on version.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['conflicts'], 'format': 'Scenario',
         'q': 'Two jobs DELETE from the same partition at once. What happens?', 'hint': 'Read files.',
         'solution': 'The second fails with ConcurrentDeleteReadException: files it read were removed.',
         'why': 'Check order.', 'alternatives': 'Serialise the jobs.', 'mistakes': 'Expecting merge.',
         'interview': 'Delete-read.', 'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['optimize'], 'format': 'Conceptual',
         'q': 'Why is OPTIMIZE not treated as an append?', 'hint': 'Flag.',
         'solution': 'Its add actions have dataChange=false: no new data, only rearranged files.',
         'why': 'Avoids false append conflicts.', 'alternatives': 'Not applicable.',
         'mistakes': 'Not applicable.', 'interview': 'dataChange=false.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['isolation'], 'format': 'Scenario',
         'q': 'An INSERT and a DELETE on the same partition run at once. Under which isolation level do both '
              'commit?', 'hint': 'Blind append.',
         'solution': 'WriteSerializable (the Databricks default), when the INSERT is a blind append and commits first. '
                     'Under Serializable, the only level open-source Delta 3.2 accepts, the DELETE fails.',
         'why': 'Blind appends ignored.', 'alternatives': 'Serializable.', 'mistakes': 'Assuming always conflict.',
         'interview': 'Isolation levels differ on blind appends.', 'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['debug'], 'format': 'Debugging',
         'q': 'ConcurrentAppendException on an UPDATE of partition d1. What happened?', 'hint': 'Who added?',
         'solution': 'Another non-blind commit added files to d1 after this UPDATE read it (for example another '
                     'UPDATE or MERGE).', 'why': 'Check order.', 'alternatives': 'Explicit predicates.',
         'mistakes': 'Retry forever.', 'interview': 'Read set overlap.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'How do you design two pipelines writing to one table?', 'hint': 'Disjoint.',
         'solution': 'Disjoint partitions or predicates, explicit conditions in MERGE, retries with backoff, and '
                     'maintenance scheduled apart.', 'why': 'Fewer overlaps.', 'alternatives': 'Single writer.',
         'mistakes': 'Full-table MERGE.', 'interview': 'Disjoint writes.', 'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['retention'], 'format': 'Configuration',
         'q': 'What limits how far back time travel works?', 'hint': 'Two retentions.',
         'solution': 'Log retention (delta.logRetentionDuration) and whether VACUUM has removed the data files '
                     'that version needs.', 'why': 'Both needed.', 'alternatives': 'Not applicable.',
         'mistakes': 'Assuming forever.', 'interview': 'Log and files.',
         'related': ['lakehouse-databricks/optimize-vacuum-clustering']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['protocol'], 'format': 'Open-ended',
         'q': 'Why does the protocol action exist?', 'hint': 'Features.',
         'solution': 'It declares the reader and writer features a client needs; clients that do not support them '
                     'must refuse to read or write, preventing corruption.', 'why': 'Safe evolution.',
         'alternatives': 'Not applicable.', 'mistakes': 'Enabling features old readers cannot read.',
         'interview': 'Feature gating.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['storage'], 'format': 'Scenario',
         'q': 'Why can multi-writer Delta on some object stores need extra coordination?', 'hint': 'Put-if-absent.',
         'solution': 'If the store did not offer an atomic put-if-absent, two writers could both create version N; '
                     'a coordination service (such as a DynamoDB-based log store on S3) provides it.',
         'why': 'Atomicity.', 'alternatives': 'Single writer.', 'mistakes': 'Assuming any storage works.',
         'interview': 'The guarantee matters.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['model'], 'format': 'Open-ended',
         'q': 'What does the lab model leave out, and does it matter?', 'hint': 'Docstring.',
         'solution': 'Parquet, statistics, row-level conflict detection, deletion vectors, protocol features. It '
                     'matters for exact behaviour on modern platforms; the core rules hold.',
         'why': 'Models simplify.', 'alternatives': 'Read the protocol.', 'mistakes': 'Treating a model as the '
                                                                                         'product.',
         'interview': 'Know your model\'s limits.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Editing _delta_log by hand', 'why': 'Corrupts the table.', 'detect': 'Read errors.',
         'instead': 'Use Delta commands.', 'caveat': 'None.'},
        {'title': 'Maintenance overlapping writers', 'why': 'OPTIMIZE removes read files.',
         'detect': 'ConcurrentDeleteReadException.', 'instead': 'Schedule apart.', 'caveat': 'None.'},
        {'title': 'Full-table predicates', 'why': 'Everything conflicts.', 'detect': 'Frequent conflicts.',
         'instead': 'Explicit predicates.', 'caveat': 'None.'},
        {'title': 'Tiny frequent commits', 'why': 'Long log replay.', 'detect': 'Many JSON files.',
         'instead': 'Larger batches.', 'caveat': 'Latency needs.'},
    ],
    'decision': {
        'intro': 'Concurrency choices.',
        'rows': [
            ('Default workloads on Databricks', 'WriteSerializable', 'Blind appends do not conflict.'),
            ('Strict ordering needed', 'Serializable', 'More conflicts.'),
            ('Two writers', 'Disjoint partitions', 'No overlap.'),
            ('Maintenance', 'Schedule apart or older partitions', 'Avoid delete-read conflicts.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Default checkpoint interval:', 'options': ['10 commits', '1', '100', 'Daily'], 'answer': 0,
             'explain': 'delta.checkpointInterval.', 'topic': 'Checkpoints'},
            {'q': 'Default isolation level on Databricks:', 'options': ['WriteSerializable', 'Serializable', 'Read committed',
                                                          'Snapshot'],
             'answer': 0, 'explain': 'Delta default.', 'topic': 'Isolation'},
            {'q': 'OPTIMIZE adds carry:', 'options': ['dataChange=false', 'dataChange=true', 'No flag',
                                                      'A schema'],
             'answer': 0, 'explain': 'Rearranged data.', 'topic': 'Actions'},
            {'q': 'Two DELETEs on one partition:', 'options': ['ConcurrentDeleteReadException', 'Both commit',
                                                               'Metadata change', 'Deadlock'],
             'answer': 0, 'explain': 'Read files removed.', 'topic': 'Conflicts'},
            {'q': 'Commits are atomic because of:', 'options': ['Put-if-absent', 'Locks on Parquet', 'Retries',
                                                                'Checkpoints'],
             'answer': 0, 'explain': 'One winner.', 'topic': 'OCC'},
            {'q': 'A reader at version 22 with checkpoint 20 replays:', 'options': ['2 commits', '22', '20', '0'],
             'answer': 0, 'explain': 'Lab.', 'topic': 'Checkpoints'},
        ],
        'assignment': '<p>Extend the model with a protocol action and row-level conflict detection, add tests, and '
                      'compare its predictions with real_log.py runs for three races you design.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model 4, tests 3, comparison 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Table = Parquet + _delta_log.', 'Commits are JSON actions.', 'Checkpoints every 10 commits by '
                                                                              'default.',
                  'Put-if-absent makes commits atomic.', 'Conflict checks: metadata, append, delete-read, '
                                                         'delete-delete.',
                  'WriteSerializable (Databricks default) ignores blind appends; OSS Delta 3.2 is Serializable.'],
        'terms': [('Action', 'add, remove, metaData, protocol, commitInfo.'), ('Snapshot', 'Table state at a '
                                                                                           'version.'),
                  ('Checkpoint', 'State saved at a version.'), ('Blind append', 'Insert that read nothing.'),
                  ('dataChange', 'Whether an add carries new data.'), ('OCC', 'Optimistic concurrency control.')],
        'configs': [('delta.checkpointInterval', '10', 'Commits per checkpoint'),
                    ('delta.isolationLevel', 'WriteSerializable (Databricks); Serializable (OSS 3.2)', 'Isolation'),
                    ('delta.logRetentionDuration', 'interval 30 days', 'Log history kept')],
        'practices': ['Disjoint writers.', 'Explicit predicates.', 'Maintenance scheduled apart.',
                      'Retries with backoff.'],
        'talking': ['The log is the table.', 'Conflicts follow read sets.', 'OPTIMIZE removes files.'],
    },
    'references': [
        {'title': 'Delta Lake: Transaction protocol (PROTOCOL.md)',
         'url': 'https://github.com/delta-io/delta/blob/master/PROTOCOL.md', 'version': 'master',
         'note': 'Actions, checkpoints and commit rules.'},
        {'title': 'Delta Lake documentation: Concurrency control',
         'url': 'https://docs.delta.io/latest/concurrency-control.html', 'version': 'latest',
         'note': 'Isolation levels and conflict exceptions.'},
        {'title': 'Delta Lake documentation: Table properties',
         'url': 'https://docs.delta.io/latest/table-properties.html', 'version': 'latest',
         'note': 'checkpointInterval, isolationLevel and retention.'},
    ],
}
