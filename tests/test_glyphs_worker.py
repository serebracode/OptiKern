import json
import unittest
import numpy as np
from experiments.glyphs_worker import solve
from tests.test_directional_field import stems


def item(names,gap=11):
    return {'names':names,'masks':[a.tolist() for a in stems(gap)],'band':[8,32],'reference':'cap'}


class WorkerTests(unittest.TestCase):
    def test_staged_report_and_zero_strength_preserve_baseline(self):
        pair=item(['left','right']);pair['baseline']=-25
        report=solve({'size':80,'upm':1000,'strength':0,
                      'references':{'cap':item(['H','H'],8)},'pairs':[pair]})
        row=report['pairs'][0]
        self.assertNotIn('error',row)
        self.assertEqual(row['value'],-25)
        self.assertTrue(row['scaled_raster_check'])
        self.assertEqual(report['model']['search'],'exact-staged-bounds-v1')
        self.assertEqual(row['search_stats']['candidates'],32)
        json.dumps(report)

    def test_colliding_pair_does_not_abort_following_pair(self):
        bad=item(['bad','bad']);a=np.zeros((40,64),bool);a[:,2:62]=True
        bad['masks']=[a.tolist(),a.tolist()]
        report=solve({'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},
                      'pairs':[bad,item(['left','right'])]})
        self.assertIn('error',report['pairs'][0])
        self.assertNotIn('error',report['pairs'][1])
