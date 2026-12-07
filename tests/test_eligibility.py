import unittest
from optikern.eligibility import exclusion_reason,inventory_policy,tabular_names


def row(name,char=None,category='Letter',sub='',width=500,script='latin',**extra):
    return {'name':name,'char':char,'category':category,'subcategory':sub,'width':width,
            'upm':1000,'script':script,'export':True,**extra}


class EligibilityTests(unittest.TestCase):
    def test_precomposed_letters_spacing_accents_and_ligatures_are_not_combining_marks(self):
        for r in (row('adieresis','ä'),row('acute','´','Mark','Spacing'),row('f_i',None,'Letter','Ligature'),row('section','§','Symbol'),row('comma',',','Punctuation',direction=1)):
            self.assertIsNone(exclusion_reason(r))

    def test_combining_marks_controls_zero_width_and_joining_scripts_are_reported(self):
        cases=(row('acutecomb','\u0301','Mark',width=0),row('mark',None,'Mark',width=500),
               row('space',' ','Separator'),row('zwj','\u200d'),row('.notdef'),row('alef-ar','ا',script='arabic'),
               row('onesuperior','¹','Number'),row('one.numr',None,'Number'))
        included,excluded=inventory_policy(cases)
        self.assertEqual(included,[]);self.assertEqual(len(excluded),len(cases))
        self.assertTrue(all(r['reason'] for r in excluded))

    def test_equal_width_decimal_set_is_preserved_but_proportional_digits_are_eligible(self):
        names=('zero','one','two','three','four','five','six','seven','eight','nine')
        rows=[row(n,str(i),'Number',width=500) for i,n in enumerate(names)]
        self.assertEqual(tabular_names(rows),set(names))
        rows[1]['width']=300
        self.assertEqual(tabular_names(rows),set())
        self.assertIsNone(exclusion_reason(rows[1]))
        self.assertIsNotNone(exclusion_reason(row('one.tf','1','Number'),{'one.tf'}))
