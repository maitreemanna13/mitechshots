from stores import BY_REGION_DWH, BY_REGION_ODS, connections, hub_marts, independent_marts, ods, warehouse

print('== 1. Where does customer C1 live now? ==')
print('ODS:      ', ods().execute("SELECT region FROM customer WHERE customer_id = 'C1'").fetchone()[0])
print('warehouse:', warehouse().execute("SELECT region FROM dim_customer WHERE customer_id = 'C1' AND valid_to = 99").fetchone()[0])

print('\n== 2. Revenue by the region the customer had when ordering ==')
print('ODS:      ', ods().execute(BY_REGION_ODS).fetchall())
print('warehouse:', warehouse().execute(BY_REGION_DWH).fetchall())
print('versions of C1 in the warehouse:', warehouse().execute("SELECT region, valid_from, valid_to FROM dim_customer WHERE customer_id = 'C1'").fetchall())

print('\n== 3. "Revenue" in two departments ==')
print('independent marts:', independent_marts())
print('marts fed by a hub:', hub_marts(warehouse()))

print('\n== 4. Extracts to build and look after ==')
for s, m in ((6, 5), (20, 12)):
    print(f'{s} sources, {m} marts: point to point {connections(s, m, False)}, through a hub {connections(s, m, True)}')
