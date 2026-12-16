import unittest

from aws_local import clients, mock_aws
import resilience as R


class Arithmetic(unittest.TestCase):
    def test_series_and_parallel(self):
        self.assertAlmostEqual(R.series(0.99, 0.99), 0.9801)
        self.assertAlmostEqual(R.parallel(0.99, 2), 0.9999)

    def test_downtime(self):
        self.assertAlmostEqual(R.downtime_minutes(0.999), 525.6)

    def test_strategy_choice(self):
        self.assertEqual(R.choose(240, 60)[0], 'pilot light')
        self.assertEqual(R.choose(5, 0)[0], 'multi-site active/active')
        self.assertIsNone(R.choose(0, 0))


class Recovery(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.s3, = clients('s3')
        R.setup(self.s3)
        R.bad_job(self.s3)

    def tearDown(self):
        self.mock.stop()

    def test_damage_detected(self):
        kinds = [why for _, why in R.damaged(self.s3)]
        self.assertEqual(kinds, ['truncated'] * 3 + ['deleted'] * 2)

    def test_object_lock_blocks_purge(self):
        self.assertEqual(R.try_purge(self.s3, R.DAYS[2]), 2)

    def test_recover_all(self):
        self.assertEqual(len(R.recover(self.s3)), 5)
        self.assertEqual(R.damaged(self.s3), [])
        body = self.s3.get_object(Bucket=R.BUCKET, Key=R.DAYS[8])['Body'].read()
        self.assertEqual(body, b'{"day": 9, "rows": 1296}')


if __name__ == '__main__':
    unittest.main()
