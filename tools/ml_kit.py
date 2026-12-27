"""Shared helpers for the Data Science & ML guides (ml_cards.py): interview questions in the guide's question style, and figures
drawn with matplotlib from the same data the examples use (embedded as PNG, so they need no JavaScript)."""
import html
from adv_common import fig_img, p, note

# colours that read on the white figure background in both site themes
C1, C2, C3, C4, GREY = '#2563eb', '#d97706', '#059669', '#be185d', '#6b7280'


def qas(pairs, start=1):
    """Interview questions in the guide question style (the guide build gives each an id and a bookmark button)."""
    out = []
    for n, (q, a) in enumerate(pairs, start):
        out.append('<div style="background: #efe3d2; border-radius: 16px; padding: 18px 22px; margin: 0 0 14px;">'
                   f'<div style="font-size: 16px; font-weight: 700; line-height: 1.5;"><span style="color: #a9471f; margin-right: 6px;">Q{n}.</span>{q}</div>'
                   f'<div style="font-size: 15px; line-height: 1.7; color: #66594a; margin-top: 8px;">{a}</div></div>')
    return out


def _plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.facecolor': 'white',
                         'axes.facecolor': 'white', 'axes.titleweight': 'bold'})
    return plt


def figure(fig, alt, caption):
    plt = _plt()
    img = fig_img(fig, alt)
    plt.close(fig)
    return img + f'<p style="font-size: 15px; color: #66594a;">{caption}</p>'


def similarity_figure():
    import numpy as np
    plt = _plt()
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    q, s, o = np.array([1, 1]), np.array([2, 2.05]), np.array([1, 0.0])
    for v, c, lbl in [(q, C1, 'query'), (s, C2, 'doc_short (same direction, longer)'), (o, C3, 'doc_other')]:
        ax.annotate('', xy=v, xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=c, lw=2.2))
        ax.plot([], [], color=c, lw=2.2, label=lbl)
    ax.set_xlim(-0.2, 2.4); ax.set_ylim(-0.2, 2.4); ax.set_aspect('equal'); ax.legend(loc='upper left', frameon=False, fontsize=9)
    ax.set_title('Cosine compares angles; Euclidean compares end points')
    return figure(fig, 'Three arrows from the origin: the query and doc_short point the same way, doc_other points along the x axis.',
                  'Cosine similarity of the query and doc_short is about 1 (same angle) even though their end points are far apart, '
                  'which is what Euclidean distance measures.')


def pca_figure():
    import numpy as np
    plt = _plt()
    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    data = np.column_stack([x, 0.8 * x + rng.normal(scale=0.3, size=500)])
    c = data - data.mean(axis=0)
    vals, vecs = np.linalg.eigh(np.cov(c, rowvar=False))
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    ax.scatter(c[:, 0], c[:, 1], s=6, color=GREY, alpha=.5)
    for val, vec, col, name in zip(vals[::-1], vecs.T[::-1], (C1, C2), ('PC1', 'PC2')):
        end = vec * 2 * np.sqrt(val)
        ax.annotate('', xy=end, xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=col, lw=2.5))
        ax.text(*(end * 1.12), f'{name} (λ={val:.2f})', color=col, fontweight='bold')
    ax.set_aspect('equal'); ax.set_xlabel('feature 1 (centred)'); ax.set_ylabel('feature 2 (centred)')
    ax.set_title('Eigenvectors of the covariance matrix')
    return figure(fig, 'Scatter of correlated points with two arrows: a long one along the diagonal and a short one across it.',
                  'The first eigenvector points along the direction of greatest spread; its eigenvalue is the variance in that direction.')


def distributions_figure():
    import numpy as np
    from math import comb, exp, factorial
    plt = _plt()
    fig, axes = plt.subplots(1, 3, figsize=(9, 2.8))
    xs = np.linspace(-4, 4, 200)
    axes[0].plot(xs, np.exp(-xs ** 2 / 2) / np.sqrt(2 * np.pi), color=C1, lw=2); axes[0].set_title('Normal (0, 1)')
    k = np.arange(0, 21)
    axes[1].bar(k, [comb(20, i) * .3 ** i * .7 ** (20 - i) for i in k], color=C2); axes[1].set_title('Binomial (n=20, p=0.3)')
    k2 = np.arange(0, 16)
    axes[2].bar(k2, [exp(-4) * 4 ** i / factorial(i) for i in k2], color=C3); axes[2].set_title('Poisson (λ=4)')
    for a in axes:
        a.set_yticks([])
    fig.tight_layout()
    return figure(fig, 'Three panels: a bell curve, a binomial bar chart peaking at 6, and a Poisson bar chart peaking near 4.',
                  'A continuous distribution (normal) and two count distributions (binomial with a fixed number of tries, Poisson with a rate).')


