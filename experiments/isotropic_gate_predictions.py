"""Recompute an isotropic field with the directional model's movement penalty.

The stored `isotropic_matched` prediction has no movement penalty. This script
applies the same profile/balance terms and movement weight 2 used by the E25
production directional row before a gate comparison.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import uharfbuzz as hb
from PIL import ImageFont

from experiments.font_benchmark import loss, render_pair
from optikern.directional_field import Config, PairModel


def calculate(job):
    path, expected, pairs, upm = job
    path=Path(path)
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError('Frozen font hash mismatch: '+str(path))
    font=ImageFont.truetype(str(path),80,layout_engine=ImageFont.Layout.BASIC)
    face=hb.Face(data); hfont=hb.Font(face);hfont.scale=(face.upem,face.upem)
    if face.upem!=upm:raise ValueError('UPM mismatch: '+str(path))
    def advance(char):
        buf=hb.Buffer();buf.add_str(char);buf.guess_segment_properties()
        hb.shape(hfont,buf,{'kern':False,'liga':False,'clig':False})
        return sum(p.x_advance for p in buf.glyph_positions)/upm*80
    def render(pair):
        return render_pair(font,pair,80,advance=advance(pair[0]),raqm=False)
    cfg=Config(sigmas=(5.,10.),directional=False)
    refs={}
    for key in ('HH','nn'):
        masks,band=render(key)
        refs[key]=PairModel(*masks,band,[0],cfg).measure(0)
    shifts=range(-19,13)
    rows=[]
    for pair in pairs:
        masks,band=render(pair)
        model=PairModel(*masks,band,shifts,cfg)
        ref=refs['nn' if pair[0].islower() and pair[1].islower() else 'HH']
        scores=[]
        for k in shifts:
            metrics=model.measure(k)
            if metrics is None:continue
            matched=loss(metrics,ref,cfg,'isotropic')
            matched+=cfg.balance_weight*metrics.residual
            matched+=cfg.profile_weight*sum(abs(a-b) for a,b in zip(metrics.vertical,ref.vertical))
            scores.append((matched,abs(k),k,model.height))
        if scores:
            no_movement=min(scores,key=lambda a:(a[0],a[1],a[2]))[2]
            movement2=min(scores,key=lambda a:(a[0]+2*a[1]/a[3],a[1],a[2]))[2]
            rows.append({'pair':pair,'isotropic_matched':round(no_movement*1000/80,2),
                         'isotropic_movement2':round(movement2*1000/80,2)})
        else:
            rows.append({'pair':pair,'isotropic_matched':None,'isotropic_movement2':None})
    return {'file':path.name,'sha256':expected,'rows':rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    a=p.parse_args()
    baseline=json.loads(a.baseline.read_text())
    manifest=json.loads(a.manifest.read_text())
    if isinstance(manifest,list) and 'historical_label' in manifest[0]:
        by_label={r['historical_label']:r for r in manifest if r['role']=='proportional'}
    else:
        by_label={r['family']+'-'+str(r['weight']):r for r in manifest['fonts']}
    jobs=[]
    for font in baseline['fonts']:
        source=by_label.get(font['label'])
        if source is None:continue
        jobs.append((str(a.font_dir/source['file']),font['sha256'],
                     [r['pair'] for r in font['rows'] if r['pair'] not in ('HH','nn','НН')],font['upm']))
    results=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(calculate,job) for job in jobs]
        for future in as_completed(futures):
            result=future.result()
            results.append(result)
            print(result['file'],len(result['rows']),flush=True)
    results.sort(key=lambda r:r['file'])
    a.output.write_text(json.dumps({'method':'isotropic matched profile/balance and movement weight 2',
                                    'fonts':results},indent=2)+'\n')


if __name__=='__main__':main()
