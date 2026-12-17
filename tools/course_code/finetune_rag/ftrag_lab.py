"""Lab: fine-tuning versus RAG for Fenwick Advisory's internal knowledge (simulated, standard library only)."""
import ftrag as F


def line(label, tally):
    return f"  {label:<44} correct {tally['correct']:>2}  wrong {tally['wrong']:>2}  abstained {tally['abstained']:>2}"


base, tuned = F.Base(), F.Tuned(version=1)
rag1, rag2 = F.Rag(F.documents(1)), F.Rag(F.documents(2))

print('1. Twelve company facts, asked with the training wording and with new wording (knowledge base v1)')
for model in (base, tuned, rag1):
    print(line(f'{model.name}, training wording', F.evaluate(model, 1, 5)[0]))
    print(line(f'{model.name}, new wording', F.evaluate(model, 1, 6)[0]))
print('  fine-tuned misses on new wording:', ', '.join(F.evaluate(tuned, 1, 6)[1]))
print('  RAG abstains on:', ', '.join(f[0] for f in F.FACTS if f[4] == 'all' and rag1.answer(f[6])['answer'] is None))

print('\n2. Four facts change (knowledge base v2); the fine-tuned model is not retrained yet')
print('  changed:', ', '.join(F.changed_keys()))
t, miss = F.evaluate(tuned, 2, 5)
print(line('fine-tuned (v1 weights), training wording', t), '| stale:', ', '.join(miss))
print(line('RAG (v2 index), new wording', F.evaluate(rag2, 2, 6)[0]))
print(line('fine-tuned retrained on v2, training wording', F.evaluate(F.Tuned(version=2), 2, 5)[0]))
r = rag2.answer('How long is raw zone data retained?')
print(f"  RAG answer with citation: {r['answer']} [{r['source']}]")

print('\n3. Questions the knowledge base cannot answer (should abstain)')
for model in (base, tuned, rag1):
    answered, abstained = F.out_of_scope(model)
    print(f'  {model.name:<12} answered {answered} of {len(F.OUT_OF_SCOPE)}, abstained {abstained}')

print('\n4. Abstention threshold for RAG: fewer wrong answers, more "not found"')
print(f"  {'threshold':>9}  {'in-scope correct':>16}  {'in-scope abstain':>16}  {'out-of-scope answered':>21}")
for th in (2.0, 2.5, 4.5):
    m = F.Rag(F.documents(1), threshold=th)
    tally = F.evaluate(m, 1, 6)[0]
    print(f'  {th:>9.1f}  {tally["correct"]:>16}  {tally["abstained"]:>16}  {F.out_of_scope(m)[0]:>21}')

print('\n5. Confidential fact (Project Heron) asked by an analyst, then by a partner')
for model in (tuned, rag1):
    analyst, partner = F.access_check(model)
    print(f"  {model.name:<12} analyst gets: {analyst or '(not found)'}   partner gets: {partner}")

print('\n6. Illustrative monthly token arithmetic (20,000 questions, 4 knowledge changes; units, not prices)')
train_tokens, ft, rg = F.cost_model()
print(f"  fine-tuned: {train_tokens:,} training tokens per run x {ft['retrains per month']} runs = {ft['training per run'] * ft['retrains per month']:.1f}"
      f"  + inference {ft['inference']:.1f}  = {ft['monthly']:.1f}")
print(f"  RAG:        index refresh {rg['index refresh']:.4f}  + inference with 3 retrieved passages {rg['inference']:.1f}  = {rg['monthly']:.1f}")
