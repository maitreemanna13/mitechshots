"""Chapter: Incremental indexing, deletion and re-indexing (Module 17).

Original explanations, examples and diagrams. Tested code: tools/course_code/incremental_index (Python standard library).
OpenSearch alias switching, pgvector delete-and-insert and a change-feed consumer appear as untested snippets.
Corvane Engineering is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'incremental-indexing-deletion',
    'title': 'Incremental Indexing, Deletion and Re-indexing for RAG',
    'description': 'Sync a changing source into a chunk index with content hashes, delete reliably, avoid orphans, '
                   'and switch embedding models safely.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. OpenSearch, PostgreSQL and change-feed code shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Embedding pipelines and vector databases (this module).', 'Change data capture concepts (Module 3).'],
    'objectives': [
        'Detect new, changed, unchanged and deleted documents with content hashes.',
        'Re-embed only changed chunks, and choose chunk boundaries that make reuse possible.',
        'Propagate deletes and document shrinkage so no stale or orphan chunks remain.',
        'Audit the index against the source with countable checks.',
        'Re-index for a new embedding model with a parallel index and an alias switch.',
    ],
    'why': '<p>Corvane Engineering\'s knowledge base changes every day: runbooks are edited, manuals replaced, old procedures withdrawn. Rebuilding the whole index each night is simple but costs an embedding call for every chunk. A careless incremental sync is worse: it keeps serving withdrawn procedures because it never deletes.</p>'
           '<p>The lab syncs 200 documents through 10 days of change. A full rebuild makes 11,263 embedding calls. Re-embedding changed documents makes 915. Re-embedding only changed chunks, recognised by hash, makes 395. A naive upsert costs the same as document-level sync, but after 10 days it still holds 227 chunks from deleted documents and 24 orphan chunks from documents that shrank, and all 36 deleted source documents remain searchable. Fixed-size windows reuse 36% of chunks against 57% for paragraph chunks, because one inserted paragraph shifts every window after it.</p>',
    'roles': ['Data Engineer', 'AI Application Developer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A hash-based incremental sync with deletes.', 'An index audit with stale, orphan, wrong and missing counts.', 'A blue-green re-indexing runbook.'],
    'concepts': {
        'simple': ul(
            '<strong>Full rebuild</strong>: re-chunk and re-embed everything on every run. Always consistent, always expensive.',
            '<strong>Incremental sync</strong>: process only what changed since the last run.',
            '<strong>Content hash</strong>: a fingerprint of a document or chunk; equal hashes mean unchanged text.',
            '<strong>Stale chunk</strong>: a chunk whose source document was deleted but is still searchable.',
            '<strong>Orphan chunk</strong>: an extra chunk left behind when a document got shorter.'),
        'intermediate': '''
<p><strong>Detect change.</strong> Prefer change events from the source (a change feed, webhooks, CDC). Otherwise list the source and compare document hashes with the last sync. Documents present in the index but absent from the source are deletions; never skip that comparison.</p>
<p><strong>Replace a document as a unit.</strong> For a changed document, delete all of its chunks and insert the new set in one step (a transaction, or a versioned write with a visible-version pointer). Upserting by chunk position alone leaves orphans when the document shrinks (24 in the lab).</p>
<p><strong>Reuse vectors by chunk hash.</strong> Before embedding, look up the chunk\'s hash among the document\'s old chunks (or a global hash cache). An edit to one paragraph then costs one embedding call, not the whole document.</p>''',
        'advanced': '''
<p><strong>Stable boundaries.</strong> Reuse depends on chunk text staying identical. Structure-based chunking (paragraphs, sections) keeps boundaries where the content is; fixed windows move with every insertion. In the lab, paragraph chunks reuse 57% of chunks in changed documents and fixed 60-word windows 36%.</p>
<p><strong>Deletes need proof.</strong> Retention policies and data subject requests require that deleted content can no longer be retrieved. Delete by document id across every store (vector index, keyword index, chunk table, caches), verify by searching for the document id and a distinctive phrase, and log the evidence. ANN indexes may keep tombstones until compaction: deleted rows must be excluded from results immediately and physically removed on a schedule.</p>
<p><strong>Audits.</strong> Compare the index with the source regularly: stale rows, orphans, rows whose hash differs from the source, and missing rows. All four should be zero; alert when they are not.</p>''',
        'architect': '''
<p><strong>Model changes are migrations.</strong> Vectors from different embedding models are not comparable. Build a new index version beside the current one, backfill it, replay changes that arrived during the backfill, validate retrieval quality, then switch an alias. Switching at 60% built leaves 39% of chunks unreachable for the new query embeddings. Keep the old version for rollback until the new one is proven.</p>
<p><strong>Ordering and idempotency.</strong> Change events can arrive late, duplicated or out of order. Store the source version or modification time with each document and ignore older events. Make every step idempotent so a retried batch does not double-insert.</p>
<p><strong>Cost model.</strong> Embedding cost follows changed chunks, not corpus size, once the sync is incremental. Track embedding calls per run, reuse rate and sync lag (time from source change to searchable) as operational metrics, next to the four audit counts.</p>''',
    },
    'diagrams': [
        {'id': 'sync', 'title': 'Incremental sync for one document',
         'caption': 'Compare hashes, reuse unchanged chunk vectors, replace the document\'s chunks as a unit, delete what the source deleted.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="is-t is-d" class="dg">
<title id="is-t">Incremental sync steps</title>
<desc id="is-d">For each source document, compare its hash with the stored hash. If equal, skip. If different, chunk it, look up each chunk hash among the old chunks, embed only new chunks, and replace all chunks of the document in one step. Documents in the index but not in the source are deleted.</desc>
<rect class="dg-box" x="10" y="20" width="110" height="40"/><text class="dg-txt" x="20" y="45">source doc</text>
<rect class="dg-box" x="140" y="20" width="110" height="40"/><text class="dg-txt" x="150" y="45">doc hash same?</text>
<rect class="dg-box" x="140" y="100" width="110" height="40"/><text class="dg-mut" x="150" y="125">yes: skip</text>
<rect class="dg-acc" x="270" y="20" width="120" height="40"/><text class="dg-txt" x="280" y="45">chunk + hash</text>
<rect class="dg-acc" x="410" y="20" width="120" height="40"/><text class="dg-txt" x="420" y="40">embed new only</text><text class="dg-mut" x="420" y="55">reuse by hash</text>
<rect class="dg-box" x="550" y="20" width="100" height="40"/><text class="dg-txt" x="558" y="45">replace all</text>
<rect class="dg-box" x="410" y="100" width="240" height="40"/><text class="dg-txt" x="420" y="125">in index, not in source: delete</text>
<g class="dg-line"><line x1="120" y1="40" x2="140" y2="40"/><line x1="195" y1="60" x2="195" y2="100"/><line x1="250" y1="40" x2="270" y2="40"/><line x1="390" y1="40" x2="410" y2="40"/><line x1="530" y1="40" x2="550" y2="40"/></g></svg>'''},
        {'id': 'cost', 'title': 'Embedding calls over 10 days',
         'caption': 'Same source changes, four sync strategies.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ic-t ic-d" class="dg">
<title id="ic-t">Embedding calls by strategy</title>
<desc id="ic-d">Full rebuild 11,263 calls; document-level 915; chunk-level 395; naive upsert 915 but with 227 stale and 24 orphan chunks.</desc>
<text class="dg-txt" x="10" y="30">full rebuild</text><rect class="dg-box" x="160" y="18" width="400" height="16"/><text class="dg-mut" x="565" y="31">11,263</text>
<text class="dg-txt" x="10" y="65">document-level</text><rect class="dg-box" x="160" y="53" width="33" height="16"/><text class="dg-mut" x="200" y="66">915</text>
<text class="dg-txt" x="10" y="100">chunk-level</text><rect class="dg-acc" x="160" y="88" width="14" height="16"/><text class="dg-mut" x="182" y="101">395</text>
<text class="dg-txt" x="10" y="135">naive upsert</text><rect class="dg-box" x="160" y="123" width="33" height="16"/><text class="dg-mut" x="200" y="136">915, plus 227 stale and 24 orphan chunks</text></svg>'''},
        {'id': 'bluegreen', 'title': 'Blue-green re-indexing for a model change',
         'caption': 'Build v2 beside v1, catch up, validate, then switch the alias.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="bg-t bg-d" class="dg">
<title id="bg-t">Blue-green re-index</title>
<desc id="bg-d">The alias points at index v1 while v2 is backfilled and catches up on changes. After validation the alias moves to v2, and v1 is kept for rollback.</desc>
<rect class="dg-box" x="10" y="45" width="100" height="40"/><text class="dg-txt" x="25" y="70">alias</text>
<rect class="dg-box" x="160" y="10" width="160" height="40"/><text class="dg-txt" x="170" y="35">v1 (serving)</text>
<rect class="dg-acc" x="160" y="80" width="160" height="40"/><text class="dg-txt" x="170" y="105">v2 backfill</text>
<rect class="dg-box" x="360" y="80" width="120" height="40"/><text class="dg-txt" x="370" y="105">catch-up</text>
<rect class="dg-box" x="510" y="80" width="120" height="40"/><text class="dg-txt" x="520" y="105">validate, switch</text>
<g class="dg-line"><line x1="110" y1="65" x2="160" y2="30"/><line x1="320" y1="100" x2="360" y2="100"/><line x1="480" y1="100" x2="510" y2="100"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare sync strategies by embedding calls over 10 days of change, audit the index, check deletes and simulate a model switch.',
        'setup': '<p>Python 3.10 or later, standard library only. 200 synthetic documents of 3 to 8 paragraphs change daily: edits, deletes, additions, inserted first paragraphs and shrinking documents. The embedder counts calls and returns a hash, so the lab measures cost and consistency, not retrieval quality.</p>',
        'steps': [
            '<strong>Run</strong> <code>python incr_lab.py</code>. Which strategy is both cheapest and clean?',
            '<strong>Double</strong> the edit rate in <code>evolve</code>. How do the four strategies scale?',
            '<strong>Change</strong> the fixed window from 60 to 200 words. Does reuse improve or worsen?',
            '<strong>Add</strong> a global hash cache shared across documents so moved paragraphs are reused. Measure calls.',
            '<strong>Make</strong> the sync idempotent under replay: run the same day twice and confirm zero extra calls.',
        ],
        'code': [
            tested('incr.py: source, change, chunking, sync strategies, audit and blue-green', 'incremental_index/incr.py'),
            tested('incr_lab.py', 'incremental_index/incr_lab.py', 'incremental_index/incr_lab'),
            tested('test_incr.py', 'incremental_index/test_incr.py'),
        ],
        'verify': ul('10 days: full 11,263 calls, document-level 915, chunk-level 395.', 'Naive upsert: 227 stale and 24 orphan chunks; 36 of 36 deleted documents still searchable.',
                     'Reuse in changed documents: 57% for paragraph chunks, 36% for fixed windows.', 'Alias switched at 60% built: v2 covers 61% of chunks.'),
        'extend': ul('Store a source version per document and ignore out-of-order change events.', 'Add tombstones with delayed physical deletion and measure how long deleted rows occupy space.'),
    },
    'scenarios': [
        {'id': 'sc-withdrawn', 'title': 'The withdrawn procedure', 'industry': 'Chemicals', 'kind': 'Deletion', 'context': 'A safety procedure was withdrawn after an incident.', 'architecture': 'Nightly upsert from the document system.', 'volume': '60,000 documents.',
         'problem': 'The assistant still cited the withdrawn procedure weeks later.', 'symptoms': ul('Citation to a document that returns 404.', 'Index rows exceed source chunks.'), 'impact': 'Operators followed an unsafe step.',
         'investigation': ol('Audit index against source.', 'Check sync code for deletes.'), 'root_cause': 'The sync only upserted listed documents; deletions were never propagated.', 'mitigation': 'Manual delete of the document\'s chunks.',
         'solution': 'Deletion detection by set difference and change events, delete across all stores, nightly audit with alerts, verification search.',
         'steps': ol('Set-difference deletes.', 'All stores.', 'Audit job.', 'Alert on stale > 0.'),
         'code': snippet('Replace a document\'s chunks atomically in PostgreSQL (untested)', '''BEGIN;
DELETE FROM chunks WHERE doc_id = $1;
INSERT INTO chunks (doc_id, pos, chunk_hash, text, embedding, source_version)
SELECT $1, pos, chunk_hash, text, embedding, $2 FROM staged_chunks WHERE doc_id = $1;
UPDATE documents SET doc_hash = $3, source_version = $2 WHERE doc_id = $1;
COMMIT;''', 'sql', 'untested'),
         'alternatives': ul('Full nightly rebuild.'), 'tradeoffs': 'Cost against simplicity.', 'validation': 'Deleted document not retrievable.', 'monitoring': 'Stale and orphan counts.',
         'interview': '"An incremental sync that cannot delete is a data quality incident on a timer."'},
        {'id': 'sc-cost', 'title': 'The embedding bill', 'industry': 'Legal', 'kind': 'Cost', 'context': 'Contracts indexed with a hosted embedding API.', 'architecture': 'Full rebuild every night.', 'volume': '9 million chunks, 0.4% change daily.',
         'problem': 'Embedding cost grew with the corpus while changes stayed small.', 'symptoms': ul('Nightly job takes 6 hours.', 'Calls equal corpus size.'), 'impact': 'Budget overrun.',
         'investigation': ol('Measure changed documents per day.', 'Estimate calls for incremental.'), 'root_cause': 'Full rebuild instead of change-driven sync.', 'mitigation': 'Weekly rebuilds.',
         'solution': 'Hash-based document detection, chunk-level vector reuse, paragraph chunking for stable boundaries.',
         'steps': ol('Document hashes.', 'Chunk hash reuse.', 'Stable chunking.', 'Cost metric.'),
         'code': snippet('Consuming a change feed into the indexer (untested)', '''for event in change_feed.read(since=checkpoint):
    if event.version <= stored_version(event.doc_id):
        continue                                   # late or duplicate event
    if event.type == "deleted":
        delete_everywhere(event.doc_id)
    else:
        reindex_document(event.doc_id, fetch(event.doc_id), event.version)
    checkpoint = event.offset
save_checkpoint(checkpoint)''', 'python', 'untested'),
         'alternatives': ul('Self-hosted embedding model.'), 'tradeoffs': 'More code paths to test.', 'validation': 'Audit counts zero after incremental runs.', 'monitoring': 'Calls per run, reuse rate.',
         'interview': '"Cost should follow change, not corpus size."'},
        {'id': 'sc-model', 'title': 'Half the knowledge base vanished', 'industry': 'Retail', 'kind': 'Re-indexing', 'context': 'Upgrade to a new embedding model.', 'architecture': 'New index built in place of the old one.', 'volume': '3 million chunks, 20-hour backfill.',
         'problem': 'During the upgrade, answers missed most documents.', 'symptoms': ul('Recall dropped sharply.', 'Index row count rising slowly.'), 'impact': 'Support assistant unusable for a day.',
         'investigation': ol('Check which model embedded queries and rows.', 'Check build progress.'), 'root_cause': 'Queries switched to the new model while the index was partly rebuilt.', 'mitigation': 'Revert query model.',
         'solution': 'Blue-green: build v2 beside v1, catch up on changes, validate on a judged set, switch an alias, keep v1 for rollback.',
         'steps': ol('Parallel index.', 'Backfill and catch-up.', 'Validation.', 'Alias switch.', 'Rollback window.'),
         'code': snippet('OpenSearch alias switch (untested)', '''POST /_aliases
{"actions": [
  {"remove": {"index": "chunks_v1", "alias": "chunks"}},
  {"add":    {"index": "chunks_v2", "alias": "chunks"}}
]}''', 'json', 'untested'),
         'alternatives': ul('Dual-write and dual-read during migration.'), 'tradeoffs': 'Double storage for a while.', 'validation': 'Recall on judged set before switch.', 'monitoring': 'Model version per query and per index.',
         'interview': '"A new embedding model is a migration with a parallel index and an alias."'},
    ],
    'questions': [
        Q(1, 'E', 'hash', 'Conceptual', 'How does a content hash help incremental indexing?', 'Fingerprint.', 'Equal hashes mean the text is unchanged, so the document or chunk can be skipped and its vector reused.', 'Foundations.', 'Timestamps only.', 'Re-embedding unchanged text.', 'Compare hashes.'),
        Q(2, 'E', 'deletes', 'Conceptual', 'How do you detect deletions when the source has no change feed?', 'Set difference.', 'List current source ids and remove index documents whose ids are no longer present.', 'Deletes.', 'Wait for errors.', 'Only upserting.', 'Compare id sets.'),
        Q(3, 'E', 'orphan', 'Multiple choice', 'What creates orphan chunks?', 'Shrinking.', 'Upserting chunks by position without deleting extra positions when a document gets shorter.', 'Consistency.', 'Duplicate embeddings.', 'Position-only upserts.', 'Replace as a unit.', '#lab',
          options=['Upserting by position when a document shrinks', 'Deleting a document', 'Changing the model', 'Adding a document'], answer=0),
        Q(4, 'E', 'stale', 'Conceptual', 'Why is a stale chunk worse than a missing one?', 'Confident wrong.', 'It produces confident answers from withdrawn content with a citation that looks valid; a missing chunk at worst leads to "not found".', 'Risk.', 'They are equal.', 'Ignoring deletes.', 'Withdrawn content.'),
        Q(5, 'I', 'reuse', 'Scenario', 'Chunk-level sync reused 57% with paragraph chunks and 36% with fixed windows. Why?', 'Boundaries.', 'Inserting a paragraph shifts every fixed window after it, so their hashes change; paragraph chunks keep identical text.', 'Chunking.', 'Random effect.', 'Ignoring boundaries.', 'Stable boundaries.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write an audit that counts stale and orphan rows given index keys (doc, pos) and expected keys.', 'Sets.', "def audit(index_keys, expected_keys, source_docs):\n    stale = sum(1 for d, _ in index_keys if d not in source_docs)\n    orphans = sum(1 for k in index_keys if k[0] in source_docs and k not in expected_keys)\n    return stale, orphans", 'Consistency.', 'Row counts only.', 'Mixing the two counts.', 'Key sets.', '#lab',
          output='naive upsert: stale 227, orphans 24'),
        Q(7, 'I', 'atomic', 'Configuration', 'How do you replace a document\'s chunks so readers never see a half-updated document?', 'Unit.', 'Delete and insert in one transaction, or write a new version and flip a per-document visible-version pointer.', 'Consistency.', 'Upsert one chunk at a time.', 'Readers seeing mixed versions.', 'Transaction or versioning.', '#concepts'),
        Q(8, 'I', 'order', 'Scenario', 'A delete event arrives before the matching update event. What happens without versioning?', 'Resurrection.', 'The late update re-inserts the deleted document. Store the source version and ignore events older than the stored one; treat deletes as versioned tombstones.', 'Events.', 'Nothing.', 'Trusting arrival order.', 'Version checks.', '#concepts'),
        Q(9, 'A', 'model', 'Scenario', 'Why can you not mix vectors from two embedding models in one index?', 'Spaces.', 'Each model defines its own vector space; distances between vectors from different models are meaningless.', 'Re-indexing.', 'Normalise them.', 'Partial re-embedding.', 'One model per index.', '#lab'),
        Q(10, 'A', 'rtbf', 'Scenario', 'A data subject request requires erasure. How do you prove the RAG system complies?', 'Evidence.', 'Delete by document id across vector, keyword and chunk stores, caches and evaluation sets; compact ANN tombstones on schedule; verify by searching for the id and a distinctive phrase; log the evidence.', 'Compliance.', 'Delete the source only.', 'Forgetting caches.', 'Verified deletion.', '#concepts'),
        Q(11, 'A', 'bluegreen', 'Architecture design', 'Write the runbook for moving to a new embedding model.', 'Steps.', 'Create v2; backfill from the chunk store; replay changes since backfill start; validate recall on a judged set; switch alias; monitor; keep v1 for rollback; delete v1 after the window.', 'Migration.', 'Rebuild in place.', 'Switching before catch-up.', 'Parallel index.', '#concepts'),
        Q(12, 'A', 'metrics', 'Conceptual', 'Which metrics would you put on an indexing dashboard?', 'Ops.', 'Embedding calls per run, reuse rate, sync lag, and audit counts (stale, orphans, wrong, missing).', 'Operations.', 'Row count only.', 'No audit.', 'Cost and consistency.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Corvane\'s indexing pipeline for 2 million documents with 1% daily change.', 'End to end.', 'Change feed with versions and checkpoints; set-difference reconciliation weekly; paragraph or section chunking; chunk-hash reuse; atomic per-document replace; deletes across all stores; nightly audit with alerts; blue-green for model changes; metrics for cost and lag.', 'Synthesis.', 'Nightly rebuild.', 'No deletes.', 'Change-driven and audited.', '#concepts'),
        Q(14, 'X', 'select', 'Technology selection', 'Managed knowledge base sync or your own pipeline?', 'Control.', 'Managed sync is quick and handles common sources, but check how it detects deletes, its sync frequency, chunking control and cost; build your own when you need versioned events, custom chunking or proof of deletion.', 'Decision.', 'Always managed.', 'Not checking delete handling.', 'Verify behaviour.', '#concepts'),
        Q(15, 'X', 'debug', 'Debugging', 'Audit shows 3,000 "wrong" rows (hash differs from source) and zero stale. What happened?', 'Drift.', 'Updates were missed: events lost, a failed batch not retried, or a chunker change without re-index. Check checkpoints and failed batches, re-sync affected documents, and version the chunker.', 'Operations.', 'Ignore small numbers.', 'Rebuild without finding the cause.', 'Find missed updates.', '#concepts'),
    ],
    'mistakes': [
        M('Never propagating deletes', 'Upsert feels complete.', 'Withdrawn content answers questions.', 'Set difference and delete events.', 'None.'),
        M('Upserting chunks by position only', 'Simple keys.', 'Orphan chunks.', 'Replace the document as a unit.', 'Fixed-size documents.'),
        M('Rebuilding everything nightly at scale', 'Simplest.', 'Cost tracks corpus size.', 'Hash-based incremental sync.', 'Small corpora.'),
        M('Fixed windows when content changes often', 'Easy chunker.', 'Low vector reuse.', 'Structure-based chunks.', 'Static content.'),
        M('Rebuilding in place for a model change', 'One index.', 'Partial results during build.', 'Blue-green with alias.', 'Downtime allowed.')],
    'decision': {'intro': 'Which sync design for which situation?', 'rows': [
        ('Small corpus, rare changes', 'Full rebuild', 'Simple and consistent.'),
        ('Large corpus, small daily change', 'Hash-based chunk-level sync', 'Cost follows change.'),
        ('Source offers a change feed', 'Event-driven with versions', 'Low lag, ordered.'),
        ('Embedding model change', 'Blue-green index and alias', 'No partial index.'),
        ('Erasure obligations', 'Delete everywhere and verify', 'Provable removal.')]},
    'assessment': {
        'quiz': [
            Z('Full', 'Embedding calls for 10 days of full rebuilds?', ['11,263', '915', '395', '1,100'], 'Every chunk, every day.'),
            Z('Chunk', 'Calls for chunk-level sync over 10 days?', ['395', '915', '11,263', '0'], 'Only changed chunks.'),
            Z('Stale', 'Stale chunks after 10 days of naive upsert?', ['227', '0', '24', '36'], 'Deletes never propagated.'),
            Z('Orphans', 'Orphan chunks after naive upsert?', ['24', '227', '0', '11'], 'Shrunk documents.'),
            Z('Reuse', 'Reuse with fixed windows?', ['36%', '57%', '100%', '0%'], 'Boundaries shift.'),
            Z('Switch', 'Coverage when the alias switched at 60% built?', ['61%', '100%', '0%', '40%'], 'Partial index.')],
        'assignment': '<p>Design the sync for a source you know: change detection, versioning, chunking, vector reuse, deletes and audits. Estimate daily embedding calls from change rates, and write the blue-green runbook for the next embedding model.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: change and delete handling 4, cost estimate 3, runbook 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Hash documents and chunks.', 'Replace a document\'s chunks as a unit.', 'Delete by set difference and events.', 'Stable chunk boundaries enable reuse.', 'Audit: stale, orphans, wrong, missing.', 'Model change: parallel index and alias.'],
        'terms': [('Content hash', 'Fingerprint of text.'), ('Stale chunk', 'From a deleted document.'), ('Orphan chunk', 'Beyond a document\'s current chunks.'), ('Sync lag', 'Change to searchable.'), ('Alias', 'A name pointing at an index version.')],
        'configs': [('strategy', 'incr.py sync', 'full, doc, chunk or naive upsert'), ('mode', 'incr.py chunks', 'paragraph or fixed windows'), ('edit/delete/add', 'incr.py evolve', 'Daily change rates'), ('built_share', 'incr.py blue_green', 'Share built before switching')],
        'practices': ['Versioned change events.', 'Atomic replace.', 'Nightly audit with alerts.', 'Proof of deletion.'],
        'talking': ['Cost should follow change.', 'Deletes are a feature.', 'Model upgrades are migrations.']},
    'references': [
        {'title': 'OpenSearch: index aliases', 'url': 'https://docs.opensearch.org/latest/im-plugin/index-alias/', 'version': 'current', 'note': 'Atomic alias switches.'},
        {'title': 'pgvector', 'url': 'https://github.com/pgvector/pgvector', 'version': 'current', 'note': 'Vectors in PostgreSQL tables with transactions.'},
        {'title': 'LangChain: indexing API and record manager', 'url': 'https://python.langchain.com/docs/how_to/indexing/', 'version': 'current', 'note': 'Hash-based incremental indexing and cleanup modes.'},
        {'title': 'Amazon Bedrock: sync data sources for knowledge bases', 'url': 'https://docs.aws.amazon.com/bedrock/latest/userguide/kb-data-source-sync-ingest.html', 'version': 'current', 'note': 'Incremental sync behaviour.'},
        {'title': 'GDPR Article 17: right to erasure', 'url': 'https://gdpr-info.eu/art-17-gdpr/', 'version': '2016/679', 'note': 'Erasure obligations.'}],
}
