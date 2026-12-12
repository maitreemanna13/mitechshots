import unittest
from datetime import date
from consistency import contradictions, date_problems, labels, vague
from templates import FACTS, TEMPLATES, render


class Documents(unittest.TestCase):
    def setUp(self):
        self.docs = {n: t for n in TEMPLATES if (t := render(n, FACTS)[0])}

    def test_no_holes(self):
        self.assertEqual(render('exception', FACTS), (None, ['rule', 'reason', 'ends_on', 'closed_by']))
        self.assertEqual(render('architecture vision', FACTS | {'sponsor': ''})[1], ['sponsor'])
        self.assertFalse(any('$' in t for t in self.docs.values()))

    def test_fresh_documents_agree(self):
        self.assertEqual(contradictions(self.docs), {})

    def test_an_edited_target_is_found(self):
        self.docs['architecture contract'] = self.docs['architecture contract'].replace('07:00', '06:30')
        self.assertEqual(set(contradictions(self.docs)['Target']), {'07:00', '06:30'})

    def test_a_changed_fact_reaches_every_document(self):
        docs = {n: render(n, FACTS | {'target': '06:45'})[0] for n in self.docs}
        self.assertEqual(sum('06:45' in t for t in docs.values()), 3)

    def test_vague_words_and_dates(self):
        self.assertEqual(vague({'x': 'Ready as soon as possible'}), [('x', 'as soon as possible')])
        self.assertEqual(date_problems(self.docs, date(2027, 2, 1), 11), [])
        self.assertEqual(labels('a: b: c'), {'a': 'b: c'})


if __name__ == '__main__':
    unittest.main()
