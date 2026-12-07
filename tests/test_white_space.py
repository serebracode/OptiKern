import unittest
import numpy as np
from optikern.directional_field import Config,NoSafePlacementError
from optikern.scope_model import ScopePairModel
from optikern.white_space import WhiteSpacePairModel
from tests.test_directional_field import stems


class WhiteSpaceTests(unittest.TestCase):
    def test_width_distribution_and_mirror(self):
        a,b=stems(8);reference=WhiteSpacePairModel(a,b,(8,32),[0]).measure(0)
        variable=b.copy();variable[8:20]=np.roll(variable[8:20],4,axis=1)
        variable[20:32]=np.roll(variable[20:32],-4,axis=1)
        model=WhiteSpacePairModel(a,variable,(8,32),[0])
        result=model.measure(0)
        # Equal arithmetic width, unequal distribution: narrow rows matter.
        self.assertLess(result.white_gap,reference.white_gap)
        mirrored=WhiteSpacePairModel(variable[:,::-1],a[:,::-1],(8,32),[0]).measure(0)
        self.assertAlmostEqual(result.white_gap,mirrored.white_gap)
        self.assertEqual(result.white_coverage,1.)

    def test_reference_anchor_and_exact_staging(self):
        a,b=stems(9);cfg=Config(movement_weight=2.)
        reference=WhiteSpacePairModel(a,b,(8,32),[0],cfg).measure(0)
        for weight in (0.,.5,2.,3.):
            model=WhiteSpacePairModel(a,b,(8,32),range(-7,8),cfg,white_space_weight=weight)
            staged=model.fit(reference)
            exhaustive=model.fit(reference,staged=False)
            self.assertEqual(staged[0],0)
            self.assertEqual(staged[0],exhaustive[0])
            self.assertAlmostEqual(staged[2],exhaustive[2],places=12)
        a,b=stems(14)
        model=WhiteSpacePairModel(a,b,(8,32),range(-7,8),cfg)
        self.assertEqual(model.fit(reference)[0],model.fit(reference,staged=False)[0])

    def test_zero_weight_and_legacy_reference(self):
        a,b=stems(8);cfg=Config(movement_weight=2.)
        reference=WhiteSpacePairModel(a,b,(8,32),[0],cfg).measure(0)
        a,b=stems(12)
        old=ScopePairModel(a,b,(8,32),range(-7,8),cfg)
        model=WhiteSpacePairModel(a,b,(8,32),range(-7,8),cfg,white_space_weight=0.)
        self.assertEqual(old.fit(reference)[0],model.fit(reference)[0])
        legacy=ScopePairModel(*stems(8),(8,32),[0],cfg).measure(0)
        self.assertEqual(old.fit(legacy)[0],model.fit(legacy)[0])

    def test_sparse_and_disjoint_coverage(self):
        a,b=stems(8);b[8:26]=False
        model=WhiteSpacePairModel(a,b,(8,32),[0])
        self.assertEqual(model.measure(0).white_coverage,.25)
        a[26:]=False
        model=WhiteSpacePairModel(a,b,(8,32),[0])
        self.assertEqual(model.measure(0).white_coverage,0.)

    def test_interleaving_and_invalid_geometry(self):
        a,b=stems(8)
        a[8:32,40:44]=True
        # No collision, but A surrounds B: one corridor is not appropriate.
        model=WhiteSpacePairModel(a,b,(8,32),[0])
        self.assertEqual(model.measure(0).white_coverage,0.)
        for weight in (-1.,float('nan'),float('inf')):
            with self.assertRaises(ValueError):WhiteSpacePairModel(a,b,(8,32),[0],white_space_weight=weight)
        a,b=stems(8);model=WhiteSpacePairModel(a,b,(8,32),[-9,-8])
        reference=WhiteSpacePairModel(a,b,(8,32),[0]).measure(0)
        with self.assertRaises(NoSafePlacementError):model.fit(reference)
