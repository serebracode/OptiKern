"""Evaluate private, native-Glyphs coverage captures; never stores outlines."""
import argparse,json,time
from pathlib import Path
from optikern.scope_model import ScopePairModel
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config,PairInputError,NoSafePlacementError
from optikern.strength import quantize_kerning


def one(data):
    cfg=Config(sigmas=(5.,10.),movement_weight=2.)
    result={'family':data['family'],'upm':data['upm'],'native_antialias':data.get('antialias',False),'source_kerning_unchanged':data['source_kerning_unchanged'],'masters':[]}
    variants=[('binary',ScopePairModel)]+[(s,CoveragePairModel) for s in data['masters'][0]['pairs'][0]['coverage']]
    for master in data['masters']:
        refs={};errors={}
        by_pair={r['pair']:r for r in master['pairs']}
        for variant,model in variants:
            refs[variant]={}
            for key in ('HH','nn'):
                item=by_pair[key];masks=item['binary'] if variant=='binary' else item['coverage'][variant]
                try:refs[variant][key]=model(*masks,item['band'],[0],cfg).measure(0)
                except PairInputError as e:errors[variant+key]=str(e)
        rows=[]
        for item in master['pairs']:
            if item['pair'] in ('HH','nn'):continue
            row={'pair':item['pair'],'prediction':{}};key='nn' if item['pair'].islower() else 'HH'
            for variant,model in variants:
                masks=item['binary'] if variant=='binary' else item['coverage'][variant]
                try:
                    if key not in refs[variant]:raise PairInputError('Invalid native reference')
                    p=model(*masks,item['band'],range(-19,13),cfg)
                    dx,metrics,error=p.fit(refs[variant][key])
                    refinement=p.fit_units(refs[variant][key],data['upm']/80) if variant!='binary' else None
                    row['prediction'][variant]={'refined':refinement['value'] if refinement else None,'raw':dx*data['upm']/80,'boundary':dx in (-19,12),
                         'strength89':quantize_kerning(dx*data['upm']/80*.89)}
                except (PairInputError,NoSafePlacementError) as e:row['prediction'][variant]={'error':str(e)}
            rows.append(row)
        result['masters'].append({'name':master['name'],'reference_errors':errors,'rows':rows})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inputs',nargs='+',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    start=time.monotonic();fonts=[]
    for path in a.inputs:
        row=one(json.loads(path.read_text()));fonts.append(row);print(row['family'],'done',flush=True)
    a.output.write_text(json.dumps({'fonts':fonts,'seconds':time.monotonic()-start,'limits':['Native capture, external numerical worker. No font mutation or source save.',
        'Coverage uses a mean-field product for white area; coarse conservative support for geometry.',
        'Stable sampling is not evidence that the perception objective is correct.']},ensure_ascii=False,indent=2))
