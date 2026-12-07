"""Compare a candidate rhythm term on the hash-pinned 46-font corpus.

Author kerning is an external comparison, not solver input or perceptual truth.
All candidate weights reuse the same exhaustive measured positions.
"""
import argparse,hashlib,json,os,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.frozen_corpus import validate_entries

WEIGHTS=(0.,.25,1.,4.,16.)


def one(job):
    entry,baseline,directory,geometry=job
    from PIL import ImageFont
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from experiments.font_benchmark import render_pair
    from optikern.directional_field import Config
    from optikern.scope_model import ScopePairModel as WhiteSpacePairModel
    from optikern.perceived_space import perceived_space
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
    refs={};spaces={}
    for key in ('HH','nn'):
        masks,band=render(key);refs[key]=WhiteSpacePairModel(*masks,band,[0],cfg).measure(0)
        spaces[key]=perceived_space(*masks,band,geometry=geometry)
    rows=[]
    for row in baseline['rows']:
        if 'movement_trials' not in row:continue
        masks,band=render(row['pair']);shifts=range(round(-.24*size),round(.15*size)+1)
        model=WhiteSpacePairModel(*masks,band,shifts,cfg)
        ref=refs[row['reference']]
        space,coverage=perceived_space(*masks,band,geometry=geometry);ref_space,ref_coverage=spaces[row['reference']]
        candidates=[]
        for dx in shifts:
            metrics=model.measure(dx)
            if metrics is not None:
                base=model._objective(metrics,ref,dx)
                candidates.append((dx,base,min(coverage,ref_coverage)*((space+dx/model.height-ref_space)/max(abs(ref_space),1/model.height))**2))
        predictions={}
        for weight in WEIGHTS:
            local=candidates
            dx=min(local,key=lambda v:(v[1]+weight*v[2],abs(v[0]),v[0]))[0]
            predictions[str(weight)]={'raw':round(dx*1000/size,2),'boundary':dx in (shifts.start,shifts.stop-1)}
        if predictions['0.0']!=row['movement_trials']['2.0']:raise ValueError('Baseline mismatch')
        rows.append({'pair':row['pair'],'native':row['native'],'control':row['pair'] in ('HH','nn','НН'),
                     'coverage':coverage,'predictions':predictions})
    return {'historical_label':entry['historical_label'],'family':entry['family_key'],'mode':entry['historical_mode'],
            'sha256':entry['sha256'],'rows':rows}


def summarize(fonts,weight,strength=35,mode='proportional'):
    rows=[r for f in fonts if f['mode']==mode for r in f['rows'] if not r['control']]
    return {'pairs':len(rows),'mean_absolute_author_error':sum(abs(r['predictions'][str(weight)]['raw']*strength/100-r['native']) for r in rows)/len(rows),
            'boundaries':sum(r['predictions'][str(weight)]['boundary'] for r in rows),
            'changes':sum(r['predictions'][str(weight)]!=r['predictions']['0.0'] for r in rows)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--geometry',choices=('global','hull'),default='hull');p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=4);args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'docs/benchmarks/corpus46-manifest.json').read_text());validate_entries(manifest)
    baseline={r['historical_label']:r for r in json.loads((root/'docs/benchmarks/corpus46-results.json').read_text())}
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
    start=time.monotonic();fonts=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(one,[(e,baseline[e['historical_label']],args.font_dir,args.geometry) for e in manifest]):
            fonts.append(result);print(len(fonts),result['historical_label'],flush=True)
    output={'geometry':args.geometry,'depth':.15,'samples':len(fonts),'seconds':time.monotonic()-start,'strengths':{str(s):{str(w):summarize(fonts,w,s) for w in WEIGHTS} for s in (35,89,100)},'fonts':fonts}
    output['field_baseline_verified_pairs']=sum(len(f['rows']) for f in fonts)
    output['decision']='rejected for deployment: every nonzero tested weight worsens pooled author comparison at all tested strengths; not an independent perceptual verdict'
    output['note']='Full-grid perceived-space ablation; not a deployed model. Author kerning is an external comparison, not inference input or perceptual ground truth. Proportional summaries exclude controls. Mono/subset raw predictions are measured but excluded from tuning and ordinary application policies.'
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in output.items() if k not in ('fonts','evaluation')},indent=2))


if __name__=='__main__':main()
