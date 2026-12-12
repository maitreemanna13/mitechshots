import unittest
import xml.etree.ElementTree as ET
from coverage import DMBOK, grid, holes
from model import ELEMENTS, NS, RELATIONS, affected, export, problems


class Model(unittest.TestCase):
    def test_the_model_is_well_formed(self):
        self.assertEqual(problems(), [])

    def test_bad_relations_and_loose_elements_are_found(self):
        self.assertEqual(len(problems(relations=RELATIONS + [('Serving', 'd1', 'p1', None), ('Serving', 'zz', 'p1', None)])), 2)
        self.assertEqual(len(problems(elements=ELEMENTS | {'x': ('Node', 'Forgotten server')})), 1)

    def test_impact_goes_through_the_data(self):
        self.assertLessEqual({'p1', 'p2'}, affected('a1'))       # credit reads the table that the account pipeline writes
        self.assertNotIn('p1', affected('t2'))

    def test_a_reader_does_not_harm_the_data(self):
        self.assertNotIn('d1', affected('a3'))

    def test_export_can_be_read_back(self):
        root = ET.fromstring(export())
        ids = {e.get('identifier') for e in root.iter(f'{{{NS}}}element')}
        self.assertEqual(len(ids), len(ELEMENTS))
        for r in root.iter(f'{{{NS}}}relationship'):
            self.assertTrue({r.get('source'), r.get('target')} <= ids)

    def test_coverage(self):
        self.assertEqual(len(DMBOK), 11)
        self.assertEqual(len(grid()), 24)
        self.assertEqual(holes([('what', 'architect')]), [])


if __name__ == '__main__':
    unittest.main()
