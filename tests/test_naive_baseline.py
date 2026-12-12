import unittest
import numpy as np
from experiments.naive_baseline_benchmark import RULES,facing_gaps,equalize,hybrid,predict,report,split


def shape(ys,left,right):
    """Row hulls: y, leftmost ink and rightmost ink for each row."""
    return np.array([(y,l,r) for y,l,r in zip(ys,left,right)],dtype=float)


def rectangle(height,x0,x1):
    return shape(range(height),[x0]*height,[x1]*height)


def geometry(other):
    """H is a rectangle with a 400-unit reference gap; rules work at one unit per 1000 em."""
    base=rectangle(1000,0,500)
    return {'H':base,'A':other,'_advances':{'H':900,'A':900},
            'HH_pair':{'gaps':facing_gaps(base,base,900),'bbox':900-500}}


class GapRuleTests(unittest.TestCase):
    def test_row_gaps_follow_the_left_advance(self):
        left=rectangle(4,0,100);right=rectangle(4,40,140)
        np.testing.assert_array_equal(facing_gaps(left,right,300),[240]*4)
        shorter=shape([1,2,5],[40]*3,[140]*3)
        np.testing.assert_array_equal(facing_gaps(left,shorter,300),[240,240])

    def test_equalize_is_the_exact_monotone_solution(self):
        rng=np.random.default_rng(7)
        for _ in range(200):
            gaps=rng.uniform(-50,300,40);shift=rng.uniform(-60,100)
            target=np.maximum(0,gaps+shift).sum();found=equalize(gaps,target)
            self.assertLessEqual(np.maximum(0,gaps+found-1e-6).sum(),target)
            self.assertGreaterEqual(np.maximum(0,gaps+found+1e-6).sum(),target)
        self.assertEqual(equalize(np.array([30.,30.]),0),-30.)

    def test_reference_pair_is_left_unchanged(self):
        out=predict(('H','H'),geometry(None),1.)
        for rule in RULES:
            self.assertEqual(out[rule],0,rule)
            self.assertFalse(out[rule+'_boundary'])

    def test_a_side_that_slopes_away_is_kerned_by_every_statistic_but_the_bounding_box(self):
        # The facing side leaves the reference gap at the foot and opens 0.375 units per row.
        height=1000;sloping=shape(range(height),[.375*(height-1-y) for y in range(height)],
                                  [.375*(height-1-y)+500 for y in range(height)])
        out=predict(('H','A'),geometry(sloping),1.)
        self.assertEqual(out['bbox'],0)
        self.assertEqual(out['overlapping_rows'],height)
        self.assertAlmostEqual(out['q25_gap'],-93.66,places=2)
        for rule in ('area','mean_gap','median_gap','cap1.5','cap2'):
            self.assertAlmostEqual(out[rule],-187.31,places=2)
            self.assertFalse(out[rule+'_boundary'])

    def test_quantiles_ignore_a_wide_tail_that_pulls_the_mean(self):
        wide=np.vstack([shape(range(900),[0]*900,[500]*900),shape(range(900,1000),[2000]*100,[2500]*100)])
        out=predict(('H','A'),geometry(wide),1.)
        for rule in ('bbox','q25_gap','median_gap'):self.assertEqual(out[rule],0,rule)
        self.assertAlmostEqual(out['cap1.5'],-22.22,places=2)
        self.assertAlmostEqual(out['cap2'],-44.44,places=2)
        for rule in ('area','mean_gap'):self.assertAlmostEqual(out[rule],-200,places=2)

    def test_narrow_rows_keep_the_field_model_clearance_and_wide_gaps_stop_at_the_limit(self):
        # Most rows are far wider than the reference, so the area rule would close the narrow rows.
        wide=np.vstack([shape(range(900),[700]*900,[800]*900),shape(range(900,1000),[-380]*100,[-280]*100)])
        out=predict(('H','A'),geometry(wide),1.)
        self.assertAlmostEqual(out['area'],-7.5)
        self.assertFalse(out['area_boundary'])
        tight=predict(('H','A'),geometry(rectangle(1000,-300,200)),1.)
        for rule in RULES:
            self.assertEqual(tight[rule],150,rule)
            self.assertTrue(tight[rule+'_boundary'])


class HybridAndReportTests(unittest.TestCase):
    def test_the_field_decides_and_the_rule_supplies_the_value(self):
        row={'field':-50.,'mean_gap':-100.,'upm':1000}
        self.assertEqual(hybrid(row,(37.5,38)),-38)
        self.assertEqual(hybrid(row,(60,38)),0)
        self.assertEqual(hybrid({'field':None,'mean_gap':-100.,'upm':1000},(0,38)),0)

    def test_errors_are_split_by_author_kerning_and_each_minimum_is_post_hoc(self):
        def row(family,label,author,raw):
            return {'family':family,'label':label,'pair':'AV','author':author,'field':raw,'upm':1000}
        rows=[row('A','A Regular',0,-10),row('A','A Regular',-100,-200),row('B','B Regular',-50,-100)]
        self.assertEqual([len(v) for v in split(rows).values()],[3,2,1])
        result=report(rows,'field')
        self.assertEqual(result['nonzero_best']['strength'],50)
        self.assertEqual(result['nonzero_best']['nonzero'],0)
        self.assertEqual(result['nonzero_best']['within_10'],2)
        self.assertEqual(result['all_best']['strength'],50)
        self.assertAlmostEqual(result['all_best']['all'],5/3)
        self.assertEqual(result['all_best']['zero'],5)
        self.assertEqual(result['all_best']['zero_unrecorded'],None)
        self.assertEqual(result['zero_unrecorded_rows'],0)
        self.assertAlmostEqual(result['all_best']['family_balanced'],1.25)
        self.assertEqual(result['fonts_at_nonzero_best'],{'A Regular':0,'B Regular':0})
        self.assertIsNone(report([],'field'))


if __name__=='__main__':unittest.main()
