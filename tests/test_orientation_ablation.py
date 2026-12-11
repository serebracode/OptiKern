import unittest

from experiments.orientation_ablation import bars, curves, diagonal, overhang, synthetic_calibration


class OrientationAblationTests(unittest.TestCase):
    def test_synthetic_alignment_uses_no_font_data(self):
        calibration = synthetic_calibration()
        self.assertIsNotNone(calibration['uniform_d0_delta'])
        self.assertLess(abs(calibration['baseline']['directed_root_px']
                            - calibration['aligned_uniform_root_px']), 0.1)

    def test_parallel_length_does_not_change_directed_root(self):
        roots = [curves(*bars(length), list(range(-14, 9)), 2, 8, 5)['directed_root_px']
                 for length in (30, 60)]
        self.assertLess(abs(roots[0] - roots[1]), 0.25)

    def test_diagonal_and_overhang_are_reported(self):
        diagonal_result = curves(*diagonal(), list(range(-14, 9)), 2, 8, 5)
        overhang_result = curves(*overhang(), list(range(-14, 9)), 2, 8, 5)
        self.assertIsNotNone(diagonal_result['directed_root_px'])
        self.assertIsNone(overhang_result['directed_root_px'])
        self.assertIsNone(overhang_result['uniform_root_px'])


if __name__ == '__main__':
    unittest.main()
