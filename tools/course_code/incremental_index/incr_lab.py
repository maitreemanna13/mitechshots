"""Lab: compare daily sync strategies by embedding calls and audit the index against the source."""
import incr as I

src = I.source()
print(f'1. Source: {len(src)} documents, {sum(len(p) for p in src.values())} paragraphs; 10 days of change')
print('   each day: 5% of documents edited, 2% deleted, 3% added, 1% get a new first paragraph, 1% shrink')

print('\n2. Embedding calls over 10 daily syncs (paragraph chunks)')
print(f"   {'strategy':<14}{'initial':>8}{'10 days':>9}{'per day':>9}   audit after day 10")
for s in ('full', 'doc', 'chunk', 'naive upsert'):
    init, calls, a, _ = I.simulate(s)
    print(f"   {s:<14}{init:>8}{sum(calls):>9}{sum(calls) / len(calls):>9.0f}   "
          f"rows {a['rows']}, stale {a['stale']}, orphans {a['orphans']}, wrong {a['wrong']}, missing {a['missing']}")
print('   naive upsert never deletes: chunks of deleted documents stay searchable, shrunk documents keep extra chunks')

print('\n3. Chunk boundaries decide how much can be reused')
for mode in ('paragraph', 'fixed'):
    _, doc_calls, _, _ = I.simulate('doc', mode)
    _, chunk_calls, _, _ = I.simulate('chunk', mode)
    print(f'   {mode:<10} chunks: changed documents hold {sum(doc_calls):>4} chunks, {sum(chunk_calls):>4} re-embedded '
          f'({1 - sum(chunk_calls) / sum(doc_calls):.0%} reused)')
print('   one inserted paragraph shifts every fixed 60-word window after it; paragraph chunks keep their hashes')

print('\n4. Deletion check: is a deleted document really gone?')
_, _, _, final = I.simulate('chunk')
for s in ('chunk', 'naive upsert'):
    idx, emb, cur = I.Index(), I.Embedder(), I.source()
    I.sync(idx, cur, emb, 'full')
    for day in range(1, 11):
        cur = I.evolve(cur, day)
        I.sync(idx, cur, emb, s)
    gone = sorted(set(I.source()) - set(cur))
    left = [d for d in gone if idx.doc_chunks(d)]
    print(f'   {s:<13} {len(gone)} source documents deleted over 10 days, {len(left)} still have chunks in the index')

print('\n5. Model change: build a v2 index beside v1 and switch an alias')
for share, early in ((0.6, True), (0.6, False)):
    cover, calls = I.blue_green(final, share, early)
    label = 'switched at 60% built' if early else 'switched after backfill + catch-up'
    print(f'   {label:<36} v2 covers {cover:.0%} of chunks, {calls} v2 embedding calls')
print('   queries embedded with v2 can only search v2 vectors: never mix versions in one index')
