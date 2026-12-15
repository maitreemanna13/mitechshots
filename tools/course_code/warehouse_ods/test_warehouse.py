import unittest
from stores import BY_REGION_DWH, BY_REGION_ODS, connections, hub_marts, independent_marts, ods, warehouse


class Warehouse(unittest.TestCase):
    def test_ods_loses_history(self):
        self.assertEqual(ods().execute(BY_REGION_ODS).fetchall(), [('South', 8200)])

    def test_warehouse_keeps_history(self):
        self.assertEqual(warehouse().execute(BY_REGION_DWH).fetchall(), [('North', 3000), ('South', 5200)])

    def test_both_totals_match(self):
        total = lambda rows: sum(v for _, v in rows)
        self.assertEqual(total(ods().execute(BY_REGION_ODS).fetchall()), total(warehouse().execute(BY_REGION_DWH).fetchall()))

    def test_marts(self):
        self.assertEqual(independent_marts(), {'sales mart': 8700, 'finance mart': 8200})
        hub = hub_marts(warehouse())
        self.assertEqual(hub['sales mart']['revenue'], hub['finance mart']['revenue'])

    def test_connections(self):
        self.assertEqual((connections(6, 5, False), connections(6, 5, True)), (30, 11))


if __name__ == '__main__':
    unittest.main()
