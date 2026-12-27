"""Guide: Deep Learning (Data Science & ML track, module 3 of the GenAI Engineering masterclass).

Every example runs when the page is generated (NumPy, scikit-learn data sets and PyTorch on CPU, single-threaded and seeded) and its real
output is shown. TensorFlow is not installed in the generation environment, so its one example is labelled as not executed.
"""
from adv_common import *
import ml_kit as F

S = []
G = py_shared('mldl')

SETUP = '''
import numpy as np
import torch
from torch import nn
torch.manual_seed(0)
torch.set_num_threads(1)          # single-threaded, so results are reproducible
'''

# ------------------------------------------------------------------------------------------------ 1
S.append(('dl-neurons', 'Perceptrons, Neurons and Neural Networks', [
 p('A <strong>neuron</strong> computes a weighted sum of its inputs, adds a <strong>bias</strong>, and passes the result through an '
   '<strong>activation function</strong>: <code>output = activation(w · x + b)</code>. The weights say how much each input matters; the bias shifts '
   'the threshold. A <strong>layer</strong> is many neurons reading the same inputs, which is a matrix multiplication. A <strong>network</strong> stacks layers.'),
 h3('The perceptron, and the problem it cannot solve'),
 p('The perceptron (1958) is a single neuron with a step activation. It can learn any rule that a straight line separates, such as AND, but not XOR, '
   'which needs two lines. Adding a hidden layer fixes that; this is the reason networks have depth.'),
 py('''
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
targets = {"AND": np.array([0, 0, 0, 1]), "XOR": np.array([0, 1, 1, 0])}

def train_perceptron(X, y, epochs=25, lr=0.1):
    w, b = np.zeros(2), 0.0
    for _ in range(epochs):
        for xi, yi in zip(X, y):
            pred = int(w @ xi + b > 0)
            w += lr * (yi - pred) * xi          # the perceptron learning rule
            b += lr * (yi - pred)
    return [int(w @ xi + b > 0) for xi in X]

for name, y in targets.items():
    pred = train_perceptron(X, y)
    print(f"{name}: predictions {pred}  targets {y.tolist()}  {'learned' if pred == y.tolist() else 'cannot learn it'}")
'''),
 table(['Term', 'Meaning'], [
  ['Weights', 'Learned multipliers on each input; most of a model\'s parameters'],
  ['Bias', 'Learned offset that moves the decision threshold'],
  ['Activation', 'A non-linear function; without it, stacked layers collapse into one linear layer'],
  ['Hidden layer', 'Any layer between input and output; learns intermediate features'],
  ['Parameters', 'All weights and biases; a layer from n to m units has n·m + m'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('dl-activations', 'Activation Functions: ReLU, Sigmoid, Tanh, GELU and Softmax', [
 py('''
import torch

x = torch.tensor([-3.0, -1.0, 0.0, 1.0, 3.0])
acts = {
    "ReLU": torch.relu(x),
    "Sigmoid": torch.sigmoid(x),
    "Tanh": torch.tanh(x),
    "GELU": torch.nn.functional.gelu(x),
}
print("x        ", [f"{v:6.2f}" for v in x.tolist()])
for name, y in acts.items():
    print(f"{name:<9}", [f"{v:6.2f}" for v in y.tolist()])
logits = torch.tensor([2.0, 1.0, 0.1])
print("Softmax of [2.0, 1.0, 0.1]:", [round(v, 3) for v in torch.softmax(logits, dim=0).tolist()], "sums to 1")
'''),
 F.activations_figure(),
 table(['Activation', 'Range', 'Used in', 'Watch out for'], [
  ['ReLU', '[0, ∞)', 'Hidden layers of CNNs and MLPs: cheap and does not saturate for positive inputs', '"Dead" units that output 0 for every input'],
  ['Leaky ReLU', '(−∞, ∞)', 'Where dead ReLUs are a problem', 'One more hyperparameter (the slope)'],
  ['Sigmoid', '(0, 1)', 'Binary outputs; gates inside LSTMs', 'Saturates: gradient at most 0.25, vanishes in deep stacks'],
  ['Tanh', '(−1, 1)', 'RNN hidden states', 'Also saturates, though centred on zero'],
  ['GELU', '≈(−0.17, ∞)', 'Transformers (BERT, GPT)', 'Slightly more expensive; smooth near zero'],
  ['Softmax', '(0, 1), sums to 1', 'Multi-class outputs; attention weights', 'Compute with log-softmax for numerical stability'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('dl-forward-backward', 'Forward Propagation and Backpropagation, Step by Step', [
 p('<strong>Forward propagation</strong> computes the output layer by layer. <strong>Backpropagation</strong> applies the chain rule backwards from the loss, '
   'reusing each layer\'s intermediate values, to get the gradient of the loss with respect to every weight in one pass. Below is a 2-2-1 network '
   'with fixed weights, computed by hand in NumPy and then checked against PyTorch\'s automatic differentiation.'),
 py('''
import numpy as np

x = np.array([1.0, 2.0]); y = 1.0
W1 = np.array([[0.1, 0.3], [-0.2, 0.4]]); b1 = np.array([0.0, 0.1])   # 2 inputs -> 2 hidden
W2 = np.array([0.5, -0.6]);               b2 = 0.05                    # 2 hidden -> 1 output
sigmoid = lambda z: 1 / (1 + np.exp(-z))

# forward
z1 = W1 @ x + b1;  h = np.maximum(z1, 0)          # ReLU hidden layer
z2 = W2 @ h + b2;  p = sigmoid(z2)                # sigmoid output
loss = -(y * np.log(p) + (1 - y) * np.log(1 - p)) # binary cross-entropy
print("z1 =", z1.round(4), " h =", h.round(4), " z2 =", round(z2, 4), " p =", round(p, 4), " loss =", round(loss, 4))

# backward: chain rule from the loss to every parameter
dz2 = p - y                          # dL/dz2 for sigmoid + cross-entropy simplifies to p - y
dW2 = dz2 * h;  db2 = dz2
dh = dz2 * W2
dz1 = dh * (z1 > 0)                  # ReLU passes gradient only where z1 > 0
dW1 = np.outer(dz1, x);  db1 = dz1
print("dL/dW2 =", dW2.round(4), " dL/dW1 =", dW1.round(4).tolist())
''', ns=G),
 py('''
import torch
t = lambda a: torch.tensor(a, dtype=torch.float64, requires_grad=True)
tW1, tb1, tW2, tb2 = t(W1), t(b1), t(W2), t(b2)
tp = torch.sigmoid(tW2 @ torch.relu(tW1 @ torch.tensor(x) + tb1) + tb2)
tloss = torch.nn.functional.binary_cross_entropy(tp, torch.tensor(y, dtype=torch.float64))
tloss.backward()
print("PyTorch dL/dW2 =", tW2.grad.numpy().round(4), " dL/dW1 =", tW1.grad.numpy().round(4).tolist())
print("hand-computed gradients match autograd:", np.allclose(dW1, tW1.grad.numpy()) and np.allclose(dW2, tW2.grad.numpy()))
''', ns=G),
 h3('A hidden layer learns XOR'),
 py('''
import numpy as np
rng = np.random.default_rng(1)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float); Y = np.array([0, 1, 1, 0], dtype=float)
W1, b1 = rng.normal(0, 1, (4, 2)), np.zeros(4)
W2, b2 = rng.normal(0, 1, 4), 0.0
sigmoid = lambda z: 1 / (1 + np.exp(-z))
for step in range(5000):
    H = np.tanh(X @ W1.T + b1)                 # forward, all 4 rows at once
    P = sigmoid(H @ W2 + b2)
    dz2 = (P - Y) / len(X)                     # backward
    dW2, db2 = H.T @ dz2, dz2.sum()
    dz1 = np.outer(dz2, W2) * (1 - H ** 2)     # tanh'(z) = 1 - tanh(z)^2
    dW1, db1 = dz1.T @ X, dz1.sum(axis=0)
    for param, grad in ((W1, dW1), (b1, db1), (W2, dW2)):
        param -= 1.0 * grad
    b2 -= 1.0 * db2
print("XOR predictions:", P.round(3).tolist(), "-> rounded", (P > 0.5).astype(int).tolist())
'''),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('dl-losses', 'Loss Functions', [
 table(['Task', 'Loss', 'PyTorch', 'Model output'], [
  ['Regression', 'Mean squared error (MSE); L1 or Huber if outliers matter', '<code>nn.MSELoss</code>, <code>nn.HuberLoss</code>', 'Raw value'],
  ['Binary classification', 'Binary cross-entropy', '<code>nn.BCEWithLogitsLoss</code>', 'One raw logit'],
  ['Multi-class', 'Cross-entropy', '<code>nn.CrossEntropyLoss</code>', 'One raw logit per class'],
  ['Language modelling', 'Cross-entropy over the vocabulary, per token', '<code>nn.CrossEntropyLoss</code>', 'Logits for every token'],
  ['Embeddings / retrieval', 'Contrastive (InfoNCE), triplet', 'Usually written by hand', 'Vectors'],
 ]),
 py('''
import torch
from torch import nn

logits = torch.tensor([[2.0, 0.5, -1.0],      # confident and right (class 0)
                       [0.2, 0.1, 0.0],       # unsure
                       [-1.0, 3.0, 0.0]])     # confident and wrong (true class 2)
target = torch.tensor([0, 0, 2])
per_row = nn.CrossEntropyLoss(reduction="none")(logits, target)
for i, (l, p) in enumerate(zip(per_row, torch.softmax(logits, dim=1))):
    print(f"row {i}: p(true class)={p[target[i]]:.3f}  loss={l:.3f}")
print("cross-entropy = -log p(true class); confident mistakes cost the most")
'''),
 note('Pass raw logits to <code>CrossEntropyLoss</code> and <code>BCEWithLogitsLoss</code>. They apply softmax or sigmoid internally in a numerically stable way; '
      'applying softmax yourself first is a classic bug that trains badly without any error. A language model\'s loss is this same cross-entropy, and '
      '<strong>perplexity</strong> is simply <code>exp(loss)</code>.'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('dl-optimisers', 'Optimisers: SGD, Momentum, Adam and Learning-Rate Schedules', [
 p('An optimiser turns gradients into weight updates. On an elongated loss surface plain gradient descent zigzags; <strong>momentum</strong> averages past '
   'gradients to roll through; <strong>Adam</strong> also scales each parameter\'s step by a running estimate of its gradient size. The example minimises '
   '<code>f(a, b) = a² + 100 b²</code>, a valley 100 times steeper in one direction.'),
 py('''
import torch

def run(opt_name, lr, steps=200):
    torch.manual_seed(0)
    w = torch.tensor([-4.0, 1.5], requires_grad=True)
    opt = {"SGD": lambda: torch.optim.SGD([w], lr=lr),
           "SGD + momentum": lambda: torch.optim.SGD([w], lr=lr, momentum=0.9),
           "Adam": lambda: torch.optim.Adam([w], lr=lr)}[opt_name]()
    for step in range(1, steps + 1):
        opt.zero_grad()
        loss = w[0] ** 2 + 100 * w[1] ** 2
        loss.backward()
        opt.step()
        if loss.item() < 1e-3:
            return step, loss.item()
    return None, loss.item()

for name, lr in [("SGD", 0.009), ("SGD + momentum", 0.009), ("Adam", 0.2)]:
    step, final = run(name, lr)
    print(f"{name:<15} lr={lr:<6} " + (f"reached loss < 0.001 in {step} steps" if step else f"not there after 200 steps (loss {final:.4f})"))
'''),
 p('Plain SGD cannot use a learning rate above 0.01 here (the steep direction would diverge, since its curvature is 200), so it crawls along the shallow '
   'direction. Momentum keeps the same learning rate but builds up speed along the valley; Adam rescales each direction separately.'),
 table(['Optimiser', 'Idea', 'Typical use'], [
  ['SGD', 'Step against the gradient', 'Convex problems; with momentum, still strong for CNNs'],
  ['SGD + momentum', 'Velocity accumulates consistent gradient directions', 'Vision models, when tuned carefully'],
  ['Adam', 'Momentum plus a per-parameter step size from squared gradients', 'Default starting point'],
  ['AdamW', 'Adam with weight decay applied separately from the gradient', 'Transformers and LLM training and fine-tuning'],
 ]),
 h3('Warm-up and cosine decay'),
 p('Large models start with a short <strong>warm-up</strong> (learning rate rises from near zero, so early, noisy updates do not wreck the weights) and then '
   '<strong>decay</strong> it, often along a cosine curve.'),
 py('''
import math

def lr_at(step, peak=3e-4, warmup=100, total=1000, floor=3e-5):
    if step < warmup:
        return peak * (step + 1) / warmup
    progress = (step - warmup) / (total - warmup)
    return floor + 0.5 * (peak - floor) * (1 + math.cos(math.pi * progress))

for s in (0, 50, 99, 100, 300, 550, 800, 999):
    print(f"step {s:>4}: lr = {lr_at(s):.2e}")
'''),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('dl-gradients', 'Vanishing and Exploding Gradients, and Weight Initialisation', [
 p('Backpropagation multiplies one factor per layer. If those factors are mostly below 1, gradients shrink exponentially towards the input layers '
   '(<strong>vanishing</strong>); above 1, they grow until the loss becomes NaN (<strong>exploding</strong>). The fixes are activation choice, careful '
   'initialisation, normalisation, residual connections and gradient clipping.'),
 py('''
import torch
from torch import nn
torch.manual_seed(0); torch.set_num_threads(1)

def first_layer_grad(activation, init, depth=20, width=64):
    layers = []
    for _ in range(depth):
        lin = nn.Linear(width, width)
        init(lin.weight); nn.init.zeros_(lin.bias)
        layers += [lin, activation()]
    net = nn.Sequential(*layers, nn.Linear(width, 1))
    x = torch.randn(256, width)
    net(x).pow(2).mean().backward()
    return net[0].weight.grad.norm().item()

xavier = nn.init.xavier_normal_
he = lambda w: nn.init.kaiming_normal_(w, nonlinearity="relu")
print(f"20 sigmoid layers, Xavier init: first-layer gradient norm {first_layer_grad(nn.Sigmoid, xavier):.2e}")
print(f"20 ReLU layers, He init:        first-layer gradient norm {first_layer_grad(nn.ReLU, he):.2e}")
'''),
 h3('Why initialisation scale matters'),
 py('''
import torch
torch.manual_seed(0)
x = torch.randn(1000, 256)
for name, std in [("too small (0.01)", 0.01), ("He: sqrt(2/256)", (2 / 256) ** 0.5), ("too large (0.2)", 0.2)]:
    h = x
    for _ in range(10):
        h = torch.relu(h @ (torch.randn(256, 256) * std))
    print(f"{name:<18} activation std after 10 ReLU layers: {h.std().item():.3g}")
'''),
 table(['Initialisation', 'Variance of weights', 'Pairs with'], [
  ['Xavier / Glorot', '2 / (fan_in + fan_out)', 'Tanh, sigmoid, linear layers'],
  ['He / Kaiming', '2 / fan_in', 'ReLU and its variants'],
  ['Small normal (0.02)', 'Fixed', 'Transformers, together with normalisation and residual connections'],
 ]),
 note('Gradient clipping (<code>torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)</code>) caps the total gradient norm each step. It is standard in RNN and '
      'transformer training and turns an occasional exploding step into a harmless one.'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('dl-regularisation', 'Batch Normalisation, Layer Normalisation, Dropout and Early Stopping', [
 p('<strong>Batch normalisation</strong> standardises each feature across the examples in a batch; <strong>layer normalisation</strong> standardises each example '
   'across its features. Both then apply a learned scale and shift. LayerNorm does not depend on the batch, which is why transformers and RNNs use it.'),
 py('''
import torch
from torch import nn
x = torch.tensor([[1.0, 2.0, 3.0, 4.0],
                  [10.0, 20.0, 30.0, 40.0],
                  [5.0, 5.0, 5.0, 9.0]])          # 3 examples, 4 features
bn, ln = nn.BatchNorm1d(4, affine=False), nn.LayerNorm(4, elementwise_affine=False)
bn.train()
print("BatchNorm: mean of each feature (column):", bn(x).mean(dim=0).round(decimals=4).tolist())
print("LayerNorm: mean of each example (row):   ", ln(x).mean(dim=1).round(decimals=4).tolist())
print("LayerNorm row 0 and row 1 become identical:", torch.allclose(ln(x)[0], ln(x)[1]))
'''),
 h3('Dropout behaves differently in training and evaluation'),
 py('''
import torch
from torch import nn
torch.manual_seed(0)
drop = nn.Dropout(p=0.5)
x = torch.ones(10)
drop.train(); print("train mode:", drop(x).tolist())
drop.eval();  print("eval mode: ", drop(x).tolist())
'''),
 p('In training, dropout zeroes a random half of the values and doubles the rest so the expected value is unchanged; in evaluation it does nothing. '
   'Forgetting <code>model.eval()</code> before validation or serving gives noisy, worse predictions, and forgetting <code>model.train()</code> afterwards '
   'silently turns regularisation off.'),
 h3('A full training loop with early stopping'),
 p('A deliberately large network on 300 noisy examples overfits. Early stopping watches the validation loss, keeps the best weights, and stops after it has '
   'not improved for a number of epochs (the <em>patience</em>).'),
 py(SETUP + '''
import copy
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split

X, y = make_moons(n_samples=400, noise=0.3, random_state=0)
Xtr, Xva, ytr, yva = train_test_split(X, y, test_size=0.25, random_state=0)
Xtr, Xva = torch.tensor(Xtr, dtype=torch.float32), torch.tensor(Xva, dtype=torch.float32)
ytr, yva = torch.tensor(ytr, dtype=torch.float32), torch.tensor(yva, dtype=torch.float32)

model = nn.Sequential(nn.Linear(2, 256), nn.ReLU(), nn.Linear(256, 256), nn.ReLU(), nn.Linear(256, 1))
opt = torch.optim.Adam(model.parameters(), lr=1e-2)
loss_fn = nn.BCEWithLogitsLoss()
best, best_state, patience, waited, history = float("inf"), None, 25, 0, []
for epoch in range(1, 401):
    model.train()
    opt.zero_grad()
    loss = loss_fn(model(Xtr).squeeze(1), ytr)
    loss.backward()
    opt.step()
    model.eval()
    with torch.no_grad():
        val = loss_fn(model(Xva).squeeze(1), yva).item()
    history.append((loss.item(), val))
    if val < best - 1e-4:
        best, best_state, waited = val, copy.deepcopy(model.state_dict()), 0
    else:
        waited += 1
        if waited >= patience:
            break
model.load_state_dict(best_state)
with torch.no_grad():
    acc = ((model(Xva).squeeze(1) > 0).float() == yva).float().mean().item()
best_epoch = min(range(len(history)), key=lambda i: history[i][1]) + 1
print(f"stopped at epoch {epoch}; best validation loss {best:.3f} at epoch {best_epoch}; validation accuracy {acc:.3f}")
print(f"at the stop: training loss {history[-1][0]:.3f}, validation loss {history[-1][1]:.3f}")
''', ns=G),
 F.train_curve_figure(G),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('dl-pytorch', 'PyTorch Essentials: Tensors, Autograd, Modules and the Training Loop', [
 table(['Concept', 'What it is', 'Code'], [
  ['Tensor', 'An n-dimensional array that can live on a GPU and track gradients', '<code>torch.tensor(...)</code>, <code>.to("cuda")</code>'],
  ['Autograd', 'Records operations and computes gradients with <code>.backward()</code>', '<code>requires_grad=True</code>'],
  ['nn.Module', 'A layer or model: holds parameters, defines <code>forward</code>', '<code>class Net(nn.Module)</code>'],
  ['Dataset / DataLoader', 'Indexable data and an iterator that batches and shuffles it', '<code>DataLoader(ds, batch_size=64, shuffle=True)</code>'],
  ['Optimiser', 'Updates parameters from their <code>.grad</code>', '<code>torch.optim.AdamW(model.parameters())</code>'],
  ['no_grad / inference_mode', 'Turns off gradient tracking for evaluation and serving', '<code>with torch.inference_mode():</code>'],
 ]),
 h3('The five lines every training step has'),
 pre('''
for xb, yb in loader:
    optimizer.zero_grad()          # 1. clear old gradients (they accumulate by default)
    pred = model(xb)               # 2. forward
    loss = loss_fn(pred, yb)       # 3. loss
    loss.backward()                # 4. backward: fills p.grad for every parameter
    optimizer.step()               # 5. update
'''),
 h3('A complete module, data loader and loop'),
 py(SETUP + '''
from torch.utils.data import DataLoader, TensorDataset
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()                              # 1,797 handwritten digits, 8x8 pixels, bundled with scikit-learn
X = torch.tensor(digits.images / 16.0, dtype=torch.float32).unsqueeze(1)   # (N, 1, 8, 8)
y = torch.tensor(digits.target)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
train_loader = DataLoader(TensorDataset(Xtr, ytr), batch_size=64, shuffle=True)

class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Flatten(), nn.Linear(64, 128), nn.ReLU(), nn.Dropout(0.2), nn.Linear(128, 10))
    def forward(self, x):
        return self.net(x)

def fit(model, epochs=15, lr=3e-3):
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()
    for _ in range(epochs):
        model.train()
        for xb, yb in train_loader:
            opt.zero_grad()
            loss_fn(model(xb), yb).backward()
            opt.step()
    model.eval()
    with torch.inference_mode():
        return (model(Xte).argmax(dim=1) == yte).float().mean().item()

mlp = MLP()
print("parameters:", sum(p.numel() for p in mlp.parameters()))
print(f"MLP test accuracy after 15 epochs: {fit(mlp):.3f}")
''', ns=G),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('dl-cnn', 'Convolutional Neural Networks', [
 p('A convolution slides a small filter (for example 3×3) over an image and computes a weighted sum at each position. The same filter is reused everywhere, '
   'so a CNN has far fewer parameters than a dense layer and detects a pattern wherever it appears. Early layers learn edges, later layers combine them into shapes.'),
 h3('A convolution by hand'),
 py('''
import torch
import torch.nn.functional as Fn
image = torch.tensor([[0, 0, 0, 9, 9, 9],
                      [0, 0, 0, 9, 9, 9],
                      [0, 0, 0, 9, 9, 9],
                      [0, 0, 0, 9, 9, 9]], dtype=torch.float32)
vertical_edge = torch.tensor([[-1, 0, 1],
                              [-1, 0, 1],
                              [-1, 0, 1]], dtype=torch.float32)
out = Fn.conv2d(image[None, None], vertical_edge[None, None])
print(out[0, 0].int().tolist())
print("strong response only where dark meets bright")
'''),
 p('Output size for input n, filter k, padding p and stride s: <code>(n + 2p − k) / s + 1</code>. Pooling (max or average over 2×2 windows) halves the size and '
   'makes features tolerant to small shifts.'),
 h3('A small CNN against the MLP on the same digits'),
 py('''
class SmallCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),     # 8x8 -> 4x4
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2))    # 4x4 -> 2x2
        self.head = nn.Linear(32 * 2 * 2, 10)
    def forward(self, x):
        return self.head(self.features(x).flatten(1))

torch.manual_seed(0)
cnn = SmallCNN()
print("parameters:", sum(p.numel() for p in cnn.parameters()))
print(f"CNN test accuracy after 15 epochs: {fit(cnn):.3f}")
''', ns=G),
 table(['Architecture idea', 'What it added'], [
  ['LeNet, AlexNet', 'Convolution and pooling stacks; GPUs and ReLU made deep CNNs trainable'],
  ['VGG', 'Many small 3×3 filters instead of large ones'],
  ['ResNet', 'Residual (skip) connections: output = x + f(x), making 100+ layers trainable'],
  ['EfficientNet, MobileNet', 'Accuracy per FLOP: depthwise convolutions, scaled width, depth and resolution'],
  ['Vision Transformer (ViT)', 'Image patches as tokens with self-attention instead of convolution'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('dl-rnn', 'RNN, LSTM and GRU', [
 p('Recurrent networks read a sequence one step at a time and carry a <strong>hidden state</strong> forward. A plain RNN forgets quickly because its gradient passes '
   'through the same weights at every step and vanishes. <strong>LSTMs</strong> add a cell state controlled by forget, input and output gates; <strong>GRUs</strong> '
   'merge them into two gates with fewer parameters. Transformers replaced them for language, but they remain useful for small streaming and sensor models.'),
 py(SETUP + '''
H = 32
for name, cls in [("RNN", nn.RNN), ("GRU", nn.GRU), ("LSTM", nn.LSTM)]:
    layer = cls(input_size=1, hidden_size=H, batch_first=True)
    print(f"{name:<5} parameters: {sum(p.numel() for p in layer.parameters()):>5}   (gates x (input + hidden + 2 biases) x hidden)")
''', ns=G),
 h3('Remembering across a long gap: the adding problem'),
 p('A classic test from the original LSTM research: each step has a random number and a marker, exactly two steps in a 50-step sequence are marked, and '
   'the model must output the sum of the two marked numbers at the end. Always guessing the average sum (1.0) gives a mean squared error of about 0.175.'),
 py(SETUP + '''
def adding_batch(n, T=50, gen=None):
    values = torch.rand(n, T, generator=gen)
    marks = torch.zeros(n, T)
    first = torch.randint(0, T // 2, (n,), generator=gen)
    second = torch.randint(T // 2, T, (n,), generator=gen)
    marks[torch.arange(n), first] = 1
    marks[torch.arange(n), second] = 1
    return torch.stack([values, marks], dim=-1), (values * marks).sum(dim=1)

class SeqRegressor(nn.Module):
    def __init__(self, cell):
        super().__init__()
        self.rnn = cell(input_size=2, hidden_size=32, batch_first=True)
        self.out = nn.Linear(32, 1)
    def forward(self, x):
        seq, _ = self.rnn(x)
        return self.out(seq[:, -1]).squeeze(1)

g = torch.Generator().manual_seed(1)
Xtest, ytest = adding_batch(1000, gen=g)
print(f"guess-the-average baseline: MSE {((ytest - 1.0) ** 2).mean().item():.3f}")
for name, cell in [("RNN", nn.RNN), ("GRU", nn.GRU), ("LSTM", nn.LSTM)]:
    torch.manual_seed(0)
    model = SeqRegressor(cell)
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    for step in range(1500):
        xb, yb = adding_batch(64, gen=g)
        opt.zero_grad()
        nn.functional.mse_loss(model(xb), yb).backward()
        opt.step()
    with torch.no_grad():
        print(f"{name:<5} test MSE after 1,500 steps: {nn.functional.mse_loss(model(Xtest), ytest).item():.4f}")
''', ns=G),
 p('The plain RNN never gets past the baseline: the gradient from the final output to a marked step 25 to 50 steps earlier has vanished. Both gated cells solve the '
   'task. On short gaps a plain RNN can do as well, so this is a property of long-range dependencies, which is exactly what language needs and why '
   'attention, which connects any two positions directly, eventually replaced recurrence.'),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('dl-autoencoders', 'Autoencoders and Variational Autoencoders', [
 p('An <strong>autoencoder</strong> compresses its input into a small code and reconstructs it. Trained only to reproduce its input, it learns a compact '
   'representation, useful for denoising, anomaly detection (high reconstruction error) and as features. With linear layers it learns the same subspace as PCA; '
   'non-linear layers can do better.'),
 py(SETUP + '''
from sklearn.decomposition import PCA
Xflat = torch.tensor(digits.images.reshape(-1, 64) / 16.0, dtype=torch.float32)
Xa, Xb = Xflat[:1400], Xflat[1400:]

ae = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 8),        # encoder -> 8 numbers
                   nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, 64))        # decoder
opt = torch.optim.Adam(ae.parameters(), lr=3e-3)
for epoch in range(300):
    opt.zero_grad()
    loss = nn.functional.mse_loss(ae(Xa), Xa)
    loss.backward()
    opt.step()
with torch.no_grad():
    ae_err = nn.functional.mse_loss(ae(Xb), Xb).item()
pca = PCA(n_components=8).fit(Xa.numpy())
pca_err = float(((pca.inverse_transform(pca.transform(Xb.numpy())) - Xb.numpy()) ** 2).mean())
print(f"held-out reconstruction error with an 8-number code: autoencoder {ae_err:.4f}   PCA {pca_err:.4f}")
''', ns=G),
 h3('Variational autoencoders'),
 p('A <strong>VAE</strong> encodes each input as a distribution (a mean and a variance) rather than a point, and is trained to reconstruct well while keeping those '
   'distributions close to a standard normal. That makes the code space smooth, so sampling a random code and decoding it produces new, plausible data. '
   'The <strong>reparameterisation trick</strong> makes sampling differentiable:'),
 py('''
import torch
torch.manual_seed(0)
mu = torch.tensor([0.5, -1.0], requires_grad=True)
log_var = torch.tensor([-1.0, 0.2], requires_grad=True)
eps = torch.randn(2)                              # randomness kept outside the graph
z = mu + torch.exp(0.5 * log_var) * eps           # z ~ N(mu, sigma^2), differentiable in mu and log_var
kl = -0.5 * torch.sum(1 + log_var - mu ** 2 - log_var.exp())   # KL(N(mu, sigma^2) || N(0, 1))
(z.sum() + kl).backward()
r3 = lambda t: [round(v, 3) for v in t.tolist()]
print("z =", r3(z.detach()), " KL =", round(kl.item(), 3))
print("gradients reach mu and log_var:", r3(mu.grad), r3(log_var.grad))
'''),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('dl-generative', 'GANs and Diffusion Models', [
 table(['Family', 'How it generates', 'Strengths', 'Weaknesses'], [
  ['GAN', 'A generator makes samples; a discriminator tries to tell them from real data; they train against each other', 'Sharp samples, fast generation (one pass)', 'Unstable training, mode collapse'],
  ['VAE', 'Decode a sample from a smooth latent space', 'Stable training, meaningful latent space', 'Blurrier samples'],
  ['Diffusion', 'Start from noise and remove it step by step with a learned denoiser', 'State-of-the-art image, audio and video quality; stable training', 'Many steps per sample (reduced by distillation and better samplers)'],
  ['Autoregressive transformer', 'Predict the next token, append, repeat', 'Text and code; scales well', 'Sequential generation, cost grows with length'],
 ]),
 h3('The GAN objective in code'),
 py('''
import torch
from torch import nn
torch.manual_seed(0)
G_net = nn.Sequential(nn.Linear(4, 16), nn.ReLU(), nn.Linear(16, 2))       # noise -> fake 2-D point
D_net = nn.Sequential(nn.Linear(2, 16), nn.ReLU(), nn.Linear(16, 1))       # point -> real/fake logit
bce = nn.BCEWithLogitsLoss()
real = torch.randn(64, 2) * 0.3 + torch.tensor([2.0, 2.0])
fake = G_net(torch.randn(64, 4))
d_loss = bce(D_net(real), torch.ones(64, 1)) + bce(D_net(fake.detach()), torch.zeros(64, 1))   # discriminator step
g_loss = bce(D_net(fake), torch.ones(64, 1))      # generator step: make D call fakes real
print(f"one step: discriminator loss {d_loss.item():.3f}, generator loss {g_loss.item():.3f}")
'''),
 h3('Diffusion: how the forward noising process works'),
 p('Training a diffusion model needs noisy versions of each example at a random noise level t. They come from a closed form, '
   '<code>x_t = √ᾱ_t · x_0 + √(1 − ᾱ_t) · ε</code>, where ᾱ_t falls from 1 to near 0. The network learns to predict ε from x_t and t; generation runs the process backwards.'),
 py('''
import torch
T = 1000
betas = torch.linspace(1e-4, 0.02, T)                 # the linear schedule of the original DDPM paper
alpha_bar = torch.cumprod(1 - betas, dim=0)
for t in (0, 100, 250, 500, 999):
    signal, noise = alpha_bar[t].sqrt().item(), (1 - alpha_bar[t]).sqrt().item()
    print(f"t={t:>3}: x_t = {signal:.3f} * x_0 + {noise:.3f} * noise")
'''),
]))

# ------------------------------------------------------------------------------------------------ 13
S.append(('dl-transfer', 'Transfer Learning and Fine-Tuning', [
 p('Transfer learning reuses a network trained on a large task as the starting point for a smaller one. Early layers learn general features (edges, word '
   'meanings) that carry over. Options, from cheapest to most flexible: use the frozen network as a feature extractor, fine-tune only the last layers, '
   'or fine-tune everything with a small learning rate. Parameter-efficient methods such as LoRA (covered with LLM fine-tuning) sit between the last two.'),
 py(SETUP + '''
# Source task: digits 0-4 (about 900 images). Target task: digits 5-9 with only 10 labelled examples per class.
tgt_idx = torch.cat([torch.nonzero(ytr == d).flatten()[:10] for d in range(5, 10)])
Xt_small, yt_small = Xtr[tgt_idx], ytr[tgt_idx] - 5
test_mask = yte >= 5
Xt_test, yt_test = Xte[test_mask], yte[test_mask] - 5

def train(model, X, y, epochs, lr=3e-3):
    opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=lr)
    for _ in range(epochs):
        opt.zero_grad()
        nn.functional.cross_entropy(model(X), y).backward()
        opt.step()
    return model

def accuracy(model):
    model.eval()
    with torch.no_grad():
        return (model(Xt_test).argmax(1) == yt_test).float().mean().item()

torch.manual_seed(0)
source = train(SmallCNN(), Xtr[ytr < 5], ytr[ytr < 5], epochs=150)        # pre-train on 0-4

def variant(kind, seed):
    torch.manual_seed(seed)
    m = SmallCNN()
    if kind != "from scratch":
        m.features.load_state_dict(source.features.state_dict())
    if kind == "frozen pretrained features":
        for p in m.features.parameters():
            p.requires_grad = False
    m.head = nn.Linear(128, 5)
    return accuracy(train(m, Xt_small, yt_small, epochs=200, lr=1e-3 if kind == "fine-tune all layers" else 3e-3))

for kind in ("from scratch", "frozen pretrained features", "fine-tune all layers"):
    scores = [variant(kind, seed) for seed in range(3)]
    print(f"{kind:<27} test accuracy over 3 seeds: {[round(x, 3) for x in scores]}  mean {sum(scores) / 3:.3f}")
''', ns=G),
 p('Here transfer <strong>hurts</strong>: training from scratch on 50 images beats both pretrained variants. This is <strong>negative transfer</strong>. The source '
   'task is small and narrow (five digit classes, about 900 tiny images), so its features are specialised to those shapes rather than general. Transfer pays off '
   'when the source is large and broad: ImageNet-scale vision models, or language models pre-trained on trillions of tokens, whose features are general enough '
   'for almost any downstream task. Always keep a from-scratch or simple baseline to check that the pretrained start is actually helping.'),
]))

# ------------------------------------------------------------------------------------------------ 14
S.append(('dl-tensorflow', 'PyTorch and TensorFlow', [
 table(['', 'PyTorch', 'TensorFlow / Keras'], [
  ['Style', 'Python-first, explicit training loop', 'High-level <code>model.fit</code>; Keras 3 also runs on JAX and PyTorch backends'],
  ['Research and LLMs', 'Dominant: Hugging Face, most papers and open models', 'Less common for new LLM work'],
  ['Deployment', 'TorchScript or <code>torch.export</code>, ONNX, TorchServe, vLLM for LLMs', 'SavedModel, TF Serving, TFLite for mobile'],
  ['Compilation', '<code>torch.compile</code>', 'XLA (<code>jit_compile=True</code>)'],
 ]),
 p('The same digits MLP in Keras, for comparison:'),
 pre('''
import keras
model = keras.Sequential([
    keras.Input(shape=(8, 8)),
    keras.layers.Flatten(),
    keras.layers.Dense(128, activation="relu"),
    keras.layers.Dropout(0.2),
    keras.layers.Dense(10),
])
model.compile(optimizer="adamw", loss=keras.losses.SparseCategoricalCrossentropy(from_logits=True), metrics=["accuracy"])
model.fit(X_train, y_train, epochs=15, batch_size=64, validation_split=0.1)
'''),
 note('Not executed here: TensorFlow and Keras are not installed in the environment that generates this guide. The code follows the Keras 3 API.'),
]))

# ------------------------------------------------------------------------------------------------ 15
S.append(('dl-gpu', 'GPUs, Memory and Mixed-Precision Training', [
 p('GPUs run thousands of multiply-adds in parallel, which is what matrix multiplications need. Training is usually limited by <strong>memory</strong> before compute. '
   'For full training with Adam in mixed precision, a common rule of thumb is about 16 bytes per parameter before activations: 2 for 16-bit weights, '
   '2 for 16-bit gradients, and 12 for the optimiser\'s 32-bit master weights and two moment estimates.'),
 py('''
def training_memory_gb(params, bytes_per_param=16):
    return params * bytes_per_param / 1e9

def inference_memory_gb(params, bytes_per_param):
    return params * bytes_per_param / 1e9

for name, n in [("ResNet-50", 25.6e6), ("BERT-base", 110e6), ("7B LLM", 7e9), ("70B LLM", 70e9)]:
    print(f"{name:<10} train (Adam, mixed precision) ~{training_memory_gb(n):>8,.1f} GB   "
          f"inference weights: bf16 {inference_memory_gb(n, 2):>6,.1f} GB, int4 {inference_memory_gb(n, 0.5):>5,.1f} GB")
'''),
 note('Activations, the KV cache for LLM inference, and framework overhead come on top. Techniques that cut memory: mixed precision, gradient checkpointing '
      '(recompute activations), sharding optimiser state across GPUs (ZeRO, FSDP), quantisation and parameter-efficient fine-tuning.'),
 h3('Mixed precision'),
 p('Mixed precision runs most operations in 16-bit (bfloat16 or float16) for speed and memory, and keeps sensitive ones (reductions, the master weights) in 32-bit. '
   'bfloat16 has the same range as float32 and needs no loss scaling; float16 does, to stop small gradients underflowing to zero. The example uses autocast on the CPU.'),
 py('''
import torch
torch.manual_seed(0)
a, b = torch.randn(256, 256), torch.randn(256, 256)
with torch.autocast(device_type="cpu", dtype=torch.bfloat16):
    c = a @ b
exact = a @ b
print("dtype inside autocast:", c.dtype)
print(f"relative error vs float32: {((c.float() - exact).norm() / exact.norm()).item():.4f}")
print("float16 max:", torch.finfo(torch.float16).max, "  bfloat16 max:", f"{torch.finfo(torch.bfloat16).max:.3g}")
'''),
 pre('''
# On a GPU the training step looks like this (bfloat16 needs no GradScaler):
for xb, yb in loader:
    xb, yb = xb.cuda(non_blocking=True), yb.cuda(non_blocking=True)
    optimizer.zero_grad(set_to_none=True)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
        loss = loss_fn(model(xb), yb)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    optimizer.step()
'''),
 note('Not executed here: the generation environment has no GPU. The CPU autocast example above shows the same mechanism.'),
]))

# ------------------------------------------------------------------------------------------------ 16
S.append(('dl-troubleshooting', 'Troubleshooting Training', [
 p('The first check for any new model: can it <strong>overfit one small batch</strong>? If it cannot drive the loss near zero on 32 examples, there is a bug '
   '(wrong labels, a detached graph, a missing <code>zero_grad</code>, a wrong loss), not a capacity problem.'),
 py('''
torch.manual_seed(0)
xb, yb = Xtr[:32], ytr[:32]
model = SmallCNN()
opt = torch.optim.Adam(model.parameters(), lr=1e-2)
for step in range(1, 201):
    opt.zero_grad()
    loss = nn.functional.cross_entropy(model(xb), yb)
    loss.backward()
    opt.step()
    if step in (1, 50, 100, 200):
        print(f"step {step:>3}: loss {loss.item():.4f}")
''', ns=G),
 table(['Symptom', 'Likely causes', 'What to try'], [
  ['Loss is NaN or explodes', 'Learning rate too high; log(0) or division by zero; float16 overflow', 'Lower the rate, clip gradients, use bf16 or loss scaling, check inputs for NaN'],
  ['Loss does not move', 'Learning rate too low; frozen or detached parameters; dead ReLUs; wrong labels', 'Overfit one batch; print gradient norms per layer'],
  ['Training loss falls, validation rises', 'Overfitting', 'More data or augmentation, dropout, weight decay, early stopping, smaller model'],
  ['Validation better than training', 'Dropout and augmentation active only in training', 'Normal; compare in eval mode'],
  ['Accuracy stuck at the majority class', 'Imbalance; wrong loss; softmax applied twice', 'Class weights, check the loss input is logits'],
  ['Good offline, poor in production', 'Different preprocessing; model left in train mode; drift', 'One preprocessing function for both; <code>model.eval()</code>; monitor inputs'],
  ['GPU out of memory', 'Batch or sequence too long; activations kept', 'Smaller batch with gradient accumulation, checkpointing, mixed precision'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 17
S.append(('dl-interview', 'Interview Questions', [
 *F.qas([
  ('Why do neural networks need non-linear activations?',
   'Without them, any stack of linear layers equals a single linear layer (a product of matrices is a matrix), so depth adds nothing. Non-linearities let '
   'networks represent curved decision boundaries such as XOR.'),
  ('Explain backpropagation in two sentences.',
   'It applies the chain rule from the loss backwards through the network, multiplying local derivatives layer by layer and reusing the values stored in the '
   'forward pass. That gives the gradient for every parameter at roughly the cost of one more forward pass.'),
  ('What causes vanishing gradients and how do you fix them?',
   'Repeated multiplication by small factors: saturating activations (sigmoid, tanh), poor initialisation, long recurrent chains. Fixes: ReLU or GELU, He or '
   'Xavier initialisation, normalisation layers, residual connections, gated RNNs or attention.'),
  ('BatchNorm versus LayerNorm?',
   'BatchNorm normalises each feature across the batch, so it depends on batch statistics and behaves differently at inference. LayerNorm normalises each example '
   'across its features, independent of batch size, which suits variable-length sequences and transformers.'),
  ('Why is Adam usually the default, and why AdamW for transformers?',
   'Adam adapts the step per parameter using gradient moments, so it is robust to scaling and needs less tuning. AdamW decouples weight decay from the adaptive '
   'update, which regularises correctly; with Adam, L2 decay is rescaled by the adaptive denominator.'),
  ('What does dropout do at inference?',
   'Nothing. In training it zeroes random activations and scales the rest by 1/(1−p); at inference all units are used. Forgetting model.eval() keeps dropout on.'),
  ('Why use BCEWithLogitsLoss instead of a sigmoid followed by BCELoss?',
   'It combines both in a numerically stable form (log-sum-exp), avoiding log(0) and overflow for large logits.'),
  ('Your loss is NaN after 1,000 steps. How do you debug it?',
   'Log the loss and gradient norm each step to find the first bad step; check inputs and labels for NaN or extreme values; lower the learning rate; clip '
   'gradients; look for log or division of zero in custom code; with float16, use loss scaling or bf16.'),
  ('Why do CNNs need fewer parameters than dense networks for images?',
   'Weight sharing: one small filter is reused at every position, and each output depends only on a local neighbourhood. Dense layers connect every pixel to every unit.'),
  ('When would you still use an LSTM instead of a transformer?',
   'Small on-device or streaming models with tight memory, where processing one step at a time with a fixed-size state is an advantage, and long sequences where '
   'attention\'s quadratic cost is not affordable and accuracy needs are modest.'),
  ('How much GPU memory does full fine-tuning of a 7B model with Adam need?',
   'Roughly 16 bytes per parameter with mixed precision: about 112 GB before activations, so it needs several GPUs or sharding. LoRA or QLoRA, or inference only '
   '(about 14 GB in bf16, under 4 GB in int4) need far less.'),
  ('What is the reparameterisation trick?',
   'Writing a sample as z = μ + σ·ε with ε drawn from a fixed N(0, 1), so the randomness sits outside the computation graph and gradients flow to μ and σ. VAEs need it.'),
  ('Diffusion models versus GANs?',
   'GANs train a generator against a discriminator: fast sampling, unstable training, mode collapse. Diffusion models learn to remove noise step by step: stable '
   'training and better coverage of the data distribution, but many network evaluations per sample unless distilled.'),
  ('What is the first check you run on a new training pipeline?',
   'Overfit one small batch. If the loss cannot reach near zero, the pipeline has a bug (data, labels, loss, gradient flow) and tuning will not help.'),
  ('Why does transfer learning work, and when can it hurt?',
   'Features learned on a large related task (edges, syntax) are reusable, so a small labelled set is enough to adapt. It can hurt when the source and target domains '
   'differ a lot (negative transfer) or when fine-tuning with a high learning rate destroys the pretrained features.'),
 ]),
]))


def sections():
    return S
