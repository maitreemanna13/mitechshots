import unittest

import ingest as I


class Ingestion(unittest.TestCase):
    def test_pdf_cleaning(self):
        els = I.clean_pdf(I.PDF_PAGES)
        text = ' '.join(e['text'] for e in els)
        self.assertNotIn('Confidential', text)
        self.assertNotIn('Page 1 of 3', text)
        self.assertIn('Only one filter may be in backwash at a time', text)
        self.assertIn('until the waste water turbidity falls below 5 NTU', text)

    def test_html_boilerplate_removed(self):
        els = I.parse_html(I.HTML_RUNBOOK)
        text = ' '.join(e['text'] for e in els)
        for marker in ('Contact', 'cookies', 'Copyright', 'track()'):
            self.assertNotIn(marker, text)
        self.assertEqual(sum(e['kind'] == 'list item' for e in els), 2)

    def test_tables_keep_headers(self):
        md = I.parse_markdown(I.MARKDOWN_NOTE)
        table = next(e for e in md if e['kind'] == 'table')
        self.assertIn('Tag: FLT_TURB; Unit: NTU; Source: turbidity meter', table['text'])

    def test_strategy_comparison(self):
        got = {s: I.evaluate(s)['answers intact in a chunk'] for s in I.STRATEGIES}
        self.assertEqual(got, {'fixed 40 words': 5, 'fixed 40, overlap 10': 7, 'sentences': 7,
                               'cleaned, fixed 40, overlap 10': 9, 'structure-aware': 10})
        self.assertEqual(I.evaluate('structure-aware')['chunks with boilerplate'], 0)


if __name__ == '__main__':
    unittest.main()
