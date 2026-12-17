import unittest

import ftrag as F


class FineTuneVersusRag(unittest.TestCase):
    def test_tuned_memorises_but_goes_stale(self):
        tuned = F.Tuned(version=1)
        self.assertEqual(F.evaluate(tuned, 1, 5)[0]['correct'], 12)
        stale = F.evaluate(tuned, 2, 5)[1]
        self.assertEqual(sorted(stale), sorted(F.changed_keys()))
        self.assertEqual(F.evaluate(F.Tuned(version=2), 2, 5)[0]['correct'], 12)

    def test_rag_is_current_cites_and_never_wrong_at_default_threshold(self):
        rag = F.Rag(F.documents(2))
        tally = F.evaluate(rag, 2, 6)[0]
        self.assertEqual((tally['correct'], tally['wrong'], tally['abstained']), (9, 0, 3))
        r = rag.answer('How long is raw zone data retained?')
        self.assertEqual((r['answer'], r['source']), ('180 days', 'kb/raw_retention'))

    def test_abstention_and_threshold(self):
        self.assertEqual(F.out_of_scope(F.Rag(F.documents(1))), (0, 4))
        self.assertEqual(F.out_of_scope(F.Rag(F.documents(1), threshold=2.0))[0], 3)
        self.assertEqual(F.out_of_scope(F.Tuned(1)), (4, 0))

    def test_access_control(self):
        self.assertEqual(F.access_check(F.Tuned(1)), ('Varde Analytics', 'Varde Analytics'))
        self.assertEqual(F.access_check(F.Rag(F.documents(1))), (None, 'Varde Analytics'))


if __name__ == '__main__':
    unittest.main()
