import unittest
import numpy as np
from optikern.directional_field import Config,PairModel
from optikern.scope_model import ScopePairModel
from tests.test_directional_field import stems


class ScopeMixingTests(unittest.TestCase):
    def test_preweighted_channel_mixing_preserves_measurements_and_optimum(self):
        left,right=stems(11)
        for directional in (True,False):
            cfg=Config(sigmas=(3,6),directional=directional,movement_weight=2)
            original=PairModel(left,right,(8,32),range(-8,9),cfg)
            reused=ScopePairModel(left,right,(8,32),range(-8,9),cfg)
            for shift in (-5,0,5):
                a=original.measure(shift);b=reused.measure(shift)
                self.assertEqual(a is None,b is None)
                if a is not None:
                    np.testing.assert_allclose([a.energy,a.residual,a.clearance],[b.energy,b.residual,b.clearance],rtol=1e-12,atol=1e-12)
                    np.testing.assert_allclose(a.vertical,b.vertical,rtol=1e-12,atol=1e-12)
            reference=original.measure(0)
            self.assertEqual(original.fit(reference)[0],reused.fit(reference)[0])
