import copy
import unittest
from types import SimpleNamespace as NS
import numpy as np
from unittest.mock import patch
from optikern.scope import select_names,class_plan,group_safe_shift,ScopedOutput,preview_report
from experiments.scope_worker import solve_scope,exceptions_for,update_row


class Glyphs(list):
    def __getitem__(self,key):
        if isinstance(key,str):return next((g for g in self if g.name==key),None)
        return super().__getitem__(key)


def fake_font():
    groups={'A':('LA','RA'),'Aacute':('LA','RA'),'V':('LV','RV'),'W':('LW','RW')}
    return NS(glyphs=Glyphs([NS(name=n,id=n,leftKerningGroup=a,rightKerningGroup=b) for n,(a,b) in groups.items()]),
              kerning={'m1':{'@MMK_L_RA':{'@MMK_R_LV':-80,'@MMK_R_LW':-30},'A':{'V':-90}},
                       'm2':{'@MMK_L_RA':{'@MMK_R_LV':-60}}})


def effective(font,master,a,b):
    left=font.glyphs[a];right=font.glyphs[b];rows=font.kerning.get(master,{})
    for x,y in ((a,b),(a,'@MMK_R_'+str(right.leftKerningGroup)),('@MMK_L_'+str(left.rightKerningGroup),b),
                ('@MMK_L_'+str(left.rightKerningGroup),'@MMK_R_'+str(right.leftKerningGroup))):
        if y in rows.get(x,{}):return rows[x][y]
    return 0


def report(value=-50):
    plan={'glyphs':['A','V'],'left':{},'right':{}}
    for side in ('left','right'):
        for n in ('A','V'):plan[side]['OK_'+side+'_'+n]={'members':[n],'representative':n}
    return {'classes':plan,'pairs':[{'class_keys':['@MMK_L_OK_right_A','@MMK_R_OK_left_V'],'value':value,
                                    'scaled_raster_check':True,'boundary':False}]}


def glyph(mask,advance=24):
    return {'mask':mask.tolist(),'x':0,'top':56,'advance':advance,'category':'Letter',
            'left_group':None,'right_group':None,'lower':False}


