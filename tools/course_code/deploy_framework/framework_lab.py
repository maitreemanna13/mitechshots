"""Lab: six changes through Kestrel Freight's deployment framework. Run: python framework_lab.py"""
import framework as F

print('Stages:', ' -> '.join(s for s, _ in F.STAGES))

print('\n1. Six changes through the pipeline (live version starts at 1.4.1)')
live, results = F.run()
for r in results:
    print('   %s %-12s %-26s %4d min  %s' % (r['id'], r['outcome'], r['stopped_at'] or '-', r['minutes'],
                                            r['version'] or ''))
    for n in r['notes']:
        print('          ' + n)
print('   live version now:', live)

print('\n2. Which layer stopped what')
for pr, layer in F.caught_by(results).items():
    print('   %s  %s' % (pr, layer))

print('\n3. Summary')
for k, v in F.summary(results).items():
    print('   %-38s %s' % (k, v))

print('\n4. Next-day reconciliation in production')
incidents = F.reconcile(results)
print('   incidents:', ['%s row change %+.1f%%' % (i, 100 * ch) for i, ch in incidents])
live2, fix = F.run([F.FIX], start_version=live)
print('   roll forward with %s: %s, version %s, lead time %d min' % (F.FIX['id'], fix[0]['outcome'], live2,
                                                                  fix[0]['minutes']))
prod = F.summary(results)['prod deployments']
print('   change fail rate counting the roll forward too: %d of %d = %.2f'
      % (len(incidents) + F.summary(results)['rolled back'], prod,
         (len(incidents) + F.summary(results)['rolled back']) / prod))
detect_hours = 22
print('   time to restore for PR-305: %d h to detect + %d min to fix = %.1f h'
      % (detect_hours, fix[0]['minutes'], detect_hours + fix[0]['minutes'] / 60))

print('\n5. Improvement: add late-arriving events to the test fixture, then replay PR-305')
improved = [dict(c, visible_in_test_data=True) if c['id'] == 'PR-305' else c for c in F.CHANGES]
_, replay = F.run(improved)
r305 = [r for r in replay if r['id'] == 'PR-305'][0]
print('   PR-305 now:', r305['outcome'], 'at', r305['stopped_at'], 'after', r305['minutes'], 'min')
print('   defects that escape now:', F.summary(replay)['defects that escaped'])
