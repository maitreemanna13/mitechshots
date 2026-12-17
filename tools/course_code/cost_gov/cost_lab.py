"""Lab: cost and resource governance at Kestrel Freight. Run: python cost_lab.py"""
import cost as C

rows = C.usage()
print('Usage: %d daily records for %d clusters, days 1-%d of %d (costs in illustrative units)'
      % (len(rows), len(C.CLUSTERS), C.TODAY, C.DAYS))

print('\n1. Tag compliance')
share, untagged = C.tag_compliance(rows)
print('   share of cost with a team tag:', share)
print('   untagged cost so far:', untagged)

print('\n2. Showback (direct + share of untagged, allocated by direct spend)')
for team, (direct, shared, total) in C.showback(rows).items():
    print('   %-17s direct %7.1f  shared %6.1f  total %7.1f' % (team, direct, shared, total))

print('\n3. Month-end forecast against budget')
for team, (so_far, projected, budget, status) in C.forecast(rows).items():
    print('   %-17s so far %7.1f  forecast %7.1f  budget %5d  %s' % (team, so_far, projected, budget, status))

print('\n4. Compute policy violations')
for name, problem in C.policy_violations():
    print('   %-15s %s' % (name, problem))

print('\n5. Waste finder (monthly saving)')
ideas = C.waste(rows)
for name, idea, saving in ideas:
    print('   %-15s %-42s %s' % (name, idea, saving if saving is not None else 'prevents idle cost'))
total_saving = sum(s for _, _, s in ideas if s)
month = C.monthly_total(rows)
print('   forecast month %.1f; identified savings %.1f (%.0f%%)' % (month, total_saving, 100 * total_saving / month))
