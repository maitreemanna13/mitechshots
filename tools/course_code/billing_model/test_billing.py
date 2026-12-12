import unittest

from billing import by_tag, jobs_on_all_purpose, total

P = {'X_ALL_PURPOSE': 2.0, 'X_JOBS': 1.0}


def r(sku, q, tags=None, meta=None, t='ORIGINAL'):
    return {'sku_name': sku, 'usage_quantity': q, 'custom_tags': tags or {}, 'usage_metadata': meta or {},
            'record_type': t}


class Billing(unittest.TestCase):
    def test_corrections_net_out(self):
        rows = [r('X_JOBS', 10), r('X_JOBS', -10, t='RETRACTION'), r('X_JOBS', 7, t='RESTATEMENT')]
        self.assertEqual(total(rows, P), 7)
        self.assertEqual(total(rows, P, only_original=True), 10)

    def test_untagged(self):
        self.assertEqual(by_tag([r('X_JOBS', 3), r('X_JOBS', 1, {'team': 'a'})], P, 'team'),
                         {'(untagged)': 3, 'a': 1})

    def test_jobs_on_all_purpose(self):
        rows = [r('X_ALL_PURPOSE', 5, meta={'job_id': 'j1'}), r('X_JOBS', 5, meta={'job_id': 'j2'}),
                r('X_ALL_PURPOSE', 5, meta={'cluster_id': 'c'})]
        self.assertEqual(jobs_on_all_purpose(rows, P), {'j1': 10.0})


if __name__ == '__main__':
    unittest.main()
