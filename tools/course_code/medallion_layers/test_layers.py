import unittest
from layers import FILES, account_for, available_at_source, build, clean_v1, clean_v2, to_bronze, to_gold, to_silver


def run(clean, times=1):
    con = build()
    for _ in range(times):
        for f in FILES:
            to_bronze(con, f)
            to_gold(con, to_silver(con, [f], clean))
    return con


class Layers(unittest.TestCase):
    def test_every_row_is_accounted_for(self):
        self.assertEqual(account_for(run(clean_v2)), (11, 9, 1, 1))

    def test_a_late_row_reaches_its_own_day(self):
        con = run(clean_v2)
        self.assertEqual(con.execute("SELECT pence FROM gold WHERE shop = 'S1' AND day = 2").fetchone()[0], 1700)

    def test_rebuilding_from_bronze_equals_a_fresh_run(self):
        repaired = run(clean_v1)
        to_gold(repaired, to_silver(repaired, FILES, clean_v2))
        q = 'SELECT * FROM gold ORDER BY shop, day'
        self.assertEqual(repaired.execute(q).fetchall(), run(clean_v2).execute(q).fetchall())

    def test_running_twice_changes_nothing(self):
        q = 'SELECT * FROM gold ORDER BY shop, day'
        self.assertEqual(run(clean_v2).execute(q).fetchall(), run(clean_v2, 2).execute(q).fetchall())

    def test_the_source_forgets(self):
        self.assertEqual(available_at_source(4), [3, 4])


if __name__ == '__main__':
    unittest.main()
