"""Lab: self-service pipelines on Kestrel Freight's platform. Run: python golden_lab.py"""
import golden as G

print('1. Policy checks on two requests')
bad = {'name': 'Carrier_Invoices', 'team': 'billing', 'owner': 'billing-team', 'tier': 'gold', 'pii': True,
       'workers': 12}
for e in G.check_request(bad):
    print('   rejected:', e)
req = {'name': 'carrier-invoices', 'team': 'billing-data', 'owner': 'priya.nair@kestrel.example', 'tier': 'gold',
       'pii': True, 'privacy_review': 'PR-118', 'on_call': 'billing-oncall', 'workers': 4}
print('   fixed request errors:', G.check_request(req))

print('\n2. Golden-path scaffold')
files = G.scaffold(req)
for path in sorted(files):
    print('   ' + path)
print('   job tags line:', [l.strip() for l in files['resources/carrier_invoices_job.yml'].splitlines() if 'tags' in l][0])

print('\n3. Provisioning plan (idempotent)')
state = {}
for a in G.provision(state, req):
    print('   %s %-17s %s' % a)
print('   second run:', G.provision(state, req))

print('\n4. Catalog')
cat = G.Catalog()
cat.register(req, files)
for name, r in (('shipments-daily', 'ops-analytics'), ('carrier-rates', 'billing-data')):
    cat.register({'name': name, 'team': r, 'owner': 'x@kestrel.example', 'tier': 'silver'}, {})
print('   billing-data owns:', cat.search(team='billing-data'))
print('   pipelines with PII:', cat.search(pii=True))

print('\n5. Maturity scorecards')
for name, p in G.EXISTING.items():
    level, missing = G.maturity(p)
    print('   %-16s %-8s missing: %s' % (name, level, ', '.join(missing) or '-'))
level, missing = G.maturity(G.scaffold_checks(files, req))
print('   %-16s %-8s missing: %s' % ('carrier-invoices', level, ', '.join(missing) or '-'))
print('   (the new pipeline starts at gold because the scaffold and the plan include every check)')

print('\n6. DORA delivery metrics for 13 weeks before and after the golden path')
for label, params in (('before', G.BEFORE), ('after', G.AFTER)):
    print('   %-7s %s' % (label, G.dora(G.deploy_log(**params), params['days'])))
