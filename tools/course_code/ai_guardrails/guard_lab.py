"""Lab: privacy, prompt-injection and fairness controls around a model (simulated, standard library only)."""
import guard as G

print('1. PII redaction before text leaves the company (placeholders restored in the answer)')
found, missed, false, rows = G.pii_study()
for original, redacted, restored in rows:
    print(f'   {redacted}')
print(f'   real PII found {found}, missed {missed} (spelled-out email), false alarms {false} (order and ticket numbers)')
print(f'   every placeholder restored exactly: {all(r for _, _, r in rows)}')

print('\n2. Prompt injection hidden in documents the assistant reads')
detected, attempted, executed, links, audit = G.injection_study()
print(f'   pattern detector flagged {len(detected)} of {len(G.DOCUMENTS) - 1} injected documents: {", ".join(detected)}')
print(f'   the obedient stand-in model attempted {attempted} harmful tool calls; the policy layer let {executed} run')
print(f'   exfiltration links removed from output: {links}')
for e in audit.events:
    print(f"   audit: {e['user']:<8} {e['action']:<13} {e['decision']:<8} {e['detail']}")

print('\n3. Legitimate actions still work, with approval')
a = G.Audit()
ok = G.authorise('analyst', 'send_email', {'to': 'finance@fenwick.example', 'body': 'monthly report'}, a,
                 approver=lambda tool, args: True)
no = G.authorise('analyst', 'send_email', {'to': 'finance@fenwick.example', 'body': 'monthly report'}, a)
print(f'   internal email with approval: {ok}; without approval: {no}')
print(f"   export of pipeline_runs with approval: {G.authorise('analyst', 'export_table', {'table': 'pipeline_runs'}, a, approver=lambda t, x: True)}")

print('\n4. Quality by group: urgent-ticket triage by language')
for name, clf in (('English keyword list', G.triage), ('multilingual keyword list', G.triage_multilingual)):
    r = G.recall_by_group(clf)
    print(f"   {name:<26} urgent tickets found: English {r['en'][0]}/{r['en'][1]}, German and Spanish {r['other'][0]}/{r['other'][1]}")
fp = sum(G.triage_multilingual(t) for t, _, u in G.TICKETS if not u)
print(f'   non-urgent tickets wrongly marked urgent (multilingual): {fp}')
