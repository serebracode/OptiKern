import unittest
import numpy as np
from optikern.perceived_space import perceived_space
from tests.test_directional_field import stems


class PerceivedSpaceTests(unittest.TestCase):
    def test_translation_and_reflection(self):
        a,b=stems(9)
        space,coverage=perceived_space(a,b,(8,32))
        moved,_=perceived_space(a,np.roll(b,3,axis=1),(8,32))
        mirror,_=perceived_space(b[:,::-1],a[:,::-1],(8,32))
        self.assertAlmostEqual(moved-space,3/24)
        self.assertAlmostEqual(space,mirror)
        self.assertEqual(coverage,1.)

    def test_counters_do_not_change_exterior_space(self):
        a,b=stems(9);a[13:27,14:18]=False
        self.assertEqual(perceived_space(a,b,(8,32)),perceived_space(*stems(9),(8,32)))

    def test_true_diagonal_is_not_mistaken_for_a_cavity(self):
        a=np.zeros((24,80),bool);b=a.copy()
        for y in range(24):
            a[y,5+y:10+y]=True
            b[y,30+y:35+y]=True
        gap,coverage=perceived_space(a,b,(0,24),depth=.01)
        self.assertAlmostEqual(gap,20/24,places=2)
        self.assertEqual(coverage,1.)

    def test_depth_and_empty_band(self):
        a,b=stems(9);a[15:25,16:20]=False
        shallow,_=perceived_space(a,b,(8,32),depth=.01)
        deep,_=perceived_space(a,b,(8,32),depth=1)
        self.assertLessEqual(shallow,deep)
        b[:]=False
        self.assertEqual(perceived_space(a,b,(8,32)),(0.,0.))
