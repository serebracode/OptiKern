import unittest
import numpy as np
from optikern.directional_field import Config
from optikern.visible_field import VisibleFieldPairModel
from tests.test_directional_field import stems


class VisibleFieldTests(unittest.TestCase):
    def test_domain_excludes_internal_and_outside_white(self):
        a,b=stems(9);model=VisibleFieldPairModel(a,b,(8,32),range(-5,6))
        white=np.ones(model.left.shape,bool)
        mask=model.interaction_white(white,0,0,0)
        yy,xx=np.where(mask)
        self.assertTrue(len(xx)>0)
        self.assertTrue((xx>model._left_edge[yy]).all())
        self.assertTrue((xx<model._right_edge[yy]).all())
        self.assertTrue(model._visible_rows[yy].all())

    def test_staged_equals_exhaustive_and_mirror(self):
        cfg=Config(movement_weight=2.)
        a,b=stems(8);reference=VisibleFieldPairModel(a,b,(8,32),[0],cfg).measure(0)
        a,b=stems(12)
        model=VisibleFieldPairModel(a,b,(8,32),range(-6,7),cfg)
        x=model.fit(reference);y=model.fit(reference,staged=False)
        self.assertEqual(x[0],y[0]);self.assertAlmostEqual(x[2],y[2])
        original=model.measure(-2)
        mirror=VisibleFieldPairModel(b[:,::-1],a[:,::-1],(8,32),range(-6,7),cfg).measure(-2)
        self.assertAlmostEqual(original.energy,mirror.energy)
        self.assertAlmostEqual(original.residual,mirror.residual)
