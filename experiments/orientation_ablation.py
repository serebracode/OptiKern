"""Fixed-angle, same-contact orientation ablation for the visible force model."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from experiments.force_equilibrium import contour, overlap, run as old_run

ANGLES = np.deg2rad(np.arange(0., 360., 15.))
DIRECTIONS = np.stack((np.cos(ANGLES), np.sin(ANGLES)), axis=1)


def cast_both(points, normals, own, target, source_offset, target_offset,
              radius, rho, lam, d0, stride, side, details=False):
    if len(points) == 0:
        return (0., 0.), 0., []
    outward = np.maximum(0., normals @ DIRECTIONS.T)
    eligible = outward > 1e-8
    uniform = eligible.astype(float)
    directed = np.exp(-0.5*(np.arccos(np.clip(outward, 0, 1))/np.deg2rad(30))**2)*eligible
    weights = []
    for w in (directed, uniform):
        weights.append(w/np.maximum(w.sum(axis=1, keepdims=True), 1e-12))
    steps = np.arange(1.5, radius+0.5, 1.)
    px = points[:, 0, None, None]+source_offset+DIRECTIONS[None, :, 0, None]*steps
    py = points[:, 1, None, None]+DIRECTIONS[None, :, 1, None]*steps
    yy = np.rint(py).astype(int)
    def lookup(mask, offset):
        xx = np.rint(px-offset).astype(int)
        inside = (yy >= 0) & (yy < mask.shape[0]) & (xx >= 0) & (xx < mask.shape[1])
        out = np.zeros(inside.shape, bool)
        out[inside] = mask[yy[inside], xx[inside]]
        return out
    own_hit = lookup(own, source_offset)
    target_hit = lookup(target, target_offset)
    event = own_hit | target_hit
    first = event.argmax(axis=2)
    visible = eligible & event.any(axis=2) & np.take_along_axis(target_hit,first[:, :, None],axis=2)[:, :, 0]
    distance = steps[first]
    ratio = rho/lam*np.exp(d0*(1/rho-1/lam))
    radial = ratio/rho*np.exp(-distance/rho) - np.exp(-distance/lam)/lam
    horizontal = side*DIRECTIONS[None, :, 0]
    contributions = tuple(np.where(visible,radial*horizontal*w*stride,0.) for w in weights)
    forces = tuple(float(item.sum()) for item in contributions)
    active = float(visible.any(axis=1).sum()*stride)
    point_details = ([{'x':float(points[i,0]+source_offset),'y':float(points[i,1]),
                       'directed_force':float(contributions[0][i].sum()),
                       'visible_rays':int(visible[i].sum())}
                      for i in np.flatnonzero(visible.any(axis=1))] if details else [])
    return forces, active, point_details


def curves(left, right, shifts, rho, lam, d0_directed, d0_uniform=None, stride=2):
    lp, ln = contour(left, stride)
    rp, rn = contour(right, stride)
    d0_uniform = d0_directed if d0_uniform is None else d0_uniform
    radius = round(4*lam)
    output = []
    for k in shifts:
        if overlap(left, right, round(k)):
            output.append({'shift_px':float(k),'collision':True,'directed':None,'uniform':None})
            continue
        # When d0 values differ, contacts remain identical; only the radial law changes.
        left_d, la, _ = cast_both(lp,ln,left,right,0,k,radius,rho,lam,d0_directed,stride,1)
        right_d, ra, _ = cast_both(rp,rn,right,left,k,0,radius,rho,lam,d0_directed,stride,-1)
        if d0_uniform != d0_directed:
            left_u,_,_ = cast_both(lp,ln,left,right,0,k,radius,rho,lam,d0_uniform,stride,1)
            right_u,_,_ = cast_both(rp,rn,right,left,k,0,radius,rho,lam,d0_uniform,stride,-1)
            uniform = (left_u[1]+right_u[1])/2
        else:
            uniform = (left_d[1]+right_d[1])/2
        output.append({'shift_px':float(k),'collision':False,'active_contour_px':(la+ra)/2,
                       'directed':(left_d[0]+right_d[0])/2,'uniform':uniform})
    def root(key):
        crossings=[]
        for a,b in zip(output,output[1:]):
            if (a[key] is not None and b[key] is not None
                    and a['active_contour_px'] >= 8 and b['active_contour_px'] >= 8
                    and a[key] > 0 >= b[key]):
                fraction=a[key]/(a[key]-b[key]) if a[key]!=b[key] else 0.
                crossings.append(a['shift_px']+fraction*(b['shift_px']-a['shift_px']))
        return min(crossings,key=abs) if crossings else None
    return {'directed_root_px':root('directed'),'uniform_root_px':root('uniform'),'curve':output}


def bars(length=60):
    left=np.zeros((100,120),bool);right=left.copy()
    left[20:20+length,20:22]=True
    right[20:20+length,38:40]=True
    return left,right


def diagonal():
    left=np.zeros((100,120),bool);right=left.copy()
    for y in range(20,60):
        x=20+(y-20)//2
        left[y,x:x+3]=True
        right[y,x+18:x+21]=True
    return left,right


def overhang():
    left=np.zeros((100,120),bool);right=left.copy()
    left[18:21,20:61]=True
    left[20:60,20:23]=True
    right[25:65,40:43]=True
    return left,right


def fine_roots(left,right,roots,d0,delta):
    positions=[v for v in roots if v is not None]
    if not positions:
        return None
    shifts=np.arange(max(-19,np.floor(min(positions))-1),
                     min(12,np.ceil(max(positions))+1)+.001,.25)
    same=curves(left,right,shifts,2,8,d0)
    aligned=curves(left,right,shifts,2,8,d0,d0+delta)
    return {'same_density':same,'synthetic_aligned':aligned}


def synthetic_calibration():
    shifts=list(range(-14,9))
    left,right=bars()
    base=curves(left,right,shifts,2,8,5)
    target=base['directed_root_px']
    trials=[]
    for delta in np.arange(-3,3.01,.25):
        r=curves(left,right,shifts,2,8,5,5+float(delta))
        if target is not None and r['uniform_root_px'] is not None:
            trials.append((abs(r['uniform_root_px']-target),abs(delta),float(delta),r['uniform_root_px']))
    best=min(trials) if trials else None
    return {'baseline':base,'uniform_d0_delta':None if best is None else best[2],
            'aligned_uniform_root_px':None if best is None else best[3]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--fonts',nargs='+',required=True)
    p.add_argument('--manifest',type=Path,
                   default=Path('docs/benchmarks/corpus46-manifest.json'))
    p.add_argument('--output',type=Path,default=Path('docs/research/orientation-ablation-pilot.json'))
    a=p.parse_args()
    from PIL import ImageFont
    from experiments.font_benchmark import render_pair
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    calibration=synthetic_calibration()
    delta=calibration['uniform_d0_delta']
    print('synthetic roots:',calibration['baseline']['directed_root_px'],calibration['baseline']['uniform_root_px'],'aligned delta',delta,flush=True)
    synthetic={}
    for label,make in (('parallel',bars),('diagonal',diagonal),('overhang',overhang)):
        left,right=make()
        raw=curves(left,right,list(range(-14,9)),2,8,5)
        aligned=curves(left,right,list(range(-14,9)),2,8,5,5+delta)
        synthetic[label]={'same_density':raw,'synthetic_aligned':aligned,
                          'quarter_pixel':fine_roots(left,right,
                              (raw['directed_root_px'],raw['uniform_root_px'],aligned['uniform_root_px']),5,delta)}
    manifest={r['file']:r['sha256'] for r in json.loads(a.manifest.read_text())}
    fonts=[]
    for name in a.fonts:
        path=a.font_dir/name
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=manifest[name]:raise ValueError('Font hash mismatch: '+name)
        prior=old_run(path)
        font=ImageFont.truetype(str(path),80,layout_engine=ImageFont.Layout.BASIC)
        with TTFont(path) as tt:upm=tt['head'].unitsPerEm
        hf=hb.Font(hb.Face(data));hf.scale=(upm,upm)
        def advance(char):
            buf=hb.Buffer();buf.add_str(char);buf.guess_segment_properties()
            hb.shape(hf,buf,{'kern':False,'liga':False,'clig':False})
            return sum(x.x_advance for x in buf.glyph_positions)/upm*80
        rows=[]
        for r in prior['pairs']:
            masks,_=render_pair(font,r['pair'],80,advance=advance(r['pair'][0]),raqm=False)
            shifts=list(range(-19,13))
            raw=curves(*masks,shifts,2,8,prior['d0_px'])
            aligned=curves(*masks,shifts,2,8,prior['d0_px'],prior['d0_px']+delta)
            rows.append({'pair':r['pair'],'author_per_1000':r['author_per_1000'],
                         'same_density':raw,'synthetic_aligned':aligned,
                         'quarter_pixel':fine_roots(*masks,
                             (raw['directed_root_px'],raw['uniform_root_px'],aligned['uniform_root_px']),prior['d0_px'],delta)})
        fonts.append({'font':name,'sha256':prior['sha256'],'d0_px':prior['d0_px'],'pairs':rows})
        print(name,[(r['pair'],r['same_density']['directed_root_px'],r['same_density']['uniform_root_px'],r['synthetic_aligned']['uniform_root_px']) for r in rows],flush=True)
    a.output.write_text(json.dumps({'status':'development diagnostic, no font fitting',
                                    'calibration':calibration,'synthetic':synthetic,'fonts':fonts},indent=2)+'\n')


if __name__=='__main__':main()
