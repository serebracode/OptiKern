import unittest

import numpy as np

from experiments.visible_contact_force import force_curve


class VisibleContactForceTests(unittest.TestCase):
    def rectangles(self, length):
        left = np.zeros((100, 120), bool)
        right = left.copy()
        left[20:20+length, 20:22] = True
        right[20:20+length, 38:40] = True
        return left, right

    def test_parallel_strokes_are_stable_across_length_and_sampling(self):
        for length in (30, 60):
            for stride in (1, 2):
                result = force_curve(*self.rectangles(length), list(range(-14, 9)),
                                     rho=2, lam=8, d0=5, directed=True, stride=stride)
                self.assertEqual(result['status'], 'stable_root')
                self.assertEqual(result['best_shift_px'], -12)

    def test_no_contact_is_undefined(self):
        left, right = self.rectangles(30)
        right[:, :] = False
        result = force_curve(left, right, list(range(-14, 9)), 2, 8, 5, True)
        self.assertEqual(result['status'], 'undefined')
        self.assertIsNone(result['best_shift_px'])

    def test_signed_projection_matches_straight_strokes(self):
        left, right = self.rectangles(30)
        absolute = force_curve(left, right, [0], 2, 8, 5, True, stride=1)['curve'][0]
        signed = force_curve(left, right, [0], 2, 8, 5, True, stride=1,
                             projection='signed')['curve'][0]
        self.assertEqual(absolute['reverse_rays'], 0)
        self.assertAlmostEqual(absolute['force'], signed['force'])

    def test_overhang_reverses_horizontal_contribution(self):
        left = np.zeros((100, 120), bool)
        right = left.copy()
        left[18:21, 20:61] = True
        left[20:60, 20:23] = True
        right[25:65, 40:43] = True
        absolute = force_curve(left, right, [0], 2, 8, 5, True, stride=1)['curve'][0]
        signed = force_curve(left, right, [0], 2, 8, 5, True, stride=1,
                             projection='signed')['curve'][0]
        self.assertGreater(absolute['reverse_rays'], 0)
        self.assertLess(absolute['reverse_force'], 0)
        self.assertGreater(signed['reverse_force'], 0)
        self.assertNotAlmostEqual(absolute['force'], signed['force'])


if __name__ == '__main__':
    unittest.main()
