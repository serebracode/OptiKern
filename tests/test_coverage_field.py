import unittest
import numpy as np
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config,PairInputError
from tests.test_directional_field import stems


class CoverageTests(unittest.TestCase):
    def test_fractional_ink_is_retained_and_safety_is_conservative(self):
        a,b=stems(9);a=a.astype(float)*.125;b=b.astype(float)*.125
        p=CoveragePairModel(a,b,(8,32),range(-8,8))
        self.assertAlmostEqual(p.coverage_a.sum(),a.sum())
        self.assertEqual(p.left.sum(),(a>0).sum())
        self.assertGreater(p.measure(0).energy,0)
        self.assertAlmostEqual(p.fractional_measure(0).energy,p.measure(0).energy)

    def test_refined_fit_returns_an_integer_and_safe_endpoints(self):
        cfg=Config(movement_weight=2.)
        a,b=stems(8);ref=CoveragePairModel(a,b,(8,32),[0],cfg).measure(0)
        p=CoveragePairModel(*stems(12),(8,32),range(-7,8),cfg)
        fit=p.fit_units(ref,12.5)
        self.assertIsInstance(fit['value'],int)
        self.assertIsNotNone(p.fractional_measure(fit['value']/12.5))
        self.assertTrue(fit['local_only'])
        self.assertIsNone(p.fractional_measure(-8))
        with self.assertRaises(ValueError):p.fit_units(ref,0)

    def test_coverage_cache_preserves_gray_values_and_uncached_fields(self):
        from optikern.directional_field import _field,_uncached_field,clear_field_cache
        clear_field_cache()
        a,b=stems(9);p=CoveragePairModel(a.astype(float)*.125,b,(8,32),[0])
        cached=_field(p.coverage_a,p.cfg,p.normals)
        fresh=_uncached_field(p.coverage_a,p.cfg,p.normals)
        for x,y in zip(cached,fresh):np.testing.assert_allclose(x,y,rtol=1e-11,atol=1e-12)
        other=_field(p.coverage_a*2,p.cfg,p.normals)
        self.assertGreater(max(np.max(abs(x-y)) for x,y in zip(cached,other)),1e-4)

    def test_nonfinite_or_out_of_range_coverage_is_rejected(self):
        a,b=stems()
        for value in (float('nan'),-1,2):
            c=a.astype(float);c[0,0]=value
            with self.assertRaises(PairInputError):CoveragePairModel(c,b,(8,32),[0])
