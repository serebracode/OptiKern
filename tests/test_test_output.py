import unittest
from optikern.test_output import TestOutput, eligible_rows


class Font:
    glyphs={'A':object(),'V':object(),'T':object()}
    def __init__(self): self.values={('A','V'):-15}; self.fail=False
    def kerningForPair(self,m,l,r): return self.values.get((l,r),float(2**63))
    def setKerningForPair(self,m,l,r,v):
        if self.fail and l=='T': self.fail=False; raise RuntimeError('write failure')
        self.values[l,r]=v
    def removeKerningForPair(self,m,l,r): self.values.pop((l,r),None)


def report():
    return {'pairs':[{'names':['A','V'],'value':-45,'scaled_raster_check':True},
                     {'names':['T','A'],'value':0,'scaled_raster_check':True}]}


class OutputTests(unittest.TestCase):
    def test_apply_original_repeat_and_explicit_zero(self):
        f=Font(); output=TestOutput(f,'master',report())
        for _ in range(2):
            output.apply(); self.assertEqual(f.values[('T','A')],0)
            output.restore(); self.assertEqual(f.values,{('A','V'):-15})

    def test_partial_failure_rolls_back(self):
        f=Font(); output=TestOutput(f,'master',report()); f.fail=True
        with self.assertRaises(RuntimeError): output.apply()
        self.assertEqual(f.values,{('A','V'):-15})

    def test_unsafe_boundary_and_error_excluded(self):
        rows=report(); rows['pairs'][0]['boundary']=True
        self.assertEqual(len(eligible_rows(rows)),1)
        rows['pairs'][1]['scaled_raster_check']=False
        with self.assertRaises(ValueError): eligible_rows(rows)

    def test_nonfinite_and_duplicates_rejected(self):
        rows=report(); rows['pairs'][0]['value']=float('nan')
        with self.assertRaises(ValueError): eligible_rows(rows)
        rows=report(); rows['pairs'].append(rows['pairs'][0])
        with self.assertRaises(ValueError): eligible_rows(rows)
