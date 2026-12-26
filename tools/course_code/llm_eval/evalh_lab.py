"""Lab: evaluate two prompt versions, measure hallucinations, test an LLM-as-judge and gate a release (simulated)."""
import evalh as E

items = E.make_items()
v1, v2 = E.run(items, 'v1 chatty'), E.run(items, 'v2 grounded')
n_ans = sum(i['reference'] is not None for i in items)
print(f'1. Evaluation set: {len(items)} questions ({n_ans} answerable from the context, {len(items) - n_ans} not in the context)')
print(f"   example: {items[0]['question']}")
print(f"   context: {items[0]['context']}")

print('\n2. Results by prompt version (true labels known because the outputs are simulated)')
s1, s2 = E.summary(v1), E.summary(v2)
print(f"   {'metric':<32} {'v1 chatty':>10} {'v2 grounded':>12}")
for k in s1:
    print(f'   {k:<32} {s1[k]:>10.3f} {s2[k]:>12.3f}')

print('\n3. The automatic grounding check against the true labels')
for name, rows in (('v1', v1), ('v2', v2)):
    tp, fn, fp, missed = E.detector_quality(rows)
    print(f'   {name}: caught {tp}, missed {fn}, false alarms {fp}')
    for m in missed:
        print(f'       missed claim: "{m}"')
    for f in (x['output'] for x in rows if x['truth'] == 'correct' and E.grade(x) != 'correct'):
        print(f'       false alarm on a correct answer: "{f}"')
example = next(x for x in v1 if x['truth'] == 'hallucinated' and E.unsupported(x['output'], x['context']))
print(f"   flagged example: \"{example['output']}\" -> unsupported {E.unsupported(example['output'], example['context'])[0][1]}")

print('\n4. Is v2 really better? 95% bootstrap intervals for v2 minus v1 on the same 72 items')
lo, hi = E.bootstrap_diff(v1, v2, E.correct_rate)
print(f'   correct rate:       {E.correct_rate(v2) - E.correct_rate(v1):+.3f}  interval [{lo:+.3f}, {hi:+.3f}]  -> includes zero: improvement not shown')
lo, hi = E.bootstrap_diff(v1, v2, E.hallucination_rate)
print(f'   hallucination rate: {E.hallucination_rate(v2) - E.hallucination_rate(v1):+.3f}  interval [{lo:+.3f}, {hi:+.3f}]  -> below zero: a real reduction')

print('\n5. LLM-as-judge stand-ins on pairs where one answer is truly better')
for name, j in (('naive "which is better?"', E.naive_judge), ('rubric with context and reference', E.rubric_judge)):
    pairs, agree, agree_sw, consistent = E.judge_study(v1, v2, j)
    print(f'   {name:<34} agrees {agree}/{pairs} (v1 first), {agree_sw}/{pairs} (v2 first), same verdict both orders {consistent}/{pairs}')

print('\n6. Release gate: detected hallucination rate at most 0.15 and accuracy no more than 0.02 below baseline')
for name, cand in (('v1 chatty', s1), ('v2 grounded', s2)):
    verdict, reasons = E.release_gate(s1, cand)
    print(f'   {name:<12} {verdict}  {"; ".join(reasons)}')
