"""Lab: where the money and the seconds go in an LLM workload, and which levers move them (simulated)."""
import llmcost as L

rq = L.assistant_requests()
print(f'1. One working day of the assistant: {len(rq)} requests between 08:00 and 20:00')
print('   Illustrative prices: input 3.0, output 15.0 units per million tokens; cache write x1.25, cache read x0.10, batch x0.50')
print('   Share of baseline cost: ' + ', '.join(f'{k} {v:.0%}' for k, v in L.token_mix(rq).items()))

print('\n2. Cost levers, applied one after another (units per day)')
rows = L.waterfall(rq)
base = rows[0][1]
for label, c, calls in rows:
    print(f'   {label:<50} {c:>7.2f}  ({c / base:>4.0%} of baseline, {calls} model calls)')

hits = L.cache_hits(rq)
print(f'\n3. Prompt caching depends on traffic: busy assistant hit rate {sum(hits) / len(hits):.1%}')
sparse = rq[::40]
sh = L.cache_hits(sparse)
off, on = L.day_cost(sparse, top_passages=True, concise=True)[0], L.day_cost(sparse, top_passages=True, concise=True, prompt_cache=True)[0]
print(f'   a quiet feature with {len(sparse)} requests a day: hit rate {sh.count(True) / len(sh):.1%}, cost {off:.2f} -> {on:.2f} ({on / off - 1:+.1%})')
for ttl in (60, 300, 3600):
    h = L.cache_hits(sparse, ttl)
    print(f'   quiet feature with a {ttl:>4}-second cache lifetime: hit rate {h.count(True) / len(h):.1%}')

a = L.response_cache_hits(rq)
print(f'\n4. Answer cache (exact question, per permission group): {sum(a)} of {len(a)} requests served without a model call ({sum(a) / len(a):.1%})')

rt, bt = L.tagging_job()
print(f'\n5. Nightly tagging of 50,000 documents: real-time API {rt:.2f}, batch API {bt:.2f} (results within hours, not seconds)')

print('\n6. Latency (seconds) under a simple model: first token grows with uncached input; output streams at 70 tokens/s')
for label, kw in (('baseline', {}),
                  ('top 4 passages', {'top_passages': True}),
                  ('+ concise answers', {'top_passages': True, 'concise': True}),
                  ('+ prompt caching', {'top_passages': True, 'concise': True, 'prompt_cache': True})):
    p = L.latency_profile(rq, **kw)
    print(f"   {label:<18} first token p50 {p['p50 first token']:.2f} p95 {p['p95 first token']:.2f}   "
          f"full answer p50 {p['p50 full answer']:.2f} p95 {p['p95 full answer']:.2f}")
print('   With streaming, users start reading at the first token; without it they wait for the full answer.')

print('\n7. Budget guard over 22 working days, monthly budget 2,000 units (alert at 80%, stop non-essential use at 100%)')
for label, c in (('baseline', rows[0][1]), ('all levers', rows[-1][1])):
    spent, events = L.budget_guard([c] * 22, 2000)
    shown = ', '.join(f'day {d}: {e} at {s}' for d, e, s in events) or 'no alerts'
    print(f'   {label:<11} month total {spent:>8.2f}  {shown}')
