import unittest

from risk import CHANGES, assess, compare, debt, impact, route


class Changes(unittest.TestCase):
    def check(self, name):
        table, before, after = CHANGES[name]
        c = compare(before, after)
        return c, impact(table, c)

    def test_rename_is_remove_plus_add(self):
        c, affected = self.check('claims in pounds')
        self.assertEqual(c, [('pence', 'removed', True), ('pounds', 'added', False)])
        self.assertEqual(affected, ['claims report', 'penalty job'])

    def test_nullable_change_breaks_only_readers_of_that_column(self):
        self.assertEqual(self.check('allow unknown scan time')[1], ['penalty job', 'tracking page'])

    def test_narrowing_breaks(self):
        self.assertTrue(compare({'a': ('bigint', False)}, {'a': ('int', False)})[0][2])

    def test_unread_breaking_change_stays_with_the_owner(self):
        self.assertEqual(route([('x', 'removed', True)], []), 'owner approves')


class Numbers(unittest.TestCase):
    def test_second_region_is_not_justified_by_expected_loss(self):
        self.assertEqual({r[0]: r[6] for r in assess()}['cloud region lost for a day'], False)

    def test_debt_without_incidents_is_last(self):
        self.assertEqual(debt()[-1][0], 'old scheduler version')
        self.assertIsNone(debt()[-1][3])


if __name__ == '__main__':
    unittest.main()
