"""Chapter: Schema drift, data drift, freshness and contracts (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/drift (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'drift-freshness-contracts',
    'title': 'Schema Drift, Data Drift, Freshness and Contracts: Catch the Change Before It Lands',
    'description': 'Detect schema drift against a data contract, measure data drift with PSI, check arrival and '
                   'content freshness, and tell defects from real change.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Auto Loader, Glue Schema Registry and ODCS shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Data contracts in practice (Module 7).', 'SLAs, SLOs and SLIs for data platforms (Module 10).',
                      'Rule engines: Great Expectations and Soda (this module).'],
    'objectives': [
        'Compare an observed schema with a contract and classify changes as breaking or additive.',
        'Spot a likely rename from value overlap.',
        'Measure distribution drift with the population stability index (PSI).',
        'Check arrival freshness and content freshness separately.',
        'Decide whether drift is a defect or a real change in the business.',
    ],
    'why': '<p>Rules written last month check what the data looked like last month. Producers ship releases, customers change behaviour and files stop arriving, and none of that fails a job. Larkspur Bank\'s card processor sends hourly files under a contract. In one morning the lab sees three kinds of change at once.</p>'
           '<p>A producer release renames <code>merchant_id</code> and sends amounts in integer pence: two breaking schema changes, and an amount PSI of 8.14. A mobile promotion doubles the mobile share from 20.0% to 40.1%: PSI 0.20, a real change and not a defect. Then files stop after 10:05, and the 10:05 file holds data 48 hours old. It arrived on time but carried stale content. Each needs a different check and a different response.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Data Product Owner', 'Data Reliability Engineer'],
    'outcomes': ['A contract check that stops breaking changes.', 'Drift monitors with sensible bands.', 'Two freshness checks per feed.'],
    'concepts': {
        'simple': ul(
            '<strong>Schema drift</strong>: fields appear, disappear, change type or change meaning.',
            '<strong>Data drift</strong>: the shape of the values changes (mix of channels, size of amounts) while the schema stays the same.',
            '<strong>Freshness</strong>: how recent the data is. Late files and old data inside on-time files are different problems.',
            '<strong>A data contract</strong> writes down what the producer promises: fields, types, nullability, freshness and owner.'),
        'intermediate': '''
<p><strong>Breaking or additive.</strong> A new optional field is additive: load it, report it, and let consumers opt in. A missing required field, a type change or nulls in a required field are breaking: stop the load before bad data reaches silver. In the lab, the release batch produces two breaking and two additive findings, and the verdict is STOP.</p>
<p><strong>Renames look like a removal plus an addition.</strong> Compare the values of the new field with the values of the missing one. When 100% of <code>merchant_ref</code> values were seen before as <code>merchant_id</code>, it is almost certainly a rename. Ask the producer and map it; don\'t silently create a second column.</p>
<p><strong>Type changes can hide in plain sight.</strong> Amounts moving from <code>"12.34"</code> to <code>1234</code> are still numbers. A loader that casts everything to a number accepts them, and every total is 100 times too large. The contract check catches the type change; the data drift check catches the effect.</p>''',
        'advanced': '''
<p><strong>PSI.</strong> Bucket a baseline (deciles for numbers, categories for text), compute each bucket\'s share today and in the baseline, then sum <code>(actual - expected) * ln(actual / expected)</code>. Common bands: below 0.10 stable, 0.10 to 0.25 moderate, above 0.25 major. Fix the bucket edges from the baseline so that a shift moves rows between buckets.</p>
<p><strong>Defect or real change?</strong> Drift says something changed, not that something is wrong. The promotion moves channel PSI to 0.20 with no schema change and no change in amounts. The release moves amount PSI to 8.14 and dividing by 100 brings it back to 0.002, which points to a unit change. Route moderate drift to the data owner for a look; route major drift together with a schema change to the producer as an incident.</p>
<p><strong>Two freshness checks.</strong> <em>Arrival freshness</em> measures the time since the last file (145 minutes at 12:30 against a 120-minute limit). <em>Content freshness</em> measures how old the data inside each file is (the 10:05 file holds 48-hour-old bookings). A re-sent old file passes the first check and fails the second, and the reverse happens when a file arrives late but holds current data.</p>''',
        'architect': '''
<p><strong>Enforce at the boundary.</strong> Put the contract check where data enters: at the landing zone, or in the schema registry for streams. A registry with BACKWARD compatibility rejects a producer that drops a required field, before any consumer sees it.</p>
<p><strong>Evolve deliberately.</strong> Auto Loader and Delta can add new columns automatically (<code>addNewColumns</code>, <code>mergeSchema</code>) or rescue unexpected data into a column. That is fine for additive changes. Breaking changes need a new contract version, a deprecation period, and both versions served until consumers move.</p>
<p><strong>Baselines and seasonality.</strong> Compare against the same weekday or the same hour, not just yesterday, or every Monday and month end raises a drift alert. Store PSI per column per day so owners can see trends, and alert on change in PSI, not only on its level.</p>''',
    },
    'diagrams': [
        {'id': 'three', 'title': 'Three changes, three checks',
         'caption': 'From the lab: each change is caught by a different check and goes to a different owner.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="tc-t tc-d" class="dg">
<title id="tc-t">Three kinds of change</title>
<desc id="tc-d">Producer release: schema check finds amount type change and merchant_id renamed; amount PSI 8.14; stop and raise an incident. Mobile promotion: no schema change; channel PSI 0.20; tell the data owner. Files stop and an old file is re-sent: freshness checks find a 145-minute gap and 48-hour-old content.</desc>
<g class="dg-txt"><text x="20" y="30">change</text><text x="200" y="30">caught by</text><text x="440" y="30">response</text></g>
<line class="dg-line" x1="20" y1="40" x2="620" y2="40"/>
<rect class="dg-warn" x="20" y="55" width="160" height="35"/><text class="dg-txt" x="30" y="77">producer release</text>
<rect class="dg-box" x="20" y="100" width="160" height="35"/><text class="dg-txt" x="30" y="122">mobile promotion</text>
<rect class="dg-warn" x="20" y="145" width="160" height="35"/><text class="dg-txt" x="30" y="167">files stop, old re-sent</text>
<g class="dg-mut"><text x="200" y="70">schema: 2 breaking</text><text x="200" y="86">amount PSI 8.14</text>
<text x="200" y="122">channel PSI 0.20</text>
<text x="200" y="160">arrival gap 145 min</text><text x="200" y="176">content 48 h old</text>
<text x="440" y="77">STOP, producer incident</text><text x="440" y="122">tell data owner</text><text x="440" y="167">chase producer, hold report</text></g></svg>'''},
        {'id': 'fresh', 'title': 'Arrival freshness and content freshness',
         'caption': 'A file can arrive on time and still hold old data.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="fr-t fr-d" class="dg">
<title id="fr-t">Two freshness checks</title>
<desc id="fr-d">Timeline from 01:07 to 12:30: hourly files until 09:07, a file at 10:05 holding data from two days earlier, then no files; at 12:30 the gap is 145 minutes.</desc>
<line class="dg-line" x1="20" y1="70" x2="620" y2="70"/>
<g class="dg-txt"><text x="20" y="100">01:07</text><text x="330" y="100">09:07</text><text x="390" y="100">10:05</text><text x="570" y="100">12:30</text></g>
<g class="dg-mut"><text x="60" y="50">hourly files, data under 1 h old</text><text x="370" y="30">content 48 h old</text><text x="450" y="60">gap 145 min</text></g>
<rect class="dg-box" x="20" y="64" width="330" height="12"/><rect class="dg-warn" x="390" y="64" width="12" height="12"/></svg>'''},
    ],
    'lab': {
        'goal': 'Check four batches of an hourly card feed against a contract for schema drift, data drift and freshness.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python drift_lab.py</code>. Which findings stop the load, and which only report?',
            '<strong>Explain</strong> how the lab decides that <code>merchant_ref</code> is a renamed <code>merchant_id</code>.',
            '<strong>Compare</strong> the PSI for the promotion and for the release. Which is a defect?',
            '<strong>Make</strong> <code>channel</code> required in the contract. What happens to the morning batch, and is that the right call?',
            '<strong>Change</strong> the baseline to the same hour on the previous day instead of the whole day. Does the channel PSI change?',
        ],
        'code': [
            tested('drift.py: contract, schema drift, PSI, freshness', 'drift/drift.py'),
            tested('drift_lab.py', 'drift/drift_lab.py', 'drift/drift_lab'),
            tested('test_drift.py', 'drift/test_drift.py'),
        ],
        'verify': ul('Release batch: STOP with 2 breaking and 2 additive findings.', 'Channel PSI 0.200 for the promotion; amount PSI 8.140 for the release, 0.002 after dividing by 100.', 'At 12:30: a 145-minute gap and a file with 48-hour-old data.'),
        'extend': ul('Write the contract as an Open Data Contract Standard YAML file and load it.', 'Add a null-rate drift check per column.'),
    },
    'scenarios': [
        {'id': 'sc-pence', 'title': 'The release that multiplied every total', 'industry': 'Banking', 'kind': 'Schema drift', 'context': 'Card processor v2 API.', 'architecture': 'JSON files to Auto Loader.', 'volume': '3,000 rows an hour.',
         'problem': 'Amounts in pence.', 'symptoms': ul('Totals 100 times too large.', 'No job failed.'), 'impact': 'Report wrong by orders of magnitude.',
         'investigation': ol('Schema check: decimal to integer.', 'PSI on amount 8.14.', 'Divide by 100: PSI 0.002.'), 'root_cause': 'Unannounced producer change.', 'mitigation': 'Batch stopped; producer rolled back.',
         'solution': 'Contract check at landing; breaking changes need a new contract version.',
         'steps': ol('Publish contract.', 'Check at landing.', 'Version breaking changes.'),
         'code': snippet('Auto Loader with rescue (untested)', '''(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/Volumes/larkspur/meta/schemas/cards")
   .option("cloudFiles.schemaEvolutionMode", "rescue")
   .schema("txn_id STRING, booked TIMESTAMP, amount DECIMAL(18,2), currency STRING, channel STRING, merchant_id STRING")
   .load("/Volumes/larkspur/landing/cards/"))''', 'python', 'untested'),
         'alternatives': ul('Schema registry with BACKWARD compatibility.'), 'tradeoffs': 'Producer coordination.', 'validation': 'Inject a v2 file.', 'monitoring': 'Contract findings per batch.',
         'interview': '"The contract check catches the type change; PSI catches the effect."'},
        {'id': 'sc-promo', 'title': 'The alert that was good news', 'industry': 'Banking', 'kind': 'Data drift', 'context': 'Mobile promotion.', 'architecture': 'Daily drift monitor.', 'volume': 'Channel mix.',
         'problem': 'Channel drift alert.', 'symptoms': ul('Mobile share 20% to 40%.'), 'impact': 'On-call woken for nothing.',
         'investigation': ol('No schema change.', 'Amounts stable.', 'Marketing calendar.'), 'root_cause': 'Real change in behaviour.', 'mitigation': 'Owner informed.',
         'solution': 'Moderate drift goes to the data owner, not on-call; known events annotate the baseline.',
         'steps': ol('Band alerts.', 'Route by band.', 'Annotate events.'), 'code': snippet('Bands', '''psi < 0.10  stable
psi < 0.25  moderate -> data owner
else        major    -> on-call if schema or volume also changed''', 'text'),
         'alternatives': ul('Seasonal baselines.'), 'tradeoffs': 'Slower response to real defects.', 'validation': 'Alert review.', 'monitoring': 'PSI trend.',
         'interview': '"Drift says something changed, not that something is wrong."'},
        {'id': 'sc-old', 'title': 'The on-time file with old data', 'industry': 'Banking', 'kind': 'Freshness', 'context': 'Producer re-sent a file.', 'architecture': 'Hourly SFTP.', 'volume': 'One file.',
         'problem': 'Stale content.', 'symptoms': ul('Arrival check green.', 'Booked dates two days old.'), 'impact': 'Duplicate and missing data.',
         'investigation': ol('Max booked per file.'), 'root_cause': 'Retry job sent wrong file.', 'mitigation': 'File quarantined.',
         'solution': 'Check content freshness per file as well as arrival.',
         'steps': ol('Record max event time per file.', 'Compare with arrival.'), 'code': snippet('SQL', '''SELECT file_name, arrived_at, MAX(booked) AS newest,
       arrived_at - MAX(booked) AS content_lag
FROM landing_cards GROUP BY file_name, arrived_at
HAVING arrived_at - MAX(booked) > INTERVAL 3 HOURS''', 'sql'),
         'alternatives': ul('Sequence numbers.'), 'tradeoffs': 'None worth noting.', 'validation': 'Replay an old file.', 'monitoring': 'Content lag per file.',
         'interview': '"Arrival freshness and content freshness are two checks."'},
    ],
    'questions': [
        Q(1, 'E', 'schema', 'Conceptual', 'What is schema drift?', 'Structure.', 'A change in fields, types or nullability of incoming data compared with what was agreed.', 'Foundations.', 'Data drift.', 'Ignoring type changes.', 'Structure changed.'),
        Q(2, 'E', 'data', 'Multiple choice', 'Which is data drift rather than schema drift?', 'Values.', 'The mobile share doubles while fields and types stay the same.', 'Foundations.', 'Schema.', 'Confusing them.', 'Values shift.', '#concepts',
          options=['Mobile share doubles; schema unchanged', 'A field is renamed', 'A type changes to integer', 'A new field appears'], answer=0),
        Q(3, 'E', 'additive', 'Conceptual', 'Is a new optional field breaking?', 'Additive.', 'No: load and report it; consumers opt in. Missing required fields and type changes are breaking.', 'Contracts.', 'Stop all changes.', 'Stopping on additive change.', 'Additive.'),
        Q(4, 'E', 'fresh', 'Conceptual', 'Name the two freshness checks.', 'Two.', 'Arrival freshness (time since the last file) and content freshness (age of the data inside it).', 'Freshness.', 'Job end time.', 'Only arrival.', 'Arrival and content.'),
        Q(5, 'I', 'rename', 'Scenario', 'merchant_id is missing and merchant_ref is new. How do you tell if it is a rename?', 'Overlap.', 'Compare values: if nearly all merchant_ref values were seen as merchant_id, it is a rename. Confirm with the producer and map it.', 'Analysis.', 'Name similarity.', 'Creating a second column.', 'Value overlap.', '#lab'),
        Q(6, 'I', 'pence', 'Scenario', 'Amounts change from "12.34" to 1234. Which checks catch it?', 'Both.', 'The contract check (decimal to integer) and the amount PSI (8.14, back to 0.002 after dividing by 100).', 'Analysis.', 'Range rule.', 'Casting silently.', 'Type and PSI.', '#lab'),
        Q(7, 'I', 'psi', 'Coding', 'Write a PSI function for two dicts of bucket shares.', 'Formula.', "import math\ndef psi(e, a, eps=1e-4):\n    return sum((a.get(k, 0) - e.get(k, 0)) *\n               math.log((a.get(k, 0) + eps) / (e.get(k, 0) + eps))\n               for k in set(e) | set(a))", 'Drift.', 'KL divergence.', 'Edges from today.', 'Sum of weighted log ratios.', '#lab',
          output="psi({'card': .5, 'mobile': .2, 'online': .3}, {'card': .45, 'mobile': .4, 'online': .15}) -> 0.248 (moderate, just under 0.25)"),
        Q(8, 'I', 'sql', 'SQL', 'Find files whose newest booking is more than 3 hours before arrival.', 'Content lag.', "SELECT file_name, arrived_at, MAX(booked) AS newest\nFROM landing_cards\nGROUP BY file_name, arrived_at\nHAVING arrived_at - MAX(booked) > INTERVAL 3 HOURS;", 'Freshness.', 'Window functions.', 'Checking arrival only.', 'Max event time.', '#concepts',
          output='file_name=cards_1005.json  arrived_at=2026-12-16 10:05  newest=2026-12-14 09:59'),
        Q(9, 'A', 'route', 'Scenario', 'Channel PSI is 0.20 with no schema or amount change. Who gets told?', 'Route.', 'The data owner, as a moderate shift to explain (here a promotion); not on-call.', 'Operations.', 'Page on-call.', 'Treating drift as a defect.', 'Owner.', '#concepts'),
        Q(10, 'A', 'evolve', 'Scenario', 'How should a producer ship a breaking change?', 'Versioning.', 'New contract version, announced deprecation window, both versions served until consumers move, then retire the old one.', 'Contracts.', 'Big bang.', 'Silent changes.', 'Version and deprecate.', '#concepts'),
        Q(11, 'A', 'baseline', 'Scenario', 'Every Monday the drift monitor alerts. Why, and what do you change?', 'Seasonality.', 'The baseline is the previous day (Sunday). Compare with the same weekday or hour, and alert on change in PSI.', 'Monitoring.', 'Raise thresholds.', 'Muting alerts.', 'Seasonal baseline.', '#concepts'),
        Q(12, 'A', 'registry', 'Scenario', 'Where would you enforce the contract for a Kafka topic?', 'Boundary.', 'In the schema registry with BACKWARD (or FULL) compatibility, so incompatible producers are rejected at publish time.', 'Streaming.', 'Consumer checks only.', 'Checking downstream.', 'Registry.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design drift and freshness monitoring for Larkspur Bank\'s 40 feeds.', 'Components.', 'Contracts per feed in Git; contract check at landing (stop on breaking); PSI per column per day against seasonal baselines, stored as metrics; arrival and content freshness per feed; routing by severity; dashboards per owner; contract versioning process.', 'Synthesis.', 'Manual checks.', 'One alert channel.', 'Contract, drift, freshness, routing.', '#concepts'),
        Q(14, 'X', 'auto', 'Open-ended', 'Should the lakehouse evolve schemas automatically?', 'Trade-off.', 'For additive changes yes (addNewColumns, mergeSchema) with a report; never for type changes or removals, which need a contract version. Rescue unexpected data rather than drop it.', 'Design.', 'Always or never.', 'Automatic type widening of money.', 'Additive only.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Auto Loader schema evolution and rescue; Delta schema enforcement; Databricks data quality monitoring for drift and freshness; AWS Glue Schema Registry; Glue Data Quality; Open Data Contract Standard for contracts.', 'Tooling.', 'Custom only.', 'Tool before contract.', 'Contract first.', '#concepts'),
    ],
    'mistakes': [
        M('Casting everything to numbers', 'Loads never fail.', 'Pence become pounds.', 'Contract types.', 'None.'),
        M('Drift alerts to on-call', 'Fast response.', 'Alert fatigue.', 'Route by band.', 'Major drift with schema change.'),
        M('Arrival freshness only', 'Simple.', 'Old data passes.', 'Content freshness too.', 'Feeds without event time.'),
        M('Yesterday as baseline', 'Easy.', 'Weekly false alarms.', 'Seasonal baseline.', 'Flat workloads.')],
    'decision': {'intro': 'Which check for which change?', 'rows': [
        ('Field added', 'Schema check: additive', 'Load and report.'),
        ('Field removed or type changed', 'Schema check: breaking', 'Stop, producer incident.'),
        ('Distribution shift', 'PSI with bands', 'Owner reviews.'),
        ('Late or old data', 'Arrival and content freshness', 'Chase producer, hold report.')]},
    'assessment': {
        'quiz': [
            Z('Release', 'Release batch verdict?', ['STOP', 'LOAD', 'WARN', 'RETRY'], 'Two breaking findings.'),
            Z('Rename', 'Value overlap for merchant_ref?', ['100%', '50%', '0%', '90%'], 'Rename.'),
            Z('Promo', 'Channel PSI in the promotion?', ['0.200', '8.140', '0.005', '0.002'], 'Moderate.'),
            Z('Amount', 'Amount PSI after dividing by 100?', ['0.002', '8.140', '0.200', '1.000'], 'Unit change.'),
            Z('Gap', 'Arrival gap at 12:30?', ['145 min', '120 min', '48 h', '0'], 'Limit 120.'),
            Z('Old', 'Content age of the 10:05 file?', ['48 h', '3 h', '1 h', '145 min'], 'Re-sent file.')],
        'assignment': '<p>Write a contract for a feed you know, with fields, types, nullability, freshness and owner. Describe the schema check, the drift metrics and baseline, the two freshness checks, and how each finding is routed.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: contract 3, drift 2, freshness 2, routing 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Breaking stops, additive reports.', 'Renames show as value overlap.', 'PSI bands 0.10 and 0.25.', 'Drift is not always a defect.', 'Two freshness checks.', 'Seasonal baselines.'],
        'terms': [('PSI', 'Population stability index.'), ('Schema drift', 'Structural change.'), ('Data drift', 'Distribution change.'), ('Content freshness', 'Age of data inside a file.'), ('Compatibility mode', 'Registry rule for allowed schema changes.')],
        'configs': [('CONTRACT', 'drift.py', 'Fields, types, freshness'), ('arrival_max_gap_min', 'drift.py', '120'), ('content_max_lag_min', 'drift.py', '180')],
        'practices': ['Contract per feed.', 'Check at the boundary.', 'Version breaking changes.', 'Route by severity.'],
        'talking': ['The contract catches the type change; PSI catches the effect.', 'Drift says something changed, not that it is wrong.', 'On-time arrival is not fresh data.']},
    'references': [
        {'title': 'Databricks: configure schema inference and evolution in Auto Loader', 'url': 'https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema', 'version': 'current', 'note': 'addNewColumns and rescue.'},
        {'title': 'Databricks: data quality monitoring', 'url': 'https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/', 'version': 'current', 'note': 'Drift and freshness.'},
        {'title': 'AWS Glue Schema Registry', 'url': 'https://docs.aws.amazon.com/glue/latest/dg/schema-registry.html', 'version': 'current', 'note': 'Compatibility modes.'},
        {'title': 'Open Data Contract Standard', 'url': 'https://bitol-io.github.io/open-data-contract-standard/latest/', 'version': 'current', 'note': 'Contract format.'}],
}
