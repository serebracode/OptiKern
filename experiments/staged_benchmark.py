"""Validate exact staged minimization against the frozen 46-sample baseline.

No per-font checkpoints or resume: results are written only after completion.
The JSON is a developer benchmark artifact, not persisted solver-stage state.
"""
import argparse,hashlib,json,os,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def one(job):
    entry,baseline,directory,staged,audit_progress=job
    from PIL import ImageFont
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from experiments.font_benchmark import render_pair
    from optikern.directional_field import Config,PairModel
    start=time.monotonic();path=directory/entry['file']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Hash mismatch')
    # Explicitly reproduce the recorded backend, rather than silently choosing
    # another installed renderer. All frozen files are static instances.
    if baseline['backend']!='pillow-basic-harfbuzz-advances':raise ValueError('Unsupported baseline backend')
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
    for pair in ('HH','nn'):
        masks,band=render(pair);refs[pair]=PairModel(*masks,band,[0],cfg).measure(0)
    stats={};changes=[];count=0;progress_events=0
    for row in baseline['rows']:
        if 'movement_trials' not in row:continue
        masks,band=render(row['pair'])
        shifts=range(round(-.24*size),round(.15*size)+1)
        p=PairModel(*masks,band,shifts,cfg)
        last_fraction=[-1.]
        def audit(event):
            nonlocal progress_events
            fraction=event['fraction']
            if not last_fraction[0]<=fraction<=1:raise ValueError('Nonmonotonic progress')
            last_fraction[0]=fraction;progress_events+=1
        dx,metrics,objective=p.fit(refs[row['reference']],staged=staged,progress=audit if audit_progress else None)
        if audit_progress and last_fraction[0]!=1:raise ValueError('Incomplete progress')
        expected=row['movement_trials']['2.0']
        actual={'raw':round(dx*1000/size,2),'boundary':dx in (shifts.start,shifts.stop-1)}
        if actual!=expected:changes.append({'pair':row['pair'],'expected':expected,'actual':actual})
        for key,value in p.search_stats.items():stats[key]=stats.get(key,0)+value
        count+=1
    return {'historical_label':entry['historical_label'],'sha256':entry['sha256'],
            'pairs':count,'progress_events':progress_events,'stats':stats,'prediction_changes':changes,'seconds':time.monotonic()-start}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('baseline',type=Path)
    p.add_argument('--font-dir',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    p.add_argument('--audit-progress',action='store_true')
    p.add_argument('--exhaustive',action='store_true',help='Time the unchanged full discrete search')
    p.add_argument('--output',type=Path,default=Path('staged-results.json'));a=p.parse_args()
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    manifest=json.loads(a.manifest.read_text());baseline={r['historical_label']:r for r in json.loads(a.baseline.read_text())}
    from experiments.frozen_corpus import validate_entries
    validate_entries(manifest)
    jobs=[(e,baseline[e['historical_label']],a.font_dir,not a.exhaustive,a.audit_progress) for e in manifest]
    started=time.monotonic();rows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for row in pool.map(one,jobs):
            rows.append(row);print(f"{len(rows)}/{len(jobs)} {row['historical_label']}: {len(row['prediction_changes'])} changes",flush=True)
    total={k:sum(r['stats'].get(k,0) for r in rows) for k in rows[0]['stats']}
    result={'mode':'exhaustive' if a.exhaustive else 'staged','workers':a.workers,'samples':len(rows),'pairs':sum(r['pairs'] for r in rows),'stats':total,'per_font':rows,
            'progress_events':sum(r['progress_events'] for r in rows),'wall_seconds':time.monotonic()-started,'prediction_changes':sum(len(r['prediction_changes']) for r in rows),
            'note':'Counts compare one regularized directional fit, not both benchmark variants or all seven weights.'}
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='per_font'},indent=2))
    if result['prediction_changes']:raise SystemExit(1)