class ScopeTests(unittest.TestCase):
    def test_integer_rounding_is_checked_against_clearance(self):
        row={'raw_shift':-3,'minimum_shift':-3}
        # UPM 101, raster 80: -3.7875 font units rounds to -4. Its sampled
        # floor becomes -4 pixels, outside the known-safe minimum of -3.
        updated=update_row(row,100,{'upm':101,'size':80})
        self.assertEqual(updated['value'],-4)
        self.assertFalse(updated['scaled_raster_check'])

    def test_stale_scope_kernel_requires_recalculation(self):
        with self.assertRaisesRegex(ValueError,'Calculate again'):
            solve_scope({'rescale_report':{'kernel_revision':'old'}})

    def test_only_nonzero_used_classes_are_assigned_in_a_single_master_font(self):
        font=fake_font();font.kerning={'m1':font.kerning['m1']}
        r=report(-50);r['whole_font']=True
        output=ScopedOutput(font,'m1',r);output.apply()
        self.assertEqual(font.glyphs['A'].rightKerningGroup,'OK_right_A')
        self.assertEqual(font.glyphs['V'].leftKerningGroup,'OK_left_V')
        self.assertIsNone(font.glyphs['A'].leftKerningGroup)
        self.assertIsNone(font.glyphs['V'].rightKerningGroup)
        self.assertIsNone(font.glyphs['W'].leftKerningGroup)
        self.assertEqual(len(output.used_classes),2)

    def test_all_zero_result_creates_no_classes(self):
        font=fake_font();font.kerning={'m1':font.kerning['m1']}
        r=report(0);r['whole_font']=True
        output=ScopedOutput(font,'m1',r);output.apply()
        self.assertEqual(output.used_classes,set())
        self.assertTrue(all(g.leftKerningGroup is None and g.rightKerningGroup is None for g in font.glyphs))

    def test_text_preview_writes_only_measured_glyph_pairs_without_classes(self):
        font=fake_font();font.kerning={'m1':font.kerning['m1']}
        raw={'proof_text':'AV','pairs':[{'names':['A','V'],'value':-25,'scaled_raster_check':True,'boundary':False}]}
        display=preview_report(raw)
        self.assertTrue(display['test_only']);self.assertEqual(display['classes']['left'],{})
        output=ScopedOutput(font,'m1',display);output.apply()
        self.assertEqual(font.kerning,{'m1':{'A':{'V':-25}}})
        self.assertEqual(output.used_classes,set())

    def test_safety_uses_the_rounded_value_that_will_be_written(self):
        old={'raw_shift':10,'minimum_shift':10}
        row=update_row(old,100,{'upm':833,'size':80})
        self.assertEqual(row['value'],104)
        self.assertFalse(row['scaled_raster_check'])

    def test_whole_font_replaces_every_old_ltr_value_in_the_target_master(self):
        font=fake_font();r=report(0);r['whole_font']=True
        ScopedOutput(font,'m1',r).apply()
        self.assertEqual(font.kerning['m1'],{})
        self.assertEqual(effective(font,'m2','A','V'),-60)

    def test_accent_collision_creates_an_individual_zero_exception_not_a_zero_class(self):
        from optikern.scope import glyph_envelopes
        t=np.zeros((80,32),bool);t[25:30,2:31]=1;t[30:76,14:19]=1
        o=np.zeros((80,32),bool);o[45:76,7:25]=1
        accented=o.copy();accented[25:29,2:9]=1
        gs={'T':glyph(t,40),'o':glyph(o,32),'odieresis':glyph(accented,32)}
        envelopes=glyph_envelopes(gs)
        plan={'right':{'R':{'members':['T']}},'left':{'L':{'members':['o','odieresis']}}}
        state={'data':{'size':80,'upm':1000,'strength':100},'plan':plan,'envelopes':envelopes}
        base={'names':['T','o'],'value':-187.5,'scaled_raster_check':True,'boundary':False,'group_minimum_shift':-10}
        replacement={'names':['T','odieresis'],'value':0,'raw_shift':0,'scaled_raster_check':True,'boundary':False}
        with patch('experiments.scope_worker._STATE',state),patch('experiments.scope_worker.fit_member',return_value=replacement):
            exceptions=exceptions_for(base,'R','L',{})
        self.assertEqual(len(exceptions),1)
        self.assertEqual(exceptions[0]['class_keys'],['T','odieresis'])
        self.assertTrue(exceptions[0]['exception'])
        self.assertEqual(base['value'],-187.5)

    def test_zero_glyph_exception_overrides_nonzero_class(self):
        font=fake_font();r=report(-50)
        r['pairs'].append({'class_keys':['A','V'],'exception':True,'force_zero':True,'value':0})
        ScopedOutput(font,'m1',r).apply()
        self.assertEqual(font.kerning['m1']['A']['V'],0)
        self.assertEqual(effective(font,'m1','A','V'),0)

    def test_whole_font_inventory_includes_digits_punctuation_and_symbols(self):
        rows=[{'name':n,'category':c,'script':s,'subcategory':'','export':True} for n,c,s in
              [('A','Letter','latin'),('Б','Letter','cyrillic'),('one','Number',None),
               ('period','Punctuation',None),('at','Symbol',None),('acutecomb','Mark',None),('space','Separator',None)]]
        self.assertEqual(select_names(rows),['A','at','one','period','Б'])

    def test_replace_from_zero_preserves_other_scope_and_other_masters(self):
        font=fake_font();before=copy.deepcopy(font)
        all_values={(m,a.name,b.name):effective(font,m,a.name,b.name) for m in ('m1','m2') for a in font.glyphs for b in font.glyphs}
        output=ScopedOutput(font,'m1',report());output.apply()
        for (m,a,b),value in all_values.items():
            expected=(-50 if (a,b)==('A','V') else 0) if m=='m1' and a in ('A','V') and b in ('A','V') else value
            self.assertEqual(effective(font,m,a,b),expected,(m,a,b))
        output.restore()
        self.assertEqual(font.kerning,before.kerning)
        self.assertEqual([(g.leftKerningGroup,g.rightKerningGroup) for g in font.glyphs],
                         [(g.leftKerningGroup,g.rightKerningGroup) for g in before.glyphs])

    def test_explicit_and_inherited_old_values_do_not_survive_zero_output(self):
        font=fake_font();ScopedOutput(font,'m1',report(0)).apply()
        self.assertEqual(effective(font,'m1','A','V'),0)
        self.assertEqual(effective(font,'m1','Aacute','V'),-80)

    def test_class_name_collision_outside_scope_is_rejected(self):
        font=fake_font();font.glyphs['W'].rightKerningGroup='OK_right_A'
        with self.assertRaisesRegex(ValueError,'conflicts'):ScopedOutput(font,'m1',report())

    def test_representative_solver_rescale_and_full_group_clearance(self):
        a=np.zeros((60,22),bool);a[4:56,3:17]=1
        b=np.zeros((60,22),bool);b[4:56,5:19]=1
        glyphs={'H':glyph(a),'n':{**glyph(a),'lower':True},'A':glyph(a),'V':glyph(b)}
        plan=class_plan({n:glyphs[n] for n in ('A','V')})
        self.assertTrue(all(name.startswith('OK_') for side in ('left','right') for name in plan[side]))
        for r in plan['right'].values():
            for l in plan['left'].values():self.assertTrue(np.isfinite(group_safe_shift(r,l)))
        data={'glyphs':glyphs,'scope_names':['A','V'],'references':{'cap':'H','lower':'n'},
              'upm':1000,'size':80,'strength':35,'target':{'name':'Regular'}}
        first=solve_scope(data,workers=1)
        for strength in (0,70,100):
            fresh=solve_scope({**data,'strength':strength},workers=1)
            scaled=solve_scope({**data,'strength':strength,'rescale_report':first},workers=1)
            for a,b in zip(fresh['pairs'],scaled['pairs']):
                for key in ('value','scaled_raster_check'):self.assertEqual(a.get(key),b.get(key))
        import json
        json.dumps(first,allow_nan=False)
