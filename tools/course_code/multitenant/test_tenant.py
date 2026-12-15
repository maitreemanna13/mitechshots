import unittest
from tenancy import Gateway, chargeback, schedule, shared_store


class Tenants(unittest.TestCase):
    def test_gateway(self):
        con = shared_store()
        self.assertEqual(len(Gateway(con, 'ie').query('SELECT * FROM sales_ie')), 3)
        with self.assertRaises(PermissionError):
            Gateway(con, 'ie').query('select * from sales')
        with self.assertRaises(PermissionError):
            Gateway(con, 'ie').query('SELECT * FROM sales_ie JOIN sales_uk USING (shop)')

    def test_noisy_neighbour(self):
        jobs = [(0, 'uk', 10)] * 10 + [(1, 'ie', 5)]
        self.assertEqual(schedule(jobs, 2, 'fifo')['ie'], 55)
        self.assertEqual(schedule(jobs, 2, 'fair')['ie'], 15)
        self.assertEqual(schedule(jobs, 2, 'fifo', cap=1)['ie'], 6)

    def test_all_work_finishes(self):
        jobs = [(0, 'uk', 10)] * 10 + [(1, 'ie', 5)]
        self.assertEqual(schedule(jobs, 2, 'fifo', cap=1)['uk'], 100)

    def test_chargeback_adds_up(self):
        for share in (0.0, 0.3):
            self.assertEqual(sum(chargeback(12000, share, {'uk': 600, 'ie': 50, 'nl': 150}).values()), 12000)


if __name__ == '__main__':
    unittest.main()
