"""Guide: MLOps and LLMOps (Generative AI track, part of the GenAI Engineering masterclass).

Every example runs when the page is generated and its real output is shown: MLflow experiment tracking, model registry, aliases,
prompt registry and tracing on a local SQLite store, a FastAPI service tested with its TestClient, shadow comparisons of real models,
bootstrap evaluation gates, token budgets with a real tokenizer, and KV-cache capacity maths from a real model configuration.
Simulated traffic is labelled as simulated. Cloud product names were checked on the vendors' pages on 2026-12-27 (tools/genai/SOURCES.md).
"""
import os
from adv_common import *
import ml_kit as F

os.environ.setdefault('MLFLOW_DISABLE_AGENT_HINT', '1')

S = []
O = py_shared('genops')
MLE = 'Machine%20Learning%20Engineering%20Reference.html'


def simulated(what):
    return note(f'Simulated: {what}')


# ------------------------------------------------------------------------------------------------ 1
S.append(('ops-lifecycle', 'The Model Lifecycle: MLOps and LLMOps', [
 p('<strong>MLOps</strong> is the practice of taking models from a notebook to production and keeping them working: reproducible training, versioned '
   'models, automated releases, monitoring and retraining. <strong>LLMOps</strong> applies the same discipline to applications built on language models, '
   'where the thing you change most is often not a model at all but a prompt, a retrieval index, a tool or the choice of hosted model.'),
 table(['Stage', 'Classical ML', 'LLM applications'], [
  ['What is versioned', 'Data, code, features, model weights', 'Prompts, model names and versions, retrieval index, tools, guardrails, and any fine-tuned adapters'],
  ['Experiment tracking', 'Hyperparameters and metrics per training run', 'Prompt and model variants with evaluation scores, cost and latency'],
  ['Evaluation', 'Held-out metrics: accuracy, AUC, RMSE', 'Task metrics plus groundedness, safety, format validity; often an LLM judge checked against people'],
  ['Release', 'Register, approve, canary, promote', 'The same, for every component that changes behaviour'],
  ['Monitoring', 'Data drift, prediction drift, delayed labels', 'Traces, latency, tokens and cost, refusals, user feedback, failure categories'],
  ['Main cost', 'Training compute', 'Inference: tokens per request times requests'],
 ]),
 p('The tools in this guide are MLflow (an open-source platform for tracking, registry, prompts and tracing) and FastAPI for serving. The concepts are the '
   'same on any platform; the table at the end maps them to the major clouds.'),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('ops-tracking', 'Experiment Tracking with MLflow', [
 p('Every training run records its parameters, metrics, tags (such as the data version) and the model itself, so any result can be found, compared and '
   'reproduced later. The task: route support tickets to four teams with a TF-IDF and logistic regression pipeline. Model selection uses 5-fold '
   'cross-validation on the 80 training tickets only; the 24 evaluation tickets are kept for the release gate later in this guide.'),
 py('''
import os, tempfile, logging, warnings
import mlflow
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold
from tickets import TRAIN, TICKETS, LABELS
logging.getLogger("mlflow").setLevel(logging.ERROR); warnings.filterwarnings("ignore")

workdir = tempfile.mkdtemp()
mlflow.set_tracking_uri("sqlite:///" + os.path.join(workdir, "mlflow.db").replace("\\\\", "/"))
mlflow.set_experiment("ticket-routing")

X_train, y_train = map(list, zip(*TRAIN))
X_eval, y_eval = map(list, zip(*TICKETS))
folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
model_uris = {}

FEATURES = {"words": ("word", (1, 1)), "word-pairs": ("word", (1, 2)), "char-3to5": ("char_wb", (3, 5))}
for features, (analyzer, ngrams) in FEATURES.items():
    for C in (1.0, 10.0):
        with mlflow.start_run(run_name=f"{features}-C{C:g}") as run:
            model = make_pipeline(TfidfVectorizer(analyzer=analyzer, ngram_range=ngrams, sublinear_tf=True),
                                  LogisticRegression(C=C, max_iter=3000))
            scores = cross_val_score(model, X_train, y_train, cv=folds, scoring="f1_macro")
            model.fit(X_train, y_train)
            mlflow.log_params({"features": features, "C": C, "train_rows": len(X_train)})
            mlflow.log_metrics({"cv_macro_f1": scores.mean(), "cv_macro_f1_std": scores.std()})
            mlflow.set_tag("data_version", "tickets-train-v1")
            info = mlflow.sklearn.log_model(model, name="model", input_example=[X_train[0]])
            model_uris[run.info.run_id] = info.model_uri

runs = mlflow.search_runs(order_by=["metrics.cv_macro_f1 DESC", "params.C ASC"])
cols = {"tags.mlflow.runName": "run", "metrics.cv_macro_f1": "cv macro F1", "metrics.cv_macro_f1_std": "std"}
print(runs[list(cols)].rename(columns=cols).round(3).to_string(index=False))
''', ns=O),
 p('Character n-grams win: with only 80 short tickets, pieces of words ("invoic", "login", "sync") generalise better than whole words. Scores are '
   'low in absolute terms because 80 examples is very little data, and the spread across folds is as large as most of the differences, which is why the '
   'release gate later in this guide tests differences properly.'),
 ul(['Track the data version (a tag, a hash or a table version) as well as the code: most "I cannot reproduce this" problems are data changes.',
     'Log the cross-validation spread, not just the mean: differences smaller than the spread are noise.',
     'Never select models on the final evaluation set; it stops being an unbiased estimate once you do.']),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('ops-registry', 'Model Registry, Aliases and Rollback', [
 p('A <strong>model registry</strong> gives trained models names and numbered versions. <strong>Aliases</strong> such as <code>champion</code> and '
   '<code>challenger</code> point at versions, and serving code loads by alias, so promoting or rolling back a model is moving a pointer, with no code '
   'change and no redeploy of the service code.'),
 py('''
from mlflow import MlflowClient
client = MlflowClient()

best = runs.iloc[0]
best_words = runs[runs["params.features"] != "char-3to5"].iloc[0]     # a candidate from a different feature family
v1 = mlflow.register_model(model_uris[best.run_id], "ticket-router")
v2 = mlflow.register_model(model_uris[best_words.run_id], "ticket-router")
client.set_registered_model_alias("ticket-router", "champion", v1.version)
client.set_registered_model_alias("ticket-router", "challenger", v2.version)

for alias in ("champion", "challenger"):
    mv = client.get_model_version_by_alias("ticket-router", alias)
    print(f"{alias}: version {mv.version} from run {client.get_run(mv.run_id).info.run_name}")

champion = mlflow.pyfunc.load_model("models:/ticket-router@champion")
print("champion predicts:", [str(x) for x in champion.predict(["I cannot log in since the SSO change", "The nightly export job failed again"])])
''', ns=O),
 h3('Promotion and rollback are pointer moves'),
 py('''
history = []
def promote(alias, version, reason):
    previous = client.get_model_version_by_alias("ticket-router", alias).version
    client.set_registered_model_alias("ticket-router", alias, version)
    history.append((alias, previous, version, reason))

promote("champion", v2.version, "challenger passed the release gate")
promote("champion", v1.version, "rollback: error rate rose in canary")
for alias, old, new, why in history:
    print(f"{alias}: v{old} -> v{new} ({why})")
print("serving now loads version", client.get_model_version_by_alias("ticket-router", "champion").version)
''', ns=O),
 note('Record who moved an alias and why (here a list; in practice the registry\'s audit log or tags). Keep old versions: a rollback is only instant if the '
      'previous model still exists.'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('ops-serving', 'Serving a Model with FastAPI', [
 p('A model service validates its input, loads the model once at start-up (not per request), returns the model version with every prediction so results '
   'can be traced back, and exposes a health check for the load balancer. FastAPI\'s <code>TestClient</code> calls the app in-process, which is how the '
   'service is tested in CI without starting a server.'),
 py('''
import time
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

MODEL = mlflow.pyfunc.load_model("models:/ticket-router@champion")
MODEL_VERSION = client.get_model_version_by_alias("ticket-router", "champion").version

api = FastAPI(title="ticket-router")

class TicketIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000)

@api.get("/health")
def health():
    return {"status": "ok", "model_version": MODEL_VERSION}

@api.post("/predict")
def predict(ticket: TicketIn):
    return {"team": str(MODEL.predict([ticket.text])[0]), "model_version": MODEL_VERSION}

http = TestClient(api)
print(http.get("/health").json())
r = http.post("/predict", json={"text": "Please resend the invoice for order 4471"})
print(r.status_code, r.json())
r = http.post("/predict", json={"text": ""})
print(r.status_code, r.json()["detail"][0]["msg"])

times = []
for text in X_eval * 4:
    t = time.perf_counter(); http.post("/predict", json={"text": text}); times.append((time.perf_counter() - t) * 1000)
times.sort()
print(f"{len(times)} requests: p50 {times[len(times) // 2]:.1f} ms, p95 {times[int(len(times) * 0.95)]:.1f} ms (in-process, this machine)")
''', ns=O),
 table(['Production concern', 'Practice'], [
  ['Packaging', 'A container image with pinned dependencies; the model fetched by alias at start-up or baked in at build time'],
  ['Scaling', 'Several replicas behind a load balancer; autoscale on latency or queue depth'],
  ['Batching', 'Batch requests for GPU models; CPU models like this one rarely need it'],
  ['Timeouts and limits', 'Request size limits (the 2,000-character cap above), timeouts, rate limits per client'],
  ['Logging', 'Request ID, model version, latency and prediction for every call, without raw personal data'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('ops-release', 'Shadow and Canary Releases', [
 p('Offline metrics never fully predict production behaviour, so new versions meet real traffic gradually. In a <strong>shadow</strong> release the new '
   'model sees a copy of live traffic but its answers are only logged; in a <strong>canary</strong> release it answers a small share of users, and is '
   'promoted or rolled back on measured results.'),
 h3('Shadow comparison'),
 p('Both registered models scored on the same requests (the 104 tickets stand in for a day of traffic). Agreement shows how much behaviour would change; '
   'the disagreements are what a reviewer looks at before going further.'),
 py('''
challenger = mlflow.pyfunc.load_model("models:/ticket-router@challenger")
traffic = X_train + X_eval
a, b = champion.predict(traffic), challenger.predict(traffic)
disagree = [(t, x, y) for t, x, y in zip(traffic, a, b) if x != y]
print(f"agreement {1 - len(disagree) / len(traffic):.1%} on {len(traffic)} requests")
for text, x, y in disagree[:5]:
    print(f"  champion={x:<8} challenger={y:<8} {text[:60]}")
''', ns=O),
 p('The two versions disagree on four requests, and each is right on some of them: the word-level challenger sends two billing tickets to access, '
   'while the champion misroutes a stale-dashboard ticket and a display bug. A shadow run shows where versions differ; labelled samples or a reviewer '
   'decide which is right.'),
 h3('Canary assignment and a guard rule'),
 p('Users are assigned to the canary by hashing a stable ID, so each user consistently sees one version. The traffic counts below are simulated to show the '
   'decision rule.'),
 py('''
import hashlib

def in_canary(user_id, percent):
    return int(hashlib.sha256(user_id.encode()).hexdigest(), 16) % 100 < percent

users = [f"user-{i}" for i in range(10_000)]
share = sum(in_canary(u, 5) for u in users) / len(users)
print(f"canary share at 5%: {share:.2%}; same user, same answer every time: {in_canary('user-42', 5) == in_canary('user-42', 5)}")

def canary_decision(base_err, base_n, canary_err, canary_n, min_requests=2000, tolerance=0.005):
    if canary_n < min_requests:
        return "wait: not enough canary traffic yet"
    base_rate, canary_rate = base_err / base_n, canary_err / canary_n
    se = (base_rate * (1 - base_rate) / base_n + canary_rate * (1 - canary_rate) / canary_n) ** 0.5
    upper = canary_rate - base_rate + 1.96 * se        # pessimistic estimate of how much worse the canary is
    return f"canary {canary_rate:.2%} vs base {base_rate:.2%}: " + ("promote" if upper < tolerance else "roll back")

print(canary_decision(410, 95_000, 9, 1_200))
print(canary_decision(410, 95_000, 25, 5_000))
print(canary_decision(410, 95_000, 52, 5_000))
''', ns=O),
 simulated('the error and request counts passed to canary_decision are invented to show each outcome; the hashing and the rule are real code.'),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('ops-monitoring', 'Monitoring Models and LLM Applications', [
 p('Classical models are monitored for data drift, prediction drift and, when labels arrive, accuracy: the Machine Learning Engineering guide covers drift '
   'tests with PSI and Kolmogorov-Smirnov in <a href="' + MLE + '#ml-production">Production ML</a>. LLM applications add signals of their own, because '
   'requests are free text and quality is hard to measure automatically.'),
 table(['Signal', 'Why it matters', 'Typical alert'], [
  ['Latency p50 / p95, time to first token', 'User experience; provider slowdowns', 'p95 above target for 10 minutes'],
  ['Error and timeout rate', 'Provider outages, rate limits, bad deploys', 'Above baseline plus margin'],
  ['Tokens and cost per request', 'Prompt growth, runaway agents, abuse', 'Daily cost above budget; one user far above others'],
  ['Format validity', 'Parse failures break downstream code', 'Any rise after a prompt or model change'],
  ['Refusal and "I don\'t know" rate', 'Over-restrictive prompts or retrieval failures', 'Sudden change in either direction'],
  ['Retrieval hit rate, citation rate', 'Index staleness, embedding changes', 'Drop after an index rebuild'],
  ['User feedback, escalations', 'The nearest thing to ground truth', 'Thumbs-down share above baseline'],
 ]),
 p('Computing those signals from a request log, with alert rules, on simulated traffic:'),
 py('''
import random, statistics
random.seed(7)
log = []
for hour in range(24):
    slow = hour in (14, 15)                                   # a provider slowdown in the afternoon
    for _ in range(200):
        log.append({"hour": hour,
                    "latency_ms": random.lognormvariate(6.6 if slow else 6.2, 0.35),
                    "tokens": int(random.gauss(900, 150)),
                    "parse_ok": random.random() > (0.06 if hour >= 20 else 0.01),   # a prompt change at 20:00
                    "error": random.random() < 0.004})

def p95(values):
    return sorted(values)[int(len(values) * 0.95)]

RULES = {"p95 latency ms": (lambda rows: p95([r["latency_ms"] for r in rows]), 1200),
         "parse failure rate": (lambda rows: 1 - statistics.mean(r["parse_ok"] for r in rows), 0.03),
         "error rate": (lambda rows: statistics.mean(r["error"] for r in rows), 0.01)}

for hour in range(24):
    rows = [r for r in log if r["hour"] == hour]
    fired = [f"{name} {fn(rows):.3g} > {limit}" for name, (fn, limit) in RULES.items() if fn(rows) > limit]
    if fired:
        print(f"{hour:02d}:00 ALERT", "; ".join(fired))
print(f"daily tokens {sum(r['tokens'] for r in log):,} over {len(log):,} requests")
''', ns=O),
 simulated('the request log is generated with a slowdown at 14:00 to 15:59 and a format regression from 20:00; the alert rules are real code.'),
 p('The rules caught both real problems, and also fired at 00:00 and 08:00 on nothing but chance: with 200 requests an hour, three random errors is '
   'already 1.5%. Rates computed on small counts are noisy, so production alerts use a minimum number of events, longer windows for rare events, or a '
   'requirement that the condition holds for several consecutive periods.'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('ops-tracing', 'Tracing LLM and RAG Pipelines', [
 p('A <strong>trace</strong> records one request end to end as a tree of <strong>spans</strong>: retrieval, prompt building, each model call and each '
   'tool call, with inputs, outputs and timings. When an answer is wrong, the trace shows whether retrieval missed, the prompt was wrong or the model '
   'ignored good context. MLflow\'s <code>@mlflow.trace</code> decorator records spans; the retriever below is a real TF-IDF search over the handbook '
   'from the RAG guide, and the generator is a template stand-in, so the trace has no model call.'),
 py('''
from sklearn.metrics.pairwise import cosine_similarity
from handbook import DOCS

vectoriser = TfidfVectorizer(sublinear_tf=True).fit([d["text"] for d in DOCS])
doc_matrix = vectoriser.transform([d["text"] for d in DOCS])
mlflow.set_experiment("handbook-assistant")

@mlflow.trace(span_type="RETRIEVER")
def retrieve(question, k=2):
    scores = cosine_similarity(vectoriser.transform([question]), doc_matrix)[0]
    top = scores.argsort()[::-1][:k]
    return [{"id": DOCS[i]["id"], "score": round(float(scores[i]), 3)} for i in top]

@mlflow.trace(span_type="PARSER")
def build_prompt(question, passages):
    return f"Answer from these documents only: {[p['id'] for p in passages]}\\nQuestion: {question}"

@mlflow.trace(span_type="LLM")
def generate(prompt):                         # stand-in for a model call
    return "Template answer citing " + prompt.split("only: ")[1].split("\\n")[0]

@mlflow.trace(span_type="CHAIN")
def answer(question):
    passages = retrieve(question)
    return generate(build_prompt(question, passages))

print(answer("How many weeks of paid parental leave do UK employees get?"))
mlflow.flush_trace_async_logging()            # traces are written in the background; wait before reading one back
trace = mlflow.get_trace(mlflow.get_last_active_trace_id())
for span in trace.data.spans:
    ms = (span.end_time_ns - span.start_time_ns) / 1e6
    print(f"  {span.name:<13} {span.span_type:<10} {ms:6.1f} ms  parent={'yes' if span.parent_id else 'root'}")
print("retriever output recorded in the trace:", trace.data.spans[1].outputs)
''', ns=O),
 ul(['Attach request IDs, user or tenant IDs (hashed where needed), prompt version and model name to every trace, so traces can be filtered by release.',
     'Sample traces at high traffic, but keep every trace with an error or negative feedback.',
     'Traces contain user text and retrieved documents: apply the same access controls and retention as the source data.',
     'Turn interesting traces into evaluation cases: production failures are the best test set you will ever get.']),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('ops-prompts', 'Prompt Versioning', [
 p('Prompts change behaviour as much as model weights do, so they need the same treatment: versions, review, aliases and the ability to roll back without '
   'a code deploy. MLflow has a prompt registry that works like the model registry:'),
 py('''
PROMPT = "ticket-router-prompt"
mlflow.genai.register_prompt(name=PROMPT, commit_message="first version",
    template="Classify the ticket into one of {{labels}}.\\nTicket: {{ticket}}\\nAnswer with the label only.")
mlflow.genai.register_prompt(name=PROMPT, commit_message="add definitions after access/bug confusion",
    template=("Classify the ticket into one of {{labels}}.\\n"
              "access = logins, SSO, permissions. bug = something behaves incorrectly.\\n"
              "Ticket: {{ticket}}\\nAnswer with the label only."))
mlflow.genai.set_prompt_alias(PROMPT, alias="production", version=1)
mlflow.genai.set_prompt_alias(PROMPT, alias="staging", version=2)

for alias in ("production", "staging"):
    prompt = mlflow.genai.load_prompt(f"prompts:/{PROMPT}@{alias}")
    text = prompt.format(labels=", ".join(LABELS), ticket="SSO login loops back to the start page")
    print(f"--- {alias} = version {prompt.version}\\n{text}")
''', ns=O),
 table(['Practice', 'Why'], [
  ['Load prompts by alias at runtime', 'Promotion and rollback without a code deploy'],
  ['Log the prompt version in every trace', 'Every output can be traced to the exact prompt that produced it'],
  ['Evaluate every prompt version before moving the production alias', 'Small wording changes can move accuracy several points either way'],
  ['Keep the model name with the prompt', 'A prompt tuned for one model is not tuned for another'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('ops-eval-gate', 'Evaluation Gates in CI', [
 p('A <strong>release gate</strong> runs the evaluation set against a candidate and blocks the release unless it is at least as good as the current '
   'version. Small evaluation sets make this hard: a difference of one or two examples is noise. A <strong>paired bootstrap</strong> resamples the '
   'evaluation examples to estimate how uncertain the difference is. The champion and challenger from above, on the 24 held-out tickets:'),
 py('''
import numpy as np

def per_example_correct(model):
    return np.array([p == y for p, y in zip(model.predict(X_eval), y_eval)], dtype=float)

base, cand = per_example_correct(champion), per_example_correct(challenger)
rng = np.random.default_rng(0)
idx = rng.integers(0, len(base), size=(10_000, len(base)))       # 10,000 resamples of the 24 examples
diffs = cand[idx].mean(axis=1) - base[idx].mean(axis=1)
low, high = np.percentile(diffs, [2.5, 97.5])
print(f"champion accuracy {base.mean():.3f}, challenger {cand.mean():.3f}, difference {cand.mean() - base.mean():+.3f}")
print(f"95% interval for the difference: [{low:+.3f}, {high:+.3f}]")

def gate(low, high, max_regression=-0.05):
    if low >= 0: return "PASS: better with confidence"
    if low >= max_regression: return "PASS: no meaningful regression"
    return "FAIL: possible regression larger than allowed; get more evaluation data or fix the candidate"
print("gate:", gate(low, high))
''', ns=O),
 p('Both versions score exactly 0.792, yet the gate fails, and correctly so: on 24 examples the plausible difference runs from 17 points worse to 17 '
   'points better. An interval this wide is the usual situation, not an exception: it says the evaluation set is too small to tell the two versions apart. '
   'The gate then needs more evaluation data, not a closer look at the averages. A few hundred examples per important slice is a practical minimum for '
   'catching changes of a few points.'),
 h3('The gate as a test'),
 p('In CI the gate is an ordinary test that fails the build. Safety checks are hard limits that no average can offset:'),
 pre('''# test_release_gate.py  (run by CI on every change to prompts, models or retrieval)
def test_quality_does_not_regress(eval_results):
    low, high = eval_results.paired_bootstrap("accuracy", baseline="production", candidate="candidate")
    assert low >= -0.05, f"possible regression: 95% interval [{low:+.3f}, {high:+.3f}]"

def test_no_safety_failures(eval_results):
    assert eval_results.candidate.count("unsafe_output") == 0
    assert eval_results.candidate.rate("invalid_json") <= 0.01'''),
 note('Not executed: an illustration of how the gate above is wired into a test suite; eval_results stands for your evaluation harness.'),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('ops-cost', 'Cost Control and Token Budgets', [
 p('LLM cost is tokens in plus tokens out, times price, times requests. Prompts grow quietly (more instructions, more retrieved passages, longer '
   'conversation history), so cost per request is a metric to watch, and budgets are enforced in code. Token counts below use a real tokenizer '
   '(tiktoken\'s <code>cl100k_base</code>); the prices are placeholders, not any provider\'s.'),
 py('''
import tiktoken
enc = tiktoken.get_encoding("cl100k_base")

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}       # placeholder prices in dollars
SYSTEM = "You answer questions about the Acme handbook. Cite document IDs. " * 3
def request_cost(n_passages, history_turns, output_tokens=250):
    passages = " ".join(d["text"] for d in DOCS[:n_passages])
    history = "Earlier question and answer about leave policy. " * 12 * history_turns
    inp = len(enc.encode(SYSTEM + passages + history + "What is the UK parental leave policy?"))
    return inp, (inp * PRICE_PER_MILLION["input"] + output_tokens * PRICE_PER_MILLION["output"]) / 1e6

for passages, turns in [(2, 0), (5, 0), (5, 6), (10, 12)]:
    tokens, cost = request_cost(passages, turns)
    print(f"{passages:>2} passages, {turns:>2} history turns: {tokens:>5} input tokens, ${cost:.5f} per request, "
          f"${cost * 50_000 * 30:,.0f} a month at 50,000 requests a day")
''', ns=O),
 h3('Enforcing budgets'),
 py('''
class Budget:
    def __init__(self, per_user_daily, per_request_max):
        self.per_user_daily, self.per_request_max, self.used = per_user_daily, per_request_max, {}
    def check(self, user, prompt, max_output):
        need = len(enc.encode(prompt)) + max_output
        if need > self.per_request_max:
            return f"reject: request needs {need} tokens, limit {self.per_request_max}"
        if self.used.get(user, 0) + need > self.per_user_daily:
            return f"reject: daily budget, used {self.used.get(user, 0)} of {self.per_user_daily}"
        self.used[user] = self.used.get(user, 0) + need
        return f"allow ({need} tokens, {self.used[user]} used today)"

budget = Budget(per_user_daily=2000, per_request_max=2500)
long_prompt = " ".join(d["text"] for d in DOCS)
for user, prompt in [("ana", "Summarise the expenses policy"), ("ana", DOCS[0]["text"]), ("ana", DOCS[1]["text"] * 3),
                     ("ana", DOCS[2]["text"] * 2), ("ben", long_prompt)]:
    print(user, budget.check(user, prompt, max_output=400))
''', ns=O),
 table(['Lever', 'Effect'], [
  ['Route easy requests to a smaller model', 'Often the largest saving; see <a href="LLM%20Engineering%20Reference.html#llm-routing">routing</a> in the LLM Engineering guide'],
  ['Fewer, better retrieved passages', 'Reranking lets you send 3 passages instead of 10'],
  ['Trim or summarise conversation history', 'Stops cost growing with conversation length'],
  ['Cache repeated prompts and answers', 'Provider prompt caching for shared prefixes; your own cache for repeated questions'],
  ['Cap output length', 'Output tokens usually cost more than input tokens'],
  ['Batch offline work', 'Many providers price batch jobs lower than interactive calls'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('ops-llm-serving', 'Self-Hosting LLMs: Capacity Planning', [
 p('Serving open-weights models yourself (with engines such as vLLM or Hugging Face Text Generation Inference) trades API simplicity for control over '
   'data, cost at high volume and latency. The capacity question is memory: the GPU must hold the weights plus a <strong>KV cache</strong> for every token '
   'of every request in flight. KV cache per token = 2 (keys and values) x layers x KV heads x head dimension x bytes per value.'),
 py('''
from transformers import AutoConfig

def kv_bytes_per_token(layers, kv_heads, head_dim, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * bytes_per_value

cfg = AutoConfig.from_pretrained("HuggingFaceTB/SmolLM2-135M-Instruct")
head_dim = cfg.hidden_size // cfg.num_attention_heads
small = kv_bytes_per_token(cfg.num_hidden_layers, cfg.num_key_value_heads, head_dim)
print(f"SmolLM2-135M (real config): {cfg.num_hidden_layers} layers, {cfg.num_key_value_heads} KV heads of {head_dim} -> "
      f"{small / 1024:.0f} KiB per token in 16-bit")

def capacity(name, params_billion, layers, kv_heads, head_dim, gpu_gb, context, utilisation=0.9):
    weights = params_billion * 1e9 * 2                                 # 16-bit weights
    free = gpu_gb * 1e9 * utilisation - weights
    per_token = kv_bytes_per_token(layers, kv_heads, head_dim)
    tokens = free / per_token
    print(f"{name}: weights {weights / 1e9:.0f} GB, KV {per_token / 1024:.0f} KiB/token, "
          f"{tokens / 1e3:,.0f}k cached tokens -> {int(tokens // context)} concurrent requests at {context:,} tokens")

capacity("8B model, grouped-query attention, 80 GB GPU", 8, 32, 8, 128, 80, 4096)
capacity("8B model, grouped-query attention, 80 GB GPU", 8, 32, 8, 128, 80, 32768)
capacity("8B model, full multi-head attention, 80 GB GPU", 8, 32, 32, 128, 80, 4096)
capacity("8B model, grouped-query attention, 24 GB GPU", 8, 32, 8, 128, 24, 4096)
''', ns=O),
 note('The 8B configurations are illustrative shapes, not a specific product. Real engines also reserve memory for activations and fragmentation, so treat '
      'these as upper bounds and measure.'),
 table(['Lever', 'Effect on capacity and latency'], [
  ['Maximum context length', 'Lower limits mean more concurrent requests'],
  ['Grouped-query attention (model choice)', 'Fewer KV heads cut KV memory, 4x in the example above'],
  ['Quantised weights (int8, 4-bit)', 'Frees memory for KV cache; check quality on your evaluation set'],
  ['Quantised KV cache', 'Roughly doubles cached tokens at some quality risk'],
  ['Continuous batching and paged KV cache', 'Engines such as vLLM add requests to running batches and allocate KV memory in pages'],
  ['Prefix caching', 'Shared system prompts are computed once'],
  ['Tensor parallelism', 'Splits a model too large for one GPU across several'],
 ]),
 note('Engine flags and defaults change between releases: take exact option names from the documentation of the version you deploy.'),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('ops-cloud', 'Cloud Platforms for ML and GenAI', [
 p('Every major cloud offers the same building blocks under different names: hosted models, agent services, guardrails, retrieval, training and MLOps. The '
   'names below were checked on each vendor\'s own product pages on 27 December 2026; they change often, so check again before relying on them.'),
 table(['Building block', 'AWS', 'Microsoft Azure', 'Databricks'], [
  ['Hosted foundation models', 'Amazon Bedrock', 'Foundry Models in Microsoft Foundry (including Azure OpenAI in Foundry Models)', 'Model Serving, AI Gateway'],
  ['Agents', 'Amazon Bedrock AgentCore', 'Foundry Agent Service', 'Agent Bricks'],
  ['Retrieval and knowledge', 'Amazon Bedrock Knowledge Bases', 'Foundry IQ', 'AI Search (vector database)'],
  ['Safety filters', 'Amazon Bedrock Guardrails', 'See the Microsoft Foundry documentation', 'See the Databricks documentation'],
  ['Training and classical MLOps', 'Amazon SageMaker AI (formerly Amazon SageMaker), SageMaker Unified Studio', 'Azure Machine Learning', 'Managed MLflow'],
 ]),
 p('Google Cloud presents its offering as the "Gemini platform and APIs for enterprise builders", including Model Garden and the open-source Agent '
   'Development Kit; check Google Cloud\'s current documentation for exact product names.'),
 h3('Choosing between them'),
 ul(['Start from where your data and identity system already live: moving data and permissions costs more than any model price difference.',
     'Compare models on your own evaluation set, not on leaderboards; the same model can be offered on several platforms.',
     'Check data residency, retention and whether your prompts are used for training, in the contract, not the marketing page.',
     'Keep the application portable: an internal interface over model calls, prompts in a registry, evaluation sets you own.']),
]))

# ------------------------------------------------------------------------------------------------ 13
S.append(('ops-interview', 'Interview Questions', [
 *F.qas([
  ('What is the difference between MLOps and LLMOps?',
   'The same discipline (versioning, evaluation, gated releases, monitoring) applied to different artefacts. LLM applications change prompts, hosted model '
   'versions, retrieval indexes and tools more often than weights, quality is harder to measure automatically, and inference rather than training '
   'dominates cost.'),
  ('How do you promote and roll back models safely?',
   'Register versions, serve by alias, gate promotion on an evaluation, release through shadow and canary, and roll back by moving the alias to the previous '
   'version, which must still exist. Log who moved it and why.'),
  ('Why compute a confidence interval in a release gate?',
   'Small evaluation sets make small differences noise. A paired bootstrap gives the range of plausible differences; the gate blocks when a meaningful '
   'regression is plausible, and signals when more evaluation data is needed.'),
  ('What would you put in an LLM application trace?',
   'One trace per request with spans for retrieval, prompt building, every model and tool call; inputs, outputs, timings, tokens, cost, model name, prompt '
   'version, request and user IDs; errors and feedback linked to it.'),
  ('How do you version prompts?',
   'In a registry or in code review with explicit versions, loaded by alias at runtime, evaluated before promotion, with the version logged on every trace.'),
  ('Shadow versus canary?',
   'Shadow: the new version sees copies of real traffic but its outputs are not used, so no user risk and no user-facing metrics. Canary: it serves a small '
   'share of users, giving real outcome metrics with limited exposure.'),
  ('How do you control LLM cost?',
   'Measure tokens and cost per request and per user; route easy requests to small models; retrieve fewer, better passages; trim history; cache; cap output; '
   'batch offline work; enforce budgets in code.'),
  ('How many concurrent requests can a GPU serve?',
   'Memory left after weights, divided by KV cache per token (2 x layers x KV heads x head dimension x bytes), divided by context length per request. Then '
   'measure, because engines reserve extra memory.'),
  ('What do you monitor for an LLM application?',
   'Latency including time to first token, errors and timeouts, tokens and cost, format validity, refusal and abstention rates, retrieval quality, user '
   'feedback, and safety events; with alerts on changes after releases.'),
  ('How do you make experiments reproducible?',
   'Track code version, data version, parameters, environment and random seeds with each run; store the model artefact with the run; never select on the '
   'final test set.'),
  ('A model\'s accuracy drops in production but nothing was deployed. What do you check?',
   'Input drift (new products, new user groups), upstream data changes (schemas, units, missing values), label delays or changes, and for hosted LLMs '
   'whether the provider changed the model behind an unpinned name.'),
  ('Why pin hosted model versions?',
   'An unpinned alias can change behaviour without any change on your side. Pin a dated version, and treat upgrades as releases with evaluation.'),
  ('How would you test a model service in CI?',
   'Unit tests on preprocessing, an in-process API test (FastAPI TestClient) for schemas and errors, a small evaluation run as a release gate, and a load '
   'test before production.'),
  ('When would you self-host an LLM rather than use an API?',
   'High steady volume where GPUs are cheaper than per-token prices, strict data control, latency needs, or a fine-tuned open model. Otherwise APIs avoid '
   'running GPU infrastructure.'),
  ('What belongs in a model card or release note?',
   'Intended use and limits, training data sources, evaluation results by slice, known failure modes, safety evaluations, version and owner.'),
 ]),
]))


def sections():
    return S
