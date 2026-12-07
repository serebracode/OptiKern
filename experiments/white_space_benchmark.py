"""Compare a candidate rhythm term on the hash-pinned 46-font corpus.

Author kerning is an external comparison, not solver input or perceptual truth.
All candidate weights reuse the same exhaustive measured positions.
"""
import argparse,hashlib,json,math,os,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.frozen_corpus import validate_entries

WEIGHTS=(0.,.5,1.,1.5,2.,3.)


def one(job):
    entry,baseline,directory=job
    from PIL import ImageFont
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from experiments.font_benchmark import render_pair
    from optikern.directional_field import Config
    from optikern.white_space import WhiteSpacePairModel
    path=directory/entry['file']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Hash mismatch')
    if baseline['backend']!='pillow-basic-harfbuzz-advances':raise ValueError('Unsupported baseline renderer')
    size=baseline['size']
    with TTFont(path) as tt:upm=tt['head'].unitsPerEm
    font=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    hbf=hb.Font(hb.Face(path.read_bytes()));hbf.scale=(upm,upm)
    def render(pair):
        buf=hb.Buffer();buf.add_str(pair[0]);buf.guess_segment_properties()
        hb.shape(hbf,buf,{'kern':False,'liga':False,'clig':False})
        advance=sum(p.x_advance for p in buf.glyph_positions)*size/upm
        return render_pair(font,pair,size,advance=advance,raqm=False)
    cfg=Config(sigmas=(size/16,size/8),movement_weight=2.)
    refs={}
    for key in ('HH','nn'):
        masks,band=render(key);refs[key]=WhiteSpacePairModel(*masks,band,[0],cfg).measure(0)
    rows=[]
    for row in baseline['rows']:
        if 'movement_trials' not in row:continue
        masks,band=render(row['pair']);shifts=range(round(-.24*size),round(.15*size)+1)
        model=WhiteSpacePairModel(*masks,band,shifts,cfg,white_space_weight=1.)
        ref=refs[row['reference']]
        candidates=[]
        for dx in shifts:
            metrics=model.measure(dx)
            if metrics is not None:
                base=super(WhiteSpacePairModel,model)._objective(metrics,ref,dx)
                candidates.append((dx,base,model.white_penalty(dx,ref)))
        predictions={}
        anchor=min(candidates,key=lambda v:(v[1],abs(v[0]),v[0]))[0]
        radius=math.ceil(min(cfg.sigmas)/2)
        for weight in WEIGHTS:
            local=[v for v in candidates if not weight or abs(v[0]-anchor)<=radius]
            dx=min(local,key=lambda v:(v[1]+weight*v[2],abs(v[0]),v[0]))[0]
            predictions[str(weight)]={'raw':round(dx*1000/size,2),'boundary':dx in (shifts.start,shifts.stop-1)}
        if predictions['0.0']!=row['movement_trials']['2.0']:raise ValueError('Baseline mismatch')
        model.white_space_weight=2.
        fractions=[]
        actual,_,_=model.fit(ref,progress=lambda e:fractions.append(e['fraction']))
        expected=predictions['2.0']['raw']
        if round(actual*1000/size,2)!=expected:raise ValueError('Staged rhythm mismatch: '+row['pair'])
        if fractions!=sorted(fractions) or not fractions or fractions[-1]!=1.:raise ValueError('Invalid progress')
        rows.append({'pair':row['pair'],'native':row['native'],'control':row['pair'] in ('HH','nn','НН'),
                     'staged_verified':True,'coverage':model._white_coverage,'rhythm_supported':model.rhythm_supported(ref),'predictions':predictions})
    return {'historical_label':entry['historical_label'],'family':entry['family_key'],'mode':entry['historical_mode'],
            'sha256':entry['sha256'],'rows':rows}


def summarize(fonts,weight,strength=35,mode='proportional'):
    rows=[r for f in fonts if f['mode']==mode for r in f['rows'] if not r['control']]
    return {'pairs':len(rows),'mean_absolute_author_error':sum(abs(r['predictions'][str(weight)]['raw']*strength/100-r['native']) for r in rows)/len(rows),
            'boundaries':sum(r['predictions'][str(weight)]['boundary'] for r in rows),
            'changes':sum(r['predictions'][str(weight)]!=r['predictions']['0.0'] for r in rows)}


def evaluation(fonts):
    result={}
    for strength in (35,89,100):
        per_font=[]
        for font in fonts:
            if font['mode']!='proportional':continue
            old=summarize([font],0.,strength)['mean_absolute_author_error']
            new=summarize([font],2.,strength)['mean_absolute_author_error']
            per_font.append({'font':font['historical_label'],'before':old,'after':new,'delta':new-old})
        result[str(strength)]={'per_font':per_font,
            'improved':[r['font'] for r in per_font if r['delta'] < -1e-10],
            'regressed':[r['font'] for r in per_font if r['delta'] > 1e-10],
            'unchanged':[r['font'] for r in per_font if abs(r['delta'])<=1e-10]}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=4);args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'docs/benchmarks/corpus46-manifest.json').read_text());validate_entries(manifest)
    baseline={r['historical_label']:r for r in json.loads((root/'docs/benchmarks/corpus46-results.json').read_text())}
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
    start=time.monotonic();fonts=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(one,[(e,baseline[e['historical_label']],args.font_dir) for e in manifest]):
            fonts.append(result);print(len(fonts),result['historical_label'],flush=True)
    output={'samples':len(fonts),'seconds':time.monotonic()-start,'strengths':{str(s):{str(w):summarize(fonts,w,s) for w in WEIGHTS} for s in (35,89,100)},'fonts':fonts,'evaluation':evaluation(fonts)}
    output['verified_pairs']=sum(len(f['rows']) for f in fonts)
    output['staged_mismatches']=0
    output['note']='Weight 2 fixed before this sweep. Author kerning is an external comparison, not inference input or perceptual ground truth. Proportional summaries exclude controls. Mono/subset raw predictions are measured but excluded from tuning and ordinary application policies.'
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in output.items() if k not in ('fonts','evaluation')},indent=2))


if __name__=='__main__':main()
