"""Lab: test Kestrel Freight's delivery-SLA pipeline at every layer. Run: python pipeline_lab.py"""
import ptest as P

print('1. Unit tests')
print('   suite of', len(P.UNIT), 'tests; failed:', P.run_suite(P.UNIT))

print('\n2. Golden-file test on the fixture (8 shipments)')
got, diff = P.golden_check()
print('   output:', got)
print('   differences from golden:', diff)
refactor = P.mutant('d <= sla_days', 'd < sla_days')
print('   a "harmless" refactor (<= became <) differs:', P.golden_check(refactor)[1])

print('\n3. Data tests on the loaded table')
good = [P.transforms.normalise(r) for r in P.read_csv(P.FIXTURE.read_text())]
print('   good batch failures:', {k: v for k, v in P.data_tests(P.load(good, ['C01', 'C02', 'C03', 'C04'])).items() if v})
bad = [P.transforms.normalise(r) for r in P.read_csv(P.bad_batch())]
print('   bad batch failures: ', {k: v for k, v in P.data_tests(P.load(bad, ['C01', 'C02', 'C03', 'C04'])).items() if v})

print('\n4. Contract test against the producer\'s new sample')
new_sample = ('shipment_id,customer_id,status,weight_value,unit,shipped,delivered,carrier\n'
              'S100,C01,DELIVERED,4.2,kg,2026-11-07,08/11/2026,ParcelCo\n')
breaking, additive = P.check_contract(new_sample)
print('   breaking:', breaking)
print('   additive:', additive)
print('   deploy allowed:', not breaking)

print('\n5. Property tests on 500 generated shipments')
props = P.properties(P.generate(500))
for name, ok in props.items():
    print('   %-38s %s' % (name, ok))
by_date = P.mutant("if s['status'] != 'DELIVERED':", "if s['delivered'] is None:")
print('   bug "filter on delivered date, not status" fails:',
      [k for k, ok in P.properties(P.generate(500), by_date).items() if not ok])
print('   unit tests catch that bug:', bool(P.run_suite(P.UNIT, by_date)))

print('\n6. Mutation testing (6 mutants)')
for label, tests in (('unit tests only', P.UNIT), ('unit + edge cases', P.UNIT + P.EDGE)):
    killed = P.mutation_score(tests)
    print('   %-18s killed %d/%d; survived: %s' % (label, sum(killed.values()), len(killed),
                                                  [k for k, v in killed.items() if not v]))
