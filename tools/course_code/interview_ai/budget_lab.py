"""Lab: size a RAG assistant and an agent against quality, latency and cost limits."""
import budget as B

L = B.LIMITS
print(f"1. Limits: quality >= {L['quality']}, p95 latency <= {L['p95_s']} s, cost <= ${L['cost']} per request")

print('\n2. One request, worked aloud (medium model, 5 chunks, no reranker)')
d = B.design('medium', 5, False)
m = B.MODELS['medium']
print(f"   input tokens {B.SYSTEM_TOKENS} + {B.QUESTION_TOKENS} + 5 x {B.CHUNK_TOKENS} = {d['tokens_in']}")
print(f"   cost {d['tokens_in']} x ${m['p_in']}/M + {B.OUTPUT_TOKENS} x ${m['p_out']}/M = ${d['cost']:.4f}")
print(f"   latency {B.RETRIEVAL_S} + {m['ttft']} + {B.OUTPUT_TOKENS}/{m['tps']} = {d['p95_s'] / B.P95_FACTOR:.2f} s average, "
      f"x{B.P95_FACTOR} = {d['p95_s']:.2f} s p95")
print(f"   quality {m['skill']} x recall {B.recall(5, False):.3f} = {d['quality']:.3f}")

designs, best = B.search()
print(f'\n3. All {len(designs)} single-call designs')
print(f"   {'model':<8}{'k':>3}{'rerank':>8}{'cost $':>9}{'p95 s':>7}{'quality':>9}  verdict")
for d in designs:
    mark = '  <- cheapest that meets all' if d is best else ''
    print(f"   {d['model']:<8}{d['k']:>3}{('yes' if d['rerank'] else 'no'):>8}{d['cost']:>9.4f}{d['p95_s']:>7.1f}"
          f"{d['quality']:>9.3f}  {B.why_not(d)}{mark}")

print(f"\n4. At 2 million requests a month the chosen design costs ${best['cost'] * 2e6:,.0f}; "
      f"the large model with 12 chunks and a reranker would cost ${B.design('large', 12, True)['cost'] * 2e6:,.0f}")

print('\n5. The same assistant as a 4-step agent')
_, agent_best = B.search(steps=4)
if agent_best:
    print(f"   cheapest feasible: {agent_best['model']}, k {agent_best['k']}, cost ${agent_best['cost']:.4f}")
else:
    near = min(B.search(steps=4)[0], key=lambda d: d['p95_s'] if d['quality'] >= L['quality'] else 99)
    print(f"   no design meets the limits; closest: {near['model']} k {near['k']} rerank {near['rerank']}: {B.why_not(near)}")
relaxed = dict(L, p95_s=10.0, cost=0.03)
_, r = B.search(steps=4, limits=relaxed)
print(f"   with p95 <= 10 s and $0.03 a request: {r['model']}, k {r['k']}, rerank {'yes' if r['rerank'] else 'no'}, "
      f"cost ${r['cost']:.4f}, p95 {r['p95_s']:.1f} s")
