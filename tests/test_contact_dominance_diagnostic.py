import unittest

from experiments.contact_dominance_diagnostic import audit_pair, contributions
from experiments.orientation_ablation import bars, curves


class ContactDominanceTests(unittest.TestCase):
    def test_point_contributions_reconstruct_force(self):
        masks=bars(30)
        point_forces, active=contributions(masks,-12,5)
        curve=curves(*masks,[-12],2,8,5)['curve'][0]
        self.assertAlmostEqual(sum(x['force'] for x in point_forces),curve['directed'])
        self.assertAlmostEqual(active,curve['active_contour_px'])

    def test_top_decile_ablation_is_diagnostic(self):
        masks=bars(30)
        root=curves(*masks,list(range(-14,9)),2,8,5)['directed_root_px']
        result=audit_pair(masks,5,root,0)
        self.assertGreater(result['points'],0)
        self.assertGreater(result['top_decile_absolute_share'],0)
        self.assertLessEqual(result['top_decile_absolute_share'],1)
        self.assertEqual(len(result['vertical_bands']),3)


if __name__=='__main__':
    unittest.main()
