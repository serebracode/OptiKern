"""E15: side-profile choice among four zero-kerning reference energies."""
import argparse,hashlib,json,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from fontTools.ttLib import TTFont
from PIL import ImageFont
import uharfbuzz as hb
from experiments.font_benchmark import render_pair
from optikern.directional_field import Config,PairModel,PairInputError,NoSafePlacementError
from optikern.strength import quantize_kerning


def profile(mask,side):
    a=np.asarray(mask,bool);present=a.any(axis=1)
    ys=np.flatnonzero(present)
    if not len(ys):raise ValueError('Empty reference side')
    edge=np.argmax(a if side=='left' else a[:,::-1],axis=1)[present]
    recession=edge-edge.min()
    u=(ys-ys[0])/max(ys[-1]-ys[0],1)
    return np.interp(np.linspace(0,1,16),u,recession)/max(len(ys),1)


def side_choice(shape,straight,round_):
    return 0 if np.mean((shape-straight)**2)<=np.mean((shape-round_)**2) else 1


def one(job):
    entry,folder=job;path=folder/entry['file'];started=time.monotonic()
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Frozen font hash mismatch')
    with TTFont(path) as tt:
        if tt['head'].unitsPerEm!=entry['upm']:raise ValueError('UPM mismatch')
    upm=entry['upm'];size=80
    font=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    hbfont=hb.Font(hb.Face(path.read_bytes()));hbfont.scale=(upm,upm)
    def advance(text,kern):
        buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties()
        hb.shape(hbfont,buf,{'kern':kern,'liga':False,'clig':False})
        return sum(p.x_advance for p in buf.glyph_positions)
    def render(pair):
        return render_pair(font,pair,size,advance=advance(pair[0],False)*size/upm,raqm=False)
    cfg=Config(sigmas=(5.,10.),movement_weight=2.)
    refs={};prototype={}
    for pair in ('HH','HO','OH','OO','nn','no','on','oo'):
        masks,band=render(pair)
        refs[pair]=PairModel(*masks,band,[0],cfg).measure(0)
        if refs[pair] is None or refs[pair].energy<=0:raise ValueError('Invalid reference '+pair)
        prototype[pair]=(profile(masks[0],'right'),profile(masks[1],'left'))
    rows=[];shifts=range(-19,13)
    for pair in entry['available_pairs']:
        if pair in ('HH','nn'):continue
        masks,band=render(pair);key='n' if pair.islower() else 'H';other='o' if key=='n' else 'O'
        left=side_choice(profile(masks[0],'right'),prototype[key+key][0],prototype[other+other][0])
        right=side_choice(profile(masks[1],'left'),prototype[key+key][1],prototype[other+other][1])
        chosen=(other if left else key)+(other if right else key)
        author=(advance(pair,True)-advance(pair,False))*1000/upm
        row={'pair':pair,'author':author,'chosen_reference':chosen,'predictions':{}}
        kernel=PairModel(*masks,band,shifts,cfg)
        for variant,reference in (('baseline',key+key),('multi',chosen)):
            try:
                shift,_,_=kernel.fit(refs[reference]);raw=shift*1000/size
                row['predictions'][variant]={'raw':raw,'boundary':shift in (-19,12),
                    'strengths':{str(s):quantize_kerning(raw*upm/1000*s/100)*1000/upm for s in (35,89,100)}}
            except (PairInputError,NoSafePlacementError) as e:row['predictions'][variant]={'error':str(e)}
        rows.append(row)
    return {'family':entry['family'],'weight':entry['weight'],'file':entry['file'],'sha256':entry['sha256'],
            'rows':rows,'seconds':time.monotonic()-started}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--font-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=3);args=p.parse_args()
    manifest=json.loads(args.manifest.read_text());started=time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fonts=list(pool.map(one,[(f,args.font_dir) for f in manifest['fonts']]))
    args.output.write_text(json.dumps({'experiment':'E15 four-reference geometry choice','font_count':len(fonts),
        'manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        'wall_seconds':time.monotonic()-started,'fonts':fonts,
        'limits':['Previously inspected cohort: development, not blind validation.',
                  'Reference anchors are measured at zero kerning.','Compiled-font author values are a proxy.']},
        ensure_ascii=False,indent=2,allow_nan=False))
    for f in fonts:print(f['file'],len(f['rows']),'scored',flush=True)


if __name__=='__main__':main()
