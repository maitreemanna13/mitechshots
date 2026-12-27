"""Guide: Mathematics for AI (Data Science & ML track, module 1 of the GenAI Engineering masterclass).

Every example runs when the page is generated (ml_cards.py, NumPy, pandas, matplotlib and Pydantic) and its real output is shown.
"""
from adv_common import *
import ml_kit as F

S = []
G = py_shared('mlmath')

# ------------------------------------------------------------------------------------------------ 1
S.append(('math-map', 'Why AI Engineers Need This Maths', [
 p('You do not need to prove theorems to build AI systems, but you do need to read a loss curve, choose a similarity measure, '
   'understand why a model is overconfident and estimate what a matrix multiplication costs. This guide teaches the maths by '
   'running it: every example is executed with NumPy when the page is built, and the output you see is the real output.'),
 table(['Maths', 'Where you meet it in AI engineering'], [
  ['Vectors and dot products', 'Embeddings, similarity search, attention scores, every neural network layer'],
  ['Matrix multiplication', 'Neural network layers, attention (Q·Kᵀ), batching, GPU cost estimates'],
  ['Norms and distances', 'Vector databases (cosine, Euclidean, dot product), regularisation (L1, L2)'],
  ['Eigenvalues and eigenvectors', 'PCA, dimensionality reduction, understanding covariance'],
  ['Probability', 'Classifier outputs, softmax, sampling (temperature, top-k, top-p), Naive Bayes'],
  ['Bayes\' theorem', 'Interpreting precision and alert rates, spam filters, base-rate mistakes in monitoring'],
  ['Distributions', 'Initialising weights, modelling counts and errors, anomaly detection'],
  ['Derivatives and gradients', 'Training: every optimiser follows the gradient of the loss'],
  ['Gradient descent', 'How linear regression, logistic regression and every neural network learn'],
 ]),
 note('Prerequisite: basic Python. If NumPy is new, start with the <a href="Python Reference.html">Python guide</a>; the beginner '
      'machine learning ideas are in <a href="Machine Learning Reference.html">Machine &amp; Deep Learning</a>.'),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('numpy', 'NumPy: Arrays, Shapes and Broadcasting', [
 p('Every ML library stores data as n-dimensional arrays. Three ideas cover most of what you need: the <strong>shape</strong> '
   'of an array, <strong>vectorised</strong> operations that work on whole arrays at once, and <strong>broadcasting</strong>, '
   'which stretches a smaller array across a bigger one without copying it.'),
 py('''
import numpy as np

X = np.array([[1.0, 200.0, 3.0],          # 4 rows (samples) x 3 columns (features)
              [2.0, 180.0, 1.0],
              [3.0, 260.0, 2.0],
              [4.0, 220.0, 5.0]])
print("shape:", X.shape, " rows:", X.shape[0], " features:", X.shape[1])

mean = X.mean(axis=0)                     # one mean per column  -> shape (3,)
std = X.std(axis=0)
Z = (X - mean) / std                      # broadcasting: (4,3) - (3,) works column by column
print("column means:", mean)
print("standardised:\\n", Z.round(2))
print("each column now has mean 0 and std 1:", Z.mean(axis=0).round(6), Z.std(axis=0).round(6))
''', ns=G),
 table(['Operation', 'Shapes', 'Result'], [
  ['Element-wise <code>A * B</code>', '(4, 3) and (4, 3)', '(4, 3)'],
  ['Broadcast <code>A - row</code>', '(4, 3) and (3,)', '(4, 3): the row is reused for every sample'],
  ['Broadcast <code>A / col</code>', '(4, 3) and (4, 1)', '(4, 3): the column is reused for every feature'],
  ['Matrix product <code>A @ W</code>', '(4, 3) and (3, 2)', '(4, 2): inner sizes must match'],
  ['Reduce <code>A.sum(axis=0)</code>', '(4, 3)', '(3,): one value per column'],
 ]),
 h3('Common shape bugs'),
 py('''
import numpy as np

v = np.array([1.0, 2.0, 3.0])            # shape (3,): a 1-D array, neither a row nor a column
print(v.shape, v.reshape(1, -1).shape, v.reshape(-1, 1).shape)

a = np.ones((3, 1))
b = np.ones((1, 4))
print("(3,1) + (1,4) broadcasts to", (a + b).shape, "- often a silent bug when you meant (3,)")

try:
    np.ones((4, 3)) @ np.ones((4, 2))
except ValueError:
    print("(4,3) @ (4,2) raises ValueError: the inner sizes 3 and 4 differ")
'''),
 note('When a result has an unexpected shape, print <code>.shape</code> at each step. Most training bugs that "run but learn nothing" are a '
      'broadcast that silently produced an <code>(n, n)</code> matrix instead of an <code>(n,)</code> vector.'),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('pandas-prep', 'Pandas: Cleaning and Preparing Data', [
 p('Models only see numbers. Data preprocessing turns raw tables into a numeric matrix while keeping the information that matters. '
   'The order of steps matters: anything you <em>learn</em> from data (a mean to fill gaps, a scaler, a category list) must be learned '
   'on the training split only, or you leak information from the test set.'),
 py('''
import pandas as pd

df = pd.DataFrame({
    "tenure_months": [3, 24, None, 48, 12, 6, 36, None],
    "plan":          ["basic", "pro", "pro", "enterprise", "basic", None, "pro", "basic"],
    "monthly_fee":   [10.0, 35.0, 35.0, 120.0, 10.0, 10.0, 35.0, 12.0],
    "churned":       [1, 0, 0, 0, 1, 1, 0, 1],
})
print(df.isna().sum().to_string())
print("churn rate:", df["churned"].mean())
''', ns=G),
 py('''
train, test = df.iloc[:6].copy(), df.iloc[6:].copy()     # split FIRST

median_tenure = train["tenure_months"].median()          # learned on train only
for part in (train, test):
    part["tenure_missing"] = part["tenure_months"].isna().astype(int)   # keep the fact that it was missing
    part["tenure_months"] = part["tenure_months"].fillna(median_tenure)
    part["plan"] = part["plan"].fillna("unknown")

plans = sorted(train["plan"].unique())                   # category list learned on train only
train_X = pd.get_dummies(train["plan"]).reindex(columns=plans, fill_value=0).astype(int)
test_X = pd.get_dummies(test["plan"]).reindex(columns=plans, fill_value=0).astype(int)
print("median used for both splits:", median_tenure)
print(pd.concat([test[["tenure_months", "tenure_missing"]], test_X], axis=1).to_string())
''', ns=G),
 table(['Step', 'Typical choice', 'Leakage trap'], [
  ['Missing numbers', 'Median, plus a "was missing" flag', 'Computing the median on all rows'],
  ['Missing categories', 'An explicit "unknown" category', 'Dropping rows that are missing more often for one class'],
  ['Categories', 'One-hot for few values; target or frequency encoding for many', 'Target encoding without cross-fitting'],
  ['Scaling', 'Standardise for linear models, SVM, KNN, neural nets; not needed for trees', 'Fitting the scaler before the split'],
  ['Outliers', 'Clip at percentiles or use robust models', 'Removing outliers from the test set'],
  ['Dates', 'Extract parts and durations; split by time for forecasting', 'A random split on time-ordered data'],
 ]),
 note('In real projects use scikit-learn <code>Pipeline</code> and <code>ColumnTransformer</code> so every step is fitted inside each '
      'cross-validation fold. The <a href="Machine Learning Engineering Reference.html#ml-pipelines">Machine Learning Engineering</a> guide shows this.'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('linear-algebra', 'Vectors, Matrices and Matrix Multiplication', [
 p('A <strong>vector</strong> is a list of numbers: a customer described by features, or a sentence described by an embedding. '
   'A <strong>matrix</strong> is a table of numbers: a batch of vectors, or the weights of a layer. Three operations do most of the work.'),
 table(['Operation', 'Meaning', 'Cost for sizes (n×d)·(d×m)'], [
  ['Dot product <code>a · b</code>', 'Sum of element-wise products: how much two vectors point the same way', 'd multiplications'],
  ['Norm <code>‖a‖</code>', 'Length of a vector: √(a·a)', 'd'],
  ['Matrix product <code>X @ W</code>', 'Every row of X dotted with every column of W', 'n·d·m multiply-adds'],
 ]),
 py('''
import numpy as np

a = np.array([2.0, 1.0, 0.0])
b = np.array([1.0, 3.0, 1.0])
print("dot:", a @ b, "= 2*1 + 1*3 + 0*1")
print("norms:", np.linalg.norm(a).round(4), np.linalg.norm(b).round(4))

# a neural network layer is a matrix product plus a bias
X = np.array([[1.0, 2.0, 3.0],          # batch of 2 inputs, 3 features each
              [0.5, 0.0, 1.0]])
W = np.array([[0.2, -0.5],              # 3 inputs -> 2 outputs
              [0.1,  0.4],
              [-0.3, 0.2]])
bias = np.array([0.1, 0.0])
H = X @ W + bias
print("layer output shape:", H.shape)
print(H.round(3))
print("first value by hand:", round(1*0.2 + 2*0.1 + 3*(-0.3) + 0.1, 3))
''', ns=G),
 h3('Why matrix shapes matter for cost'),
 p('A matrix product of (n×d) by (d×m) takes about 2·n·d·m floating-point operations (one multiply and one add each). This simple count '
   'explains a lot of AI engineering: attention over a context of n tokens compares every token with every other one, so its cost grows with n².'),
 py('''
def matmul_flops(n, d, m):
    return 2 * n * d * m

d_model = 4096
for n_tokens in (1_000, 8_000, 32_000):
    scores = matmul_flops(n_tokens, d_model, n_tokens)       # Q @ K.T for one layer, one head group
    print(f"{n_tokens:>6} tokens: {scores/1e9:9,.0f} GFLOPs for the attention score matrix")
'''),
 note('Doubling the context quadruples this term. That is why long-context models use optimised attention kernels and why the '
      '<a href="Generative AI Reference.html#cost">Generative AI guide</a> treats context length as a cost decision.'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('similarity', 'Cosine Similarity, Euclidean Distance and Dot Product', [
 p('Similarity search compares a query vector with stored vectors. Three measures are common, and choosing the wrong one gives quietly worse results.'),
 table(['Measure', 'Formula', 'Ignores length?', 'Use when'], [
  ['Cosine similarity', 'a·b / (‖a‖‖b‖), from -1 to 1', 'Yes', 'Text embeddings where direction carries meaning'],
  ['Dot product', 'a·b', 'No', 'The embedding model was trained for dot product, or vectors are already normalised'],
  ['Euclidean (L2) distance', '‖a − b‖', 'No', 'Spatial data, clustering, models trained with L2'],
 ]),
 py('''
import numpy as np

def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

query = np.array([1.0, 1.0, 0.0])
doc_short = np.array([2.0, 2.0, 0.1])    # same direction, longer
doc_other = np.array([1.0, 0.0, 1.0])    # different direction
for name, d in [("doc_short", doc_short), ("doc_other", doc_other)]:
    print(f"{name}: cosine={cosine(query, d):.3f}  dot={query @ d:.2f}  euclidean={np.linalg.norm(query - d):.3f}")

# after L2 normalisation, cosine == dot product, and ranking by L2 distance gives the same order
unit = lambda v: v / np.linalg.norm(v)
q, s, o = unit(query), unit(doc_short), unit(doc_other)
print("normalised: dot =", round(float(q @ s), 3), round(float(q @ o), 3),
      "| L2 =", round(float(np.linalg.norm(q - s)), 3), round(float(np.linalg.norm(q - o)), 3))
''', ns=G),
 p('For unit vectors, ‖a − b‖² = 2 − 2·(a·b), so the three measures give the same ranking. That is why many vector databases ask you to '
   'normalise vectors and then use the fastest measure, the dot product.'),
 F.similarity_figure(),
 note('Use the measure the embedding model was trained with; its model card says which. Mixing them (indexing with L2, querying with '
      'cosine) is a common cause of poor retrieval.'),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('eigen', 'Eigenvalues, Eigenvectors and PCA', [
 p('Most vectors change direction when a matrix multiplies them. An <strong>eigenvector</strong> keeps its direction and is only stretched; the '
   'stretch factor is its <strong>eigenvalue</strong>: <code>A v = λ v</code>. For a covariance matrix, the eigenvectors are the directions in which '
   'the data varies most, and the eigenvalues say how much. That is exactly what Principal Component Analysis (PCA) uses.'),
 py('''
import numpy as np

A = np.array([[3.0, 1.0],
              [1.0, 3.0]])
values, vectors = np.linalg.eigh(A)          # eigh: for symmetric matrices, sorted ascending
for lam, v in zip(values, vectors.T):
    print(f"lambda={lam:.1f}  v={v.round(3)}  A@v={(A @ v).round(3)}  lambda*v={(lam * v).round(3)}")
''', ns=G),
 h3('PCA from scratch in five lines'),
 py('''
rng = np.random.default_rng(0)
x = rng.normal(size=500)
data = np.column_stack([x, 0.8 * x + rng.normal(scale=0.3, size=500)])   # two correlated features

centred = data - data.mean(axis=0)
cov = np.cov(centred, rowvar=False)
values, vectors = np.linalg.eigh(cov)
order = values.argsort()[::-1]
values, vectors = values[order], vectors[:, order]
explained = values / values.sum()
print("explained variance ratio:", explained.round(3))
projected = centred @ vectors[:, :1]            # keep 1 component
print("2 features ->", projected.shape[1], "component keeping", f"{explained[0]:.1%}", "of the variance")
''', ns=G),
 F.pca_figure(),
 note('scikit-learn\'s <code>PCA</code> uses the singular value decomposition, which gives the same components more stably. Standardise '
      'features first, or the feature with the largest units dominates the components.'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('probability', 'Probability and Statistics', [
 p('A probability is a number between 0 and 1 for how likely an event is. Statistics summarises data: where it is centred, how spread out it is, '
   'and how sure we can be about an estimate. Classifiers output probabilities, evaluation reports estimates, and monitoring compares distributions.'),
 table(['Term', 'Meaning', 'NumPy'], [
  ['Mean', 'Average; sensitive to outliers', '<code>x.mean()</code>'],
  ['Median', 'Middle value; robust to outliers', '<code>np.median(x)</code>'],
  ['Variance and standard deviation', 'Average squared distance from the mean, and its square root', '<code>x.var()</code>, <code>x.std()</code>'],
  ['Percentile', 'Value below which p% of data falls (p50, p95, p99 latency)', '<code>np.percentile(x, 95)</code>'],
  ['Correlation', 'Linear relationship from -1 to 1; not causation', '<code>np.corrcoef(x, y)</code>'],
 ]),
 py('''
import numpy as np

rng = np.random.default_rng(42)
latency_ms = np.concatenate([rng.normal(120, 15, 980), rng.normal(900, 100, 20)])   # 2% slow requests
print(f"mean={latency_ms.mean():.0f}  median={np.median(latency_ms):.0f}  "
      f"p95={np.percentile(latency_ms, 95):.0f}  p99={np.percentile(latency_ms, 99):.0f}")
print("the mean is pulled up by the slow 2%; p99 shows what the slowest users see")
'''),
 h3('Sampling and the central limit theorem'),
 p('Averages of many independent samples are roughly normally distributed, whatever the original distribution. This is why an accuracy measured on '
   'a test set has a margin of error, and why a bigger test set gives a tighter one.'),
 py('''
import numpy as np

rng = np.random.default_rng(7)
true_accuracy = 0.82
for n in (100, 1_000, 10_000):
    estimates = rng.binomial(n, true_accuracy, size=2_000) / n      # 2,000 imaginary test sets of size n
    lo, hi = np.percentile(estimates, [2.5, 97.5])
    print(f"test set of {n:>6}: 95% of measured accuracies fall in [{lo:.3f}, {hi:.3f}]")
'''),
 note('Two models that differ by one point of accuracy on 500 examples may not differ at all. Compare them on the same, large enough test set, '
      'and use cross-validation when data is small.'),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('bayes', 'Conditional Probability and Bayes\' Theorem', [
 p('<strong>Conditional probability</strong> P(A | B) is the probability of A once we know B happened. <strong>Bayes\' theorem</strong> turns it around: '
   'P(A | B) = P(B | A) · P(A) / P(B). The key lesson for engineers is the <strong>base rate</strong>: when the thing you are looking for is rare, '
   'even an accurate detector produces mostly false alarms.'),
 py('''
def bayes(prior, sensitivity, false_positive_rate):
    """P(condition | positive test)."""
    p_positive = sensitivity * prior + false_positive_rate * (1 - prior)
    return sensitivity * prior / p_positive

# a fraud model: 99% of fraud is flagged, 5% of normal transactions are flagged, fraud is 1% of traffic
print(f"P(fraud | flagged) = {bayes(0.01, 0.99, 0.05):.3f}")
for prior in (0.001, 0.01, 0.1, 0.5):
    print(f"  fraud rate {prior:>5.1%}: a flag is fraud {bayes(prior, 0.99, 0.05):.1%} of the time")
'''),
 p('With 1% fraud, only about one flag in six is real fraud, even though the model catches 99% of fraud. Precision depends on the base rate; recall does not. '
   'Report both, and recompute expected alert volumes when the base rate changes.'),
 h3('Naive Bayes in a few lines'),
 p('Naive Bayes applies the theorem to classification, assuming features are independent given the class. It is fast, needs little data and is a strong baseline for text.'),
 py('''
import math
from collections import Counter

train = [("win cash prize now", "spam"), ("cheap prize claim now", "spam"), ("meeting moved to friday", "ham"),
         ("lunch on friday", "ham"), ("project update meeting", "ham")]
words = {c: Counter() for c in ("spam", "ham")}
docs = Counter()
for text, c in train:
    docs[c] += 1
    words[c].update(text.split())
vocab = {w for c in words for w in words[c]}

def log_score(text, c):
    total = sum(words[c].values())
    s = math.log(docs[c] / len(train))                          # prior
    for w in text.split():
        s += math.log((words[c][w] + 1) / (total + len(vocab)))  # likelihood with Laplace smoothing
    return s

for msg in ("claim your cash prize", "friday project meeting"):
    scores = {c: log_score(msg, c) for c in words}
    print(f"{msg!r}: {max(scores, key=scores.get)}  {({k: round(v, 2) for k, v in scores.items()})}")
'''),
 note('Logs avoid underflow: multiplying many small probabilities gives numbers too small for floating point, so we add log-probabilities instead. '
      'The same trick appears in language models, which report log-probabilities of tokens.'),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('distributions', 'Probability Distributions', [
 table(['Distribution', 'Models', 'AI example'], [
  ['Bernoulli', 'One yes/no outcome with probability p', 'Will this user click? (the target of logistic regression)'],
  ['Binomial', 'Number of successes in n tries', 'Correct answers out of n evaluation questions'],
  ['Categorical', 'One of k outcomes', 'The next token: softmax gives a categorical distribution over the vocabulary'],
  ['Normal (Gaussian)', 'Sums of many small effects', 'Measurement noise, weight initialisation, residuals'],
  ['Poisson', 'Count of events in a fixed interval', 'Requests per second, errors per hour'],
  ['Uniform', 'Every value equally likely', 'Random search for hyperparameters, random initialisation'],
 ]),
 F.distributions_figure(),
 h3('Softmax and temperature: from scores to a categorical distribution'),
 p('A language model produces a score (logit) for every token. Softmax turns scores into probabilities. Dividing the logits by a <strong>temperature</strong> '
   'before softmax makes the distribution sharper (below 1) or flatter (above 1). That is all the temperature setting of an LLM API does.'),
 py('''
import numpy as np

def softmax(logits, temperature=1.0):
    z = np.asarray(logits, dtype=float) / temperature
    z = z - z.max()                      # subtract the max for numerical stability; the result is unchanged
    e = np.exp(z)
    return e / e.sum()

tokens = ["Paris", "Lyon", "France", "the"]
logits = [4.0, 2.0, 1.5, 0.5]
for t in (0.5, 1.0, 2.0):
    probs = softmax(logits, t)
    print(f"T={t}: " + "  ".join(f"{tok}={p:.2f}" for tok, p in zip(tokens, probs)))

rng = np.random.default_rng(0)
draws = rng.choice(tokens, size=1000, p=softmax(logits, 1.0))
values, counts = np.unique(draws, return_counts=True)
print("1,000 samples at T=1:", {str(v): int(c) for v, c in zip(values, counts)})
'''),
 note('Top-k keeps only the k most likely tokens before sampling; top-p (nucleus) keeps the smallest set whose probabilities add up to p. '
      'Both cut off the long tail of unlikely tokens.'),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('calculus', 'Derivatives, Gradients and the Chain Rule', [
 p('A <strong>derivative</strong> says how fast a function changes when its input changes a little. With many inputs, the <strong>gradient</strong> is '
   'the vector of partial derivatives, one per input; it points in the direction of steepest increase. Training a model means moving the weights '
   'a small step <em>against</em> the gradient of the loss.'),
 table(['Function', 'Derivative', 'Where it appears'], [
  ['x²', '2x', 'Squared error loss'],
  ['eˣ', 'eˣ', 'Softmax, exponential decay'],
  ['ln x', '1/x', 'Log loss (cross-entropy)'],
  ['σ(x) = 1/(1+e⁻ˣ)', 'σ(x)·(1 − σ(x))', 'Logistic regression, gates in LSTMs'],
  ['ReLU(x) = max(0, x)', '1 if x > 0 else 0', 'Hidden layers of neural networks'],
 ]),
 h3('Check a derivative numerically'),
 p('You can always check an analytic gradient with a finite difference: (f(x + h) − f(x − h)) / 2h. Deep learning frameworks are tested this way.'),
 py('''
import numpy as np

sigmoid = lambda x: 1 / (1 + np.exp(-x))
def numeric_grad(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2 * h)

for x in (-2.0, 0.0, 3.0):
    analytic = sigmoid(x) * (1 - sigmoid(x))
    print(f"x={x:>4}: analytic={analytic:.6f}  numeric={numeric_grad(sigmoid, x):.6f}")
print("the slope is at most 0.25 (at x=0): stacked sigmoids shrink gradients, the vanishing gradient problem")
''', ns=G),
 h3('The chain rule is backpropagation'),
 p('For a composition y = f(g(x)), dy/dx = f′(g(x)) · g′(x). A neural network is a long composition, and backpropagation applies the chain rule from the '
   'loss back to every weight. A one-neuron example, computed by hand and checked numerically:'),
 py('''
# prediction = sigmoid(w*x + b); loss = (prediction - y)^2
x, y, w, b = 2.0, 1.0, 0.5, -0.5
z = w * x + b
pred = sigmoid(z)
loss = (pred - y) ** 2

dloss_dpred = 2 * (pred - y)
dpred_dz = pred * (1 - pred)
dz_dw = x
grad_w = dloss_dpred * dpred_dz * dz_dw              # chain rule, link by link
print(f"z={z}  pred={pred:.4f}  loss={loss:.4f}")
print(f"dL/dw by chain rule = {grad_w:.6f}")
print(f"dL/dw numerically   = {numeric_grad(lambda w_: (sigmoid(w_ * x + b) - y) ** 2, w):.6f}")
''', ns=G),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('gradient-descent', 'Gradient Descent from Scratch', [
 p('Gradient descent repeats one update: <code>w = w − learning_rate × gradient</code>. Below it fits a straight line to data, with no library. '
   'Everything that trains a model, from linear regression to a large language model, is a refinement of this loop.'),
 py('''
import numpy as np

rng = np.random.default_rng(1)
X = rng.uniform(0, 10, 200)
y = 3.0 * X + 5.0 + rng.normal(0, 2.0, 200)          # true slope 3, intercept 5, plus noise

def train(lr, steps=2000):
    w, b, history = 0.0, 0.0, []
    for _ in range(steps):
        pred = w * X + b
        error = pred - y
        loss = (error ** 2).mean()                     # mean squared error
        grad_w = 2 * (error * X).mean()                # d loss / d w
        grad_b = 2 * error.mean()                      # d loss / d b
        w, b = w - lr * grad_w, b - lr * grad_b
        history.append(loss)
    return w, b, history

w, b, hist = train(lr=0.02)
print(f"learned w={w:.3f} b={b:.3f}   loss: start={hist[0]:.1f} after 2,000 steps={hist[-1]:.2f}")
closed_form = np.polyfit(X, y, 1)
print(f"least squares answer  w={closed_form[0]:.3f} b={closed_form[1]:.3f}")
''', ns=G),
 h3('The learning rate decides everything'),
 py('''
for lr in (0.001, 0.02, 0.028, 0.05):
    w, b, hist = train(lr, steps=200)
    status = "diverged" if hist[-1] > hist[0] else "converging"
    print(f"lr={lr:<6} loss after 200 steps={hist[-1]:>10.4g}  {status}")
''', ns=G),
 p('For this data the largest stable learning rate is about 0.029: above it every step overshoots further than the last. It depends on the scale '
   'of the features, which is one more reason to standardise them.'),
 F.gd_figure(G),
 table(['Symptom on the loss curve', 'Likely cause', 'Fix'], [
  ['Loss explodes or becomes NaN', 'Learning rate too high', 'Lower it 3–10×; clip gradients; check for unscaled features'],
  ['Loss falls very slowly', 'Learning rate too low or features on very different scales', 'Raise it; standardise features; use Adam'],
  ['Loss oscillates', 'Learning rate slightly too high, or batches too small', 'Lower it, use a schedule, or bigger batches'],
  ['Training loss falls, validation loss rises', 'Overfitting', 'Regularise, get more data, stop early'],
 ]),
 h3('Batch, stochastic and mini-batch'),
 table(['Variant', 'Gradient from', 'Trade-off'], [
  ['Batch', 'All rows each step', 'Smooth but slow on big data'],
  ['Stochastic (SGD)', 'One row each step', 'Noisy; the noise can help escape poor regions'],
  ['Mini-batch', '32–4,096 rows each step', 'The default: uses GPUs well, reasonably smooth'],
 ]),
 note('Optimisers such as momentum and Adam change how the step is taken, not the idea. They are covered with neural network training in the '
      'Deep Learning guide.'),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('python-ai', 'Python for AI Engineering: Types, Pydantic and Async', [
 p('AI applications are mostly ordinary software around a model call. Three Python features make them reliable: <strong>type hints</strong> that '
   'document and check interfaces, <strong>Pydantic</strong> models that validate data at the boundary (model output, API input), and '
   '<strong>asyncio</strong> to run many slow network calls concurrently.'),
 h3('Validate model output with Pydantic'),
 p('Never trust model output to match a schema. Parse it into a Pydantic model; on failure, retry with the error message or route to a fallback.'),
 py('''
from typing import Literal
from pydantic import BaseModel, Field, ValidationError

class TicketTriage(BaseModel):
    category: Literal["billing", "bug", "how-to", "other"]
    priority: int = Field(ge=1, le=4)
    summary: str = Field(max_length=120)

good = '{"category": "bug", "priority": 2, "summary": "Export to CSV fails for files over 2 GB"}'
bad = '{"category": "urgent", "priority": 7, "summary": "Export fails"}'

print(TicketTriage.model_validate_json(good))
try:
    TicketTriage.model_validate_json(bad)
except ValidationError as e:
    for err in e.errors():
        print("rejected:", err["loc"][0], "-", err["msg"])
'''),
 note('The JSON schema that structured-output APIs accept can be generated from the same class with <code>TicketTriage.model_json_schema()</code>, '
      'so the prompt and the validator never drift apart.'),
 h3('Run many calls concurrently with asyncio'),
 p('Calls to a model API spend most of their time waiting on the network. With <code>asyncio</code>, one process waits on many calls at once. '
   'A semaphore caps concurrency so you stay under the provider\'s rate limit. The call below is simulated with <code>asyncio.sleep</code>, so the example '
   'runs without a network or an API key.'),
 py('''
import asyncio, random, time

async def call_model(doc_id: int, sem: asyncio.Semaphore) -> str:
    async with sem:                                  # at most N calls in flight
        await asyncio.sleep(0.05)                    # stands in for a ~50 ms network call
        return f"summary of doc {doc_id}"

async def main(n_docs: int, max_concurrency: int) -> float:
    sem = asyncio.Semaphore(max_concurrency)
    start = time.perf_counter()
    results = await asyncio.gather(*(call_model(i, sem) for i in range(n_docs)))
    assert len(results) == n_docs
    return time.perf_counter() - start

for conc in (1, 10, 50):
    took = asyncio.run(main(50, conc))
    print(f"50 calls, concurrency {conc:>2}: about {round(took, 1)} s")
''', label='Output (timings vary slightly between runs)'),
 h3('Retries with exponential backoff and jitter'),
 py('''
import random

class RateLimited(Exception):
    pass

def with_retries(fn, max_attempts=5, base=0.5, cap=8.0, rng=random.Random(3)):
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except RateLimited:
            if attempt == max_attempts:
                raise
            delay = min(cap, base * 2 ** (attempt - 1)) * rng.uniform(0.5, 1.0)   # jitter spreads retries out
            print(f"attempt {attempt} rate limited; would wait {delay:.2f} s")

calls = iter([RateLimited(), RateLimited(), "ok"])
def flaky():
    r = next(calls)
    if isinstance(r, Exception):
        raise r
    return r

print("result:", with_retries(flaky))
'''),
 note('Retry only errors that can succeed later (rate limits, timeouts, 5xx), never validation errors or 4xx client mistakes, and make the operation '
      'idempotent so a retried request cannot create a duplicate. Official SDKs already retry; check their defaults before adding your own.'),
]))

# ------------------------------------------------------------------------------------------------ 13
S.append(('math-interview', 'Interview Questions', [
 *F.qas([
  ('Why do vector databases often ask for normalised vectors?',
   'For unit vectors, cosine similarity equals the dot product, and ranking by L2 distance gives the same order, because ‖a − b‖² = 2 − 2·a·b. '
   'Normalising once lets the database use the cheapest operation (dot product) while keeping cosine behaviour.'),
  ('A fraud model has 99% recall and a 5% false positive rate. Is a flag usually fraud?',
   'It depends on the base rate. At 1% fraud, P(fraud | flag) = 0.99·0.01 / (0.99·0.01 + 0.05·0.99) ≈ 17%. Most flags are false alarms, so precision, '
   'alert volume and reviewer capacity must be planned from the base rate, not from recall.'),
  ('What does temperature do in an LLM API?',
   'It divides the logits before softmax. Below 1 it sharpens the distribution towards the most likely tokens; above 1 it flattens it. At very low '
   'temperature sampling approaches greedy decoding. It changes randomness, not knowledge.'),
  ('Why subtract the maximum logit inside softmax?',
   'exp of a large logit overflows. Subtracting the same constant from every logit leaves softmax unchanged (it cancels in the ratio) and keeps every '
   'exponent at or below zero.'),
  ('Your training loss becomes NaN after a few hundred steps. What do you check?',
   'Learning rate too high; unscaled or extreme input features; division by zero or log of zero in a custom loss; exploding gradients (add clipping); '
   'mixed precision overflow (use loss scaling or bf16). Reproduce on a small batch and log the gradient norm each step.'),
  ('What is the difference between PCA and feature selection?',
   'Feature selection keeps a subset of the original columns, so results stay interpretable. PCA builds new columns as combinations of all of them, '
   'ordered by explained variance; it removes correlation but the components are harder to explain.'),
  ('How much compute does an (n×d)·(d×m) matrix multiplication need, and why does it matter for attention?',
   'About 2·n·d·m floating-point operations. Attention scores multiply an (n×d) query matrix by a (d×n) key matrix, so cost grows with n² in the '
   'context length: doubling the context quadruples that term.'),
  ('Why use a median rather than a mean to fill missing values, and where must it be computed?',
   'The median is robust to outliers and skew. It must be computed on the training split only (inside each cross-validation fold), or test information '
   'leaks into training.'),
  ('Why are p95 and p99 latency reported instead of the mean?',
   'Latency distributions have long tails. A few very slow requests barely move the median but are what users notice; the mean mixes both and hides the tail.'),
  ('Why does validating LLM output with Pydantic matter even when using a structured output feature?',
   'Schema-constrained decoding guarantees shape, not meaning. Validation also checks ranges, enums and business rules, gives a precise error to retry '
   'with, and protects downstream systems when a provider, model version or prompt changes.'),
 ]),
]))


def sections():
    return S
