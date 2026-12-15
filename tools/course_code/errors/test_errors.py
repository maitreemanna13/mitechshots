import unittest
from handling import ConfigError, DataError, classify, group, run_with_retries
from night import task_for
import plugins


class Errors(unittest.TestCase):
    def test_classes(self):
        self.assertEqual([classify(e) for e in (TimeoutError(), DataError(), ConfigError(), KeyError())],
                         ['transient', 'data', 'config', 'bug'])

    def test_transient_recovers(self):
        self.assertEqual(run_with_retries(task_for(TimeoutError(), 2)), ('ok', None, 3, [30, 60]))

    def test_transient_gives_up(self):
        self.assertEqual(run_with_retries(task_for(TimeoutError(), 99)), ('failed', 'transient', 4, [30, 60, 120]))

    def test_data_not_retried(self):
        self.assertEqual(run_with_retries(task_for(DataError(), 99))[2], 1)

    def test_grouping(self):
        a = [(0, 'r', 'c', 'x'), (5, 'r', 'c', 'y'), (40, 'r', 'c', 'z'), (6, 'r', 'd', 'w')]
        self.assertEqual(len(group(a)), 3)

    def test_plugin_checked(self):
        with self.assertRaises(TypeError):
            @plugins.notifier('bad')
            class Bad:
                pass


if __name__ == '__main__':
    unittest.main()
