"""Guide: Fine-Tuning LLMs (Generative AI track, part of module 7 of the GenAI Engineering masterclass).

Every example runs when the page is generated and its real output is shown: LoRA written from scratch and checked against PyTorch, a real
LoRA fine-tune of SmolLM2-135M-Instruct with Hugging Face PEFT on CPU, quantisation of the model's real weights, and a real DPO run.
GPU-only code (QLoRA with bitsandbytes) is labelled as not executed.
"""
from adv_common import *
import ml_kit as F

S = []
T = py_shared('genft')


def not_run(why):
    return note(f'Not executed here: {why}')


# ------------------------------------------------------------------------------------------------ 1
S.append(('ft-when', 'Prompting, RAG or Fine-Tuning?', [
 p('Fine-tuning changes a model\'s weights with your own examples. It is powerful and often the wrong first step: it needs labelled data, evaluation, '
   'infrastructure and a plan for every future base-model upgrade. The usual order is prompt first, then retrieval, then fine-tuning, and to fine-tune only '
   'when measurements show the cheaper options cannot reach the target.'),
 table(['Need', 'Best tool', 'Why'], [
  ['Current or private facts (policies, product data, tickets)', 'RAG', 'Facts change; retrieval updates without retraining and gives citations'],
  ['A format, tone or style the model does not follow reliably', 'Fine-tuning (SFT)', 'Behaviour is learnt from examples better than described'],
  ['A narrow, high-volume task (classification, extraction, routing)', 'Fine-tune a small model', 'A small tuned model can match a large prompted one at a fraction of the cost and latency'],
  ['Domain language (legal, medical, internal jargon)', 'RAG first, then fine-tuning', 'Fine-tuning teaches vocabulary and patterns, not reliable facts'],
  ['Shorter prompts at scale', 'Fine-tuning', 'Instructions and examples move into the weights'],
  ['Preferences: helpful vs. unhelpful, safe vs. unsafe', 'Preference tuning (DPO, RLHF)', 'Learns from comparisons rather than single correct answers'],
  ['A one-off task or fewer than about a hundred examples', 'Prompting', 'Not enough data to train reliably'],
 ]),
 note('Fine-tuning a hosted model is offered by several providers through their APIs; self-hosted fine-tuning of open-weights models, shown below, gives '
      'full control over data, method and serving at the cost of running the infrastructure.'),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('ft-data', 'Training Data for Supervised Fine-Tuning', [
 p('Supervised fine-tuning (SFT) trains on conversations: a prompt and the exact response you want. Data quality dominates results: a few hundred clean, '
   'consistent, representative examples beat thousands of noisy ones. The task here: classify support tickets into four categories, which the base model '
   'did poorly in the LLM Engineering guide. Training uses 80 tickets; the 24 evaluation tickets are kept separate.'),
 py('''
import random, time, torch
from collections import Counter
from transformers import AutoTokenizer, AutoModelForCausalLM
from tickets import TICKETS, TRAIN, LABELS      # 24 evaluation tickets, 80 training tickets, written for this site

torch.manual_seed(0); torch.set_num_threads(4)
NAME = "HuggingFaceTB/SmolLM2-135M-Instruct"
tok = AutoTokenizer.from_pretrained(NAME)
base = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32)

print("train:", len(TRAIN), dict(Counter(y for _, y in TRAIN)))
print("eval: ", len(TICKETS), dict(Counter(y for _, y in TICKETS)))
norm = lambda s: " ".join(s.lower().split())
print("exact overlaps between train and eval:", len({norm(t) for t, _ in TRAIN} & {norm(t) for t, _ in TICKETS}))
''', ns=T),
 h3('Chat formatting and loss masking'),
 p('Each example is rendered with the model\'s chat template. The loss is computed only on the response tokens: the prompt tokens get the label '
   '<code>-100</code>, which PyTorch\'s cross-entropy ignores. Without masking, the model also learns to reproduce the system prompt and ticket text, wasting '
   'capacity and slowing training.'),
 py('''
SYSTEM = "Classify the support ticket into exactly one category: billing, access, pipeline or bug. Reply with the category name only."

def prompt_text(ticket):
    return tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": ticket}],
                                   add_generation_prompt=True, tokenize=False)

def make_example(ticket, label):
    prompt_ids = tok(prompt_text(ticket)).input_ids
    answer_ids = tok(label + "<|im_end|>").input_ids           # the response, ending with the end-of-turn token
    return prompt_ids + answer_ids, [-100] * len(prompt_ids) + answer_ids

ids, labels = make_example(*TRAIN[0])
print(f"{len(ids)} tokens, of which {sum(l != -100 for l in labels)} are trained on:",
      repr(tok.decode([t for t, l in zip(ids, labels) if l != -100])))
''', ns=T),
 table(['Data check', 'Why'], [
  ['Deduplicate, and check train/eval overlap (exact and near-duplicate)', 'Leakage makes evaluation scores meaningless'],
  ['Balance classes or weight them', 'The model learns the label frequencies it sees'],
  ['One consistent answer format', 'Inconsistent formats teach inconsistent outputs'],
  ['Cover hard and edge cases, not just typical ones', 'The base model already handles easy cases'],
  ['Remove personal and secret data, or get consent', 'Models can memorise and reproduce training text'],
  ['Version the dataset with the model', 'Every result must be reproducible from a known dataset'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('ft-lora', 'LoRA from Scratch', [
 p('Full fine-tuning updates every weight. <strong>LoRA</strong> (low-rank adaptation) freezes the original weight matrix W and learns a small update '
   '<code>ΔW = B·A</code>, where A is r × d_in and B is d_out × r with a small rank r. The layer computes <code>W·x + (α/r)·B·A·x</code>. B starts at zero, so '
   'training begins exactly at the base model. Built from scratch and checked:'),
 py('''
import torch.nn as nn

class LoRALinear(nn.Module):
    def __init__(self, base_layer, r=8, alpha=16):
        super().__init__()
        self.base = base_layer
        for p in self.base.parameters():
            p.requires_grad = False                                     # the original weights stay frozen
        self.A = nn.Parameter(torch.randn(r, base_layer.in_features) * 0.01)
        self.B = nn.Parameter(torch.zeros(base_layer.out_features, r))  # zero: the update starts at nothing
        self.scale = alpha / r
    def forward(self, x):
        return self.base(x) + self.scale * (x @ self.A.T @ self.B.T)
    def merged(self):
        layer = nn.Linear(self.base.in_features, self.base.out_features, bias=self.base.bias is not None)
        layer.weight.data = self.base.weight.data + self.scale * self.B.data @ self.A.data
        if self.base.bias is not None:
            layer.bias.data = self.base.bias.data.clone()
        return layer

q_proj = base.model.layers[0].self_attn.q_proj
lora = LoRALinear(q_proj)
x = torch.randn(2, 5, q_proj.in_features)
print("output equals the base layer at initialisation:", torch.equal(lora(x), q_proj(x)))

with torch.no_grad():
    lora.B.normal_(std=0.02)                                            # pretend training changed B
print("after an update, max change in output:", f"{(lora(x) - q_proj(x)).abs().max():.4f}")
y_adapter, y_merged = lora(x), lora.merged()(x)
print(f"merged layer vs adapter: largest difference {(y_merged - y_adapter).abs().max():.1e} "
      f"on outputs up to {y_adapter.abs().max():.1f} (float32 rounding)")
full, small = q_proj.weight.numel(), lora.A.numel() + lora.B.numel()
print(f"trainable: {small:,} instead of {full:,} ({small / full:.1%}) for this matrix")
''', ns=T),
 p('Because the update can be merged into W after training, a merged LoRA model runs at exactly the base model\'s speed. Unmerged, one base model can serve '
   'many adapters, switching per request.'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('ft-train', 'Fine-Tuning SmolLM2 with LoRA', [
 p('The same idea with the Hugging Face <strong>PEFT</strong> library, applied to the attention projections of every layer. Accuracy is measured by scoring '
   'each label\'s probability (the constrained method from the LLM Engineering guide) on the 24 held-out tickets, before and after training.'),
 py('''
from peft import LoraConfig, get_peft_model

def accuracy(model):
    model.eval(); right = 0
    with torch.no_grad():
        for ticket, label in TICKETS:
            prefix = prompt_text(ticket); n = len(tok(prefix).input_ids); scores = []
            for option in LABELS:
                ids = tok(prefix + option, return_tensors="pt").input_ids
                logp = torch.log_softmax(model(ids).logits[0, :-1], -1)
                scores.append(logp[n - 1:].gather(1, ids[0, n:, None]).sum())
            right += LABELS[int(torch.stack(scores).argmax())] == label
    return right / len(TICKETS)

print(f"base model accuracy: {accuracy(base):.0%}")
config = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, task_type="CAUSAL_LM",
                    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"])
model = get_peft_model(base, config)
trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
total = sum(p.numel() for p in model.parameters())
print(f"trainable parameters: {trainable:,} of {total:,} ({trainable / total:.2%})")
''', ns=T),
 py('''
def batches(data, size, rng):
    data = data[:]; rng.shuffle(data)
    for i in range(0, len(data), size):
        chunk = data[i:i + size]; width = max(len(x) for x, _ in chunk)
        yield (torch.tensor([x + [tok.pad_token_id] * (width - len(x)) for x, _ in chunk]),
               torch.tensor([[1] * len(x) + [0] * (width - len(x)) for x, _ in chunk]),
               torch.tensor([y + [-100] * (width - len(y)) for _, y in chunk]))

LR, EPOCHS = 1e-3, 4
data = [make_example(t, y) for t, y in TRAIN]
optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
rng, losses, start = random.Random(0), [], time.time()
for epoch in range(EPOCHS):
    model.train()
    for input_ids, attention_mask, labels in batches(data, 8, rng):
        loss = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels).loss
        loss.backward(); optimizer.step(); optimizer.zero_grad()
        losses.append(loss.item())
    print(f"epoch {epoch + 1}: mean loss {sum(losses[-10:]) / 10:.3f}, held-out accuracy {accuracy(model):.0%}")
print(f"{len(losses)} optimiser steps in {time.time() - start:.0f} s on CPU")

import tempfile
ADAPTER_DIR = tempfile.mkdtemp()
model.save_pretrained(ADAPTER_DIR)                     # saves only the adapter weights and config
''', ns=T),
 p('Eighty examples and four epochs moved held-out accuracy from 33% to 83%, while training under 1% of the parameters. Accuracy dipped after the first '
   'epoch before climbing: the first updates disturb the model before they help, which is why you evaluate every epoch instead of trusting the training loss. '
   'For comparison, the best prompt in the LLM Engineering guide reached 46% with this same model. For a narrow, high-volume task, a small fine-tuned model '
   'is often the economical choice. Twenty-four evaluation tickets are still a small sample; a real project would evaluate on hundreds.'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('ft-forgetting', 'Catastrophic Forgetting and Regression Checks', [
 p('Training on one narrow task can damage abilities the model had before. Two checks compare the tuned model with the base model: perplexity on general text '
   'it was not trained on, and an answer to a general question. PEFT can switch the adapter off, which gives the base model back without reloading it.'),
 py('''
import math

general = ["The Pacific Ocean is the largest and deepest of the world's five oceans.",
           "Photosynthesis converts light energy into chemical energy stored in glucose.",
           "A balanced diet includes vegetables, fruit, whole grains and protein.",
           "The printing press was invented in the fifteenth century."]

def perplexity(m):
    m.eval(); total, count = 0.0, 0
    with torch.no_grad():
        for s in general:
            ids = tok(s, return_tensors="pt").input_ids
            total += m(ids, labels=ids).loss.item() * (ids.shape[1] - 1); count += ids.shape[1] - 1
    return math.exp(total / count)

def ask(m, question):
    enc = tok.apply_chat_template([{"role": "user", "content": question}], add_generation_prompt=True, return_tensors="pt", return_dict=True)
    with torch.no_grad():
        out = m.generate(**enc, max_new_tokens=25, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()

with model.disable_adapter():
    ppl_base, ans_base = perplexity(model), ask(model, "What is the capital of France?")
ppl_tuned, ans_tuned = perplexity(model), ask(model, "What is the capital of France?")
print(f"perplexity on general text: base {ppl_base:.1f}, tuned {ppl_tuned:.1f}")
print("base: ", ans_base)
print("tuned:", ans_tuned)
''', ns=T),
 p('Perplexity on the general sentences did not get worse (on four sentences, the drop says little). But the behaviour changed: asked an unrelated question, '
   'the tuned model now answers with a single word, the format it was trained to produce for tickets. A loss-based check missed a change that one '
   'behavioural check caught, which is why a regression set must test outputs, not only perplexity. Training on chat data that includes ordinary questions, '
   'or applying the adapter only to the classification endpoint, avoids leaking the format.'),
 ul(['Keep a general-capability regression set (a few hundred mixed prompts) and run it on every fine-tuned model, not only the task metric.',
     'Mixing some general instruction data into the training set, lower learning rates and fewer epochs all reduce forgetting.',
     'LoRA forgets less than full fine-tuning in most reports because the base weights are untouched, but it does not prevent forgetting.']),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('ft-quantisation', 'Quantisation: int8, int4 and NF4', [
 p('Quantisation stores weights in fewer bits: a block of weights shares one scale, and each weight becomes a small integer index. The error depends on the '
   'number of levels, the block size and outliers. Measured on a real weight matrix from SmolLM2:'),
 py('''
import numpy as np
from scipy.stats import norm

W = base.model.layers[10].mlp.down_proj.weight.detach().numpy().astype(np.float64)
print("matrix", W.shape, f"std {W.std():.4f}, largest |w| {np.abs(W).max():.3f} ({np.abs(W).max() / W.std():.0f} std)")

def absmax_quant(w, bits, block):
    q = w.reshape(-1, block)
    scale = np.abs(q).max(1, keepdims=True) / (2 ** (bits - 1) - 1)
    return (np.round(q / scale) * scale).reshape(w.shape)

def nf4_levels():
    # the 4-bit NormalFloat construction from the QLoRA paper: levels at quantiles of a normal distribution
    pos = norm.ppf(np.linspace(0.9677083, 0.5, 9)[:-1])
    neg = -norm.ppf(np.linspace(0.9677083, 0.5, 8)[:-1])
    levels = np.sort(np.concatenate([pos, [0.0], neg]))
    return levels / levels.max()

def nf4_quant(w, block=64):
    q = w.reshape(-1, block)
    scale = np.abs(q).max(1, keepdims=True)
    levels = nf4_levels()
    idx = np.abs(q[..., None] / scale[..., None] - levels).argmin(-1)
    return (levels[idx] * scale).reshape(w.shape)

def rel_error(a, b):
    return np.linalg.norm(a - b) / np.linalg.norm(a)

print(f"{'scheme':<34}{'bits/weight':>12}{'relative error':>16}")
for label, Wq, bits in [("int8, one scale per tensor", absmax_quant(W, 8, W.size), 8),
                        ("int8, blocks of 64", absmax_quant(W, 8, 64), 8 + 16 / 64),
                        ("int4, one scale per tensor", absmax_quant(W, 4, W.size), 4),
                        ("int4, blocks of 64", absmax_quant(W, 4, 64), 4 + 16 / 64),
                        ("NF4, blocks of 64", nf4_quant(W), 4 + 16 / 64)]:
    print(f"{label:<34}{bits:>12.2f}{rel_error(W, Wq):>16.4f}")
''', ns=T),
 p('One scale per tensor works for int8 but collapses at 4 bits: with only 16 levels, the single weight 24 standard deviations out sets the scale, and almost '
   'every other weight rounds to zero. Blocks of 64 confine each outlier to its own block and cut the int4 error sharply, for a quarter of a bit of scale '
   'storage per weight. NF4 does better again at the same size because it places its 16 levels where normally distributed weights are dense, rather than '
   'evenly, which is why QLoRA uses it for the frozen base weights.'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('ft-memory', 'GPU Memory: Full Fine-Tuning, LoRA and QLoRA', [
 p('Memory decides what hardware a fine-tune needs. Per parameter, mixed-precision full fine-tuning with AdamW stores 16-bit weights and gradients (2 + 2 bytes), '
   'a 32-bit master copy (4) and two 32-bit Adam moments (8): about 16 bytes. LoRA stores the frozen base in 16-bit (2 bytes) and trains only the adapters. '
   'QLoRA stores the frozen base in 4-bit NF4 (about 0.5 bytes plus small quantisation constants). The estimate below excludes activations, which depend on '
   'batch size and sequence length and are reduced with gradient checkpointing.'),
 py('''
def training_gib(params_b, method, adapter_fraction=0.005):
    p = params_b * 1e9
    if method == "full":
        bytes_ = p * 16
    else:
        base_bytes = 2 if method == "lora" else 0.5 + 0.127 / 8      # NF4 + double-quantised constants (QLoRA paper)
        bytes_ = p * base_bytes + p * adapter_fraction * 16          # adapters trained with AdamW
    return bytes_ / 2**30

print(f"{'model':>6}{'full fine-tune':>16}{'LoRA':>10}{'QLoRA':>10}   (GiB, before activations)")
for size in (0.135, 1, 8, 70):
    print(f"{size:>5}B{training_gib(size, 'full'):>16,.1f}{training_gib(size, 'lora'):>10,.1f}{training_gib(size, 'qlora'):>10,.1f}")
'''),
 p('Full fine-tuning of an 8B model needs about 120 GiB before activations, more than a single 80 GB GPU holds, so it is sharded across several. LoRA brings '
   'that to about 15 GiB and QLoRA to under 5 GiB, which is what made fine-tuning models of this size practical on one workstation GPU. Activations, set by '
   'batch size and sequence length, come on top and are reduced with gradient checkpointing.'),
 h3('QLoRA configuration'),
 pre('''
import torch
from transformers import AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, quantization_config=bnb, device_map="auto")
model = prepare_model_for_kbit_training(model)          # enables gradient checkpointing, casts norms
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                         target_modules="all-linear"))
'''),
 not_run('bitsandbytes 4-bit training needs a CUDA GPU, and the environment that generates this page has none. The code follows the transformers and PEFT '
         'APIs; the LoRA run above uses the same PEFT calls on CPU.'),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('ft-dpo', 'Preference Tuning: RLHF and DPO', [
 p('SFT teaches from correct answers. Preference tuning teaches from comparisons: for a prompt, a <strong>chosen</strong> response is better than a '
   '<strong>rejected</strong> one. Classic <strong>RLHF</strong> trains a reward model on such pairs and then optimises the LLM against it with reinforcement '
   'learning (PPO). <strong>DPO</strong> (direct preference optimisation) skips the reward model: it raises the likelihood of chosen responses relative to '
   'rejected ones, measured against a frozen reference model so the policy does not drift too far.'),
 p('The DPO loss for one pair is <code>−log σ(β · [(log π(c) − log π_ref(c)) − (log π(r) − log π_ref(r))])</code>. The task here: when a customer writes in, '
   'reply by routing the ticket to the right team (chosen) rather than refusing or routing to the wrong team (rejected), which are the base model\'s real '
   'failure modes. A fresh LoRA adapter is trained; with the adapter disabled, the same model is the reference.'),
 py('''
import torch.nn.functional as Fn

with torch.no_grad():                               # start DPO from the base model with a new adapter
    model.unload()
policy = get_peft_model(base, LoraConfig(r=8, lora_alpha=16, task_type="CAUSAL_LM", target_modules=["q_proj", "v_proj"]))

REFUSALS = ["I'm sorry, but as an AI I cannot help with that request.", "Unfortunately I don't have access to your account details."]
def pairs(rows, seed):
    rng = random.Random(seed); out = []
    for ticket, label in rows:
        wrong = rng.choice([l for l in LABELS if l != label])
        rejected = rng.choice(REFUSALS + [f"Thanks, I've routed this to the {wrong} team."])
        out.append((f"Customer message: {ticket}", f"Thanks, I've routed this to the {label} team.", rejected))
    return out
train_pairs, eval_pairs = pairs(TRAIN, 0), pairs(TICKETS, 1)

def seq_logp(m, prompt, response):
    p_ids = tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, return_tensors="pt", return_dict=True)["input_ids"]
    r_ids = tok(response + "<|im_end|>", return_tensors="pt").input_ids
    ids = torch.cat([p_ids, r_ids], 1)
    logp = torch.log_softmax(m(ids).logits[0, :-1], -1)
    return logp[p_ids.shape[1] - 1:].gather(1, ids[0, p_ids.shape[1]:, None]).sum()

def prefers_chosen(m, rows):
    m.eval()
    with torch.no_grad():
        return sum(seq_logp(m, p, c) > seq_logp(m, p, r) for p, c, r in rows) / len(rows)

with policy.disable_adapter():
    print(f"base model prefers the chosen reply on {prefers_chosen(policy, eval_pairs):.0%} of held-out pairs")

DPO_LR, DPO_EPOCHS = 5e-4, 2
beta, opt = 0.1, torch.optim.AdamW([p for p in policy.parameters() if p.requires_grad], lr=DPO_LR)
rng, start = random.Random(0), time.time()
for epoch in range(DPO_EPOCHS):
    policy.train(); rng.shuffle(train_pairs); epoch_loss = 0.0
    for prompt, chosen, rejected in train_pairs:
        with torch.no_grad(), policy.disable_adapter():
            ref_c, ref_r = seq_logp(policy, prompt, chosen), seq_logp(policy, prompt, rejected)
        margin = (seq_logp(policy, prompt, chosen) - ref_c) - (seq_logp(policy, prompt, rejected) - ref_r)
        loss = -Fn.logsigmoid(beta * margin)
        loss.backward(); opt.step(); opt.zero_grad(); epoch_loss += loss.item()
    print(f"epoch {epoch + 1}: DPO loss {epoch_loss / len(train_pairs):.3f}, "
          f"held-out pairs where the chosen reply is preferred {prefers_chosen(policy, eval_pairs):.0%}")
print(f"{time.time() - start:.0f} s on CPU")
''', ns=T),
 p('Before training, the base model preferred the chosen reply on only a small fraction of held-out pairs: it finds refusals and wrong teams more likely '
   'than correct routing. After one or two epochs it preferred the chosen reply on nearly all of them. Read this as a demonstration of the mechanism, not of '
   'quality: the chosen and rejected replies follow fixed templates, which makes the preference easy to learn. Real preference data is varied and noisy, and '
   'success is measured by comparing generated answers, by people or a validated judge, not by likelihoods on templates.'),
 table(['Method', 'Needs', 'Notes'], [
  ['SFT', 'Prompt and ideal response', 'Always the first stage; teaches format and skills'],
  ['RLHF with PPO', 'Preference pairs, a reward model, RL training loop', 'Flexible and powerful; complex and unstable to tune'],
  ['DPO', 'Preference pairs and a frozen reference', 'Simple supervised-style training; the common open-source choice'],
  ['GRPO and RL with verifiable rewards', 'Prompts with automatically checkable answers (tests, maths)', 'Samples several answers per prompt and rewards the correct ones; used to train reasoning'],
  ['Distillation', 'A stronger teacher model\'s outputs or probabilities', 'Trains a small student to imitate a large model; check the teacher\'s licence terms'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('ft-serve', 'Merging, Serving and Versioning Adapters', [
 p('After training, an adapter is a small file. It can be merged into the base weights for a standalone model, or kept separate so one base model serves '
   'many adapters. Merging the classification adapter and checking the outputs are unchanged:'),
 py('''
import os
from peft import PeftModel

fresh = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32)
clf = PeftModel.from_pretrained(fresh, ADAPTER_DIR).eval()       # the classification adapter trained earlier
print("held-out accuracy after reloading the adapter:", f"{accuracy(clf):.0%}")
ids = tok(prompt_text(TICKETS[0][0]), return_tensors="pt").input_ids
with torch.no_grad():
    before = clf(ids).logits
merged = clf.merge_and_unload()
with torch.no_grad():
    after = merged(ids).logits
print(f"merged vs adapter logits: largest difference {(after - before).abs().max():.1e} on logits up to {before.abs().max():.0f}; "
      f"same predicted token at every position: {torch.equal(before.argmax(-1), after.argmax(-1))}")

size = sum(os.path.getsize(os.path.join(ADAPTER_DIR, f)) for f in os.listdir(ADAPTER_DIR))
print(f"adapter on disk: {size / 1e6:.1f} MB, versus {sum(p.numel() for p in merged.parameters()) * 4 / 1e6:.0f} MB for the float32 model")
''', ns=T),
 table(['Concern', 'Practice'], [
  ['Serving many fine-tunes', 'Keep adapters separate and load them per request; servers such as vLLM and LoRAX support multi-LoRA serving'],
  ['Latency', 'Merge when one adapter serves all traffic; merged models run at base speed'],
  ['Versioning', 'Record base model version, adapter, dataset version, hyperparameters and evaluation results together'],
  ['Base-model upgrades', 'Adapters are tied to the exact base weights; retrain and re-evaluate when the base changes'],
  ['Rollback', 'Keep the previous adapter deployable; compare on the same evaluation set before switching'],
 ]),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('ft-interview', 'Interview Questions', [
 *F.qas([
  ('When would you fine-tune instead of using RAG?',
   'When the gap is behaviour (format, style, a narrow skill, shorter prompts, lower cost per call with a smaller model), not knowledge. Facts that change belong '
   'in retrieval. Often both: RAG for facts, fine-tuning for how to use them.'),
  ('Explain LoRA and why it works.',
   'Freeze W and learn ΔW = B·A with a small rank r, scaled by α/r. Fine-tuning updates tend to be low-rank in practice, so a rank of 8 to 64 captures most of '
   'the benefit while training well under 1% of parameters; B starts at zero so training starts from the base model.'),
  ('What does QLoRA add?',
   'The frozen base is stored in 4-bit NF4 with double-quantised scales, adapters are trained in 16-bit through the dequantised weights, and paged optimiser '
   'states absorb memory spikes. It cuts base-weight memory about fourfold versus 16-bit.'),
  ('Estimate the memory for fully fine-tuning an 8B model.',
   'About 16 bytes per parameter for weights, gradients, master copy and Adam states: roughly 120 GiB before activations, so several GPUs with sharding '
   '(ZeRO or FSDP). LoRA needs about 15 GiB of base weights; QLoRA about 4 GiB.'),
  ('Why mask the prompt tokens in SFT?',
   'So the loss covers only the response. Otherwise the model spends capacity learning to reproduce prompts, the loss is dominated by long prompts, and it can '
   'learn to continue user text instead of answering.'),
  ('What is catastrophic forgetting and how do you detect it?',
   'Loss of previous abilities after training on a narrow task. Detect with a general-capability regression set and perplexity on held-out general text, '
   'comparing with the base. Reduce with lower learning rates, fewer epochs, mixed general data and adapters.'),
  ('DPO versus RLHF with PPO?',
   'Both learn from preference pairs. RLHF trains a reward model and optimises against it with PPO, which is flexible but complex. DPO optimises the policy '
   'directly with a classification-style loss against a frozen reference, which is simpler and more stable.'),
  ('What does β control in DPO?',
   'How strongly the policy is kept near the reference. Small β allows larger deviations to fit the preferences; large β keeps the model close to the reference.'),
  ('How much data do you need for fine-tuning?',
   'It depends on the task, but quality beats quantity: hundreds of consistent, representative examples are often enough for a narrow format or classification '
   'task with LoRA; broad skills need far more. Measure with a learning curve on held-out data.'),
  ('How do you evaluate a fine-tuned model?',
   'On a held-out set with no overlap with training data, against the base model and the best prompted alternative, plus a general regression set, and '
   'latency and cost. Check the failures by hand.'),
  ('What rank and target modules would you choose for LoRA?',
   'Start with r = 8 to 16 on all attention projections (or all linear layers), α = 2r, and tune with the evaluation set. Higher ranks help harder tasks at more '
   'memory; adding the MLP layers often helps more than raising the rank.'),
  ('How do you serve many fine-tuned variants cheaply?',
   'One base model in memory with many LoRA adapters loaded per request (multi-LoRA serving), instead of one merged copy per variant.'),
  ('What is the risk of training on model-generated (synthetic) data?',
   'It copies the generator\'s errors and biases, can reduce diversity, and may breach the generator\'s terms of use. Filter and validate it, mix with real '
   'data, and evaluate on real held-out examples.'),
  ('Why might a fine-tuned model look better in training but worse in production?',
   'Leakage between train and evaluation sets, an evaluation set that does not match production traffic, overfitting to a format, or forgetting of general '
   'abilities the production prompts rely on.'),
  ('Full fine-tuning or LoRA for a domain-specific assistant?',
   'LoRA first: cheaper, faster, less forgetting and easy to version. Full fine-tuning when evaluation shows LoRA plateaus well below the target and the budget '
   'and data support it.'),
 ]),
]))


def sections():
    return S
