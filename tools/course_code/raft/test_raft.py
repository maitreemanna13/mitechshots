import unittest
from raft import Cluster


def five():
    return Cluster(['n1', 'n2', 'n3', 'n4', 'n5'])


class Raft(unittest.TestCase):
    def test_minority_cannot_elect_or_commit(self):
        c = five()
        c.election('n1')
        c.partition({'n1', 'n2'}, {'n3', 'n4', 'n5'})
        self.assertFalse(c.append('n1', 'x'))
        self.assertFalse(c.election('n2'))

    def test_majority_elects_and_commits(self):
        c = five()
        c.election('n1')
        c.partition({'n1', 'n2'}, {'n3', 'n4', 'n5'})
        self.assertTrue(c.election('n3'))
        self.assertTrue(c.append('n3', 'y'))

    def test_stale_log_refused(self):
        c = five()
        c.election('n1')
        c.append('n1', 'a')
        c.partition({'n1', 'n2'}, {'n3', 'n4', 'n5'})
        c.election('n3')
        c.append('n3', 'b')
        c.heal()
        c.nodes['n2'].term = 5                       # force a fresh term so votes are not already cast
        self.assertFalse(c.election('n2'))

    def test_convergence(self):
        import runpy, io, contextlib
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            runpy.run_path('raft_lab.py')
        self.assertIn('all logs identical: True | every committed entry kept: True', out.getvalue())


if __name__ == '__main__':
    unittest.main()
