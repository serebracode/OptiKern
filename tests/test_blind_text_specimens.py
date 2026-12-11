import unittest

from experiments.blind_text_specimens import fallback_stats, pairs
from experiments.score_blind_text import score


class BlindTextTests(unittest.TestCase):
    def test_pairs_do_not_cross_spaces(self):
        self.assertEqual(pairs('AV AT'), ['AV', 'AT'])

    def test_fallback_counts_unique_pairs_and_occurrences(self):
        table={'AV':{'directed_raw':None},'VA':{'directed_raw':4}}
        result=fallback_stats('AVAVA',table,'directed')
        self.assertEqual(result['unique_pairs'],1)
        self.assertEqual(result['pair_occurrences'],2)
        self.assertEqual(result['total_pair_occurrences'],4)

    def test_score_decodes_blinded_choice_and_excludes_identical(self):
        row={'A':'current','B':'directed','identical_after_fallback':False,
             'directed_fallback':{'unique_pairs':0},
             'uniform_fallback':{'unique_pairs':0}}
        identical=dict(row,identical_after_fallback=True)
        key={'cards':[{'file':'card.png','comparison':'current','font':'Test','size_px':40,
                       'rows':[row,identical]}]}
        result=score(key,{'answers':{'card.png:1':'B','card.png:2':'same'}})
        group=result['groups'][0]
        self.assertEqual(group['directed'],1)
        self.assertEqual(group['identical_outputs'],1)
        self.assertEqual(group['fully_defined_directed'],1)
        self.assertNotIn('same',group)


if __name__=='__main__':
    unittest.main()
