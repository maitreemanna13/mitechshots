"""Chapter: designing the metadata repository (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/metadata_repo. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'metadata-repository-design',
    'title': 'Designing the Metadata Repository',
    'description': 'Design the tables behind an ingestion framework, let constraints refuse bad configuration, find cycles with queries, '
                   'and keep every version.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'SQLite 3 through Python 3.10 (standard library only). The same design works in PostgreSQL or SQL Server.',
    'lab_minutes': 45,
    'prerequisites': ['Why metadata-driven (this module). Primary and foreign keys, and recursive CTEs (Module 1).'],
    'objectives': [
        'Choose the main entities of a metadata repository and their keys.',
        'Use constraints so that invalid configuration cannot be saved.',
        'Write checks for problems constraints cannot express, such as dependency cycles.',
        'Keep a history of configuration, so that any run can be explained.',
        'Keep secrets out of metadata, and decide where the repository lives.',
    ],
    'why': '<p>Calder Mutual\'s first framework kept its configuration in a spreadsheet, later in a table with forty text columns. Nobody could stop a typo in a load type, an incremental load without a watermark, a password pasted into a connection string or two datasets writing to the same table. When a load went wrong, nobody could say which settings it had used, because the row had been edited since.</p>'
           '<p>The metadata repository is the heart of a framework, and it deserves the same care as any production database. In the lab you build one with seven tables. Constraints refuse five kinds of mistake. Six queries find what constraints cannot, including a dependency cycle between policy, holder and claim. A trigger keeps every version, so the lab can say exactly which configuration each run used.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Platform Engineer'],
    'outcomes': ['A repository schema you can adapt.', 'Validation that runs before every deployment.', 'Configuration history for audits and incidents.'],
    'concepts': {
        'simple': ul(
            '<strong>Metadata repository</strong>: the database that holds the framework\'s configuration: systems, datasets, columns, dependencies, schedules and run history.',
            '<strong>Constraint</strong>: a rule the database enforces on every write, such as NOT NULL, UNIQUE, CHECK or a foreign key.',
            '<strong>Validation check</strong>: a query that looks for problems across rows or tables, run before configuration is used.',
            '<strong>Configuration version</strong>: a numbered state of a dataset\'s settings, kept when they change.',
            '<strong>Credential reference</strong>: a pointer to a secret in a vault, never the secret itself.'),
        'intermediate': '''
<p><strong>The main entities.</strong> A <em>source system</em> (kind, owner, credential reference). A <em>dataset</em> in that system (target table, load type, watermark, key). Its <em>columns</em> (type, nullable, personal). <em>Dependencies</em> between datasets. A <em>run log</em> that records each load with the configuration version it used. Schedules, quality rules and reconciliation rules come in later chapters and hang off the dataset in the same way.</p>
<p><strong>Let the database say no.</strong> In the lab, constraints refuse an incremental load without a watermark, an unknown source kind, a reference that contains a password, a dataset for a system that does not exist, and two datasets writing to one table. Each is one line of schema, and none depends on every editor remembering the rule.</p>
<p><strong>Keep names stable, ids internal.</strong> Use integer keys for joins, and unique names for people and code. A target table name is unique across the repository, because two datasets writing to one table is a silent overwrite waiting to happen.</p>''',
        'advanced': '''
<p><strong>What constraints cannot see.</strong> Rules across rows and tables need checks. The lab runs seven: a dataset without any described columns (endorsement), key columns that are not described (claim, endorsement), watermark columns that are not described or have an unsuitable type, an e-mail column not marked as personal, an active dataset depending on an inactive one (broker on commission), and a dependency cycle (policy, holder, claim, policy), found with a recursive query. Run them in the deployment pipeline, and refuse to release configuration with findings.</p>
<p><strong>History is part of the design.</strong> A trigger copies the old row into a history table whenever a dataset changes, and each run records the version it used. In the lab, claim changes from a full load to an incremental load on "amount". Run 1 used version 1 (full), run 2 used version 2, and a check finds at once that "amount" is a decimal, not a timestamp or counter, so it cannot serve as a watermark.</p>
<p><strong>Secrets stay in a vault.</strong> The repository stores "vault:policy-db", and the framework asks the vault at run time. A CHECK constraint refuses anything containing "password". That is a guard, not a guarantee, so also scan for secrets in review.</p>''',
        'architect': '''
<p><strong>Database or files?</strong> Configuration in files in a repository gets review, history and deployment for free, and is easy to diff. A database gets constraints, joins, queries and live run history. Many teams combine them: definitions are written as files, reviewed, validated and then loaded into the repository database by the deployment pipeline, while run logs and watermarks live only in the database.</p>
<p><strong>Design for questions you will be asked.</strong> Which datasets contain personal data? Who owns this source? What depends on this table? Which settings did last Tuesday\'s load use? Why did it load 37 rows? If the repository can answer these with a query, it also serves audit, governance and support.</p>
<p><strong>Protect the repository.</strong> It controls what every pipeline does. Limit who can write to it, require review for changes, back it up, and separate environments: development, test and production each have their own repository, and changes are promoted, not edited in place.</p>
<p><strong>Do not model everything at once.</strong> Start with systems, datasets, columns, dependencies and runs. Add quality rules, reconciliation and schedules as the framework needs them. A repository with fifty empty tables is as unhelpful as a spreadsheet.</p>''',
    },
    'diagrams': [
        {'id': 'model', 'title': 'The core of the repository',
         'caption': 'Seven tables from the lab. Datasets are the centre; every run records the configuration version it used.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="mr-t mr-d" class="dg">
<title id="mr-t">Metadata repository entities</title>
<desc id="mr-d">A source system has many datasets. A dataset has many columns, many dependencies on other datasets, many history versions and many runs. Each run records the configuration version it used.</desc>
<g class="dg-box"><rect x="10" y="85" width="150" height="60" rx="4"/><rect x="190" y="10" width="170" height="50" rx="4"/><rect x="390" y="10" width="240" height="50" rx="4"/><rect x="390" y="85" width="240" height="50" rx="4"/><rect x="390" y="160" width="240" height="50" rx="4"/><rect x="10" y="160" width="150" height="50" rx="4"/></g><rect class="dg-acc" x="190" y="85" width="170" height="60" rx="4"/>
<g class="dg-txt"><text x="22" y="107">source_system</text><text x="202" y="107">dataset</text><text x="202" y="32">column_meta</text><text x="402" y="32">dependency</text><text x="402" y="107">dataset_history</text><text x="402" y="182">run_log</text><text x="22" y="182">vault (outside)</text></g>
<g class="dg-mut"><text x="22" y="123">kind, owner</text><text x="22" y="139">credential reference</text><text x="202" y="123">load type, watermark</text><text x="202" y="139">key, version</text><text x="202" y="50">type, nullable, personal</text><text x="402" y="50">dataset depends on dataset</text><text x="402" y="125">old versions, kept by trigger</text><text x="402" y="200">each run records its version</text><text x="22" y="200">real secrets</text></g>
<g class="dg-line"><line x1="160" y1="115" x2="190" y2="115"/><line x1="275" y1="60" x2="275" y2="85"/><line x1="360" y1="95" x2="390" y2="40"/><line x1="360" y1="112" x2="390" y2="112"/><line x1="360" y1="135" x2="390" y2="185"/><line x1="85" y1="145" x2="85" y2="160" stroke-dasharray="4 4"/></g></svg>'''},
        {'id': 'layers', 'title': 'Constraints, checks and history',
         'caption': 'From the lab: five mistakes refused on write, seven checks before release, and a version for every run.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ly-t ly-d" class="dg">
<title id="ly-t">Three layers of protection</title>
<desc id="ly-d">Constraints refuse a missing watermark, an unknown kind, a password, a missing system and a shared target. Checks find datasets without columns, undescribed keys and watermarks, a wrong watermark type, unmarked personal data, a dependency on an inactive dataset and a cycle. History shows that run 1 used version 1 and run 2 used version 2.</desc>
<rect class="dg-acc" x="10" y="15" width="195" height="165" rx="4"/><rect class="dg-acc" x="222" y="15" width="195" height="165" rx="4"/><rect class="dg-box" x="434" y="15" width="196" height="165" rx="4"/>
<g class="dg-txt"><text x="22" y="40">constraints, on write</text><text x="234" y="40">checks, before release</text><text x="446" y="40">history, after the fact</text></g>
<g class="dg-mut"><text x="22" y="66">no watermark</text><text x="22" y="88">unknown kind</text><text x="22" y="110">password in reference</text><text x="22" y="132">missing system</text><text x="22" y="154">shared target table</text><text x="234" y="66">no columns</text><text x="234" y="88">key not described</text><text x="234" y="110">watermark type</text><text x="234" y="132">personal not marked</text><text x="234" y="154">dependency cycle</text><text x="446" y="66">trigger keeps old rows</text><text x="446" y="88">run 1: version 1, full</text><text x="446" y="110">run 2: version 2</text><text x="446" y="132">incremental on amount</text><text x="446" y="154">caught: decimal watermark</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build a metadata repository that refuses bad configuration, finds hidden problems and explains every run.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The schema is plain SQL and can be read on its own.</p>',
        'steps': [
            '<strong>Read</strong> <code>schema.sql</code>. Which constraint protects against two datasets writing to one table?',
            '<strong>Run</strong> <code>python repo_lab.py</code>. Which of the five refused mistakes would have caused the worst incident?',
            '<strong>Part 3</strong>: fix each finding in <code>repo.py</code> until all checks say none. Which one needed a decision from a person?',
            '<strong>Explain</strong> how the cycle query avoids looping forever.',
            '<strong>Part 4</strong>: change the claim watermark to a column called <code>modified_at</code> of type timestamp. Which checks change?',
            '<strong>Add a table</strong> for schedules with a CHECK that refuses an empty cron expression. What else should it refuse?',
        ],
        'code': [
            tested('schema.sql: tables, constraints and the history trigger', 'metadata_repo/schema.sql', lang='sql'),
            tested('repo.py: sample content and validation checks', 'metadata_repo/repo.py'),
            tested('repo_lab.py', 'metadata_repo/repo_lab.py', 'metadata_repo/repo_lab'),
            tested('test_repo.py', 'metadata_repo/test_repo.py'),
        ],
        'verify': ul('Five inserts are refused, each with a clear constraint message.', 'Checks find endorsement without columns, holder.email unmarked, broker depending on inactive commission, and the cycle policy > holder > claim > policy.', 'Run 1 used version 1 (full), run 2 version 2 (incremental).', 'The decimal watermark is found after the change.'),
        'extend': ul('Load the repository from YAML files and run the checks as a deployment step.', 'Add an environment column and a promotion script from test to production.'),
    },
    'scenarios': [
        {'id': 'sc-two-writers', 'title': 'Two datasets, one table', 'industry': 'Insurance', 'kind': 'Constraints', 'context': 'Two teams onboarded similar claim extracts.', 'architecture': 'Configuration table without a unique target name.', 'volume': 'Illustrative.',
         'problem': 'Claim figures changed depending on which job ran last.', 'symptoms': ul('The table was overwritten twice a night.', 'Row counts alternated.'), 'impact': 'A reserving report used the wrong extract for a month.',
         'investigation': ol('Listed datasets by target table: two rows for bronze_claim.'), 'root_cause': 'Nothing in the repository prevented two writers.', 'mitigation': 'Disabled one dataset.',
         'solution': 'A UNIQUE constraint on target_table, plus a check in the release pipeline that lists new targets for review.',
         'steps': ol('Find duplicates.', 'Decide which is right.', 'Add the constraint.', 'Review new targets.'), 'code': tested('Repository schema', 'metadata_repo/schema.sql', lang='sql'),
         'alternatives': ul('Target names generated from system and dataset.'), 'tradeoffs': 'Renaming a target needs a migration.', 'validation': 'The second insert is refused.', 'monitoring': 'Refused configuration changes.',
         'interview': '"The database could have said no. We never asked it to."'},
        {'id': 'sc-which-config', 'title': 'Which settings did Tuesday\'s load use?', 'industry': 'Insurance', 'kind': 'History', 'context': 'A policy load produced too few rows one Tuesday.', 'architecture': 'Configuration edited in place, no history.', 'volume': 'Illustrative.',
         'problem': 'Nobody could reproduce the load.', 'symptoms': ul('The configuration had been changed twice since.', 'The run log had only a status.'), 'impact': 'Two days of investigation without a conclusion.',
         'investigation': ol('Asked people what they had changed.'), 'root_cause': 'Neither configuration versions nor their use in runs were recorded.', 'mitigation': 'Reloaded the day with today\'s settings.',
         'solution': 'A history table filled by trigger, a version on each dataset, and the version recorded in every run.',
         'steps': ol('Add versions.', 'Keep old rows by trigger.', 'Record the version per run.', 'Answer from a query.'), 'code': snippet('Configuration used by a run', '''SELECT r.run_id, r.config_version, coalesce(d.load_type, h.load_type) AS load_type
FROM run_log r
LEFT JOIN dataset d ON d.dataset_id = r.dataset_id AND d.version = r.config_version
LEFT JOIN dataset_history h ON h.dataset_id = r.dataset_id AND h.version = r.config_version
WHERE r.run_id = 2;'''),
         'alternatives': ul('Configuration as files in version control, with the commit recorded per run.'), 'tradeoffs': 'More rows to keep.', 'validation': 'Explain any run from the last year.', 'monitoring': 'Runs without a version.',
         'interview': '"We knew the load failed. We could not know what it had been told to do."'},
        {'id': 'sc-password', 'title': 'A password in a connection string', 'industry': 'Banking', 'kind': 'Secrets', 'context': 'An engineer onboarded a database under time pressure.', 'architecture': 'Connection strings stored in the configuration table.', 'volume': 'Illustrative.',
         'problem': 'A production password appeared in a configuration export.', 'symptoms': ul('The export was attached to a ticket.'), 'impact': 'The password had to be rotated across systems.',
         'investigation': ol('Searched the repository for "password": four rows.'), 'root_cause': 'The repository accepted any text, including secrets.', 'mitigation': 'Rotated the passwords.',
         'solution': 'Only vault references are allowed. A CHECK constraint refuses other text, and a secret scanner runs on every configuration change.',
         'steps': ol('Move secrets to a vault.', 'Store references only.', 'Refuse other text.', 'Scan changes.'), 'code': tested('Credential reference check', 'metadata_repo/schema.sql', lang='sql'),
         'alternatives': ul('Identity-based access without stored credentials.'), 'tradeoffs': 'The vault becomes a dependency of every run.', 'validation': 'A password insert is refused.', 'monitoring': 'Scanner findings.',
         'interview': '"The repository is read by many people. Secrets have no place there."'},
    ],
    'questions': [
        Q(1, 'E', 'entities', 'Conceptual', 'Name the core entities of a metadata repository for ingestion.', 'What, where, how, when.', 'Source systems, datasets, columns, dependencies and run logs. Later: schedules, quality rules, reconciliation rules and watermarks.', 'Start small and grow.', 'None needed.', 'Starting with every possible table.', 'Systems, datasets, columns, dependencies, runs.'),
        Q(2, 'E', 'constraint', 'Multiple choice', 'Which mistake can a CHECK constraint on the dataset table prevent?', 'One row, one rule.', 'An incremental load without a watermark column.', 'The rule involves only columns of the same row.', 'None needed.', 'Expecting CHECK to see other tables.', 'Row rules in CHECK, cross-row rules in queries.', '#lab',
          options=['A dependency cycle', 'An incremental load without a watermark column', 'A dataset without described columns', 'An unmarked personal column in another table'], answer=1),
        Q(3, 'E', 'secrets', 'Conceptual', 'Why should the repository hold credential references instead of credentials?', 'Who can read it?', 'Many people and tools read configuration; exports and logs spread it. A reference such as vault:policy-db is harmless without vault access, and secrets can be rotated without changing configuration.', 'Secrets need their own protection.', 'Identity-based access.', 'Encrypting the column and keeping the key nearby.', 'Point to secrets, do not store them.'),
        Q(4, 'E', 'history', 'Conceptual', 'Why record the configuration version in each run?', 'Explain later.', 'So that any run can be explained and reproduced later, even after the configuration has changed.', 'Incidents are investigated after changes.', 'Record a commit id of configuration files.', 'Keeping only the current configuration.', 'Every run says which settings it used.', '#lab'),
        Q(5, 'I', 'unique', 'Scenario', 'Two datasets write to the same target table. How do you prevent this permanently?', 'Database rule.', 'A UNIQUE constraint on the target table name, so that the second definition cannot be saved. Clean existing duplicates first, deciding which is right.', 'A constraint applies to every editor and tool.', 'Generate target names from system and dataset names.', 'A wiki page asking people to check.', 'Let the database say no.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'dataset(dataset_id, name) and column_meta(dataset_id, name). List datasets that have no described columns.', 'NOT EXISTS.', 'SELECT d.name\nFROM dataset d\nWHERE NOT EXISTS (SELECT 1 FROM column_meta c WHERE c.dataset_id = d.dataset_id)\nORDER BY d.name;', 'A dataset without columns cannot be validated.', 'LEFT JOIN ... WHERE c.dataset_id IS NULL.', 'An inner join, which returns only datasets that have columns.', 'Find what is missing.', '#lab',
          output="For the lab repository: ('endorsement',)."),
        Q(7, 'I', 'coding', 'Coding', 'deps is a dict mapping each dataset to the list it depends on. Write a function that returns True if there is a cycle.', 'Depth-first with a path set.', "def has_cycle(deps):\n    visiting, done = set(), set()\n    def visit(n):\n        if n in visiting:\n            return True\n        if n in done:\n            return False\n        visiting.add(n)\n        found = any(visit(m) for m in deps.get(n, []))\n        visiting.discard(n)\n        done.add(n)\n        return found\n    return any(visit(n) for n in deps)", 'A cycle means no valid run order exists.', 'The recursive SQL query in the lab.', 'Only checking direct self-references.', 'A cycle has no first step.', '#lab',
          output="has_cycle({'policy': ['holder'], 'holder': ['claim'], 'claim': ['policy']}) returns True; without the claim entry it returns False."),
        Q(8, 'I', 'files-db', 'Technology selection', 'Should configuration live in files or in a database?', 'Both have strengths.', 'Files give review, history and easy diffs; a database gives constraints, joins and live run history. A common design writes definitions as files, validates them in the deployment pipeline and loads them into the repository database, where runs and watermarks are kept.', 'Combine review with enforcement.', 'Database only, with change history by trigger.', 'Editing production configuration in a table by hand.', 'Write as files, enforce in the database.', '#concepts'),
        Q(9, 'A', 'checks', 'Architecture design', 'Which checks would you run before releasing configuration changes?', 'Across rows and tables.', 'Datasets without columns; key and watermark columns not described or of the wrong type; unmarked personal columns; dependencies on inactive or missing datasets; cycles; duplicate targets; owners missing. Refuse the release if any check finds something.', 'Constraints cannot see these.', 'Warnings for low-risk findings.', 'Running checks only after failures.', 'Validate before you deploy.', '#lab'),
        Q(10, 'A', 'environments', 'Scenario', 'An engineer fixed a production load by editing the repository directly. What is wrong, and what process do you set up?', 'Promote, do not edit.', 'The change skipped review, tests and history, and test and production now differ. Keep one repository per environment, make changes in development, validate, promote to test and then production through the pipeline, and restrict direct writes to an emergency role with logging.', 'Configuration is code in effect.', 'Emergency changes followed by back-porting.', 'Giving everyone write access.', 'Configuration moves through environments like code.', '#concepts'),
        Q(11, 'A', 'questions', 'Architecture design', 'Which questions should the repository answer for auditors and support?', 'Who, what, when, why.', 'Which datasets hold personal data; who owns each source; what depends on a table; which configuration a given run used; how many rows each run loaded and why it failed. Design tables and keys so that each is one query.', 'The repository serves more than the loader.', 'Connect it to a catalogue for search.', 'Designing only for the loader\'s needs.', 'Design for the questions you will be asked.', '#concepts'),
        Q(12, 'A', 'wide-table', 'Scenario', 'An old framework keeps all configuration in one table with 40 text columns. How do you migrate?', 'Normalise and validate.', 'Split it into systems, datasets, columns and dependencies with proper types and constraints. Load the old rows through a script that reports every value that fails the new rules, fix those with owners, and run both in parallel until results match.', 'Constraints reveal hidden mistakes.', 'A view that presents the new tables in the old shape.', 'Copying the 40 columns into a new database unchanged.', 'Normalise, validate, then switch.', '#concepts'),
        Q(13, 'X', 'standards', 'Technology selection', 'Would you use an open metadata standard or your own schema?', 'Exchange and fit.', 'Use your own small schema for the framework\'s operational needs, and export to open standards for exchange: lineage events in OpenLineage form, catalogue entries in the catalogue\'s format. Adopting a large standard as the internal model often adds complexity without benefit.', 'Internal fit, external exchange.', 'Adopt a catalogue\'s model if it already runs your platform.', 'Inventing a standard for exchange.', 'Own the core, speak standards outside.', '#concepts'),
        Q(14, 'X', 'scale', 'Architecture design', 'The repository will describe 100 systems, 3,000 datasets and 60,000 columns. What changes?', 'Maintenance and access.', 'Column metadata should be harvested from sources automatically and reviewed, not typed. Owners maintain their systems\' rows through self-service with validation. Checks run incrementally on changed rows. Read access is broad, write access narrow.', 'People cannot type 60,000 rows correctly.', 'A catalogue as the source of column metadata.', 'Central data entry by one team.', 'Harvest, validate, delegate.', '#concepts'),
        Q(15, 'X', 'design-review', 'Open-ended', 'You review a repository design. What are your first five questions?', 'Integrity, history, secrets, process, use.', 'What stops invalid configuration from being saved? How are cross-table problems found before release? Can we explain any past run? Where are secrets? How do changes move between environments, and who may write? Each answer should point to a constraint, query or process, not a promise.', 'Design shows in enforcement.', 'Ask for a demonstration of each.', 'Reviewing only the table diagram.', 'Ask what enforces each promise.', '#concepts'),
    ],
    'mistakes': [
        M('Configuration as free text', 'It is flexible.', 'Typos and impossible settings.', 'Types and CHECK constraints.', 'None.'),
        M('Editing in place without history', 'It is simpler.', 'Runs cannot be explained.', 'Versions and a history table.', 'None.'),
        M('Secrets in configuration', 'It works at once.', 'Passwords in exports and logs.', 'Vault references only.', 'None.'),
        M('Checks only after failures', 'Constraints seem enough.', 'Cycles and gaps reach production.', 'Validation in the release pipeline.', 'None.')],
    'decision': {'intro': 'Where should each rule live?', 'rows': [
        ('Rule within one row', 'CHECK constraint', 'Enforced on every write.'),
        ('Reference to another table', 'Foreign key', 'No dangling ids.'),
        ('Uniqueness', 'UNIQUE constraint', 'No duplicates possible.'),
        ('Rule across rows or tables', 'Validation query before release', 'Constraints cannot see it.'),
        ('Explaining past runs', 'Version per run and history table', 'Configuration changes later.')]},
    'assessment': {
        'quiz': [
            Z('Refused', 'Which mistake was refused by a foreign key in the lab?', ['A dataset for a missing system', 'An unknown source kind', 'A password', 'A cycle'], 'The system id did not exist.'),
            Z('Cycle', 'Which datasets formed the cycle?', ['policy, holder, claim', 'broker, commission', 'payment, policy', 'There was none'], 'Each depended on the next.'),
            Z('Inactive', 'Which active dataset depended on an inactive one?', ['broker', 'policy', 'payment', 'holder'], 'It depended on commission.'),
            Z('History', 'What did run 1 use?', ['Version 1, a full load', 'Version 2, incremental', 'No version', 'The current settings'], 'The trigger kept version 1.'),
            Z('Watermark', 'Why was "amount" flagged as a watermark?', ['It is a decimal, not a timestamp or counter', 'It was not described', 'It was personal', 'It was a key'], 'Watermarks must increase with change.'),
            Z('Secrets', 'What does the repository store for credentials?', ['A vault reference', 'The password', 'An encrypted password', 'Nothing at all'], 'Point to secrets.')],
        'assignment': '<p>Design a metadata repository for five sources you know. Write the schema with constraints for every rule that fits in one row, write at least five validation queries for rules across rows, and add versioning with a history table. Seed three mistakes and show how each is caught. Add half a page on how changes move from development to production.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: schema and constraints 3, validation queries 3, history 2, change process 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Let the database say no.', 'Row rules in constraints, cross-row rules in checks.', 'Every run records its configuration version.', 'Point to secrets, do not store them.', 'Promote configuration, do not edit production.'],
        'terms': [('Metadata repository', 'Database of framework configuration.'), ('Constraint', 'Rule enforced on every write.'), ('Validation check', 'Query that finds cross-row problems.'), ('Configuration version', 'Numbered state of settings.'), ('Credential reference', 'Pointer to a secret.')],
        'configs': [('target_table', 'UNIQUE', 'One writer per table'), ('load_type', "CHECK full or incremental with watermark", 'Row rule'), ('credential_ref', "vault:... only", 'No secrets')],
        'practices': ['Run checks in the release pipeline.', 'Keep one repository per environment.', 'Harvest column metadata from sources.'],
        'talking': ['The database could have said no. We never asked it to.', 'We knew the load failed. We could not know what it had been told to do.', 'Secrets have no place in configuration.']},
    'references': [
        {'title': 'SQLite: CREATE TABLE and constraints', 'url': 'https://www.sqlite.org/lang_createtable.html', 'version': '3.x', 'note': 'CHECK, UNIQUE and foreign key constraints as used in the lab.'},
        {'title': 'SQLite: WITH clause and recursive queries', 'url': 'https://www.sqlite.org/lang_with.html', 'version': '3.x', 'note': 'Recursive common table expressions, as in the cycle check.'},
        {'title': 'PostgreSQL: constraints', 'url': 'https://www.postgresql.org/docs/current/ddl-constraints.html', 'version': 'current', 'note': 'The same ideas in a server database.'},
        {'title': 'OpenLineage documentation', 'url': 'https://openlineage.io/docs/', 'version': 'current', 'note': 'An open standard for exchanging lineage from runs.'}],
}
