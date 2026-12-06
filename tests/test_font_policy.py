import unittest
from optikern.font_policy import fixed_pitch, fixed_pitch_reason


class PolicyTests(unittest.TestCase):
    def test_all_widths_and_marks(self):
        self.assertTrue(fixed_pitch([600,600,0,600,600]))
        self.assertFalse(fixed_pitch([600,600]))
        self.assertFalse(fixed_pitch([600,600,600,600,300]))
        self.assertFalse(fixed_pitch([600,600,600,float('nan')]))
        self.assertTrue(fixed_pitch([300,600],declared=True))
        self.assertFalse(fixed_pitch([300,600],declared='false'))

    def test_reason_separates_declaration_from_inference(self):
        self.assertEqual(fixed_pitch_reason([600,600,0,600,600]),'inferred from 4 equal advances')
        self.assertEqual(fixed_pitch_reason([300,600],declared=1),'declared by the font')
        self.assertIsNone(fixed_pitch_reason([600,600,600,601]))
        self.assertIsNone(fixed_pitch_reason([600,600,600,float('nan')]))
        self.assertIsNone(fixed_pitch_reason([600,600],declared='false'))
        for widths,declared in (([600,600,0,600,600],False),([300,600],True),([600,650],False),([600],False)):
            self.assertEqual(fixed_pitch(widths,declared),fixed_pitch_reason(widths,declared) is not None)
