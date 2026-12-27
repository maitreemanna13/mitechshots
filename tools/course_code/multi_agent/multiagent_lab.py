"""Lab: what multi-agent designs buy and cost: latency, tokens, compounding errors, conflicts, summaries and voting."""
import multiagent as M

ts = M.tables()
print(f"1. Data quality sweep of {len(ts)} silver tables with {sum(len(t['issues']) for t in ts)} seeded issues")
print(f"   {'design':<26}{'minutes':>8}{'tokens':>10}")
s = M.single_agent(ts)
print(f"   {'one agent':<26}{s['seconds'] / 60:>8.1f}{s['tokens']:>10,}")
for w in (2, 4, 8):
    r = M.orchestrated(ts, w)
    print(f"   {f'orchestrator + {w} workers':<26}{r['seconds'] / 60:>8.1f}{r['tokens']:>10,}")
print('   workers cut latency and context growth, but each one pays to learn the shared context again')

print('\n2. Error compounding along a chain of agents (each stage 95% reliable)')
print(f"   {'stages':<8}{'end to end':>11}{'with verifier':>15}{'stage runs':>12}")
for k in (1, 3, 5, 8):
    a, _ = M.chain(k, 0.95)
    b, runs = M.chain(k, 0.95, verify=0.8)
    print(f'   {k:<8}{a:>11.0%}{b:>15.0%}{runs:>12.1f}')

print('\n3. Splitting work: by table (one owner each) or by issue type')
for w in (2, 3, 4):
    print(f"   {w} workers: tables written by more than one worker: by table {M.split_conflicts(ts, w, 'table')}, "
          f"by issue type {M.split_conflicts(ts, w, 'type')}")

print('\n4. Worker summaries with a findings limit (4 workers)')
for limit in (2, 4, 8, 20):
    print(f'   up to {limit:>2} findings per worker: {M.summary_recall(ts, 4, limit):.0%} of issues reach the orchestrator')

print('\n5. Majority vote of agents that are each 80% right')
print(f"   {'agents':<8}{'independent errors':>19}{'15% shared blind spot':>23}")
for n in (1, 3, 5):
    print(f'   {n:<8}{M.vote(n, 0.8, 0.0):>19.0%}{M.vote(n, 0.8, 0.15):>23.0%}')
print('   agents built on the same model, prompt and data tend to share blind spots')
