"""Lab: one neutral interface, three providers with different wire formats, routed by policy (simulated)."""
import gateway as G

g = G.Gateway()

print('1. Conformance: the same contract checks run against every adapter')
for name in g.providers:
    res = G.conformance(name, g)
    print(f'   {name:<12} ' + '  '.join(f'{k}: {v if v == "n/a" else ("pass" if v else "FAIL")}' for k, v in res.items()))

print('\n2. The same tool request in each wire format (application code never sees these)')
req = G.ChatRequest([{'role': 'user', 'content': 'How many rows are in orders?'}], tools=[G.ROW_TOOL])
for name in ('provider-a', 'provider-b'):
    p, adapter = g.providers[name]
    raw = p.call(adapter.to_wire(req, ''))
    neutral = adapter.from_wire(raw, p)
    wire = raw['content'][0] if name == 'provider-a' else raw['choices'][0]['message']['tool_calls'][0]
    print(f'   {name} wire: {wire}')
    print(f'   {name} neutral: tool={neutral.tool_calls[0].name} args={neutral.tool_calls[0].args} stop={neutral.stop}')

requests = [
    ('consulting', G.ChatRequest([{'role': 'user', 'content': 'Explain late-arriving data'}], team='consulting', prompt_id='pipeline-help@v3')),
    ('platform', G.ChatRequest([{'role': 'user', 'content': 'How many rows are in orders?'}], tools=[G.ROW_TOOL], team='platform')),
    ('partners', G.ChatRequest([{'role': 'user', 'content': 'Summarise the Varde contract'}], data_class='confidential', team='partners', prompt_id='pipeline-help@v3')),
    ('partners', G.ChatRequest([{'role': 'user', 'content': 'Rows in the deals table?'}], tools=[G.ROW_TOOL], data_class='confidential', team='partners')),
]

print('\n3. Routing by data policy and capability, normal day')
for team, r in requests:
    print(f"   {team:<10} {r.data_class:<12} tools={'yes' if r.tools else 'no ':<3}  eligible {G.Gateway().candidates(r)}  -> {g.chat(r).provider}")

print('\n4. Provider A outage: failover within policy')
g.providers['provider-a'][0].down = True
for team, r in requests:
    try:
        print(f"   {team:<10} {r.data_class:<12} -> {g.chat(r).provider}")
    except G.ProviderError as e:
        print(f'   {team:<10} {r.data_class:<12} -> refused: {e}')
g.providers['provider-a'][0].down = False

print('\n5. Gateway log (who, data class, provider, why)')
for row in g.log:
    print('   ' + ' | '.join(row))

print('\n6. Usage metered per team and provider (tokens, from each provider\'s own usage fields)')
for team, per in g.usage.items():
    print(f'   {team:<10} ' + ', '.join(f'{k} {v}' for k, v in per.items()))

print('\n7. Prompt registry: one logical prompt, a variant per provider family')
for name in ('provider-a', 'self-hosted'):
    print(f"   {name:<12} pipeline-help@v3: {G.render_system('pipeline-help@v3', name)}")

print('\n8. Switching the default provider is configuration, not code')
g2 = G.Gateway(order=('provider-b', 'provider-a', 'self-hosted'))
print(f"   new default for internal chat: {g2.chat(requests[0][1]).provider}; confidential still: {g2.chat(requests[2][1]).provider}")

print('\n9. Lock-in review of features the application uses')
for feature, used, portable in G.LOCK_IN:
    if used:
        print(f"   {feature:<32} {'portable' if portable else 'provider-specific: keep behind the gateway, plan a fallback'}")
