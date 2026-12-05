import unittest
from optikern.strength import blend


class StrengthTests(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(blend(-100,0,-40),-40)
        self.assertEqual(blend(-100,100,-40),-100)

    def test_interpolation(self):
        self.assertEqual(blend(-100,35),-35)
        self.assertEqual(blend(40,50,-20),10)
        self.assertEqual(blend(0,25,-40),-30)

    def test_invalid(self):
        for v in (-1,101,float('nan'),float('inf')):
            with self.assertRaises(ValueError): blend(0,v)
        with self.assertRaises(ValueError): blend(float('nan'),50)
