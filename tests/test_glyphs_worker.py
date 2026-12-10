import json
import unittest
from unittest.mock import patch
import numpy as np
from experiments.glyphs_worker import solve
from optikern.directional_field import PairModel
from tests.test_directional_field import stems


def item(names,gap=11):
    return {'names':names,'masks':[a.tolist() for a in stems(gap)],'band':[8,32],'reference':'cap'}


class WorkerTests(unittest.TestCase):
    def test_strength_updates_match_fresh_search_without_fitting_again(self):
        data={'size':80,'upm':2048,'strength':35,'proof_text':'AV',
              'references':{'cap':item(['H','H'],8)},'pairs':[item(['A','V'])]}
        previous=solve(data)
        for strength in (0,20,70,100):
            fresh=solve({**data,'strength':strength})
            with patch.object(PairModel,'fit',side_effect=AssertionError('Must reuse raw optimum')):
                updated=solve({**data,'strength':strength,'rescale_report':previous})
            for key in ('value','raw_value','raw_shift','baseline','strength','scaled_raster_check','boundary'):
                self.assertEqual(updated['pairs'][0][key],fresh['pairs'][0][key])
            self.assertEqual(updated['proof_text'],'AV')

    def test_coverage_refinement_is_preserved_when_strength_changes(self):
        from optikern.coverage_field import CoveragePairModel
        data={'size':80,'upm':1000,'strength':89,'raster_kind':'coverage','coverage_samples':8,
              'references':{'cap':item(['H','H'],8)},'pairs':[item(['A','V'])]}
        previous=solve(data)
        self.assertTrue(previous['model']['local_unit_refinement'])
        self.assertEqual(previous['pairs'][0]['raw_value']%1,0)
        for strength in (0,35,89,100):
            fresh=solve({**data,'strength':strength})
            with patch.object(CoveragePairModel,'fit_units',side_effect=AssertionError('Must reuse refined raw optimum')), patch.object(CoveragePairModel,'build_fields',side_effect=AssertionError('Rescale must not rebuild visual fields')):
                updated=solve({**data,'strength':strength,'rescale_report':previous})
            self.assertEqual(fresh['pairs'][0]['value'],updated['pairs'][0]['value'])
            self.assertEqual(fresh['pairs'][0]['scaled_raster_check'],updated['pairs'][0]['scaled_raster_check'])

    def test_precision_review_holds_pair_and_stays_held_on_rescale(self):
        pair=item(['A','V'],11);ref=item(['H','H'],8)
        for entry in (pair,ref):entry['coverage_levels']={str(s):entry['masks'] for s in (4,8,16)}
        pair['coverage_levels']['16']=item(['A','V'],14)['masks']
        data={'size':80,'upm':1000,'strength':89,'raster_kind':'coverage','coverage_samples':8,
              'verify_precision':True,'movement_weight':0,'references':{'cap':ref},'pairs':[pair]}
        report=solve(data)
        self.assertTrue(report['pairs'][0]['precision']['requires_review'])
        self.assertFalse(report['pairs'][0]['scaled_raster_check'])
        scaled=solve({**data,'strength':35,'rescale_report':report})
        self.assertFalse(scaled['pairs'][0]['scaled_raster_check'])

    def test_stale_model_cannot_reuse_old_raw_optima(self):
        data={'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},'pairs':[item(['A','V'])]}
        previous=solve(data)
        self.assertIn('white_space',previous['pairs'][0])
        previous['model']['revision']='directional-field-regularized-v1'
        with self.assertRaisesRegex(ValueError,'Calculate again'):
            solve({**data,'strength':89,'rescale_report':previous})

    def test_preparation_diagnostics_reach_the_report(self):
        skipped=[{'names':['missing','V'],'reason':'Glyph missing from this font'}]
        report=solve({'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},
                      'pairs':[item(['A','V'])],'skipped':skipped})
        self.assertEqual(report['skipped'],skipped)

    def test_staged_report_and_zero_strength_preserve_baseline(self):
        pair=item(['left','right']);pair['baseline']=-25
        report=solve({'size':80,'upm':1000,'strength':0,
                      'references':{'cap':item(['H','H'],8)},'pairs':[pair]})
        row=report['pairs'][0]
        self.assertNotIn('error',row)
        self.assertEqual(row['value'],-25)
        self.assertTrue(row['scaled_raster_check'])
        self.assertEqual(report['model']['search'],'exact-staged-bounds-v1')
        self.assertGreaterEqual(row['search_stats']['candidates'],32)
        json.dumps(report)

    def test_colliding_pair_does_not_abort_following_pair(self):
        bad=item(['bad','bad']);a=np.zeros((40,64),bool);a[:,2:62]=True
        bad['masks']=[a.tolist(),a.tolist()]
        report=solve({'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},
                      'pairs':[bad,item(['left','right'])]})
        self.assertIn('error',report['pairs'][0])
        self.assertNotIn('error',report['pairs'][1])

    def test_unknown_reference_is_a_pair_error_but_bugs_abort_the_worker(self):
        report=solve({'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},
                      'pairs':[{**item(['A','V']),'reference':'missing'}]})
        self.assertEqual(report['pairs'][0]['error'],'Unknown reference: missing')
        for error in (TypeError,ValueError):
            with patch.object(PairModel,'fit',side_effect=error('bug')):
                with self.assertRaises(error):
                    solve({'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},'pairs':[item(['A','V'])]})

    def test_bad_pair_data_does_not_hide_the_following_valid_pair(self):
        data={'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},'pairs':[
              {**item(['ragged','mask']),'masks':[[[1],[1,0]],[[1],[1,0]]]},
              {**item(['bad','baseline']),'baseline':'not a number'},item(['A','V'])]}
        rows=solve(data)['pairs']
        self.assertIn('error',rows[0]);self.assertIn('error',rows[1])
        self.assertNotIn('error',rows[2])
