import unittest
from outbox import consume, dual_write, with_outbox
from saga import run
from twopc import two_phase

P = ['a', 'b', 'c']


class Txn(unittest.TestCase):
    def test_2pc(self):
        self.assertEqual(two_phase(dict.fromkeys(P, True))[0], 'commit')
        self.assertEqual(two_phase({'a': True, 'b': False, 'c': True})[0], 'abort')
        self.assertEqual(two_phase(dict.fromkeys(P, True), crash_after_votes=True)[0], 'blocked')

    def test_saga_compensates_in_reverse(self):
        result, log, tries = run(2)
        self.assertEqual(result, 'compensated')
        self.assertEqual([l.strip() for l in log[-2:]], ['release funds: done', 'reopen claim for review: done'])

    def test_outbox(self):
        rows, broker = dual_write()
        self.assertEqual((rows, consume(broker)), (100, 95))
        rows, broker = with_outbox()
        self.assertEqual((rows, len(broker), consume(broker)), (100, 104, 100))


if __name__ == '__main__':
    unittest.main()
