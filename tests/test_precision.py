import unittest
from optikern.precision import sampling_review


class PrecisionTests(unittest.TestCase):
    def test_requires_three_consistent_levels(self):
        self.assertTrue(sampling_review({4:-100,8:-100})['requires_review'])
        result=sampling_review({4:-100,8:-100,16:-101})
        self.assertFalse(result['requires_review'])
        self.assertTrue(result['not_an_error_bound'])
        self.assertTrue(sampling_review({4:-100,8:-101,16:-102})['requires_review'])

    def test_inconsistent_estimates_are_not_averaged_into_a_false_answer(self):
        result=sampling_review({4:-100,8:-100,16:-111})
        self.assertTrue(result['requires_review'])
        self.assertEqual(result['spread_font_units'],11)
        with self.assertRaises(ValueError):sampling_review({4:float('nan')})
