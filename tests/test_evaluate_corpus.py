import unittest
from experiments.evaluate_corpus import evaluate


class EvaluationTests(unittest.TestCase):
    def sample(self,label,family,mode,native,raw):
        row={'pair':'AV','reference':'HH','native':native,'isotropic':raw/2,'isotropic_matched':raw/2,
             'movement_trials':{w:{'raw':raw,'boundary':False} for w in ('0.0','2.0')}}
        entry={'historical_label':label,'family_key':family,'historical_mode':mode,'sha256':label}
        result={'historical_label':label,'status':'ok','sha256':label,'skipped':['18'],
                'rows':[row,{**row,'pair':'HH'}]}
        return entry,result

    def corpus(self):
        return [self.sample('A Regular','A','proportional',0,10),    # model wrong at every weight
                self.sample('B Regular','B','proportional',-10,-20),  # model closer than zero kerning
                self.sample('C Mono','C','mono',0,10)]                # excluded from proportional lists

    def test_regressions_name_proportional_fonts_the_model_does_not_help(self):
        manifest,results=map(list,zip(*self.corpus()))
        report=evaluate(manifest,results)
        self.assertEqual(report['proportional_regressions'],
                         {'fonts':2,'worse_than_zero':['A Regular'],'worse_than_isotropic':['A Regular']})
        self.assertEqual(report['control_excluded_observations'],3)
        self.assertEqual([f['font'] for f in report['per_font']],['A Regular','B Regular','C Mono'])
        self.assertAlmostEqual(report['proportional']['regularized_35'],3.25)

    def test_incomplete_or_substituted_sample_is_rejected(self):
        manifest,results=map(list,zip(*self.corpus()))
        with self.assertRaises(ValueError):evaluate(manifest,results[:2])
        results[0]['sha256']='other'
        with self.assertRaises(ValueError):evaluate(manifest,results)
        results[0]['sha256']='A Regular';results[0]['status']='failed'
        with self.assertRaises(ValueError):evaluate(manifest,results)


if __name__=='__main__':unittest.main()
