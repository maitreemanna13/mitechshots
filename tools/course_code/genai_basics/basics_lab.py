"""Lab: one task, four approaches. Run: python basics_lab.py"""
import random

import basics as B

train, test = B.make_data(400, seed=1), B.make_data(200, seed=2)
gold = [l for _, l in test]
print('Data: %d training and %d test messages from templates; %d hand-written unseen messages'
      % (len(train), len(test), len(B.UNSEEN)))

vocab = B.Vocab([t for t, _ in train])
X, Y = vocab.bag([t for t, _ in train]), B.one_hot([l for _, l in train])
W, b = B.train_logreg(X, Y)
mlp = B.train_mlp(X, Y)


def predict_all(texts):
    Xs = vocab.bag(texts)
    return {'rules': [B.rule_predict(t) for t in texts],
            'logistic regression': [B.CLASSES[i] for i in (Xs @ W + b).argmax(1)],
            'neural network (1 hidden layer)': [B.CLASSES[i] for i in B.mlp_predict(mlp, Xs).argmax(1)]}


print('\n1. Accuracy')
seen = predict_all([t for t, _ in test])
unseen_texts, unseen_gold = [t for t, _ in B.UNSEEN], [l for _, l in B.UNSEEN]
unseen = predict_all(unseen_texts)
sizes = {'rules': sum(len(w) for _, w in B.RULES), 'logistic regression': B.n_params(W, b),
         'neural network (1 hidden layer)': B.n_params(*mlp)}
for name in seen:
    print('   %-32s test %.3f   unseen wording %.3f   size %d %s'
          % (name, B.accuracy(seen[name], gold), B.accuracy(unseen[name], unseen_gold), sizes[name],
             'keywords' if name == 'rules' else 'weights'))
print('   vocabulary learned from training:', len(vocab.index), 'words')

print('\n2. Unseen wording, message by message')
for i, (text, label) in enumerate(B.UNSEEN):
    print('   %-46s %-10s rules=%-10s logreg=%-10s nn=%s' % (text, label, unseen['rules'][i],
          unseen['logistic regression'][i], unseen['neural network (1 hidden layer)'][i]))
known = [t for t in B.tokens(B.UNSEEN[4][0]) if t in vocab.index]
print('   words of "%s" the models know: %s' % (B.UNSEEN[4][0], known))
probs = B.mlp_predict(mlp, vocab.bag([B.UNSEEN[4][0]]))[0]
print('   yet the network still answers: %s with probability %.2f (no known words, an answer anyway; only the low probability hints at it)'
      % (B.CLASSES[probs.argmax()], probs.max()))

print('\n3. Generative: a bigram model predicts the next word')
lm = B.Bigram([t for t, _ in train])
print('   P(next | "connection"):', {w: round(p, 2) for w, p in lm.next_probs('connection').items()})
print('   P(next | "access"):    ', {w: round(p, 2) for w, p in lm.next_probs('access').items()})
for temp in (0.2, 1.0, 2.0):
    rng = random.Random(7)
    print('   temperature %.1f:' % temp)
    for _ in range(3):
        print('     ' + lm.generate(rng, temp))
real = {t for t, _ in train}
rng = random.Random(7)
samples = [lm.generate(rng, 1.0) for _ in range(200)]
novel = [s for s in samples if s not in real]
print('   of 200 samples at temperature 1.0, %d are not in the training data, e.g. "%s"'
      % (len(novel), sorted(novel)[0]))
