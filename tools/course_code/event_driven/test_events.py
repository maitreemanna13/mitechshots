import itertools
import unittest
from bus import story
from consumers import Reserver, Screen, history, who_listens


class Events(unittest.TestCase):
    def test_thin_events_lose_the_steps(self):
        log, orders = story('thin')
        self.assertEqual([s for o, s in history(log.read(), orders) if o == 'A1'], ['shipped'] * 3)

    def test_state_events_keep_the_steps_without_calls(self):
        log, orders = story('state')
        self.assertEqual([s for o, s in history(log.read()) if o == 'A1'], ['placed', 'paid', 'shipped'])
        self.assertEqual(orders.calls, 0)

    def test_the_screen_is_right_in_every_order(self):
        log, _ = story('state')
        for order in itertools.permutations(log.events):
            screen = Screen()
            for e in order + order[:2]:
                screen.handle(e)
            self.assertEqual(screen.orders['A1']['status'], 'shipped')

    def test_repeated_events_do_not_reserve_again(self):
        log, _ = story('state')
        r = Reserver()
        for e in log.events * 3:
            r.handle(e)
        self.assertEqual(r.reserved, 3)

    def test_compaction_keeps_state_but_not_history(self):
        log, _ = story('state')
        self.assertEqual(history(log.compacted()), [('A2', 'placed'), ('A1', 'shipped')])
        self.assertNotIn('pence', story('business')[0].compacted()[-1])

    def test_listeners(self):
        self.assertEqual(who_listens({'a': {'X'}, 'b': {'Y'}}, 'X'), ['a'])


if __name__ == '__main__':
    unittest.main()
