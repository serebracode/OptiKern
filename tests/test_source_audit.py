import unittest
from fontTools.pens.boundsPen import BoundsPen
from experiments.audit_glyphs_source import resolve,draw


class SourceAuditTests(unittest.TestCase):
    def test_explicit_zero_cancels_class_record(self):
        glyphs={'A':{'kernRight':'A'},'V':{'kernLeft':'V'}}
        result=resolve({'A':{'V':0},'@MMK_L_A':{'@MMK_R_V':-80}},'A','V',glyphs)
        self.assertEqual(result['value'],0)
        self.assertEqual(result['origin'],'glyph-glyph')
        self.assertEqual(len(result['records']),2)
        self.assertEqual(resolve({},'A','V',glyphs)['origin'],'implicit-zero')

    def test_crossing_exceptions_are_reported(self):
        glyphs={'A':{'rightKerningGroup':'A'},'V':{'leftKerningGroup':'V'}}
        result=resolve({'A':{'@MMK_R_V':-20},'@MMK_L_A':{'V':-30}},'A','V',glyphs)
        self.assertTrue(result['conflict']);self.assertIsNone(result['value'])

    def test_cubic_extrema_and_component_translation(self):
        glyphs={'O':{'layers':[{'layerId':'m','width':120,'shapes':[{'nodes':[[0,0,'l'],[0,100,'o'],[100,100,'o'],[100,0,'c']]}]}]},
                'O.alt':{'layers':[{'layerId':'m','width':200,'shapes':[{'ref':'O','pos':[40,0]}]}]}}
        pen=BoundsPen(None);draw(glyphs,'O.alt','m',pen)
        self.assertEqual(pen.bounds,(40.,0.,140.,75.))
        glyphs['O']['layers'][0].pop('shapes')
        glyphs['O']['layers'][0]['paths']=[{'nodes':['0 0 LINE','0 100 OFFCURVE','100 100 OFFCURVE','100 0 CURVE']}]
        pen=BoundsPen(None);draw(glyphs,'O','m',pen)
        self.assertEqual(pen.bounds,(0.,0.,100.,75.))

    def test_analysis_export_has_no_author_kerning(self):
        import tempfile
        from pathlib import Path
        from fontTools.ttLib import TTFont
        from experiments.authored_font_benchmark import export_master
        data={'familyName':'AuditTest','unitsPerEm':1000,'.formatVersion':3,
              'glyphs':[{'glyphname':'A','unicode':'65','layers':[{'layerId':'m','width':120,
                 'shapes':[{'nodes':[[0,0,'l'],[50,100,'l'],[100,0,'l']]}]}]}],
              'kerningLTR':{'m':{'A':{'A':-99}}}}
        with tempfile.TemporaryDirectory() as folder:
            path=export_master(data,{'id':'m'},Path(folder))
            with TTFont(path) as font:
                self.assertEqual(font.getBestCmap()[65],'A')
                self.assertEqual(font['hmtx']['A'][0],120)
                self.assertNotIn('kern',font)
                self.assertNotIn('GPOS',font)
