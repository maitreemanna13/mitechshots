"""Chapter: Azure and Google Cloud equivalents for AWS data platforms, and what really differs (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/multicloud (pure Python; no cloud
account is used). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'azure-gcp-equivalents',
    'title': 'Azure and Google Cloud Equivalents: Mapping an AWS Data Platform and What Really Differs',
    'description': 'Mapping AWS data services to Azure and Google Cloud, the differences that change designs, '
                   'portability through open formats, and moving data between clouds.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Service names and features checked against provider documentation on 2026-12-16; they change often.',
    'lab_minutes': 35,
    'prerequisites': ['Well-Architected, HA and DR (this module).'],
    'objectives': [
        'Map each AWS component of a data platform to its Azure and Google Cloud counterparts.',
        'Explain the differences that change designs: storage namespaces, stream scaling, warehouse models, identity.',
        'Score a platform\'s portability and see where open interfaces reduce migration effort.',
        'Translate lake paths between S3, ADLS Gen2 and Cloud Storage.',
        'Estimate how long moving historical data takes over a network.',
    ],
    'why': '<p>Calder Mutual acquired a company that runs on Azure, and its board asked whether a second cloud was a risk or an option. A slide mapping service names one-to-one suggested an easy move. The engineers knew better: a DynamoDB table does not become a Cosmos DB container by renaming it.</p>'
           '<p>The lab maps the ten main components of Calder\'s platform with the differences that matter. With assumed effort weights, 30% of components use open interfaces; the key-value store, the warehouse and the event stream carry the most migration effort, and switching events to the Kafka protocol raises the open share to 40%. Moving 200 TB of history takes about 23 days over 1 Gbps at 80% efficiency, but only about 2.3 days over 10 Gbps.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Head of Data'],
    'outcomes': ['A three-cloud mapping.', 'A portability assessment.', 'A migration transfer plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Storage</strong>: S3 (AWS), Azure Data Lake Storage Gen2 on Blob storage, Cloud Storage (Google).',
            '<strong>SQL analytics</strong>: Athena and Redshift; Synapse and Microsoft Fabric; BigQuery.',
            '<strong>Spark</strong>: EMR and Glue; Azure Databricks and Fabric Spark; Dataproc.',
            '<strong>Streams</strong>: Kinesis and MSK; Event Hubs (with a Kafka-compatible endpoint); Pub/Sub and Managed Service for Apache Kafka.',
            '<strong>Identity</strong>: IAM; Microsoft Entra ID with Azure RBAC; Cloud IAM.'),
        'intermediate': '''
<p><strong>Same category, different model.</strong> ADLS Gen2 has a hierarchical namespace with real directories and atomic renames; S3 and Cloud Storage buckets are flat by default (both now offer hierarchical options). Kinesis scales by shards, Event Hubs by partitions and throughput or processing units, Pub/Sub has no partitions and uses ordering keys. BigQuery has no clusters to size, while Redshift and Synapse dedicated pools do. DynamoDB, Cosmos DB and Bigtable differ in consistency, capacity units and indexing, so key-value designs are usually reworked.</p>
<p><strong>Billing units differ.</strong> Serverless SQL on all three bills on-demand queries by data processed, so partitioning and columnar formats pay off everywhere. Warehouses bill by nodes, capacity units or slots. Compare with your own query mix, not list prices.</p>
<p><strong>Identity is the deepest difference.</strong> AWS evaluates JSON policies with explicit deny; Azure and Google centre on role assignments at scopes (management group, subscription, resource group; organisation, folder, project), with deny features added later. Permissions rarely translate line by line.</p>''',
        'advanced': '''
<p><strong>Open interfaces travel.</strong> Parquet, Iceberg and Delta files, Spark code, the Kafka protocol, Airflow DAGs and PostgreSQL move with less rework. Catalogs, IAM, managed stream APIs and key-value stores do not. The lab counts open components and weights migration effort: 30% open, with the key-value store, warehouse and stream on top.</p>
<p><strong>Paths and catalogs.</strong> A lake path maps mechanically (<code>s3://calder-curated/claims/</code> to <code>abfss://curated@calderlake.dfs.core.windows.net/claims/</code> or <code>gs://calder-curated/claims/</code>). Table metadata is the hard part: Iceberg stores absolute paths, so moving tables means rewriting metadata or registering new tables, and a catalog per cloud (or one shared Iceberg REST catalog) must point at them.</p>
<p><strong>Data movement.</strong> 200 TB over 1 Gbps at 80% efficiency takes about 23 days; over 10 Gbps about 2.3. Egress charges apply when data leaves a cloud. Offline transfer appliances exist, though offerings change; check availability.</p>''',
        'architect': '''
<p><strong>Multi-cloud by design or by acquisition.</strong> Running one platform across clouds doubles operational skills and controls; most organisations pick a primary cloud and integrate others at clear boundaries (data sharing, open-format exchange, APIs).</p>
<p><strong>Portability is a cost you choose.</strong> Open formats and engines buy optionality cheaply. Abstracting every managed service costs more than it saves. Decide which components must be portable (usually data and transformation code) and accept provider services elsewhere.</p>
<p><strong>Exit plans.</strong> Regulators increasingly ask for exit strategies from critical providers. Keep data in open formats, document the mapping and effort, measure transfer time, and test a small exit (one domain) rather than claim it.</p>
<p><strong>Keep the mapping current.</strong> Service names change (Fabric, Dataplex, Data Firehose); date the mapping and review it yearly.</p>''',
    },
    'diagrams': [
        {'id': 'map', 'title': 'Where portability comes from',
         'caption': 'From the lab: open interfaces carry half the migration effort under the stated assumption.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="mp-t mp-d" class="dg">
<title id="mp-t">Open and provider-specific components</title>
<desc id="mp-d">Open interfaces: table formats, Spark, Airflow orchestration, and PostgreSQL. Provider-specific: object storage APIs, catalogs, event streams, key-value stores, warehouses, identity and keys. The key-value store, warehouse and event stream carry most migration effort.</desc>
<rect class="dg-acc" x="10" y="20" width="300" height="180" rx="8"/><rect class="dg-warn" x="330" y="20" width="300" height="180" rx="8"/>
<g class="dg-txt"><text x="20" y="44">open interfaces (30%)</text><text x="340" y="44">provider-specific (70%)</text></g>
<g class="dg-mut"><text x="20" y="72">Parquet, Iceberg, Delta</text><text x="20" y="96">Spark code</text><text x="20" y="120">Airflow DAGs</text><text x="20" y="144">(PostgreSQL, Kafka protocol)</text>
<text x="340" y="72">key-value store (largest effort)</text><text x="340" y="96">warehouse</text><text x="340" y="120">event stream API</text><text x="340" y="144">identity, catalog, keys</text><text x="340" y="168">storage APIs</text></g></svg>'''},
        {'id': 'move', 'title': 'Moving 200 TB',
         'caption': 'From the lab: 80% sustained efficiency assumed; a 14-day window.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="mv-t mv-d" class="dg">
<title id="mv-t">Transfer time by link</title>
<desc id="mv-d">200 terabytes take 23.1 days over 1 gigabit per second, 2.3 days over 10, and 1.2 days over 20. Only the 1 gigabit link misses a 14-day window.</desc>
<g class="dg-mut"><text x="10" y="34">1 Gbps</text><text x="10" y="74">10 Gbps</text><text x="10" y="114">20 Gbps</text></g>
<rect class="dg-warn" x="90" y="20" width="462" height="20" rx="2"/><rect class="dg-acc" x="90" y="60" width="46" height="20" rx="2"/><rect class="dg-acc" x="90" y="100" width="24" height="20" rx="2"/>
<line class="dg-line" x1="370" y1="12" x2="370" y2="130" stroke-dasharray="4 3"/><text class="dg-mut" x="376" y="140">14-day window</text>
<g class="dg-txt"><text x="560" y="35">23.1 d</text><text x="144" y="75">2.3 d</text><text x="122" y="115">1.2 d</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Map an AWS platform to Azure and Google Cloud, score its portability, translate lake paths, and size a migration.',
        'setup': '<p>Python 3.10 or later; standard library only. No cloud account is used. The mapping is a dated teaching summary and the effort weights are assumptions: verify both before deciding.</p>',
        'steps': [
            '<strong>Run</strong> <code>python multicloud_lab.py</code>. Which three differences would most change a design?',
            '<strong>Add</strong> a search component (OpenSearch) with its Azure and Google counterparts and a note on what differs.',
            '<strong>Change</strong> the effort weights to your own estimates and see which components rank highest.',
            '<strong>Translate</strong> a partitioned Iceberg table path and list what in its metadata must change.',
            '<strong>Compute</strong> how many parallel 10 Gbps links move 2 PB in 14 days.',
            '<strong>Write</strong> a one-page exit plan for one domain.',
        ],
        'code': [
            tested('equivalents.py: mapping, portability, paths, transfer', 'multicloud/equivalents.py'),
            tested('multicloud_lab.py', 'multicloud/multicloud_lab.py', 'multicloud/multicloud_lab'),
            tested('test_equivalents.py', 'multicloud/test_equivalents.py'),
        ],
        'verify': ul('Ten components mapped with differences.', '30% open, effort 36.5; 40% and 34 with the Kafka protocol.', 'abfss and gs paths printed.', '23.1, 2.3 and 1.2 days for 200 TB.'),
        'extend': ul('Map identity: translate one AWS policy into Azure role assignments and note what cannot be expressed.', 'Compare on-demand SQL costs for your query mix with current list prices.'),
    },
    'scenarios': [
        {'id': 'sc-rename', 'title': 'The migration that renamed services', 'industry': 'Insurance', 'kind': 'Migration planning', 'context': 'A plan mapped each AWS service to an Azure name.', 'architecture': 'DynamoDB, Kinesis, Redshift.', 'volume': 'Three domains.',
         'problem': 'Estimates ignored model differences.', 'symptoms': ul('Effort doubling during the pilot.'), 'impact': 'Delayed programme.',
         'investigation': ol('Listed semantic differences per component.'), 'root_cause': 'Name mapping without design mapping.', 'mitigation': 'Re-planned.',
         'solution': 'Mapping with differences and effort weights; open interfaces first; pilot one domain.',
         'steps': ol('Map with differences.', 'Weight effort.', 'Pilot.'), 'code': snippet('Portability', '''share, effort, top = portability()
# 30% open; key-value store, warehouse, event stream on top''', 'python'),
         'alternatives': ul('Stay single-cloud with data sharing.'), 'tradeoffs': 'Honest estimates look bigger.', 'validation': 'Pilot effort against estimate.', 'monitoring': 'Burn-down per component.',
         'interview': '"Map the design, not the names."'},
        {'id': 'sc-exit', 'title': 'The regulator asks for an exit plan', 'industry': 'Banking', 'kind': 'Exit strategy', 'context': 'A regulator required exit plans for critical cloud services.', 'architecture': 'Single-cloud data platform.', 'volume': 'Petabytes.',
         'problem': 'No tested exit.', 'symptoms': ul('Plan was a document only.'), 'impact': 'Regulatory finding risk.',
         'investigation': ol('Assessed formats and dependencies.'), 'root_cause': 'Portability never measured.', 'mitigation': 'Interim plan.',
         'solution': 'Open table formats, documented mapping, measured transfer time, one domain rehearsed on a second cloud.',
         'steps': ol('Measure.', 'Rehearse small.', 'Review yearly.'), 'code': snippet('Transfer estimate', '''transfer_days(2000, 10)   # about 23 days over one 10 Gbps link''', 'python'),
         'alternatives': ul('Exit to on-premises.'), 'tradeoffs': 'Rehearsal cost.', 'validation': 'Rehearsal report.', 'monitoring': 'Share of data in open formats.',
         'interview': '"An exit plan is tested or it is fiction."'},
        {'id': 'sc-acq', 'title': 'An acquisition on another cloud', 'industry': 'Insurance', 'kind': 'Integration', 'context': 'The acquired company runs Azure with Delta tables.', 'architecture': 'AWS lake with Iceberg; Azure with Fabric.', 'volume': 'Illustrative.',
         'problem': 'Group reporting needs both.', 'symptoms': ul('Manual extracts.'), 'impact': 'Slow consolidated reporting.',
         'investigation': ol('Listed shared datasets.'), 'root_cause': 'No integration boundary.', 'mitigation': 'Monthly extracts.',
         'solution': 'Exchange curated tables in open formats at a defined boundary; keep each platform native; one group catalog of shared data products.',
         'steps': ol('Define shared products.', 'Agree formats.', 'Automate exchange.'), 'code': snippet('Boundary', '''Azure (Delta, Fabric)  --curated Parquet/Delta/Iceberg-->  AWS (Iceberg, Athena)
                       contracts, owners, schedules''', 'text'),
         'alternatives': ul('Migrate the acquisition fully.'), 'tradeoffs': 'Two skill sets.', 'validation': 'Reconciled group totals.', 'monitoring': 'Exchange freshness.',
         'interview': '"Integrate at boundaries; migrate only when it pays."'},
    ],
    'questions': [
        Q(1, 'E', 'storage', 'Conceptual', 'What are the object storage services on the three clouds?', 'Three names.', 'Amazon S3, Azure Data Lake Storage Gen2 on Blob storage, Google Cloud Storage.', 'Foundation.', 'Fabric OneLake.', 'Assuming identical behaviour.', 'S3, ADLS, GCS.'),
        Q(2, 'E', 'bq', 'Multiple choice', 'Which is Google Cloud\'s serverless data warehouse?', 'Warehouse.', 'BigQuery.', 'Mapping.', 'Dataproc for Spark.', 'Bigtable.', 'BigQuery.', '#concepts',
          options=['BigQuery', 'Bigtable', 'Dataproc', 'Pub/Sub'], answer=0),
        Q(3, 'E', 'open', 'Conceptual', 'Which parts of a data platform port most easily?', 'Open.', 'Open formats (Parquet, Iceberg, Delta), Spark code, Airflow DAGs, PostgreSQL, the Kafka protocol.', 'Portability.', 'Containers.', 'Managed service APIs.', 'Open interfaces.'),
        Q(4, 'E', 'identity', 'Conceptual', 'How does AWS IAM differ from Azure RBAC?', 'Model.', 'AWS evaluates JSON policies with explicit deny; Azure assigns roles at scopes through Entra ID identities.', 'Deepest difference.', 'Deny assignments.', 'Line-by-line translation.', 'Policies vs role assignments.'),
        Q(5, 'I', 'stream', 'Scenario', 'A Kinesis design relies on 8 shards for ordering per claim. What changes on Pub/Sub?', 'Ordering.', 'No shards or partitions: use ordering keys (per claim) and design for its delivery and redelivery behaviour.', 'Model difference.', 'Managed Kafka.', 'Assuming shards exist.', 'Ordering keys.', '#concepts'),
        Q(6, 'I', 'coding', 'Coding', 'Translate an s3:// lake path to ADLS Gen2 with one container per zone.', 'Parse.', "bucket, _, key = uri.removeprefix('s3://').partition('/')\nzone = bucket.removeprefix('calder-')\nazure = f'abfss://{zone}@calderlake.dfs.core.windows.net/{key}'", 'Path mapping.', 'Shortcuts in OneLake.', 'Forgetting metadata paths.', 'abfss://zone@account.', '#lab',
          output='abfss://curated@calderlake.dfs.core.windows.net/claims/...'),
        Q(7, 'I', 'iceberg', 'Scenario', 'Copying Iceberg files to another cloud, the table does not open. Why?', 'Absolute paths.', 'Iceberg metadata stores absolute file paths; rewrite metadata or register new tables pointing at the new locations.', 'Metadata matters.', 'Catalog migration tools.', 'Copying files only.', 'Absolute paths.', '#concepts'),
        Q(8, 'I', 'transfer', 'Scenario', 'How long to move 200 TB over 10 Gbps at 80% efficiency?', 'Bits.', '200e12 × 8 / (10e9 × 0.8) ≈ 200,000 s ≈ 2.3 days.', 'Plan transfers.', 'Parallel links.', 'Ignoring efficiency.', 'About 2.3 days.', '#lab'),
        Q(9, 'A', 'kv', 'Technology selection', 'Moving DynamoDB to Azure: Cosmos DB or PostgreSQL?', 'Access patterns.', 'Cosmos DB for key-value at scale with similar partition design; PostgreSQL if patterns are relational and scale allows. Either way, redesign from access patterns.', 'Patterns decide.', 'Table storage.', 'Lift and shift.', 'Patterns first.', '#concepts'),
        Q(10, 'A', 'portable', 'Scenario', 'Should every managed service be wrapped in an abstraction for portability?', 'Cost.', 'No; keep data and transformation code portable, accept provider services elsewhere; abstraction everywhere costs more than it saves.', 'Choose where.', 'Kubernetes everywhere.', 'Abstracting everything.', 'Portable where it pays.', '#concepts'),
        Q(11, 'A', 'billing', 'Scenario', 'How do you compare SQL engine costs across clouds?', 'Your mix.', 'Replay your query mix: bytes processed for on-demand engines, capacity hours for warehouses; include storage and egress.', 'Measured comparison.', 'Benchmarks.', 'List prices only.', 'Your workload.', '#concepts'),
        Q(12, 'A', 'egress', 'Scenario', 'What hidden cost appears in cross-cloud integration?', 'Leaving.', 'Egress charges for data leaving a cloud, plus duplicated storage and pipelines.', 'Data gravity.', 'Private interconnects.', 'Assuming free transfer.', 'Egress.', '#concepts'),
        Q(13, 'X', 'strategy', 'Open-ended', 'Primary cloud or active multi-cloud for a data platform?', 'Trade-off.', 'Usually a primary cloud with boundaries to others; active multi-cloud doubles skills and controls and is justified only by strong regulatory or business needs.', 'Pragmatic.', 'Best-of-breed per workload.', 'Multi-cloud by default.', 'Primary plus boundaries.', '#concepts'),
        Q(14, 'X', 'exit', 'Open-ended', 'What makes an exit plan credible?', 'Evidence.', 'Open formats, a dated mapping with effort, measured transfer times and costs, and a rehearsed exit of one domain.', 'Tested.', 'Contractual terms.', 'A document only.', 'Rehearsed.', '#scenarios'),
        Q(15, 'X', 'design', 'Architecture design', 'Integrate Calder Mutual\'s Azure acquisition.', 'Complete.', 'Keep each platform native; agree shared data products in open formats; exchange at a boundary with contracts; a group catalog; identity federation for analysts; review migration only when costs justify it.', 'Boundary design.', 'Full migration.', 'Manual extracts.', 'Boundaries and open formats.', '#scenarios'),
    ],
    'mistakes': [
        M('Mapping names, not designs', 'Quick slides.', 'Underestimated effort.', 'Map differences.', 'None.'),
        M('Abstracting everything', 'Portability.', 'Cost and lowest-common-denominator features.', 'Portable where it pays.', 'Regulated exits.'),
        M('Ignoring table metadata', 'Files copied.', 'Broken tables.', 'Rewrite or re-register metadata.', 'Plain Parquet.'),
        M('Undated mappings', 'Convenient.', 'Wrong names and features.', 'Date and review.', 'None.')],
    'decision': {'intro': 'How portable should each part be?', 'rows': [
        ('Data at rest', 'Open formats', 'Highest value.'),
        ('Transformations', 'Spark or SQL in open engines', 'Reuse.'),
        ('Orchestration', 'Airflow', 'DAGs port.'),
        ('Streams', 'Kafka protocol where it fits', 'Fewer rewrites.'),
        ('Identity and keys', 'Provider-native', 'Accept and document.')]},
    'assessment': {
        'quiz': [
            Z('Open', 'Share of open components in the lab?', ['30%', '70%', '50%', '10%'], '3 of 10.'),
            Z('Top', 'Largest migration effort?', ['Key-value store', 'Table format', 'Keys', 'Object storage'], 'Redesign.'),
            Z('Kafka', 'Open share with the Kafka protocol for events?', ['40%', '30%', '100%', '50%'], 'From the lab.'),
            Z('NS', 'Which storage has a hierarchical namespace with atomic renames?', ['ADLS Gen2', 'Every bucket by default', 'None', 'Only S3'], 'ADLS Gen2.'),
            Z('1G', '200 TB over 1 Gbps at 80%?', ['About 23 days', 'About 2 days', 'About 1 day', 'About 230 days'], 'From the lab.'),
            Z('Devices', 'Offline devices of 80 TB usable for 200 TB?', ['3', '2', '4', '1'], 'Round up.')],
        'assignment': '<p>For a platform you know, map every component to the other two clouds with the differences that change designs, score portability with your own effort weights, translate two table paths and list the metadata to change, estimate transfer time for your history, and write a one-page exit or integration plan.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: mapping 3, portability 2, paths 2, transfer 1, plan 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Map designs, not names.', 'Storage namespaces differ.', 'Streams scale differently.', 'Identity models differ most.', 'Open formats and engines travel.', 'Measure transfer time and egress.'],
        'terms': [('ADLS Gen2', 'Azure Data Lake Storage with hierarchical namespace.'), ('BigQuery', 'Google\'s serverless warehouse.'), ('Event Hubs', 'Azure event streaming with a Kafka endpoint.'), ('Fabric', 'Microsoft\'s analytics platform on OneLake.'), ('Exit plan', 'Tested strategy to leave a provider.')],
        'configs': [('abfss://container@account.dfs.core.windows.net/', 'ADLS Gen2', 'Path form'), ('gs://bucket/', 'Cloud Storage', 'Path form'), ('ordering key', 'Pub/Sub', 'Per-key order')],
        'practices': ['Date the mapping.', 'Pilot one domain.', 'Keep data in open formats.', 'Review exit plans yearly.'],
        'talking': ['Map the design, not the names.', 'An exit plan is tested or it is fiction.', 'Integrate at boundaries.']},
    'references': [
        {'title': 'Azure for AWS professionals: service comparison', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/aws-professional/services', 'version': 'current', 'note': 'Microsoft\'s mapping.'},
        {'title': 'Compare AWS and Azure services to Google Cloud', 'url': 'https://cloud.google.com/docs/get-started/aws-azure-gcp-service-comparison', 'version': 'current', 'note': 'Google\'s mapping.'},
        {'title': 'Azure Data Lake Storage: hierarchical namespace', 'url': 'https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-namespace', 'version': 'current', 'note': 'Directories and renames.'},
        {'title': 'Pub/Sub: ordering messages', 'url': 'https://cloud.google.com/pubsub/docs/ordering', 'version': 'current', 'note': 'Ordering keys.'},
        {'title': 'Azure Event Hubs for Apache Kafka', 'url': 'https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-kafka-overview', 'version': 'current', 'note': 'Kafka endpoint.'},
        {'title': 'Apache Iceberg: table spec', 'url': 'https://iceberg.apache.org/spec/', 'version': 'current', 'note': 'Metadata and paths.'}],
}
