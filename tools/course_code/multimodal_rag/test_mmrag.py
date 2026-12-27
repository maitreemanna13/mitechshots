import random
import unittest

import mmrag as M


class MultimodalTests(unittest.TestCase):
    def test_fix_ocr_only_touches_identifiers(self):
        self.assertEqual(M.fix_ocr('WO-lO5l on pump P-2lS by Olsen'), 'WO-1051 on pump P-215 by Olsen')

    def test_ocr_rate_zero_is_lossless(self):
        text = 'Work order WO-1058 on pump P-210.'
        self.assertEqual(M.ocr(text, random.Random(1), rate=0.0), text)

    def test_ocr_then_fix_round_trips(self):
        rnd = random.Random(3)
        for _ in range(50):
            text = f'Work order WO-{rnd.randrange(1000, 9999)} on pump P-{rnd.randrange(200, 230)}.'
            self.assertEqual(M.fix_ocr(M.ocr(text, rnd, rate=0.9)), text)

    def test_table_rows_keep_headers(self):
        chunk = next(c for c in M.build('structured') if c['kind'] == 'table')
        for col, unit in M.COLUMNS:
            self.assertIn(col, chunk['text'])

    def test_reader_abstains_on_cell_soup(self):
        q = M.questions()[0]
        self.assertIsNone(M.read(q, [c for c in M.build('naive') if c['kind'] == 'table']))

    def test_structured_beats_naive_everywhere(self):
        naive, _ = M.evaluate('naive')
        structured, _ = M.evaluate('structured')
        for kind in ('table', 'image', 'scan'):
            self.assertGreater(sum(r[0] for r in structured[kind]), sum(r[0] for r in naive[kind]))

    def test_image_chunks_point_to_source(self):
        for c in M.build('structured'):
            if c['kind'] == 'image':
                self.assertTrue(c['source'].endswith('.png'))


if __name__ == '__main__':
    unittest.main()
