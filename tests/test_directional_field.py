import unittest
import numpy as np
from optikern.directional_field import Config, PairModel


def stems(gap=8):
    a = np.zeros((40, 64), bool)
    b = a.copy()
    a[8:32, 12:20] = True
    b[8:32, 20+gap:28+gap] = True
    return a, b


class DirectionalTests(unittest.TestCase):
    def test_distance_collision_and_normalization(self):
        a, b = stems()
        p = PairModel(a, b, (8,32), [-9, -8, -3, 0, 5])
        self.assertIsNone(p.measure(-9))
        self.assertIsNone(p.measure(-8))
        e = [p.measure(d).energy for d in (-3,0,5)]
        self.assertGreater(e[0], e[1])
        self.assertGreater(e[1], e[2])
        self.assertAlmostEqual(sum(p.measure(0).vertical), 1.)
        self.assertAlmostEqual(sum(p.measure(0).orientations), 1.)
        self.assertLessEqual(p.measure(0).residual, 1.)

    def test_recover_reference(self):
        a, b = stems()
        target = PairModel(a,b,(8,32),[0]).measure(0)
        a, b = stems(11)
        p = PairModel(a,b,(8,32),[-4,-3,-2,0,2])
        self.assertEqual(p.fit(target)[0], -3)

    def test_mirror_invariance(self):
        a, b = stems()
        b[8:16, 28:36] = False
        x = PairModel(a,b,(8,32),[0]).measure(0)
        y = PairModel(b[:,::-1],a[:,::-1],(8,32),[0]).measure(0)
        self.assertAlmostEqual(x.energy, y.energy, places=9)
        self.assertAlmostEqual(x.residual, y.residual, places=9)

    def test_directional_ablation(self):
        a,b = stems()
        x = PairModel(a,b,(8,32),[0]).measure(0)
        y = PairModel(a,b,(8,32),[0],Config(directional=False)).measure(0)
        self.assertGreater(abs(x.energy-y.energy), 1e-4)

    def test_empty_and_all_collide(self):
        a,b = stems()
        with self.assertRaises(ValueError):
            PairModel(a,np.zeros_like(b),(8,32),[0])
        p=PairModel(a,b,(8,32),[-10,-9])
        ref=PairModel(a,b,(8,32),[0]).measure(0)
        with self.assertRaises(ValueError):
            p.fit(ref)

    def test_vertical_profile_distinguishes_geometry(self):
        a,b=stems()
        x=PairModel(a,b,(8,32),[0]).measure(0)
        b[8:20,:]=False
        y=PairModel(a,b,(8,32),[0]).measure(0)
        self.assertGreater(x.vertical[0],y.vertical[0])


if __name__ == '__main__':
    unittest.main()
