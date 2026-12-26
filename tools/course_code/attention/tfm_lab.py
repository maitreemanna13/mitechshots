"""Lab: tokens, attention and context windows. Run: python tfm_lab.py"""
import numpy as np

import tfm as T

print('1. Tokenizer: byte-level BPE trained on %d lines of data-engineering text' % len(T.corpus()))
vocab, rules = T.train_bpe(T.corpus(), merges=200)
print('   vocabulary: 256 bytes + %d merges = %d tokens' % (len(rules), len(vocab)))
sql = 'select region, sum(amount) from orders group by region;'
ids = T.encode(sql, rules)
print('   "%s"' % sql)
print('   -> %d tokens: %s' % (len(ids), ' | '.join(vocab[i].decode() for i in ids)))
print('   decodes back exactly:', T.decode(ids, vocab) == sql)

print('\n2. What costs tokens')
samples = [('SQL like the training text', sql),
           ('English with new words', 'the refunds ledger was reconciled twice.'),
           ('German sentence', 'Zahlungsausfall in der Tabelle Bestellungen.'),
           ('Hindi sentence (Devanagari)', '\u092d\u0941\u0917\u0924\u093e\u0928 \u0924\u093e\u0932\u093f\u0915\u093e '
                                           '\u092e\u0947\u0902 \u0924\u094d\u0930\u0941\u091f\u093f')]
for label, text in samples:
    n = len(T.encode(text, rules))
    print('   %-30s %3d characters %3d bytes %3d tokens  %.2f tokens per character'
          % (label, len(text), len(text.encode()), n, n / len(text)))
rows = [{'order_id': 1000 + i, 'region': ['north', 'south', 'east'][i % 3], 'amount': 25 + i * 3, 'status': 'active'}
        for i in range(20)]
j, c = len(T.encode(T.as_json(rows), rules)), len(T.encode(T.as_csv(rows), rules))
print('   20 rows as JSON: %d tokens; as CSV: %d tokens (CSV saves %.0f%%)' % (j, c, 100 * (1 - c / j)))

print('\n3. Attention by hand: "the job read orders then it failed"')
words, Q, K, V = T.toy_sentence()
_, W = T.attention(Q, K, V)
row = W[words.index('it')]
print('   where "it" looks:', ', '.join('%s %.2f' % (w, p) for w, p in zip(words, row)))
_, Wc = T.attention(Q, K, V, causal=True)
print('   with a causal mask, "read" can only see:', ', '.join('%s %.2f' % (w, p) for w, p in
                                                            zip(words, Wc[words.index('read')]) if p > 0))
print('   causal mask: weights above the diagonal are all zero:', bool(np.allclose(np.triu(Wc, 1), 0)))

print('\n4. Why divide by sqrt(d)')
for d in (4, 64, 512):
    raw, scaled = T.saturation(d)
    print('   d=%3d  largest weight without scaling %.3f, with scaling %.3f' % (d, raw, scaled))

print('\n5. Order: attention alone cannot see word order')
rng = np.random.default_rng(1)
X = rng.normal(size=(5, 8))
perm = [4, 2, 0, 1, 3]
out, _ = T.attention(X, X, X)
out_p, _ = T.attention(X[perm], X[perm], X[perm])
print('   shuffled input gives the same outputs, just shuffled:', bool(np.allclose(out[perm], out_p)))
P = T.positional(5, 8)
Xp = X + P
out2, _ = T.attention(Xp, Xp, Xp)
Xs = X[perm] + P
out2_p, _ = T.attention(Xs, Xs, Xs)
print('   after adding positional encodings:', bool(np.allclose(out2[perm], out2_p)))

print('\n6. Context window budget')
schemas = [('%s schema' % t, 'table %s (' % t + ', '.join('%s_%d string' % (t, i) for i in range(n)) + ')')
           for t, n in [('orders', 12), ('payments', 30), ('customers', 18), ('shipments', 40), ('events', 25)]]
for budget in (400, 800):
    kept, used = T.fit_budget(schemas, budget, lambda s: len(T.encode(s, rules)))
    print('   budget %d tokens: kept %s (%d tokens)' % (budget, kept, used))
print('   KV cache for an illustrative 32-layer model, 8 KV heads of 128 dims, 16-bit values:')
for tokens in (8_000, 128_000):
    print('     %7d tokens -> %.2f GB per request' % (tokens, T.kv_cache_bytes(32, 8, 128, tokens) / 1e9))
