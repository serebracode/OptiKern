import unittest
from optikern.proofing import proof_pairs


class ProofTests(unittest.TestCase):
    def test_order_deduplication_word_boundaries_and_symbols(self):
        self.assertEqual(proof_pairs('AVAVA To\n«AV». AV'),
                         [('A','V'),('V','A'),('T','o'),('«','A'),('V','»'),('»','.')])

    def test_unencoded_names_and_combining_boundaries(self):
        self.assertEqual(proof_pairs('/A.alt/V/A.alt  a\u0301V'),[('A.alt','V'),('V','A.alt')])

    def test_bounded_inventory_rejects_empty_or_oversized_samples(self):
        for text in ('','A','a '*7000):
            with self.assertRaises(ValueError):proof_pairs(text)
        with self.assertRaisesRegex(ValueError,'distinct pairs'):proof_pairs('ABCDE',max_pairs=2)
