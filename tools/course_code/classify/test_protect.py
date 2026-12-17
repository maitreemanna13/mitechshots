import unittest

from aws_local import clients, mock_aws

import protect as P


class Protect(unittest.TestCase):
    def test_luhn(self):
        self.assertTrue(P.luhn_ok('4539578763621486'))
        self.assertFalse(P.luhn_ok('1000000000000001'))

    def test_combined_classifier_finds_all_sensitive(self):
        precision, recall, _ = P.score()
        self.assertEqual(recall, 1.0)
        self.assertLess(P.score(use_values=False)[1], 1.0)

    def test_tokens(self):
        v = P.Vault(seed=3)
        pans = ['4539578763621486', '4916338506082832', '4024007198964305']
        toks = [v.tokenise(p) for p in pans]
        for p, t in zip(pans, toks):
            self.assertEqual(len(t), len(p))
            self.assertTrue(P.luhn_ok(t))
            self.assertEqual(t[-4:], p[-4:])
            self.assertEqual(v.tokenise(p), t)
            self.assertEqual(v.detokenise(t), p)
        self.assertEqual(len(set(toks)), 3)

    def test_masks(self):
        self.assertEqual(P.mask('4539578763621486', 'last4'), '************1486')
        self.assertIsNone(P.mask('x', 'null'))
        self.assertEqual(P.mask('a@b.c', 'hash'), P.mask('a@b.c', 'hash'))

    @mock_aws
    def test_envelope_and_shred(self):
        kms, = clients('kms')
        key = kms.create_key()['KeyMetadata']['KeyId']
        wrapped, blobs = P.encrypt_records(kms, key, ['secret'])
        self.assertEqual(P.decrypt_records(kms, wrapped, blobs), ['secret'])
        kms.disable_key(KeyId=key)
        with self.assertRaises(kms.exceptions.DisabledException):
            P.decrypt_records(kms, wrapped, blobs)


if __name__ == '__main__':
    unittest.main()
