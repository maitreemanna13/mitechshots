"""Guide: LLM Engineering (Generative AI track, module 5 of the GenAI Engineering masterclass).

Every example runs when the page is generated, against a real open-weights model on CPU (SmolLM2-135M-Instruct, Apache-2.0, loaded with
Hugging Face transformers) and its real output is shown. A 135M-parameter model is far weaker than a production LLM; that is useful here,
because its failures are real and every mitigation is measured against them. Hosted-API code is labelled as not executed.
"""
from adv_common import *
import ml_kit as F

S = []
G = py_shared('genllm')


def not_run(why):
    return note(f'Not executed here: {why}')


# ------------------------------------------------------------------------------------------------ 1
S.append(('llm-inference', 'How an LLM Produces Text', [
 p('A language model does one thing: given a sequence of tokens, it returns a probability for every possible next token. Everything else, chat, JSON, tool '
   'calls, is built from that one step repeated. To see it directly, this guide runs a real open-weights model on CPU: '
   '<strong>SmolLM2-135M-Instruct</strong> from Hugging Face, a small chat model you can download and run on a laptop. It is roughly a thousand times smaller '
   'than frontier models, so its answers are weaker, but the mechanics are identical and its mistakes are genuine.'),
 py('''
import time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

torch.manual_seed(0)
torch.set_num_threads(4)
NAME = "HuggingFaceTB/SmolLM2-135M-Instruct"
tok = AutoTokenizer.from_pretrained(NAME)
lm = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32).eval()  # float32: fastest on CPU

c = lm.config
print(f"{sum(p.numel() for p in lm.parameters()) / 1e6:.1f}M parameters, {c.num_hidden_layers} layers, hidden size {c.hidden_size}")
print(f"{c.num_attention_heads} query heads sharing {c.num_key_value_heads} key/value heads (grouped-query attention)")
print(f"vocabulary {c.vocab_size:,} tokens, context window {c.max_position_embeddings:,} tokens")
''', ns=G),
 h3('The chat template'),
 p('Chat models do not receive a list of messages. The messages are rendered into one string with special tokens that mark each role, and the model continues '
   'that string. Every model family has its own template; using the wrong one silently degrades quality, which is why you let the tokenizer apply it.'),
 py('''
messages = [{"role": "system", "content": "Answer in one short sentence."},
            {"role": "user", "content": "What does an executor do in Spark?"}]
prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
print(prompt)
ids = tok(prompt, return_tensors="pt").input_ids
print(ids.shape[1], "tokens")
''', ns=G),
 h3('One step: a probability for every next token'),
 py('''
with torch.no_grad():
    logits = lm(ids).logits[0, -1]          # scores for the token after the prompt
probs = torch.softmax(logits, dim=-1)
top = torch.topk(probs, 5)
for p, i in zip(top.values, top.indices):
    print(f"{tok.decode(int(i))!r:>14}  {p:.3f}")
print(f"the {len(probs):,} probabilities sum to {probs.sum():.4f}")
''', ns=G),
 p('Generation appends the chosen token and repeats until the model emits an end-of-turn token or a length limit is hit. The helper below is used throughout '
   'this guide; <code>do_sample=False</code> means greedy decoding, so each run gives the same answer.'),
 py('''
def chat(user, system=None, max_new_tokens=60):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
    enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    with torch.no_grad():
        out = lm.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()

print(chat("What does an executor do in Spark?", system="Answer in one short sentence."))
''', ns=G),
 p('The answer is fluent, confident and wrong: the model describes the executor of a will, not a Spark executor (the process that runs tasks on a worker '
   'node). The most likely continuation of "executor" in its training data won over the "Spark" context. Small models make this kind of mistake often; large '
   'models make it less often, which makes it harder to spot. Every technique in this guide exists because of failures like this one.'),
 h3('Prefill and decode'),
 p('Serving has two phases. <strong>Prefill</strong> processes the whole prompt in one parallel pass and stores each layer\'s keys and values (the KV cache). '
   '<strong>Decode</strong> then produces one token per pass, reusing the cache. Timing both on this machine:'),
 py('''
LONG_TEXT = " ".join(["The pipeline loads data from the lake into the warehouse."] * 40)
long = tok(LONG_TEXT, return_tensors="pt").input_ids
with torch.no_grad():
    t = time.perf_counter()
    out = lm(long, use_cache=True)
    prefill = time.perf_counter() - t
    past, nxt = out.past_key_values, out.logits[:, -1:].argmax(-1)
    t = time.perf_counter()
    for _ in range(20):
        out = lm(nxt, past_key_values=past, use_cache=True)
        past, nxt = out.past_key_values, out.logits[:, -1:].argmax(-1)
    decode = (time.perf_counter() - t) / 20
print(f"prefill: {long.shape[1]} tokens in {prefill * 1000:.0f} ms -> {long.shape[1] / prefill:,.0f} tokens/s")
print(f"decode:  {decode * 1000:.0f} ms per token          -> {1 / decode:,.0f} tokens/s")
print(f"each output token cost about {decode / (prefill / long.shape[1]):.0f}x the time of an input token")
''', ns=G),
 p('Prefill handles many tokens per pass, so its cost per token is low; decode handles one, so it pays the full cost of reading the weights for every token. '
   'That is why output tokens are slower and priced several times higher than input tokens by hosted providers, and why long answers, not long prompts, '
   'usually dominate latency. Exact numbers depend on hardware; the ratio is the lesson.'),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('llm-tokens-cost', 'Tokens, Context and Cost', [
 p('Context limits, latency and price are all counted in tokens, and each model family has its own tokenizer. The same text can cost very different amounts '
   'depending on what it is and which tokenizer reads it. Counting with two OpenAI encodings (via <code>tiktoken</code>) and SmolLM2\'s own tokenizer:'),
 py('''
import tiktoken

cl100k, o200k = tiktoken.get_encoding("cl100k_base"), tiktoken.get_encoding("o200k_base")
samples = {
    "English":  "The nightly load failed because the source table was locked by a long-running backfill.",
    "Python":   "def retry(fn, n=3):\\n    for i in range(n):\\n        try:\\n            return fn()\\n        except IOError:\\n            time.sleep(2 ** i)",
    "JSON":     '{"order_id": 98231, "status": "shipped", "items": [{"sku": "A-17", "qty": 2}]}',
    "Numbers":  "3.14159 2.71828 1.41421 1.73205 2.23607 2.44949",
    "Hindi":    "रात का लोड विफल हो गया क्योंकि स्रोत तालिका लॉक थी।",
    "UUIDs":    "9f1c2a7e-4b3d-4c8a-9e2f-1a6b7c8d9e0f 0b7e3f21-6c4a-4d9b-8a1e-2f3c4d5e6a7b",
}
print(f"{'text':<9}{'chars':>6}{'cl100k':>8}{'o200k':>7}{'SmolLM2':>9}   chars per token (o200k)")
for name, s in samples.items():
    a, b, c_ = len(cl100k.encode(s)), len(o200k.encode(s)), len(tok(s).input_ids)
    print(f"{name:<9}{len(s):>6}{a:>8}{b:>7}{c_:>9}   {len(s) / b:.1f}")
''', ns=G),
 ul(['English prose runs at roughly four characters per token in these encodings; code, JSON, numbers and identifiers pack fewer characters into each token.',
     'Languages other than English can cost several times more tokens for the same meaning, and the difference depends heavily on the tokenizer.',
     'Never estimate with characters ÷ 4 for anything other than English prose. Count with the model\'s own tokenizer, or with the token counts the API returns.']),
 h3('Estimating the cost of a job before running it'),
 p('A batch job\'s cost is input tokens × input price + output tokens × output price, summed over requests. The prices below are <strong>illustrative '
   'placeholders, not any provider\'s current price list</strong>; prices change often, so take real ones from the provider\'s pricing page at the time.'),
 py('''
# illustrative USD per million tokens (input, output); replace with your provider's current prices
PRICES = {"small model": (0.20, 0.80), "large model": (3.00, 15.00)}

def job_cost(n_requests, in_tokens, out_tokens, model, cached_fraction=0.0, cache_discount=0.9):
    p_in, p_out = PRICES[model]
    billed_in = in_tokens * (1 - cached_fraction * cache_discount)       # cached prompt tokens are billed at a discount
    return n_requests * (billed_in * p_in + out_tokens * p_out) / 1e6

# classify 2 million support tickets: 900-token prompt (instructions + examples + ticket), 20-token answer
for model in PRICES:
    plain = job_cost(2_000_000, 900, 20, model)
    cached = job_cost(2_000_000, 900, 20, model, cached_fraction=0.8)
    print(f"{model}: ${plain:,.0f}   with 80% of the prompt cached: ${cached:,.0f}")
# the same job, but asking for a 300-token explanation with each label
print(f"large model with 300-token explanations: ${job_cost(2_000_000, 900, 300, 'large model'):,.0f}")
'''),
 p('Three levers dominate: the model tier, the length of the output, and how much of the prompt is a reusable prefix (instructions and examples placed first '
   'so a provider\'s prompt cache can reuse them). Asking for reasoning or explanations you do not use is the most common way to multiply a bill.'),
 table(['Term', 'Meaning'], [
  ['Context window', 'Maximum tokens of input plus output in one request'],
  ['Max output tokens', 'A separate, usually much smaller limit on the generated part'],
  ['Stop reason', 'Why generation ended: end of turn, a stop sequence, the token limit (output may be cut mid-sentence), or a tool call'],
  ['Prompt caching', 'The provider reuses the processed prefix of repeated prompts, cutting cost and time to first token; the prefix must match exactly'],
  ['Batch APIs', 'Asynchronous bulk processing offered by several providers at a discount, for work that need not finish within seconds'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('llm-prompting', 'Prompt Engineering, Measured', [
 p('Prompting advice is easy to state and hard to verify. The only reliable way to know whether a prompt change helps is to measure it on labelled examples. '
   'This section classifies 24 support tickets into four categories with three prompts and scores each one.'),
 py('''
from collections import Counter
from tickets import TICKETS, LABELS       # 24 labelled tickets written for this page

print(len(TICKETS), "tickets:", dict(Counter(label for _, label in TICKETS)))
for text, label in TICKETS[::6]:
    print(f"  {label:<9} {text}")
''', ns=G),
 h3('Zero-shot versus few-shot'),
 py('''
import re

ZERO = ("Classify the support ticket into exactly one category: billing, access, pipeline or bug. "
        "Reply with the category name only.")
FEW = ZERO + """

Examples:
Ticket: Invoice shows the wrong company address -> billing
Ticket: Password reset link has expired -> access
Ticket: Hourly job to BigQuery is stuck in running -> pipeline
Ticket: Clicking save shows an error toast -> bug"""

def parse(reply):
    found = [l for l in LABELS if re.search(rf"\\b{l}\\b", reply.lower())]
    return found[0] if len(found) == 1 else None          # None: no label, or more than one

def evaluate(system):
    replies = [chat(text, system=system, max_new_tokens=8) for text, _ in TICKETS]
    preds = [parse(r) for r in replies]
    acc = sum(p == y for p, (_, y) in zip(preds, TICKETS)) / len(TICKETS)
    unparsed = sum(p is None for p in preds)
    return acc, unparsed, replies

for name, system in [("zero-shot", ZERO), ("few-shot", FEW)]:
    acc, unparsed, replies = evaluate(system)
    print(f"{name:<10} accuracy {acc:.0%}   unparseable replies {unparsed}/{len(TICKETS)}")
    for r in replies[:3]:
        print("   reply:", repr(r))
''', ns=G),
 h3('Constrained choice: score the labels instead of generating'),
 p('When the answer must be one of a fixed set, free generation is the wrong tool: the model can answer with anything. Instead, compute the probability the '
   'model assigns to each allowed label after the prompt and pick the highest. The output is valid by construction, and you get a confidence score for free.'),
 py('''
def label_probs(text, system=ZERO):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": text}]
    prefix = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
    n = len(tok(prefix).input_ids)
    scores = []
    for label in LABELS:
        ids = tok(prefix + label, return_tensors="pt").input_ids
        with torch.no_grad():
            logp = torch.log_softmax(lm(ids).logits[0, :-1], -1)
        target = ids[0, n:]
        scores.append(logp[n - 1:].gather(1, target[:, None]).sum())      # log P(label tokens | prompt)
    return torch.softmax(torch.stack(scores), 0)

def evaluate_scored(system):
    P = torch.stack([label_probs(text, system) for text, _ in TICKETS])
    preds = [LABELS[i] for i in P.argmax(1)]
    acc = sum(p == y for p, (_, y) in zip(preds, TICKETS)) / len(TICKETS)
    return acc, P, preds

for name, system in [("zero-shot", ZERO), ("few-shot", FEW)]:
    acc, P, preds = evaluate_scored(system)
    print(f"scored {name:<10} accuracy {acc:.0%}   unparseable 0/{len(TICKETS)}")
G_P, G_PREDS = P, preds          # keep the few-shot scores for routing later
''', ns=G),
 p('Free generation failed completely. The model ignored "reply with the category name only" and apologised, rephrased the ticket or started an answer, '
   'with or without examples, so the parser found a label in none of the 24 replies. Scoring the four labels instead gave a valid answer every time, and adding '
   'examples raised accuracy from 33% to 46%. That is better than chance (25% for four balanced classes) and far from usable, which is the honest result for a '
   '135M-parameter model; the <a href="Fine-Tuning%20LLMs%20Reference.html#ft-train">Fine-Tuning guide</a> trains this same model on 80 labelled tickets and '
   'measures the gain.'),
 h3('Prompt patterns that hold up'),
 table(['Pattern', 'Why it works', 'Watch out'], [
  ['Instructions first, data last, clearly delimited', 'The model can tell what to do from what to process; enables prompt caching of the fixed prefix',
   'Data can still contain instructions (prompt injection); delimiters reduce, not remove, the risk'],
  ['A few labelled examples covering each class', 'Shows the format and the boundary between classes', 'Examples bias the output; balance them and measure'],
  ['Say what to do, not only what to avoid', '"Reply with the category name only" beats "do not explain"', ''],
  ['Ask for a fixed format and validate it', 'Lets code check the result and retry', 'Validation, not the instruction, is what guarantees the format'],
  ['Give the model a way out', '"If none apply, answer other" reduces forced, wrong answers', 'Measure how often it is used'],
  ['Reasoning before the answer for hard tasks', 'Helps multi-step problems on capable models', 'Costs output tokens; parse only the final answer'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 4
PAYMENTS = '''
PAYMENTS = [
    ("Paid 450 EUR in Lyon on 3 May for the venue deposit.", {"amount": 450.0, "currency": "EUR", "city": "Lyon"}),
    ("Taxi from the airport in Mumbai cost 1,250 INR.", {"amount": 1250.0, "currency": "INR", "city": "Mumbai"}),
    ("Hotel in Berlin: 312.50 EUR for two nights.", {"amount": 312.5, "currency": "EUR", "city": "Berlin"}),
    ("Team dinner in Chicago came to 286 USD including tip.", {"amount": 286.0, "currency": "USD", "city": "Chicago"}),
    ("Conference ticket, 799 GBP, London.", {"amount": 799.0, "currency": "GBP", "city": "London"}),
    ("We spent 18,000 JPY on train tickets in Osaka.", {"amount": 18000.0, "currency": "JPY", "city": "Osaka"}),
    ("Coworking day pass in Lisbon was 25 EUR.", {"amount": 25.0, "currency": "EUR", "city": "Lisbon"}),
    ("Printing posters in Toronto: 140 CAD.", {"amount": 140.0, "currency": "CAD", "city": "Toronto"}),
    ("Lunch with the client in Singapore, 96 SGD.", {"amount": 96.0, "currency": "SGD", "city": "Singapore"}),
    ("Parking at the Sydney office cost 42 AUD.", {"amount": 42.0, "currency": "AUD", "city": "Sydney"}),
]
'''
S.append(('llm-structured', 'Structured Outputs and Validation', [
 p('Applications need fields, not prose. Asking for JSON is a start; <strong>validating</strong> it against a schema is what makes it safe to use. This section '
   'extracts amount, currency and city from ten expense notes and measures how often the output is valid and correct.'),
 py(PAYMENTS + '''
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator

class Expense(BaseModel):
    amount: float = Field(gt=0)
    currency: Literal["EUR", "USD", "GBP", "INR", "JPY", "CAD", "SGD", "AUD"]
    city: str = Field(min_length=2, max_length=40)

    @field_validator("city")
    @classmethod
    def no_digits(cls, v):
        if any(ch.isdigit() for ch in v):
            raise ValueError("a city name contains no digits")
        return v.strip()

print(Expense.model_validate({"amount": 450, "currency": "EUR", "city": "Lyon"}))
try:
    Expense.model_validate({"amount": "€1000", "currency": "euros", "city": "Paid 450 EUR in Lyon"})
except ValidationError as e:
    print(e.error_count(), "errors:", [err["loc"][0] for err in e.errors()])
''', ns=G),
 h3('Attempt 1: ask for JSON'),
 py('''
import json

SYS_JSON = ('Extract the expense as JSON with keys "amount" (number), "currency" (ISO code such as EUR) and "city". '
            'Reply with the JSON object only.')

def extract_json(reply):
    m = re.search(r"\\{.*\\}", reply, re.S)                  # tolerate text around the object
    return json.loads(m.group(0)) if m else None

def generate(messages, max_new_tokens=60):
    enc = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    with torch.no_grad():
        out = lm.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()

def run_extraction(build_messages, label):
    valid = correct = 0
    wrong = []
    for text, gold in PAYMENTS:
        try:
            data = Expense.model_validate(extract_json(generate(build_messages(text)))).model_dump()
            valid += 1
        except (ValidationError, json.JSONDecodeError, TypeError) as e:
            wrong.append((text, "invalid: " + type(e).__name__))
            continue
        if data == gold:
            correct += 1
        else:
            wrong.append((text, data))
    print(f"{label:<28} valid {valid}/10, fully correct {correct}/10")
    for text, got in wrong:
        print(f"   {text[:44]:<44} -> {got}")

plain = lambda text: [{"role": "system", "content": SYS_JSON}, {"role": "user", "content": text}]
print("example reply:", generate(plain(PAYMENTS[0][0])), "\\n")
run_extraction(plain, "ask for JSON")
''', ns=G),
 h3('Attempt 2: add a worked example'),
 py('''
SYS_FEW = SYS_JSON + """
Example: "Train ticket in Madrid, 64 EUR." -> {"amount": 64, "currency": "EUR", "city": "Madrid"}"""
in_system = lambda text: [{"role": "system", "content": SYS_FEW}, {"role": "user", "content": text}]
run_extraction(in_system, "example in the system prompt")

as_turns = lambda text: [{"role": "system", "content": SYS_JSON},
                         {"role": "user", "content": "Train ticket in Madrid, 64 EUR."},
                         {"role": "assistant", "content": '{"amount": 64, "currency": "EUR", "city": "Madrid"}'},
                         {"role": "user", "content": text}]
run_extraction(as_turns, "example as a previous turn")
''', ns=G),
 p('The plain request was right 9 times out of 10; the miss read "1,250 INR" as 1, tripped by the thousands separator. Adding a worked example to the system '
   'prompt made things much worse: the model copied the example\'s values ("Madrid", 64, EUR) into most answers, and all but one of those wrong answers were '
   'perfectly valid JSON. The same example given as a previous user and assistant turn caused no copying. Two lessons: measure every prompt change, because '
   '"add an example" is not automatically an improvement; and schema validation catches malformed output, not wrong values. A cheap grounding rule, such as '
   'requiring the extracted city and amount to appear in the input text, would have rejected every copied value.'),
 h3('Getting structured output reliably in production'),
 table(['Technique', 'What it guarantees', 'Notes'], [
  ['Schema validation (Pydantic, JSON Schema)', 'Nothing invalid reaches your code', 'Always do this, whatever else you use'],
  ['Repair retry with the error message', 'Often fixes format slips', 'Bounded attempts; log failures for review'],
  ['Provider structured-output / JSON-schema modes', 'Output parses and matches the schema', 'Offered by several hosted APIs; check which schema features are supported'],
  ['Constrained decoding (grammars)', 'Only tokens that keep the output valid can be sampled', 'Open-source servers and libraries implement this for self-hosted models'],
  ['Tool / function calling', 'Arguments arrive as structured data', 'The same validation applies to the arguments'],
 ]),
 note('Valid is not the same as correct. A schema guarantees the shape; only an evaluation set tells you whether the values are right, which is why both numbers '
      'are reported above.'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('llm-tools', 'Function Calling and the Tool Loop', [
 p('With function calling, the model does not run anything. It returns a request, "call <code>get_order_status</code> with <code>{"order_id": 98231}</code>", '
   'and <strong>your code</strong> decides whether to run it, runs it, and sends the result back for the next model turn. The loop and its safety checks are '
   'ordinary code and should be tested like ordinary code.'),
 p('To test the loop deterministically, the model below is a <strong>scripted stand-in</strong> that returns pre-written turns in the format hosted APIs use. '
   'The loop, the validation and the limits are the real code under test.'),
 py('''
import json
from pydantic import BaseModel, Field, ValidationError

class OrderStatusArgs(BaseModel):
    order_id: int = Field(gt=0)

class RefundArgs(BaseModel):
    order_id: int = Field(gt=0)
    amount: float = Field(gt=0, le=500)                       # refunds above 500 need a human

ORDERS = {98231: {"status": "delivered", "total": 129.0}}
def get_order_status(order_id): return ORDERS.get(order_id, {"error": "not found"})
def issue_refund(order_id, amount): return {"refunded": amount, "order_id": order_id}

TOOLS = {"get_order_status": (OrderStatusArgs, get_order_status, "read"),
         "issue_refund":     (RefundArgs, issue_refund, "write")}

def run_agent(model, user_msg, allow_writes=False, max_steps=5):
    history = [{"role": "user", "content": user_msg}]
    for step in range(max_steps):
        turn = model(history)
        history.append(turn)
        if turn["type"] == "text":
            return turn["content"], history
        name, raw = turn["name"], turn["arguments"]
        if name not in TOOLS:
            result = {"error": f"unknown tool {name}"}
        else:
            schema, fn, kind = TOOLS[name]
            try:
                args = schema.model_validate(json.loads(raw))
                if kind == "write" and not allow_writes:
                    result = {"error": "write tools need approval; ask the user to confirm"}
                else:
                    result = fn(**args.model_dump())
            except (ValidationError, json.JSONDecodeError) as e:
                result = {"error": "invalid arguments: " + str(e).splitlines()[0]}
        print(f"  step {step}: {name}({raw}) -> {result}")
        history.append({"role": "tool", "name": name, "content": json.dumps(result)})
    return "Stopped: step limit reached", history

def scripted(turns):
    it = iter(turns)
    return lambda history: next(it)
''', ns=G),
 py('''
print("1. a normal lookup")
model = scripted([{"type": "tool_call", "name": "get_order_status", "arguments": '{"order_id": 98231}'},
                  {"type": "text", "content": "Order 98231 was delivered."}])
print("  answer:", run_agent(model, "Where is order 98231?")[0])

print("2. the model invents arguments the schema rejects")
model = scripted([{"type": "tool_call", "name": "issue_refund", "arguments": '{"order_id": 98231, "amount": 5000}'},
                  {"type": "text", "content": "I could not issue that refund."}])
print("  answer:", run_agent(model, "Refund my order", allow_writes=True)[0])

print("3. a write without approval is blocked")
model = scripted([{"type": "tool_call", "name": "issue_refund", "arguments": '{"order_id": 98231, "amount": 129}'},
                  {"type": "text", "content": "Please confirm the refund of 129."}])
print("  answer:", run_agent(model, "Refund my order")[0])

print("4. a model stuck in a loop hits the step limit")
model = lambda history: {"type": "tool_call", "name": "get_order_status", "arguments": '{"order_id": 1}'}
print("  answer:", run_agent(model, "Where is order 1?", max_steps=3)[0])
''', ns=G),
 ul(['Validate every argument; the model can produce any JSON, including amounts and IDs nobody asked for.',
     'Separate read tools from write tools, and require approval (or a policy check) for anything that changes state or spends money.',
     'Cap steps, tokens and wall-clock time; return tool errors to the model as data so it can recover, but never retry forever.',
     'Tool results are untrusted input to the next turn: a web page or email returned by a tool can contain injected instructions.',
     'Make write tools idempotent (pass a request ID) so a retried call cannot refund twice.']),
 not_run('the request shape for a hosted API differs by provider, but every major one follows this pattern: you send tool definitions as JSON Schema with the '
         'messages, the response contains a tool-use block with a name and arguments, and you reply with a tool-result message.'),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('llm-hallucination', 'Hallucination, Grounding and Uncertainty', [
 p('A language model produces fluent text whether or not it knows the answer, because its training rewards plausible continuations, not truth. Asking the '
   'model on this page about an event that has not happened:'),
 py('''
q = "Who won the 2031 FIFA World Cup?"
print("plain:     ", chat(q))
print("permission:", chat(q, system="If you do not know, or the event has not happened yet, say you do not know."))
context = "Context: The 2031 FIFA World Cup has not been played yet. Tournaments are held every four years."
print("grounded:  ", chat(f"{context}\\n\\nUsing only the context, answer: {q}"))
''', ns=G),
 p('Telling the model it may say "I don\'t know" did not help: it simply named a different winner. Only putting the fact in the context changed the answer. '
   'Instructions cannot add knowledge; grounding can. Larger models follow abstention instructions far better than this one, but confident fabrication about '
   'things outside the training data remains a property of every model family, which is why grounding and verification are engineering requirements.'),
 h3('Detecting uncertainty with self-consistency'),
 p('Models are often less consistent when they are guessing. Sampling several answers at a non-zero temperature and checking agreement is a cheap uncertainty '
   'signal. It costs one call per sample and is a heuristic, not a guarantee: a model can be consistently wrong.'),
 py('''
def sample(user, n=6, temperature=0.9, max_new_tokens=25):
    enc = tok.apply_chat_template([{"role": "user", "content": user}], add_generation_prompt=True, return_tensors="pt", return_dict=True)
    torch.manual_seed(1)
    with torch.no_grad():
        out = lm.generate(**enc, do_sample=True, temperature=temperature, top_p=0.95, max_new_tokens=max_new_tokens,
                          num_return_sequences=n, pad_token_id=tok.eos_token_id)
    return [tok.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for o in out]

def agreement(answers, keywords):
    hits = [next((k for k in keywords if k.lower() in a.lower()), None) for a in answers]
    top = Counter(h for h in hits if h).most_common(1)
    return (top[0][0], top[0][1] / len(answers)) if top else (None, 0.0)

for q, keys in [("What is the capital of France?", ["Paris", "Lyon", "Marseille"]),
                ("Who won the 2031 FIFA World Cup?", ["Brazil", "Argentina", "France", "Germany", "Spain", "England", "Uruguay", "Italy", "not"])]:
    answers = sample(q)
    print(q)
    for a in answers:
        print("   -", a[:80])
    print("   most common answer and agreement:", agreement(answers, keys))
''', ns=G),
 p('For Paris, all six samples agree. For the 2031 question the samples scatter: a made-up winner, refusals and invented match-ups, with the most common '
   'answer appearing once in six. Low agreement is a useful trigger to abstain, retrieve, or route to a human.'),
 h3('Mitigations, in order of effect'),
 table(['Mitigation', 'What it addresses'], [
  ['Ground the answer in retrieved documents (RAG) and ask for citations', 'Missing or out-of-date knowledge; makes answers checkable'],
  ['Allow and reward "I don\'t know" in the prompt and the evaluation', 'Forced guessing'],
  ['Verify claims against sources in code (numbers, IDs, quotes)', 'Fabricated specifics'],
  ['Use tools for facts and arithmetic (database lookups, a calculator)', 'Knowledge and computation the model cannot do reliably'],
  ['Measure hallucination rate on an evaluation set and track it per release', 'Regressions when prompts or models change'],
  ['Human review for high-stakes outputs', 'The residual risk no technique removes'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('llm-reliability', 'Timeouts, Retries and Rate Limits', [
 p('Hosted model APIs fail in predictable ways: rate-limit responses (HTTP 429) when you exceed your quota, overload and server errors (5xx), and slow responses. '
   'Production code needs timeouts, retries with exponential backoff and jitter, a client-side rate limiter and a circuit breaker. The API below is a '
   '<strong>simulated</strong> flaky service with a fake clock, so the behaviour is reproducible; the retry, limiter and breaker are real code.'),
 py('''
import random

class Clock:
    def __init__(self): self.t = 0.0
    def sleep(self, s): self.t += s

class TransientError(Exception): pass          # 429 or 5xx: worth retrying
class PermanentError(Exception): pass          # 400 or 401: retrying will not help

def call_with_retries(fn, clock, max_attempts=5, base=0.5, cap=8.0, deadline=20.0, rng=random.Random(0)):
    start = clock.t
    for attempt in range(1, max_attempts + 1):
        try:
            return fn(), attempt
        except PermanentError:
            raise
        except TransientError:
            if attempt == max_attempts:
                raise
            delay = rng.uniform(0, min(cap, base * 2 ** attempt))      # "full jitter" backoff
            if clock.t + delay - start > deadline:
                raise TimeoutError("retry budget exhausted")
            clock.sleep(delay)

def flaky_api(fail_rate, rng):
    def call():
        if rng.random() < fail_rate:
            raise TransientError("429 rate limited")
        return "ok"
    return call

rng = random.Random(42)
for fail_rate in (0.1, 0.3, 0.6):
    clock, ok, attempts = Clock(), 0, []
    for _ in range(1000):
        try:
            _, n = call_with_retries(flaky_api(fail_rate, rng), clock)
            ok += 1; attempts.append(n)
        except (TransientError, TimeoutError):
            pass
    print(f"failure rate {fail_rate:.0%}: {ok / 10:.1f}% of requests succeed, "
          f"mean attempts {sum(attempts) / len(attempts):.2f}, total waiting {clock.t:,.0f} s")
''', ns=G),
 p('Jitter matters: if a thousand clients back off by exactly 1, 2 and 4 seconds, they all retry at the same instant and overload the service again. '
   'Random delays spread the retries out. Retries also multiply load during an outage, which is what a circuit breaker prevents.'),
 h3('A token-bucket rate limiter and a circuit breaker'),
 py('''
class TokenBucket:
    """Allow `rate` units per second with bursts up to `capacity`. Units can be requests or LLM tokens."""
    def __init__(self, rate, capacity, clock):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.level, self.last = capacity, clock.t
    def acquire(self, units=1):
        self.level = min(self.capacity, self.level + (self.clock.t - self.last) * self.rate)
        self.last = self.clock.t
        if self.level < units:
            wait = (units - self.level) / self.rate
            self.clock.sleep(wait)
            self.level, self.last = units, self.clock.t
        self.level -= units

clock = Clock()
bucket = TokenBucket(rate=1000, capacity=4000, clock=clock)      # e.g. 60,000 tokens per minute
for tokens in [1500] * 10:
    bucket.acquire(tokens)
print(f"10 requests of 1,500 tokens took {clock.t:.1f} s of waiting (budget 1,000 tokens/s, burst 4,000)")

class CircuitBreaker:
    def __init__(self, threshold, cooldown, clock):
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.failures, self.opened_at = 0, None
    def call(self, fn):
        if self.opened_at is not None:
            if self.clock.t - self.opened_at < self.cooldown:
                raise RuntimeError("circuit open: fail fast, use the fallback")
            self.opened_at = None                                # half-open: let one request through
        try:
            result = fn(); self.failures = 0; return result
        except TransientError:
            self.failures += 1
            if self.failures >= self.threshold:
                self.opened_at = self.clock.t
            raise

clock, rng = Clock(), random.Random(7)
breaker, outcomes = CircuitBreaker(threshold=3, cooldown=30, clock=clock), Counter()
for second in range(120):
    clock.t = second
    down = 20 <= second < 70                                    # the provider is down for 50 seconds
    try:
        breaker.call(flaky_api(1.0 if down else 0.0, rng)); outcomes["ok"] += 1
    except TransientError:
        outcomes["failed call"] += 1
    except RuntimeError:
        outcomes["failed fast"] += 1
print(dict(outcomes), "- only", outcomes["failed call"], "requests reached the failing provider")
''', ns=G),
 table(['Practice', 'Detail'], [
  ['Timeouts on every call', 'Separate connect and read timeouts; streaming needs a time-to-first-token and an idle timeout'],
  ['Retry only transient errors', '429, 5xx, timeouts; never 400 (bad request) or 401 (bad key)'],
  ['Honour Retry-After headers', 'When the provider says how long to wait, use it instead of your own backoff'],
  ['Budget retries', 'A total deadline per user request, so retries cannot exceed the latency target'],
  ['Fallbacks', 'A second model or region, a cached answer, or a graceful "try again later"'],
  ['Idempotency', 'Retries must not repeat side effects; pass request IDs to tools'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('llm-caching', 'Exact and Semantic Caching', [
 p('Many applications send the same or similar questions repeatedly. An <strong>exact cache</strong> keyed on the normalised request is always safe. A '
   '<strong>semantic cache</strong> returns a stored answer when a new question\'s embedding is close enough to an old one; it saves more calls and is also '
   'much riskier, because "close in embedding space" is not "same meaning". The embeddings below come from a real sentence-embedding model '
   '(all-MiniLM-L6-v2) running locally.'),
 py('''
import hashlib, numpy as np
from sentence_transformers import SentenceTransformer

embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")

def exact_key(model, system, user, params):
    norm = " ".join(user.lower().split())
    return hashlib.sha256(json.dumps([model, system, norm, params], sort_keys=True).encode()).hexdigest()[:16]

print(exact_key("m1", "sys", "How do I reset my password?", {"t": 0}) == exact_key("m1", "sys", "how do i  reset my PASSWORD?", {"t": 0}))
print(exact_key("m1", "sys", "How do I reset my password?", {"t": 0}) == exact_key("m2", "sys", "How do I reset my password?", {"t": 0}))

pairs = [("How do I reset my password?", "I forgot my password, how can I change it?", "same"),
         ("What are your opening hours?", "When are you open?", "same"),
         ("Cancel my order", "Do not cancel my order", "DIFFERENT"),
         ("Refund for order 1234", "Refund for order 1243", "DIFFERENT"),
         ("How do I delete my account?", "How do I delete my last message?", "DIFFERENT"),
         ("Is the API down?", "Explain how photosynthesis works", "DIFFERENT")]
E = embedder.encode([s for a, b, _ in pairs for s in (a, b)], normalize_embeddings=True)
print(f"\\n{'cosine':>7}  meaning    pair")
for i, (a, b, label) in enumerate(pairs):
    print(f"{float(E[2 * i] @ E[2 * i + 1]):>7.3f}  {label:<9}  {a!r} / {b!r}")
''', ns=G),
 p('The numbers make the risk concrete. "Cancel my order" and "Do not cancel my order" score higher than a genuine paraphrase pair, and order 1234 versus '
   '1243 scores about the same as that paraphrase. No threshold separates these pairs correctly: any threshold low enough to accept "When are you open?" as '
   'a repeat of "What are your opening hours?" also returns the cancellation answer to a user who asked not to cancel. Sentence embeddings encode topic '
   'far more strongly than negation or exact identifiers.'),
 table(['Cache', 'Saves', 'Use when'], [
  ['Exact (normalised request + model + parameters)', 'Repeated identical calls', 'Always; include model version, system prompt and parameters in the key'],
  ['Semantic', 'Paraphrased repeats', 'Answers do not depend on details such as IDs, negation or the user; validate a threshold on labelled pairs; scope per tenant'],
  ['Provider prompt caching', 'Re-processing a long shared prefix', 'Long system prompts, documents or examples reused across calls'],
  ['Retrieval and embedding caches', 'Re-embedding unchanged text', 'RAG ingestion and repeated queries; key on a content hash'],
 ]),
 note('Never share a semantic cache across users when answers can contain personal or tenant data, and expire entries when the underlying facts change.'),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('llm-serving', 'Serving: KV Cache, Batching and Quantisation', [
 p('Self-hosting a model means owning its latency and throughput. Three mechanisms matter most: the KV cache, batching and quantisation. All three are measured '
   'below on SmolLM2 on CPU; GPU servers show the same effects at much larger scale.'),
 h3('The KV cache'),
 py('''
def generate_manual(prompt_ids, n, use_cache):
    x, past = prompt_ids, None
    t = time.perf_counter()
    with torch.no_grad():
        for _ in range(n):
            if use_cache:
                out = lm(x if past is None else x[:, -1:], past_key_values=past, use_cache=True)
                past = out.past_key_values
            else:
                out = lm(x, use_cache=False)                 # recompute attention over the whole sequence
            x = torch.cat([x, out.logits[:, -1:].argmax(-1)], dim=1)
    return x, time.perf_counter() - t

prompt_ids = tok(LONG_TEXT[:900], return_tensors="pt").input_ids
a, t_cache = generate_manual(prompt_ids, 30, use_cache=True)
b, t_plain = generate_manual(prompt_ids, 30, use_cache=False)
print(f"prompt {prompt_ids.shape[1]} tokens, 30 new tokens")
print(f"with KV cache {t_cache:.2f} s, without {t_plain:.2f} s, identical output: {torch.equal(a, b)}")

def kv_bytes_per_token(layers, kv_heads, head_dim, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * bytes_per_value       # keys and values

small = kv_bytes_per_token(c.num_hidden_layers, c.num_key_value_heads, c.hidden_size // c.num_attention_heads)
print(f"\\nSmolLM2-135M: {small / 1024:.1f} KiB of KV cache per token in 16-bit")
# a published 8B configuration: 32 layers, 8 KV heads of size 128 (grouped-query attention)
big = kv_bytes_per_token(32, 8, 128)
for ctx, batch in [(8_192, 1), (8_192, 32), (128_000, 1)]:
    print(f"8B-class model, {ctx:>7,} tokens x batch {batch:>2}: {big * ctx * batch / 2**30:6.1f} GiB of KV cache")
''', ns=G),
 p('At long contexts and large batches the KV cache, not the weights, fills GPU memory and limits how many requests can be served at once. Grouped-query '
   'attention (fewer KV heads), quantised caches and paged allocation (as in vLLM\'s PagedAttention) all exist to shrink or pack it.'),
 h3('Batching'),
 py('''
tok.padding_side = "left"                      # decoder-only models pad on the left so every row ends at the same position
prompts = [tok.apply_chat_template([{"role": "user", "content": t}], add_generation_prompt=True, tokenize=False) for t, _ in TICKETS[:8]]

def throughput(batch_size, new_tokens=20):
    t = time.perf_counter()
    for i in range(0, len(prompts), batch_size):
        enc = tok(prompts[i:i + batch_size], return_tensors="pt", padding=True)
        with torch.no_grad():
            lm.generate(**enc, max_new_tokens=new_tokens, min_new_tokens=new_tokens, do_sample=False, pad_token_id=tok.pad_token_id)
    return len(prompts) * new_tokens / (time.perf_counter() - t)

for bs in (1, 4, 8):
    print(f"batch size {bs}: {throughput(bs):6.0f} generated tokens/s")
''', ns=G),
 p('Decoding one sequence leaves most of the hardware idle waiting for weights to be read; a batch reuses each weight read for many sequences, so throughput '
   'rises with batch size until compute or KV-cache memory runs out. Servers such as vLLM and TGI use <strong>continuous batching</strong>: new requests join the '
   'running batch at each step instead of waiting for the whole batch to finish. The trade-off is that larger batches raise each request\'s latency.'),
 h3('Quantisation'),
 py('''
import gc, os, tempfile
from torch.ao.quantization import quantize_dynamic

def size_mb(model):
    path = os.path.join(tempfile.mkdtemp(), "weights.pt")
    torch.save(model.state_dict(), path)
    return os.path.getsize(path) / 1e6

def next_token_logp(model, texts):
    out = []
    for t in texts:
        enc = tok.apply_chat_template([{"role": "user", "content": t}], add_generation_prompt=True, return_tensors="pt", return_dict=True)
        with torch.no_grad():
            out.append(model(**enc).logits[0, -1].log_softmax(-1))
    return out

def reply(model, text):
    enc = tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, return_tensors="pt", return_dict=True)
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=15, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)

texts = [t for t, _ in TICKETS[:12]]
ref, ref_reply, ref_size = next_token_logp(lm, texts), reply(lm, texts[1]), size_mb(lm)   # the float32 model first

quantize_dynamic(lm, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)   # int8 weights for the linear layers
print(f"float32 {ref_size:.0f} MB -> int8 linear layers {size_mb(lm):.0f} MB "
      "(the embedding matrix, shared with the output layer, stays float32)")
quant = next_token_logp(lm, texts)
top1 = sum(int(a.argmax() == b.argmax()) for a, b in zip(ref, quant))
kl = sum(torch.sum(a.exp() * (a - b)).item() for a, b in zip(ref, quant)) / len(texts)   # KL(original || quantised)
print(f"same most-likely first token on {top1}/12 prompts, mean KL divergence {kl:.2f}")
print(" float32:", repr(ref_reply))
print("    int8:", repr(reply(lm, texts[1])))

lm = None; gc.collect()                                  # reload the float32 model for the rest of the guide
lm = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32).eval()
''', ns=G),
 p('Half the memory, and a different model. Quantising every linear layer of this small model with one dynamic int8 scheme changed its next-token distribution '
   'enough to change the first token on several prompts, and its replies diverge from there. Small models are more sensitive than large ones, because each '
   'weight carries more of the behaviour, and this is the crudest scheme. Production quantisation uses methods calibrated on sample data (GPTQ, AWQ), keeps '
   'sensitive layers in higher precision, and is accepted only after the evaluation set passes.'),
 table(['Precision', 'Bytes per parameter', '8B model weights', 'Typical use'], [
  ['float32', '4', '32 GB', 'Training master weights, CPU inference'],
  ['bfloat16 / float16', '2', '16 GB', 'Standard GPU inference and training'],
  ['int8 / FP8', '1', '8 GB', 'Inference with small quality loss on most tasks'],
  ['4-bit (GPTQ, AWQ, NF4, GGUF Q4)', '~0.5', '~4–5 GB', 'Local and memory-bound serving; QLoRA fine-tuning'],
 ]),
 note('Measure quantised models on your own evaluation set: average benchmark scores can hide large drops on specific tasks such as arithmetic, code or '
      'non-English text.'),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('llm-eval', 'Evaluating LLM Features', [
 p('An LLM feature without an evaluation set cannot be changed safely: every prompt edit, model upgrade or parameter change is a guess. The evaluation set is a '
   'versioned file of inputs with expected outputs or checks, run automatically like a test suite.'),
 py('''
def token_f1(pred, gold):
    p, g = re.findall(r"\\w+", pred.lower()), re.findall(r"\\w+", gold.lower())
    common = sum((Counter(p) & Counter(g)).values())
    if common == 0:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)

cases = [("Paris", "Paris"), ("The capital is Paris.", "Paris"), ("Lyon", "Paris"), ("paris, France", "Paris")]
for pred, gold in cases:
    print(f"{pred!r:<26} exact={pred.strip() == gold!s:<5} normalised={pred.lower().strip(' .') == gold.lower()!s:<5} F1={token_f1(pred, gold):.2f}")
''', ns=G),
 h3('A regression suite for the classifier'),
 py('''
def check(name, value, threshold):
    status = "PASS" if value >= threshold else "FAIL"
    print(f"{status}  {name:<38} {value:.2f} (threshold {threshold})")
    return value >= threshold

acc_scored, P_scored, preds_scored = evaluate_scored(FEW)
per_class = {l: sum(p == y == l for p, (_, y) in zip(preds_scored, TICKETS)) / sum(y == l for _, y in TICKETS) for l in LABELS}
results = [check("overall accuracy", acc_scored, 0.70)]
results += [check(f"recall: {l}", r, 0.50) for l, r in per_class.items()]
print("suite passed" if all(results) else "suite FAILED: do not ship this prompt")
''', ns=G),
 p('The suite fails, as it should: the best prompt for this model recognises no pipeline tickets at all, which the overall accuracy alone would hide. Run in '
   'CI, a check like this stops a prompt or model change from shipping when it lowers any metric that matters. Set thresholds from what the product needs, '
   'not from what the current model happens to achieve.'),
 table(['Check type', 'Example', 'Cost'], [
  ['Exact / normalised match', 'Labels, IDs, numbers', 'Free'],
  ['Schema and rule checks', 'Valid JSON, required fields, no PII, length limits', 'Free'],
  ['Reference overlap (F1, ROUGE)', 'Short answers with a known reference', 'Free; weak for open-ended text'],
  ['Embedding similarity to a reference', 'Paraphrased answers', 'Cheap; misses negation and wrong numbers'],
  ['LLM-as-judge with a rubric', 'Helpfulness, tone, faithfulness to sources', 'Costs a model call; validate the judge against human labels'],
  ['Human review', 'High-stakes or ambiguous outputs', 'Expensive; sample and use to calibrate the automatic checks'],
 ]),
 h3('LLM-as-judge pitfalls'),
 ul(['<strong>Position bias</strong>: in pairwise comparisons judges often favour the first (or second) answer; run both orders and count only consistent wins.',
     '<strong>Verbosity bias</strong>: longer answers tend to be preferred; specify that length is not quality.',
     '<strong>Self-preference</strong>: a model may rate outputs in its own style higher; use a different model family as judge where it matters.',
     '<strong>Unvalidated judges</strong>: measure the judge\'s agreement with human labels on a sample before trusting its scores.']),
]))

# ------------------------------------------------------------------------------------------------ 11
S.append(('llm-routing', 'Model Selection and Routing', [
 p('There is rarely one right model. A common production pattern is a <strong>cascade</strong>: a small, cheap model handles the cases where it is confident, and '
   'the rest go to a larger model or a person. It only works if the confidence signal is meaningful, which can be measured. Using the label probabilities from '
   'the scored few-shot classifier:'),
 py('''
conf = P_scored.max(1).values
correct = torch.tensor([p == y for p, (_, y) in zip(preds_scored, TICKETS)])
print(f"mean confidence when right {conf[correct].mean():.2f}, when wrong {conf[~correct].mean():.2f}" if (~correct).any()
      else "no errors to compare")
print(f"\\n{'threshold':>9} {'kept':>6} {'accuracy on kept':>17} {'escalated':>10}")
for th in (0.0, 0.5, 0.6, 0.7, 0.8, 0.9):
    keep = conf >= th
    acc_kept = correct[keep].float().mean().item() if keep.any() else float("nan")
    print(f"{th:>9.1f} {int(keep.sum()):>6} {acc_kept:>17.0%} {int((~keep).sum()):>10}")
''', ns=G),
 p('Confidence carries real signal here: the classifier is more confident when right than when wrong, so raising the threshold raises accuracy on the '
   'tickets it keeps. The cost is coverage: the 0.9 threshold keeps fewer than a third of tickets and escalates the rest. Whether that trade is worth it is a '
   'business decision (the price of a wrong label versus the price of escalation), and it must be re-measured whenever the model or prompt changes, because '
   'confidence is only as useful as its calibration.'),
 table(['Decide on', 'Questions to ask'], [
  ['Quality', 'Does it pass your evaluation set? Which failure types remain?'],
  ['Latency', 'Time to first token and total time at your prompt and output lengths, at peak load'],
  ['Cost', 'Per request at real token counts, including retries, caching and judge calls'],
  ['Context and modality', 'Does the input fit? Are images, audio or tool use needed?'],
  ['Data and compliance', 'Where data is processed and stored, retention, region, licence of open weights'],
  ['Operations', 'Hosted API (no infrastructure, vendor limits) versus self-hosted (control, GPU cost and on-call)'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 12
S.append(('llm-interview', 'Interview Questions', [
 *F.qas([
  ('Why are output tokens more expensive and slower than input tokens?',
   'Input tokens are processed in one parallel prefill pass. Output tokens are generated one per forward pass, each reading all the weights and the KV cache, so '
   'decoding is memory-bandwidth bound and occupies the hardware longer per token.'),
  ('How do you make an LLM return valid JSON reliably?',
   'Validate against a schema in code, always. Then use the strongest mechanism available: provider structured-output modes or constrained decoding, function '
   'calling for arguments, and a bounded repair retry that shows the model the validation error. Measure correctness separately from validity.'),
  ('A classification prompt sometimes returns labels outside the allowed set. Fix it.',
   'Constrain the output: score each allowed label\'s probability (or use enum constraints in a structured-output mode) instead of free generation. This '
   'guarantees a valid label and gives a confidence score usable for routing.'),
  ('What is the difference between a prompt cache and a semantic cache?',
   'A prompt cache (provider-side) reuses the computed prefix of identical prompt beginnings; it is exact and safe. A semantic cache returns a stored answer for '
   'a similar question by embedding distance; it saves more but can return wrong answers for negations, different IDs or other users\' data.'),
  ('Your LLM feature times out under load. What do you check and change?',
   'Output length, batch and queue sizes, rate-limit responses, and time to first token versus total time. Then add timeouts and retry budgets, stream '
   'responses, cap output tokens, cache, route easy requests to a smaller model and add a fallback provider.'),
  ('How do you design retries for a rate-limited LLM API?',
   'Retry only transient errors (429, 5xx, timeouts) with exponential backoff and jitter, honour Retry-After, cap attempts and total time, rate-limit on the '
   'client by tokens per minute, and use a circuit breaker so an outage does not multiply load.'),
  ('What is function calling and where does the risk sit?',
   'The model returns a structured request to call a named tool; your code executes it. The risk is in the execution: validate arguments, separate read and '
   'write tools, require approval for side effects, cap steps and treat tool output as untrusted input.'),
  ('How would you reduce hallucinations in a customer-facing assistant?',
   'Ground answers in retrieved, permission-filtered documents with citations; allow "I don\'t know"; verify specifics in code; use tools for facts; evaluate '
   'hallucination rate on a test set per release; escalate low-confidence cases to humans.'),
  ('How do you know whether a prompt change is an improvement?',
   'Run both prompts on a versioned evaluation set with the metrics that matter (accuracy, validity, per-class recall, cost, latency) and compare; check failures '
   'by hand; use a held-out set so the prompt is not tuned to the test cases.'),
  ('What is the KV cache and how big does it get?',
   'Stored keys and values for every previous token and layer, so each decode step processes only the new token. Size per token is 2 × layers × KV heads × head '
   'dimension × bytes; for an 8B-class model with GQA that is about 128 KiB per token in 16-bit, so 4 GiB at 32k tokens.'),
  ('Why does batching increase throughput but also latency?',
   'Decoding is bound by reading weights; a batch reuses each read for many sequences, so tokens per second rise. Each request waits for the batch step and '
   'shares compute, so its own latency rises. Continuous batching reduces the waiting.'),
  ('When would you choose a small model over a large one?',
   'When it passes your evaluation for the task, especially for narrow, high-volume tasks such as classification or extraction, where latency and cost dominate; '
   'often in a cascade with a large model for low-confidence cases.'),
  ('What are the pitfalls of using an LLM as a judge?',
   'Position, verbosity and self-preference biases and unvalidated scores. Mitigate with both-order comparisons, rubrics, a different judge family and '
   'measured agreement with human labels.'),
  ('How do you estimate the cost of an LLM batch job?',
   'Count real tokens with the model\'s tokenizer on a sample, multiply input and output tokens by their prices per request, add retries and judge calls, '
   'and apply cache and batch discounts. Output length is usually the biggest lever.'),
  ('How do chat templates matter when self-hosting a model?',
   'Messages are rendered into one string with model-specific special tokens. A wrong template degrades quality silently; use the tokenizer\'s own template and '
   'test that system, user and tool messages render as the model was trained.'),
 ]),
]))


def sections():
    return S
