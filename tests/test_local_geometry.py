import unittest
import numpy as np
from optikern.local_geometry import describe
from optikern.directional_field import PairModel


class LocalGeometryTests(unittest.TestCase):
    def test_composition_invariance(self):
        a = np.zeros((40,64), bool)
        b = a.copy()
        a[8:30,8:14] = True
        b[17:23,8:23] = True
        composite = a | b
        flat = np.zeros_like(a)
        flat[8:30,8:14] = True
        flat[17:23,14:23] = True
        right = np.zeros_like(a)
        right[8:30,35:41] = True
        x = describe(composite, 3)
        y = describe(flat, 3)
        for name in ('density','edge_strength','normal_x','normal_y','coherence'):
            np.testing.assert_array_equal(getattr(x,name),getattr(y,name))
        self.assertEqual(PairModel(composite,right,(8,30),[0]).measure(0),
                         PairModel(flat,right,(8,30),[0]).measure(0))

    def test_detached_parts_and_counters(self):
        a = np.zeros((40,64), bool)
        a[10:32,8:24] = True
        a[14:28,12:20] = False
        a[3:6,13:19] = True
        x = describe(a, 3)
        self.assertEqual((x.components,x.counters),(2,1))
        self.assertTrue(np.all((x.coherence>=0)&(x.coherence<=1)))

    def test_thickness_and_orientation(self):
        a = np.zeros((60,60), bool)
        b = a.copy()
        a[8:52,25:28] = True
        b[8:52,25:35] = True
        x,y = describe(a, 3),describe(b, 3)
        self.assertGreater(y.density[30,25],x.density[30,25])
        self.assertLess(x.normal_x[30,25],-0.99)
        self.assertGreater(x.coherence[30,25],0.99)
        self.assertAlmostEqual(describe(a.T,3).normal_y[25,30],x.normal_x[30,25])

    def test_multiple_scales(self):
        a = np.zeros((40,64), bool)
        a[12:28,18:22] = True
        self.assertGreater(describe(a,2).density[20,20],describe(a,6).density[20,20])


if __name__ == '__main__':
    unittest.main()
