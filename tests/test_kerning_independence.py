"""Exercise the audit against a font with real GPOS and legacy kerning."""
from pathlib import Path
import tempfile
import unittest

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

from experiments.kerning_independence import clear_kerning, inputs, same_inputs, shape
from experiments.glyphs_worker import solve


def fixture(path):
    builder=FontBuilder(1000,isTTF=True)
    names=['.notdef','H','n','A','V']
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({ord(n):n for n in names[1:]})
    glyphs={}
    for name in names:
        pen=TTGlyphPen(None)
        pen.moveTo((50,0));pen.lineTo((400,0));pen.lineTo((400,700));pen.lineTo((50,700));pen.closePath()
        glyphs[name]=pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({n:(600,50) for n in names})
    builder.setupHorizontalHeader(ascent=800,descent=-200)
    builder.setupNameTable({'familyName':'Audit','styleName':'Regular','uniqueFontIdentifier':'Audit Regular',
                            'fullName':'Audit Regular','psName':'Audit-Regular'})
    builder.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
    builder.setupPost();builder.setupMaxp()
    addOpenTypeFeaturesFromString(builder.font,'feature kern {pos A V -100;} kern; feature dist {pos H H -20;} dist;')
    legacy=newTable('kern');legacy.version=0
    table=KernTable_format_0();table.version=0;table.coverage=1;table.kernTable={('A','V'):-100}
    legacy.kernTables=[table];builder.font['kern']=legacy
    builder.save(path)


class IndependenceTests(unittest.TestCase):
    def test_removal_preserves_other_positioning_and_worker_predictions(self):
        with tempfile.TemporaryDirectory() as directory:
            original=Path(directory)/'original.ttf';cleared=Path(directory)/'cleared.ttf'
            fixture(original);original_bytes=original.read_bytes()
            _,before=shape(original)
            self.assertNotEqual(before('AV',True),before('AV',False))
            removed=clear_kerning(original,cleared)
            self.assertTrue(removed['legacy_kern']);self.assertIn('kern',removed['gpos_features'])
            _,after=shape(cleared)
            self.assertEqual(after('AV',True),after('AV',False))
            self.assertEqual(before('AV',False),after('AV',False))
            self.assertEqual(before('HH',True),after('HH',True))
            # The unrelated dist positioning survives; widths are still 600.
            self.assertEqual(sum(p[1] for p in after('HH',True)),1180)
            a=inputs(original,['AV']);b=inputs(cleared,['AV'])
            self.assertTrue(same_inputs(a,b));self.assertEqual(solve(a),solve(b))
            self.assertEqual(original.read_bytes(),original_bytes)
            with TTFont(original) as x, TTFont(cleared) as y:
                for tag in ('glyf','hmtx','cmap'):
                    self.assertEqual(x.getTableData(tag),y.getTableData(tag))
            b['pairs'][0]['masks'][0][0,0]=~b['pairs'][0]['masks'][0][0,0]
            self.assertFalse(same_inputs(a,b))


if __name__=='__main__':unittest.main()
