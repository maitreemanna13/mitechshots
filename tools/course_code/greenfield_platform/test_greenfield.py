import unittest

from approval import decide, evidence, rebuild_matches, state, unaccounted
from platform_model import DAYS, Killed, Platform


def five_nights(die=None):
    p = Platform()
    for day, files in DAYS.items():
        try:
            p.run(day, files, die_before=die if day == 3 else None)
        except Killed:
            p.run(day, files)
    return p


class Release(unittest.TestCase):
    def test_a_crash_before_any_step_gives_the_same_result(self):
        want = state(five_nights())
        for step in ('land', 'silver', 'gate', 'gold'):
            self.assertEqual(state(five_nights(step)), want, step)

    def test_late_scan_corrects_an_earlier_day(self):
        self.assertIn((2, 2, 2), five_nights().all('SELECT * FROM gold_on_time'))

    def test_rescheduled_parcel_moves_to_its_new_day(self):
        self.assertEqual(five_nights().all('SELECT * FROM gold_on_time WHERE promised_day IN (3, 5)'), [(3, 1, 1), (5, 1, 1)])

    def test_lost_row_is_noticed(self):
        p = five_nights()
        p.con.execute("DELETE FROM silver_scans WHERE scan_id = 'S2'")
        self.assertEqual(unaccounted(p), 1)
        self.assertFalse(rebuild_matches(p))

    def test_checks_do_not_repair_the_damage_they_look_for(self):
        p = five_nights()
        p.con.execute("DELETE FROM silver_scans WHERE scan_id = 'S2'")
        self.assertEqual([i for i, kind, _, ok in evidence(p) if kind == 'must' and not ok], ['R1', 'R2', 'R3'])


class Approval(unittest.TestCase):
    def test_only_the_region_rehearsal_is_open(self):
        self.assertEqual(decide(evidence(five_nights())), ('approved with conditions', ['R7']))

    def test_a_failed_must_blocks(self):
        self.assertEqual(decide([('R1', 'must', '', False), ('R7', 'should', '', False)], []), ('not approved', ['R1']))

    def test_risk_without_owner_is_a_condition(self):
        self.assertEqual(decide([], [('risk', None)]), ('approved with conditions', ['risk']))


if __name__ == '__main__':
    unittest.main()
