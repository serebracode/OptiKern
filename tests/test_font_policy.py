import unittest
from optikern.font_policy import fixed_pitch


class PolicyTests(unittest.TestCase):
    def test_all_widths_and_marks(self):
        self.assertTrue(fixed_pitch([600,600,0,600,600]))
        self.assertFalse(fixed_pitch([600,600]))
        self.assertFalse(fixed_pitch([600,600,600,600,300]))
        self.assertFalse(fixed_pitch([600,600,600,float('nan')]))
        self.assertTrue(fixed_pitch([300,600],declared=True))
        self.assertFalse(fixed_pitch([300,600],declared='false'))
