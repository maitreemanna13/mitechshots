"""Guide: Machine Learning Engineering (Data Science & ML track, module 2 of the GenAI Engineering masterclass).

Every example runs when the page is generated (scikit-learn, XGBoost, LightGBM, SHAP, SciPy, FastAPI test client) and its real
output is shown. The churn data set is synthetic, generated in the first example, so every result is reproducible.
"""
from adv_common import *
import ml_kit as F

S = []
G = py_shared('mleng')

# ------------------------------------------------------------------------------------------------ 1
S.append(('ml-types', 'Types of Machine Learning', [
 p('Machine learning builds a function from examples instead of writing the rules by hand. What kind of examples you have decides the kind of learning.'),
 table(['Type', 'Learns from', 'Typical tasks', 'Example'], [
  ['Supervised', 'Inputs with known answers (labels)', 'Classification, regression, ranking', 'Predict churn from usage; predict delivery time'],
  ['Unsupervised', 'Inputs only', 'Clustering, dimensionality reduction, anomaly detection', 'Segment customers; flag unusual transactions'],
  ['Semi-supervised', 'A few labels and many unlabelled inputs', 'Classification when labelling is expensive', 'Label 1% of support tickets, propagate to the rest'],
  ['Self-supervised', 'Labels made from the data itself', 'Pre-training', 'Predict the next token (how LLMs are pre-trained)'],
  ['Reinforcement', 'Rewards from acting in an environment', 'Sequential decisions', 'Bidding, robotics, RLHF for chat models'],
 ]),
 h3('The data set used in this guide'),
 p('A synthetic subscription business with 4,000 customers. The churn probability depends on tenure, contract, support tickets and a drop in usage, '
   'with noise and a non-linear effect, the way real churn data behaves. Because it is generated, you can rerun every example and get the same numbers.'),
 py('''
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
n = 4_000
df = pd.DataFrame({
    "tenure_months":   rng.integers(1, 72, n),
    "monthly_fee":     rng.choice([9.0, 29.0, 79.0], n, p=[.5, .35, .15]) + rng.normal(0, 2, n).round(2),
    "contract":        rng.choice(["monthly", "annual", "two_year"], n, p=[.55, .3, .15]),
    "support_tickets": rng.poisson(1.2, n),
    "usage_drop_pct":  np.clip(rng.normal(10, 15, n), -20, 90).round(1),
    "region":          rng.choice(["north", "south", "east", "west"], n),
})
logit = (-1.2 - 0.04 * df.tenure_months + 0.45 * df.support_tickets + 0.035 * df.usage_drop_pct
         + df.contract.map({"monthly": 1.0, "annual": -0.6, "two_year": -1.5})
         + 0.8 * (df.monthly_fee > 70) * (df.support_tickets >= 2))           # an interaction
df["churned"] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
df.loc[rng.random(n) < 0.05, "usage_drop_pct"] = np.nan                       # 5% missing, as in real logs
print(df.head().to_string())
print("rows:", len(df), " churn rate:", round(df.churned.mean(), 3), " missing usage:", df.usage_drop_pct.isna().sum())
''', ns=G),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('ml-splits', 'Train, Validation and Test Sets, Cross-Validation and Leakage', [
 table(['Split', 'Used for', 'Rule'], [
  ['Training', 'Fitting model parameters', 'Everything learned from data is learned here'],
  ['Validation', 'Choosing models and hyperparameters', 'Looked at many times, so its score is optimistic'],
  ['Test', 'One final, unbiased estimate', 'Looked at once, at the end'],
 ]),
 p('With little data, <strong>k-fold cross-validation</strong> replaces a single validation set: train on k−1 folds, score on the remaining one, repeat k times, average. '
   'Use <strong>stratified</strong> folds for classification so each fold keeps the class balance, <strong>grouped</strong> folds when one customer has many rows, and '
   '<strong>time-based</strong> splits when you will predict the future.'),
 py('''
from sklearn.model_selection import train_test_split

features = ["tenure_months", "monthly_fee", "contract", "support_tickets", "usage_drop_pct", "region"]
X, y = df[features], df["churned"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
print("train:", X_train.shape, " test:", X_test.shape,
      " churn rate train/test:", round(y_train.mean(), 3), round(y_test.mean(), 3))
''', ns=G),
 h3('Data leakage, demonstrated'),
 p('Leakage is when information that will not be available at prediction time reaches training. The most common form is fitting a preprocessing step on all rows before '
   'splitting. Below, the labels are pure noise, so honest accuracy must be about 50%. Selecting the "best" features on all data first reports far better than chance.'),
 py('''
import numpy as np
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

rng = np.random.default_rng(0)
noise_X = rng.normal(size=(200, 5_000))          # 5,000 random features
noise_y = rng.integers(0, 2, 200)                # random labels: nothing to learn

leaky_X = SelectKBest(f_classif, k=20).fit_transform(noise_X, noise_y)      # WRONG: selection saw every label
leaky = cross_val_score(LogisticRegression(max_iter=1000), leaky_X, noise_y, cv=5).mean()

honest_model = make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression(max_iter=1000))
honest = cross_val_score(honest_model, noise_X, noise_y, cv=5).mean()      # RIGHT: selection inside each fold
print(f"leaky accuracy:  {leaky:.2f}   <- looks like a great model")
print(f"honest accuracy: {honest:.2f}   <- the truth: random guessing")
'''),
 table(['Leakage source', 'Example', 'Prevention'], [
  ['Preprocessing on all rows', 'Scaler, imputer or feature selection fitted before the split', 'Put every step in a Pipeline'],
  ['Target leakage', '"refund_issued" used to predict churn; it happens after churn', 'For each feature ask: is it known at prediction time?'],
  ['Time leakage', 'Random split on time series; features computed with future data', 'Time-based splits; point-in-time feature joins'],
  ['Group leakage', 'The same customer in train and test', 'GroupKFold by customer'],
  ['Duplicate rows', 'Near-identical rows on both sides of the split', 'Deduplicate before splitting'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('ml-bias-variance', 'Bias, Variance, Overfitting and Regularisation', [
 p('<strong>Bias</strong> is error from a model too simple to capture the pattern (underfitting). <strong>Variance</strong> is error from a model so flexible that it fits '
   'the noise of one particular training set (overfitting). Total error is lowest in between. You see it by comparing training and validation scores.'),
 py('''
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

rng = np.random.default_rng(3)
x = np.sort(rng.uniform(0, 1, 40)).reshape(-1, 1)
y_true = np.sin(2 * np.pi * x).ravel()
y_noisy = y_true + rng.normal(0, 0.25, 40)
x_val = np.linspace(0, 1, 200).reshape(-1, 1)
y_val = np.sin(2 * np.pi * x_val).ravel() + rng.normal(0, 0.25, 200)

for degree in (1, 4, 15):
    m = make_pipeline(PolynomialFeatures(degree), StandardScaler(), LinearRegression()).fit(x, y_noisy)
    tr, va = mean_squared_error(y_noisy, m.predict(x)), mean_squared_error(y_val, m.predict(x_val))
    verdict = {1: "underfits (high bias)", 4: "about right", 15: "overfits (high variance)"}[degree]
    print(f"degree {degree:>2}: train MSE {tr:.3f}  validation MSE {va:.3f}   {verdict}")
''', ns=G),
 F.bias_variance_figure(),
 h3('Regularisation pulls weights towards zero'),
 p('Regularisation adds a penalty on weight size to the loss: <strong>L2 (Ridge)</strong> shrinks all weights smoothly; <strong>L1 (Lasso)</strong> drives some exactly to zero, '
   'which also selects features. The strength (alpha in scikit-learn, or C = 1/strength in logistic regression and SVMs) is tuned on validation data.'),
 py('''
for alpha in (1e-6, 1e-3, 1e-1):
    m = make_pipeline(PolynomialFeatures(15), StandardScaler(), Ridge(alpha=alpha)).fit(x, y_noisy)
    va = mean_squared_error(y_val, m.predict(x_val))
    biggest = np.abs(m[-1].coef_).max()
    print(f"degree 15 + Ridge alpha={alpha:<6}: validation MSE {va:.3f}   largest weight {biggest:,.1f}")
''', ns=G),
 table(['Symptom', 'Diagnosis', 'What helps'], [
  ['Train and validation both poor', 'High bias', 'More features, a more flexible model, less regularisation'],
  ['Train good, validation poor', 'High variance', 'More data, regularisation, simpler model, early stopping, bagging'],
  ['Validation good, production poor', 'Leakage or drift', 'Audit features for leakage; compare training and live distributions'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('ml-pipelines', 'Pipelines and Feature Engineering', [
 p('A scikit-learn <code>Pipeline</code> chains preprocessing and a model into one object. It is fitted only on training data, applied identically at prediction time, '
   'and refitted inside every cross-validation fold, which removes most leakage and training/serving skew.'),
 py('''
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

numeric = ["tenure_months", "monthly_fee", "support_tickets", "usage_drop_pct"]
categorical = ["contract", "region"]

preprocess = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                      ("scale", StandardScaler())]), numeric),
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
])
logreg = Pipeline([("prep", preprocess), ("model", LogisticRegression(max_iter=1000))])
logreg.fit(X_train, y_train)
print("test ROC AUC:", round(roc_auc_score(y_test, logreg.predict_proba(X_test)[:, 1]), 3))
print("features after preprocessing:", len(logreg[:-1].get_feature_names_out()))
''', ns=G),
 h3('Feature engineering that usually pays off'),
 table(['Technique', 'Example on this data', 'Why'], [
  ['Ratios and rates', 'tickets per month of tenure', 'Normalises by exposure'],
  ['Interactions', 'premium plan × many tickets', 'Linear models cannot invent them'],
  ['Binning', 'tenure bands 0–6, 6–12, 12–24, 24+ months', 'Captures non-linear steps, robust to outliers'],
  ['Time windows', 'usage in the last 7 vs previous 30 days', 'Trends predict better than levels'],
  ['Missing indicators', 'usage_drop_pct was missing', 'Missingness itself is often predictive'],
  ['Target encoding', 'churn rate per postcode (cross-fitted)', 'High-cardinality categories without thousands of columns'],
 ]),
 py('''
def add_features(d):
    d = d.copy()
    d["tickets_per_month"] = d.support_tickets / d.tenure_months
    d["premium_and_unhappy"] = ((d.monthly_fee > 70) & (d.support_tickets >= 2)).astype(int)
    return d

numeric_plus = numeric + ["tickets_per_month", "premium_and_unhappy"]
preprocess_plus = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())]), numeric_plus),
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
])
logreg_plus = Pipeline([("prep", preprocess_plus), ("model", LogisticRegression(max_iter=1000))])
logreg_plus.fit(add_features(X_train), y_train)
auc = roc_auc_score(y_test, logreg_plus.predict_proba(add_features(X_test))[:, 1])
print("test ROC AUC with two engineered features:", round(auc, 3))
''', ns=G),
 h3('Feature selection'),
 table(['Method', 'How', 'Note'], [
  ['Filter', 'Univariate statistics (mutual information, chi², ANOVA F)', 'Fast; ignores interactions; must run inside the pipeline'],
  ['Wrapper', 'Recursive feature elimination with a model', 'Slower; can overfit the validation data'],
  ['Embedded', 'L1 regularisation, tree importances', 'Selection happens during training'],
  ['Permutation importance', 'Score drop when one feature is shuffled', 'Model-agnostic; measured on held-out data'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('ml-linear', 'Linear and Logistic Regression', [
 p('<strong>Linear regression</strong> predicts a number as a weighted sum of features. <strong>Logistic regression</strong> passes that sum through the sigmoid to get a probability '
   'for a yes/no outcome, and is trained by minimising log loss. Both are fast, explainable through their weights, and the baseline every other model must beat.'),
 py('''
import numpy as np
coefs = logreg[-1].coef_.ravel()
names = logreg[:-1].get_feature_names_out()
for name, c in sorted(zip(names, coefs), key=lambda t: -abs(t[1]))[:6]:
    print(f"{name:<34} {c:+.3f}  odds x{np.exp(c):.2f} per unit")
''', ns=G),
 p('Each weight is the change in log-odds for a one-unit change in that (standardised) feature. A positive weight raises churn risk. Weights are comparable only because the features were standardised.'),
 table(['Strengths', 'Weaknesses'], [
  ['Fast to train and serve; works with little data', 'Misses non-linear effects and interactions unless you add them'],
  ['Weights explain the model; well-calibrated probabilities', 'Sensitive to outliers and correlated features'],
  ['Strong baseline for text with TF-IDF features', 'Needs scaling and encoding'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('ml-trees', 'Decision Trees, Random Forests and Gradient Boosting', [
 p('A <strong>decision tree</strong> splits the data with yes/no questions such as "tenure < 8 months?", choosing each split to make the groups as pure as possible '
   '(Gini impurity or entropy). One deep tree overfits; ensembles fix that.'),
 table(['Ensemble', 'Idea', 'Effect'], [
  ['Random Forest (bagging)', 'Many deep trees on bootstrap samples and random feature subsets; average their votes', 'Reduces variance; robust defaults; little tuning'],
  ['Gradient boosting', 'Shallow trees added one at a time, each fitting the errors of the ones before', 'Reduces bias; usually the most accurate on tables; needs tuning'],
  ['XGBoost, LightGBM, CatBoost', 'Optimised gradient boosting: histogram splits, regularisation, native missing values', 'Fast on millions of rows; LightGBM grows leaf-wise, CatBoost handles categories natively'],
 ]),
 py('''
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.preprocessing import OrdinalEncoder
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

# trees need no scaling; ordinal-encode the categories and let models handle missing values
tree_prep = ColumnTransformer([("cat", OrdinalEncoder(), categorical)], remainder="passthrough")
candidates = {
    "Decision tree (depth 4)": DecisionTreeClassifier(max_depth=4, random_state=0),
    "Decision tree (no limit)": DecisionTreeClassifier(random_state=0),
    "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=0, n_jobs=1),
    "HistGradientBoosting": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=0),
    "XGBoost": XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=0, n_jobs=1),
    "LightGBM": LGBMClassifier(n_estimators=300, num_leaves=15, learning_rate=0.05, random_state=0, verbose=-1, n_jobs=1),
}
X_train_t = X_train.copy(); X_test_t = X_test.copy()
X_train_t["usage_drop_pct"] = X_train_t["usage_drop_pct"].fillna(-999)   # sklearn RF needs no NaN; boosters accept it
X_test_t["usage_drop_pct"] = X_test_t["usage_drop_pct"].fillna(-999)
tree_models = {}
for name, model in candidates.items():
    pipe = Pipeline([("prep", tree_prep), ("model", model)]).fit(X_train_t, y_train)
    tree_models[name] = pipe
    train_auc = roc_auc_score(y_train, pipe.predict_proba(X_train_t)[:, 1])
    test_auc = roc_auc_score(y_test, pipe.predict_proba(X_test_t)[:, 1])
    print(f"{name:<26} train AUC {train_auc:.3f}   test AUC {test_auc:.3f}")
''', ns=G),
 p('The unlimited tree scores almost perfectly on training data and worst on test data: textbook overfitting. The ensembles close the gap. On this data, which was generated '
   'from a mostly linear formula, logistic regression is as good as the boosters, which is why you always keep the simple baseline in the comparison.'),
 h3('Key boosting hyperparameters'),
 table(['Parameter', 'Effect', 'Typical range'], [
  ['n_estimators with learning_rate', 'More, smaller steps generalise better but train longer', '100–5,000 trees; 0.01–0.1; use early stopping'],
  ['max_depth / num_leaves', 'Tree complexity; the main overfitting control', 'depth 3–8; 15–255 leaves'],
  ['subsample, colsample_bytree', 'Row and feature sampling per tree', '0.6–1.0'],
  ['min_child_weight / min_data_in_leaf', 'Minimum data in a leaf', 'Raise when overfitting'],
  ['reg_lambda, reg_alpha', 'L2 and L1 penalties on leaf weights', '0–10'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('ml-svm-knn-nb', 'Support Vector Machines, K-Nearest Neighbours and Naive Bayes', [
 table(['Algorithm', 'Idea', 'Good for', 'Watch out for'], [
  ['SVM', 'Finds the boundary with the widest margin; kernels (RBF) bend it', 'Medium data, many features, clear margins', 'Scales poorly beyond ~100k rows; needs scaling; no native probabilities'],
  ['K-Nearest Neighbours', 'Predicts from the k most similar training rows', 'Small data, recommendations, a sanity baseline', 'Slow predictions on big data; needs scaling; suffers in high dimensions'],
  ['Naive Bayes', 'Bayes\' theorem with independent features', 'Text classification, very fast baselines', 'Probabilities are poorly calibrated'],
 ]),
 py('''
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

others = {
    "SVM (RBF kernel)": SVC(C=1.0, kernel="rbf", probability=True, random_state=0),
    "KNN (k=25)": KNeighborsClassifier(n_neighbors=25),
    "Gaussian Naive Bayes": GaussianNB(),
}
dense_prep = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
    ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
])
for name, model in others.items():
    pipe = Pipeline([("prep", dense_prep), ("model", model)]).fit(X_train, y_train)
    tree_models[name] = pipe
    print(f"{name:<22} test AUC {roc_auc_score(y_test, pipe.predict_proba(X_test)[:, 1]):.3f}")
''', ns=G),
 h3('Why scaling matters for distance-based models'),
 py('''
unscaled = Pipeline([("prep", ColumnTransformer([("num", SimpleImputer(strategy="median"), numeric)])),
                     ("model", KNeighborsClassifier(n_neighbors=25))]).fit(X_train, y_train)
scaled = Pipeline([("prep", ColumnTransformer([("num", Pipeline([("i", SimpleImputer(strategy="median")), ("s", StandardScaler())]), numeric)])),
                   ("model", KNeighborsClassifier(n_neighbors=25))]).fit(X_train, y_train)
for name, m in [("KNN without scaling", unscaled), ("KNN with scaling", scaled)]:
    print(f"{name:<20} test AUC {roc_auc_score(y_test, m.predict_proba(X_test)[:, 1]):.3f}")
''', ns=G),
 p('Without scaling, distance is dominated by the feature with the biggest numbers (monthly fee and tenure), and the useful but small-valued features barely count.'),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('ml-compare', 'Algorithm Comparison and Model Selection', [
 p('Compare models with the same cross-validation folds and the metric the business cares about. Then weigh accuracy against cost, latency and explainability.'),
 py('''
from sklearn.model_selection import StratifiedKFold, cross_val_score

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
X_cv = X_train.copy()
X_cv["usage_drop_pct"] = X_cv["usage_drop_pct"].fillna(-999)
to_compare = {
    "Logistic regression": logreg,
    "Random forest": tree_models["Random forest"],
    "LightGBM": tree_models["LightGBM"],
    "XGBoost": tree_models["XGBoost"],
    "KNN (k=25)": tree_models["KNN (k=25)"],
    "Gaussian Naive Bayes": tree_models["Gaussian Naive Bayes"],
}
rows = []
for name, model in to_compare.items():
    data = X_cv if name in ("Random forest", "LightGBM", "XGBoost") else X_train
    scores = cross_val_score(model, data, y_train, cv=cv, scoring="roc_auc")
    rows.append((scores.mean(), scores.std(), name))
for mean, std, name in sorted(rows, reverse=True):
    print(f"{name:<22} ROC AUC {mean:.3f} ± {std:.3f}")
''', ns=G),
 p('Logistic regression leads here because the data was generated from a mostly linear formula; the next four are within about one standard deviation of each other, '
   'so their order is not meaningful. On real data with strong interactions, tuned gradient boosting usually wins. Either way, differences smaller than the spread across '
   'folds are noise, and when models tie, the simplest one that meets the target wins.'),
 table(['Algorithm', 'Data size', 'Needs scaling', 'Handles missing', 'Explainability', 'Training speed', 'Typical use'], [
  ['Linear / logistic regression', 'Any', 'Yes', 'No', 'High (weights)', 'Very fast', 'Baselines, regulated scoring, text'],
  ['Decision tree', 'Small–medium', 'No', 'Some implementations', 'High (rules)', 'Fast', 'Explainable rules'],
  ['Random forest', 'Small–large', 'No', 'Recent scikit-learn', 'Medium', 'Medium', 'Robust default'],
  ['Gradient boosting (XGBoost, LightGBM)', 'Medium–very large', 'No', 'Yes', 'Medium (SHAP)', 'Fast with histograms', 'Most tabular problems'],
  ['SVM', 'Small–medium', 'Yes', 'No', 'Low', 'Slow on big data', 'High-dimensional, medium data'],
  ['KNN', 'Small', 'Yes', 'No', 'Medium (neighbours)', 'None (lazy)', 'Baselines, similarity'],
  ['Naive Bayes', 'Any', 'No', 'No', 'Medium', 'Very fast', 'Text, streaming baselines'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('ml-evaluation', 'Evaluation Metrics', [
 table(['Metric', 'Question it answers', 'Use when'], [
  ['Accuracy', 'What share of predictions are right?', 'Balanced classes and equal error costs only'],
  ['Precision', 'Of the rows flagged, how many are positive?', 'False alarms are expensive (manual review)'],
  ['Recall', 'Of the real positives, how many did we catch?', 'Misses are expensive (fraud, disease)'],
  ['F1', 'Harmonic mean of precision and recall', 'One number for an imbalanced problem at a fixed threshold'],
  ['ROC AUC', 'How well are positives ranked above negatives?', 'Comparing rankers, independent of threshold'],
  ['PR AUC (average precision)', 'Precision across recall levels', 'Rare positives: more honest than ROC AUC'],
  ['Log loss, Brier score', 'Are the probabilities right?', 'Probabilities drive decisions (pricing, expected value)'],
  ['MAE, RMSE, MAPE', 'Regression error in units, penalising large errors, or in %', 'Forecasts, estimates'],
 ]),
 py('''
from sklearn.metrics import (average_precision_score, brier_score_loss, classification_report,
                             confusion_matrix, precision_score, recall_score)

proba = logreg.predict_proba(X_test)[:, 1]
pred = (proba >= 0.5).astype(int)
tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
print(f"threshold 0.5: TP={tp} FP={fp} FN={fn} TN={tn}")
print(classification_report(y_test, pred, digits=3))
print(f"ROC AUC {roc_auc_score(y_test, proba):.3f}   PR AUC {average_precision_score(y_test, proba):.3f}   Brier {brier_score_loss(y_test, proba):.3f}")
''', ns=G),
 h3('Choose the threshold from costs, not 0.5'),
 p('A model outputs a probability; the business decides what to do with it. If a retention offer costs 10 and saves 100 when it reaches a real churner, pick the threshold that '
   'maximises expected value on validation data.'),
 py('''
import numpy as np
offer_cost, saved_value = 10, 100
best = None
for t in np.arange(0.1, 0.9, 0.1):
    flagged = proba >= t
    tp_t = int((flagged & (y_test == 1)).sum())
    value = tp_t * saved_value - int(flagged.sum()) * offer_cost
    p_t = precision_score(y_test, flagged, zero_division=0)
    r_t = recall_score(y_test, flagged)
    print(f"threshold {t:.1f}: flagged {int(flagged.sum()):>4}  precision {p_t:.2f}  recall {r_t:.2f}  value {value:>6}")
    best = max(best or (value, t), (value, t))
print(f"best threshold here: {best[1]:.1f}")
''', ns=G),
 p('A saved customer is worth ten offers, so flagging pays whenever precision is above 10%: the best threshold is low, and 0.5 would throw away half the value. With other '
   'costs the answer changes, which is why the threshold is a business setting, stored and versioned with the model.'),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('ml-imbalance', 'Missing Data and Imbalanced Classes', [
 table(['Missing-data strategy', 'When'], [
  ['Drop rows', 'Very few rows missing, missing at random'],
  ['Median or most-frequent value plus a missing flag', 'The default for most tabular models'],
  ['Model-based imputation (KNN, iterative)', 'Strong relationships between features; costlier'],
  ['Native handling', 'Gradient boosting libraries learn which way to send missing values'],
 ]),
 p('With imbalanced classes (1% fraud), accuracy is useless: predicting "never fraud" scores 99%. Use PR AUC or recall at a fixed precision, keep stratified splits, and '
   'try class weights before resampling.'),
 py('''
import numpy as np
from sklearn.datasets import make_classification
from sklearn.metrics import accuracy_score, average_precision_score, recall_score
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

Xi, yi = make_classification(n_samples=20_000, n_features=12, n_informative=6, weights=[0.98], flip_y=0.005, random_state=1)
Xi_tr, Xi_te, yi_tr, yi_te = train_test_split(Xi, yi, test_size=0.3, stratify=yi, random_state=1)
print(f"positives: {yi.mean():.1%}   'always negative' accuracy: {accuracy_score(yi_te, np.zeros_like(yi_te)):.3f}")
for weight in (None, "balanced"):
    m = LogisticRegression(max_iter=2000, class_weight=weight).fit(Xi_tr, yi_tr)
    pr = m.predict_proba(Xi_te)[:, 1]
    print(f"class_weight={str(weight):<9} recall@0.5 {recall_score(yi_te, pr >= 0.5):.2f}   PR AUC {average_precision_score(yi_te, pr):.3f}")
'''),
 p('Class weights raise recall at the default threshold from 0.40 to 0.87, but they do not improve ranking quality: PR AUC even drops slightly. Re-weighting mostly shifts '
   'the effective threshold, so choosing the threshold explicitly often achieves the same.'),
 p(' Oversampling (SMOTE, in the imbalanced-learn library) helps some models but must run inside each training fold only.'),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('ml-tuning', 'Hyperparameter Tuning', [
 table(['Method', 'How', 'When'], [
  ['Grid search', 'Every combination of a few values', 'Two or three parameters with known ranges'],
  ['Random search', 'Random combinations from distributions', 'Better than grid for the same budget when few parameters matter'],
  ['Bayesian optimisation (Optuna, Hyperopt)', 'Uses past trials to pick the next', 'Expensive models, many parameters'],
  ['Early stopping', 'Stop adding trees or epochs when validation stops improving', 'Boosting and neural networks: always'],
 ]),
 py('''
from scipy.stats import loguniform, randint
from sklearn.model_selection import RandomizedSearchCV

search = RandomizedSearchCV(
    Pipeline([("prep", tree_prep), ("model", LGBMClassifier(random_state=0, verbose=-1, n_jobs=1))]),
    param_distributions={
        "model__n_estimators": randint(100, 600),
        "model__learning_rate": loguniform(0.01, 0.2),
        "model__num_leaves": randint(7, 63),
        "model__min_child_samples": randint(10, 100),
    },
    n_iter=15, cv=cv, scoring="roc_auc", random_state=0, n_jobs=1,
)
search.fit(X_cv, y_train)
print("best CV ROC AUC:", round(search.best_score_, 3))
print({k.replace("model__", ""): (round(float(v), 4) if isinstance(v, float) else int(v)) for k, v in search.best_params_.items()})
''', ns=G),
 note('The best cross-validation score after a search is optimistic, because you picked the maximum of many noisy scores. Report the final model on the untouched test set, '
      'or use nested cross-validation when data is small.'),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('ml-explain', 'Explainability: Permutation Importance, SHAP and LIME', [
 table(['Method', 'Answers', 'Notes'], [
  ['Model weights', 'Global effect of each feature (linear models)', 'Only comparable on standardised features'],
  ['Impurity importance', 'How much a feature reduced impurity in trees', 'Biased towards high-cardinality features; do not rely on it alone'],
  ['Permutation importance', 'How much the score drops when a feature is shuffled', 'Model-agnostic; measure on held-out data; correlated features share credit'],
  ['SHAP', 'How much each feature pushed one prediction up or down from the average', 'Local and global; exact and fast for trees (TreeExplainer)'],
  ['LIME', 'A simple local model fitted around one prediction', 'Model-agnostic; results can vary between runs'],
 ]),
 py('''
from sklearn.inspection import permutation_importance

X_test_cv = X_test.copy()
X_test_cv["usage_drop_pct"] = X_test_cv["usage_drop_pct"].fillna(-999)
best_model = search.best_estimator_
imp = permutation_importance(best_model, X_test_cv, y_test, scoring="roc_auc", n_repeats=10, random_state=0, n_jobs=1)
for name, mean, std in sorted(zip(X_test_cv.columns, imp.importances_mean, imp.importances_std), key=lambda t: -t[1]):
    print(f"{name:<16} AUC drop {mean:.3f} ± {std:.3f}")
''', ns=G),
 p('Region has no effect in the formula that generated the data, and its importance is about zero: a good check that the method works.'),
 h3('SHAP for one customer'),
 py('''
import shap

booster = best_model.named_steps["model"]
encoded = best_model.named_steps["prep"].transform(X_test_cv)
names = [n.split("__")[-1] for n in best_model.named_steps["prep"].get_feature_names_out()]
explainer = shap.TreeExplainer(booster)
values = explainer.shap_values(encoded[:1])
row = values[0] if values.ndim == 2 else values[0, :, 1]
print("customer:", X_test.iloc[0][["tenure_months", "contract", "support_tickets", "usage_drop_pct"]].to_dict())
print(f"base value (log-odds): {float(np.ravel(explainer.expected_value)[-1]):+.3f}")
for n, v in sorted(zip(names, row), key=lambda t: -abs(t[1])):
    print(f"  {n:<16} {v:+.3f}")
''', ns=G),
 p('Notice region: permutation importance says it does not matter overall, yet SHAP gives it +0.35 for this customer. SHAP explains the <em>model</em>, not the world: '
   'the booster has fitted some noise in region, and this customer lands in one of those splits. Large contributions from a feature you know is irrelevant are a sign of '
   'overfitting or leakage worth investigating.'),
 note('SHAP values for a gradient-boosted classifier are in log-odds: base value plus the sum of the contributions gives the model\'s raw score for this customer. '
      'In customer-facing or regulated decisions, explanations must be reviewed for stability and fairness, not just produced.'),
]))

# ------------------------------------------------------------------------------------------------ 13
S.append(('ml-unsupervised', 'Clustering, PCA and Anomaly Detection', [
 table(['Algorithm', 'Finds', 'Needs', 'Fails when'], [
  ['K-Means', 'k round clusters of similar size', 'k; scaled features', 'Clusters are elongated, nested or very different in size'],
  ['DBSCAN', 'Dense regions of any shape; labels noise', 'eps (radius) and min_samples', 'Densities differ a lot between clusters'],
  ['Hierarchical (agglomerative)', 'A tree of merges; cut it at any level', 'Linkage choice', 'More than ~20k rows (memory)'],
  ['PCA', 'Directions of greatest variance', 'Scaled features', 'Structure is non-linear'],
  ['Isolation Forest', 'Points that are easy to isolate with random splits', 'Expected contamination rate', 'Anomalies form their own dense cluster'],
 ]),
 py('''
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.datasets import make_moons
from sklearn.metrics import adjusted_rand_score, silhouette_score

Xm, ym = make_moons(n_samples=600, noise=0.07, random_state=0)
results = {
    "K-Means (k=2)": KMeans(n_clusters=2, n_init=10, random_state=0).fit_predict(Xm),
    "Agglomerative (single linkage)": AgglomerativeClustering(n_clusters=2, linkage="single").fit_predict(Xm),
    "DBSCAN (eps=0.2)": DBSCAN(eps=0.2, min_samples=5).fit_predict(Xm),
}
for name, labels in results.items():
    print(f"{name:<32} agreement with true moons (ARI): {adjusted_rand_score(ym, labels):.2f}")
''', ns=G),
 F.clusters_figure(G),
 h3('Choosing k for K-Means'),
 py('''
from sklearn.datasets import make_blobs
Xb, _ = make_blobs(n_samples=800, centers=4, cluster_std=1.0, random_state=7)
for k in range(2, 7):
    km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(Xb)
    print(f"k={k}: inertia {km.inertia_:>8.0f}   silhouette {silhouette_score(Xb, km.labels_):.3f}")
''', ns=G),
 p('Inertia always falls as k grows; look for the elbow. The silhouette score peaks at the most natural k, here 4, the number of blobs generated.'),
 h3('Anomaly detection'),
 py('''
from sklearn.ensemble import IsolationForest

rng = np.random.default_rng(5)
normal_tx = rng.normal([50, 2], [20, 1], size=(2_000, 2))                    # amount, transactions per hour
odd_tx = np.array([[900, 1], [40, 30], [700, 25], [5, 18], [1200, 2]])
iso = IsolationForest(contamination=0.01, random_state=0).fit(normal_tx)
print("anomaly flags:", iso.predict(odd_tx).tolist(), "(-1 = anomaly)")
print("scores (lower = more anomalous):", iso.decision_function(odd_tx).round(3).tolist())
print("share of normal transactions flagged:", round(float((iso.predict(normal_tx) == -1).mean()), 3))
''', ns=G),
 p('The last transaction, 1,200 with a normal hourly count, is <strong>not</strong> flagged, although it is the largest amount. Isolation Forest draws its random split '
   'thresholds inside the training range, so any value beyond the largest training amount (about 116) is isolated as quickly as that extreme training point and no faster: '
   'the score saturates. Pair it with simple range checks or robust z-scores for values far outside what was seen in training.'),
]))

# ------------------------------------------------------------------------------------------------ 14
S.append(('ml-production', 'Production ML: Serving, Feature Stores, Drift and Retraining', [
 h3('Batch or real-time inference'),
 table(['Pattern', 'How', 'Latency', 'Use when', 'Main risk'], [
  ['Batch scoring', 'A scheduled job scores every row and writes a table', 'Hours', 'Daily churn lists, propensity scores, reports', 'Stale scores'],
  ['Online (real-time)', 'An API scores one request at a time', '10–100 ms', 'Fraud checks, recommendations, pricing', 'Training/serving skew; tail latency'],
  ['Streaming', 'Score events from a stream (Kafka, Kinesis)', 'Seconds', 'Near-real-time alerts', 'Out-of-order and late events'],
  ['Embedded', 'Model shipped inside the app or device', 'Milliseconds', 'Offline or privacy-sensitive use', 'Slow model updates'],
 ]),
 h3('A small, tested model API'),
 p('Serving wraps the saved pipeline in an API with a validated request schema. This example runs with FastAPI\'s test client, so no server or network is needed.'),
 py('''
import joblib, tempfile, os
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from typing import Literal, Optional

path = os.path.join(tempfile.mkdtemp(), "churn_model.joblib")
joblib.dump(logreg, path)                         # the whole pipeline: preprocessing + model
model = joblib.load(path)

class Customer(BaseModel):
    tenure_months: int = Field(ge=0, le=600)
    monthly_fee: float = Field(ge=0)
    contract: Literal["monthly", "annual", "two_year"]
    support_tickets: int = Field(ge=0)
    usage_drop_pct: Optional[float] = None       # missing values allowed, as in training
    region: str

app = FastAPI()
MODEL_VERSION = "churn-logreg-2026-12-27"

@app.post("/predict")
def predict(c: Customer):
    row = pd.DataFrame([c.model_dump()])
    p = float(model.predict_proba(row)[0, 1])
    return {"churn_probability": round(p, 4), "model_version": MODEL_VERSION}

client = TestClient(app)
ok = client.post("/predict", json={"tenure_months": 3, "monthly_fee": 79, "contract": "monthly",
                                   "support_tickets": 4, "usage_drop_pct": 35, "region": "east"})
bad = client.post("/predict", json={"tenure_months": -1, "monthly_fee": 79, "contract": "weekly",
                                    "support_tickets": 0, "region": "east"})
print(ok.status_code, ok.json())
print(bad.status_code, [e["loc"][-1] for e in bad.json()["detail"]])
''', ns=G),
 h3('Feature stores'),
 p('A feature store computes each feature once and serves the same definition to training (historical, point-in-time correct values) and to inference (latest values, '
   'low latency). It removes training/serving skew and the leakage that comes from joining features computed after the label date.'),
 table(['Component', 'Purpose', 'Examples'], [
  ['Offline store', 'History for training, point-in-time joins', 'Delta or Iceberg tables, a warehouse'],
  ['Online store', 'Latest values in milliseconds', 'Redis, DynamoDB, an online table'],
  ['Registry', 'Feature definitions, owners, lineage', 'Feast, Databricks Feature Engineering in Unity Catalog, SageMaker Feature Store, Vertex AI Feature Store'],
 ]),
 h3('Detecting drift'),
 table(['Kind', 'What changes', 'How to detect'], [
  ['Data (covariate) drift', 'The distribution of inputs', 'PSI or KS test per feature against the training baseline'],
  ['Prediction drift', 'The distribution of scores', 'Compare score histograms; alert rate changes'],
  ['Concept drift', 'The relationship between inputs and the label', 'Track live accuracy once labels arrive; segment errors'],
  ['Label shift', 'The base rate of the outcome', 'Monitor the positive rate; recalibrate'],
 ]),
 py('''
from scipy.stats import ks_2samp

def psi(expected, actual, bins=10):
    """Population Stability Index: below 0.1 stable, 0.1-0.25 moderate shift, above 0.25 large shift."""
    edges = np.quantile(expected, np.linspace(0, 1, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / len(expected)
    a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, 1e-6, None), np.clip(a, 1e-6, None)
    return float(((a - e) * np.log(a / e)).sum())

baseline = X_train["tenure_months"].to_numpy()
rng = np.random.default_rng(9)
same_month = rng.choice(baseline, 1_000)
after_campaign = np.clip(rng.integers(1, 10, 1_000) + rng.integers(0, 3, 1_000), 1, 71)   # a sign-up campaign: many new customers
for name, live in [("same population", same_month), ("after a sign-up campaign", after_campaign)]:
    print(f"{name:<26} PSI {psi(baseline, live):.3f}   KS p-value {ks_2samp(baseline, live).pvalue:.3g}")
''', ns=G),
 note('With large samples, a KS test flags tiny, harmless differences as significant. Alert on effect sizes (PSI, the KS statistic) and on business metrics, not on p-values alone.'),
 h3('Retraining strategies'),
 table(['Strategy', 'How', 'Trade-off'], [
  ['Scheduled', 'Retrain weekly or monthly on a rolling window', 'Simple; may react late or retrain needlessly'],
  ['Triggered', 'Retrain when drift or live performance crosses a threshold', 'Efficient; needs good monitoring and labels'],
  ['Continuous / online', 'Update the model incrementally with new data', 'Fast adaptation; risk of learning from bad data'],
 ]),
 p('Whatever the trigger, promote a retrained model only through the same gate: evaluation on a fresh holdout, comparison with the current champion, a shadow or canary '
   'period, and a one-step rollback. Register every version with its data snapshot, code version, parameters and metrics (for example in MLflow).'),
]))

# ------------------------------------------------------------------------------------------------ 15
S.append(('ml-interview', 'Interview Questions', [
 *F.qas([
  ('Your model has 0.95 AUC offline but performs poorly in production. What do you check first?',
   'Leakage (features unavailable at prediction time, preprocessing fitted on all data, random split on time-ordered data); training/serving skew (features computed differently '
   'online); drift between the training window and live data; and whether the offline metric matches the business decision (threshold, segment, cost of errors).'),
  ('Explain the bias-variance trade-off with an example.',
   'A depth-1 tree underfits: it makes the same mistakes on any training sample (high bias). An unlimited tree memorises its sample, so it changes a lot with the data and fails '
   'on new rows (high variance). Ensembles, regularisation and more data move you to the low-error middle.'),
  ('Random forest or gradient boosting?',
   'Random forest averages deep trees to cut variance; it is robust with little tuning. Gradient boosting adds shallow trees that fix previous errors to cut bias; it is usually more '
   'accurate on tabular data but needs tuning and early stopping. Start with boosting for accuracy, random forest for a quick, robust baseline.'),
  ('Why is accuracy misleading for fraud detection, and what would you report?',
   'With 1% fraud, predicting "no fraud" scores 99%. Report PR AUC, recall at the precision the review team can handle, and expected cost or value at the chosen threshold.'),
  ('How do you choose the decision threshold?',
   'From the cost of each error type and operational capacity, on validation data: maximise expected value, or fix precision (alert budget) and maximise recall. Revisit it '
   'when the base rate changes.'),
  ('What is data leakage? Give three examples.',
   'Information at training time that will not exist at prediction time: fitting a scaler on all rows before splitting; a feature recorded after the outcome (refund issued); '
   'a random split on time series so the model sees the future; the same customer on both sides of the split.'),
  ('L1 or L2 regularisation?',
   'L2 shrinks all weights smoothly and handles correlated features well. L1 sets some weights exactly to zero, selecting features, but picks arbitrarily among correlated ones. '
   'Elastic net combines both.'),
  ('How does SHAP differ from permutation importance?',
   'Permutation importance is global: how much the score drops when a feature is shuffled. SHAP attributes each individual prediction to features, summing to the difference '
   'from the average prediction, and aggregates into global importance.'),
  ('What is PSI and when do you alert on it?',
   'The Population Stability Index compares a feature\'s binned distribution in live data with the training baseline. Common rules of thumb: below 0.1 stable, 0.1–0.25 '
   'investigate, above 0.25 significant shift. Combine with business metrics before retraining.'),
  ('How would you design retraining for a churn model?',
   'Monthly scheduled retraining on a rolling window plus drift triggers; a pipeline that rebuilds features point-in-time, trains, evaluates on a recent holdout, compares with '
   'the champion, registers the model with lineage, deploys as a challenger or canary and can roll back in one step.'),
  ('Batch or real-time inference for churn scores?',
   'Batch: churn changes slowly and actions (offers, calls) are planned daily, so a nightly scored table is cheaper and simpler. Real-time is justified only when a decision must '
   'happen in a live session, such as a cancellation page offer.'),
  ('Why do KNN and SVM need feature scaling but trees do not?',
   'KNN and SVM use distances or dot products, so features with large ranges dominate. Trees split on one feature at a time by thresholds, which are unaffected by scaling.'),
  ('What is a feature store and what problem does it solve?',
   'A system that defines features once and serves point-in-time correct history for training and fresh values for inference. It prevents training/serving skew and '
   'time leakage and lets teams reuse features.'),
  ('How do you evaluate a clustering when there are no labels?',
   'Internal metrics (silhouette, Davies–Bouldin), stability across samples and seeds, and above all usefulness: do the segments differ in behaviour that matters, and can the '
   'business act on them?'),
  ('Your hyperparameter search reports 0.91 CV AUC; the test set gives 0.88. Is something wrong?',
   'Not necessarily. The best of many noisy CV scores is optimistically biased. A modest drop is expected; a large one suggests leakage in the CV setup or a distribution '
   'difference between training and test data. Use nested CV for an unbiased estimate when data is small.'),
 ]),
]))


def sections():
    return S
