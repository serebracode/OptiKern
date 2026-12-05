"""Compare the experimental field solver with compiled-font kerning (Pillow RAQM).
Run from repo root: python -m experiments.font_benchmark /path/to/font.ttf --output benchmark.json
"""
import argparse, hashlib, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features
from fontTools.ttLib import TTFont
from optikern.directional_field import Config, PairModel

PAIRS='HH AV VA To Ta LT HO OO nn oo ıı Vı НН ГА АГ ЖА ФО ДЛ ЩА УД ЛТ Ту АД ДУ ЩУ ЙЁ їў ЯТ ΛΩ ΑΤ 18 %+ () @&'.split()
OFF=['-kern','-liga','-clig']
ON=['-liga','-clig']


def render_pair(font,pair,size):
    baseline=round(size*1.35); x=round(size*.6)
    advance=font.getlength(pair[0],features=OFF)
    masks=[]
    for char,offset in zip(pair,[0,advance]):
        im=Image.new('L',(round(size*3.3),round(size*2.0)))
        ImageDraw.Draw(im).text((x+offset,baseline),char,font=font,fill=255,anchor='ls',features=OFF)
        masks.append(np.asarray(im)>=128)
    union=masks[0]|masks[1]; yy,xx=np.where(union)
    top=max(0,min(yy.min(),baseline-round(size*.7))-2)
    bottom=min(union.shape[0],max(yy.max()+1,baseline)+2)
    left=max(0,xx.min()-2);right=min(union.shape[1],xx.max()+3)
    return [m[top:bottom,left:right] for m in masks],(baseline-round(size*.7)-top,baseline-top)


def loss(m,ref,cfg,variant):
    err=abs(math.log(max(m.energy,1e-12)/ref.energy))
    if variant=='directional':
        err+=cfg.balance_weight*m.residual+cfg.profile_weight*sum(abs(a-b) for a,b in zip(m.vertical,ref.vertical))
    return err+cfg.clearance_weight*max(0.,1-m.clearance/min(cfg.sigmas))**2


def benchmark(path,size=80):
    if not features.check('raqm'):
        raise RuntimeError('Pillow with RAQM is required to measure native kerning')
    with TTFont(path) as tt:
        cmap=tt.getBestCmap();name=tt['name'].getDebugName(4);version=tt['name'].getDebugName(5)
    f=ImageFont.truetype(path,size,layout_engine=ImageFont.Layout.RAQM)
    high=ImageFont.truetype(path,1000,layout_engine=ImageFont.Layout.RAQM)
    rows=[];skipped=[]
    cfgs={n:Config(sigmas=(size/16,size/8),directional=n!='isotropic') for n in ('directional','isotropic')}
    refs={}
    for p in ['HH','nn']:
        masks,band=render_pair(f,p,size)
        refs[p]={n:PairModel(*masks,band,[0],cfg).measure(0) for n,cfg in cfgs.items()}
    shifts=range(round(-.24*size),round(.15*size)+1)
    for p in PAIRS:
        if not all(ord(c) in cmap for c in p):
            skipped.append(p);continue
        actual=high.getlength(p,features=ON)-high.getlength(p,features=OFF)
        masks,band=render_pair(f,p,size)
        refkey='nn' if p[0].islower() and p[1].islower() else 'HH'
        row={'pair':p,'reference':refkey,'native':round(actual,2)}
        for n,cfg in cfgs.items():
            model=PairModel(*masks,band,shifts,cfg);ref=refs[refkey][n]
            scores=[]
            for k in shifts:
                m=model.measure(k)
                if m is not None:scores.append((loss(m,ref,cfg,n),abs(k),k,m))
            if not scores:row[n]=None;continue
            _,_,k,m=min(scores,key=lambda a:a[:3])
            row[n]=round(k*1000/size,2)
            row[n+'_energy_ratio']=round(m.energy/ref.energy,4)
            row[n+'_boundary']=k in (shifts.start,shifts.stop-1)
        print(row,flush=True);rows.append(row)
    return {'font':name,'version':version,'sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),'size':size,'rows':rows,'skipped':skipped}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font');p.add_argument('--size',type=int,default=80);p.add_argument('--output',default='benchmark.json')
    a=p.parse_args()
    with open(a.output,'w') as f:json.dump(benchmark(a.font,a.size),f,ensure_ascii=False,indent=2)
