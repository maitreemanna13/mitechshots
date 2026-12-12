import unittest

from estate import AGREED_SQL, TEAM_SQL, build, disagreements, downstream, flags, rate, who_decides


class Estate(unittest.TestCase):
    def setUp(self):
        self.con = build()

    def test_agreed_definition_counts_every_parcel(self):
        self.assertEqual(len(flags(self.con, AGREED_SQL)), 12)

    def test_missing_parcel_is_late_not_absent(self):
        self.assertIs(flags(self.con, AGREED_SQL)['P11'], False)
        self.assertNotIn('P11', flags(self.con, TEAM_SQL['finance']))

    def test_day_is_the_depot_day(self):
        self.assertIs(flags(self.con, AGREED_SQL)['P10'], False)
        self.assertIs(flags(self.con, TEAM_SQL['finance'])['P10'], True)

    def test_agreement_is_not_listed(self):
        self.assertEqual(disagreements({'a': {'x': True}, 'b': {'x': True}}), {})

    def test_downstream_is_transitive(self):
        self.assertEqual(downstream('fin.on_time'), ['fin.penalties', 'customer invoices'])

    def test_routing(self):
        self.assertEqual(who_decides(1, 1), 'the team itself')
        self.assertEqual(who_decides(1, 1, True), 'architecture board')

    def test_rate(self):
        self.assertEqual(rate({'a': True, 'b': False}), (1, 2, 50.0))


if __name__ == '__main__':
    unittest.main()
