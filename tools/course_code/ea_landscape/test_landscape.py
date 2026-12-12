import unittest

from landscape import affected, build, checks, customer_overlap


class Landscape(unittest.TestCase):
    def setUp(self):
        self.con = build()

    def test_impact_reaches_the_business(self):
        self.assertEqual(affected(self.con, 'file share')['business'], ['report liquidity'])

    def test_every_dependency_names_a_known_item(self):
        self.assertEqual(self.con.execute("""SELECT count(*) FROM uses WHERE item NOT IN (SELECT name FROM node)
                                             OR needs NOT IN (SELECT name FROM node)""").fetchone()[0], 0)

    def test_a_cycle_does_not_hang(self):
        self.con.execute("INSERT INTO uses VALUES ('mainframe', 'core UK')")
        self.assertIn('core UK', affected(self.con, 'mainframe')['application'])

    def test_unused_item_is_found(self):
        self.con.execute("INSERT INTO node VALUES ('old fax gateway', 'technology')")
        self.assertEqual(checks(self.con)[2], ['complaint', 'old fax gateway'])

    def test_data_without_an_application_is_found(self):
        self.assertEqual(checks(self.con)[1], ['complaint'])

    def test_overlap(self):
        self.assertEqual(customer_overlap(self.con)[:3], (9, 4, 1))


if __name__ == '__main__':
    unittest.main()
