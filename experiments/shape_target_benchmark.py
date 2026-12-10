"""E10: family-held-out, two-feature target-energy ablation on native captures.

Private native raster inputs remain outside the repository. Only derived
features, predictions and source hashes appear in the report.
"""
import argparse,json,math,time
from dataclasses import replace
from pathlib import Path
import numpy as np
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config,PairInputError,NoSafePlacementError
from optikern.strength import quantize_kerning

PAIRS=('AV','VA','AT','TA','HO','OH','no','oo')
ALPHAS=(.01,.1,1.,10.)


def shape_features(masks,reference_masks,body_height):
    def recession(mask,side):
        a=np.asarray(mask,float)>0
        present=a.any(axis=1)
        if not present.any():raise ValueError('Empty glyph')
        edge=np.argmax(a if side=='left' else a[:,::-1],axis=1)
        values=edge[present]
        return float(np.mean(values-values.min()))
    def pair(m):
        a,b=(np.asarray(x,float) for x in m)
        mass=a.sum()+b.sum()
        depth=recession(a,'right')+recession(b,'left')
        return mass,depth
    mass,depth=pair(masks);reference_mass,reference_depth=pair(reference_masks)
    return np.array([math.log(mass/reference_mass),(depth-reference_depth)/body_height])


def fit_ridge(rows,alpha):
    x=np.stack([r['feature'] for r in rows]);y=np.array([r['target_log'] for r in rows])
    scale=np.sqrt(np.mean(x*x,axis=0));scale=np.where(scale>1e-12,scale,1.)
    z=x/scale
    theta=np.linalg.solve(z.T@z+alpha*np.eye(2),z.T@y)/scale
    return theta


def choose_alpha(rows):
    families=sorted({r['family'] for r in rows})
    if len(families)<2:return 1.
    scores={}
    for alpha in ALPHAS:
        errors=[]
        for held in families:
            train=[r for r in rows if r['family']!=held]
            valid=[r for r in rows if r['family']==held]
            if not train or not valid:continue
            theta=fit_ridge(train,alpha)
            errors.append(float(np.mean([(r['feature']@theta-r['target_log'])**2 for r in valid])))
        scores[alpha]=float(np.mean(errors))
    return min(ALPHAS,key=lambda a:(scores[a],a))


def prepare(capture,audit):
    cfg=Config(sigmas=(5.,10.),movement_weight=0.)
    report=[];excluded=[];upm=capture['upm'];units_per_pixel=upm/80
    for master in capture['masters']:
        source=next(m for m in audit['masters'] if m['name']==master['name'])
        captured={p['pair']:p for p in master['pairs']}
        observed={p['pair']:p for p in source['pairs']}
        references={};reference_masks={}
        for key in ('HH','nn'):
            item=captured[key];masks=item['coverage']['8'];reference_masks[key]=masks
            k=observed[key]['value']
            model=CoveragePairModel(*masks,item['band'],range(-19,13),cfg)
            references[key]=model.fractional_measure(k/units_per_pixel)
            if references[key] is None or references[key].energy<=0:
                raise ValueError('Invalid reference '+capture['family']+' '+master['name']+' '+key)
        for key in PAIRS:
            if key not in captured:continue
            item=captured[key];author=observed[key];refkey='nn' if key.islower() else 'HH'
            try:
                masks=item['coverage']['8'];model=CoveragePairModel(*masks,item['band'],range(-19,13),cfg)
                feature=shape_features(masks,reference_masks[refkey],model.height)
                author_metrics=model.fractional_measure(author['value']/units_per_pixel)
                if author_metrics is None or author_metrics.energy<=0:raise ValueError('Unsafe or unmeasurable author placement')
                report.append({'family':capture['family'],'master':master['name'],'pair':key,
                    'author':author['value'],'origin':author['origin'],'feature':feature,
                    'target_log':math.log(author_metrics.energy/references[refkey].energy),
                    'model':model,'reference':references[refkey],'upm':upm})
            except (ValueError,PairInputError,NoSafePlacementError) as e:
                excluded.append({'family':capture['family'],'master':master['name'],'pair':key,'reason':str(e)})
    return report,excluded


def predict(row,theta):
    target=replace(row['reference'],energy=row['reference'].energy*math.exp(float(row['feature']@theta)))
    fit=row['model'].fit_units(target,row['upm']/80)
    return {'raw':fit['value'],'boundary':fit['coarse_shift'] in (-19,12),
            'strengths':{str(s):quantize_kerning(fit['value']*s/100) for s in (35,89,100)}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-dir',type=Path,required=True);p.add_argument('--audit-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    started=time.monotonic();rows=[];excluded=[];hashes={}
    for family in ('Founder','Startup','Taler'):
        capture=json.loads((args.native_dir/('optikern-native-'+family+'-coverage-aa.json')).read_text())
        audit=json.loads((args.audit_dir/(family.lower()+'-source-audit.json')).read_text())
        part,skip=prepare(capture,audit);rows.extend(part);excluded.extend(skip);hashes[family]=audit['source_sha256']
        print(family,len(part),'usable',len(skip),'excluded',flush=True)
    training=[r for r in rows if r['origin']!='implicit-zero']
    results=[]
    for family in ('Founder','Startup','Taler'):
        train=[r for r in training if r['family']!=family]
        alpha=choose_alpha(train);theta=fit_ridge(train,alpha)
        print('held',family,'alpha',alpha,'theta',theta.tolist(),flush=True)
        for row in (r for r in rows if r['family']==family):
            try:
                predictions={'baseline':predict(row,np.zeros(2)),'shape':predict(row,theta)}
                result={'family':family,'master':row['master'],'pair':row['pair'],'author':row['author'],
                    'origin':row['origin'],'feature':row['feature'].tolist(),'target_log':row['target_log'],
                    'chosen_alpha':alpha,'theta':theta.tolist(),'prediction':predictions}
            except (ValueError,PairInputError,NoSafePlacementError) as e:
                result={'family':family,'master':row['master'],'pair':row['pair'],'error':str(e)}
            results.append(result)
    scores={}
    for strength in ('35','89','100'):
        eligible=[r for r in results if 'prediction' in r and r['origin']!='implicit-zero']
        scores[strength]={variant:float(np.mean([abs(r['prediction'][variant]['strengths'][strength]-r['author']) for r in eligible]))
                          for variant in ('baseline','shape')}
    args.output.write_text(json.dumps({'experiment':'E10 native AA8, movement0, family-held-out','source_hashes':hashes,
        'training_rows':len(training),'usable_rows':len(rows),'excluded':excluded,'rows':results,'scores_explicit':scores,
        'seconds':time.monotonic()-started,'limits':['Development families only; no independent font validation.',
        'Only pairs in native captures; author kerning is an empirical proxy.',
        'Local integer refinement is not a global fractional optimum.']},indent=2,allow_nan=False))
    print(scores,flush=True)


if __name__=='__main__':main()