def gd_figure(G):
    """Loss curves for the learning rates in the gradient descent example (uses its train() function)."""
    import numpy as np
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for lr, col in [(0.001, C2), (0.02, C1), (0.028, C4)]:
        hist = np.array(G['train'](lr, 80)[2])
        ax.plot(np.arange(1, 81), np.clip(hist, None, 1e4), color=col, lw=2, label=f'lr={lr}')
    ax.set_yscale('log'); ax.set_xlabel('step'); ax.set_ylabel('mean squared error (log scale)')
    ax.legend(frameon=False); ax.set_title('Loss curves for three learning rates')
    return figure(fig, 'Loss curves on a log scale: lr 0.001 falls slowly, lr 0.02 falls fast and flattens, lr 0.028 zigzags while it falls.',
                  'Too small a learning rate wastes steps; a good one falls quickly then flattens; just under the stability limit (about 0.029 for this data) the weights zigzag and the loss falls unevenly; above it, it diverges.')


def bias_variance_figure():
    """Polynomial fits of degree 1, 4 and 15 to the same noisy sine data as the example."""
    import numpy as np
    from sklearn.linear_model import LinearRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    plt = _plt()
    rng = np.random.default_rng(3)
    x = np.sort(rng.uniform(0, 1, 40)).reshape(-1, 1)
    y = np.sin(2 * np.pi * x).ravel() + rng.normal(0, 0.25, 40)
    grid = np.linspace(0, 1, 300).reshape(-1, 1)
    fig, axes = plt.subplots(1, 3, figsize=(9, 2.8), sharey=True)
    for ax, d, title in zip(axes, (1, 4, 15), ('degree 1: underfits', 'degree 4: about right', 'degree 15: overfits')):
        m = make_pipeline(PolynomialFeatures(d), StandardScaler(), LinearRegression()).fit(x, y)
        ax.scatter(x, y, s=10, color=GREY)
        ax.plot(grid, np.sin(2 * np.pi * grid), color=C3, lw=1.2, ls='--')
        ax.plot(grid, np.clip(m.predict(grid), -2, 2), color=C1, lw=2)
        ax.set_title(title); ax.set_ylim(-2, 2); ax.set_xticks([])
    fig.tight_layout()
    return figure(fig, 'Three panels fitting noisy points: a straight line, a smooth curve close to the dashed true curve, and a wiggly curve through every point.',
                  'Dashed: the true function. Solid: the fitted model. The degree-15 model passes close to the training points but swings wildly between them.')


def clusters_figure(G):
    """The three clusterings of the two-moons data from the example."""
    plt = _plt()
    Xm, results = G['Xm'], G['results']
    fig, axes = plt.subplots(1, 3, figsize=(9, 2.8))
    palette = [C1, C2, C4, GREY]
    for ax, (name, labels) in zip(axes, results.items()):
        cols = [palette[l] if l >= 0 else '#111827' for l in labels]
        ax.scatter(Xm[:, 0], Xm[:, 1], s=6, c=cols)
        ax.set_title(name, fontsize=9); ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    return figure(fig, 'Two interleaved half-moons coloured by three algorithms: K-Means cuts them straight across, the other two separate the moons.',
                  'K-Means assumes round clusters and cuts the moons in half; single-linkage and DBSCAN follow the shapes (DBSCAN marks any noise points in black).')


