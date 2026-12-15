"""Chapter: dynamic schemas and parameterised transformations (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/dynschema. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'dynamic-schema-transformations',
    'title': 'Dynamic Schemas and Parameterised Transformations',
    'description': 'Describe column mappings in metadata, compile them safely to SQL, and decide what happens when a source '
                   'adds, drops or changes a column.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library). The ideas apply to Spark SQL, dbt and warehouse SQL.',
    'lab_minutes': 45,
    'prerequisites': ['Designing the metadata repository and Dynamic onboarding (this module).'],
    'objectives': [
        'Describe renames, casts and derived columns as metadata instead of code.',
        'Compile metadata into SQL without allowing SQL injection.',
        'Detect schema drift: added, missing and changed columns.',
        'Choose a drift policy per dataset and explain its consequences.',
        'Keep the set of transformation functions small, named and tested.',
    ],
    'why': '<p>Once Calder Mutual\'s framework could load any source, the next request was "and tidy the columns on the way in": trim codes, turn pence into pounds, take the year from a date. Writing that per dataset would bring back the bespoke pipelines the framework replaced. Describing it in metadata keeps one tested code path.</p>'
           '<p>Two risks come with it. Metadata becomes a way to run arbitrary SQL if column names and expressions are pasted into queries. And sources change shape without warning. In the lab, one function transforms claims and brokers from metadata alone. It refuses a column name carrying a DROP TABLE and an unknown function, and applies three drift policies to five daily files.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Analytics Engineer'],
    'outcomes': ['A mapping format for columns.', 'A safe SQL compiler with a function whitelist.', 'A drift policy per dataset.'],
    'concepts': {
        'simple': ul(
            '<strong>Column mapping</strong>: metadata saying which source columns become which target column, with which function and type.',
            '<strong>Parameterised transformation</strong>: one piece of code whose behaviour depends on metadata, not on edits.',
            '<strong>Schema drift</strong>: a source changing its columns: adding, removing, renaming or changing a type.',
            '<strong>Drift policy</strong>: what the framework does about drift for a dataset: evolve, ignore or fail.',
            '<strong>Whitelist</strong>: the fixed list of functions metadata may name. Anything else is refused.'),
        'intermediate': '''
<p><strong>A mapping row per target column.</strong> Each says target name, source columns, an optional function and the target type. The compiler turns the list into one SELECT. In the lab, claims get four mappings (trim, pence to pounds, upper case, year) and brokers three. The same compiler produces both queries; adding a dataset means adding rows.</p>
<p><strong>Functions are named, not written.</strong> Metadata says <code>pence_to_pounds</code>, and the framework holds the SQL for it. Business users and onboarding engineers choose from a list; the list is reviewed and tested like code. When a new function is needed, it is added once, with tests, and every dataset can use it.</p>
<p><strong>Types are cast explicitly.</strong> Every target column gets a CAST to its declared type. The raw layer keeps text exactly as received, and the typed layer is derived from it. If casting fails or produces nulls, quality rules in the next chapter catch it.</p>''',
        'advanced': '''
<p><strong>Identifiers and values are different problems.</strong> Values (dates, thresholds) go into queries as bound parameters. Identifiers (table and column names) cannot be bound in most databases, so they must be validated: the lab accepts only lower-case letters, digits and underscores, up to 63 characters, then quotes them. A column name containing <code>); DROP TABLE claims; --</code> is refused before any SQL exists. Expressions are never taken from metadata as text; only whitelisted function names are.</p>
<p><strong>Drift has three kinds.</strong> Compare the incoming header and a sample of values with the registered columns. An added column, a missing column, and a type change each need a decision. A missing nullable column can be loaded as NULL; a missing required column must stop the load. Some type changes lose nothing (integer to decimal), others do (decimal to integer, text to date).</p>
<p><strong>Three policies.</strong> <em>Evolve</em> adds new columns to metadata as "pending review" and accepts safe widening. <em>Ignore</em> loads the registered columns only. <em>Fail</em> stops on anything unexpected. In the lab, five daily files give: evolve loads four of five, ignore three, fail two. Day 4, with a required column missing, stops under every policy.</p>''',
        'architect': '''
<p><strong>Policy per dataset, set by the consumer\'s risk.</strong> Regulatory reporting tables usually want <em>fail</em>: nobody should discover a changed meaning after a report is filed. Exploratory feeds want <em>evolve</em>, so new columns are available quickly. <em>Ignore</em> suits sources that add columns often that nobody needs. Record the choice and its owner in metadata.</p>
<p><strong>Evolve still needs a person.</strong> Automatic evolution should add columns as text and pending review, not publish them as trusted. A person confirms type, description and personal-data marking, as in the onboarding chapter. Otherwise the catalogue fills with columns nobody understands.</p>
<p><strong>Renames look like a drop plus an add.</strong> Without an agreement, a rename appears as a missing column and a new one. Data contracts (Module 7) let producers announce renames; the mapping then changes source column, and target names stay stable for consumers.</p>
<p><strong>Where SQL generation stops.</strong> Mappings work well for column-level work: rename, cast, clean, simple derivations. Joins, aggregations and business logic belong in versioned transformation code (for example dbt models), which a later chapter generates from the same metadata. Pushing complex logic into metadata creates an untested language nobody owns.</p>''',
    },
    'diagrams': [
        {'id': 'compile', 'title': 'From mapping rows to one query',
         'caption': 'From the lab. Only checked names and whitelisted functions reach the SQL.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="dsc-t dsc-d" class="dg">
<title id="dsc-t">Compiling metadata to SQL</title>
<desc id="dsc-d">Mapping rows with target, source, function and type go into a compiler. The compiler checks identifiers and looks up functions in a whitelist, then produces one SELECT with casts. A column name containing DROP TABLE and an unknown function are refused.</desc>
<rect class="dg-box" x="10" y="30" width="190" height="110" rx="6"/>
<rect class="dg-acc" x="240" y="45" width="160" height="80" rx="6"/>
<rect class="dg-box" x="440" y="30" width="190" height="60" rx="6"/>
<rect class="dg-warn" x="440" y="110" width="190" height="60" rx="6"/>
<g class="dg-line"><line x1="200" y1="85" x2="240" y2="85"/><line x1="400" y1="70" x2="440" y2="60"/><line x1="400" y1="100" x2="440" y2="140"/></g>
<g class="dg-txt"><text x="22" y="52">mapping rows</text><text x="252" y="68">compile</text><text x="452" y="52">one SELECT</text><text x="452" y="132">refused</text></g>
<g class="dg-mut"><text x="22" y="75">claim_id: trim</text><text x="22" y="95">amount: pence_to_pounds</text><text x="22" y="115">status: upper</text><text x="22" y="132">loss_year: year</text>
<text x="252" y="90">names checked</text><text x="252" y="110">functions whitelisted</text>
<text x="452" y="75">CAST per column</text><text x="452" y="152">DROP TABLE, eval</text></g></svg>'''},
        {'id': 'drift', 'title': 'Five files, three policies',
         'caption': 'From the lab. Day 4 stops everywhere: a required column is missing.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="dsd-t dsd-d" class="dg">
<title id="dsd-t">Drift policy results</title>
<desc id="dsd-d">Day 1 as registered: load, load, load. Day 2 new column: evolve loads, ignore loads, fail stops. Day 3 nullable column dropped: load under all. Day 4 required column dropped: stop under all. Day 5 integer becomes decimal: evolve loads, ignore and fail stop.</desc>
<g class="dg-txt"><text x="10" y="26">file</text><text x="330" y="26">evolve</text><text x="430" y="26">ignore</text><text x="530" y="26">fail</text></g>
<g class="dg-mut"><text x="10" y="56">day 1: as registered</text><text x="10" y="88">day 2: new column</text><text x="10" y="120">day 3: nullable column dropped</text><text x="10" y="152">day 4: required column dropped</text><text x="10" y="184">day 5: integer to decimal</text></g>
<rect class="dg-acc" x="320" y="40" width="70" height="24" rx="3"/><rect class="dg-acc" x="420" y="40" width="70" height="24" rx="3"/><rect class="dg-acc" x="520" y="40" width="70" height="24" rx="3"/>
<rect class="dg-acc" x="320" y="72" width="70" height="24" rx="3"/><rect class="dg-acc" x="420" y="72" width="70" height="24" rx="3"/><rect class="dg-warn" x="520" y="72" width="70" height="24" rx="3"/>
<rect class="dg-acc" x="320" y="104" width="70" height="24" rx="3"/><rect class="dg-acc" x="420" y="104" width="70" height="24" rx="3"/><rect class="dg-acc" x="520" y="104" width="70" height="24" rx="3"/>
<rect class="dg-warn" x="320" y="136" width="70" height="24" rx="3"/><rect class="dg-warn" x="420" y="136" width="70" height="24" rx="3"/><rect class="dg-warn" x="520" y="136" width="70" height="24" rx="3"/>
<rect class="dg-acc" x="320" y="168" width="70" height="24" rx="3"/><rect class="dg-warn" x="420" y="168" width="70" height="24" rx="3"/><rect class="dg-warn" x="520" y="168" width="70" height="24" rx="3"/>
<g class="dg-txt"><text x="338" y="57">load</text><text x="438" y="57">load</text><text x="538" y="57">load</text><text x="338" y="89">load</text><text x="438" y="89">load</text><text x="538" y="89">stop</text><text x="338" y="121">load</text><text x="438" y="121">load</text><text x="538" y="121">load</text><text x="338" y="153">stop</text><text x="438" y="153">stop</text><text x="538" y="153">stop</text><text x="338" y="185">load</text><text x="438" y="185">stop</text><text x="538" y="185">stop</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Transform two datasets from metadata alone, refuse unsafe metadata, and apply drift policies to five files.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>data.py</code>: the raw files, the mapping rows and the registered claim columns.',
            '<strong>Run</strong> <code>python dynschema_lab.py</code> and read the two generated queries.',
            '<strong>Add a mapping</strong> for a third dataset of your choice without changing <code>mapping.py</code>.',
            '<strong>Try to break it</strong>: put a quote, a space or a semicolon in a target name. What happens?',
            '<strong>Add a function</strong> <code>lower</code> to the whitelist, with a test, and use it.',
            '<strong>Add day 6</strong>: amount arrives as text such as "n/a". What should each policy do, and does it?',
        ],
        'code': [
            tested('mapping.py: compiler and drift policies', 'dynschema/mapping.py'),
            tested('data.py: files and metadata', 'dynschema/data.py'),
            tested('dynschema_lab.py', 'dynschema/dynschema_lab.py', 'dynschema/dynschema_lab'),
            tested('test_dynschema.py', 'dynschema/test_dynschema.py'),
        ],
        'verify': ul('Claim C-101 becomes (C-101, 1250.0, OPEN, 2026).', 'Both unsafe mappings are refused and all four tables remain.', 'Evolve loads 4 of 5 days, ignore 3, fail 2.'),
        'extend': ul('Store mappings in the SQLite repository from the earlier chapter instead of a Python dict.', 'Generate the same mapping as Spark SQL and compare.'),
    },
    'scenarios': [
        {'id': 'sc-injection', 'title': 'A column name that ran a command', 'industry': 'Insurance', 'kind': 'Security', 'context': 'A framework built SQL by pasting metadata text into queries.', 'architecture': 'Self-service onboarding form writing metadata.', 'volume': 'Illustrative.',
         'problem': 'A malformed target name broke a nightly job, and review showed the form could run any SQL.', 'symptoms': ul('A syntax error naming text from the form.'), 'impact': 'A security finding and a paused service.',
         'investigation': ol('Traced how names reached SQL.', 'Found expressions were also free text.'), 'root_cause': 'Metadata was treated as trusted code.', 'mitigation': 'Onboarding form disabled.',
         'solution': 'Identifiers validated against a strict pattern and quoted; expressions replaced by whitelisted function names; values bound as parameters.',
         'steps': ol('Validate names.', 'Whitelist functions.', 'Bind values.', 'Test with hostile metadata.'), 'code': tested('Identifier check and whitelist', 'dynschema/mapping.py'),
         'alternatives': ul('A query builder library.'), 'tradeoffs': 'Fewer freedoms in metadata.', 'validation': 'Hostile names refused in tests.', 'monitoring': 'Refused metadata writes.',
         'interview': '"Metadata is input, so it gets validated like input."'},
        {'id': 'sc-evolve', 'title': 'Columns nobody understood', 'industry': 'Retail', 'kind': 'Drift', 'context': 'Every dataset used automatic schema evolution.', 'architecture': 'Lakehouse tables with schema merging.', 'volume': 'Illustrative.',
         'problem': 'Hundreds of undocumented columns appeared in curated tables.', 'symptoms': ul('Columns such as tmp_flag2.', 'Personal data in unmarked columns.'), 'impact': 'A privacy review finding.',
         'investigation': ol('Listed columns added without review.'), 'root_cause': 'Evolve published new columns as trusted immediately.', 'mitigation': 'New columns hidden from curated views.',
         'solution': 'Evolve now adds columns as pending review to the raw layer only. Curated tables expose a column after an owner confirms type, description and personal-data marking.',
         'steps': ol('Pending state for new columns.', 'Review queue.', 'Curated views list confirmed columns.'), 'code': tested('Drift decisions', 'dynschema/mapping.py'),
         'alternatives': ul('Fail policy for curated tables.'), 'tradeoffs': 'Slower availability of new fields.', 'validation': 'New columns invisible until confirmed.', 'monitoring': 'Pending columns by age.',
         'interview': '"Evolve into the raw layer, review into the curated one."'},
        {'id': 'sc-rename', 'title': 'The rename that looked like a loss', 'industry': 'Banking', 'kind': 'Drift', 'context': 'A source renamed acct_no to account_number.', 'architecture': 'Fail policy on a regulatory feed.', 'volume': 'Illustrative.',
         'problem': 'The load stopped with a missing required column.', 'symptoms': ul('A missing column and an added one in the same file.'), 'impact': 'A late regulatory extract.',
         'investigation': ol('Compared the two columns\' values.'), 'root_cause': 'An unannounced rename.', 'mitigation': 'Mapping source column changed after confirmation.',
         'solution': 'The producer now announces renames through its data contract. The mapping\'s source column changes; the target name stays the same for consumers.',
         'steps': ol('Contract change notice.', 'Mapping updated with a version.', 'Target unchanged.'), 'code': snippet('Mapping change only', '''before:
{"target": "account_id", "source": ["acct_no"], "func": "trim", "type": "text"}
after:
{"target": "account_id", "source": ["account_number"], "func": "trim", "type": "text"}''', 'text'),
         'alternatives': ul('Automatic rename detection by comparing values (risky).'), 'tradeoffs': 'Needs producer cooperation.', 'validation': 'Same target values before and after.', 'monitoring': 'Drift stops per source.',
         'interview': '"Fail was right: a guess would have been worse."'},
    ],
    'questions': [
        Q(1, 'E', 'mapping', 'Conceptual', 'What is a column mapping in a metadata-driven framework?', 'Row per column.', 'A metadata row saying which source column(s) produce a target column, with an optional named function and the target type.', 'Behaviour changes by data, not code.', 'Mappings in YAML files.', 'Putting full SQL in metadata.', 'Target, source, function, type.'),
        Q(2, 'E', 'drift', 'Multiple choice', 'Which of these is schema drift?', 'Shape change.', 'A source file arriving with a new column that was not registered.', 'Drift is a change of columns or types.', 'None.', 'Confusing drift with late data.', 'The shape changed.', '#concepts',
          options=['A file arriving with an unregistered new column', 'A file arriving two hours late', 'A row with a null value', 'A duplicated file'], answer=0),
        Q(3, 'E', 'whitelist', 'Conceptual', 'Why should metadata name functions instead of containing SQL expressions?', 'Safety and tests.', 'Named functions are written and tested once and cannot carry arbitrary SQL. Free expressions in metadata are untested code and an injection risk.', 'Review once, use everywhere.', 'A small expression language with a parser.', 'Pasting expressions into queries.', 'Name it, do not write it.'),
        Q(4, 'E', 'raw-typed', 'Conceptual', 'Why keep a raw text layer before casting?', 'Evidence.', 'The raw layer keeps exactly what arrived, so failed casts can be investigated and reprocessed with corrected metadata without asking the source again.', 'Casting can lose information.', 'Keep files instead.', 'Casting on read and discarding the original.', 'Keep what came, derive what you need.'),
        Q(5, 'I', 'sql', 'SQL', 'Write the SELECT for raw_claims(claim_ref, amount_pence) that trims claim_ref into claim_id and converts amount_pence into pounds as a real number rounded to 2 places.', 'trim, divide.', 'SELECT CAST(trim("claim_ref") AS TEXT) AS "claim_id",\n       CAST(round("amount_pence" / 100.0, 2) AS REAL) AS "amount"\nFROM "raw_claims";', 'Divide by 100.0 to avoid integer division.', 'A view instead of a table.', 'Dividing by 100 and losing pence.', 'Explicit casts.', '#lab',
          output="For (' C-101 ', '125000'): ('C-101', 1250.0); for ('C-102', '9950'): ('C-102', 99.5)."),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that quotes an identifier only if it contains lower-case letters, digits and underscores, starts with a letter or underscore and is at most 63 characters; otherwise it raises ValueError.', 'Regex, then quote.', "import re\n\ndef q(name):\n    if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}', name):\n        raise ValueError(f'unsafe identifier: {name!r}')\n    return '\"' + name + '\"'", 'Identifiers cannot be bound as parameters.', 'Database-specific quoting functions.', 'Escaping instead of refusing.', 'Refuse, do not repair.', '#lab',
          output="q('amount') returns '\"amount\"'; q('a; DROP TABLE x') raises ValueError."),
        Q(7, 'I', 'missing', 'Scenario', 'A file arrives without a column. When can the load continue?', 'Nullable.', 'When the column is registered as nullable: load it as NULL and record the drift. If it is required, stop: consumers rely on it.', 'Required means required.', 'Default values from metadata.', 'Loading NULLs into required columns.', 'Nullable continues, required stops.', '#lab'),
        Q(8, 'I', 'widen', 'Debugging', 'Amounts that were whole numbers now arrive with decimals and the load stops. Is it safe to widen automatically?', 'Lossless.', 'Integer to decimal loses nothing, so an evolve policy may widen it and mark it for review. The reverse, or text to number, can lose or change values and should stop.', 'Safe widening is a short, explicit list.', 'Always stop and ask.', 'Truncating decimals to fit the old type.', 'Widen only when nothing is lost.', '#lab'),
        Q(9, 'A', 'policy', 'Architecture design', 'How do you choose a drift policy for a dataset?', 'By consumer risk.', 'Fail for regulatory or financial outputs where a silent change is worse than a late load; evolve into raw and pending review for exploratory feeds; ignore for noisy sources with columns nobody needs. Record owner and reason in metadata.', 'The consumer\'s risk decides.', 'Different policies per layer.', 'One global policy.', 'Risk sets the policy.', '#concepts'),
        Q(10, 'A', 'injection', 'Scenario', 'A reviewer asks how your framework prevents SQL injection through metadata. Answer.', 'Three layers.', 'Identifiers are validated against a strict pattern and quoted; functions come from a whitelist with fixed SQL; values are bound as parameters; metadata writes are restricted and reviewed; tests use hostile metadata.', 'Treat metadata as untrusted input.', 'A query builder that never concatenates.', 'Relying on who can edit metadata.', 'Validate, whitelist, bind.', '#lab'),
        Q(11, 'A', 'rename', 'Scenario', 'How should a framework handle a source column rename?', 'Contract.', 'Not by guessing. Detect drop plus add, stop or hold under a strict policy, confirm with the producer, then change the mapping\'s source column while the target name stays stable. Ideally the producer announces it through a contract.', 'Consumers see no change.', 'Similarity-based detection flagged for review.', 'Automatically pairing columns by position.', 'Map the new name to the old target.', '#concepts'),
        Q(12, 'A', 'limits', 'Technology selection', 'Where should metadata-driven transformations stop and versioned code begin?', 'Complexity.', 'Column-level work (rename, cast, clean, simple derivations) suits metadata. Joins, aggregations and business rules belong in versioned, reviewed transformation code such as dbt models.', 'Metadata is not a programming language.', 'Generate model skeletons from metadata.', 'Building conditional logic into metadata.', 'Columns in metadata, logic in code.', '#concepts'),
        Q(13, 'X', 'versions', 'Architecture design', 'How would you version mappings so that yesterday\'s data can be reprocessed exactly?', 'History.', 'Keep every mapping version with valid-from times (the repository chapter\'s history table), record the mapping version in each run log, and let reprocessing choose a version. Raw data plus mapping version reproduces any output.', 'Reproducibility needs both inputs.', 'Mappings in Git with tags.', 'Overwriting mappings in place.', 'Raw plus version equals output.', '#concepts'),
        Q(14, 'X', 'new-func', 'Open-ended', 'Teams keep asking for new transformation functions. How do you manage the list?', 'Governed growth.', 'Accept requests with an example and a test, add functions that several datasets need, reject one-off business logic (send it to models), document each function with examples, and remove unused ones after checking usage in metadata.', 'Small, well-tested and documented.', 'Per-team plug-ins with review.', 'Adding every request.', 'A short, reviewed list.', '#concepts'),
        Q(15, 'X', 'sample', 'Scenario', 'Drift detection looks at a sample of rows. What can go wrong and how do you limit it?', 'Sample size.', 'A type change in rows outside the sample goes unnoticed until casting fails. Use a larger or stratified sample, count failed casts on the full load as a quality rule, and stop when they exceed a threshold.', 'Detection plus enforcement.', 'Typed formats such as Avro or Parquet at source.', 'Trusting a ten-row sample.', 'Sample to detect, count to enforce.', '#concepts'),
    ],
    'mistakes': [
        M('SQL text in metadata', 'It is flexible.', 'Injection and untested logic.', 'Whitelisted named functions.', 'None.'),
        M('Evolve straight into curated tables', 'New fields arrive fast.', 'Undocumented and unmarked columns.', 'Evolve into raw, review before curated.', 'Personal sandboxes.'),
        M('One drift policy for all', 'It is simple.', 'Either constant stops or silent changes.', 'A policy per dataset by risk.', 'Very small platforms.'),
        M('Business logic in mappings', 'Metadata seems powerful.', 'Unreadable, untested rules.', 'Versioned models for logic.', 'Simple derivations.')],
    'decision': {'intro': 'Which drift policy?', 'rows': [
        ('Regulatory report source', 'Fail', 'Silent change is worse than a late load.'),
        ('Exploratory feed', 'Evolve, pending review', 'New fields available, reviewed later.'),
        ('Noisy source, few columns used', 'Ignore', 'Extra columns are not needed.'),
        ('Required column missing', 'Stop under any policy', 'Consumers rely on it.'),
        ('Integer becomes decimal', 'Widen under evolve', 'Nothing is lost.')]},
    'assessment': {
        'quiz': [
            Z('Compile', 'How many datasets did one compiler handle in the lab without new code?', ['2', '1', '4', '5'], 'Claims and brokers.'),
            Z('Refuse', 'What happened to the mapping whose source name contained DROP TABLE?', ['It was refused before any SQL ran', 'It ran and dropped a table', 'It was quoted and loaded', 'It was ignored silently'], 'Identifier validation.'),
            Z('Day 4', 'Why did day 4 stop under every policy?', ['A required column was missing', 'A new column appeared', 'Amounts had decimals', 'The file was empty'], 'Required means required.'),
            Z('Evolve', 'How many of the five days loaded under evolve?', ['4', '5', '3', '2'], 'Only day 4 stopped.'),
            Z('Widen', 'Which change did evolve accept?', ['Integer to decimal', 'Decimal to integer', 'Text to date', 'Required to missing'], 'It loses nothing.'),
            Z('Pending', 'What state should automatically added columns get?', ['Pending review', 'Trusted', 'Deleted', 'Personal'], 'A person confirms them.')],
        'assignment': '<p>Write mappings for two datasets you know, using at most six named functions. Implement the compiler, test it with three hostile mappings, and define a drift policy for each dataset with reasons. Simulate four files with different drift and show the decisions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: mappings 2, safe compiler with tests 3, policies with reasons 2, drift simulation 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Mapping rows: target, source, function, type.', 'Validate identifiers, whitelist functions, bind values.', 'Drift: added, missing, type.', 'Policy per dataset: evolve, ignore, fail.', 'Logic belongs in versioned code.'],
        'terms': [('Column mapping', 'Metadata for one target column.'), ('Schema drift', 'A change in a source\'s columns.'), ('Drift policy', 'What to do about drift.'), ('Whitelist', 'Allowed functions only.'), ('Widening', 'A type change that loses nothing.')],
        'configs': [('drift_policy', 'evolve, ignore or fail', 'Per dataset'), ('nullable', 'per column', 'Decides missing-column handling'), ('functions', 'reviewed list', 'Each with tests')],
        'practices': ['Keep raw text before casting.', 'Record mapping versions in run logs.', 'Test with hostile metadata.'],
        'talking': ['Metadata is input, so it gets validated like input.', 'Evolve into the raw layer, review into the curated one.', 'Fail was right: a guess would have been worse.']},
    'references': [
        {'title': 'SQLite: expressions and CAST', 'url': 'https://www.sqlite.org/lang_expr.html', 'version': 'current', 'note': 'Cast rules used in the lab.'},
        {'title': 'OWASP: SQL injection prevention cheat sheet', 'url': 'https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html', 'version': 'current', 'note': 'Parameters, allow-lists for identifiers.'},
        {'title': 'Apache Avro specification: schema resolution', 'url': 'https://avro.apache.org/docs/1.11.1/specification/', 'version': '1.11.1', 'note': 'Rules for compatible schema changes such as type promotion.'}],
}
