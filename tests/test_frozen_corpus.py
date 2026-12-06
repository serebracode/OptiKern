import hashlib
from pathlib import Path
import tempfile
import unittest
from experiments.frozen_corpus import evaluate,validate_entries


class FrozenTests(unittest.TestCase):
    def test_duplicate_binary_and_wrong_style_rejected(self):
        entries=[{'historical_label':'A','sha256':'same'}, {'historical_label':'B','sha256':'same'}]
        with self.assertRaises(ValueError):validate_entries(entries)
        with self.assertRaises(ValueError):validate_entries([{'historical_label':'PT Sans Italic','sha256':'hash','italic':False}])

    def test_substituted_font_rejected_before_numerical_work(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.ttf';p.write_bytes(b'wrong font')
            row=evaluate({'file':p.name,'historical_label':'Regular','sha256':hashlib.sha256(b'expected').hexdigest()},Path(d),80)
            self.assertEqual(row['status'],'hash_mismatch')

    def test_missing_font_remains_failure_not_zero_measurement(self):
        with tempfile.TemporaryDirectory() as d:
            row=evaluate({'file':'missing.ttf','historical_label':'Regular','sha256':'x'},Path(d),80)
            self.assertEqual(row['status'],'failed')
            self.assertNotIn('rows',row)
