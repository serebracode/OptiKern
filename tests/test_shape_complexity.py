import unittest
import numpy as np
from optikern.shape_complexity import describe, gap_signature, gap_loss


def stems():
    a=np.zeros((64,80),bool); b=a.copy()
    a[12:48,14:22]=True; b[12:48,34:42]=True
    return a,b


class ShapeTests(unittest.TestCase):
    def test_simple_and_branch(self):
        a,_=stems(); b=a.copy(); b[27:34,5:33]=True
        x,y=describe(a,2),describe(b,2)
        self.assertEqual(x.junction_regions,0)
        self.assertGreater(y.junction_regions,0)
        self.assertGreater(y.endpoints,x.endpoints)
        self.assertTrue(np.all(x.width[a]>0))

    def test_small_lower_extension(self):
        a,b=stems(); c=a.copy(); c[43:57,20:29]=True
        x,y=gap_signature(a,b,24),gap_signature(c,b,24)
        self.assertNotEqual(x['width_variation'],y['width_variation'])
        self.assertTrue(describe(c,2).skeleton[48:].any())

    def test_translation_and_reflection(self):
        a,b=stems(); x=gap_signature(a,b,24)
        y=gap_signature(np.roll(a,5,axis=0),np.roll(b,5,axis=0),24)
        z=gap_signature(b[:,::-1],a[:,::-1],24)
        for key in ('width','width_variation','opposition'):
            self.assertAlmostEqual(x[key],y[key],places=9)
            self.assertAlmostEqual(x[key],z[key],places=9)

    def test_gap_width(self):
        a,b=stems()
        self.assertGreater(gap_signature(a,b,24)['width'],gap_signature(a,np.roll(b,-4,axis=1),24)['width'])
        self.assertIsNone(gap_signature(a,b,2))
        with self.assertRaises(ValueError): gap_signature(a,a,24)

    def test_explicit_objective(self):
        a,b=stems(); ref=gap_signature(a,b,24)
        scores=[gap_loss(gap_signature(a,np.roll(b,d,axis=1),24),ref,{'width':1.,'disorder':.2}) for d in (-4,0,4)]
        self.assertEqual(scores[1],0.)
        self.assertGreater(min(scores[0],scores[2]),0.)
        with self.assertRaises(ValueError): gap_loss(ref,ref,{'width':-1})

    def test_counter_and_dot(self):
        a=np.zeros((64,80),bool); a[12:48,14:42]=True; a[18:42,20:36]=False; a[4:8,25:31]=True
        x=describe(a,2)
        self.assertTrue(x.skeleton[4:8].any())
        self.assertFalse(x.skeleton[18:42,20:36].any())

if __name__=='__main__': unittest.main()
