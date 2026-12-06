import unittest
from dataclasses import replace
from tests.test_directional_field import stems
from optikern.directional_field import PairModel,Config


class MovementTests(unittest.TestCase):
    def test_zero_weight_preserves_result_and_large_weight_prefers_safe_zero(self):
        a,b=stems(8);ref=PairModel(a,b,(8,32),[0]).measure(0)
        a,b=stems(11)
        cfg=Config();p=PairModel(a,b,(8,32),range(-5,4),cfg)
        self.assertEqual(p.fit(ref)[0],-3)
        q=PairModel(a,b,(8,32),range(-5,4),replace(cfg,movement_weight=100))
        self.assertEqual(q.fit(ref)[0],0)

    def test_negative_weight_rejected(self):
        a,b=stems()
        with self.assertRaises(ValueError):PairModel(a,b,(8,32),[0],Config(movement_weight=-1))
