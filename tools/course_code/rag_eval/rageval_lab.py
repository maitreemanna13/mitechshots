"""Lab: evaluate two versions of a RAG pipeline on retrieval, groundedness, citations, correctness and abstention,
check an automatic judge against exact labels, and put confidence intervals on the difference."""
import rageval as R

chunks, where = R.knowledge()
qs = R.questions(chunks, where)
print(f'1. Knowledge base: {len(where)} facts in {len(chunks)} chunks; {len(qs)} questions, '
      f"{sum(1 for q in qs if q['gold'] is None)} of them about equipment that does not exist")

v1 = R.system(chunks, where, qs)
v2 = R.system(chunks, where, qs, retrieval_hit=0.92, seed=4)
s1, s2 = R.score(chunks, qs, v1), R.score(chunks, qs, v2)
o = next(o for o, q in zip(v1, qs) if len(o['claims']) == 2)
print(f"   sample output: retrieved {o['retrieved']}, claims {o['claims']}")

print('\n2. Metrics (each measured only on questions where it applies)')
print(f"   {'metric':<12}{'v1':>8}{'v2':>8}   meaning")
meaning = {'recall@5': 'gold chunk among the 5 retrieved', 'mrr': 'how high the gold chunk ranks',
           'grounded': 'claims found in the retrieved context', 'citation': 'claims found in the chunk they cite',
           'correct': 'right fact, or abstained when there is none', 'abstain_ok': 'abstained on unanswerable questions'}
a, b = R.summary(s1), R.summary(s2)
for k in meaning:
    print(f'   {k:<12}{a[k]:>8.3f}{b[k]:>8.3f}   {meaning[k]}')
print('   v2 retrieves better, so it answers more; it still invents values on about half of the unanswerable questions')

print('\n3. An automatic judge for "is every claim supported by the context?" against exact labels (v1)')
truth = [r['grounded_all'] for r in s1]
verdict = R.judge(chunks, qs, v1)
po, kappa, n = R.agreement(truth, verdict)
bad = [i for i, t in enumerate(truth) if t == 0.0]
missed = sum(1 for i in bad if verdict[i] == 1.0)
print(f'   {n} answered questions: agreement {po:.3f}, Cohen kappa {kappa:.3f}')
print(f'   unsupported answers: {len(bad)}; the judge passed {missed} of them ({missed / len(bad):.0%})')
judged = sum(v for v in verdict if v is not None) / n
exact = sum(t for t in truth if t is not None) / n
print(f'   share of answers fully grounded: exact {exact:.3f}, judge {judged:.3f}  (calibrate a judge before trusting it)')

print('\n4. Is v2 really better? Paired bootstrap 95% interval for the change in correctness')
ca, cb = [r['correct'] for r in s1], [r['correct'] for r in s2]
for n in (50, 400):
    d, lo, hi = R.bootstrap_diff(ca[:n], cb[:n])
    print(f'   {n:>3} questions: {d:+.3f}  [{lo:+.3f}, {hi:+.3f}]  width {hi - lo:.3f}')
print('   the first 50 questions overstate the gain; 400 give an estimate about three times tighter')
