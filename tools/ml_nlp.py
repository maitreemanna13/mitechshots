"""Guide: NLP & Transformers (Data Science & ML track, module 4 of the GenAI Engineering masterclass).

Every example runs when the page is generated (NumPy, scikit-learn and PyTorch on CPU, seeded and single-threaded) and its real output is shown.
No pretrained model is downloaded: every mechanism is implemented from scratch and, where PyTorch has a reference version, checked against it.
"""
from adv_common import *
import ml_kit as F

S = []
G = py_shared('mlnlp')

# ------------------------------------------------------------------------------------------------ 1
S.append(('nlp-preprocess', 'Text Preprocessing', [
 p('Classic NLP pipelines clean text heavily before counting words: lower-casing, removing punctuation and stop words, and reducing words to a stem. Modern '
   'transformers do almost none of this, because their tokenisers and training handle case, punctuation and word forms themselves. Knowing both matters: '
   'cleaning still helps keyword search, TF-IDF baselines and deduplication, and too much cleaning destroys information an LLM would use.'),
 py('''
import re, unicodedata

STOP = {"the", "a", "an", "is", "are", "was", "to", "of", "and", "in", "on", "for", "it", "this", "my"}

def normalise(text):
    text = unicodedata.normalize("NFKC", text)          # unify look-alike characters (full-width letters, ligatures)
    return text.lower()

def tokens(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", normalise(text))

def crude_stem(word):
    for suffix in ("ingly", "ing", "edly", "ed", "ies", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word

text = "The pipelines FAILED twice; retrying the ﬁle loads is failing again!"
toks = tokens(text)
print("tokens:  ", toks)
print("no stops:", [t for t in toks if t not in STOP])
print("stemmed: ", [crude_stem(t) for t in toks if t not in STOP])
'''),
 table(['Step', 'Helps', 'Hurts when'], [
  ['Lower-casing', 'Counting-based models, search', 'Case carries meaning (US vs us, product names)'],
  ['Stop-word removal', 'TF-IDF, topic models', 'Negation matters ("not working") or for any transformer'],
  ['Stemming / lemmatisation', 'Small data, keyword recall', 'Crude stems merge different words; transformers do not need it'],
  ['Unicode normalisation (NFKC)', 'Almost always; deduplication, matching', 'Rarely'],
  ['PII masking', 'Privacy before indexing or logging', 'You mask what the task needs; keep a reversible token map if required'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('nlp-tfidf', 'Bag of Words and TF-IDF', [
 p('<strong>Bag of words</strong> represents a document by word counts, ignoring order. <strong>TF-IDF</strong> weights each count by how rare the word is across '
   'documents (inverse document frequency), so words such as "the" or "data" that appear everywhere count for little. It is still the backbone of keyword search '
   '(BM25 is its refined cousin) and a strong, cheap baseline for text classification.'),
 py('''
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

docs = ["spark job failed with out of memory error on the executor",
        "executor lost: container killed by yarn for exceeding memory limits",
        "invoice total does not match the purchase order amount",
        "refund the duplicate charge on my invoice"]
vec = TfidfVectorizer(stop_words="english")
M = vec.fit_transform(docs)
terms = vec.get_feature_names_out()
for i, row in enumerate(M.toarray()):
    top = sorted(zip(row, terms), reverse=True)[:3]
    print(f"doc {i} top terms:", [t for _, t in top])
query = vec.transform(["memory error in spark executor"])
print("query similarity to each doc:", cosine_similarity(query, M).round(2).tolist()[0])
''', ns=G),
 h3('A TF-IDF ticket classifier'),
 py('''
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

train = [
    ("job failed with out of memory", "pipeline"), ("dag run stuck in queued state", "pipeline"),
    ("spark stage retried many times", "pipeline"), ("airflow task timed out overnight", "pipeline"),
    ("kafka consumer lag keeps growing", "pipeline"), ("table load is missing yesterday's partition", "pipeline"),
    ("charged twice for one order", "billing"), ("invoice amount is wrong", "billing"),
    ("refund not received after cancellation", "billing"), ("update the card on my account", "billing"),
    ("discount code not applied at checkout", "billing"), ("vat missing on the invoice", "billing"),
    ("cannot log in after password reset", "access"), ("need read access to the sales schema", "access"),
    ("sso login loops back to the start", "access"), ("api token expired for the service account", "access"),
    ("add me to the analysts group", "access"), ("two factor code never arrives", "access"),
]
texts, labels = zip(*train)
clf = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=1000, C=10))
clf.fit(texts, labels)
for t in ["executor ran out of memory again", "please refund the duplicate payment", "my login token expired"]:
    print(f"{t!r:<42} -> {clf.predict([t])[0]}")
''', ns=G),
 note('Bag-of-words cannot see order ("not good" vs "good, not") or meaning beyond shared words ("refund" and "money back" share nothing). Embeddings fix the second; '
      'attention fixes the first.'),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('nlp-embeddings', 'Word Embeddings: from Counts to Word2Vec to Contextual Vectors', [
 p('The distributional idea: words that appear in similar contexts have similar meanings. <strong>Word2Vec</strong> (2013) learns a dense vector per word by '
   'predicting nearby words. A closely related classic method factorises a matrix of word co-occurrence statistics (PPMI) with SVD; it is shown here because '
   'it is deterministic and needs no training loop.'),
 py('''
import numpy as np
from collections import Counter

corpus = """the cat sat on the mat . the dog sat on the rug . a cat chased a mouse . a dog chased a cat .
the kitten sat on the mat . the puppy sat on the rug . the dog barked at the mailman . the cat purred on the sofa .
spark reads parquet files . spark writes delta tables . flink reads kafka topics . flink writes parquet files .
kafka stores events in topics . spark processes events in batches . flink processes events in streams .""".split()
vocab = sorted(set(corpus)); idx = {w: i for i, w in enumerate(vocab)}
C = np.zeros((len(vocab), len(vocab)))
for i, w in enumerate(corpus):                       # co-occurrence within a window of 2
    for j in range(max(0, i - 2), min(len(corpus), i + 3)):
        if i != j:
            C[idx[w], idx[corpus[j]]] += 1
total = C.sum(); pw = C.sum(1, keepdims=True) / total; pc = C.sum(0, keepdims=True) / total
with np.errstate(divide="ignore"):
    ppmi = np.maximum(np.log((C / total) / (pw @ pc)), 0)     # positive pointwise mutual information
U, Sv, _ = np.linalg.svd(ppmi)
E = U[:, :8] * Sv[:8]                                # 8-dimensional word vectors
E = E / np.linalg.norm(E, axis=1, keepdims=True)

def neighbours(word, k=3):
    sims = E @ E[idx[word]]
    return [vocab[i] for i in np.argsort(-sims) if vocab[i] != word][:k]

for w in ("cat", "spark", "parquet"):
    print(f"{w:<8} nearest: {neighbours(w)}")
''', ns=G),
 p('With a corpus this small, neighbours reflect topic more than meaning: "cat" sits near "mouse" and "chased" rather than "dog", and "spark" near "parquet" '
   'and "tables" rather than "flink". Embeddings trained on billions of words separate the two: words that can replace each other in a sentence end up close.'),
 table(['Generation', 'One vector per', 'Example', 'Limitation'], [
  ['Count-based', 'Word', 'TF-IDF, PPMI + SVD, LSA', 'Sparse or shallow; no context'],
  ['Static embeddings', 'Word', 'Word2Vec, GloVe, fastText', '"bank" has one vector for river bank and savings bank'],
  ['Contextual embeddings', 'Token in its sentence', 'ELMo, BERT, every transformer layer', 'Needs a model run for every text'],
  ['Sentence embeddings', 'Whole text', 'Sentence-transformer and API embedding models', 'Trained for similarity; the basis of vector search and RAG'],
 ]),
 p('In a transformer, each token starts from a static embedding (a row of the embedding matrix) and every attention layer mixes in information from the rest of the '
   'sentence. After a few layers, "bank" in "river bank" and in "bank transfer" have different vectors. Embedding models for search pool those contextual vectors '
   'into one vector per text and are fine-tuned so that related texts land close together.'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('nlp-tokenisers', 'Tokenisation: BPE, WordPiece and SentencePiece', [
 p('LLMs do not read words or characters but <strong>subword tokens</strong>. A word-level vocabulary cannot cover every name, typo and language; characters make '
   'sequences very long. Subwords sit in between: common words are one token, rare words split into known pieces, and nothing is ever out of vocabulary.'),
 h3('Byte-pair encoding from scratch'),
 p('BPE starts from characters and repeatedly merges the most frequent adjacent pair into a new token. The list of merges <em>is</em> the tokeniser.'),
 py('''
from collections import Counter

def train_bpe(words, num_merges):
    vocab = Counter({tuple(w) + ("</w>",): c for w, c in Counter(words).items()})   # </w> marks the end of a word
    merges = []
    for _ in range(num_merges):
        pairs = Counter()
        for symbols, count in vocab.items():
            for a, b in zip(symbols, symbols[1:]):
                pairs[(a, b)] += count
        if not pairs:
            break
        best = max(pairs, key=lambda p: (pairs[p], p))      # most frequent pair (ties broken alphabetically)
        merges.append(best)
        new_vocab = Counter()
        for symbols, count in vocab.items():
            out, i = [], 0
            while i < len(symbols):
                if i < len(symbols) - 1 and (symbols[i], symbols[i + 1]) == best:
                    out.append(symbols[i] + symbols[i + 1]); i += 2
                else:
                    out.append(symbols[i]); i += 1
            new_vocab[tuple(out)] += count
        vocab = new_vocab
    return merges

def encode(word, merges):
    symbols = list(word) + ["</w>"]
    for a, b in merges:                                   # apply merges in the order they were learned
        i = 0
        while i < len(symbols) - 1:
            if symbols[i] == a and symbols[i + 1] == b:
                symbols[i:i + 2] = [a + b]
            else:
                i += 1
    return symbols

text = ("low lower lowest newer newest wider widest " * 3 + "low low newest newest newest").split()
merges = train_bpe(text, 12)
print("first merges:", ["".join(m) for m in merges[:6]])
for w in ("lowest", "newer", "slowest", "widen"):
    print(f"{w:<8} -> {encode(w, merges)}")
''', ns=G),
 p('"slowest" and "widen" never appeared in training, yet they encode into known pieces. Production tokenisers work on bytes instead of characters (so any text, '
   'emoji or binary-looking string is representable) and learn 30,000 to 200,000 merges from huge corpora.'),
 table(['Tokeniser', 'How it chooses pieces', 'Used by'], [
  ['BPE (byte-level)', 'Merges the most frequent pair', 'GPT family, Llama 3 and many recent models'],
  ['WordPiece', 'Merges the pair that most increases the training data likelihood; marks word continuations with ##', 'BERT'],
  ['Unigram (SentencePiece)', 'Starts big and prunes pieces that least reduce likelihood; treats spaces as a symbol (▁)', 'T5, many multilingual models'],
  ['SentencePiece', 'A library, not an algorithm: BPE or Unigram on raw text without pre-splitting on spaces', 'Languages without spaces; T5, Gemma'],
 ]),
 note('Tokens per word differ by language, domain and tokeniser: code, numbers and non-English text often need more tokens per word than English prose. Since '
      'cost, context limits and latency are all counted in tokens, measure with the provider\'s own token counter rather than assuming a ratio.'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('nlp-seq2seq', 'Sequence-to-Sequence Models and Why Attention Was Needed', [
 p('Translation and summarisation map one sequence to another of a different length. The first neural approach (2014) used an <strong>encoder</strong> RNN to read the '
   'input into one fixed-size vector and a <strong>decoder</strong> RNN to generate the output from it. Squeezing a whole paragraph into one vector was the bottleneck: '
   'quality dropped sharply on long inputs.'),
 p('<strong>Attention</strong> (2015) let the decoder look back at <em>every</em> encoder state at each step and take a weighted average of the relevant ones. The '
   'transformer (2017, "Attention Is All You Need") then dropped recurrence altogether: every layer is attention plus a small feed-forward network, so all positions '
   'are processed in parallel on GPUs and any two positions are one step apart.'),
 table(['', 'RNN encoder-decoder', 'Transformer'], [
  ['Path between distant tokens', 'Grows with distance', 'One attention step'],
  ['Training parallelism', 'Sequential over time steps', 'All positions at once'],
  ['Cost in sequence length n', 'Linear', 'Quadratic in attention (n² scores per layer)'],
  ['Long-range quality', 'Degrades', 'Strong, up to the context window'],
 ]),
 p('Training uses <strong>teacher forcing</strong>: the decoder receives the true previous tokens rather than its own guesses, so every position can be trained in '
   'parallel. At inference it must use its own outputs, one token at a time; the mismatch is called exposure bias.'),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('nlp-attention', 'Self-Attention: Queries, Keys and Values', [
 p('Each token produces three vectors from its embedding with learned matrices: a <strong>query</strong> (what am I looking for?), a <strong>key</strong> (what do I '
   'contain?) and a <strong>value</strong> (what do I pass on?). A token\'s output is the average of all values, weighted by how well its query matches each key:'),
 p('<code>Attention(Q, K, V) = softmax(Q Kᵀ / √d_k) V</code>'),
 h3('Scaled dot-product attention with numbers'),
 py('''
import numpy as np
np.set_printoptions(precision=3, suppress=True)

tokens = ["the", "cat", "sat"]
X = np.array([[1.0, 0.0, 1.0, 0.0],      # toy 4-dimensional embeddings
              [0.0, 2.0, 0.0, 2.0],
              [1.0, 1.0, 1.0, 1.0]])
rng = np.random.default_rng(0)
Wq, Wk, Wv = (rng.normal(0, 0.5, (4, 4)) for _ in range(3))
Q, K, V = X @ Wq, X @ Wk, X @ Wv

def softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)

d_k = Q.shape[-1]
scores = Q @ K.T / np.sqrt(d_k)                     # (3, 3): every token scored against every token
weights = softmax(scores)                           # each row sums to 1
out = weights @ V
print("attention weights (row = query token, column = key token):")
for t, row in zip(tokens, weights):
    print(f"  {t:<4}", row)
print("output shape:", out.shape, "- one new vector per token")

mask = np.triu(np.ones((3, 3), dtype=bool), k=1)    # causal mask: no looking at later tokens
causal = softmax(np.where(mask, -np.inf, scores))
print("causal (GPT-style) weights:")
for t, row in zip(tokens, causal):
    print(f"  {t:<4}", row)
''', ns=G),
 h3('Why divide by √d_k?'),
 py('''
import numpy as np
rng = np.random.default_rng(1)
for d in (4, 64, 1024):
    q, k = rng.normal(size=(10_000, d)), rng.normal(size=(10_000, d))
    dots = (q * k).sum(axis=1)
    print(f"d={d:>4}: std of q.k = {dots.std():6.2f}   after dividing by sqrt(d): {(dots / np.sqrt(d)).std():.2f}")
'''),
 p('Dot products of random vectors grow with the square root of the dimension. Without scaling, large scores push softmax into a near one-hot output whose '
   'gradients are almost zero, and training stalls. Dividing by √d_k keeps the scores at unit scale for any head size.'),
 F.attention_figure(G),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('nlp-multihead', 'Multi-Head Attention in PyTorch, Checked Against nn.MultiheadAttention', [
 p('One attention pattern cannot track everything at once (syntax, coreference, position). <strong>Multi-head attention</strong> splits the model dimension into h '
   'heads, runs attention in each with its own projections, concatenates the results and mixes them with an output projection. Below is a from-scratch '
   'implementation; loading PyTorch\'s reference layer\'s weights into it gives identical outputs.'),
 py('''
import torch
from torch import nn
torch.manual_seed(0); torch.set_num_threads(1)

class MultiHeadSelfAttention(nn.Module):
    def __init__(self, d_model, n_heads):
        super().__init__()
        assert d_model % n_heads == 0
        self.h, self.d_head = n_heads, d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)       # Q, K and V projections in one matrix
        self.proj = nn.Linear(d_model, d_model)

    def forward(self, x, causal=False):
        B, T, D = x.shape
        q, k, v = self.qkv(x).split(D, dim=-1)
        # (B, T, D) -> (B, heads, T, d_head)
        q, k, v = (t.view(B, T, self.h, self.d_head).transpose(1, 2) for t in (q, k, v))
        scores = q @ k.transpose(-2, -1) / self.d_head ** 0.5            # (B, heads, T, T)
        if causal:
            scores = scores.masked_fill(torch.ones(T, T, dtype=torch.bool).triu(1), float("-inf"))
        out = scores.softmax(dim=-1) @ v                                 # (B, heads, T, d_head)
        return self.proj(out.transpose(1, 2).reshape(B, T, D))

d_model, heads = 32, 4
mine = MultiHeadSelfAttention(d_model, heads)
ref = nn.MultiheadAttention(d_model, heads, batch_first=True)
with torch.no_grad():                                     # copy the reference weights into our layer
    mine.qkv.weight.copy_(ref.in_proj_weight); mine.qkv.bias.copy_(ref.in_proj_bias)
    mine.proj.weight.copy_(ref.out_proj.weight); mine.proj.bias.copy_(ref.out_proj.bias)

x = torch.randn(2, 5, d_model)
causal_mask = torch.ones(5, 5, dtype=torch.bool).triu(1)
with torch.no_grad():
    ours = mine(x, causal=True)
    theirs, _ = ref(x, x, x, attn_mask=causal_mask, need_weights=False)
print("output shape:", tuple(ours.shape))
print("matches nn.MultiheadAttention:", torch.allclose(ours, theirs, atol=1e-6))
print("parameters:", sum(p.numel() for p in mine.parameters()), "= 4 x (32 x 32 + 32)")
''', ns=G),
 note('In practice call <code>torch.nn.functional.scaled_dot_product_attention</code>, which dispatches to fused kernels such as FlashAttention that never store the '
      'full T×T score matrix in GPU memory. The maths is the same.'),
 table(['Variant', 'Idea', 'Why'], [
  ['Multi-head (MHA)', 'Separate K and V per head', 'The original design'],
  ['Multi-query (MQA)', 'All heads share one K and V', 'Much smaller KV cache, faster decoding'],
  ['Grouped-query (GQA)', 'Groups of heads share K and V', 'Most of MQA\'s savings with MHA-like quality; common in recent open models'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('nlp-positions', 'Positional Encoding and RoPE', [
 p('Attention itself ignores order: shuffle the tokens and each token gets the same output, just shuffled. Position has to be injected. The original transformer '
   'added fixed <strong>sinusoidal</strong> vectors to the embeddings; BERT and GPT-2 learned one vector per position; most current LLMs use <strong>rotary position '
   'embeddings (RoPE)</strong>, which rotate queries and keys by an angle proportional to their position.'),
 py('''
import numpy as np

def sinusoidal(n_pos, d):
    pos = np.arange(n_pos)[:, None]
    i = np.arange(0, d, 2)[None, :]
    angles = pos / (10000 ** (i / d))
    pe = np.zeros((n_pos, d))
    pe[:, 0::2], pe[:, 1::2] = np.sin(angles), np.cos(angles)
    return pe

pe = sinusoidal(50, 16)
print("position 0:", pe[0, :6].round(3))
print("position 1:", pe[1, :6].round(3))
''', ns=G),
 F.positional_figure(G),
 h3('RoPE: attention scores depend on relative position'),
 p('RoPE rotates each pair of dimensions of q and k by an angle of position × frequency. The dot product of two rotated vectors depends only on the <em>difference</em> '
   'of their positions, so the model sees relative distance directly. The check below scores the same query and key at positions (3, 5) and (100, 102).'),
 py('''
def rope(x, pos, base=10000.0):
    d = x.shape[-1]
    freqs = base ** (-np.arange(0, d, 2) / d)
    theta = pos * freqs
    x1, x2 = x[0::2], x[1::2]
    out = np.empty_like(x)
    out[0::2] = x1 * np.cos(theta) - x2 * np.sin(theta)       # rotate each (x1, x2) pair
    out[1::2] = x1 * np.sin(theta) + x2 * np.cos(theta)
    return out

rng = np.random.default_rng(0)
q, k = rng.normal(size=16), rng.normal(size=16)
for qp, kp in [(3, 5), (100, 102), (7, 20)]:
    print(f"q at {qp:>3}, k at {kp:>3} (offset {kp - qp:>2}): score {rope(q, qp) @ rope(k, kp):+.4f}")
print("norm unchanged by rotation:", np.isclose(np.linalg.norm(rope(q, 37)), np.linalg.norm(q)))
''', ns=G),
 p('The first two scores are identical because the offset is the same. Because RoPE encodes relative position, context windows can be extended beyond the training '
   'length with techniques that rescale the rotation frequencies (position interpolation, NTK-aware scaling, YaRN), usually with a short fine-tune.'),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('nlp-block', 'The Transformer Block: Feed-Forward, Residuals and Normalisation', [
 p('A transformer is a stack of identical blocks. Each block has two sub-layers, attention (tokens exchange information) and a feed-forward network (each token '
   'processed on its own, usually 4× wider), each wrapped in a residual connection and layer normalisation. Modern models normalise <em>before</em> each sub-layer '
   '(pre-norm), which trains more stably at depth.'),
 py('''
class Block(nn.Module):
    def __init__(self, d_model, n_heads, ff_mult=4, dropout=0.0):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d_model), nn.LayerNorm(d_model)
        self.attn = MultiHeadSelfAttention(d_model, n_heads)
        self.ff = nn.Sequential(nn.Linear(d_model, ff_mult * d_model), nn.GELU(), nn.Linear(ff_mult * d_model, d_model))
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        x = x + self.drop(self.attn(self.ln1(x), causal=True))   # residual around attention
        x = x + self.drop(self.ff(self.ln2(x)))                   # residual around the feed-forward network
        return x

block = Block(768, 12)
per_block = sum(p.numel() for p in block.parameters())
print(f"one GPT-2-small block (d=768, 12 heads): {per_block:,} parameters")
vocab, ctx, layers = 50257, 1024, 12
total = vocab * 768 + ctx * 768 + layers * per_block + 2 * 768   # token + position embeddings, blocks, final LayerNorm
print(f"GPT-2 small total (output layer tied to the token embedding): {total:,}")
''', ns=G),
 p('That total, 124,439,808, is the published size of GPT-2 small. Two thirds of each block\'s parameters sit in the feed-forward network, which is where much of a '
   'model\'s factual knowledge is thought to be stored and the part that Mixture-of-Experts models multiply.'),
 table(['Component', 'Role'], [
  ['Residual connection', 'x + f(x): gives gradients a direct path through depth; each layer learns a correction'],
  ['LayerNorm or RMSNorm', 'Keeps activations at a stable scale; RMSNorm (no mean subtraction) is cheaper and common in recent LLMs'],
  ['Feed-forward network', 'Per-token MLP (GELU or SwiGLU), about two thirds of the parameters'],
  ['Final projection', 'Maps the last hidden state to a logit for every vocabulary token, often sharing weights with the input embedding'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('nlp-architectures', 'Encoder-Only, Decoder-Only and Encoder-Decoder: BERT, GPT and T5', [
 table(['Architecture', 'Attention', 'Pre-training objective', 'Examples', 'Best at'], [
  ['Encoder-only', 'Bidirectional: every token sees every other', 'Masked language modelling: predict hidden tokens', 'BERT, RoBERTa, DeBERTa', 'Classification, NER, embeddings, reranking'],
  ['Decoder-only', 'Causal: each token sees only earlier tokens', 'Next-token prediction', 'GPT family, Llama, Claude, Gemini, Mistral', 'Generation, chat, reasoning, code'],
  ['Encoder-decoder', 'Bidirectional encoder; causal decoder with cross-attention to it', 'Span corruption: reconstruct removed spans', 'T5, BART', 'Translation, summarisation, structured rewriting'],
 ]),
 h3('What each objective asks the model to do'),
 py('''
import random
random.seed(3)
sentence = "the pipeline failed because the executor ran out of memory".split()

# BERT: mask ~15% of tokens (of those: 80% [MASK], 10% random token, 10% unchanged) and predict the originals
chosen = sorted(random.sample(range(len(sentence)), 2))
bert_in = [("[MASK]" if i in chosen else w) for i, w in enumerate(sentence)]
print("BERT input :", " ".join(bert_in), "  -> predict", [sentence[i] for i in chosen])

# GPT: every position predicts the next token; input and target are the same text shifted by one
print("GPT input  :", sentence[:-1][:5], "...")
print("GPT target :", sentence[1:][:5], "...")

# T5: replace spans with sentinel tokens; the decoder outputs the missing spans
print("T5 input   : the pipeline <X> the executor ran out <Y>")
print("T5 target  : <X> failed because <Y> of memory <Z>")
'''),
 p('Decoder-only models won for general-purpose LLMs: one objective scales simply with data, every position contributes a training signal, and generation is the '
   'natural interface. Encoder models remain the efficient choice for embeddings, classification and the cross-encoder rerankers used in RAG.'),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('nlp-moe', 'Mixture of Experts', [
 p('A <strong>Mixture-of-Experts</strong> (MoE) layer replaces the single feed-forward network with many expert networks and a small <strong>router</strong> that sends '
   'each token to the top k of them (often 2). The model stores the parameters of every expert but computes with only k per token, so total capacity grows '
   'without the same growth in compute.'),
 py('''
torch.manual_seed(0)

class MoE(nn.Module):
    def __init__(self, d_model, n_experts=8, top_k=2, d_ff=64):
        super().__init__()
        self.router = nn.Linear(d_model, n_experts, bias=False)
        self.experts = nn.ModuleList(nn.Sequential(nn.Linear(d_model, d_ff), nn.GELU(), nn.Linear(d_ff, d_model)) for _ in range(n_experts))
        self.top_k = top_k

    def forward(self, x):                                   # x: (tokens, d_model)
        probs = self.router(x).softmax(dim=-1)
        weights, chosen = probs.topk(self.top_k, dim=-1)    # each token picks its k best experts
        weights = weights / weights.sum(dim=-1, keepdim=True)
        out = torch.zeros_like(x)
        for e, expert in enumerate(self.experts):
            rows, slot = torch.nonzero(chosen == e, as_tuple=True)
            if len(rows):
                out[rows] += weights[rows, slot, None] * expert(x[rows])
        # load-balancing auxiliary loss: penalise routing that overuses some experts
        load = torch.bincount(chosen.flatten(), minlength=len(self.experts)).float() / chosen.numel()
        aux = len(self.experts) * (load * probs.mean(dim=0)).sum()
        return out, load, aux

moe = MoE(d_model=32)
out, load, aux = moe(torch.randn(256, 32))
expert_params = sum(p.numel() for p in moe.experts[0].parameters())
print("share of token slots per expert:", [round(v, 3) for v in load.tolist()])
print(f"load-balancing loss {aux.item():.3f} (1.0 = perfectly even)")
print(f"parameters stored in experts: {8 * expert_params:,}; used per token (top-2): {2 * expert_params:,}")
''', ns=G),
 table(['Benefit', 'Cost'], [
  ['More parameters (knowledge) for the same compute per token', 'All experts must fit in memory: serving needs as much GPU memory as a dense model of the total size'],
  ['Faster training to a given quality', 'Routing imbalance; an auxiliary loss or capacity limits are needed'],
  ['Experts can specialise', 'Communication between GPUs when experts are spread across them'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('nlp-context', 'Context Windows, the KV Cache and Inference Cost', [
 p('An LLM generates one token at a time. Recomputing keys and values for the whole prefix at every step would be wasteful, so they are stored in the '
   '<strong>KV cache</strong>. Its size grows linearly with the sequence length and the batch, and for long contexts it, not the weights, often limits how many '
   'requests a GPU can serve.'),
 py('''
def kv_cache_bytes(tokens, layers, kv_heads, head_dim, bytes_per_value=2, batch=1):
    return 2 * layers * kv_heads * head_dim * bytes_per_value * tokens * batch      # 2 = keys and values

# a configuration like Llama 3 8B: 32 layers, 8 key/value heads (grouped-query attention), head size 128, bf16
per_token = kv_cache_bytes(1, 32, 8, 128)
print(f"per token: {per_token / 1024:.0f} KiB")
for tokens in (4_096, 32_768, 131_072):
    print(f"{tokens:>7,} tokens: {kv_cache_bytes(tokens, 32, 8, 128) / 2**30:5.1f} GiB per sequence"
          f"   (with 32 separate KV heads instead of 8: {kv_cache_bytes(tokens, 32, 32, 128) / 2**30:5.1f} GiB)")
'''),
 table(['Phase', 'What happens', 'Bound by', 'Metric'], [
  ['Prefill', 'The whole prompt is processed in parallel; the KV cache is filled', 'Compute', 'Time to first token'],
  ['Decode', 'One token per step, reading all weights and the KV cache each time', 'Memory bandwidth', 'Time per output token'],
 ]),
 note('This is why output tokens cost more than input tokens, why long prompts raise time to first token, and why serving engines batch many sequences together, '
      'page the KV cache (vLLM\'s PagedAttention) and cache shared prompt prefixes. The LLMOps module covers serving in depth.'),
]))

# ------------------------------------------------------------------------------------------------ 13
S.append(('nlp-tiny-gpt', 'Train a Tiny GPT from Scratch', [
 p('Everything above, assembled into a character-level GPT and trained on a short text for a few hundred steps on a CPU. It is tiny (two blocks, 64-dimensional), '
   'but it is the same architecture as large models: token and position embeddings, pre-norm blocks with causal multi-head attention, a final projection to the '
   'vocabulary, cross-entropy on the next character.'),
 py('''
torch.manual_seed(0); torch.set_num_threads(1)
text = ("data pipelines move data from sources to tables. a pipeline reads files, cleans rows and writes tables. "
        "when a pipeline fails, the engineer reads the logs, finds the error and reruns the job. "
        "when a job is slow, the engineer checks the partitions, the joins and the cluster size. "
        "good pipelines are tested, monitored and documented. tables are partitioned by date and loaded every day. "
        "a stream reads events from a topic and writes them to a table every minute. "
        "when a stream lags, the engineer adds consumers or raises the batch size. "
        "the warehouse stores facts and dimensions. analysts query the tables and build reports. ") * 2
chars = sorted(set(text)); stoi = {c: i for i, c in enumerate(chars)}
data = torch.tensor([stoi[c] for c in text])
block_size, batch = 48, 32

class TinyGPT(nn.Module):
    def __init__(self, vocab, d_model=64, n_heads=4, n_layers=2):
        super().__init__()
        self.tok = nn.Embedding(vocab, d_model)
        self.pos = nn.Embedding(block_size, d_model)
        self.blocks = nn.Sequential(*[Block(d_model, n_heads) for _ in range(n_layers)])
        self.ln = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab, bias=False)
        self.head.weight = self.tok.weight                        # weight tying, as in GPT-2
        for m in self.modules():                                  # GPT-2 initialisation: small normal weights
            if isinstance(m, (nn.Linear, nn.Embedding)):
                nn.init.normal_(m.weight, std=0.02)

    def forward(self, idx):
        x = self.tok(idx) + self.pos(torch.arange(idx.shape[1]))
        return self.head(self.ln(self.blocks(x)))

def get_batch():
    starts = torch.randint(0, len(data) - block_size - 1, (batch,))
    x = torch.stack([data[s:s + block_size] for s in starts])
    return x, torch.stack([data[s + 1:s + block_size + 1] for s in starts])   # targets: shifted by one

model = TinyGPT(len(chars))
opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
print(f"vocabulary {len(chars)} characters, {sum(p.numel() for p in model.parameters()):,} parameters")
losses = []
for step in range(1, 501):
    xb, yb = get_batch()
    loss = nn.functional.cross_entropy(model(xb).view(-1, len(chars)), yb.view(-1))
    opt.zero_grad(); loss.backward(); opt.step()
    losses.append(loss.item())
    if step in (1, 100, 250, 500):
        print(f"step {step:>3}: loss {loss.item():.3f}  perplexity {torch.exp(loss).item():6.2f}")
print(f"a uniform guess over {len(chars)} characters has loss ln({len(chars)}) = {torch.log(torch.tensor(float(len(chars)))).item():.3f}")
''', ns=G),
 F.gpt_loss_figure(G),
 h3('Generating text: autoregressive decoding'),
 py('''
@torch.no_grad()
def generate(prompt, n=60, temperature=1.0, top_k=None):
    model.eval()
    idx = torch.tensor([[stoi[c] for c in prompt]])
    for _ in range(n):
        logits = model(idx[:, -block_size:])[0, -1] / max(temperature, 1e-6)
        if top_k:
            cutoff = logits.topk(top_k).values[-1]
            logits = logits.masked_fill(logits < cutoff, float("-inf"))
        nxt = logits.argmax() if temperature == 0 else torch.multinomial(logits.softmax(-1), 1)[0]
        idx = torch.cat([idx, nxt.view(1, 1)], dim=1)               # append and feed back in
    return "".join(chars[i] for i in idx[0].tolist())

torch.manual_seed(1)
print("greedy:      ", repr(generate("when a pipe", temperature=0)))
print("T=0.8, k=5:  ", repr(generate("when a pipe", temperature=0.8, top_k=5)))
print("T=1.5:       ", repr(generate("when a pipe", temperature=1.5)))
''', ns=G),
 p('The model has memorised much of its tiny training text, which is expected with this little data. Greedy decoding repeats the most likely continuation; a high '
   'temperature produces more varied and less coherent text. The same loop, with a KV cache and a far larger model, is how every LLM answers.'),
]))

# ------------------------------------------------------------------------------------------------ 14
S.append(('nlp-decoding', 'Decoding Strategies: Greedy, Temperature, Top-k and Top-p', [
 py('''
import numpy as np
vocab = np.array(["the", "a", "pipeline", "job", "table", "banana"])
logits = np.array([3.0, 2.5, 2.2, 1.5, 0.5, -2.0])

def probs(l, temperature=1.0):
    z = l / temperature
    e = np.exp(z - z.max())
    return e / e.sum()

def top_p_set(p_sorted, p):
    return int(np.searchsorted(np.cumsum(p_sorted), p) + 1)         # smallest set whose mass reaches p

pr = probs(logits)
order = np.argsort(-pr)
print("probabilities:", {str(vocab[i]): round(float(pr[i]), 3) for i in order})
print("greedy picks:", vocab[order[0]])
print("top-k=3 keeps:", [str(v) for v in vocab[order[:3]]])
k = top_p_set(pr[order], 0.9)
print(f"top-p=0.9 keeps {k} tokens:", [str(v) for v in vocab[order[:k]]])
for t in (0.3, 1.0, 2.0):
    print(f"T={t}: p(banana) = {probs(logits, t)[-1]:.4f}")
'''),
 table(['Setting', 'Effect', 'Use for'], [
  ['Temperature 0 (greedy)', 'Always the most likely token; near-deterministic', 'Extraction, classification, code edits, tests'],
  ['Temperature 0.7–1.0', 'Balanced variety', 'Chat, drafting'],
  ['Top-k', 'Sample only from the k most likely tokens', 'Cutting the absurd tail'],
  ['Top-p (nucleus)', 'Sample from the smallest set covering probability p', 'Adapts to how confident the model is'],
  ['Beam search', 'Keep the n best partial sequences', 'Translation and short outputs; rarely used for chat'],
 ]),
 note('Low temperature reduces randomness, not error: a confidently wrong answer stays wrong at temperature 0. Providers differ in which of these parameters they '
      'expose and in their defaults, so check the API reference of the model you use.'),
]))

# ------------------------------------------------------------------------------------------------ 15
S.append(('nlp-interview', 'Interview Questions', [
 *F.qas([
  ('Explain self-attention to a non-specialist, then precisely.',
   'Each word looks at every other word and decides how much each matters for understanding it. Precisely: each token is projected to a query, key and value; '
   'its output is the softmax of its query\'s scaled dot products with all keys, used as weights on the values.'),
  ('Why scale attention scores by √d_k?',
   'Dot products of d-dimensional random vectors have a standard deviation that grows as √d. Unscaled, softmax saturates into near one-hot weights with vanishing '
   'gradients. Dividing by √d_k keeps scores at unit scale.'),
  ('What does the causal mask do and which models use it?',
   'It sets scores for later positions to −∞ before softmax, so each token attends only to itself and earlier tokens. Decoder-only models (GPT-style) and the decoder '
   'of encoder-decoder models use it; it makes training on next-token prediction possible in parallel.'),
  ('Why do transformers need positional information, and how does RoPE provide it?',
   'Attention is permutation-invariant, so without positions word order is lost. RoPE rotates query and key dimension pairs by position-dependent angles, so their '
   'dot product depends only on the relative offset; it also allows extending context by rescaling frequencies.'),
  ('BERT, GPT and T5: what differs and when would you use each?',
   'BERT is encoder-only with masked language modelling, good for classification, embeddings and reranking. GPT is decoder-only with next-token prediction, used for '
   'generation and chat. T5 is encoder-decoder with span corruption, good for translation and summarisation.'),
  ('Why does tokenisation matter for cost and quality?',
   'Cost, latency and context limits are counted in tokens; text that splits into many tokens (code, numbers, some languages) costs more and fits less. Poor '
   'splits also hurt arithmetic and spelling tasks.'),
  ('What is the KV cache and why does it dominate long-context serving?',
   'It stores the keys and values of all previous tokens so each decoding step only computes the new token. It grows with layers × KV heads × head size × length × batch; '
   'at long contexts it can exceed the weights, limiting batch size. GQA, quantised caches and paging reduce it.'),
  ('Why are output tokens slower and more expensive than input tokens?',
   'Input tokens are processed in one parallel prefill pass; output tokens are generated one at a time, each step reading all weights and the KV cache, so decoding is '
   'memory-bandwidth bound and occupies the GPU longer per token.'),
  ('What is Mixture of Experts and what is its main serving drawback?',
   'Each token is routed to a few of many expert feed-forward networks, so compute per token stays small while total parameters grow. All experts must still be '
   'loaded, so memory needs match the total size, and routing imbalance needs load balancing.'),
  ('How would you count the parameters of a transformer block?',
   'Attention: 4·d² + 4·d (Q, K, V and output projections with biases). Feed-forward with 4× width: 8·d² + 5·d. Two LayerNorms: 4·d. For d = 768 that is 7,087,872.'),
  ('What is perplexity?',
   'The exponential of the average cross-entropy loss per token: roughly the number of equally likely choices the model is torn between. Lower is better; it is only '
   'comparable between models with the same tokeniser.'),
  ('Static versus contextual embeddings?',
   'Static embeddings (Word2Vec, GloVe) give a word one vector regardless of context. Contextual embeddings come from a model reading the whole sentence, so '
   '"bank" in "river bank" and "bank account" differ. Sentence embedding models pool contextual vectors for search.'),
  ('Temperature 0 gave a wrong answer. Will raising it help?',
   'Not reliably. Temperature changes randomness, not knowledge; the fix is better context (retrieval), a better prompt or model, or verification. Sampling several '
   'answers and checking agreement can help detect uncertainty.'),
  ('Why did transformers replace RNNs for language?',
   'Every position is processed in parallel during training, which uses GPUs fully, and any two tokens are connected in one step, so long-range dependencies are learned '
   'far more easily. The cost is quadratic attention in sequence length.'),
  ('How does a decoder-only model learn from one sequence in one pass?',
   'With a causal mask, position t predicts token t+1 from tokens up to t. All positions are computed at once and each contributes a cross-entropy term, so a '
   'sequence of n tokens gives n − 1 training signals in one forward and backward pass.'),
 ]),
]))


def sections():
    return S
