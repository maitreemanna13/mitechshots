"""Chapter: Amazon Bedrock Knowledge Bases (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/bedrock_kb (boto3 + moto for S3 and the
CreateKnowledgeBase control plane; a labelled local emulator for ingestion jobs, chunking and Retrieve, which moto does
not implement). Real-service calls (data source, RetrieveAndGenerate, guardrails) appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'bedrock-knowledge-bases',
    'title': 'Amazon Bedrock Knowledge Bases: Managed RAG on AWS',
    'description': 'Set up a Bedrock knowledge base over S3 with metadata files, choose chunking, read ingestion job '
                   'statistics and filter retrieval.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, boto3 1.34, moto 5. Local emulator for ingestion and Retrieve. Bedrock API shapes as documented in 2026.',
    'lab_minutes': 50,
    'prerequisites': ['Incremental indexing, deletion and re-indexing (this module).', 'AWS basics: S3, IAM roles (Module 11).'],
    'objectives': [
        'Describe the parts of a Bedrock knowledge base: data source, embedding model, vector store, ingestion job, Retrieve and RetrieveAndGenerate.',
        'Attach metadata to S3 documents with .metadata.json files and filter retrieval on it.',
        'Choose a chunking strategy (fixed size, hierarchical, semantic, none) and know it is fixed per data source.',
        'Read ingestion job statistics to confirm incremental sync, deletes and failures.',
        'Decide when a managed knowledge base fits and where you still own design and evaluation.',
    ],
    'why': '<p>Corvane Engineering runs on AWS and wants a runbook assistant without operating its own ingestion pipeline. Bedrock Knowledge Bases provides one. It crawls a data source such as S3, chunks and embeds documents with a chosen model, writes vectors to a store (OpenSearch Serverless, Aurora PostgreSQL, S3 Vectors and others), and serves Retrieve and RetrieveAndGenerate APIs. Several decisions are still yours: chunking, metadata, filters, permissions, sync schedule and evaluation.</p>'
           '<p>The lab creates the knowledge base with boto3 against moto and runs ingestion and retrieval in a local emulator, because moto does not implement those APIs. Four chunking set-ups return the right fact for 40, 40, 37 and 40 of 40 questions, while the context returned per question ranges from 139 to 1,110 words. A second ingestion job reports 2 modified, 2 deleted and 1 failed document, the failure caused by a broken metadata file. A filter on a metadata key that no document has matches nothing, silently.</p>',
    'roles': ['AI Application Developer', 'Cloud Data Engineer', 'Solutions Architect', 'Data Architect'],
    'outcomes': ['A knowledge base design for S3 sources with metadata.', 'A chunking choice backed by measurement.', 'An ingestion monitoring checklist.'],
    'concepts': {
        'simple': ul(
            '<strong>Knowledge base</strong>: Bedrock\'s managed RAG index: embedding model plus vector store plus APIs.',
            '<strong>Data source</strong>: where documents come from (S3, web crawler, Confluence, SharePoint, Salesforce and others), with its chunking settings.',
            '<strong>Ingestion job</strong>: a sync run that adds, updates and deletes chunks to match the data source.',
            '<strong>Metadata file</strong>: <code>doc.pdf.metadata.json</code> next to <code>doc.pdf</code> in S3, holding attributes to filter on.',
            '<strong>Retrieve / RetrieveAndGenerate</strong>: return chunks only, or chunks plus a model-written answer with citations.'),
        'intermediate': '''
<p><strong>Set-up order.</strong> Create an IAM service role that can read the bucket, call the embedding model and write to the vector store; create the vector store (or let the console create one); create the knowledge base with the embedding model ARN; add a data source with its chunking configuration; start an ingestion job. In the lab, moto validates the CreateKnowledgeBase request.</p>
<p><strong>Chunking is a data source setting.</strong> FIXED_SIZE (maxTokens and overlapPercentage), HIERARCHICAL (parent and child sizes, retrieval on children, parents returned), SEMANTIC (split where meaning changes) or NONE (each file is one chunk). It cannot be changed on an existing data source: changing it means a new data source and a full re-ingestion. Measure before you choose.</p>
<p><strong>Metadata.</strong> Each <code>.metadata.json</code> file holds <code>{"metadataAttributes": {...}}</code> with strings, numbers, booleans or string lists. A malformed file fails that document\'s ingestion; the lab\'s second job reports it in <code>failureReasons</code>.</p>''',
        'advanced': '''
<p><strong>Incremental sync.</strong> Ingestion jobs compare the data source with what was indexed: new, modified (text or metadata) and deleted documents are processed, unchanged ones skipped. The statistics (<code>numberOfNewDocumentsIndexed</code>, <code>numberOfModifiedDocumentsIndexed</code>, <code>numberOfDocumentsDeleted</code>, <code>numberOfDocumentsFailed</code>) are your audit trail: alert on failures and on unexpected deletes. Schedule jobs from S3 events or a timer; a knowledge base is only as fresh as its last job.</p>
<p><strong>Filters.</strong> Retrieve accepts a filter tree: equals, notEquals, greaterThan and lessThan variants, in, notIn, startsWith, listContains, stringContains, combined with andAll and orAll. A filter on a misspelled or missing key returns nothing without an error, so test filters against known documents. Use filters for permissions (group lists), recency and site, but see the permission-aware retrieval chapter for sync and caching rules.</p>
<p><strong>Generation options.</strong> RetrieveAndGenerate adds a model call with citations, prompt templates, guardrails and query decomposition. Retrieve alone lets you keep your own prompt, reranker and evaluation in your application, which many teams prefer for control.</p>''',
        'architect': '''
<p><strong>Fit.</strong> Managed knowledge bases suit teams on AWS who want standard connectors, managed embedding and storage, and IAM-based access. You give up control over parsing details, ranking internals and some tuning. Keep an exit route: store your source of truth in S3 or your systems, not only in the knowledge base.</p>
<p><strong>Vector store choice.</strong> OpenSearch Serverless gives hybrid search and scale with a minimum capacity cost; Aurora PostgreSQL with pgvector suits teams already on Aurora and wanting SQL; S3 Vectors lowers storage cost for large, less latency-sensitive corpora. Check region availability and pricing for each before committing.</p>
<p><strong>Operations.</strong> Version the configuration (embedding model, chunking, parsing, vector store) in infrastructure code; changes to model or chunking mean a new data source or knowledge base and a blue-green switch in the application. Evaluate retrieval with your own judged question set after every change, exactly as for a self-built pipeline.</p>''',
    },
    'diagrams': [
        {'id': 'arch', 'title': 'Bedrock knowledge base components',
         'caption': 'Ingestion jobs move S3 documents and metadata into a vector store; Retrieve reads it with filters.',
         'svg': '''<svg viewBox="0 0 660 180" role="img" aria-labelledby="bk-t bk-d" class="dg">
<title id="bk-t">Bedrock knowledge base architecture</title>
<desc id="bk-d">S3 documents with metadata files form a data source. An ingestion job parses, chunks and embeds them with the embedding model and writes to the vector store. The application calls Retrieve with a filter, or RetrieveAndGenerate, which adds a model call with citations.</desc>
<rect class="dg-box" x="10" y="20" width="140" height="44"/><text class="dg-txt" x="20" y="40">S3 documents</text><text class="dg-mut" x="20" y="56">+ .metadata.json</text>
<rect class="dg-acc" x="180" y="20" width="150" height="44"/><text class="dg-txt" x="190" y="40">ingestion job</text><text class="dg-mut" x="190" y="56">parse, chunk, embed</text>
<rect class="dg-box" x="360" y="20" width="140" height="44"/><text class="dg-txt" x="370" y="46">vector store</text>
<rect class="dg-box" x="360" y="110" width="140" height="44"/><text class="dg-txt" x="370" y="130">Retrieve</text><text class="dg-mut" x="370" y="146">filter, top k</text>
<rect class="dg-box" x="520" y="110" width="130" height="44"/><text class="dg-txt" x="528" y="130">application</text><text class="dg-mut" x="528" y="146">or RetrieveAndGen.</text>
<rect class="dg-box" x="180" y="110" width="150" height="44"/><text class="dg-txt" x="190" y="136">embedding model</text>
<g class="dg-line"><line x1="150" y1="42" x2="180" y2="42"/><line x1="330" y1="42" x2="360" y2="42"/><line x1="255" y1="64" x2="255" y2="110"/><line x1="430" y1="64" x2="430" y2="110"/><line x1="500" y1="132" x2="520" y2="132"/></g></svg>'''},
        {'id': 'chunking', 'title': 'Chunking strategies measured',
         'caption': 'Questions answered from the top 3 results, and words of context returned per question.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="bc-t bc-d" class="dg">
<title id="bc-t">Chunking comparison</title>
<desc id="bc-d">FIXED_SIZE 300 with 20 percent overlap: 40 of 40, 820 words. FIXED_SIZE 60 with 10 percent overlap: 40 of 40, 139 words. HIERARCHICAL 400 and 60: 37 of 40, 938 words. NONE: 40 of 40, 1,110 words.</desc>
<text class="dg-txt" x="10" y="30">FIXED 300 / 20%</text><rect class="dg-box" x="200" y="18" width="295" height="16"/><text class="dg-mut" x="505" y="31">40/40, 820 words</text>
<text class="dg-txt" x="10" y="65">FIXED 60 / 10%</text><rect class="dg-acc" x="200" y="53" width="50" height="16"/><text class="dg-mut" x="260" y="66">40/40, 139 words</text>
<text class="dg-txt" x="10" y="100">HIERARCHICAL 400/60</text><rect class="dg-box" x="200" y="88" width="338" height="16"/><text class="dg-mut" x="545" y="101">37/40, 938</text>
<text class="dg-txt" x="10" y="135">NONE</text><rect class="dg-box" x="200" y="123" width="400" height="16"/><text class="dg-mut" x="440" y="118">40/40, 1,110 words</text></svg>'''},
        {'id': 'sync', 'title': 'Reading an ingestion job',
         'caption': 'The second job after one text edit, one metadata edit, two deletions and one broken metadata file.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="bs-t bs-d" class="dg">
<title id="bs-t">Ingestion job statistics</title>
<desc id="bs-d">Job 2 scanned 39 documents, indexed 2 modified, deleted 2 and failed 1 because of an invalid metadata file.</desc>
<rect class="dg-box" x="10" y="30" width="140" height="50"/><text class="dg-txt" x="20" y="52">scanned 39</text><text class="dg-mut" x="20" y="70">documents</text>
<rect class="dg-acc" x="170" y="30" width="140" height="50"/><text class="dg-txt" x="180" y="52">modified 2</text><text class="dg-mut" x="180" y="70">text + metadata</text>
<rect class="dg-box" x="330" y="30" width="140" height="50"/><text class="dg-txt" x="340" y="52">deleted 2</text><text class="dg-mut" x="340" y="70">removed from S3</text>
<rect class="dg-box" x="490" y="30" width="140" height="50"/><text class="dg-txt" x="500" y="52">failed 1</text><text class="dg-mut" x="500" y="70">bad metadata JSON</text></svg>'''},
    ],
    'lab': {
        'goal': 'Create a knowledge base over S3 with metadata files, compare chunking strategies, read ingestion statistics and test metadata filters, all offline.',
        'setup': '<p>Python 3.10 or later with boto3 and moto (<code>pip install boto3 moto</code>). moto mocks S3 and validates CreateKnowledgeBase, but does not implement data sources, ingestion jobs or Retrieve, so <code>kb_local.py</code> emulates their documented request and response shapes with keyword scoring in place of embeddings, and words in place of tokens. Ranking therefore differs from the real service; the shapes, metadata rules and sync statistics are what the lab teaches. No AWS account or credentials are needed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python kb_lab.py</code>. Which chunking choice gives the right fact with the least context?',
            '<strong>Add</strong> <code>overlapTokens</code> support to the hierarchical chunker and re-run. Do the 3 misses come back?',
            '<strong>Misspell</strong> a filter key (<code>Site</code> instead of <code>site</code>). What does Retrieve return, and how would you catch this in tests?',
            '<strong>Upload</strong> a metadata file without the <code>metadataAttributes</code> wrapper. What does the job report?',
            '<strong>Write</strong> the same Retrieve call against a real knowledge base (snippet below) and compare result shapes.',
        ],
        'code': [
            tested('kb_local.py: emulated ingestion jobs, chunking, Retrieve and filters', 'bedrock_kb/kb_local.py'),
            tested('kb_lab.py: S3 and CreateKnowledgeBase with moto, then the emulator', 'bedrock_kb/kb_lab.py', 'bedrock_kb/kb_lab'),
            tested('test_kb.py', 'bedrock_kb/test_kb.py'),
        ],
        'verify': ul('Chunking: 40, 40, 37 and 40 of 40 facts; 820, 139, 938 and 1,110 words returned per question.',
                     'Job 1: 40 new documents. Job 2: 2 modified, 2 deleted, 1 failed.',
                     'Filters: site north 17 documents, runbooks from 2022 on 9, group ops 27, missing key 0.'),
        'extend': ul('Add a SEMANTIC-style chunker that splits at sentence boundaries when the topic word changes.', 'Trigger ingestion from S3 event notifications instead of a schedule and measure freshness.'),
    },
    'scenarios': [
        {'id': 'sc-metadata', 'title': 'The filter that returned nothing', 'industry': 'Utilities', 'kind': 'Metadata', 'context': 'A runbook assistant filters by site.', 'architecture': 'Bedrock knowledge base over S3 with metadata files.', 'volume': '18,000 documents.',
         'problem': 'Harbour site users get "no information found".', 'symptoms': ul('Retrieve returns 0 results with the filter.', 'Works without the filter.'), 'impact': 'Harbour staff stop using the assistant.',
         'investigation': ol('List metadata keys in a sample of files.', 'Compare with the filter key.'), 'root_cause': 'Harbour documents were uploaded with key "Site"; filters are case-sensitive and missing keys never match.', 'mitigation': 'Filter with orAll on both keys.',
         'solution': 'Validate metadata files in the upload pipeline against a schema, fix existing files, re-sync, and add filter tests with known documents.',
         'steps': ol('Schema.', 'Validation on upload.', 'Fix and re-sync.', 'Filter tests.'),
         'code': snippet('Retrieve with a filter against a real knowledge base (untested)', '''import boto3

rt = boto3.client("bedrock-agent-runtime", region_name="eu-west-2")
resp = rt.retrieve(
    knowledgeBaseId="KBID12345",
    retrievalQuery={"text": "coupling bolt torque P-215"},
    retrievalConfiguration={"vectorSearchConfiguration": {
        "numberOfResults": 5,
        "overrideSearchType": "HYBRID",
        "filter": {"andAll": [
            {"equals": {"key": "site", "value": "harbour"}},
            {"greaterThanOrEquals": {"key": "year", "value": 2022}}]}}})
for r in resp["retrievalResults"]:
    print(r["score"], r["location"]["s3Location"]["uri"])''', 'python', 'untested'),
         'alternatives': ul('Separate knowledge base per site.'), 'tradeoffs': 'Validation adds a pipeline step.', 'validation': 'Known documents returned per filter.', 'monitoring': 'Zero-result rate per filter value.',
         'interview': '"Metadata filters fail silently, so I validate metadata on upload and test filters."'},
        {'id': 'sc-chunking', 'title': 'Changing chunking after go-live', 'industry': 'Insurance', 'kind': 'Configuration', 'context': 'Answers lacked context; the team wanted bigger chunks.', 'architecture': 'One S3 data source with fixed 300-token chunks.', 'volume': '250,000 documents.',
         'problem': 'The chunking setting could not be edited on the data source.', 'symptoms': ul('Update call rejected.', 'Plan to delete and recreate during business hours.'), 'impact': 'Risk of an empty knowledge base for hours.',
         'investigation': ol('Read data source update limits.', 'Estimate full ingestion time.'), 'root_cause': 'Chunking is fixed per data source.', 'mitigation': 'Keep the current setting.',
         'solution': 'Create a second data source or knowledge base with hierarchical chunking, ingest fully, evaluate on the judged set, switch the application by configuration, then remove the old one.',
         'steps': ol('New data source.', 'Full ingestion.', 'Evaluation.', 'Switch.', 'Clean-up.'),
         'code': snippet('Data source with hierarchical chunking (untested)', '''agent = boto3.client("bedrock-agent")
agent.create_data_source(
    knowledgeBaseId=kb_id, name="runbooks-hierarchical",
    dataSourceConfiguration={"type": "S3", "s3Configuration": {
        "bucketArn": "arn:aws:s3:::corvane-kb-docs", "inclusionPrefixes": ["runbooks/"]}},
    vectorIngestionConfiguration={"chunkingConfiguration": {
        "chunkingStrategy": "HIERARCHICAL",
        "hierarchicalChunkingConfiguration": {
            "levelConfigurations": [{"maxTokens": 1500}, {"maxTokens": 300}],
            "overlapTokens": 60}}})''', 'python', 'untested'),
         'alternatives': ul('Retrieve more chunks with the old setting.'), 'tradeoffs': 'Double ingestion cost for a while.', 'validation': 'Judged question set on both.', 'monitoring': 'Ingestion completion and failures.',
         'interview': '"Chunking is part of the index schema; changing it is a migration."'},
        {'id': 'sc-stale', 'title': 'Last week\'s procedure', 'industry': 'Pharmaceuticals', 'kind': 'Freshness', 'context': 'Procedures updated in S3 daily.', 'architecture': 'Ingestion job started manually by an engineer.', 'volume': '300 changes a week.',
         'problem': 'The assistant quoted superseded procedures.', 'symptoms': ul('Last ingestion job 9 days old.', 'No alert on job age.'), 'impact': 'Compliance deviation.',
         'investigation': ol('List ingestion jobs and dates.', 'Compare S3 modification times.'), 'root_cause': 'No scheduled or event-driven sync.', 'mitigation': 'Run ingestion now.',
         'solution': 'Start ingestion from S3 events through a queue with debouncing, plus a nightly job; alert on job failures, failed documents and job age.',
         'steps': ol('Event rule.', 'Debounce queue.', 'Nightly job.', 'Alerts.'),
         'code': snippet('Starting and checking an ingestion job (untested)', '''job = agent.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]
while job["status"] in ("STARTING", "IN_PROGRESS"):
    time.sleep(30)
    job = agent.get_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id,
                                  ingestionJobId=job["ingestionJobId"])["ingestionJob"]
stats = job["statistics"]
if job["status"] != "COMPLETE" or stats.get("numberOfDocumentsFailed", 0):
    alert(job.get("failureReasons"), stats)''', 'python', 'untested'),
         'alternatives': ul('Custom ingestion with your own pipeline.'), 'tradeoffs': 'More frequent jobs cost more.', 'validation': 'Freshness check on a changed document.', 'monitoring': 'Job age and failures.',
         'interview': '"A managed index is only as fresh as its last ingestion job."'},
    ],
    'questions': [
        Q(1, 'E', 'parts', 'Conceptual', 'Name the main parts of a Bedrock knowledge base.', 'Pipeline.', 'Data source with chunking settings, embedding model, vector store, ingestion jobs, and the Retrieve and RetrieveAndGenerate APIs.', 'Foundations.', 'Only a model.', 'Forgetting ingestion.', 'Index plus APIs.'),
        Q(2, 'E', 'metadata', 'Conceptual', 'How do you attach metadata to an S3 document for a knowledge base?', 'Sidecar.', 'Upload a file named after the document with .metadata.json appended, containing {"metadataAttributes": {...}}.', 'Metadata.', 'S3 object tags.', 'Wrong wrapper key.', 'Sidecar file.', '#lab'),
        Q(3, 'E', 'retrieve', 'Multiple choice', 'What does Retrieve return compared with RetrieveAndGenerate?', 'Chunks.', 'Retrieve returns chunks with scores, locations and metadata; RetrieveAndGenerate also calls a model and returns an answer with citations.', 'APIs.', 'They are the same.', 'Always using RetrieveAndGenerate.', 'Control.', '#concepts',
          options=['Chunks only, without a generated answer', 'A generated answer only', 'Embeddings', 'Ingestion statistics'], answer=0),
        Q(4, 'E', 'sync', 'Conceptual', 'What does an ingestion job do on its second run?', 'Incremental.', 'Processes new and modified documents (text or metadata), removes deleted ones and skips unchanged ones, reporting counts for each.', 'Sync.', 'Rebuilds everything.', 'Assuming full rebuild.', 'Incremental statistics.'),
        Q(5, 'I', 'chunkchange', 'Scenario', 'You want to change chunking on an existing data source. What do you do?', 'Migration.', 'Chunking is fixed per data source: create a new data source or knowledge base with the new setting, ingest, evaluate, switch, then remove the old one.', 'Configuration.', 'Edit the setting.', 'Deleting first.', 'Blue-green.', '#concepts'),
        Q(6, 'I', 'coding', 'Coding', 'Write a Retrieve filter: runbooks from 2022 or later at the north site.', 'andAll.', "flt = {'andAll': [\n    {'equals': {'key': 'doc_type', 'value': 'runbook'}},\n    {'greaterThanOrEquals': {'key': 'year', 'value': 2022}},\n    {'equals': {'key': 'site', 'value': 'north'}}]}", 'Filters.', 'String concatenation.', 'Wrong operator names.', 'Filter tree.', '#lab',
          output='runbooks from 2022 on       9 documents match'),
        Q(7, 'I', 'failed', 'Debugging', 'An ingestion job shows numberOfDocumentsFailed: 1. Where do you look?', 'Reasons.', 'In failureReasons on the job; common causes are malformed metadata files, unsupported formats, files over the size limit, or permissions on the bucket.', 'Operations.', 'Ignore it.', 'No alert on failures.', 'failureReasons.', '#lab'),
        Q(8, 'I', 'hier', 'Scenario', 'Hierarchical chunking missed 3 of 40 facts in the lab. Why, and what setting helps?', 'Overlap.', 'With no overlap, facts split across 60-word children lost their words\' co-occurrence; set overlapTokens or larger children.', 'Chunking.', 'Bigger parents.', 'Ignoring boundaries.', 'Overlap.', '#lab'),
        Q(9, 'A', 'store', 'Technology selection', 'OpenSearch Serverless, Aurora PostgreSQL or S3 Vectors as the vector store?', 'Workload.', 'OpenSearch Serverless for hybrid search and high query rates (with a minimum capacity cost); Aurora with pgvector when the team runs Aurora and wants SQL; S3 Vectors for large corpora where low storage cost matters more than latency. Check region availability.', 'Decision.', 'Always OpenSearch.', 'Ignoring idle cost.', 'Fit to workload.', '#concepts'),
        Q(10, 'A', 'perm', 'Architecture design', 'How would you enforce document permissions with a Bedrock knowledge base?', 'Metadata.', 'Write allowed groups into metadata files at upload from the source ACLs, pass a listContains or orAll filter with the user\'s verified groups on every Retrieve, re-sync on ACL changes, and add a live check where revocations matter.', 'Security.', 'Rely on IAM to the bucket.', 'Per-user filters from the prompt.', 'Metadata filters plus sync.', '#concepts'),
        Q(11, 'A', 'rag', 'Scenario', 'Why might you call Retrieve and do generation yourself instead of RetrieveAndGenerate?', 'Control.', 'To use your own prompt, reranker, model routing, citation format, caching and evaluation, and to apply permission and guardrail logic in one place.', 'Design.', 'Retrieve is cheaper always.', 'Losing control of prompts.', 'Own the generation.', '#concepts'),
        Q(12, 'A', 'emulator', 'Conceptual', 'What can the lab\'s emulator not tell you about the real service?', 'Limits.', 'Ranking quality (it uses keywords, not embeddings), token counts, latency, quotas, parsing of PDFs and cost; it covers request shapes, metadata rules and sync behaviour.', 'Testing.', 'Everything.', 'Trusting emulator scores.', 'Know the boundary.', '#lab'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s runbook assistant on Bedrock Knowledge Bases.', 'End to end.', 'S3 as source of truth with metadata files validated on upload (site, type, year, groups); hierarchical chunking measured on a judged set; vector store chosen by load; event-driven plus nightly ingestion with alerts; Retrieve with permission and site filters; own prompt and reranker; evaluation in CI; configuration in infrastructure code with blue-green changes.', 'Synthesis.', 'Console defaults.', 'No evaluation.', 'Managed but owned.', '#concepts'),
        Q(14, 'X', 'exit', 'Open-ended', 'How do you keep an exit route from a managed knowledge base?', 'Portability.', 'Keep documents and metadata in S3 or source systems, keep chunking and evaluation code that can run elsewhere, and keep application code behind a retrieval interface, so the index can be rebuilt in another store.', 'Strategy.', 'Export vectors only.', 'Index as source of truth.', 'Source of truth outside.', '#concepts'),
        Q(15, 'X', 'cost', 'Scenario', 'Estimate the main cost drivers of a Bedrock knowledge base.', 'Drivers.', 'Embedding calls at ingestion (corpus size and change rate), vector store capacity (minimum units for some stores), Retrieve and model calls per question, and parsing options such as model-based parsing. Measure change rate to estimate ingestion cost.', 'FinOps.', 'Only model tokens.', 'Ignoring store minimums.', 'Ingestion, store, queries.', '#concepts'),
    ],
    'mistakes': [
        M('Untested metadata filters', 'They look simple.', 'Silent zero results.', 'Schema validation and filter tests.', 'No filters.'),
        M('Choosing chunking without measurement', 'Defaults exist.', 'Poor answers, expensive change later.', 'Compare on a judged set first.', 'Prototypes.'),
        M('Manual ingestion jobs', 'Easy at first.', 'Stale answers.', 'Event-driven and scheduled jobs with alerts.', 'Static corpora.'),
        M('Ignoring failed document counts', 'Job says COMPLETE.', 'Documents silently missing.', 'Alert on numberOfDocumentsFailed.', 'None.'),
        M('Treating the knowledge base as the source of truth', 'Convenient.', 'No rebuild or exit path.', 'Keep sources in S3 or systems.', 'None.')],
    'decision': {'intro': 'Which Bedrock option for which need?', 'rows': [
        ('Standard sources, AWS-native team', 'Bedrock knowledge base', 'Managed connectors and storage.'),
        ('Need own prompt, reranker and evaluation', 'Retrieve plus own generation', 'Control.'),
        ('Quick prototype with citations', 'RetrieveAndGenerate', 'Fewest moving parts.'),
        ('Long documents, precise matching', 'Hierarchical chunking with overlap', 'Match small, return context.'),
        ('Custom parsing or non-AWS stores', 'Own pipeline', 'Full control.')]},
    'assessment': {
        'quiz': [
            Z('Wrapper', 'Which key wraps attributes in a .metadata.json file?', ['metadataAttributes', 'attributes', 'tags', 'metadata'], 'Documented wrapper.'),
            Z('Small', 'Words returned per question with FIXED_SIZE 60?', ['139', '820', '1,110', '938'], 'Small chunks.'),
            Z('Hier', 'Facts found with hierarchical 400/60 and no overlap?', ['37 of 40', '40 of 40', '30 of 40', '0 of 40'], 'Split facts.'),
            Z('Job2', 'Documents deleted in the second ingestion job?', ['2', '0', '1', '40'], 'Removed from S3.'),
            Z('Fail', 'Why did one document fail?', ['Invalid metadata JSON', 'Too large', 'Unsupported format', 'Permissions'], 'Broken sidecar.'),
            Z('Missing', 'Documents matched by a filter on a key no document has?', ['0', '40', '17', 'An error'], 'Silent.')],
        'assignment': '<p>Design a Bedrock knowledge base for a document set you know: metadata schema and validation, chunking choice with a measurement plan, vector store choice, sync triggers and alerts, permission filters and an evaluation plan. Include the infrastructure-as-code resources you would create.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: metadata and filters 3, chunking and store 3, sync and monitoring 2, evaluation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Data source, embedding model, vector store, ingestion jobs, Retrieve.', 'Metadata in .metadata.json with metadataAttributes.', 'Chunking fixed per data source.', 'Ingestion statistics are the audit trail.', 'Filters on missing keys match nothing.', 'Evaluate with your own judged set.'],
        'terms': [('Data source', 'Connector plus chunking settings.'), ('Ingestion job', 'Incremental sync run.'), ('Metadata file', 'Sidecar with attributes.'), ('Hierarchical chunking', 'Match children, return parents.'), ('RetrieveAndGenerate', 'Retrieval plus model answer.')],
        'configs': [('chunkingConfiguration', 'create_data_source', 'Strategy and sizes'), ('numberOfResults', 'Retrieve', 'Top k'), ('filter', 'Retrieve', 'Metadata filter tree'), ('overrideSearchType', 'Retrieve', 'HYBRID or SEMANTIC where supported')],
        'practices': ['Validate metadata on upload.', 'Event-driven plus nightly sync.', 'Alerts on failed documents and job age.', 'Configuration as code.'],
        'talking': ['Managed does not mean unowned.', 'Chunking change is a migration.', 'Filters fail silently: test them.']},
    'references': [
        {'title': 'Amazon Bedrock User Guide: Knowledge Bases', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html', 'version': 'current', 'note': 'Concepts and set-up.'},
        {'title': 'Amazon Bedrock: chunking and parsing for knowledge bases', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html', 'version': 'current', 'note': 'Chunking strategies.'},
        {'title': 'Amazon Bedrock: S3 data source and metadata files', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/s3-data-source-connector.html', 'version': 'current', 'note': 'Metadata file format.'},
        {'title': 'Bedrock Agent Runtime API: Retrieve', 'url': 'https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_Retrieve.html', 'version': 'current', 'note': 'Request, filters and results.'},
        {'title': 'moto: bedrock-agent', 'url': 'https://docs.getmoto.org/en/latest/docs/services/bedrock-agent.html', 'version': '5.x', 'note': 'Which Bedrock Agent operations moto implements.'}],
}
