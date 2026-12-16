import unittest

from aws_local import clients, mock_aws
import observe as O


class Alarms(unittest.TestCase):
    def test_single_datapoint_alarm_is_noisy(self):
        starts = O.alarm_episodes(O.freshness(), 1, 1)
        self.assertEqual(len(starts), len(O.SPIKES) + 1)

    def test_m_of_n_ignores_spikes_but_catches_outage(self):
        starts = O.alarm_episodes(O.freshness(), 3, 5)
        self.assertEqual(starts, [O.INCIDENT.start + 2])

    def test_slo(self):
        ratio, budget, bad = O.slo(O.freshness())
        self.assertEqual(bad, len(O.SPIKES) + len(O.INCIDENT))
        self.assertAlmostEqual(budget, 5.76)


class Moto(unittest.TestCase):
    def test_metrics_round_trip_and_alarm_config(self):
        with mock_aws():
            cw, = clients('cloudwatch')
            values = O.freshness()
            O.publish(cw, values)
            self.assertEqual(O.read_back(cw, len(values)), values)
            a = O.register_alarm(cw, 3, 5)
            self.assertEqual((a['DatapointsToAlarm'], a['EvaluationPeriods']), (3, 5))

    def test_log_errors(self):
        with mock_aws():
            logs, = clients('logs')
            group, t0 = O.write_logs(logs)
            self.assertEqual([(e['run'], e['step']) for e in O.errors(logs, group, t0)],
                             [(7, 'load'), (8, 'load'), (15, 'validate')])


class Audit(unittest.TestCase):
    def test_findings(self):
        kinds = sorted(why for why, _ in O.audit(O.access_events()))
        self.assertEqual(kinds, ['outside office hours', 'unexpected principal', 'volume over 10x median'])


if __name__ == '__main__':
    unittest.main()