def activations_figure():
    import numpy as np
    from math import erf, sqrt
    plt = _plt()
    x = np.linspace(-4, 4, 300)
    gelu = np.array([v * 0.5 * (1 + erf(v / sqrt(2))) for v in x])
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for y, c, n in [(np.maximum(x, 0), C1, 'ReLU'), (1 / (1 + np.exp(-x)), C2, 'Sigmoid'), (np.tanh(x), C3, 'Tanh'), (gelu, C4, 'GELU')]:
        ax.plot(x, y, color=c, lw=2, label=n)
    ax.axhline(0, color=GREY, lw=.6); ax.axvline(0, color=GREY, lw=.6)
    ax.set_ylim(-1.5, 4); ax.legend(frameon=False); ax.set_title('Activation functions')
    return figure(fig, 'Four curves: ReLU is flat then a straight line; sigmoid and tanh are S-shaped and flatten at both ends; GELU is close to ReLU but smooth near zero.',
                  'Sigmoid and tanh flatten out at both ends, so their gradients vanish for large inputs; ReLU and GELU keep a slope for positive inputs.')


def train_curve_figure(G):
    """Training and validation loss from the early-stopping example."""
    import numpy as np
    plt = _plt()
    h = np.array(G['history'])
    best = int(h[:, 1].argmin())
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.plot(np.arange(1, len(h) + 1), h[:, 0], color=C1, lw=2, label='training loss')
    ax.plot(np.arange(1, len(h) + 1), h[:, 1], color=C2, lw=2, label='validation loss')
    ax.axvline(best + 1, color=GREY, ls='--', lw=1); ax.text(best + 3, h[:, 1].max() * 0.9, 'best validation loss', color=GREY)
    ax.set_xlabel('epoch'); ax.set_ylabel('binary cross-entropy'); ax.legend(frameon=False); ax.set_title('Loss curves with early stopping')
    return figure(fig, 'Training loss keeps falling while validation loss falls, reaches a minimum and then rises; a dashed line marks the minimum.',
                  'After the dashed line the network starts memorising the training noise: training loss keeps falling while validation loss rises. Early stopping keeps the weights from the dashed line.')


def attention_figure(G):
    """Heat maps of the full and causal attention weights from the NumPy example."""
    plt = _plt()
    toks = G['tokens']
    fig, axes = plt.subplots(1, 2, figsize=(7, 3))
    for ax, w, title in zip(axes, (G['weights'], G['causal']), ('Self-attention', 'Causal self-attention')):
        ax.imshow(w, cmap='Blues', vmin=0, vmax=1)
        for i in range(len(toks)):
            for j in range(len(toks)):
                ax.text(j, i, f'{w[i, j]:.2f}', ha='center', va='center', color='black' if w[i, j] < .6 else 'white', fontsize=9)
        ax.set_xticks(range(len(toks)), toks); ax.set_yticks(range(len(toks)), toks)
        ax.set_xlabel('key (attended to)'); ax.set_title(title)
    axes[0].set_ylabel('query (attending)')
    fig.tight_layout()
    return figure(fig, 'Two 3 by 3 grids of attention weights for the tokens the, cat, sat; in the causal grid the upper-right cells are zero.',
                  'Each row is one token\'s attention distribution and sums to 1. The causal mask zeroes everything above the diagonal, so no token can see the future.')


def positional_figure(G):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 3))
    im = ax.imshow(G['pe'].T, aspect='auto', cmap='RdBu', vmin=-1, vmax=1)
    ax.set_xlabel('position'); ax.set_ylabel('dimension'); ax.set_title('Sinusoidal positional encodings (16 dimensions)')
    fig.colorbar(im, ax=ax, fraction=.03)
    return figure(fig, 'A heat map with position on the x axis and dimension on the y axis: the top rows oscillate quickly, lower rows slowly.',
                  'Low dimensions change quickly with position and high ones slowly, like the hands of a clock, so every position gets a distinct pattern.')


def gpt_loss_figure(G):
    import numpy as np
    plt = _plt()
    l = np.array(G['losses'])
    smooth = np.convolve(l, np.ones(20) / 20, mode='valid')
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.plot(np.arange(1, len(l) + 1), l, color=C1, alpha=.3, lw=1, label='loss per step')
    ax.plot(np.arange(20, len(l) + 1), smooth, color=C1, lw=2, label='20-step average')
    ax.set_xlabel('training step'); ax.set_ylabel('cross-entropy'); ax.legend(frameon=False); ax.set_title('Training the tiny GPT')
    return figure(fig, 'A loss curve that drops steeply in the first hundred steps and then flattens near zero.',
                  'The loss falls from about ln(vocabulary size) towards zero as the model learns, and largely memorises, its small training text.')
