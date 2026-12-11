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


if __name__ == '__main__':
    unittest.main()
