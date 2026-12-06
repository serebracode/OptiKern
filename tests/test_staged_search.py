import unittest
from unittest.mock import patch
import numpy as np
from optikern.directional_field import Config,PairModel
from tests.test_directional_field import stems


class StagedTests(unittest.TestCase):
    def test_matches_exhaustive_for_asymmetric_multicomponent_shapes(self):
        rng=np.random.default_rng(17)
        for weight in (0.,2.):
            for _ in range(6):
                left=np.zeros((42,72),bool);right=left.copy()
                for mask,x in ((left,12),(right,40)):
                    for j in range(4):
                        y=int(rng.integers(5,30));w=int(rng.integers(3,9))
                        mask[y:y+5,x+j:x+j+w]=True
                cfg=Config(sigmas=(2.,4.),movement_weight=weight)
                ref=PairModel(*stems(),(8,32),[0],cfg).measure(0)
                p=PairModel(left,right,(8,32),range(-12,9),cfg)
                exhaustive=p.fit(ref,staged=False)
                staged=p.fit(ref)
                self.assertEqual(staged[0],exhaustive[0])
                self.assertEqual(staged[1],exhaustive[1])
                self.assertEqual(staged[2],exhaustive[2])
                self.assertEqual(sum(p.search_stats[k] for k in ('geometry_rejected','placement_pruned','energy_pruned','balance_evaluated')),len(p.shifts))

    def test_all_colliding_pair_never_builds_fields(self):
        a,b=stems();ref=PairModel(a,b,(8,32),[0]).measure(0)
        with patch('optikern.directional_field._field',side_effect=AssertionError('Unnecessary field construction')) as field:
            p=PairModel(a,b,(8,32),[-10,-9])
            with self.assertRaises(ValueError):p.fit(ref)
            field.assert_not_called()

    def test_bounds_keep_ties_and_float_margin(self):
        self.assertFalse(PairModel._cannot_improve(1.,1.))
        self.assertFalse(PairModel._cannot_improve(1.+np.finfo(float).eps,1.))
        self.assertTrue(PairModel._cannot_improve(1.001,1.))

    def test_pruning_actually_reduces_expensive_balance_calls(self):
        a,b=stems();cfg=Config(movement_weight=2.)
        ref=PairModel(a,b,(8,32),[0],cfg).measure(0)
        p=PairModel(a,b,(8,32),range(-7,16),cfg)
        old=p.fit(ref,staged=False);old_count=p.search_stats['balance_evaluated']
        new=p.fit(ref)
        self.assertEqual(old,new)
        self.assertLess(p.search_stats['balance_evaluated'],old_count)
